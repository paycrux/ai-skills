"""Set up, render and check /flow documents.

    python3 flow.py find <docs> [--node ID] [--name TEXT] [--path PATH]
    python3 flow.py domain <docs> <domain-id> --title "..." [--kind screens|components] [--figma "..."] [--node ID]... [--path PATH]...
    python3 flow.py task <docs>/<domain> <task-id> --title "..." [--type "..."] [--stages plan,screen,tasks]
    python3 flow.py add <docs>/<domain>/tasks/<task>.json <stage>...
    python3 flow.py build <docs>                            write every HTML page from the JSON
    python3 flow.py pull <docs> [--clipboard]               answers the person typed in the pages → JSON ("by": "user")
    python3 flow.py brief <docs>/<domain>/tasks/<task>.json [--stage KEY]   what Claude reads to resume
    python3 flow.py changes <docs | docs/domain>            what the person changed ("by": "user")
    python3 flow.py clear <file.json> [--id ID]...            drop "by": "user" once handled
    python3 flow.py check <docs | docs/domain> [--strict]   --strict also fails on a finished task's document rules
    python3 flow.py export <docs>/<domain>/tasks/<task>.json --to plan|backend --format html|md [-o FILE] [--copy]
    python3 flow.py migrate <docs> [--apply] [--v1 <old-task-dir> --domain ID [--title "..."] [--keep]]
    python3 flow.py merge-xml <base.xml> <expanded.xml>... -o <out.xml>
    python3 flow.py routes <task.json> [--src DIR]          route · sheet rows for the files the task names (task route map)
    python3 flow.py open <page.html>                        build, then open the page in the OS default browser
    python3 flow.py current [<dir>]                         the flow task whose branch is the checked-out one (session start)
    python3 flow.py log <docs> --file PATH... -m "..." [--sha SHA] [--task ID]   one follow-up line on the finished task that covers the files a commit changed
    python3 flow.py verify <task.json> [--cmd CMD]... [--agent claude|codex] a read-only checker in a fresh context writes <domain>/verify/<task>.json
    python3 flow.py prune <task.json>                       a finished task keeps conclusions and decisions only (run when its last stage turns done)
    python3 flow.py feature <docs> <feature-id> --title "..." --root BRANCH [--prd URL]   a feature document skeleton
    python3 flow.py start <docs>/features/<id>/feature.json [--row KEY]... [--approve] [--dry-run]
    python3 flow.py jira <task.json> start|done [--dry-run]  walk the Jira issue one transition at a time; done also comments
    python3 flow.py workflow [<docs>]                       the stages and own extensions this person works with ($FLOW_HOME/config.json); exit 1 on a bad setting
    python3 flow.py run <docs> <name> [--task <task.json>]   run one of the person's own commands (commands in $FLOW_HOME/config.json)

Layout:

    <docs>/index.html            every domain (generated)
    <docs>/features/<id>/        feature.json, prd.md snapshot, issues/*.md, index.html (generated)
    <docs>/<domain>/
      domain.json                title, figma, nodes, paths, links
      screens.json               SOT map of the domain's screens (markers S1…, off-screen states X1…)
      tasks/<task-id>.json       one per task: stages plan · screen · grill · tasks · verify · done · release · <id>:<key> (own stages)
      images/                    Figma screenshots and structure XML
      diagrams/                  Archify flow diagrams (<task>-<slug>.json + .html), shown by "diagram" blocks
      index.html                 domain page: tasks + SOT map (generated)
      <task-id>/                 index.html + 01-plan.html … 05-done.html (generated)
        share/                   copies to send outside, written only by flow.py export (generated)

Everything else under <docs> is legacy: listed on the root page, never written.
Standard library only, Python 3.9+.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from datetime import date
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import browser  # noqa: E402
import copy  # noqa: E402
import doccheck  # noqa: E402
import schema  # noqa: E402
import feature as feat  # noqa: E402
import migrate  # noqa: E402
import render  # noqa: E402
import share  # noqa: E402
import workflow  # noqa: E402
from model import (stubs, TASK_TYPES, column_groups, local_row, table_rows, CORE_KEYS, unconfirmed, unconfirmed_line, ITEM_ID, KINDS, REASON_BY, RESERVED_TASK_IDS, STAGE_KEYS, STAGE_TITLE, STATUSES,  # noqa: E402
                   domains_of, finished, frame_boxes, git, is_plugin_key, parse_ref, plain, read_json, scope, stage_skeleton, stages_state,
                   task_files, task_items, task_keys, task_state, walk_refs, write_json)


def parse_stages(text):
    keys = [k.strip() for k in text.split(",") if k.strip()]
    bad = [k for k in keys if k not in STAGE_KEYS]
    if bad:
        sys.exit(f"없는 단계: {', '.join(bad)} — {' · '.join(STAGE_KEYS)} 중에서")
    return keys


def ordered(stages):
    """Stages in catalog order; an own stage not defined on this machine keeps its place at the end."""
    return {k: stages[k] for k in task_keys({"stages": stages})}


def docs_of(target):
    docs, _ = scope(target)
    return docs


# ---------------------------------------------------------------- domain / task

def cmd_find(args):
    _, doms = scope(args.docs)
    hits = []
    for d in doms:
        info = read_json(d / "domain.json")
        why = []
        if args.node and args.node in (info.get("nodes") or []):
            why.append(f"Figma 노드 {args.node}")
        if args.node and args.node in json.dumps(read_json(d / "screens.json", {}), ensure_ascii=False):
            why.append(f"SOT 맵에 노드 {args.node}")
        if args.name and (args.name in info.get("title", "") or args.name in d.name):
            why.append(f"이름 '{args.name}'")
        if args.path and any(args.path.startswith(p) or p.startswith(args.path) for p in info.get("paths") or []):
            why.append(f"경로 {args.path}")
        if why:
            hits.append((d.name, info.get("title", ""), why))
    if not hits:
        print("맞는 도메인이 없어요 — 새 도메인이면 flow.py domain으로 만들어요")
        return
    for name, title, why in hits:
        print(f"{name} ({title}): {' · '.join(dict.fromkeys(why))}")
    if args.path:
        for name, task, f in tasks_naming(doms, [args.path]):
            print(f"  작업 {name}/{task['id']} ({task.get('title', '')}) — {STATE_WORD[task_state(task)]}: {f}")


STATE_WORD = {"done": "끝남", "now": "진행 중", "ask": "답 대기", "wait": "시작 전"}


def tasks_naming(doms, paths):
    """Tasks whose JSON names one of the paths (or a file under it)."""
    out = []
    for d in doms:
        for f in task_files(d):
            text = f.read_text()
            if any(p.strip().rstrip("/") and p.strip().rstrip("/") in text for p in paths):
                out.append((d.name, json.loads(text), f))
    return out


def cmd_domain(args):
    docs = Path(args.docs)
    root = docs / args.id
    if (root / "domain.json").exists():
        sys.exit(f"이미 있는 도메인이에요: {root} — 작업은 flow.py task로 추가해요")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", args.id) or args.id == feat.FEATURES:
        sys.exit("도메인 ID는 영어 소문자 · 숫자 · 하이픈으로 (예: gift, account-settings)")
    (root / "tasks").mkdir(parents=True, exist_ok=True)
    (root / "images").mkdir(exist_ok=True)
    write_json(root / "domain.json", {"title": args.title, "kind": args.kind, "figma": args.figma or "",
                                      "nodes": args.node or [], "paths": args.path or [], "links": []})
    write_json(root / "screens.json", {"api": "", "base": "", "flows": [], "screens": []})
    print(f"도메인을 만들었어요: {root}")


def cmd_task(args):
    root = Path(args.domain)
    if not (root / "domain.json").exists():
        sys.exit(f"도메인 폴더가 아니에요: {root}")
    path = root / "tasks" / f"{args.id}.json"
    if path.exists():
        sys.exit(f"이미 있는 작업이에요: {path}")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*", args.id) or args.id.lower() in RESERVED_TASK_IDS:
        sys.exit("작업 ID는 지라 키(APP-452)나 짧은 영어 이름(bug-bottom-inset)으로 — tasks · images · index는 쓸 수 없어요")
    stages = {k: stage_skeleton(k, args.type) for k in parse_stages(args.stages)}
    task = {"id": args.id, "title": args.title, "type": args.type,
            "branch": args.branch or git(root, "branch", "--show-current"), "links": [], "stages": stages}
    (root / "tasks").mkdir(exist_ok=True)
    write_json(path, task)
    print(f"작업을 만들었어요: {path} — 단계 {', '.join(stages)}")


def cmd_add(args):
    task = read_json(args.task)
    made = []
    for k in parse_stages(",".join(args.stages)):
        if k not in task["stages"]:
            task["stages"][k] = stage_skeleton(k, task.get("type"))
            made.append(k)
    task["stages"] = ordered(task["stages"])
    write_json(args.task, task)
    print(f"추가했어요: {', '.join(made) if made else '이미 다 있어요'}")


# ---------------------------------------------------------------- build / pull

def cmd_build(args):
    docs = docs_of(args.target)
    server, v1 = migrate.detect(docs)
    site, total, written, removed = render.build(docs)
    print(f"HTML {total}쪽 — 새로 쓴 것 {written}" + (f", 지운 것 {len(removed)}" if removed else ""))
    print(f"열기: {(site.docs / site.root).resolve()}")
    build_commands(docs)
    tracked = tracked_generated(docs)
    if tracked:
        print(f"커밋된 생성물 {len(tracked)}개 — git에서 빼려면 flow.py migrate {docs} --apply")
    if server or v1:
        print("이전 버전 문서가 남아 있어요 — flow.py migrate " + str(docs))


def cmd_export(args):
    path, n, text = share.export(args.task, args.to, args.format, args.out)
    print(f"{share.AUDIENCES[args.to]} 공유본 · {'HTML' if args.format == 'html' else '텍스트'} · 보낼 것 {n}건")
    print(f"파일: {path.resolve()}")
    if args.copy:
        try:
            subprocess.run(["pbcopy"], input=text.encode(), check=True)
            print("클립보드에 복사했어요")
        except (OSError, subprocess.CalledProcessError):
            print("클립보드에 복사하지 못했어요 — 파일을 열어 복사해 주세요")


def cmd_pull(args):
    docs = docs_of(args.target)
    pulled = []
    if args.clipboard:
        parsed = browser.parse_copied(browser.read_clipboard())
        if not parsed:
            sys.exit("클립보드에 flow 답이 없어요 — 페이지에서 '답 복사'를 한 번 더 눌러 주세요")
        d, t, state = parsed
        pulled.append((d, t, state, "클립보드"))
    else:
        for tag, (state, label) in sorted(browser.browser_answers(docs).items()):
            d, t = tag.split("/", 1)
            pulled.append((d, t, state, label))
    if not pulled:
        print("브라우저에 저장된 답이 없어요.\n"
              "- 방금 입력했다면 10초쯤 뒤에 다시 해요 (브라우저가 디스크에 쓰는 데 몇 초 걸려요)\n"
              "- Safari · Firefox에서 입력했다면 페이지의 '답 복사'를 누르게 하고 flow.py pull --clipboard")
        return
    any_change = False
    for d, t, state, label in pulled:
        path = docs / d / "tasks" / f"{t}.json"
        if not path.exists():
            print(f"{d}/{t}: 작업 파일이 없어서 건너뜀 ({label})")
            continue
        task = read_json(path)
        if int(state.get("updatedAt") or 0) <= int(task.get("pulledAt") or 0):
            print(f"{d}/{t}: 이미 반영한 답이에요 ({label})")
            continue
        lines = browser.merge(task, state)
        write_json(path, task)
        print(f"{d}/{t} ← {label}" + ("" if lines else " · 바뀐 것 없음"))
        for line in lines:
            print(f"- {line}")
        any_change = any_change or bool(lines)
    if any_change:
        print(f"\n다음: flow.py changes {docs} → 처리 → clear → build")


# ---------------------------------------------------------------- brief

def stage_line(key, st):
    if key == "grill":
        rounds = st.get("rounds", [])
        open_ = [r["id"] for r in rounds if any(not q.get("decision") for q in r.get("questions", []))]
        if not rounds:
            return "grill: 질문 없음"
        return f"grill: {'열림 ' + ', '.join(open_) if open_ else '모두 결정됨'}"
    return f"{key}: {st.get('status')} · {st.get('summary', '')}"


def brief_head(t):
    stages = t.get("stages", {})
    lines = [f"{t['id']} {t['title']} · {t.get('type', '')} · {t.get('branch', '')}"]
    lines += ["  " + stage_line(k, stages[k]) for k in task_keys(t)]
    if unconfirmed_line(t):
        lines.append(f"  {unconfirmed_line(t)}")
    return lines


def cmd_brief(args):
    t = read_json(args.task)
    stages = t.get("stages", {})
    for line in brief_head(t):
        print(line)
    keys = [args.stage] if args.stage else task_keys(t)
    custom = {c["key"]: c for c in workflow.current()["custom"]}
    for k in keys:
        st = stages.get(k)
        if not st:
            continue
        print(f"\n[{k}]" + (f" {STAGE_TITLE[k]}" if STAGE_TITLE.get(k, k) != k and k not in CORE_KEYS else ""))
        if custom.get(k, {}).get("instructions"):
            print(f"절차: {custom[k]['instructions']}")
        for a in workflow.attach_for(t, workflow.current()["attach"]):
            if a["stage"] == k:
                print(f"붙임 {a['plugin']} · {a['title']}: 절차 {a['instructions']}"
                      + (f" · 모을 값 {', '.join(a['fields'])}" if a["fields"] else "")
                      + f" → stages.{k}.ext.{a['plugin']} (title \"{a['title']}\"도 함께)")
        if k == "grill":
            for r in st.get("rounds", []):
                for q in r.get("questions", []):
                    a = q.get("answer") or {}
                    head = f"{r['id']}-{q['id']} {plain(q.get('title', ''))}"
                    if q.get("decision"):
                        print(f"- {head} → {plain(q['decision'])}")
                    else:
                        print(f"- {head} → 답 대기" + (f" (답 {a.get('choice')})" if a.get("choice") else ""))
            continue
        for c in st.get("conclusion", []):
            print(f"- {plain(c)}")
        if args.stage:
            for b in st.get("blocks", []):
                if b.get("type") == "checklist":
                    print(f"  {b.get('id', '')} {plain(b.get('title', ''))}")
                    for it in b.get("items", []):
                        print(f"    [{'x' if it.get('done') else ' '}] {it['id']} {plain(it.get('title', ''))}")
    marks = len(list(user_marks(t)))
    if marks:
        print(f"\n사람이 바꾼 것 {marks}건 — flow.py changes")


# ---------------------------------------------------------------- changes / clear

def user_marks(node, trail=()):
    if isinstance(node, dict):
        if isinstance(node.get("id"), str):
            trail = trail + (node["id"],)
        if node.get("by") == "user":
            yield trail, node
        for k, v in node.items():
            if k == "reason":
                continue
            if isinstance(v, dict):
                yield from user_marks(v, trail + (k,))
            elif isinstance(v, list):
                for x in v:
                    yield from user_marks(x, trail)


def question_tag(trail):
    r = next((x for x in trail if re.fullmatch(r"R\d+", str(x))), None)
    q = next((x for x in trail if re.fullmatch(r"Q\d+", str(x))), None)
    return f"{r}-{q}" if r and q else None


def find_question(data, tag):
    rid, _, qid = (tag or "").partition("-")
    for r in ((data.get("stages") or {}).get("grill") or {}).get("rounds", []):
        if r.get("id") == rid:
            return next((q for q in r.get("questions", []) if q.get("id") == qid), None)
    return None


def describe(trail, node, data=None):
    where = " ".join(str(t) for t in trail if t != "stages")
    if "choice" in node:
        tag = question_tag(trail) or where
        lines = []
        if node.get("choice") == "unsure":
            lines.append(f"{tag}: '더 설명해줘' — 빠진 설명을 붙여 다음 라운드에서 다시 물어요")
        elif not node.get("choice") and not node.get("note") and not node.get("copy") and not node.get("why"):
            lines.append(f"{tag}: 사람이 답을 지움 — 결정을 되돌릴지 물어요")
        else:
            note = (f" · 문구 \"{node['copy']}\"" if node.get("copy") else "") + (f" · 메모 \"{node['note']}\"" if node.get("note") else "")
            q = find_question(data or {}, tag) or {}
            if node.get("why"):
                why = f" · 이유 \"{node['why']}\" — reason에 by: user로 옮겨요"
            elif node.get("choice") == q.get("recommended", "yes"):
                why = " · 추천대로 고름 — 추천 이유를 reason에 by: recommended로 옮겨요 (확인 질문 없음)"
            else:
                why = " · 추천과 다르게 골랐는데 이유 없음 — reason에 추정(by: inferred)을 쓰고 다음 라운드에서 이유를 받아요"
            lines.append(f"{tag}: 답 '{node.get('choice')}'{note}{why} — 결정 문장을 쓰거나 고치고 반영한 곳(appliedTo)에 옮기고, 작업 intent를 다시 읽어요")
        if node.get("followUp"):
            lines.append(f"{tag}: 되물음 \"{node['followUp']}\" — 답해야 해요")
        return lines
    if "done" in node:
        return [f"{node.get('id', where)}: 사람이 {'체크' if node['done'] else '체크 해제'}함 — {node.get('title', '')}"]
    if "conclusion" in node:
        return [f"{where}: 결론 문장을 사람이 고침 — 읽고 다음 단계에 반영해요"]
    return [f"{where}: '{node.get('title', '')}' 본문을 사람이 고침 — 읽고 반영해요"]


def cmd_changes(args):
    docs, doms = scope(args.target)
    found = 0
    for d in doms:
        for f in [d / "domain.json", d / "screens.json", *task_files(d)]:
            if not f.exists():
                continue
            data = read_json(f)
            marks = list(user_marks(data))
            if not marks:
                continue
            print(f"{f.relative_to(docs)}")
            for trail, node in marks:
                for line in describe(trail, node, data):
                    print(f"- {line}")
                    found += 1
    if not found:
        print("사람이 바꾼 것이 없어요")
    else:
        print("\n처리한 뒤: flow.py clear <파일> [--id …] → flow.py build " + str(docs))


def cmd_clear(args):
    data = read_json(args.file)
    ids = set(args.id or [])
    for trail, node in list(user_marks(data)):
        names = {node.get("id"), question_tag(trail) if "choice" in node else None, trail[-1] if trail else None}
        if not ids or names & ids:
            del node["by"]
    write_json(args.file, data)
    left = len(list(user_marks(data)))
    print(f"정리했어요: {args.file}" + (f" — 남은 표시 {left}" if left else ""))


# ---------------------------------------------------------------- check

class Index:
    def __init__(self, docs):
        self.docs = Path(docs)
        self.cache = {}

    def domain(self, name):
        if name not in self.cache:
            d = self.docs / name
            if not (d / "domain.json").exists():
                self.cache[name] = None
            else:
                sot_ids = set()
                for s in read_json(d / "screens.json", {}).get("screens", []):
                    sot_ids |= {m.get("id") for m in s.get("markers", [])} | {o.get("id") for o in s.get("offscreen", [])}
                tasks = {}
                for f in task_files(d):
                    # Row IDs a slot makes addressable (rowIds) exist only once the slot is filled in.
                    t = schema.expand(read_json(f))
                    tasks[t["id"]] = set(task_items(t))
                self.cache[name] = (sot_ids, tasks)
        return self.cache[name]

    def exists(self, domain, task, item):
        d = self.domain(domain)
        if d is None:
            return False
        sot_ids, tasks = d
        if task is None:
            return item in sot_ids
        if task not in tasks:
            return False
        return item is None or item in tasks[task]


def check_domain(d, index, problems):
    name = d.name
    info = read_json(d / "domain.json")
    if not info.get("title"):
        problems.append(f"{name}/domain.json: title이 없어요")
    kinds = KINDS.get(info.get("kind", "screens"))
    if kinds is None:
        problems.append(f"{name}/domain.json: kind는 {' / '.join(KINDS)} 중 하나")
        kinds = KINDS["screens"]
    sot = read_json(d / "screens.json", {"screens": []})
    seen = set()
    for s in sot.get("screens", []):
        for key in ("id", "title", "image", "metadata"):
            if not s.get(key):
                problems.append(f"{name}/screens.json 화면 {s.get('id', '?')}: {key}가 없어요")
        boxes = {}
        meta = d / s.get("metadata", "")
        if s.get("metadata") and meta.exists():
            boxes = frame_boxes(meta)[2]
        elif s.get("metadata"):
            problems.append(f"{name}/screens.json 화면 {s.get('id')}: 구조 파일이 없어요 ({s['metadata']})")
        if s.get("image") and not (d / s["image"]).exists():
            problems.append(f"{name}/screens.json 화면 {s.get('id')}: 이미지가 없어요 ({s['image']})")
        for m in s.get("markers", []):
            mid = m.get("id", "")
            if not re.fullmatch(r"S\d+", mid):
                problems.append(f"{name}/screens.json: 마커 ID는 S + 번호여야 해요 ({mid or m.get('title')})")
            if mid in seen:
                problems.append(f"{name}/screens.json: 마커 ID {mid}가 겹쳐요")
            seen.add(mid)
            if m.get("kind") not in kinds:
                problems.append(f"{name}/screens.json {mid}: 이 도메인의 kind는 {'/'.join(kinds)} 중 하나")
            if m.get("node") and boxes and m["node"] not in boxes:
                problems.append(f"{name}/screens.json {mid}: 구조 파일에 없는 노드 {m['node']} — merge-xml로 컴포넌트 안쪽을 합쳤는지 확인")
            if not m.get("node") and not ("x" in m and "y" in m):
                problems.append(f"{name}/screens.json {mid}: node 또는 x · y가 있어야 해요")
        mids = {m.get("id") for m in s.get("markers", [])}
        for a in s.get("apis") or []:
            for r in a.get("rows", []):
                bad = [i for i in r.get("to") or [] if i not in mids]
                if bad:
                    problems.append(f"{name}/screens.json 화면 {s.get('id')} API {a.get('call', '?')} {r.get('field', '?')}: 이 화면에 없는 마커 {', '.join(bad)}")
        for o in s.get("offscreen", []):
            oid = o.get("id", "")
            if not re.fullmatch(r"X\d+", oid) or oid in seen:
                problems.append(f"{name}/screens.json: 화면 밖 상태 ID {oid or o.get('state')}가 X + 번호가 아니거나 겹쳐요")
            seen.add(oid)
    for c in sot.get("codeOwned") or []:
        if not c.get("what"):
            problems.append(f"{name}/screens.json codeOwned: what(어떤 속성인지)이 없어요")
        at = re.fullmatch(r"\S+:([1-9]\d*)(?:-([1-9]\d*))?", c.get("at") or "")
        if not at or (at.group(2) and int(at.group(2)) < int(at.group(1))):
            problems.append(f"{name}/screens.json codeOwned {c.get('what', '?')}: at은 file:line 근거여야 해요 ({c.get('at') or '없음'})")
    walk_refs(sot, None, lambda raw, owner: check_ref(raw, name, None, index, problems, f"{name}/screens.json"))
    for f in task_files(d):
        check_task(f, name, index, problems)


def check_ref(raw, domain, task, index, problems, where):
    dom, t, item = parse_ref(raw, domain, task)
    t, item = local_row(raw, dom, task, t, item, lambda d, x: index.exists(d, x, None), index.exists)
    if t is None and item and not re.fullmatch(r"[SX]\d+", item):
        problems.append(f"{where}: [[{raw}]] — 작업 밖에서는 작업 ID를 붙여요 (예: [[APP-1#{item}]])")
    elif not index.exists(dom, t, item):
        problems.append(f"{where}: [[{raw}]]가 가리키는 것이 없어요")


def check_task(f, domain, index, problems):
    rel = f"{domain}/tasks/{f.name}"
    t = read_json(f)
    if t.get("id") != f.stem:
        problems.append(f"{rel}: id({t.get('id')})가 파일 이름과 달라요")
    if str(t.get("id", "")).lower() in RESERVED_TASK_IDS:
        problems.append(f"{rel}: 작업 ID로 tasks · images · diagrams · verify · index는 쓸 수 없어요")
    if not t.get("title"):
        problems.append(f"{rel}: title이 없어요")
    if (t.get("feature") or {}).get("doc"):
        problems.append(f"{rel}: feature.doc에 이 컴퓨터의 경로가 들어 있어요 — 지우고 feature.branch에 기능 문서의 home 브랜치를 적어요")
    stages = t.get("stages") or {}
    if not stages:
        problems.append(f"{rel}: 단계가 하나도 없어요 — flow.py add로 만들어요")
    for k, st in stages.items():
        if k not in STAGE_KEYS and not is_plugin_key(k):
            problems.append(f"{rel}: 없는 단계 {k}")
            continue
        if k == "grill":
            live = stages_state(t) != "done"
            for r in st.get("rounds", []):
                for q in r.get("questions", []):
                    tag = f"{r.get('id')}-{q.get('id')}"
                    a = q.get("answer") or {}
                    if a.get("choice") not in (None, "", "unsure") and not q.get("decision") and a.get("by") != "user":
                        problems.append(f"{rel} {tag}: 답은 있는데 결정 문장이 없어요")
                    if q.get("decision") and not q.get("appliedTo"):
                        problems.append(f"{rel} {tag}: 결정을 어디에 반영했는지(appliedTo)가 없어요")
                    if live and not q.get("intent"):
                        problems.append(f"{rel} {tag}: 왜 묻는지(intent)가 없어요")
                    if live and q.get("decision") and not (q.get("reason") or {}).get("text"):
                        problems.append(f"{rel} {tag}: 고른 이유(reason)가 없어요 — 추천대로면 추천 이유(by: recommended), 아니면 추정(by: inferred)으로 써요")
                    rb = (q.get("reason") or {}).get("by")
                    if rb and rb not in REASON_BY:
                        problems.append(f"{rel} {tag}: reason.by는 {'/'.join(REASON_BY)} 중 하나")
                    if rb == "recommended" and a.get("choice") not in (None, "", q.get("recommended", "yes")):
                        problems.append(f"{rel} {tag}: 추천과 다른 답인데 reason이 추천 이유(by: recommended)예요 — 고른 사람의 이유를 받아요")
            if live and st.get("rounds") and not t.get("intent"):
                problems.append(f"{rel}: 질문이 있는데 작업 의도(intent)가 없어요 — 기획서에서 가설로 시작해요")
            continue
        for b in st.get("blocks", []):
            if b.get("type") == "table" and not schema.slot_of(k, b.get("slot"), t.get("type")):
                n = len(b.get("columns", []))
                bad = [i + 1 for i, r in enumerate(b.get("rows", [])) if len(r) != n]
                if bad:
                    problems.append(f"{rel} {k} 표 '{b.get('title', '')}': 칸 수가 머리글({n})과 다른 행 {bad}")
                w = b.get("widths")
                if w is not None and not (isinstance(w, list) and len(w) == n and all(
                        isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0 for x in w)):
                    problems.append(f"{rel} {k} 표 '{b.get('title', '')}': widths는 머리글 수({n})만큼의 양수 목록이에요")
                if b.get("groups") is not None and len(column_groups(b)) != len(b.get("groups") or []):
                    problems.append(f"{rel} {k} 표 '{b.get('title', '')}': groups는 {{title, from, span(2 이상)}} 목록이고 머리글 안에서 겹치지 않아야 해요")
                mw = b.get("minWidth")
                if mw is not None and not (isinstance(mw, int) and not isinstance(mw, bool) and mw > 0 and w):
                    problems.append(f"{rel} {k} 표 '{b.get('title', '')}': minWidth는 widths와 함께 쓰는 양의 정수(px)예요")
            if b.get("type") == "diagram" and not (f.parent.parent / str(b.get("src", ""))).is_file():
                problems.append(f"{rel} {k} 흐름도 '{b.get('title', '')}': 파일 {b.get('src', '')}이 없어요")
        if st.get("status") not in STATUSES:
            problems.append(f"{rel} {k}: status는 {'/'.join(STATUSES)} 중 하나")
        if st.get("status") == "done" and not st.get("conclusion"):
            problems.append(f"{rel} {k}: 완료인데 결론 문장이 없어요")
    if finished(t) and not t.get("pruned"):
        problems.append(f"{rel}: 끝난 작업인데 정리하지 않았어요 — flow.py prune {f}")
    if (stages.get("done") or {}).get("status") == "done" and stubs(t):
        problems.append(f"{rel}: stub {stubs(t)}건이 남았는데 05 완료로 표시했어요 — 실제 API로 바꾸고 stub 행을 지운 뒤 끝내요")
    now = [k for k, st in stages.items() if k != "grill" and st.get("status") == "now"]
    if len(now) > 1:
        problems.append(f"{rel}: 진행 중(now) 단계가 둘 이상이에요: {', '.join(now)}")
    ids = []

    def gather(node):
        if isinstance(node, dict):
            if isinstance(node.get("id"), str) and ITEM_ID.match(node["id"]):
                ids.append(node["id"])
            for k, v in node.items():
                if k != "ext":
                    gather(v)
        elif isinstance(node, list):
            for v in node:
                gather(v)

    gather({k: v for k, v in stages.items() if k != "grill"})
    ext_problems(t, rel, problems)
    record_problems(t, rel, problems)
    custom_checks(f, t, rel, problems)
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        problems.append(f"{rel}: ID가 겹쳐요: {', '.join(dup)}")
    rows = []

    def gather_rows(node):
        if isinstance(node, dict):
            rows.extend(rid for rid, _ in table_rows(node))
            for k, v in node.items():
                if k != "ext":
                    gather_rows(v)
        elif isinstance(node, list):
            for v in node:
                gather_rows(v)

    gather_rows({k: v for k, v in schema.expand(copy.deepcopy(t))["stages"].items() if k != "grill"})
    for rid in sorted({r for r in rows if rows.count(r) > 1 or r in ids}):
        problems.append(f"{rel}: 행 ID {rid}가 겹쳐요")
    walk_refs(stages, None, lambda raw, owner: check_ref(raw, domain, t.get("id"), index, problems, rel))
    marks = list(user_marks(t))
    if marks:
        problems.append(f"{rel}: 사람이 바꾼 것 {len(marks)}건을 아직 처리하지 않았어요 — flow.py changes")


ITEM_BY = ("user", "inferred")


def record_problems(t, rel, problems):
    """skipped · item by · unknown — what went in without a person still leaves a full record."""
    sk = t.get("skipped", [])
    if not isinstance(sk, list):
        problems.append(f"{rel}: skipped는 목록이에요 — [{{\"stage\", \"stop\", \"why\"}}]")
        sk = []
    for i, x in enumerate(sk):
        if not isinstance(x, dict) or not x.get("stop") or not (x.get("stage") in STAGE_KEYS or is_plugin_key(x.get("stage"))):
            problems.append(f"{rel} skipped[{i}]: stage(단계 키)와 stop(건너뛴 멈춤)이 있어야 해요")
    for key, st in (t.get("stages") or {}).items():
        for b in st.get("blocks", []) if isinstance(st, dict) else []:
            for it in b.get("items", []) if b.get("type") == "checklist" else []:
                if it.get("by") not in (None, *ITEM_BY):
                    problems.append(f"{rel} {it.get('id')}: by는 {'/'.join(ITEM_BY)} 중 하나")
                if "unknown" in it and not str(it.get("unknown") or "").strip():
                    problems.append(f"{rel} {it.get('id')}: unknown에는 무엇이 없어서 모르는지 적어요")


def doc_rules(doms):
    """doccheck on every task → (problems of live tasks, problems of finished ones)."""
    live, done = [], []
    for d in doms:
        for f in task_files(d):
            t = read_json(f)
            out = done if t.get("pruned") or finished(t) else live
            found = schema.validate(t) + doccheck.task_problems(schema.expand(copy.deepcopy(t)))
            out += [f"{d.name}/tasks/{f.name} {where}: {msg}" for _, where, msg in found]
    return live, done


def unknown_notes(doms):
    notes = []
    for d in doms:
        for f in task_files(d):
            for iid, why in unconfirmed(read_json(f))["unknown"]:
                notes.append(f"{d.name}/tasks/{f.name} {iid}: 모르는 값 — {why}")
    return notes


def ext_problems(t, rel, problems):
    """ext holds the person's own data: {"<id>": {...}} anywhere in a task. flow never reads inside it."""
    def walk(node, where):
        if isinstance(node, dict):
            if "ext" in node:
                e = node["ext"]
                if not isinstance(e, dict) or any(not isinstance(v, dict) for v in e.values()):
                    problems.append(f"{rel} {where}: ext는 {{\"<id>\": {{...}}}} 모양이어야 해요")
            for k, v in node.items():
                if k != "ext":
                    walk(v, node.get("id") or where)
        elif isinstance(node, list):
            for v in node:
                walk(v, where)
    walk(t, "작업")


def run_gate(cmd, task_file, stage, config_dir):
    """An own stage's or attachment's check command, from the repository root → (exit code, last output line)."""
    top = git(Path(task_file).parent, "rev-parse", "--show-toplevel") or str(Path(task_file).parent)
    env = {**os.environ, "FLOW_TASK": str(Path(task_file).resolve()), "FLOW_STAGE": stage, "FLOW_CONFIG_DIR": config_dir}
    try:
        r = subprocess.run(cmd, shell=True, cwd=top, env=env, capture_output=True, text=True, timeout=600)
        return r.returncode, ((r.stdout + r.stderr).strip().splitlines()[-1:] or [""])[0]
    except subprocess.TimeoutExpired:
        return "timeout", ""


def custom_checks(task_file, t, rel, problems):
    """On the machine that defines them: an own stage marked done passes only when its check exits 0, and a
    core stage marked done carries every field attached to it (or says why it is unknown)."""
    stages = t.get("stages") or {}
    for c in workflow.current()["custom"]:
        st = stages.get(c["key"])
        if st and not st.get("title"):
            problems.append(f"{rel} {c['key']}: title이 없어요 — 설정이 없는 팀원도 이름으로 보도록 \"{c['title']}\"를 적어요")
        if not st or st.get("status") != "done" or not c["check"]:
            continue
        code, tail = run_gate(c["check"], task_file, c["key"], c["dir"])
        if code != 0:
            problems.append(f"{rel} {c['key']}: 완료인데 통과 명령이 실패했어요 ({code}) — {c['check']}" + (f" · {tail}" if tail else ""))
    for a in workflow.attach_for(t, workflow.current()["attach"]):
        st = stages.get(a["stage"])
        if not st or st.get("status") != "done":
            continue
        ext = (st.get("ext") or {}).get(a["plugin"]) or {}
        unknown = ext.get("unknown") if isinstance(ext.get("unknown"), dict) else {}
        missing = [f for f in a["fields"] if f not in ext and f not in unknown]
        if ext and not ext.get("title"):
            problems.append(f"{rel} {a['stage']}: ext.{a['plugin']}.title이 없어요 — 설정이 없는 팀원도 읽도록 \"{a['title']}\"를 적어요")
        if missing:
            problems.append(f"{rel} {a['stage']}: 붙인 값({a['title']})이 없어요 — {', '.join(missing)}. "
                            f"모르면 ext.{a['plugin']}.unknown에 이유를 적어요")
        if a["check"]:
            code, tail = run_gate(a["check"], task_file, a["stage"], a["dir"])
            if code != 0:
                problems.append(f"{rel} {a['stage']}: 붙임({a['title']})의 통과 명령이 실패했어요 ({code}) — {a['check']}"
                                + (f" · {tail}" if tail else ""))


def check_feature(fd, problems):
    rel = f"{feat.FEATURES}/{fd.name}/feature.json"
    f = read_json(fd / "feature.json")
    for key in ("title", "root"):
        if not f.get(key):
            problems.append(f"{rel}: {key}가 없어요")
    paths = (["repo"] if "repo" in f else []) + (["home.worktree"] if "worktree" in (f.get("home") or {}) else [])
    paths += [f"{feat.row_key(r)}.worktree" for r in f.get("rows", []) if "worktree" in r]
    if paths:
        problems.append(f"{rel}: {', '.join(paths)}에 이 컴퓨터의 경로가 들어 있어요 — 지워요 (워크트리는 실행할 때 브랜치로 찾아요)")
    for p in f.get("prd") or []:
        if p.get("snapshot") and not (fd / p["snapshot"]).is_file():
            problems.append(f"{rel}: 기획서 스냅샷 {p['snapshot']}이 없어요")
    seen = set()
    for r in f.get("rows", []):
        k = feat.row_key(r)
        if not k:
            problems.append(f"{rel}: id도 issue도 없는 줄이 있어요 ({r.get('title', '?')})")
        if k in seen:
            problems.append(f"{rel}: 줄 {k}가 겹쳐요")
        seen.add(k)
        if not r.get("legacy"):
            for key in ("story", "title", "domain"):
                if not r.get(key):
                    problems.append(f"{rel} {k}: {key}가 없어요")
            if r.get("approved") and not r.get("issue") and not (fd / (r.get("issueBody") or "")).is_file():
                problems.append(f"{rel} {k}: 만들 이슈의 issueBody 파일이 없어요")
    jira = f.get("jira") or {}
    new = [r for r in f.get("rows", []) if not r.get("legacy") and not r.get("issue") and r.get("title")]
    if "titlePrefix" not in jira and any(r.get("approved") for r in new):
        problems.append(f"{rel}: jira.titlePrefix가 없어요 — 스토리에 이미 있는 하위 이슈 제목에서 배우거나 사용자에게 한 번 물어요 "
                        "(접두어 없이 쓰는 팀이면 \"\")")
    prefix = str(jira.get("titlePrefix") or "")
    for r in new:
        if prefix and not r["title"].startswith(prefix):
            problems.append(f"{rel} {feat.row_key(r)}: 하위 이슈 제목이 팀 접두어 {prefix}로 시작하지 않아요 — {r['title']}")
    steps = jira.get("path") or []
    marks = [s.get("mark") for s in steps if s.get("mark")]
    if steps and ("start" not in marks or "done" not in marks):
        problems.append(f"{rel}: jira.path에 \"mark\": \"start\"와 \"done\" 단계가 있어야 해요")


# ---------------------------------------------------------------- plan vs. changed files

CODE = re.compile(r"<code>(.*?)</code>")
LINE_SUFFIX = re.compile(r":\d+(?:-\d+)?$")
ROOTS = ("origin/develop", "develop", "origin/main", "main", "origin/master", "master")


def planned_files(task, top):
    out = set()
    for b in ((task.get("stages") or {}).get("tasks") or {}).get("blocks", []):
        for item in b.get("items", []) if b.get("type") == "checklist" else []:
            for row in item.get("rows", []):
                if len(row) < 2 or row[0] not in ("파일", "테스트"):
                    continue
                for raw in CODE.findall(str(row[1])):
                    path = Path(os.path.expanduser(LINE_SUFFIX.sub("", raw.strip())))
                    if not path.is_absolute():
                        out.add(path.as_posix().rstrip("/"))
                    elif path.resolve().is_relative_to(top):
                        out.add(path.resolve().relative_to(top).as_posix())
    return out


def changed_files(top, docs, since=None):
    """Files changed on this branch — from `since` (a task's own base commit) when given, else from
    where the branch left its root."""
    branch = git(top, "branch", "--show-current")
    root = next((r for r in ROOTS if git(top, "rev-parse", "--verify", "-q", r)), None)
    if not root or branch in (root, root.split("/")[-1]):
        return None
    base = git(top, "rev-parse", "--verify", "-q", f"{since}^{{commit}}") if since else ""
    base = base or git(top, "merge-base", "HEAD", root)
    files = set(git(top, "diff", "--name-only", base, "HEAD").splitlines())
    files |= set(git(top, "diff", "--name-only", "HEAD").splitlines())
    files |= set(git(top, "ls-files", "--others", "--exclude-standard").splitlines())
    d = Path(docs).resolve()
    skip = d.relative_to(top).as_posix() + "/" if d.is_relative_to(top) else None
    return {f for f in files if f and not (skip and f.startswith(skip))}


def covers(planned, f):
    return any(f == p or f.startswith(p + "/") for p in planned)


def plan_drift(docs, doms):
    """Compare each task's planned 파일 rows on the current branch with what git says changed.
    Returns (notes, problems): drift is a note while the plan is in progress, a problem once tasks is done."""
    notes, problems = [], []
    top_s = git(docs, "rev-parse", "--show-toplevel")
    if not top_s:
        return notes, problems
    top = Path(top_s).resolve()
    branch = git(top, "branch", "--show-current")
    changed = {}
    mine = []
    for d in doms:
        for f in task_files(d):
            t = read_json(f)
            st = (t.get("stages") or {}).get("tasks") or {}
            if t.get("branch") == branch and st.get("status") in ("now", "ask", "done"):
                mine.append((d, f, t, st, planned_files(t, top)))
    for d, f, t, st, planned in mine:
        if not planned:
            continue
        # Several tasks can share one branch; a file another of them planned is not this one's drift.
        siblings = set().union(*(p for _, g, _, _, p in mine if g != f))
        since = t.get("base") or None
        if since not in changed:
            changed[since] = changed_files(top, docs, since)
        files = changed[since]
        if files is None:
            return notes, problems
        extra = sorted(c for c in files if not covers(planned, c) and not covers(siblings, c))
        untouched = sorted(p for p in planned if not any(covers({p}, c) for c in files))
        out = problems if st.get("status") == "done" else notes
        rel = f"{d.name}/tasks/{f.name}"
        if extra:
            out.append(f"{rel}: 계획에 없는 변경 파일 {len(extra)}개 — {', '.join(extra)}")
        if untouched:
            out.append(f"{rel}: 계획에 있는데 안 바뀐 파일 {len(untouched)}개 — {', '.join(untouched)}")
    return notes, problems


def repro_problems(docs, doms):
    """A 버그 수정 reproduction test must stay as it was at its 실패 커밋."""
    problems = []
    top = git(docs, "rev-parse", "--show-toplevel")
    if not top:
        return problems
    branch = git(top, "branch", "--show-current")
    for d in doms:
        for f in task_files(d):
            t = read_json(f)
            stages = t.get("stages") or {}
            st = stages.get("tasks") or {}
            if t.get("branch") != branch:
                continue
            rel = f"{d.name}/tasks/{f.name}"
            found = False
            for b in st.get("blocks", []):
                for item in b.get("items", []) if b.get("type") == "checklist" else []:
                    rows = {r[0]: str(r[1]) for r in item.get("rows", []) if len(r) >= 2}
                    tests = CODE.findall(rows.get("테스트", ""))
                    if not tests:
                        continue
                    found = True
                    sha = (CODE.findall(rows.get("실패 커밋", "")) or [""])[0].strip()
                    if not sha:
                        if item.get("done"):
                            problems.append(f"{rel} {item.get('id')}: 재현 테스트의 실패 커밋이 없어요")
                        continue
                    if not git(top, "rev-parse", "--verify", "-q", f"{sha}^{{commit}}"):
                        problems.append(f"{rel} {item.get('id')}: 실패 커밋 {sha}을 이 저장소에서 못 찾아요")
                        continue
                    touched = git(top, "diff", "--name-only", sha, "--", *tests).splitlines()
                    if touched:
                        problems.append(f"{rel} {item.get('id')}: 재현 테스트가 실패 커밋 {sha} 뒤에 바뀌었어요 — {', '.join(touched)}")
            if t.get("type") == "버그 수정" and st.get("status") == "done" and not found and "verify" not in stages:
                problems.append(f"{rel}: 버그 수정인데 재현 테스트(테스트 · 실패 커밋 행)도 verify 단계도 없어요")
    return problems


def cmd_check(args):
    docs, doms = scope(args.target)
    index = Index(docs)
    problems = []
    server, v1 = migrate.detect(docs)
    if server or v1:
        problems.append(f"이전 버전 flow 문서가 있어요 ({', '.join(p.name for p in server + v1)}) — flow.py migrate {docs}")
    for d in doms:
        check_domain(d, index, problems)
    for fd in feat.feature_dirs(docs):
        check_feature(fd, problems)
    problems += render.load_config(docs)[1]
    problems += workflow.use(docs)["problems"]
    problems += [f"HTML: {s} — flow.py build {docs}" for s in render.stale(docs)]
    notes, drift = plan_drift(docs, doms)
    problems += drift + repro_problems(docs, doms)
    doc_live, doc_done = doc_rules(doms)
    problems += doc_live
    if getattr(args, "strict", False):
        problems += doc_done
    elif doc_done:
        print(f"문서 점검 {len(doc_done)}건 (끝난 작업이라 실패로 치지 않아요 — --strict면 실패)")
        for n in doc_done:
            print(f"- {n}")
    unknown = unknown_notes(doms)
    if unknown:
        print(f"모르는 값 {len(unknown)}건 (수집할 수 없어 비워 둔 칸 — 실패로 치지 않아요)")
        for n in unknown:
            print(f"- {n}")
    if notes:
        print(f"계획과 다른 변경 {len(notes)}건 (구현 중이라 실패로 치지 않아요)")
        for n in notes:
            print(f"- {n}")
    if problems:
        print(f"문제 {len(problems)}건")
        for p in problems:
            print(f"- {p}")
        sys.exit(1)
    print(f"문제 없음 — 도메인 {len(doms)}")


# ---------------------------------------------------------------- workflow

def cmd_workflow(args):
    wf = workflow.use(locate_docs(args.docs))
    print(f"개인 설정: {wf['home']}/config.json")
    print(f"팀 설정: {Path(wf['docs']) / workflow.CONFIG if wf['docs'] else '(docs를 못 찾았어요)'}")
    custom = {c["key"]: c for c in wf["custom"]}
    for k in STAGE_KEYS:
        name = STAGE_TITLE[k] + (f" (이름: {wf['label_from'][k]})" if k in wf["label_from"] else "")
        line = f"  {k:<16} {wf['source'].get(k, '코어 · 필수')} · {name}"
        if k in custom:
            line += f"\n  {'':<16} 절차 {custom[k]['instructions'] or '없음'}" + (f" · 통과 명령 {custom[k]['check']}" if custom[k]["check"] else "")
        for a in wf["attach"]:
            if a["stage"] == k:
                line += f"\n  {'':<16} + 붙임 {a['title']}" + (f" · 모을 값 {', '.join(a['fields'])}" if a["fields"] else "")
        print(line)
    for c in wf["commands"]:
        print(f"  명령 {c['name']:<11} {c['title']} · {'build 뒤마다' if c['on'] == 'build' else '부를 때만'} · {c['run']}")
    if wf["problems"]:
        print(f"문제 {len(wf['problems'])}건")
        for x in wf["problems"]:
            print(f"- {x}")
        sys.exit(1)


def run_command(c, docs, task=None):
    """One of the person's own commands, from the repository root → (exit code, output)."""
    top = git(docs, "rev-parse", "--show-toplevel") or str(docs)
    env = {**os.environ, "FLOW_DOCS": str(Path(docs).resolve()), "FLOW_CONFIG_DIR": c["dir"]}
    if task:
        env["FLOW_TASK"] = str(Path(task).resolve())
    try:
        r = subprocess.run(c["run"], shell=True, cwd=top, env=env, capture_output=True, text=True, timeout=600)
        return r.returncode, (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        return "timeout", ""


def build_commands(docs):
    """Commands marked "on": "build" run after every build. A failure is reported, never fails the build:
    the pages are already written, and the command is this person's own extra."""
    for c in workflow.current()["commands"]:
        if c["on"] != "build":
            continue
        code, out = run_command(c, docs)
        tail = (out.splitlines()[-1:] or [""])[0]
        print(f"내 명령 {c['name']} ({c['title']}): " + ("완료" if code == 0 else f"실패 ({code})") + (f" · {tail}" if tail else ""))


def cmd_run(args):
    docs = locate_docs(args.docs)
    if not docs:
        sys.exit("docs를 못 찾았어요 — flow.py run <docs> <name>")
    wf = workflow.use(docs)
    c = next((x for x in wf["commands"] if x["name"] == args.name), None)
    if not c:
        names = ", ".join(x["name"] for x in wf["commands"]) or "없음"
        sys.exit(f"내 명령 '{args.name}'이 없어요 — 있는 것: {names} ({wf['home']}/config.json의 commands)")
    code, out = run_command(c, docs, args.task)
    if out:
        print(out)
    if code != 0:
        sys.exit(f"내 명령 {c['name']}이 실패했어요 ({code})")


def locate_docs(path):
    """A docs folder for the workflow: the path's docs tree, or ./docs, or none."""
    for cand in (path, Path(path or ".") / "docs"):
        d = workflow.docs_for(cand) if cand else None
        if d:
            return d
    return None


# ---------------------------------------------------------------- migrate

def fill_slots(docs, apply):
    """Blocks written before the slots existed get the slot their title names; an empty placeholder goes.
    Finished tasks are left as they are. Returns what it did, or would do without --apply."""
    lines = []
    for d in domains_of(docs):
        for f in task_files(d):
            t = read_json(f)
            if t.get("pruned") or finished(t):
                continue
            rel, changed = f"{d.name}/tasks/{f.name}", False
            for key, st in (t.get("stages") or {}).items():
                if not schema.slotted(key, t.get("type")) or not isinstance(st, dict):
                    continue
                keep, heading = [], None
                for b in st.get("blocks") or []:
                    if b.get("slot"):
                        keep.append(b)
                        continue
                    guess, name = schema.infer(key, b, t.get("type")), b.get("title") or b.get("type")
                    if guess == "drop":
                        changed = True
                        if b.get("type") == "text":
                            heading = b.get("title")  # an appendix heading names the tables under it
                        lines.append(f"{rel} {key} '{name}': 빈 자리라 지워요")
                        continue
                    if guess:
                        slot = schema.slot_of(key, guess, t.get("type")) or {}
                        own = guess in ("phase", "cases") or slot.get("titled")
                        if b.get("type") == "part" and slot.get("type") == "text":
                            b = {"type": "text", "html": b.get("sub", "")}
                        b = {"slot": guess, **{k: v for k, v in b.items()
                                               if (k != "title" or own) and k not in schema.TABLE_OPTIONS and k != "minor"}}
                        if slot.get("group") and not b.get("name") and heading:
                            b["name"] = heading
                        changed = True
                        lines.append(f"{rel} {key} '{name}' → slot {guess}")
                    else:
                        lines.append(f"{rel} {key} '{name}': 맞는 slot을 못 찾았어요 — references/schema.md를 보고 옮겨 써요")
                    keep.append(b)
                st["blocks"] = keep
            if changed and apply:
                write_json(f, t)
    if lines and not apply:
        lines.append(f"slot 채우기는 아직 하지 않았어요 — flow.py migrate {docs} --apply")
    return lines


def cmd_migrate(args):
    docs = Path(args.docs)
    if args.v1:
        if not args.domain:
            sys.exit("--v1에는 --domain이 필요해요 — flow.py find로 맞는 도메인을 먼저 찾아요")
        for line in migrate.convert_v1(docs, args.v1, args.domain, args.title, args.keep):
            print(line)
        render.build(docs)
        print(f"HTML을 다시 만들었어요 — 다음: flow.py check {docs}")
        return
    server, v1 = migrate.detect(docs)
    tracked = tracked_generated(docs)
    if tracked and args.apply:
        top = git(docs, "rev-parse", "--show-toplevel")
        subprocess.run(["git", "-C", top, "rm", "--cached", "-q", "--", *tracked], check=False)
        print(f"커밋돼 있던 생성물 {len(tracked)}개를 git에서 뺐어요 (파일은 그대로) — 다음 커밋에 함께 들어가요")
    elif tracked:
        print(f"커밋된 생성물 {len(tracked)}개 — 이제 생성물은 커밋하지 않아요. 사용자에게 알리고 flow.py migrate {docs} --apply")
        for t in tracked[:8]:
            print(f"  {t}")
        if len(tracked) > 8:
            print(f"  … 외 {len(tracked) - 8}개")
    slot_lines = fill_slots(docs, args.apply)
    for line in slot_lines:
        print(line)
    if not server and not v1:
        if not tracked and not slot_lines:
            print("옮길 이전 버전 문서가 없어요")
        if args.apply and slot_lines:
            render.build(docs)
        return
    if server and not args.apply:
        print("이전 로컬 서버 방식의 파일이에요. 아직 지우지 않았어요:")
        for line in migrate.plan_server(docs):
            print(line)
        root = render.Site(docs).root
        print(f"같은 문서는 서버 없이 {docs / root} 와 {docs}/<도메인>/index.html 에서 열려요")
        print(f"사용자에게 위 목록과 새 경로를 알리고 확인받은 뒤: flow.py migrate {docs} --apply")
    elif server:
        for line in migrate.clean_server(docs):
            print(line)
    for d in v1:
        sot = read_json(d / "data" / "sot.json", {})
        nodes = [s.get("figma", "").split()[0] for s in sot.get("screens", []) if s.get("figma")]
        hint = ""
        for n in nodes:
            for dom in sorted(p for p in docs.iterdir() if (p / "domain.json").exists()):
                if n in json.dumps(read_json(dom / "screens.json", {}), ensure_ascii=False) or n in read_json(dom / "domain.json").get("nodes", []):
                    hint = f" — 노드 {n}가 도메인 {dom.name}에 있어요"
        title = read_json(d / "data" / "task.json").get("title", d.name)
        print(f"v1 작업 폴더: {d.name} ({title}){hint}\n  옮기기: flow.py migrate {docs} --v1 {d} --domain <도메인 ID> [--title \"<새 도메인 이름>\"]")
    site, total, written, removed = render.build(docs)
    print(f"HTML {total}쪽을 다시 만들었어요")


# ---------------------------------------------------------------- generated files stay out of git

def tracked_generated(docs):
    top = git(docs, "rev-parse", "--show-toplevel")
    if not top:
        return []
    files = git(top, "ls-files", "--", str(Path(docs).resolve())).splitlines()
    out = []
    for f in files:
        p = Path(top) / f
        if "/share/" in f or "/.receipts/" in f or (p.suffix == ".html" and render.is_generated(p)):
            out.append(f)
    return out


# ---------------------------------------------------------------- fresh-context verify

EVIDENCE_ROWS = ("파일", "테스트", "실패 커밋", "증상", "재현")
VERDICT = {"pass": "통과", "fail": "실패", "unknown": "확인 못 함"}
VERIFY_SCHEMA = {  # strict form (no extra keys, every key required) — Codex structured output rejects anything looser
    "type": "object", "additionalProperties": False, "required": ["items", "commands"],
    "properties": {
        "items": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["id", "verdict", "evidence"],
            "properties": {"id": {"type": "string"}, "verdict": {"type": "string", "enum": list(VERDICT)},
                           "evidence": {"type": "string"}}}},
        "commands": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["command", "exit"],
            "properties": {"command": {"type": "string"}, "exit": {"type": "integer"}}}},
    },
}


def verify_payload(t, changed, commands):
    items = []
    for key in ("tasks", "verify"):
        for b in ((t.get("stages") or {}).get(key) or {}).get("blocks", []):
            for item in b.get("items", []) if b.get("type") == "checklist" else []:
                rows = [[r[0], plain(r[1])] for r in item.get("rows", []) if len(r) >= 2 and r[0] in EVIDENCE_ROWS]
                items.append({"id": item.get("id"), "title": plain(item.get("title", "")),
                              "done": bool(item.get("done")), "rows": rows})
    return {"task": {"id": t.get("id"), "title": t.get("title"), "type": t.get("type")},
            "items": items, "changed": sorted(changed or []), "commands": commands}


def result_message(out):
    data = json.loads(out)
    if isinstance(data, list):
        data = next((m for m in reversed(data) if m.get("type") == "result"), {})
    return data


VERIFY_AGENTS = ("claude", "codex")


def verify_agent(choice):
    """The CLI that runs the fresh-context check: --agent, else FLOW_AGENT, else the host we run under, else what is installed."""
    import shutil
    choice = choice or os.environ.get("FLOW_AGENT")
    if not choice:
        if os.environ.get("CLAUDECODE"):
            choice = "claude"
        elif any(k.startswith("CODEX_") for k in os.environ):
            choice = "codex"
        else:
            choice = next((a for a in VERIFY_AGENTS if shutil.which(a)), None)
    if choice not in VERIFY_AGENTS:
        sys.exit("검증할 에이전트 CLI를 찾지 못했어요 — --agent claude 또는 --agent codex (설치된 것)")
    if not shutil.which(choice):
        sys.exit(f"{choice} CLI가 PATH에 없어요 — 설치하거나 --agent로 다른 것을 골라요")
    return choice


def verify_claude(prompt, repo, args):
    tools = ["Read", "Grep", "Glob"] + (["Bash"] if args.cmd else [])
    cmd = ["claude", "-p", prompt, "--output-format", "json", "--json-schema", json.dumps(VERIFY_SCHEMA),
           "--tools", *tools, "--allowedTools", "Read", "Grep", "Glob", *[f"Bash({c})" for c in args.cmd],
           "--permission-mode", "default", "--strict-mcp-config", "--no-session-persistence"]
    if args.model:
        cmd += ["--model", args.model]
    proc = subprocess.run(cmd, cwd=repo, capture_output=True, text=True)
    try:
        res = result_message(proc.stdout)
    except ValueError:
        res = {}
    out = res.get("structured_output")
    if proc.returncode or res.get("is_error"):
        out = None
    return out, res.get("total_cost_usd"), proc.stderr + str(res.get("result", ""))


def verify_codex(prompt, repo, args):
    # Codex has no per-command allowlist; the read-only sandbox blocks writes and the guide names the only commands to run.
    import tempfile
    tmp = Path(tempfile.mkdtemp())
    schema, last = tmp / "schema.json", tmp / "out.json"
    schema.write_text(json.dumps(VERIFY_SCHEMA))
    cmd = ["codex", "exec", "--sandbox", "read-only", "--skip-git-repo-check", "-C", str(repo),
           "--output-schema", str(schema), "-o", str(last)]
    if args.model:
        cmd += ["-m", args.model]
    proc = subprocess.run([*cmd, prompt], cwd=repo, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    try:
        out = json.loads(last.read_text()) if proc.returncode == 0 else None
    except (OSError, ValueError):
        out = None
    return out, None, proc.stderr + proc.stdout


def cmd_verify(args):
    f = Path(args.task).resolve()
    t = read_json(f)
    domain = f.parent.parent
    docs = domain.parent
    repo = Path(args.repo or git(docs, "rev-parse", "--show-toplevel") or docs).resolve()
    payload = verify_payload(t, changed_files(repo, docs), args.cmd)
    if not payload["items"]:
        sys.exit("확인할 체크리스트 항목이 없어요")
    guide = (Path(__file__).parent.parent / "references" / "verifier.md").read_text()
    prompt = guide + "\n\n```json\n" + json.dumps(payload, ensure_ascii=False, indent=1) + "\n```\n"
    agent = verify_agent(args.agent)
    print(f"새 컨텍스트에서 검증 중 ({agent}) — 항목 {len(payload['items'])}개, 명령 {len(args.cmd)}개 ({repo})")
    out, cost, err = (verify_codex if agent == "codex" else verify_claude)(prompt, repo, args)
    if not isinstance(out, dict):
        sys.stderr.write(err[-4000:])
        sys.exit("검증자가 결과를 내지 못했어요 — 파일을 쓰지 않았어요")
    record = {"task": t.get("id"), "date": date.today().isoformat(), "agent": agent,
              "head": git(repo, "rev-parse", "--short", "HEAD"), "commands": out.get("commands", []),
              "items": out.get("items", []), "cost": cost}
    dest = domain / "verify" / f"{t.get('id')}.json"
    dest.parent.mkdir(exist_ok=True)
    write_json(dest, record)
    counts = {k: sum(1 for i in record["items"] if i.get("verdict") == k) for k in VERDICT}
    print(f"결과: {dest}")
    print(" · ".join(f"{VERDICT[k]} {n}" for k, n in counts.items()))
    for i in record["items"]:
        if i.get("verdict") != "pass":
            print(f"- {i.get('id')} {VERDICT.get(i.get('verdict'), '?')}: {i.get('evidence')}")
    bad_cmd = [c for c in record["commands"] if c.get("exit")]
    for c in bad_cmd:
        print(f"- 명령 실패 (exit {c.get('exit')}): {c.get('command')}")
    if counts["fail"] or bad_cmd:
        sys.exit(1)


# ---------------------------------------------------------------- open / current

def docs_above(path):
    for parent in Path(path).resolve().parents:
        if domains_of_safe(parent) or (parent / feat.FEATURES).is_dir():
            top = parent
            for up in parent.parents:
                if domains_of_safe(up) or (up / feat.FEATURES).is_dir():
                    top = up
            return top
    return None


def domains_of_safe(p):
    try:
        return p.is_dir() and bool(domains_of(p))
    except OSError:
        return False


def cmd_open(args):
    page = Path(args.page)
    docs = docs_above(page)
    if docs is None:
        sys.exit(f"flow 문서 폴더를 찾지 못했어요: {page}")
    render.build(docs)
    if not page.exists():
        sys.exit(f"build 뒤에도 없는 페이지예요: {page}")
    opener = {"darwin": ["open"], "win32": ["cmd", "/c", "start", ""]}.get(sys.platform, ["xdg-open"])
    if os.environ.get("FLOW_NO_OPEN") or os.environ.get("SSH_CONNECTION") or (sys.platform.startswith("linux") and not os.environ.get("DISPLAY")):
        print(f"열 수 없는 환경이에요 — 경로: {page.resolve()}")
        return
    subprocess.run([*opener, str(page.resolve())], check=False)
    print(f"열었어요: {page.resolve()}")


def cmd_current(args):
    try:
        here = Path(args.dir or ".").resolve()
        top = Path(git(here, "rev-parse", "--show-toplevel") or here)
        docs = top / "docs"
        if not docs.is_dir():
            return
        doms = domains_of(docs)
        if not doms:
            return
        branch = git(top, "branch", "--show-current")
        hits = []
        for d in doms:
            for f in task_files(d):
                try:
                    t = json.loads(f.read_text())
                except ValueError:
                    continue
                if branch and t.get("branch") == branch:
                    hits.append((f, t))
        if not hits:
            print("이 브랜치에 맞는 flow 작업이 없음")
        elif len(hits) > 1:
            print("여러 개: " + ", ".join(t["id"] for _, t in hits))
        else:
            f, t = hits[0]
            for line in brief_head(t):
                print(line)
            print(f"  작업 파일: {f.relative_to(top)}")
            if stubs(t) and not t.get("pruned"):
                print(f"  진행 중 (stub {stubs(t)}건) — 실제 API로 바꾸고 stub 행을 지워야 05 완료 · 정리를 할 수 있어요")
            elif finished(t) and not t.get("pruned"):
                print(f"  끝났는데 정리 전 — flow.py prune {f.relative_to(top)}")
            elif stages_state(t) == "done" and not t.get("pruned"):
                print("  구현만 끝남 — 05 완료(리뷰 · 크리티컬 수정 · 다시 테스트)가 남았어요")
    except Exception:  # noqa: BLE001 — a hook must never break session start
        return


# ---------------------------------------------------------------- follow-up log / prune

def cmd_log(args):
    docs, doms = scope(args.docs)
    if args.task:
        hits = [(d.name, read_json(f), f) for d in doms for f in task_files(d) if f.stem == args.task]
    else:
        hits = tasks_naming(doms, args.file)
    if not hits:
        print("이 파일을 다룬 flow 작업이 없어요 — 커밋 메시지가 기록이에요")
        return
    if len(hits) > 1:
        print("이 파일을 다룬 작업이 여럿이에요 — --task로 하나를 골라요:")
        for name, t, _ in hits:
            print(f"  {name}/{t['id']} {t.get('title', '')}")
        sys.exit(1)
    name, task, f = hits[0]
    if not (task.get("pruned") or finished(task)):
        sys.exit(f"{name}/{task['id']}은 아직 끝나지 않은 작업이에요 — 후속 수정 기록은 끝난 작업에만 남겨요. "
                 "새로 찾은 문제의 조사는 plan 단계에, 수정은 tasks 단계 항목으로 적어요")
    if not args.file:
        sys.exit("--file이 없어요 — 후속 수정 기록은 커밋으로 바뀐 파일에만 남겨요. 코드 변경 없는 조사는 기록하지 않아요")
    sha = args.sha or git(f.parent, "rev-parse", "--short", "HEAD")
    top = Path(git(f.parent, "rev-parse", "--show-toplevel") or f.parent).resolve()
    # tasks_naming matches repo-root-relative paths, so the pathspec is anchored at the root, not the cwd.
    specs = [":(top)" + (os.path.relpath(Path(p).resolve(), top) if Path(p).is_absolute() else p)
             for p in args.file]
    if not git(f.parent, "diff-tree", "--root", "--no-commit-id", "--name-only", "-r", sha, "--", *specs):
        sys.exit(f"커밋 {sha or '(없음)'}이 {', '.join(args.file)}을 바꾸지 않았어요 — 커밋한 뒤 그 커밋으로 기록해요")
    task.setdefault("followUps", []).append({"date": date.today().isoformat(), "text": args.message,
                                             "files": args.file or [], "sha": sha})
    write_json(f, task)
    render.build(docs)
    print(f"{name}/{task['id']}에 후속 수정 한 줄을 남겼어요 ({sha})")


KEEP_Q = ("id", "title", "intent", "decision", "reason", "appliedTo", "to", "ext")
# 테스트 · 실패 커밋 stay so check can still hold a pruned bug fix to its reproduction test.
KEEP_ROWS = ("결정", "파일", "테스트", "실패 커밋")


def cmd_prune(args):
    task = read_json(args.task)
    if stubs(task):
        sys.exit(f"{task['id']}: 진행 중 (stub {stubs(task)}건) — in-memory stub으로 세운 항목은 끝난 게 아니에요. "
                 "실제 API로 바꾸고 stub 행을 지운 뒤 정리해요")
    if not finished(task):
        if "done" not in (task.get("stages") or {}):
            sys.exit(f"{task['id']}: 05 완료 단계가 없어요 — 구현만으로는 끝난 작업이 아니에요. "
                     f"flow.py add {args.task} done 뒤 리뷰 · 크리티컬 수정 · 다시 테스트를 마치고 정리해요")
        sys.exit(f"{task['id']}: 아직 끝나지 않은 작업이에요 — 모든 단계가 done이고 05 완료 체크리스트"
                 "(리뷰 · 수정 뒤 테스트 · PR)가 다 체크돼야 정리해요")
    gate = []
    custom_checks(args.task, task, task["id"], gate)
    if gate:
        sys.exit("\n".join(gate))
    stages = task.get("stages") or {}
    dropped = 0
    for r in (stages.get("grill") or {}).get("rounds", []):
        for q in r.get("questions", []):
            for k in [k for k in q if k not in KEEP_Q]:
                del q[k]
                dropped += 1
    for key, st in stages.items():
        if key == "grill":
            continue
        for b in st.get("blocks", []):
            if b.get("type") != "checklist":
                continue
            for it in b.get("items", []):
                keep = [r for r in it.get("rows", []) if r and r[0] in KEEP_ROWS]
                dropped += len(it.get("rows", [])) - len(keep)
                if keep:
                    it["rows"] = keep
                else:
                    it.pop("rows", None)
    task.pop("pulledAt", None)
    task["pruned"] = date.today().isoformat()
    write_json(args.task, task)
    domain = Path(args.task).resolve().parent.parent
    docs = docs_above(args.task) or domain.parent
    render.build(docs)
    print(f"{task['id']}: 세부 {dropped}개를 정리했어요 — 결론 · 결정 · 결정 행은 남김. 전체 기록은 git에 있어요")
    print(f"다음: flow.py check {domain}")


# ---------------------------------------------------------------- feature / start / jira

def cmd_feature(args):
    root = Path(args.docs) / feat.FEATURES / args.id
    if (root / "feature.json").exists():
        sys.exit(f"이미 있는 기능 문서예요: {root / 'feature.json'}")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", args.id):
        sys.exit("기능 ID는 영어 소문자 · 숫자 · 하이픈으로 (예: gift, account-settings)")
    (root / "issues").mkdir(parents=True, exist_ok=True)
    prd = [{"label": "기획서", "url": args.prd, "snapshot": "prd.md", "lastEdited": ""}] if args.prd else []
    write_json(root / "feature.json", {
        "id": args.id, "title": args.title, "root": args.root,
        "prd": prd, "links": [], "scope": [],
        "jira": {"project": "", "issueType": "[개발]", "site": "", "path": []},
        "rows": [], "copy": [], "shared": [], "componentDiffs": [], "questions": [], "log": []})
    print(f"기능 문서를 만들었어요: {root / 'feature.json'}")


def cmd_start(args):
    try:
        lines = feat.start(args.feature, args.row, args.approve, args.dry_run)
    except feat.WorktreesNeeded as e:
        print("\n".join(e.lines))
        sys.exit(2)
    except RuntimeError as e:
        print(f"멈춤: {e}\n끝난 단계는 feature.json에 기록됐어요 — 고친 뒤 같은 명령을 다시 실행하면 이어서 해요")
        sys.exit(1)
    for line in lines:
        print(line)
    if not args.dry_run:
        f = Path(args.feature)
        docs = feat.docs_of_feature(f) if f.exists() else None
        if docs and docs.is_dir():
            render.build(docs)


def cmd_jira(args):
    try:
        for line in feat.jira_step(args.task, args.step, args.dry_run):
            print(line)
    except RuntimeError as e:
        sys.exit(f"멈춤: {e}")
    fpath, _ = feat.feature_of(read_json(args.task), Path(args.task).resolve().parents[2])
    for docs in {feat.docs_of_feature(fpath) if fpath else None, docs_above(args.task)} - {None}:
        render.build(docs)


# ---------------------------------------------------------------- task route map

ROUTE_EXT = (".tsx", ".ts", ".jsx", ".js")
SHEET = re.compile(r"""openSheet\(\s*['"]([\w-]+)['"]""")


def app_routes(top, src):
    """Every route file under an Expo Router / Next.js app directory → [(path, file)]."""
    base = Path(top) / src if src else next((Path(top) / c for c in ("app", "src/app") if (Path(top) / c).is_dir()), None)
    if base is None or not base.is_dir():
        return []
    files = [p for p in base.rglob("*") if p.suffix in ROUTE_EXT and "node_modules" not in p.parts]
    nextjs = any(p.stem == "page" for p in files)
    out = []
    for p in sorted(files):
        if nextjs and p.stem != "page":
            continue
        if not nextjs and (p.stem.startswith(("_", "+")) or p.stem.endswith((".test", ".spec"))):
            continue
        parts = list(p.relative_to(base).with_suffix("").parts)
        if nextjs or parts[-1] == "index":
            parts = parts[:-1]
        parts = [x for x in parts if not (x.startswith("(") and x.endswith(")"))]
        out.append(("/" + "/".join(parts), p.relative_to(top).as_posix()))
    return out


def cmd_routes(args):
    path = Path(args.task).resolve()
    task = read_json(path)
    top = git(path.parent, "rev-parse", "--show-toplevel")
    if not top:
        sys.exit("git 저장소 안의 작업이 아니에요")
    text = path.read_text()
    domain = read_json(path.parent.parent / "domain.json")
    prefixes = [p.rstrip("/") + "/" for p in domain.get("paths") or [] if p.startswith(("app", "src/app"))]
    named = [(r, f) for r, f in app_routes(top, args.src) if f in text or any(f.startswith(x) for x in prefixes)]
    if not named:
        print("이 작업이 이름을 댄 경로 파일이 없어요 — 항목의 파일 행이나 도메인 paths에 app/ 경로가 있어야 해요")
        return
    stage_key = "screen" if "screen" in task["stages"] else "tasks" if "tasks" in task["stages"] else next(iter(task["stages"]))
    stage = task["stages"][stage_key]
    block = next((b for b in stage.setdefault("blocks", []) if b.get("type") == "routes"), None)
    if block is None:
        block = {"type": "routes", "title": "작업 경로 맵", "rows": []}
        stage["blocks"].insert(0, block)
    old = {r.get("file"): r for r in block.get("rows", [])}
    rows = []
    for route, f in named:
        sheets = sorted(set(SHEET.findall((Path(top) / f).read_text(errors="ignore"))))
        prev = old.get(f, {})
        rows.append({"path": route, "file": f, "name": prev.get("name", ""), "sheets": sheets, "apis": prev.get("apis", [])})
    block["rows"] = rows
    write_json(path, task)
    print(f"{task['id']} {stage_key} 단계에 경로 {len(rows)}개 — 기능 이름과 이 작업에서 확인한 API만 채워요")
    for r in rows:
        print(f"  {r['path']:<28} {r['file']}" + (f"  시트 {', '.join(r['sheets'])}" if r["sheets"] else ""))


# ---------------------------------------------------------------- merge-xml

def cmd_merge_xml(args):
    base = ET.parse(args.base)
    index = {el.get("id"): el for el in base.iter()}
    parents = {child: parent for parent in base.iter() for child in parent}
    for path in args.expanded:
        exp = ET.parse(path).getroot()
        target = index.get(exp.get("id"))
        if target is None:
            sys.exit(f"{path}: 바탕 XML에 노드 {exp.get('id')}가 없어요")
        if target is base.getroot():
            sys.exit("화면 프레임 자체는 합칠 수 없어요")
        exp.set("x", target.get("x", "0"))
        exp.set("y", target.get("y", "0"))
        parent = parents[target]
        parent[list(parent).index(target)] = exp
        index = {el.get("id"): el for el in base.iter()}
        parents = {child: parent for parent in base.iter() for child in parent}
    base.write(args.out, encoding="unicode")
    print(f"합쳤어요: {args.out}")


def main():
    ap = argparse.ArgumentParser(description="flow documents tool")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("find")
    p.add_argument("docs")
    p.add_argument("--node")
    p.add_argument("--name")
    p.add_argument("--path")
    p.set_defaults(fn=cmd_find)
    p = sub.add_parser("domain")
    p.add_argument("docs")
    p.add_argument("id")
    p.add_argument("--title", required=True)
    p.add_argument("--kind", choices=list(KINDS), default="screens")
    p.add_argument("--figma")
    p.add_argument("--node", action="append")
    p.add_argument("--path", action="append")
    p.set_defaults(fn=cmd_domain)
    p = sub.add_parser("task")
    p.add_argument("domain")
    p.add_argument("id")
    p.add_argument("--title", required=True)
    p.add_argument("--type", default="기능 개발", choices=TASK_TYPES)
    p.add_argument("--branch")
    p.add_argument("--stages", default="tasks", help="comma-separated: " + ",".join(STAGE_KEYS))
    p.set_defaults(fn=cmd_task)
    p = sub.add_parser("add")
    p.add_argument("task")
    p.add_argument("stages", nargs="+")
    p.set_defaults(fn=cmd_add)
    p = sub.add_parser("build")
    p.add_argument("target")
    p.set_defaults(fn=cmd_build)
    p = sub.add_parser("pull")
    p.add_argument("target")
    p.add_argument("--clipboard", action="store_true")
    p.set_defaults(fn=cmd_pull)
    p = sub.add_parser("brief")
    p.add_argument("task")
    p.add_argument("--stage")
    p.set_defaults(fn=cmd_brief)
    for name, fn in (("changes", cmd_changes), ("check", cmd_check)):
        p = sub.add_parser(name)
        p.add_argument("target")
        if name == "check":
            p.add_argument("--strict", action="store_true")
        p.set_defaults(fn=fn)
    p = sub.add_parser("export")
    p.add_argument("task")
    p.add_argument("--to", choices=list(share.AUDIENCES), required=True)
    p.add_argument("--format", choices=["html", "md"], required=True)
    p.add_argument("-o", "--out")
    p.add_argument("--copy", action="store_true")
    p.set_defaults(fn=cmd_export)
    p = sub.add_parser("clear")
    p.add_argument("file")
    p.add_argument("--id", action="append")
    p.set_defaults(fn=cmd_clear)
    p = sub.add_parser("migrate")
    p.add_argument("docs")
    p.add_argument("--v1")
    p.add_argument("--domain")
    p.add_argument("--title")
    p.add_argument("--keep", action="store_true")
    p.add_argument("--apply", action="store_true")
    p.set_defaults(fn=cmd_migrate)
    p = sub.add_parser("routes")
    p.add_argument("task")
    p.add_argument("--src")
    p.set_defaults(fn=cmd_routes)
    p = sub.add_parser("verify")
    p.add_argument("task")
    p.add_argument("--cmd", action="append", default=[], help="a command the verifier may run (exact)")
    p.add_argument("--repo", help="the code repository, when it is not the one holding <docs>")
    p.add_argument("--model")
    p.add_argument("--agent", choices=VERIFY_AGENTS, help="the CLI that runs the check (default: the host agent, else what is installed)")
    p.set_defaults(fn=cmd_verify)
    p = sub.add_parser("open")
    p.add_argument("page")
    p.set_defaults(fn=cmd_open)
    p = sub.add_parser("current")
    p.add_argument("dir", nargs="?")
    p.set_defaults(fn=cmd_current)
    p = sub.add_parser("log")
    p.add_argument("docs")
    p.add_argument("--file", action="append", default=[])
    p.add_argument("-m", "--message", required=True)
    p.add_argument("--sha")
    p.add_argument("--task")
    p.set_defaults(fn=cmd_log)
    p = sub.add_parser("prune")
    p.add_argument("task")
    p.set_defaults(fn=cmd_prune)
    p = sub.add_parser("feature")
    p.add_argument("docs")
    p.add_argument("id")
    p.add_argument("--title", required=True)
    p.add_argument("--root", required=True)
    p.add_argument("--prd")
    p.set_defaults(fn=cmd_feature)
    p = sub.add_parser("start")
    p.add_argument("feature")
    p.add_argument("--row", action="append")
    p.add_argument("--approve", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_start)
    p = sub.add_parser("jira")
    p.add_argument("task")
    p.add_argument("step", choices=["start", "done"])
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_jira)
    p = sub.add_parser("merge-xml")
    p.add_argument("base")
    p.add_argument("expanded", nargs="+")
    p.add_argument("-o", "--out", required=True)
    p.set_defaults(fn=cmd_merge_xml)
    p = sub.add_parser("workflow")
    p.add_argument("docs", nargs="?")
    p.set_defaults(fn=cmd_workflow)
    p = sub.add_parser("run")
    p.add_argument("docs")
    p.add_argument("name")
    p.add_argument("--task")
    p.set_defaults(fn=cmd_run)
    args = ap.parse_args()
    if args.fn is not cmd_workflow:
        here = next((getattr(args, a) for a in ("target", "docs", "task", "domain", "page", "file", "feature", "dir", "base")
                     if isinstance(getattr(args, a, None), str)), None)
        workflow.use(locate_docs(here))
    args.fn(args)


if __name__ == "__main__":
    main()
