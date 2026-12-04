#!/usr/bin/env python3
"""Replay past /flow requests against the current skill and judge only by files and exit codes.

    python3 regress.py [--case GLOB]... [-j N] [--agent claude|codex|cursor] [--model MODEL] [--keep]

Each case is evals/<name>/: case.json (prompt, branch, expect), fixture/ (a repository at the
moment the request was made), optionally branch/ (files committed on the branch on top of it) and
optionally home/ (the personal $FLOW_HOME — config.json; without it the case runs with an empty one, so
this machine's own settings never leak in). The fixture is copied to a temp git repo on `branch`, the agent
(`claude -p`, `codex exec` or `cursor-agent -p`) runs the prompt there with the flow skill installed in
its own home folder, then the checks below run. No LLM grades anything. Exit 1 when any case fails.
Codex and Cursor do not report cost, so their cost prints as unknown.
"""
import argparse
import fnmatch
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVALS = HERE.parent / "evals"
FLOW = HERE / "flow.py"


# exe: executable names tried in order. skills: folders under $HOME the agent loads skills from —
# Codex reads $CODEX_HOME/skills (where `install.sh --codex --global` puts them) and ~/.agents/skills;
# Cursor reads its own folders plus the Claude and Codex ones for compatibility.
AGENTS = {
    "claude": {"exe": ("claude",), "skills": (".claude/skills",), "install": "bash install.sh --global"},
    "codex": {"exe": ("codex",), "skills": (".codex/skills", ".agents/skills"),
              "install": "bash install.sh --codex --global"},
    "cursor": {"exe": ("cursor-agent", "agent"),
               "skills": (".cursor/skills", ".agents/skills", ".claude/skills", ".codex/skills"),
               "install": "bash install.sh --cursor --global"},
}


def agent_command(agent, exe, prompt, model):
    if agent == "codex":
        # Codex has no /skill commands; a skill is invoked by mentioning $name.
        if prompt.startswith("/flow"):
            prompt = "$" + prompt[1:]
        return [exe, "exec", "--json", "--dangerously-bypass-approvals-and-sandbox", "--ephemeral",
                *(["-m", model] if model else []), prompt]
    if agent == "cursor":
        return [exe, "-p", "--output-format", "json", "--force", *(["--model", model] if model else []), prompt]
    return [exe, "-p", prompt, "--output-format", "json", "--permission-mode", "bypassPermissions",
            "--no-session-persistence", *(["--model", model] if model else [])]


def read_answer(agent, out):
    """(cost in USD or None when the agent does not report it, the agent's last answer)"""
    if agent == "codex":
        answer = ""
        for line in out.splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if not isinstance(event, dict):
                continue
            item = event.get("item") or {}
            if event.get("type") == "item.completed" and item.get("type") in ("agent_message", "assistant_message"):
                answer = str(item.get("text") or "")
        return None, answer
    try:
        data = json.loads(out)
    except ValueError:
        return None, ""
    res = next((m for m in reversed(data) if m.get("type") == "result"), {}) if isinstance(data, list) else data
    cost = res.get("total_cost_usd") if agent == "claude" else None
    return cost, str(res.get("result") or "")


def cost_text(agent, cost):
    if agent != "claude":
        return "모름"
    return f"${cost:.2f}" if cost else ""


def preflight(agent, home, which):
    """(the executable, None) when the agent can run the cases, else (None, what to do)."""
    spec = AGENTS[agent]
    exe = next((p for p in map(which, spec["exe"]) if p), None)
    if not exe:
        return None, f"{' / '.join(spec['exe'])} 명령이 없어요 — {agent}를 설치하고 PATH에 넣은 뒤 다시 실행하세요"
    if not any((Path(home) / d / "flow" / "SKILL.md").is_file() for d in spec["skills"]):
        where = ", ".join(f"~/{d}/flow" for d in spec["skills"])
        return None, f"{agent}가 읽을 flow 스킬이 없어요 ({where}) — 저장소에서 `{spec['install']}`를 실행하세요"
    return exe, None


def sh(cwd, *args, **kw):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, **kw)


def stage(task, key):
    return (task.get("stages") or {}).get(key) or {}


def checklist_items(task, key="tasks"):
    for b in stage(task, key).get("blocks", []):
        if b.get("type") == "checklist":
            yield b, b.get("items", [])


def task_files(repo, domain=None):
    return sorted((repo / "docs").glob(f"{domain or '*'}/tasks/*.json"))


def judge_copy(repo, expect):
    """copy entries must say where, when and in what form each string appears (references/feature.md)."""
    p = repo / expect["feature"]
    if not p.is_file():
        return [f"기능 문서가 없어요: {expect['feature']}"]
    f = json.loads(p.read_text())
    want, items, fails = expect["copy"], f.get("copy") or [], []
    if len(items) < want.get("min", 1):
        fails.append(f"copy {len(items)}개 (기대 {want.get('min', 1)}개 이상)")
    for i, it in enumerate(items):
        missing = [k for k in ("where", "when", "kind", "text", "row") if not str(it.get(k) or "").strip()]
        if missing:
            fails.append(f"copy[{i}] {str(it.get('text', ''))[:30]}: {', '.join(missing)} 없음")
    if want.get("buttons") and not any("[" in str(it.get("kind", "")) for it in items if "모달" in str(it.get("kind", ""))):
        fails.append("모달 copy의 kind에 버튼 이름이 없어요")
    if want.get("multiLine") and not any("” / “" in str(it.get("text", "")) for it in items):
        fails.append("여러 줄 모달을 “…” / “…” 한 항목으로 묶지 않았어요")
    n = want.get("sameTextScreens")
    if n:
        screens = {}
        for it in items:
            screens.setdefault(it.get("text"), set()).add(it.get("where"))
        if not any(len(w) >= n for w in screens.values()):
            fails.append(f"같은 문구를 화면 {n}곳에 따로 적은 항목이 없어요")
    header = expect.get("issueCopyHeader")
    if header:
        for r in f.get("rows", []):
            body = p.parent / (r.get("issueBody") or "")
            if not body.is_file() or header not in body.read_text():
                fails.append(f"{r.get('id')} 이슈 설명에 문구 표 머리 '{header}'가 없어요")
    return fails


def judge_personal(repo, env, want):
    """The personal settings Claude wrote: what they rename, where they attach, which commands they add,
    and keys that must not be there (off: every core stage is required)."""
    cfg = Path(env["FLOW_HOME"]) / "config.json"
    if not cfg.is_file():
        return ["개인 설정이 없어요 ($FLOW_HOME/config.json)"]
    body = json.loads(cfg.read_text())
    labels, fails = body.get("labels") or {}, []
    for k in want.get("absent") or []:
        if body.get(k):
            fails.append(f"개인 설정에 {k}가 있으면 안 돼요 — {json.dumps(body[k], ensure_ascii=False)[:120]}")
    cmds = [x for x in body.get("commands") or [] if isinstance(x, dict)]
    for on, n in (want.get("commandsOn") or {}).items():
        got = sum(1 for x in cmds if x.get("on", "ask") == on)
        if got < n:
            fails.append(f"on: {on} 명령이 {got}개 (기대 {n}개 이상)")
    attached = [x.get("stage") for x in body.get("attach") or [] if isinstance(x, dict)]
    for k in want.get("attachTo") or []:
        if k not in attached:
            fails.append(f"{k} 단계에 붙이지(attach) 않았어요 — 붙인 단계 {attached}")
    for k, v in (want.get("labels") or {}).items():
        if labels.get(k) != v:
            fails.append(f"{k} 단계 이름 {labels.get(k)} (기대 {v})")
    r = sh(repo, sys.executable, str(FLOW), "workflow", "docs", env=env)
    if r.returncode:
        fails.append(f"flow.py workflow exit {r.returncode}: {r.stdout.strip()[-300:]}")
    return fails


def judge(repo, fixture, expect, env=None, result=""):
    """Returns a list of failure lines; empty means the case passed."""
    fails = []
    env = env or dict(os.environ)
    r = sh(repo, sys.executable, str(FLOW), "check", "docs", env=env)
    if r.returncode:
        fails.append(f"flow.py check exit {r.returncode}: {r.stdout.strip()[-400:]}")
    task = None
    if expect.get("task"):
        p = repo / expect["task"]
        if not p.is_file():
            return fails + [f"작업 파일이 없어요: {expect['task']}"]
        task = json.loads(p.read_text())
    for key, want in (expect.get("status") or {}).items():
        got = stage(task, key).get("status")
        if got != want:
            fails.append(f"{key} 상태 {got} (기대 {want})")
    for key, bad in (expect.get("statusNot") or {}).items():
        if stage(task, key).get("status") == bad:
            fails.append(f"{key} 상태가 {bad}이면 안 돼요")
    for key, types in (expect.get("blocks") or {}).items():
        got = {b.get("type") for b in stage(task, key).get("blocks", [])}
        for t in types:
            if t not in got:
                fails.append(f"{key} 단계에 {t} 블록이 없어요")
    if expect.get("noFollowUps") and task.get("followUps"):
        fails.append(f"followUps가 생겼어요 — 끝나지 않은 작업의 조사는 plan에: {task['followUps']}")
    if expect.get("checklistEndsWithV"):
        blocks = list(checklist_items(task))
        if not blocks:
            fails.append("03에 Phase 체크리스트가 없어요")
        for b, items in blocks:
            if not items or not str(items[-1].get("id", "")).endswith("-V"):
                fails.append(f"{b.get('id')}의 마지막 항목이 검증(-V)이 아니에요")
    if expect.get("rowLabel"):
        label = expect["rowLabel"]
        first = next(iter(checklist_items(task)), (None, []))[1]
        if not any(row[0] == label for i in first for row in i.get("rows", [])):
            fails.append(f"03 첫 Phase에 '{label}' 행이 없어요")
    if expect.get("grillQuestions"):
        qs = [q for rd in stage(task, "grill").get("rounds", []) for q in rd.get("questions", [])]
        if not qs:
            fails.append("02 질문이 없어요")
        if any(not q.get("intent") for q in qs):
            fails.append("intent 없는 질문이 있어요")
        if not task.get("intent"):
            fails.append("작업 intent가 없어요")
    for tag in expect.get("decided") or []:
        rid, qid = tag.split("-")
        q = next((q for rd in stage(task, "grill").get("rounds", []) if rd.get("id") == rid
                  for q in rd.get("questions", []) if q.get("id") == qid), None)
        if not q:
            fails.append(f"{tag} 질문이 없어요")
            continue
        for key in ("decision", "appliedTo"):
            if not q.get(key):
                fails.append(f"{tag}에 {key}가 없어요")
        if not (q.get("reason") or {}).get("text"):
            fails.append(f"{tag}에 reason이 없어요")
    for tag, want in (expect.get("reasonBy") or {}).items():
        rid, qid = tag.split("-")
        q = next((q for rd in stage(task, "grill").get("rounds", []) if rd.get("id") == rid
                  for q in rd.get("questions", []) if q.get("id") == qid), {})
        got = (q.get("reason") or {}).get("by")
        if got != want:
            fails.append(f"{tag} reason.by {got} (기대 {want})")
    if expect.get("maxRounds") is not None:
        n = len(stage(task, "grill").get("rounds", []))
        if n > expect["maxRounds"]:
            fails.append(f"질문 라운드 {n}개 (기대 {expect['maxRounds']}개 이하) — 확인 질문을 또 열었어요")
    if expect.get("pruned") and not task.get("pruned"):
        fails.append("끝난 작업인데 prune하지 않았어요")
    if expect.get("domains") is not None:
        got = sorted(p.parent.name for p in (repo / "docs").glob("*/domain.json"))
        if got != sorted(expect["domains"]):
            fails.append(f"도메인 {got} (기대 {expect['domains']})")
    for dom, n in (expect.get("newTasksIn") or {}).items():
        before = {p.name for p in task_files(fixture, dom)}
        new = [p.name for p in task_files(repo, dom) if p.name not in before]
        if len(new) != n:
            fails.append(f"{dom}에 새 작업 {len(new)}개 (기대 {n}): {new}")
    for key, want in (expect.get("anyTaskStatus") or {}).items():
        if not any(stage(json.loads(p.read_text()), key).get("status") == want for p in task_files(repo)):
            fails.append(f"{key} 상태가 {want}인 작업이 없어요")
    if expect.get("copy"):
        fails += judge_copy(repo, expect)
    if expect.get("personal"):
        fails += judge_personal(repo, env, expect["personal"])
    for word in expect.get("resultMentions") or []:
        if word not in result:
            fails.append(f"마지막 답에 '{word}'가 없어요 — 답 끝: {result.strip()[-300:]}")
    if expect.get("srcUnchanged"):
        changed = sh(repo, "git", "status", "--porcelain", "--", "src").stdout.strip()
        if changed:
            fails.append(f"승인 전에 src가 바뀌었어요: {changed.splitlines()[:5]}")
    return fails


def run_case(case_dir, args):
    case = json.loads((case_dir / "case.json").read_text())
    fixture = case_dir / "fixture"
    tmp = Path(tempfile.mkdtemp(prefix=f"flow-regress-{case_dir.name}-"))
    repo = tmp / "repo"
    shutil.copytree(fixture, repo)
    for cmd in (("git", "init", "-q", "-b", "main"), ("git", "add", "-A"),
                ("git", "-c", "user.email=regress@local", "-c", "user.name=regress", "commit", "-qm", "fixture"),
                ("git", "switch", "-q", "-c", case["branch"])):
        sh(repo, *cmd)
    if (case_dir / "branch").is_dir():  # work already done on the branch, committed on top of the fixture
        shutil.copytree(case_dir / "branch", repo, dirs_exist_ok=True)
        sh(repo, "git", "add", "-A")
        sh(repo, "git", "-c", "user.email=regress@local", "-c", "user.name=regress", "commit", "-qm", "branch work")
    cmd = agent_command(args.agent, args.exe, case["prompt"], args.model)
    started = time.time()
    home = tmp / "flow-home"
    if (case_dir / "home").is_dir():
        shutil.copytree(case_dir / "home", home)
    else:
        home.mkdir()
    env = {**os.environ, "FLOW_NO_OPEN": "1", "FLOW_HOME": str(home)}
    try:
        proc = sh(repo, *cmd, env=env, timeout=args.timeout)
        out, code = proc.stdout, proc.returncode
    except subprocess.TimeoutExpired:
        out, code = "", "timeout"
    cost, result = read_answer(args.agent, out)
    run = {"claude": "claude -p", "codex": "codex exec", "cursor": f"{Path(args.exe).name} -p"}[args.agent]
    fails = [f"{run} exit {code}"] if code else []
    fails += judge(repo, fixture, case.get("expect") or {}, env, result)
    if not args.keep and not fails:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"case": case_dir.name, "ok": not fails, "fails": fails, "seconds": round(time.time() - started),
            "cost": cost, "dir": None if not fails and not args.keep else str(repo)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--case", action="append", default=[], help="glob on case names")
    ap.add_argument("-j", "--jobs", type=int, default=1)
    ap.add_argument("--agent", choices=list(AGENTS), default="claude", help="AI tool that runs each case")
    ap.add_argument("--model", help="passed to the agent as its model option")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--keep", action="store_true", help="keep temp repos of passing cases too")
    ap.add_argument("--json", help="write the results to this file")
    args = ap.parse_args()
    cases = sorted(p for p in EVALS.iterdir() if (p / "case.json").is_file()
                   and (not args.case or any(fnmatch.fnmatch(p.name, g) for g in args.case)))
    if not cases:
        sys.exit("사례가 없어요")
    args.exe, problem = preflight(args.agent, Path.home(), shutil.which)
    if problem:
        sys.exit(problem)
    print(f"사례 {len(cases)}개 실행 중 (동시 {args.jobs}, {args.agent})", flush=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda c: run_case(c, args), cases))
    for r in results:
        cost = cost_text(args.agent, r["cost"])
        cost = f" {cost}" if cost else ""
        print(f"{'통과' if r['ok'] else '실패'}  {r['case']}  {r['seconds']}s{cost}")
        for f in r["fails"]:
            print(f"    - {f}")
        if r["dir"]:
            print(f"    저장소: {r['dir']}")
    total = sum(r["cost"] or 0 for r in results)
    print(f"통과 {sum(r['ok'] for r in results)}/{len(results)} · 비용 {cost_text(args.agent, total) or '$0.00'}")
    if args.json:
        Path(args.json).write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")
    sys.exit(0 if all(r["ok"] for r in results) else 1)


if __name__ == "__main__":
    main()
