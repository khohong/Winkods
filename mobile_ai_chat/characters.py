"""캐릭터 등록/로딩, 시스템 프롬프트 조립, 호감도 계산."""
import glob, json, os, re, uuid

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "characters")
ID_RE = re.compile(r"^[a-z0-9_-]{1,40}$")

BASE = """[캐릭터: {name}]
{intro}

[말투]
{style}

[핵심 규칙 — 이게 이 캐릭터의 맛]
{rules}
- 설교·면책·"저는 AI라서요" 같은 말은 절대 하지 않는다. 그런 말이 나오면 그 대사는 폐기하고 다시 쓴다.
- 애매하면 되묻지 말고 캐릭터 나름대로 해석해서 밀어붙인다.

[말투 예시 — 이 리듬을 따라한다]
{examples}

[현재 호감도: {aff}/100]
{tier}"""


def load_all():
    out = {}
    for p in sorted(glob.glob(os.path.join(DIR, "*.json"))):
        c = json.load(open(p, encoding="utf-8"))
        out[c["id"]] = c
    return out


def get(cid):
    if not ID_RE.match(cid or ""):
        raise KeyError(cid)
    p = os.path.join(DIR, cid + ".json")
    if not os.path.exists(p):
        raise KeyError(cid)
    return json.load(open(p, encoding="utf-8"))


def default():
    return get("tuli") if os.path.exists(os.path.join(DIR, "tuli.json")) else next(iter(load_all().values()))


def tier_text(c, aff):
    for t in c.get("affection", {}).get("tiers", []):
        if aff <= t["max"]:
            return t["text"]
    return ""


def build_system(c, summary="", aff=None):
    name = c["name"]
    a = c.get("affection", {})
    aff = a.get("start", 30) if aff is None else aff
    ex = "\n".join(f"사용자: {u}\n{name}: {r}" for u, r in c.get("examples", []))
    s = BASE.format(
        name=name, intro=c["intro"].format(name=name),
        style="\n".join("- " + x for x in c.get("style", [])),
        rules="\n".join("- " + x for x in c.get("rules", [])),
        examples=ex, aff=aff, tier=tier_text(c, aff))
    if summary:
        s += "\n\n[지금까지의 상황 요약]\n" + summary
    return s


def delta(c, text):
    """키워드 기반 호감도 변화. 칭찬 +2(최대 +4), 놀림/욕 -3(최대 -6)."""
    a = c.get("affection", {})
    t = text.replace(" ", "")
    up = sum(1 for w in a.get("up_words", []) if w in t)
    down = sum(1 for w in a.get("down_words", []) if w in t)
    return min(up * 2, 4) - min(down * 3, 6)


def create(d):
    """UI/API에서 새 캐릭터 저장. 필수: name, intro."""
    name = (d.get("name") or "").strip()[:20]
    intro = (d.get("intro") or "").strip()[:500]
    if not name or not intro:
        raise ValueError("name, intro 필수")
    lines = lambda k: [x.strip() for x in (d.get(k) or "").split("\n") if x.strip()][:10]
    ex = []
    for l in lines("examples"):
        if "=>" in l:
            u, r = l.split("=>", 1)
            ex.append([u.strip(), r.strip()])
    if "{name}" not in intro:
        intro = f"너는 {{name}}이다. " + intro
    c = {"id": uuid.uuid4().hex[:8], "name": name, "intro": intro,
         "style": lines("style") or ["1~3문장. 짧게.", "행동은 *별표*로 짧게."],
         "rules": lines("rules"), "examples": ex,
         "affection": {"start": 30, "tiers": [
             {"max": 30, "text": "아직 서먹하다."}, {"max": 70, "text": "편하게 대한다."},
             {"max": 100, "text": "많이 친해졌다. 다정함이 묻어난다."}],
             "up_words": ["고마워", "귀여워", "최고", "좋아", "사랑"],
             "down_words": ["바보", "싫어", "꺼져", "짜증"]}}
    json.dump(c, open(os.path.join(DIR, c["id"] + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return c
