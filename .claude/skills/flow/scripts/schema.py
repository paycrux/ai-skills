"""The document format, fixed before any data is collected.

Every block of a core stage fills one slot. A slot fixes the block's type, its title on the page, its
table columns and where it sits; a slot that is not `repeat` holds one block, so one kind of content is
never split across two blocks. Checklist item rows take labels from one closed list. The page draws
slots in the order listed here. Own stages (`<id>:<key>`) stay free-form.

A task type may replace a stage's slots (TYPE_SLOTS): an integration test (통합 테스트) records targets,
results, findings and scenarios, not the screens and Phases of a feature. A slot can also carry what the
page needs to draw every document of that kind the same way: `part` (the group heading it sits under),
`widths` and `minWidth` (column ratio, and a width under which the table scrolls sideways), `groups`
(a header over several columns), `rowIds` (each first cell is an ID other places link to), `verdicts`
(columns that hold one value from a fixed list, drawn as a badge), `code` (columns whose header already
says the cell is a command, path or file, so a bare one needs no label), `minor` (a small table title under
a group heading), `group` (blocks of a repeat slot carry a `name` drawn once as a heading above them),
`partSub` (a text block drawn as the lead under its part heading) and `titled` (each block keeps its own
title, for a slot that repeats per group).

validate(task) -> [(kind, where, message)]; infer(stage, block, kind) -> slot key | "drop" | None."""

import re

from model import QA_TYPE, REF, is_plugin_key

SLOTS = {
    "plan": [
        {"key": "sources", "type": "quote", "title": "근거 문장", "sub": "기획서 · 대화에서 그대로 옮긴 문장, 출처마다 한 묶음"},
        {"key": "scope", "type": "table", "title": "범위", "columns": ["항목", "이 작업", "근거"], "unique": True},
        {"key": "now", "type": "table", "title": "지금 구조", "columns": ["영역", "지금", "바꾸는 것", "근거"], "unique": True},
        {"key": "flow", "type": "diagram", "title": "서버 · 앱 흐름"},
        {"key": "design", "type": "table", "title": "디자인", "columns": ["화면", "링크", "이미지"], "widths": [1, 2, 3], "images": [2]},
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
    # 05 is the PR as it was opened: its sections, then the implemented screens (GitHub attachment URLs, so the
    # images show here too). The D checklist is the gate and folds into a closed section at the bottom.
    "done": [
        {"key": "changes", "type": "text", "part": "구현사항", "title": "", "repeat": True, "titled": "optional"},
        {"key": "notes", "type": "text", "title": "특이사항"},
        {"key": "review", "type": "text", "title": "핵심 리뷰 포인트"},
        {"key": "screens", "type": "table", "title": "구현 화면", "columns": ["화면", "전", "후"], "widths": [1, 3, 3], "images": [1, 2]},
        {"key": "requests", "type": "table", "title": "서버 · 기획에 요청할 것", "columns": ["받는 쪽", "요청", "근거"]},
        {"key": "pr", "type": "checklist", "title": "완료 점검", "gate": True},
    ],
    "release": [
        {"key": "deploy", "type": "checklist", "title": "배포"},
    ],
}
VERDICT = {"Pass": "done", "Partial": "v-partial", "Fail": "v-fail", "Blocked": "v-blocked", "N/T": "out", "N/A": "to"}
FINDING = {"결함": "v-fail", "확인 필요": "out", "환경 이슈": "to"}
QA_RESULT = ["ID", "iOS", "Android", "화면과 진입", "사전 조건", "단계", "기대 결과", "iOS", "Android"]
# The labelled rows an integration test's verify conclusion table carries, in this order (the v1.0.102 form).
TYPE_CONCLUSION = {QA_TYPE: {"verify": ("상태", "목표", "검증 환경", "달성", "링크")}}
TYPE_SLOTS = {
    QA_TYPE: {
        "plan": [
            {"key": "targets", "type": "table", "title": "대상 머지", "columns": ["커밋", "PR", "Jira", "내용", "시나리오 묶음", "시나리오 수"]},
            {"key": "basis", "type": "table", "title": "근거로 읽은 것", "columns": ["근거", "읽은 방법", "쓴 곳"], "code": [1], "unique": True},
            {"key": "env", "type": "table", "title": "환경", "columns": ["항목", "값", "근거"], "code": [2], "unique": True},
            {"key": "build", "type": "table", "title": "빌드와 실행", "columns": ["구분", "명령", "설명"], "code": [1]},
        ],
        "verify": [
            {"key": "tally", "type": "text", "part": "결과", "title": "판정 집계"},
            {"key": "verdicts", "type": "table", "part": "결과", "title": "기능별 판정", "columns": ["묶음", "기능", "시나리오 수", "iOS", "Android"], "unique": True},
            {"key": "open", "type": "table", "part": "결과", "title": "끝까지 확인하지 못한 시나리오", "columns": ["ID", "화면과 진입", "iOS", "Android"], "unique": True},
            {"key": "legend", "type": "table", "part": "결과", "title": "판정과 문제 구분", "columns": ["표시", "뜻"], "unique": True},
            {"key": "findings", "type": "table", "part": "문제", "title": "", "repeat": True, "titled": True, "columns": ["ID", "문제", "재현", "시나리오", "구분"],
             "widths": [0.5, 4, 3, 0.5, 2], "rowIds": True, "verdicts": {4: FINDING}, "unique": True},
            {"key": "criteria", "type": "table", "part": "시나리오 및 결과", "title": "출처와 판정 기준",
             "columns": ["묶음", "PR", "Jira", "기존 flow 문서", "시나리오를 가져온 곳", "판정 기준과 주의", "시나리오별 출처", "Maestro"], "code": [3, 7], "unique": True},
            {"key": "scenarios", "type": "table", "part": "시나리오 및 결과", "title": "", "repeat": True, "titled": True, "columns": QA_RESULT,
             "groups": [{"title": "결과", "from": 1, "span": 2}, {"title": "플랫폼", "from": 7, "span": 2}],
             "widths": [0.7, 0.8, 0.8, 2, 2, 2, 2, 3.2, 3.2], "minWidth": 1700, "rowIds": True, "verdicts": {1: VERDICT, 2: VERDICT}, "unique": True},
            {"key": "method", "type": "text", "part": "테스트 방법론", "title": "", "partSub": True},
            {"key": "env", "type": "table", "part": "테스트 방법론", "title": "부록 A. 테스트 환경", "columns": ["항목", "iOS", "Android"], "unique": True},
            {"key": "devices", "type": "table", "part": "테스트 방법론", "title": "부록 B. 실기기가 필요한 시나리오", "columns": ["ID", "시나리오", "실기기가 필요한 이유", "시뮬레이터 대체"], "unique": True},
            {"key": "appendix", "type": "table", "part": "테스트 방법론", "title": "", "repeat": True, "titled": True, "named": True, "group": True, "minor": True},
        ],
    },
}
ROW_LABELS = ("의도", "결정", "파일", "SOT", "재사용", "패턴", "테스트", "실패 커밋", "증상", "재현", "원인", "blocker", "stub")
SCOPE_VALUES = ("함", "안 함", "질문")
MAX_CONCLUSION = 5
SOT_REF = re.compile(r"^(?:[\w-]+/)?[SX]\d+$")

TITLES = {
    "plan": {"기획서 발췌": "sources", "사람과 정한 것": "sources", "인용": "sources", "범위": "scope",
             "지금 구조": "now", "서버 · 앱 흐름": "flow", "디자인": "design"},
    "verify": {"화면 밖 상태 확인": "states", "버그": "bugs"},
    "done": {"PR 전": "pr", "완료 점검": "pr", "서버 · 기획에 요청할 것": "requests"},
    "release": {"배포": "deploy"},
}
EMPTY = {"", "없어요", "없음", "없습니다", "-", "—"}


def slots(stage, kind=None):
    """The slots of one stage for a task of this type (`type` in the task JSON)."""
    return TYPE_SLOTS.get(kind, {}).get(stage, SLOTS.get(stage, []))


def slotted(stage, kind=None):
    return stage in SLOTS or stage in TYPE_SLOTS.get(kind, {})


def slot_of(stage, key, kind=None):
    return next((s for s in slots(stage, kind) if s["key"] == key), None)


def plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", str(html or ""))).strip()


def title_of(stage, block, kind=None):
    """The heading the page shows: the slot's own, a Phase's own, or '<problem> · <slot>'."""
    s = slot_of(stage, block.get("slot"), kind)
    if not s:
        return block.get("title", "")
    if s["key"] in ("phase", "cases") or s.get("titled"):
        return block.get("title", "")
    if s.get("named"):
        return f"{block.get('name', '')} · {s['title']}"
    return s["title"]


def columns_of(stage, block, kind=None):
    s = slot_of(stage, block.get("slot"), kind)
    return list(s["columns"]) if s and s.get("columns") else list(block.get("columns") or [])


def ordered(stage, blocks, kind=None):
    """Blocks in slot order; a problem's three slots stay together, in the order the problems appear."""
    keys = [s["key"] for s in slots(stage, kind)]
    names = []
    for b in blocks:
        if b.get("name") and b["name"] not in names:
            names.append(b["name"])

    def rank(pair):
        i, b = pair
        k = b.get("slot")
        if k not in keys:
            return (len(keys) + 1, 0, i)
        s = slot_of(stage, k, kind)
        if s.get("named"):
            first = min(keys.index(x["key"]) for x in slots(stage, kind) if x.get("named"))
            return (first, names.index(b["name"]) if b.get("name") in names else 0, keys.index(k), i)
        return (keys.index(k), 0, i)

    return [b for _, b in sorted(enumerate(blocks), key=rank)]


TYPE_TITLES = {
    QA_TYPE: {
        "plan": {"대상 머지": "targets", "근거로 읽은 것": "basis", "환경": "env", "빌드와 실행": "build"},
        "verify": {"판정 집계": "tally", "기능별 판정": "verdicts", "끝까지 확인하지 못한 시나리오": "open", "판정과 문제 구분": "legend",
                   "Android": "findings", "iOS": "findings", "두 플랫폼 공통": "findings", "환경 이슈": "findings",
                   "출처와 판정 기준": "criteria", "부록 A. 테스트 환경": "env", "부록 B. 실기기가 필요한 시나리오": "devices"},
    },
}


def infer(stage, block, kind=None):
    """The slot an earlier, free-titled block belongs to; "drop" for an empty placeholder; None when it
    needs a person's (or Claude's) look."""
    t = block.get("type")
    if kind in TYPE_SLOTS and stage in TYPE_SLOTS[kind]:
        title = str(block.get("title", "")).strip()
        if t == "part":
            return "method" if plain(block.get("sub")) and slot_of(stage, "method", kind) else "drop"
        if t == "text" and re.match(r"^부록 [A-Z]\.", title) and not plain(block.get("html")):
            return "drop"  # an appendix heading: the page draws it from the tables' name
        if t == "table" and block.get("minor"):
            return "appendix" if slot_of(stage, "appendix", kind) else None
        key = TYPE_TITLES[kind].get(stage, {}).get(title)
        if not key and t == "table":
            key = next((x["key"] for x in slots(stage, kind) if x.get("columns") and x.get("titled")
                        and list(block.get("columns") or []) == x["columns"]), None)
        s = slot_of(stage, key, kind) if key else None
        return key if s and s["type"] == t else None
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
    kind = task.get("type")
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
        shape = TYPE_CONCLUSION.get(kind, {}).get(key)
        if shape and st.get("status") != "wait":
            labels = [plain(x) for x in re.findall(r"<tr>\s*<td>\s*<b>(.*?)</b>\s*</td>", " ".join(map(str, conclusion)))]
            rest = iter(labels)
            if not all(any(x == want for x in rest) for want in shape):
                out.append(("conclusion-shape", f"{key} 결론", f"{kind} 결론은 {' · '.join(shape)} 행을 이 순서로 가진 표예요 (라벨은 <b>로) — 지금 {', '.join(labels[:8]) or '표 없음'}"))
        if not slotted(key, kind):
            continue
        keys = ", ".join(x["key"] for x in slots(key, kind))
        used = {}
        for n, b in enumerate(st.get("blocks") or [], 1):
            where = f"{key} 블록 {n} '{b.get('title') or b.get('name') or b.get('slot') or b.get('type')}'"
            k = b.get("slot")
            if not k:
                guess = infer(key, b, kind)
                hint = f" — 아마 {guess}" if guess and guess != "drop" else (" — 빈 자리면 지워요" if guess == "drop" else "")
                out.append(("no-slot", where, f"slot이 없어요 ({keys} 중 하나){hint}"))
                continue
            s = slot_of(key, k, kind)
            if not s:
                out.append(("unknown-slot", where, f"없는 slot '{k}' — {keys} 중 하나"))
                continue
            if b.get("type") != s["type"]:
                out.append(("slot-type", where, f"slot '{k}'는 {s['type']} 블록이에요"))
                continue
            if s.get("titled") is True and not b.get("title"):
                out.append(("no-title", where, f"slot '{k}'는 묶음마다 반복해요 — 블록마다 title(묶음 이름)을 적어요"))
            if s.get("named") and not b.get("name"):
                out.append(("no-name", where, f"slot '{k}'는 묶음(문제, 확인 방법)마다 반복해요 — 블록마다 name을 적어요"))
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


TABLE_OPTIONS = ("widths", "minWidth", "groups", "rowIds", "verdicts", "code", "minor", "images")


def first_line(cell):
    return plain(re.split(r"<br\s*/?>", str(cell or ""), maxsplit=1)[0])


def table(stage, s, b, where, out):
    cols = s.get("columns") or list(b.get("columns") or [])
    if s.get("columns") and b.get("columns") and list(b["columns"]) != cols:
        out.append(("columns", where, f"열은 slot이 정해요 — {' | '.join(cols)} (columns를 지우거나 맞춰요)"))
    if not cols:
        out.append(("columns", where, "이 slot은 열을 블록이 정해요 — columns를 적어요"))
    # A slot without fixed columns leaves which columns hold code to the block.
    own = [o for o in TABLE_OPTIONS if o in b and not (o == "code" and not s.get("columns"))]
    if own:
        out.append(("slot-option", where, f"{', '.join(own)}는 slot이 정해요 — 블록에서 지워요 (같은 칸의 표는 문서가 달라도 같은 모양)"))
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
        for c, allowed in (s.get("verdicts") or {}).items():
            if first_line(row[c]) not in allowed:
                out.append(("verdict-value", f"{where} {r}행", f"'{cols[c]}' 칸 첫 줄은 {' / '.join(allowed)} 중 하나예요 — 지금 '{first_line(row[c])}'"))


def expand(task):
    """The task as the page reads it: each core stage's blocks in slot order, with the slot's title,
    sub line and columns filled in. The JSON on disk keeps only the slot key and the data."""
    kind = task.get("type")
    for key, st in (task.get("stages") or {}).items():
        if not slotted(key, kind) or not isinstance(st, dict) or not st.get("blocks"):
            continue
        out, part, group = [], None, None
        for b in ordered(key, st["blocks"], kind):
            s = slot_of(key, b.get("slot"), kind)
            if s:
                b = dict(b)
                b["title"] = title_of(key, b, kind)
                if s.get("sub") and not b.get("sub"):
                    b["sub"] = s["sub"]
                if s.get("columns"):
                    b["columns"] = list(s["columns"])
                for o in TABLE_OPTIONS:
                    if o in s:
                        b[o] = s[o]
                if s.get("part") and s["part"] != part:
                    out.append({"type": "part", "title": s["part"]})
                    group = None
                part = s.get("part")
                if s.get("partSub") and out and out[-1].get("type") == "part":
                    # The group's own lead text sits under its heading instead of as a block.
                    out[-1]["sub"] = plain(b.get("html"))
                    continue
                if s.get("group") and b.get("name") != group:
                    out.append({"type": "group", "title": b.get("name", "")})
                    group = b.get("name")
            out.append(b)
        st["blocks"] = out
    return task
