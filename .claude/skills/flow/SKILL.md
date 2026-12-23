---
name: flow
description: "Run a frontend task from PRD to PR as JSON documents under docs/<domain>/, rendered to linked static HTML pages that open from disk with no server — Figma SOT map per domain, question rounds answered in the page, plan, build, verify, release. A PRD spanning several Jira stories gets a feature document that cuts it into Jira sub-issues (titled with the team's own prefix), worktrees and flow tasks. Every core stage is required; each person can only extend — add their own stages, attach more data to a stage, add their own commands (export, notes-app sync), rename stages and restyle their own pages. Use when the user runs /flow, hands over PRD + Figma links for a screen, hands over a PRD with several Jira story links, reports a bug with a symptom and reproduction steps whose cause is not yet located (a one-file fix with an obvious cause is done directly instead), or asks to change their own flow workflow (내 설정, 단계 이름 바꾸기, 단계 추가, 붙이기, 내 명령, 옵시디언 연동)."
argument-hint: "<PRD link or text> [figma links] [Jira key(s)] — or a task ID to resume"
---

# /flow

Documents live per **domain** — one folder per Figma top-level section (선물하기, 계정 설정, 주문서) —
and every task on that domain is one JSON file inside it. `flow.py build` renders the JSON into
plain HTML pages that link to each other and open straight from disk — no server, nothing to
install, shareable as files. The person answers and ticks in the page; the page keeps that in the
browser's localStorage, and `flow.py pull` reads it back into the JSON. Claude reads and edits the
JSON, then rebuilds — the HTML is always the finished version Claude wrote.

```
01 기획 · 화면 → 02 질문 ⇄ (01 · 03 · 04) → 03 구현 계획 · 구현 → 04 검증 → 05 완료 → 06 배포
```

That is the core catalog, and every stage of it is required. Each person's own
`~/.config/flow/config.json` only extends it: own stages, attachments to a stage, own commands,
stage names and page style. `flow.py workflow <docs>` prints the stages, attachments and commands
this person works with. **Whatever a setting writes into a task carries its own title, so a teammate
without the setting reads and edits the same task.** An own stage is worked from its own
instructions file (`references/personal.md`).

The user acts in four places only: answering questions, approving the plan, unblocking an item,
confirming completion. Everywhere else, keep going.

Read before starting:

- `<skill>/references/schema.md` — the document format: which slot each fact goes in, fixed before collecting anything
- `<skill>/references/documents.md` — layout, JSON shapes, references, the pages, answers, earlier versions
- `<skill>/references/sot-map.md` — the `screen` stage, when the task has a screen
- `<skill>/references/questions.md` — the `grill` stage, every time a round opens or answers arrive
- `<skill>/references/feature.md` — when the request carries a PRD and several Jira stories
- `<skill>/references/personal.md` — when the person asks to change their own workflow, or a task has an own stage, an attachment or a command

`<skill>` is the folder this `SKILL.md` was read from (`~/.claude/skills/flow`, `~/.codex/skills/flow`,
a project's `.claude/skills/flow` …). This skill runs under any agent — Claude Code, Codex, Cursor — so never assume one host's tools; where a step
names one, the other hosts' equivalent is given beside it.
`flow.py` below means `python3 <skill>/scripts/flow.py`. `<docs>` is the repository's
`docs/` folder. Write the full command each time — `F="python3 …"; $F build` fails in zsh, which
does not split a variable into words.

## Step 0: Earlier versions, new or resume, and how big

**Migrate first.** The first time this version runs in a repository, every document an earlier
`/flow` wrote is moved to the current layout before anything else — never work alongside them:

```bash
flow.py migrate <docs>
```

It deletes nothing on its own. It lists the local-server leftovers (`docs/.flow/`, the `"flow"`
script in `package.json`, the port file), marks which are committed to git, and prints where the same
documents now open without a server (`docs/index.html`, `docs/<domain>/index.html`). Show the user
that list and the new paths — the localhost viewer they were using disappears — and run
`flow.py migrate <docs> --apply` only after they agree. It also lists every v1 task folder
(`docs/<task>/` with `data/task.json`) with the domain its Figma node points to. Move each one, then read what it printed — the details are in
`references/documents.md` § Earlier versions:

```bash
flow.py find <docs> --node <node id>            # pick the domain
flow.py migrate <docs> --v1 <docs>/<old-task> --domain <id> [--title "<새 도메인 이름>"]
```

Tell the user in one or two lines what moved; a removed `package.json` script is a shared-repo change.
`migrate` also lists generated pages that an earlier version committed; `--apply` takes them out of
git (`git rm --cached`, files stay) — that removal is part of the next commit.

**Several Jira stories → feature document first.** A PRD with several story links is cut in a
feature document draft (`references/feature.md`): write it, open its page, and stop. On approval run
`flow.py start <docs>/features/<id>/feature.json --approve` in the same turn; it creates the issues,
branches and task skeletons. Worktrees are made the way this environment makes them, not by
`start` — it lists the missing ones and stops, then a rerun continues (`references/feature.md`
§ Start). Each task is then worked in its own worktree from **resume** below.

- First run `flow.py current` (a host with a session-start hook may already have printed it). It
  prints the task whose `branch` is the checked-out one (task line and stage lines); that is the
  task — **resume** it.
- The argument names an existing task → **resume**: `flow.py pull <docs>` (answers left in the
  pages since last time), `flow.py brief <task.json>`, then `flow.py changes <docs>/<domain>` if
  either reports something, and continue at the first stage that is `ask` or `now`. Do not read the
  whole JSON. When the request brings a new problem to a task that is not finished, go to § A new
  problem in an unfinished task before anything else.
- Otherwise → **new**. Find the domain first — never create a folder for a screen that already has one:

```bash
flow.py find <docs> --node <figma node id>   # or --name 선물 / --path src/app/gift
```

| Found | Do |
|---|---|
| A domain matches | add the task there — follow-ups, bugs, copy fixes on a shipped feature included |
| Nothing matches, the task has a screen | `flow.py domain <docs> <id> --title "<한국어>" --figma "<node · name>" --node <id> --path <dir>` |
| Nothing matches, no screen (build, deploy) | one domain per topic, same command without `--node` |
| A design system / component library (a Figma components page) | `--kind components` domain for domain-agnostic parts only; a component that follows one domain's data (an order card, a coupon row) is built in that domain until a second domain uses it |

Then create the task with only the stages it needs; add more the moment a need appears:

| The task | `--stages` | Skip this flow? |
|---|---|---|
| One file, one obvious decision (a copy fix, a constant) | — | Yes. Say so and do it directly |
| A change that does not touch what a screen gets from the server — style, copy, logic, a bug | `tasks` | No |
| A release QA run over the PRs merged since the last release (`--type 통합 테스트`) — data goes straight into the slots of `references/schema.md` § Slots by task type | `plan,grill,verify` | No |
| A screen that draws server data is built or changes what it shows | `plan,screen,tasks` | No |

Whatever the row, add `plan` when a PRD (기획서) section covers the task — a failure branch, a policy,
copy — even with no screen. Never leave `plan` out while the PRD holds rules the task follows.

```bash
flow.py task <docs>/<domain> <JIRA-KEY or short-slug> --title "<한국어 제목>" --type "<기능 개발|기능 수정|버그 수정|통합 테스트>" --stages tasks
flow.py add <docs>/<domain>/tasks/<id>.json grill        # later, when a question needs an answer
```

| When | Add |
|---|---|
| A question needs the user's answer | `grill` |
| The work turns out to change what a screen shows from server data | `screen` |
| A PRD section turns out to cover the task | `plan` |
| A new problem turns up in an unfinished task and needs investigating | `plan` — § A new problem in an unfinished task |
| The result has to be checked on a real screen, state by state | `verify` |
| Requests to the server or PRD remain to hand over at the end | `done` |
| The work has to be confirmed on a deployed environment, or the Jira issue moved after it | `release` |
| An own stage applies (`flow.py workflow` lists it) | `<id>:<key>` |

Add PRD / Figma / Jira URLs to the task's `links` as `{"label", "url"}`.

**After every JSON edit, `flow.py build <docs>`** — the pages are generated, never edited by hand,
and `check` fails while one is out of date. Generated files (pages, `share/`, `.receipts/`) are not
committed: `build` keeps a `# flow:begin … # flow:end` block in `<docs>/.gitignore`, and
`flow.py open <page>` builds before opening, so a fresh checkout opens current pages.

## Step 1: 01 기획 · 화면, the PRD part — when `plan` exists

`plan` and `screen` are two stages in the JSON shown on one page, `01-plan.html`: the PRD part
first, then the screens under a 화면 · SOT 맵 divider. Either one alone still gets the page.

**Read the PRD.**
- Notion: fetch with the script, not a host Notion connector — the edit-time check below needs the
  page's `last_edited_time`, which only the script records:
  `python3 <skill>/../_shared/notion/fetch_notion_markdown.py <url> -o <docs>/<domain>/prd.md --metadata <tmp>/prd-meta.json --check-auth`,
  after `fetch_notion_markdown.py --check` — exit 3 or 4 means notion-cli is missing or logged out;
  follow **Notion CLI** in `_shared/README.md` (announce and install, or ask for the login). When it
  cannot be installed (no npm) → ask the user to paste the section.
- Record where the snapshot came from in the domain's `domain.json` `prd` list:
  `{"label", "url", "snapshot": "prd.md", "lastEdited": "<last_edited_time from the metadata>"}`
  (`references/documents.md` § Layout). A feature document keeps the same entry in `feature.json`.
- A long PRD covers many features. Save the full text to the domain's `prd.md`, list its headings,
  and read only the section(s) this task covers — never the whole document into context.
- Notion exports attachments as signed S3 URLs carrying a temporary security token. Replace each
  `<file src="…">` with the file name before saving `prd.md`; it gets committed.

**Keep the PRD current.** A Notion PRD keeps changing after the snapshot was taken. A plan built
on an old `prd.md` reports features the PRD has since dropped. So `prd.md` is never trusted on
its own date:

1. **Check before every use.** Each time the PRD is consulted, first read the page's last edited
   time. That means writing or revising `plan`, closing a question round, starting a stage, and
   writing a report or a Slack draft that cites the PRD. One call, no body in the conversation:
   `fetch_notion_markdown.py <url> --edited --since <stored lastEdited>`. One entry per page — a PRD split across sub-pages checks every page it cites.
2. **Same time** (exit 0, `same …`) → continue with `prd.md`.
3. **Different time** (exit 5, `changed <old> -> <new>`) → fetch the page again over `prd.md` the
   same way as the first fetch, set `lastEdited` to the new time, and commit both. The earlier text
   stays in git history; keep no second copy. `prd.md` is only ever written whole by the fetch,
   never edited by hand, so `git diff` on it always shows what the PRD changed.
4. **Re-read only what the task uses.** Open only the sections this task cites, never the full diff.
   Compare every sentence the task quotes (`plan` `sources`, a question's `body`, a decision) with
   the current text. Before any other work, tell the user only the items whose quote no longer
   matches, and which slot cites each one. A dropped feature becomes a scope question in 02.
5. **Name the version.** Every report, quote, export or Slack draft that cites the PRD says which
   version it read: `노션 원본 MM-DD HH:MM 기준`, from `lastEdited` in local time.
6. **Notion unreachable** (exit 4, logged out, no network, no access) → do not go on with the
   snapshot. Tell the user the snapshot's date (`prd.md는 MM-DD HH:MM 판이에요`), what failed, and
   what they can do (log in, or paste the section). Wait for the answer.

**Find the matching section.** Match by name against the Figma section or frame names the user
gave (Figma `계정 설정` ↔ PRD `2-1. 계정 설정`). Then compare the two sides feature by feature:

| Found | Do |
|---|---|
| In both | In scope. Quote it |
| In the PRD section, no Figma frame (회원탈퇴 with no frame) | A scope question in 02 — never silently in or out |
| A Figma frame whose rules live in another PRD section (로그아웃 under `2-2. 설정`) | Read that section too; ask in 02 whether it belongs to this task |
| A PRD heading with no body (`SNS연동 관리 — 참고`) | A question in 02: which source is the spec — Figma annotation, another page, or nobody yet |

**Write the stage** (`stages.plan`) into its slots (`references/schema.md`): `sources` with only the
sentences this task depends on, verbatim, with their section number; `scope` with one row per feature
(함 / 안 함 / 질문 — out-of-scope work is a row, not a text block); `now` with one row per code area
when the task changes existing code; user-facing copy (snackbar, modal, inline error) quoted exactly
— the screen part and 03 cite it from here; `design` with one row per screen: 화면 · 링크 (Figma node,
`[Figma](url)`) · 이미지 (a capture or draft image path), links and images only, no prose about the
design. Conclusion: what gets built, what does not, which scope questions are open. Status `done`
when none are open, `ask` otherwise. One Figma section bundling several
independent features for several Jira stories belongs in a feature document
(`references/feature.md`); say so before going further.

**Draw the server ↔ app flow** when the task depends on what the server does — an API call, a
payment or issue step, a callback, an error code that picks the screen. Use the `archify` skill and
follow its own instructions, with these fixed choices:

- Type `sequence` for calls back and forth (app → server → external → back, with the failure
  branches as alternatives); `workflow` when it is a process with decision points rather than calls.
- Participants are the ones the reader knows: 사용자, 앱, 결제창 (WebView), 우리 서버, external
  services by name. Labels in Korean; endpoints, error codes and fields as code.
- Source is the PRD and the code you actually read (backend repository when it is available). Mark
  a step nobody confirmed as such instead of guessing it.
- Files go in the domain: candidate `<docs>/<domain>/diagrams/<task>-<slug>.json`, output
  `<docs>/<domain>/diagrams/<task>-<slug>.html`; pass `--out-dir <docs>/<domain>/diagrams/.receipts`
  to `finalize`. Only a passing `finalize` counts.
- Add the `flow` slot to `stages.plan.blocks`:
  `{"slot": "flow", "type": "diagram", "sub": "<what it covers>", "src": "diagrams/<task>-<slug>.html", "height": 600}`.
  Page 01 shows it in place, and the shared copies carry it inside the file.
- When a later answer changes the flow, edit the candidate, rerun `finalize`, rebuild.

A person's `여정 그림` attachment holds the journeys the code is expected to take, drawn from the code
you read (entry → handler → what the screen shows next), never from usage data.

## Step 2: 01 기획 · 화면, the SOT part — when `screen` exists

Follow `references/sot-map.md`. The SOT map belongs to the domain (`screens.json`); the task's
`screen` stage holds only its conclusion — which rows it added or changed, cited as `[[S5]]`. The
task's page 01 draws just the screens and rows the task cites anywhere in its stages, and every
`[[S5]]` inside the task links there; the domain page stays the full map.
Fetch the Figma screenshot and metadata now — this is the stage the design scan belongs to; detailed
spacing and token values are still read at implementation time.

- Edit `screens.json`, `flow.py build`, `flow.py check`, open the domain page (`<docs>/<domain>/index.html`)
  and check every pin sits on its element.
- Each `pending` row becomes a question. Status `ask` while any remain, `done` when none do.

## Step 3: 02 질문 — whenever a question comes up

`flow.py add <task.json> grill` first if the stage does not exist. When the questions are about
states or failure branches, draw them first: `cases` tables above the rounds, each row's UI drawn as
the app's own modal · toast · banner or a Figma capture, and each question pointing at its row. The
page draws each question one to one with its picture: the card sits right under the row it points
at, before the next row (`references/questions.md` § Draw the cases first). Every question carries its `intent` (why we
ask), every decision its `reason` (why they chose), and the task its `intent` (what the feature is
for) — § Intent. Follow `references/questions.md`:
write the round into `stages.grill.rounds`, `flow.py open <docs>/<domain>/<task>/02-grill.html` (name `R<n>` in chat),
and stop:

```
화면과 데이터 흐름을 정리했어요. 확인이 필요한 3건을 질문으로 올렸어요.
열린 페이지에서 답을 고르면 브라우저에 자동으로 저장돼요. 다 쓰면 "답 썼어"라고 알려 주세요.
(Safari에서 열었다면 '답 복사'를 누른 뒤 "복사했어"라고 알려 주세요.)
```

On "답 썼어": `flow.py pull <docs>`; on "복사했어": `flow.py pull <docs> --clipboard`. Then
`flow.py changes <docs>/<domain>`, handle every printed line — write decisions as full sentences,
apply them to 01 / 03, record `appliedTo` — `flow.py clear <file> --id R1-Q2 …`, `flow.py build`.
Loop until no round is open. A decided answer the user changes later arrives the same way and must
be re-applied, never ignored.

## Step 4: 03 구현 계획

Write `stages.tasks` from the conclusions of the stages that exist (plus the `screens.json` rows you
cite). For a `tasks`-only task, the conclusion carries the scope in one or two sentences.

- One `phase` slot per Phase (`"slot": "phase", "id": "P1"`), ordered bottom-up: types · constants →
  data · API → state · hooks → UI → wiring. All Phases split on that one axis; screen work groups by
  screen, and one piece of UI (a menu, a panel) lives in exactly one Phase. A Phase ends in something
  checkable; its last item is `P<n>-V` `검증: …` with the command or screen check — never a separate
  마무리 Phase whose item repeats the checks.
- A Phase reads 테스트 → 구현 → 검증. Before its items, `tests` names the test written first (TDD):
  `{"core": "<the one behavior the Phase must keep>", "items": ["<test case>", …], "file": "<test file>"}`.
  Not the full test code — the core test and the list of cases. A Phase that only changes documents
  lists the check commands it has to pass. `check` fails a Phase of an unfinished plan without it
  (`no-tests`). The page draws 테스트 (core and cases), 구현 (the items), 검증 (`P<n>-V`) in that order.
- Each item reads title > intent > files and reuse. The title names what gets built. The first row
  is `의도`: why it is built, the purpose this item serves for the user or the next reader, in one
  sentence; a grill decision it carries out follows as a `결정` row (`[[R1-Q2]] …`). The page draws both
  right under the title. Then `파일`, `SOT` (`[[S5]] [[S6]]`), `재사용` / `패턴` from a real look at the
  codebase, drawn small below. Do not restate behavior the SOT map already holds; cite the row.
  `check` fails an item of an unfinished plan without `의도` (`no-intent`); `P<n>-V` items are exempt.
- Explore only enough to fill `재사용` / `패턴` for every item, or to confirm nothing exists.
- Status `ask`, `flow.py open <docs>/<domain>/<task>/03-tasks.html`, and stop for approval:

```
계획을 세웠어요. Phase 3개예요: 데이터 → 화면 → 화면 밖 상태.
열린 페이지에서 보시고 고칠 곳을 알려 주세요. 괜찮으면 "진행해"라고 해 주세요.
```

## Step 5: 구현

On approval set `tasks` to `now` and work Phase by Phase. When the task ID is a Jira key and a
transition path is recorded (`references/feature.md` § Jira), run `flow.py jira <task.json> start`
first — it walks the issue to 작업 중 one transition at a time.

- After each item set its `done: true`. After each Phase run its `검증:` command; a failure is fixed
  before the next Phase.
- An item that needs a decision nobody made (copy that exists nowhere, a field with no source):
  add a round, put a `["blocker", "[[R2-Q1]] …"]` row on the item, set `tasks` to `ask`, and **keep
  doing every item that does not depend on it**. Ask once, when the independent work is done.
- Decisions made while building go on the item as a `결정` row and stay after it is checked.
- An item built on an in-memory stub because its API does not exist yet gets a
  `["stub", "<what is missing>"]` row (`["stub", "2차 인증 API 없음 — in-memory로 응답"]`). It can be
  ticked, but it is not usable: the page draws it 🟡, `current` and the feature page show
  `진행 중 (stub n건)`, and `check` / `prune` refuse 05 완료 while any stub row remains. Remove the row
  only when the real API is wired in. When the PR has to merge on a stub, keep the row, say what is
  missing in the PR, and leave 05 완료 `now`: the task stays 진행 중 until a later change wires the
  real API, removes the row and finishes it. Never delete the row to finish.
- Update the conclusion at each Phase boundary, in sentences.

**A `버그 수정` task fixes test-first.** Phase 1 is the reproduction, and the fix is code only.
Already in the 03 plan, the reproduction item carries `["테스트", "<code>src/foo.test.ts</code>"]`
naming the test file it will write — not only a `파일` row; `실패 커밋` is added once committed:

1. Write a test that reproduces the bug. Run it and see it fail for the reported reason.
2. Commit the test alone. Put `["테스트", "<code>src/foo.test.ts</code>"]` and
   `["실패 커밋", "<code><short sha></code>"]` rows on the item.
3. Fix the code until the test passes. The test file stays as committed — `flow.py check` fails
   when it differs from the 실패 커밋 in history or in the working tree.
4. No test runner in the project → the reproduction is a script that exits non-zero while the bug
   is there (a `browse` command chain, a `node` script), recorded the same way. When even that is
   impossible, add the `verify` stage and check the fix on the screen; `check` fails a finished
   `버그 수정` task with neither a 테스트 row nor a `verify` stage.

## Step 6: 04 검증 — when `verify` exists

Without it, verification is the Phases' `검증:` items. Otherwise fill `stages.verify`: one item per
off-screen state (`V3`: `[[X3]] …`), plus the screens' main states.

- Check each on the real screen — headless browser for web (`/browse`), simulator or device for
  apps. Mark done only what you actually saw. To capture a flow page itself headless, serve `<docs>`
  with `python3 -m http.server` and load it over `http://` — a `file://` load renders blank.
- A defect you find while checking an item — the item's own title or `검증:` line is not met → a
  `B<n>` item in the 버그 checklist (증상 · 재현 · 원인 as rows), a `B<n> 수정` item in `tasks`, fix,
  re-check. Three failed attempts on one bug → stop and ask.
- Anything else is not a `B<n>`: a problem the user brings, or one no plan item claimed to handle —
  its cause has to be investigated, or there is more than one way to fix it. It goes back to the plan
  (§ A new problem in an unfinished task).
- Finish with the project's deterministic commands (typecheck, lint, tests); only exit codes count.
- Then a second look from a fresh context, so the verdict does not inherit this session's
  assumptions: `flow.py verify <task.json> --cmd "<typecheck>" --cmd "<tests>" [--repo <code repo>]`.
  It runs a fresh non-interactive session of the agent CLI you run under (`claude -p` or
  `codex exec` in a read-only sandbox — pass `--agent claude|codex` to say which) with only the
  commands named, hands it the items and
  their evidence rows but not the conclusions or `결정` rows, and writes
  `<docs>/<domain>/verify/<task>.json`. Exit 1 means a `fail` verdict or a failed command — treat
  each as a `B<n>` bug. `unknown` items are the ones left for the user's look below.
- Status `ask`, open the page, and stop for the user's own look at the screen.

## Step 7: 05 완료

Implementation alone does not finish a task: every task that changed code goes through this step.
Add the stage first when it is missing (`flow.py add <task.json> done`). Work its checklist in order
— each item is ticked only when it actually happened:

- D1: rewrite SOT evidence from plan-time guesses to real `file:line`, update `base` to the current
  short SHAs.
- D2: list every remaining `calc` row and server or PRD request as rows of the `requests` slot
  (받는 쪽 · 요청 · 근거); with none, leave the slot out.
- D3: run the host's code review on the branch's changes (`/code-review` in Claude Code, `/review`
  in Codex; with neither, review the diff yourself against the plan) and fix what is critical. Refactor only what it
  flags.
- D4: after those fixes, run the deterministic commands again (typecheck, lint, tests) — only exit
  codes count. With `verify`, that stage must be `done` too; a fix after it re-runs what it covers.
  `flow.py check <docs>/<domain>` must pass.
- Jira key with a recorded path → `flow.py jira <task.json> done`: the done comment, then the walk
  toward the done status. A transition with a precondition (a dev deploy) is not taken — it shows on
  the feature page as 사람이 옮길 것.
- D5, the PR, comes only after D3 and D4. Ask whether to open one now. On yes, invoke
  the `git-pr` skill with `--mode pr` (Claude Code: the Skill tool; elsewhere read its `SKILL.md`
  and follow it) — it links this task, skips the review D3 already ran, and
  still shows the draft before creating anything. Add the PR URL it returns to the task's `links`
  and tick D5. On no, tick D5 and say "PR 없음" in the stage conclusion. Never run `gh pr create`
  from this skill.
- The 05 page is the PR as opened. Copy the PR body into the stage: 구현사항 → `changes` (one block
  per PR subsection), 특이사항 → `notes`, 핵심 리뷰 포인트 → `review`, each the same lines as the PR.
  Implementation screens are uploaded to the PR the way `git-pr` attaches media, and their GitHub
  image URLs written into `screens` (화면 · 전 · 후), so this page shows the same images.
  The conclusion is the PR link and title, then what is left for a person. The D checklist stays as
  the gate below them.
- Set `done` to `done` with its conclusion. Only now is the task finished — every stage done and
  D1–D5 ticked; a merge is not waited for. In the same turn run `flow.py prune <task.json>`: the
  question rounds keep only title, intent, decision and reason, checklist items only their `결정`,
  `파일`, `테스트` and `실패 커밋` rows; it rebuilds the pages. The full record stays in git
  history, and a later fix (PR review included) is a follow-up below, not a reopened task.
  That holds only once the task is finished: a new problem found before this point — during 04,
  or with D items still open — goes back to the plan (§ A new problem in an unfinished task), never
  into `followUps`.
- `prune` refuses a task that is not finished — no 05 stage, or an unticked D item. A task whose
  other stages are all done but has no finished 05 shows as 진행 중, never 완료, and
  `flow.py current` says what is left. `check` fails on a finished task without `pruned`.

## Step 8: 06 배포 — when `release` exists

Only when the result has to be confirmed on a deployed environment, or the Jira issue moves only
after a deploy. L1: the change is on dev or stg (name the build or deploy). L2: the main states seen
on that environment. L3: the Jira issue walked to its done status — a transition only a person can
take is written in the conclusion as 사람이 옮길 것. Set `release` to `done` with its conclusion,
then `prune` as in Step 7; `prune` waits for every stage, this one included.

## Own stages, attachments, commands and the person's own workflow

A task stage keyed `<id>:<key>` is a person's own stage. Read its instructions file first
(`flow.py brief <task.json> --stage <key>` prints the path), work it like any stage, and set it
`done` only when its `check` command passes — `flow.py check` runs it. A person can also attach to a
core stage: `flow.py brief --stage <key>` then prints the instructions and the fields to collect into
`stages.<key>.ext.<id>` together with its `title` — collect them like any data (inferred marked,
`unknown` when nobody can say). A person's own commands run with `flow.py run <docs> <name>`; those
marked `on: "build"` run after every build.
When the person asks to change how they work with flow (add a stage, collect more on a stage, add a
feature of their own, rename, restyle their pages, keep their own data), follow
`references/personal.md`: edit their `~/.config/flow/config.json`, never the team's
`flow.config.json`, unless they say the change is for the whole team. No stage can be turned off;
say so and offer what fits.

## A new problem in an unfinished task

A task not yet finished (any stage not `done`, or a D item unticked — `flow.py current` says which)
can turn up a related new problem the plan did not cover: a symptom seen in 04, a case the fix
missed, anything whose cause has to be investigated or that has more than one fix. It goes back
through the plan inside the same task — hypothesis, investigation, plan, then 03 again — and the
investigation lives in `stages.plan`, never in `grill` blocks, `verify` or `tasks` rows:

1. `flow.py add <task.json> plan` when the task has no `plan`; it makes the stage with status `now`.
   When `plan` exists, append to its `stages.plan.blocks` and set it back to `now`. Either way set
   the stage that was `now` to `wait` — `check` fails with two `now` stages.
2. Write the investigation into the `problem-*` slots, each with `"name": "<the problem>"`: the symptom
   and its cause in `problem-cause`, with the evidence as real `file:line` (`<code>src/foo.ts:42</code>`)
   read in the code, not guessed; the candidate fixes in `problem-fixes` (수정안 · 바꾸는 곳 · 장점 · 단점,
   one row per option — never an HTML `<table>` inside a text block); the recommendation and its reason
   in `problem-pick`. Add one `conclusion` item
   naming the new problem and the recommended fix.
3. A choice the user has to make (which fix, whether it is in scope) → a `grill` round
   (§ Step 3) whose question points at the plan's table instead of repeating it, `plan` set to
   `ask`, and stop. Without one, `plan` is `done`.
4. Back to 03: add the fix as a new Phase or items in `tasks` (for a `버그 수정` task, test-first as
   in Step 5), set `tasks` to `ask` for approval, and continue from there; 04 and 05 are worked again
   for the new items.

Nothing on this path goes outside the task: no external document (Claude Docs, a Notion page, an
artifact, a separate markdown file) and no `followUps` line. The task page is where it is read.

## Follow-ups on a finished task

A direct change (no new task) to a file a **finished** task covers is recorded on that task, one line:

```bash
flow.py find <docs> --path <file>                       # which task covers it
flow.py log <docs> --file <file> -m "<한 줄: 무엇을 고쳤는지>" [--sha <short sha>] [--task <id>]
```

`flow.py log` and `followUps` are only for a committed change to files, on a finished task. `--sha`
defaults to `HEAD`, so run it after the commit. `log` refuses a task that is not finished, a call
without `--file`, and a commit that did not change the named files — an investigation with no code
change is never a follow-up; on an unfinished task it goes in the plan (§ above), and on a finished
task a new problem is a new task. No covering task → nothing to record; the commit message is the
record.

That log line is for developers. When the change makes the screen differ from the PRD or Figma, the
note 기획 · 디자인 see is the `ssot-drift` label and comment `git-pr` puts on the original Jira issue
after asking in the PR draft (`git-pr/references/ssot-drift.md`). A property the team does not design
(animation, motion) is declared once in the domain's `screens.json` `codeOwned` with its `file:line`
and is not drift (`references/sot-map.md`).

## Sharing outside the flow

The pages are the wrong thing to send to 기획 · 디자인 or 백엔드: they mix both audiences, show
internal IDs, and an answer typed in them stays in the reader's own browser. So every page of a task
with a `grill` stage carries a 내보내기 menu at the top right: 텍스트 복사 per audience (Markdown on
the clipboard for a Slack message or Jira comment). An HTML copy (drawn case tables, images inside,
one file to attach) is written only when asked:
`flow.py export <task.json> --to plan|backend --format html|md [-o FILE] [--copy]` →
`<docs>/<domain>/<task>/share/`.

- 기획 · 디자인: each cases table with the questions it holds right below it; code-only cells
  (`enum`) and context rows (`enum`, `서버`, `코드`, `API`, `스키마`) left out.
- 백엔드: the requests with their code evidence, then what is already decided.
- IDs show as names (‘일부 발급 실패, 실패분 환불 성공’, 질문 2); nothing to answer in the file.
  With no open question for that audience the copy is titled 확정본 instead of a request.
- Keep `to` set on every question someone outside must settle (`references/questions.md`) — it
  decides which copy a question lands in.
- Answers come back in the thread. When the user pastes them, record them as chat answers
  (`references/questions.md` § When answers cannot come from the page) and continue from there;
  a reason given in the thread goes into `reason` with `by: "plan"` or `"backend"`.

## Communication Style

Write for a reader who has not implemented this feature and does not share your context:
background before conclusion, no unexplained internal term, one clear line instead of a paragraph
they skip, no filler (전반적으로, ~등을 개선, 안정성 향상), what actually is rather than what
was intended, and plain sentences that name who does what. Full rules: `<skill>/../../rules/writing.md`.

This applies to chat and to every sentence in the JSON — conclusions, decisions, `rule` and `note`.
The stricter Sentence rules below are for the JSON only; chat, PR bodies and Slack drafts do not use them.
Sentences are written after the facts sit in their slots (Rules: **Format first**).
`flow.py check` catches what a pattern can see — a block outside the form, a sentence stated twice, a
Phase no conclusion covers, `~` ranges, `문제 3` pointers, bare identifiers.
Chat messages at a stop are two or three lines plus what the user should do; the detail is in the page.

### Sentence rules

Every sentence in the document follows a controlled style adapted from ASD-STE100 (Simplified
Technical English, the controlled language of aerospace maintenance manuals), applied about 80% of the
way. It is the strict form of `rules/writing.md` rule 10. This covers every slot: conclusions, table cells, `text` blocks, question `body` and
`recommendation`, decisions, `rule` and `note`. Quotes in `sources` and `said` stay verbatim.

- **One fact per sentence.** Do not chain facts with `~이고`, `~하며`, `~해서` or commas. End the
  sentence and start a new one.
- **Short sentences.** At most 15 eojeol (space-separated Korean words) for a description, 12 for an
  instruction. A longer sentence is two facts — split it.
- **Name the actor, active voice.** Say who does it: `렌더러가`, `check가`, `사람이`. Never leave the
  subject for the reader to guess.
- **One word, one meaning.** Use one term for one thing across the whole task: 칸 (slot), 열 (table
  column), 묶음 (group), 블록 (JSON block), 머리글 (table header). Do not switch to a synonym. Call a
  branch or option by its full name (`갈래 A`, not `A`).
- **Repeat the noun instead of a pronoun** when `이것`, `그`, `위` could point at more than one thing.
- **Literal words only.** No metaphor or slang: `화면 위에 고정된`, not `떠 있는`; `충돌한다`, not
  `부딪힌다`.
- **Lists in a sentence get a colon.** When a sentence names several items, write `다음 세 가지다: A,
  B, C` instead of folding them into a clause.
- **Instructions are imperative, one action each.** One step per line in a procedure.

Where the rules meet the form:

- **A table cell** holds one fact per line, joined with `<br>`, and at most two sentences per line.
  `check` fails on three (`cell-prose`). A cell that names things (a scope row, a column of file
  names) stays a short noun phrase. Do not turn a name into a sentence.
- **A conclusion** keeps its 2–5 item limit. Short sentences raise the count, so merge items on one
  axis into one item of at most two short sentences.

```
❌ 갈래 C의 행 ID 링크, 역링크, 링크 미리보기, 통합 검색은 A와 부딪히지 않아 그대로 얹는다.
✅ 갈래 C의 기능 네 개는 갈래 A와 충돌하지 않는다. 이 기능을 그대로 합친다.

❌ 마우스를 미리보기 위로 옮겨도 닫히지 않고, 벗어나면 0.3초 뒤 닫힌다.
✅ 마우스가 미리보기 위에 있으면 미리보기는 열린 상태로 있다.<br>마우스가 나가면 0.3초 뒤에 닫는다.

❌ 선을 없애라는 말인지, 선이 들쭉날쭉하다는 말인지는 원문만으로 정할 수 없다.
✅ 이 말의 뜻은 두 가지 중 하나다: 선을 없애라, 또는 선의 위치가 고르지 않다. 원문으로는 정할 수 없다.
```

## Rules

- **One domain, one folder** — find before creating; a task on an existing screen goes into that domain's `tasks/`
- **Conclusions and decisions are sentences a person can read.** Never a dotted chain of keywords,
  never a paragraph of several facts — one fact per conclusion item, and a decision lives where it was applied
- **Every sentence follows the sentence rules** — short, one fact, the actor named, one term per thing
  (Communication Style § Sentence rules)
- **Reference by ID, never by path** — `[[S5]]`, `[[R2-Q1]]`, `[[APP-451#P2]]`, `[[login/S3]]`; IDs are never renumbered or reused
- **Read the brief, not the file** — `flow.py brief`, plus `--stage <key>` for the stage at hand
- **Earlier versions are migrated before any work** — `flow.py migrate <docs>`; `check` fails while any remain
- **The pages are generated** — edit the JSON, then `flow.py build`; never edit an HTML page by hand
- **Answers come from the page through `pull`** — never ask the user to paste an answer the page already holds
- **Share an export, never the pages** — the 내보내기 menu on each task page; the person picks audience and format
- **A `"by": "user"` mark is handled, then cleared** — `changes` lists them, `clear` removes them; `check` fails while any remain
- **A revised answer is re-applied everywhere its `appliedTo` lists** before anything else continues
- **Check the PRD's edit time before reading it** — `fetch_notion_markdown.py --edited --since`;
  a changed page is fetched again over `prd.md`, and a failed check stops the work (Step 1 § Keep the PRD current)
- **Never invent user-facing text** — no copy in PRD or Figma means a question, with a `blocker`
- **A blocker stops only its item** — independent work continues; ask once at a natural pause
- **A stub is not done** — an item standing on an in-memory stub keeps its `stub` row until the real API replaces it
- **A new problem in an unfinished task goes back to its `plan`** — investigation, `file:line`
  evidence, fix comparison table and recommendation as plan blocks; never `followUps`, never an external document
- **Never write legacy documents** — anything under `docs/` outside a domain folder is read only
- **`flow.py check` passes before reporting a stage done**
- **Format first** — every block fills a slot from `references/schema.md`; a fact goes in one slot row
  and is cited by ID everywhere else — classified so nothing is said twice, split in two or left out
- **Create a stage only when the task needs it** — `add` it at the moment the need appears, never "just in case"
- **Every core stage is required; personal settings only extend** — own stages, attachments and
  commands add; labels and style change only that person's pages. What a setting writes into a task
  carries its title, so the task reads the same without it (`references/personal.md`)
- **What went in without a person is marked** — a value from the conversation or the code gets
  `reason.by` or item `by: "inferred"` (`intent` `guess`); a stop you went past at the person's word
  goes in `skipped`; an item nobody can settle gets `unknown` with what is missing — never invent it
- **Open a page only at a stop** — `flow.py open <file>` builds, then opens the OS default browser; elsewhere print the path
- **Generated files are never committed** — pages, `share/`, `.receipts/`; JSON, `prd.md`, Figma images and structure XML are
- **A feature document only shows and records** — progress is read from each row's task; work is never sent to another session
- **Portable by default** — when the host cannot open a browser or read its storage, ask the same
  questions in chat and record the answers in the JSON yourself
- Document text is Korean; this file and the references are English
- **After editing this skill, replay the past cases** — `python3 scripts/regress.py -j 5` (about
  $3, a few minutes; `--agent codex` or `--agent cursor` runs them under that tool). Each case in `evals/<name>/` is a fixture repository plus the request once
  made there; it passes only on `flow.py check` and file checks, never on an LLM's opinion. A new
  rule worth keeping gets a case
