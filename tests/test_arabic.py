"""python3 -m unittest discover tests"""
import json, os, subprocess, sys, tempfile, unittest
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".claude", "skills")

def run(tool, *a, file=None, ext=".srt"):
    if file is not None:
        with tempfile.NamedTemporaryFile("w", suffix=ext, delete=False, encoding="utf-8") as f: f.write(file)
        a = (f.name, *a)
    r = subprocess.run([sys.executable, os.path.join(S, tool), *a, "--json"], capture_output=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)

def srt(lines, step=12, length=9):
    f = lambda t: "00:%02d:%02d,000" % divmod(t, 60)
    return "\n".join(f"{i+1}\n{f(i*step)} --> {f(i*step+length)}\n{x}\n" for i, x in enumerate(lines))

def hook(t): return run("yt-script/hookscore.py", "--hook", t)[0]

class Arabic(unittest.TestCase):
    def test_hook_parity(self):
        en = hook("You are wasting 3 hours a week on edits nobody notices")
        ar = hook("أنت تضيع 3 ساعات كل أسبوع في مونتاج لا يلاحظه أحد")
        self.assertLess(abs(en["verdict"] - ar["verdict"]), 15, (en, ar))
    def test_weak_hook_scores_lower(self):
        weak = hook("مرحبا بكم في قناتي، اليوم فيديو رهيب جدا")
        self.assertLess(weak["verdict"], hook("لماذا يخسر 9 من كل 10 مشاريعهم قبل أن تنتهي سنتك الأولى؟")["verdict"])
        self.assertEqual(weak["band"], "WEAK")
    def test_address_ignores_lookalikes(self):
        self.assertEqual(hook("هناك محرك قديم في ذلك المكان")["properties"]["ADDRESS"], 26)
    def test_formulas(self):
        for t, f in [("جرّبتُ العيش بدون هاتف لمدة 30 يوم", "I Tried It"), ("كيف سقطت قرطاج؟", "The Question"),
                     ("إذا كنت تملك أقل من ألف مشترك فهذا لك", "The Direct Address")]:
            self.assertEqual(hook(t)["formula"], f)
    def test_diacritics_do_not_matter(self):
        self.assertEqual(hook("أَنْتَ تُضيعُ وقتَك")["properties"], hook("انت تضيع وقتك")["properties"])
    def test_title_duplicate(self):
        r = run("yt-package/title.py", "--title", "جربت 5 ميكروفونات رخيصة", "--thumb", "الميكروفونات")[0]
        self.assertIn("duplicate", [i[0] for i in r["issues"]])
        r = run("yt-package/title.py", "--title", "جربت ٥ ميكروفونات رخيصة", "--thumb", "فائز واحد")[0]
        self.assertEqual(r["issues"], [])
    def test_deadair(self):
        r = run("yt-edit/deadair.py", file=srt(["اليوم سنقارن بين الميكروفونات الرخيصة", "يعني، طيب",
                "اليوم سنقارن بين الميكروفونات الرخيصة للمبتدئين", "نعم هذا أول ميكروفون"], 9, 9))
        self.assertEqual([c["kind"] for c in r["cuts"]], ["REPEAT", "FILLER"])
    def test_chapters(self):
        r = run("yt-chapters/chapters.py", "--target", "3", file=srt(
            ["الميكروفون الأول رخيص", "صوت الميكروفون واضح", "الميكروفون الثاني أفضل", "الإضاءة أهم من الكاميرا",
             "ضع الإضاءة قرب النافذة", "الإضاءة الناعمة جميلة", "المونتاج يأتي أخيرا", "برنامج المونتاج مجاني", "تصدير المونتاج سهل"]))
        self.assertTrue(r["valid"])
        self.assertNotIn("Section", [c["draft_title"] for c in r["chapters"]])
        self.assertIn("الميكروفون", r["chapters"][0]["draft_title"])
    def test_swipe(self):
        v = [dict(channel="ق", title="كيف سقطت قرطاج؟", views=n) for n in (100, 110, 90, 900)]
        self.assertEqual(run("yt-viral/swipe.py", file=json.dumps(v, ensure_ascii=False), ext=".json")["outliers"][0]["formula"], "The Question")

class English(unittest.TestCase):
    def test_unchanged(self):
        r = hook("You are wasting 3 hours a week on edits nobody notices")
        self.assertEqual((r["verdict"], r["properties"]), (57, dict(SPECIFICITY=56, ADDRESS=76, STAKES=62, CURIOSITY=41, BREVITY=100)))
        self.assertEqual(run("yt-package/title.py", "--title", "I Tested 5 Cheap Mics", "--thumb", "ONE WINS")[0]["score"], 100)

if __name__ == "__main__": unittest.main()
