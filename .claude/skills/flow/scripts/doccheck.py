"""Document rules a pattern can see in a task's JSON: MECE classification (nothing said twice, nothing
split that belongs together, nothing left out) and the pattern-shaped writing rules of rules/writing.md.

task_problems(task) -> [(kind, where, message)]. flow.py check turns them into problems for a live task
and notes for a finished one (`--strict` fails on those too)."""

import itertools
import re

from model import QA_TYPE, REF, decision_lines, decision_text

FILLER = ("전반적으로", "등을 개선", "안정성 향상", "가독성 향상", "코드 정리", "리팩터링 진행", "로직 수정", "기능 보완")
EMPTY = {"", "없어요", "없음", "없습니다", "해당 없음", "-", "—", "–"}
TILDE = re.compile(r"\d\s*~\s*\d")
ROT = re.compile(r"(?<![\w\[])(?:문제|목표)\s*\d+(?!\d|\s*[개건번])|\bPhase\s*\d+(?!\d|\s*개)")
DATE_LEAD = re.compile(r"^\s*\d{4}-\d{2}-\d{2}")
BLOCK_ID = re.compile(r"^([PDVBC]\d+)(?:-[A-Za-z0-9]+)?$")
NESTED = re.compile(r"<(table|small|h[1-6])\b", re.I)
SENTENCE_END = re.compile(r"(?:다|요|음|함|됨|임)\.(?=\s|$)|[.!?](?=\s)")
LABEL = re.compile(r"^\s*([^:<>]{1,20}):\s")
SIMILAR = 0.6
MIN_CHARS = 12


def plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", str(html or ""))).strip()


def squash(text):
    """Text reduced to what two sentences share when they say the same thing."""
    text = REF.sub("", plain(text))
    return re.sub(r"[\s·,.()'\"“”‘’:;—–\-→!?]", "", text)


def dice(a, b):
    x = {a[i:i + 2] for i in range(len(a) - 1)}
    y = {b[i:i + 2] for i in range(len(b) - 1)}
    return 2 * len(x & y) / (len(x) + len(y)) if x and y else 0.0


def bare_identifier(cell):
    s = str(cell or "")
    if "<code>" not in s:
        return False
    rest = REF.sub("", re.sub(r"<code>.*?</code>", "", s))
    return not re.sub(r"[\s,·/→()\-–—:+]", "", plain(rest))


def local_blocks(text):
    out = set()
    for m in REF.finditer(str(text or "")):
        b = BLOCK_ID.match(m.group(1))
        if b:
            out.add(b.group(1))
    return out


def prose_units(task):
    """(where, text) for every sentence Claude wrote. Quotes and a person's own words are left out —
    they are kept verbatim."""
    for i, it in enumerate(task.get("intent") or [], 1):
        yield f"의도 {i}", it.get("text", "")
        yield f"의도 {i} 근거", it.get("basis", "")
    for i, f in enumerate(task.get("followUps") or [], 1):
        yield f"후속 수정 {i}", f.get("text", "")
    for key, st in (task.get("stages") or {}).items():
        if not isinstance(st, dict):
            continue
        yield f"{key} 요약", st.get("summary", "")
        for i, c in enumerate(st.get("conclusion") or [], 1):
            yield f"{key} 결론 {i}", c
        for b in st.get("blocks") or []:
            name = f"{key} {b.get('title') or b.get('type')}"
            yield f"{name} 부제", b.get("sub", "")
            if b.get("type") == "text":
                yield name, b.get("html", "")
            elif b.get("type") == "table":
                for r, row in enumerate(b.get("rows") or [], 1):
                    for c in row:
                        yield f"{name} {r}행", c
            elif b.get("type") == "checklist":
                for it in b.get("items") or []:
                    yield it.get("id", name), it.get("title", "")
                    for row in it.get("rows") or []:
                        if len(row) >= 2:
                            yield f"{it.get('id', name)} {row[0]}", row[1]
        for r in st.get("rounds") or []:
            for q in r.get("questions") or []:
                tag = f"{r.get('id')}-{q.get('id')}"
                for field in ("title", "intent", "recommendation", "body"):
                    yield f"{tag} {field}", q.get(field, "")
                for n, line in enumerate(decision_lines(q.get("decision"))):
                    yield f"{tag} decision{'' if not n else f' {n + 1}'}", line
                applied = q.get("appliedTo") or []
                yield f"{tag} 반영한 곳", " ".join(applied) if isinstance(applied, list) else applied
                rs = q.get("reason") or {}
                if rs.get("by") != "user":
                    yield f"{tag} reason", rs.get("text", "")


def statement_units(task):
    """(where, text) for every place a fact can be stated — the candidates for saying it twice."""
    for key, st in (task.get("stages") or {}).items():
        if not isinstance(st, dict):
            continue
        for i, c in enumerate(st.get("conclusion") or [], 1):
            yield f"{key} 결론 {i}", c, None
        for b in st.get("blocks") or []:
            name = f"{key} {b.get('title') or b.get('type')}"
            if b.get("type") == "text":
                yield name, b.get("html", ""), None
            elif b.get("type") == "table":
                # Command and image columns hold names and addresses, not statements.
                code = set(b.get("code") or []) | set(b.get("images") or [])
                for r, row in enumerate(b.get("rows") or [], 1):
                    yield f"{name} {r}행", " ".join(str(c) for i, c in enumerate(row) if i and i not in code), f"{key}/{id(b)}"
            elif b.get("type") == "checklist":
                for it in b.get("items") or []:
                    for n, row in enumerate(r for r in it.get("rows") or [] if r and r[0] == "결정"):
                        yield f"{it.get('id')} 결정{'' if not n else f' {n + 1}'}", row[1], None
        for r in st.get("rounds") or []:
            for q in r.get("questions") or []:
                if q.get("decision"):
                    yield f"{r.get('id')}-{q.get('id')} 결정", decision_text(q["decision"]), None


def writing(task, out):
    for where, text in prose_units(task):
        p = plain(text)
        if not p:
            continue
        if TILDE.search(p):
            out.append(("tilde", where, "범위에 ~를 썼어요 — 1–2처럼 – 로 써요 (슬랙 · 깃허브에서 ~는 취소선이 돼요)"))
        if ROT.search(REF.sub("", p)):
            out.append(("rot-label", where, "번호로 다른 항목을 가리켜요(문제 3, Phase 6) — 순서가 바뀌면 틀려요. [[ID]]나 이름으로 써요"))
        if any(w in p for w in FILLER):
            out.append(("filler", where, "정보 없는 말(안정성 향상, 코드 정리 …)이 있어요 — 무엇이 어떻게 바뀌었는지로 써요"))
    for i, f in enumerate(task.get("followUps") or [], 1):
        if DATE_LEAD.match(plain(f.get("text"))):
            out.append(("followup-date", f"후속 수정 {i}", "글이 날짜로 시작해요 — 날짜는 date 칸에 이미 있어요"))


def exclusive(task, out):
    stages = task.get("stages") or {}
    for key, st in stages.items():
        if not isinstance(st, dict):
            continue
        cols = {}
        for b in st.get("blocks") or []:
            name = f"{key} {b.get('title') or b.get('type')}"
            if b.get("type") == "quote":
                order = [q.get("source", "") for q in b.get("items") or []]
                groups = [s for s, _ in itertools.groupby(order)]
                for s in sorted({s for s in groups if groups.count(s) > 1}):
                    out.append(("quote-split", name, f"출처 '{s}'가 떨어진 두 묶음으로 나와요 — 같은 출처는 한 묶음으로 모아요"))
            if b.get("type") == "table":
                sig = tuple(b.get("columns") or [])
                # A slot that repeats per group (one scenario table per feature) shares its columns by design.
                if b.get("name"):
                    pass
                elif sig in cols and not (b.get("slot") and cols[sig][1] == b.get("slot")):
                    out.append(("same-columns", name, f"'{cols[sig][0]}'와 열이 같아요 — 같은 분류면 한 표로 합치고, 첫 열로 나눠요"))
                elif sig not in cols:
                    cols[sig] = (b.get("title", ""), b.get("slot"))
                cell_rules(name, b, out)
                code = set(b.get("code") or [])
                for r, row in enumerate(b.get("rows") or [], 1):
                    for c in [x for i, x in enumerate(row) if i and i not in code]:
                        if bare_identifier(c):
                            out.append(("bare-id", f"{name} {r}행", f"식별자만 있는 칸({plain(c)}) — 어디의 무엇인지 앞에 붙여요 (예: 데몬 MCP 서버 <code>…</code>)"))
            if b.get("type") == "text" and plain(b.get("html")) in EMPTY:
                out.append(("empty-block", name, "내용이 없는 블록이에요 — 지워요"))
        for i, c in enumerate(st.get("conclusion") or [], 1):
            # An integration test's conclusion is the labelled table of its form (schema.TYPE_CONCLUSION).
            if NESTED.search(str(c or "")) and task.get("type") != QA_TYPE:
                out.append(("cell-nest", f"{key} 결론 {i}", "결론 줄 안에 표 · 작은 글씨 · 제목이 있어요 — \"라벨: 값\" 한 줄씩으로 써요"))
            blocks = local_blocks(c)
            if len(blocks) >= 3:
                out.append(("packed", f"{key} 결론 {i}", f"결론 한 줄이 블록 {len(blocks)}개({', '.join(sorted(blocks))})를 담아요 — 한 줄에 한 사실로 나눠요"))
    # Rows of one table share their shape by design; only statements in different places are compared.
    units = [(w, squash(t), g) for w, t, g in statement_units(task)]
    for (wa, a, ga), (wb, b, gb) in itertools.combinations(units, 2):
        if ga and ga == gb:
            continue
        if min(len(a), len(b)) >= MIN_CHARS and dice(a, b) >= SIMILAR:
            out.append(("duplicate", wb, f"'{wa}'와 같은 말이에요 — 한 곳에만 쓰고 다른 곳은 [[ID]]로 가리켜요"))


def cell_rules(name, b, out):
    """No hierarchy inside a cell (a small grey label, a table, a heading), no column name repeated as a
    label inside its own cell, no prose: a cell is one fact per line."""
    cols = [str(c) for c in b.get("columns") or []]
    for r, row in enumerate(b.get("rows") or [], 1):
        for i, c in enumerate(row):
            text = str(c or "")
            col = cols[i] if i < len(cols) else ""
            if NESTED.search(text):
                out.append(("cell-nest", f"{name} {r}행 {col}", "칸 안에 표 · 작은 글씨 · 제목이 있어요 — 칸 안에 위계를 만들지 않고 \"라벨: 값\" 평문 줄로 써요"))
            for line in re.split(r"<br\s*/?>|<li>", text):
                p = plain(REF.sub(lambda m: m.group(1), line))
                m = LABEL.match(p)
                if col and m and m.group(1).strip() == col:
                    out.append(("cell-label", f"{name} {r}행 {col}", f"칸 안에서 열 이름 '{col}'을 라벨로 되풀이해요 — 라벨을 지워요"))
                if len(SENTENCE_END.findall(p)) >= 3:
                    out.append(("cell-prose", f"{name} {r}행 {col}", "한 줄에 문장 세 개 이상을 이었어요 — 한 줄에 사실 하나로 나눠요"))
                    break


def exhaustive(task, out):
    st = (task.get("stages") or {}).get("tasks")
    if not isinstance(st, dict) or st.get("status") == "wait":
        return
    cited = set().union(*(local_blocks(c) for c in st.get("conclusion") or [])) if st.get("conclusion") else set()
    for b in st.get("blocks") or []:
        if b.get("type") != "checklist":
            continue
        bid = b.get("id", "")
        if st.get("conclusion") and BLOCK_ID.match(bid) and bid not in cited:
            out.append(("uncovered", "tasks 결론", f"결론이 [[{bid}]] {b.get('title', '')}를 다루지 않아요 — 결론만 읽어도 모든 Phase가 보여야 해요"))
        tests = b.get("tests") if isinstance(b.get("tests"), dict) else {}
        build = [it for it in b.get("items") or [] if not str(it.get("id", "")).endswith("-V")]
        if st.get("status") != "done" and build and not (plain(tests.get("core")) and tests.get("items")):
            out.append(("no-tests", bid, "테스트 계획이 없어요 — Phase의 tests에 핵심 테스트(core)와 테스트 항목(items)을 적어요. 문서만 바꾸는 Phase는 통과해야 할 점검 명령을 적어요"))
        for it in b.get("items") or []:
            if str(it.get("id", "")).endswith("-V"):
                continue
            labels = [r[0] for r in it.get("rows") or [] if r]
            if st.get("status") != "done" and "의도" not in labels:
                out.append(("no-intent", it.get("id", ""), "의도가 없어요 — 제목 아래 '의도' 행에 이 구현으로 이루려는 목적과 질문에서 정한 것을 적어요"))
            files = [plain(r[1]) for r in it.get("rows") or [] if len(r) >= 2 and r[0] == "파일"]
            if files and all(f in EMPTY for f in files):
                out.append(("no-file", it.get("id", ""), "파일이 없는 항목이에요 — 검증(P<n>-V)과 같은 일이면 합치고, 아니면 바꿀 파일을 적어요"))


def task_problems(task):
    out = []
    exclusive(task, out)
    exhaustive(task, out)
    writing(task, out)
    return out
