"""The document format, fixed before any data is collected.

Every block of a core stage fills one slot. A slot fixes the block's type, its title on the page, its
table columns and where it sits; a slot that is not `repeat` holds one block, so one kind of content is
never split across two blocks. Checklist item rows take labels from one closed list. The page draws
slots in the order listed here. Own stages (`<id>:<key>`) stay free-form.

validate(task) -> [(kind, where, message)]; infer(stage, block) -> slot key | "drop" | None."""

import re

from model import REF, is_plugin_key

SLOTS = {
    "plan": [
        {"key": "sources", "type": "quote", "title": "근거 문장", "sub": "기획서 · 대화에서 그대로 옮긴 문장, 출처마다 한 묶음"},
        {"key": "scope", "type": "table", "title": "범위", "columns": ["항목", "이 작업", "근거"], "unique": True},
        {"key": "now", "type": "table", "title": "지금 구조", "columns": ["영역", "지금", "바꾸는 것", "근거"], "unique": True},
        {"key": "flow", "type": "diagram", "title": "서버 · 앱 흐름"},
        {"key": "design", "type": "text", "title": "디자인"},
        {"key": "problem-cause", "type": "text", "title": "증상과 원인", "repeat": True, "named": True},
        {"key": "problem-fixes", "type": "table", "title": "수정안", "columns": ["수정안", "바꾸는 곳", "장점", "단점"], "repeat": True, "named": True, "unique": True},
        {"key": "problem-pick", "type": "text", "title": "추천", "repeat": True, "named": True},
    ],
    "grill": [
        {"key": "cases", "type": "cases", "title": "", "repeat": True},
    ],
    "tasks": [
        {"key": "routes", "type": "routes", "title": "화면 경로"},
        {"key": "phase", "type": "checklist", "title": "", "repeat": True},
    ],
    "verify": [
        {"key": "states", "type": "checklist", "title": "화면 밖 상태 확인"},
        {"key": "bugs", "type": "checklist", "title": "버그"},
    ],
    "done": [
        {"key": "pr", "type": "checklist", "title": "PR 전"},
        {"key": "requests", "type": "table", "title": "서버 · 기획에 요청할 것", "columns": ["받는 쪽", "요청", "근거"]},
    ],
    "release": [
        {"key": "deploy", "type": "checklist", "title": "배포"},
    ],
}
ROW_LABELS = ("파일", "SOT", "재사용", "패턴", "결정", "blocker", "증상", "재현", "원인", "테스트", "실패 커밋")
SCOPE_VALUES = ("함", "안 함", "질문")
MAX_CONCLUSION = 5
SOT_REF = re.compile(r"^(?:[\w-]+/)?[SX]\d+$")

TITLES = {
    "plan": {"기획서 발췌": "sources", "사람과 정한 것": "sources", "인용": "sources", "범위": "scope",
             "지금 구조": "now", "서버 · 앱 흐름": "flow", "디자인": "design"},
    "verify": {"화면 밖 상태 확인": "states", "버그": "bugs"},
    "done": {"PR 전": "pr", "서버 · 기획에 요청할 것": "requests"},
    "release": {"배포": "deploy"},
}
EMPTY = {"", "없어요", "없음", "없습니다", "-", "—"}


def slot_of(stage, key):
    return next((s for s in SLOTS.get(stage, []) if s["key"] == key), None)


def plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", str(html or ""))).strip()


def title_of(stage, block):
    """The heading the page shows: the slot's own, a Phase's own, or '<problem> · <slot>'."""
    s = slot_of(stage, block.get("slot"))
    if not s:
        return block.get("title", "")
    if s["key"] in ("phase", "cases"):
        return block.get("title", "")
    if s.get("named"):
        return f"{block.get('name', '')} · {s['title']}"
    return s["title"]


def columns_of(stage, block):
    s = slot_of(stage, block.get("slot"))
    return list(s["columns"]) if s and s.get("columns") else list(block.get("columns") or [])


def ordered(stage, blocks):
    """Blocks in slot order; a problem's three slots stay together, in the order the problems appear."""
    keys = [s["key"] for s in SLOTS.get(stage, [])]
    names = []
    for b in blocks:
        if b.get("name") and b["name"] not in names:
            names.append(b["name"])

    def rank(pair):
        i, b = pair
        k = b.get("slot")
        if k not in keys:
            return (len(keys) + 1, 0, i)
        s = slot_of(stage, k)
        if s.get("named"):
            first = min(keys.index(x["key"]) for x in SLOTS[stage] if x.get("named"))
            return (first, names.index(b["name"]) if b.get("name") in names else 0, keys.index(k), i)
        return (keys.index(k), 0, i)

    return [b for _, b in sorted(enumerate(blocks), key=rank)]


def infer(stage, block):
    """The slot an earlier, free-titled block belongs to; "drop" for an empty placeholder; None when it
    needs a person's (or Claude's) look."""
    t = block.get("type")
    if t == "checklist" and stage == "tasks" and re.fullmatch(r"P\d+", str(block.get("id", ""))):
        return "phase"
    if t == "cases" and stage == "grill":
        return "cases"
    if t == "diagram" and stage == "plan":
        return "flow"
    if t == "routes" and stage == "tasks":
        return "routes"
    key = TITLES.get(stage, {}).get(str(block.get("title", "")).strip())
    if key == "requests" and t == "text":
        return "drop" if plain(block.get("html")) in EMPTY else None
    if key and slot_of(stage, key)["type"] == t:
        return key
    return None


def validate(task):
    out = []
    stages = task.get("stages") or {}
    for key, st in stages.items():
        if not isinstance(st, dict) or is_plugin_key(key):
            continue
        conclusion = st.get("conclusion") or []
        if len(conclusion) > MAX_CONCLUSION:
            out.append(("conclusion-count", f"{key} 결론", f"결론이 {len(conclusion)}줄이에요 — {MAX_CONCLUSION}줄 이하로, 같은 축끼리 묶어요"))
        for i, c in enumerate(conclusion, 1):
            sot = [m.group(1) for m in REF.finditer(str(c)) if SOT_REF.match(m.group(1))]
            if key == "screen" and not sot:
                out.append(("screen-ref", f"screen 결론 {i}", "화면 결론은 정한 SOT 행([[S5]])을 가리켜요 — 기획 결론과 겹치지 않게"))
            if key == "plan" and sot:
                out.append(("plan-ref", f"plan 결론 {i}", "기획 결론이 SOT 행을 가리켜요 — 화면 결론에 두고, 기획 결론은 범위만 말해요"))
        if key not in SLOTS:
            continue
        used = {}
        for n, b in enumerate(st.get("blocks") or [], 1):
            where = f"{key} 블록 {n} '{b.get('title') or b.get('name') or b.get('slot') or b.get('type')}'"
            k = b.get("slot")
            if not k:
                guess = infer(key, b)
                hint = f" — 아마 {guess}" if guess and guess != "drop" else (" — 빈 자리면 지워요" if guess == "drop" else "")
                out.append(("no-slot", where, f"slot이 없어요 ({', '.join(s['key'] for s in SLOTS[key])} 중 하나){hint}"))
                continue
            s = slot_of(key, k)
            if not s:
                out.append(("unknown-slot", where, f"없는 slot '{k}' — {', '.join(x['key'] for x in SLOTS[key])} 중 하나"))
                continue
            if b.get("type") != s["type"]:
                out.append(("slot-type", where, f"slot '{k}'는 {s['type']} 블록이에요"))
                continue
            if s.get("named") and not b.get("name"):
                out.append(("no-name", where, f"slot '{k}'에는 어떤 문제인지 name이 있어야 해요"))
            tag = (k, b.get("name")) if s.get("named") else k
            if not s.get("repeat") and tag in used:
                out.append(("slot-twice", where, f"slot '{k}'가 두 번 나와요 — 같은 분류는 한 블록에 모아요"))
            used[tag] = n
            if s["type"] == "table":
                table(key, s, b, where, out)
            if s["type"] == "checklist":
                for it in b.get("items") or []:
                    for row in it.get("rows") or []:
                        if row and row[0] not in ROW_LABELS:
                            out.append(("row-label", f"{it.get('id', where)}", f"행 라벨 '{row[0]}'는 목록에 없어요 — {' · '.join(ROW_LABELS)}"))
    return out


def table(stage, s, b, where, out):
    cols = s.get("columns") or []
    if b.get("columns") and list(b["columns"]) != cols:
        out.append(("columns", where, f"열은 slot이 정해요 — {' | '.join(cols)} (columns를 지우거나 맞춰요)"))
    seen = set()
    for r, row in enumerate(b.get("rows") or [], 1):
        if len(row) != len(cols):
            out.append(("cells", f"{where} {r}행", f"칸이 {len(row)}개예요 — {' | '.join(cols)} {len(cols)}칸"))
            continue
        first = plain(row[0])
        if s.get("unique") and first in seen:
            out.append(("row-twice", f"{where} {r}행", f"'{first}' 행이 두 번 나와요 — 한 행에 모아요"))
        seen.add(first)
        if s["key"] == "scope" and plain(row[1]) not in SCOPE_VALUES:
            out.append(("scope-value", f"{where} {r}행", f"'이 작업' 칸은 {' / '.join(SCOPE_VALUES)} 중 하나"))


def expand(task):
    """The task as the page reads it: each core stage's blocks in slot order, with the slot's title,
    sub line and columns filled in. The JSON on disk keeps only the slot key and the data."""
    for key, st in (task.get("stages") or {}).items():
        if key not in SLOTS or not isinstance(st, dict) or not st.get("blocks"):
            continue
        out = []
        for b in ordered(key, st["blocks"]):
            s = slot_of(key, b.get("slot"))
            if s:
                b = dict(b)
                b["title"] = title_of(key, b)
                if s.get("sub") and not b.get("sub"):
                    b["sub"] = s["sub"]
                if s.get("columns"):
                    b["columns"] = list(s["columns"])
            out.append(b)
        st["blocks"] = out
    return task
