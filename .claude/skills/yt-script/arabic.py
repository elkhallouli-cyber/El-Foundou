"""arabic.py - Arabic text support shared by the yt-* tools (added for this channel).

Everything is matched against norm(text): no diacritics or tatweel, one alef, ya for alef maqsura,
ha for ta marbuta. So every Arabic word listed in the tools is written in that normalised spelling.
Word lists cover Modern Standard Arabic plus common Maghrebi forms. They are heuristics.
"""
import re, sys

for _s in (sys.stdout, sys.stderr):  # Windows consoles default to a codepage without Arabic
    if hasattr(_s, "reconfigure"): _s.reconfigure(encoding="utf-8")

AR = "\u0621-\u064a\u066e-\u06d3"
_MARKS = re.compile("[\u0610-\u061a\u064b-\u065f\u0670\u0640\u200c-\u200f\u202a-\u202e\u2066-\u2069]")
_MAP = str.maketrans({**dict(zip("أإآٱىةؤئ", "اااايهوي")),
                      **dict(zip("٠١٢٣٤٥٦٧٨٩٪٫", "0123456789%."))})
_ENDS_K = set("ذلك كذلك هناك هنالك تلك اوليك مشترك محرك فيسبوك تيكتوك اشتراك ادراك تحريك شريك "
              "حكم تحكم محكم تراكم متراكم".split())
_AL = set("التي الذي الذين الله الان الف الي اليوم".split())

def norm(t):
    return _MARKS.sub("", t).translate(_MAP)

def is_arabic(t):
    return bool(re.search(f"[{AR}]", t))

def tokens(t):
    return re.findall(f"[a-z0-9'%$.{AR}]+", norm(t).lower())

def stem(w):
    """Drop attached conjunction/preposition + article: والميكروفون -> ميكروفون."""
    if w in _AL or not is_arabic(w): return w
    m = re.match("(?:[وف]?(?:[بك]?ال|لل))(.{3,})$", w)
    return m.group(1) if m else w

def addresses_viewer(w):
    """A pronoun or a second-person suffix (قناتك, فيديوهاتكم)."""
    w = w[1:] if w[:1] in "وف" and w[1:] in {"انت", "انتم", "لك", "لكم"} else w
    if w in {"انت", "انتم", "انتي", "لك", "لكم", "بك", "بكم", "اياك"}: return True
    return is_arabic(w) and w not in _ENDS_K and stem(w) == w and bool(re.match(".{3,}(ك|كم)$", w))
