---
name: git-pr
description: "Full Git PR workflow: choose git-only, PR-only, or both. Claude may invoke it itself when the user asks to push a branch or open a PR, and /flow invokes it at 05 완료 once the user agrees to a PR — the draft is always shown for confirmation before anything is created. Branch modes: create fresh branch from base, or commit/push current branch with optional suffix sub-branch and rebase. Handles staged and unstaged changes. Use /git-pr [--finish] [--promote] [--mode git|pr|both] [--new <name>] [--suffix <dev|stg>] [--base <branch>] [--no-rebase] [--also-pr <branch>] [--preview] [--issue <no>] [--no-issue] [--review|--no-review] [--shots <both|after|none>] [--draft|--ready]"
argument-hint: "[--finish] [--promote] [--mode git|pr|both] [--new <name>] [--suffix <dev|stg>] [--base <branch>] [--no-rebase] [--also-pr <branch>] [--preview] [--issue <no>] [--no-issue] [--review|--no-review] [--shots <both|after|none>] [--draft|--ready]"
allowed-tools: Bash, AskUserQuestion, Read, Write, Edit, Skill, Grep, Glob
---

# /git-pr — Git PR Workflow

> All quoted prompts and options are the literal Korean text shown to the user. Emit them verbatim.
> Where the host provides `AskUserQuestion`, use it. Where it does not (Cursor, Codex), ask the same
> question in plain conversation and list the same options — every step here must work either way.

## Step 0: Branch policy

Before anything else, read the personal branch policy via **Branch policy** in
`${CLAUDE_SKILL_DIR}/references/resolution.md`. It sets `POLICY_BASE` and `POLICY_MERGE`, or leaves
them empty. Wherever a step below asks for a base branch, a set `POLICY_BASE` answers it — do not
ask, and show the base in the draft so the user can still correct it.

### `--finish` — one command to wrap up the current branch

`--finish`, or the user saying 마무리해줘 / 정리해서 올려줘, presets every choice:

- mode `both`, current branch, no suffix, rebase onto `POLICY_BASE`
- working tree: stage everything (`git add -A`) and commit without asking which files — the user's
  global rule; write the Korean commit message yourself from the diff
- pre-PR review runs without asking, at level `medium` (`/code-review medium`)
- after the PR is created: `POLICY_MERGE` is `squash` → `gh pr merge <url> --squash --delete-branch`
  then `git switch {PR_BASE} && git pull --ff-only`; `none` → stop at the PR

`--finish` needs `POLICY_BASE`. Without it, ask for the base once and offer to save it to the policy
file. The draft confirmation (Confirm and create) still runs — `--finish` removes questions, never
that check.

### `--promote` — promote one shared root into the next

`--promote`, or the user saying 승격해줘 / staging → main 올려줘 / main에 반영 PR, opens the PR
that carries a shared root into the next one (`staging` → `main`, `develop` → `main`). The
policy's `promote` entry (`POLICY_PROMOTE_FROM`, `POLICY_PROMOTE_TO`, `POLICY_PROMOTE_MERGE`, see
**Branch policy**) names both roots. No entry → ask for the two branches once and offer to save
them to the policy file. `--promote` skips Step 1 and every branch step below: it never commits,
rebases or pushes.

1. `git fetch origin {FROM} {TO}`. Nothing in `origin/{TO}..origin/{FROM}` → say
   `"{FROM}의 변경이 이미 {TO}에 모두 들어가 있어요."` and stop.
2. An open PR from `{FROM}` to `{TO}` already exists (`gh pr list --head {FROM} --base {TO}
   --state open`) → show its URL, title and checks (`gh pr view <url> --json
   title,mergeStateStatus,statusCheckRollup`), ask `"열려 있는 승격 PR을 머지할까요?"` with
   `["머지", "그대로 두기"]`, and go to step 5 only on `머지`.
3. No commit, rebase or push: both branches are shared roots. Skip the pre-PR review — every
   change already passed review on its way into `{FROM}`. Skip screenshots and drift.
4. Draft: title `{FROM} → {TO} 반영 ({M}/{D})`, `{M}/{D}` being today's month and day (`12/17`). Body: under `## 변경사항`, one bullet per PR merged into
   `{FROM}` since `{TO}` (from `git log --first-parent --format=%s origin/{TO}..origin/{FROM}`,
   the `(#N)` suffix kept as the link), nothing else. Show it through the usual Confirm and create
   step, then `gh pr create --head {FROM} --base {TO} --body-file {REPO_ROOT}/.pr-body.tmp.md`.
   Confirm and create and its Clean up run as usual, with `HEAD_BRANCH` = `{FROM}` and
   `PR_BASE` = `{TO}`; step 2 above already did the open-PR check.
5. A check failing or `mergeStateStatus` other than `CLEAN` → report it and stop without merging.
   Otherwise, `POLICY_PROMOTE_MERGE` is `merge` → `gh pr merge <url> --merge` (a regular merge commit: a
   squash copies the commits under new SHAs, so the two roots diverge and the next promotion conflicts). Never `--delete-branch`. `none` →
   stop at the PR. Report the URL and whether it merged.

## Step 1: Choose the operation

If `--mode` is not in `$ARGUMENTS`, call `AskUserQuestion` with:
- prompt: `"어떤 작업을 진행할까요?"`
- options: `["git — 브랜치 작업만 (PR 생성 없음)", "pr — PR만 생성 (현재 브랜치 기준)", "both — 브랜치 작업 + PR 생성"]`

If `--mode git|pr|both` or `--finish` is provided, skip Step 1.

---

## Step 2: Branch strategy (skip if mode is `pr`)

Call `AskUserQuestion` with:
- prompt: `"브랜치를 어떻게 할까요?"`
- options: `["새 브랜치 생성 — base 브랜치(develop/master(or main)/staging)에서 새로 분기", "현재 브랜치 사용 — 커밋·푸시 후 선택적으로 서브 브랜치 생성 및 리베이스"]`

If `--new <name>` is in `$ARGUMENTS` → New branch mode, skip Step 2.
If `--suffix` or no branch flags → Current branch mode, skip Step 2.

---

## Step 3: Handle working tree changes (skip if mode is `pr`)

Run:

```bash
git diff --quiet && git diff --cached --quiet && echo "clean" || echo "dirty"
```

```bash
git diff --cached --quiet && echo "no_staged" || echo "has_staged"
```

```bash
git diff --quiet && echo "no_unstaged" || echo "has_unstaged"
```

### Case A: both staged and unstaged changes

Call `AskUserQuestion` with:
- prompt: `"스테이징된 변경사항과 스테이징 안 된 변경사항이 모두 있어요. 어떻게 처리할까요?"`
- options: `["전체 스테이징 후 커밋 — git add -A 후 커밋", "스테이징된 것만 커밋 — 스테이징 안 된 변경사항은 그대로 유지", "전체 스태시 — git stash로 임시 보관 후 브랜치 작업 완료 뒤 복원"]`

### Case B: staged only

Ask for a commit message in plain conversation (in Korean), then commit:

```bash
git commit -m "<message>"
```

### Case C: unstaged only

Call `AskUserQuestion` with:
- prompt: `"스테이징 안 된 변경사항이 있어요. 어떻게 처리할까요?"`
- options: `["전체 스테이징 후 커밋 — git add -A 후 커밋", "스태시 — git stash로 임시 보관 후 브랜치 작업 완료 뒤 복원", "그냥 진행 — 변경사항 유지한 채로 진행 (현재 브랜치 모드에서만 가능)"]`

> In New branch mode, `그냥 진행` is not selectable — switching branches requires a clean tree or a stash.

### Case D: clean

No changes; continue.

---

## Mode A — Create a new branch

### A1: Collect options

If not provided via flags:
- Ask for the branch name in plain conversation, in Korean: `"새 브랜치 이름을 입력해주세요"`
- Call `AskUserQuestion` with:
  - prompt: `"어느 브랜치에서 분기할까요?"`
  - options: `["develop", "master (or main)", "staging"]`

> If `master (or main)` is selected, resolve the real branch name via **Base branch resolution** in `${CLAUDE_SKILL_DIR}/references/resolution.md`.

### A2: Execute

```bash
git fetch origin {BASE}
git checkout -b {NEW_BRANCH} origin/{BASE}
git push -u origin {NEW_BRANCH}
```

If a stash was used in Step 3: `git stash pop`

Set `HEAD_BRANCH = {NEW_BRANCH}`.

If mode is `git` → [Report], done.
If mode is `both` → [PR Phase].

---

## Mode B — Use the current branch

### B1: Collect options

If not provided via flags:
- Call `AskUserQuestion` with:
  - prompt: `"서브 브랜치 suffix를 붙일까요? (예: feat/my-feature-dev)"`
  - options: `["dev — -dev 붙여서 서브 브랜치 생성", "stg — -stg 붙여서 서브 브랜치 생성", "없음 — 서브 브랜치 생성 안 함"]`
- Unless `POLICY_BASE` is set (then rebase onto it), call `AskUserQuestion` with:
  - prompt: `"어느 브랜치 기준으로 리베이스할까요?"`
  - options: `["develop", "master (or main)", "staging", "리베이스 안 함"]`

> If `master (or main)` is selected, resolve the real branch name via **Base branch resolution** in `${CLAUDE_SKILL_DIR}/references/resolution.md`.

### B2: Identify the current branch

```bash
git branch --show-current
```

Save as `ORIGIN_BRANCH`.
If a suffix is set: `SUB_BRANCH = {ORIGIN_BRANCH}-{suffix}`.

### B3: Push the origin branch

```bash
git push origin {ORIGIN_BRANCH}
```

### B4: Create the sub-branch (only when a suffix is set)

```bash
git branch -D {SUB_BRANCH} 2>/dev/null || true
git checkout -b {SUB_BRANCH}
```

> Never delete or modify the remote sub-branch.

### B5: Rebase (skip if `없음` or `--no-rebase`)

```bash
git fetch origin {BASE}
git rebase origin/{BASE}
```

On conflict:

1. List the conflicting files:
   ```bash
   git diff --name-only --diff-filter=U
   ```

2. Read each conflicting file and analyze both sides — `<<<<<<< HEAD` (this branch) and the part after `=======` (base branch):
   - Determine the **intent** of each side: new feature, bug fix, or refactor
   - Decide whether both sides must be kept (both-side merge) or one side wins
   - Explain the reasoning and the proposed resolution in Korean

3. Present the proposal via `AskUserQuestion` and get approval:
   - prompt: `"[파일명] 충돌 해결 제안입니다. [판단 근거 + 제안 내용]. 이대로 진행할까요?"`
   - options: `["이대로 진행", "직접 수정할게요 — 잠시 후 계속 진행해주세요"]`

4. On approval, use Edit to remove the conflict markers and apply the resolution. If the user chooses to fix it themselves, wait until they say they are done.

5. After resolving:
   ```bash
   git add {resolved_files}
   git rebase --continue
   ```

6. Repeat 2–5 for further conflicts until the rebase completes.

### B6: Push

```bash
git push --force-with-lease origin {SUB_BRANCH or ORIGIN_BRANCH}
```

### B7: Return to the origin branch (only when a suffix is set)

```bash
git checkout {ORIGIN_BRANCH}
```

If a stash was used in Step 3: `git stash pop`

`HEAD_BRANCH` = `{SUB_BRANCH}` if a suffix is set, else `{ORIGIN_BRANCH}`.

If mode is `git` → [Report], done.
If mode is `both` → [PR Phase].

---

## PR Phase (mode `pr` or `both`)

If mode is `pr` (no branch work was done):

```bash
git branch --show-current
```

Set `HEAD_BRANCH` = current branch.

### Collect PR options

Set `PR_BASE` from `--base`, else `POLICY_BASE`. Only when both are empty, call `AskUserQuestion` with:
- prompt: `"PR의 대상 브랜치(base)를 선택해주세요."`
- options: `["develop", "master (or main)", "staging"]`

> If `master (or main)` is selected, resolve the real branch name via **Base branch resolution** in `${CLAUDE_SKILL_DIR}/references/resolution.md`.

Skip the next question under `--finish` or a set `POLICY_BASE` unless `--also-pr` was given. Otherwise call `AskUserQuestion` with:
- prompt: `"추가로 다른 브랜치에도 PR을 생성할까요? (예: develop → staging 동시 PR)"`
- options: `["없음 — PR 하나만 생성", "직접 입력 — 대상 브랜치를 입력해서 추가 PR 생성"]`

```bash
gh auth status
```

If not authenticated: tell the user in Korean to run `gh auth login`, then stop.

### Flow task

A branch worked with `/flow` changed a task JSON. Find it:

```bash
git diff origin/{PR_BASE}..{HEAD_BRANCH} --name-only -- 'docs/*/tasks/*.json'
```

When there is exactly one, set `FLOW_TASK` to it and read what the task already settled — nothing
more:

```bash
python3 ~/.claude/skills/flow/scripts/flow.py brief {FLOW_TASK}
```

It feeds five steps below: the issue number (resolution.md), the body (R8), SSOT drift, the
pre-PR review, and the test rule. Several task files changed → ask which one the PR closes; none → skip everything
marked `FLOW_TASK`.

### Draft the PR

Analyze the branch changes:

```bash
git log origin/{PR_BASE}..{HEAD_BRANCH} --oneline
```

```bash
git diff origin/{PR_BASE}..{HEAD_BRANCH} --stat
```

```bash
git diff origin/{PR_BASE}..{HEAD_BRANCH} --name-status
```

Read the actual diff of the most substantial files before writing. Grouping requires knowing what the code does, not just which files changed.

Resolve the issue number first via **Issue number resolution** in `${CLAUDE_SKILL_DIR}/references/resolution.md`, then generate:

1. **PR title** — `[{ISSUE_NO}] {요약}`, one line, what this PR does (Korean allowed). `{요약}` never repeats the issue number. When no issue number was resolved, the title is `{요약}` alone with no bracket. Store the finished string as `TITLE`.
2. **PR body** — apply the authoring rules below to `${CLAUDE_SKILL_DIR}/templates/pr-body.template.md`

Read `${CLAUDE_SKILL_DIR}/templates/pr-body.example.md` to calibrate sentence tone and density. It is a writing sample, not content to copy.

---

#### Authoring rules

**Core principle: every line must be verifiable from the diff. Never invent content to fill a section. An empty section is deleted, not filled.**

**R1 — Group by flow, not by commit.**
Group changes into user-facing scenarios or feature flows (`## {flow name}`). One flow spans however many files it needs — data serving (file execution or API call) → state/hook/store → UI rendering. Never order bullets by commit sequence.
If there is only one group, omit the `##` heading and write the bullets directly under `## 변경사항`.

**R2 — Prose and bullets only. No diagrams.**

The PR body carries no mermaid blocks or ASCII art. Images appear only as screenshot cells in the `## 구현 화면` table, produced by [Capture screenshots]. Videos and files the user hands over (a screen recording, an HTML report) also go under `## 구현 화면`, placed as step 7 of `references/screenshots.md` says: a video alone on its own line, a file as a link. If a flow is too tangled to state in bullets, that is a signal to split the group — not to draw it.

**R3 — Bullet form.**
`{대상} — {무엇이 어떻게}`, ending in a noun phrase. State only what the diff shows. Do not describe intent, expected benefit, or effort.

Banned phrasings (delete the bullet if nothing survives): 전반적으로, ~등을 개선, 안정성 향상, 가독성 향상, 코드 정리, 리팩터링 진행, 로직 수정, 기능 보완.

**R4 — Backticks are for identifiers only.**
Use them for: file paths, function/component/type/variable names, CLI commands, environment variables, HTTP endpoints.
Do not use them for: Korean nouns in prose, feature names, screen names, library names used as a sentence subject, or any phrase that reads as natural language.
Hard check: if one bullet needs more than 3 backticked spans, rewrite it — that means it lists identifiers instead of describing a flow.

**R5 — Length ceiling.**
Max 5 bullets per group. If a group exceeds it, split the group or drop the minor details. Do not pad a short PR.

**R6 — `###` sub-headings carry "why" only, in plain language.**
Under a group, a `###` block explains a judgment call or trade-off that the bullets cannot: why this approach over the obvious alternative, what cost it accepts. If it restates a bullet, delete it.

The reviewer did not implement this and does not know the internals you just learned. So:
- Background first, conclusion second. Start from the situation anyone can see, then the choice you made.
- No unexplained internal term — serialization formats, protocol details, library internals, framework behavior. Either spend a sentence on what it is and why it matters here, or leave it out.
- Three sentences maximum. **If the background needs more than that, do not write the block — fold the point into a single bullet under the group.** One line a reviewer understands beats a paragraph they skip.
- A block that a reader can only follow after reading the diff has failed. Delete it.

**R7 — Conditional section.**
`## 구현 화면` is emitted only when its trigger is met. When not met, delete the heading and its `---` separator entirely. Never write `없음`, never leave an empty table.

`## 구현 화면` trigger: the diff changes rendered UI. When [Capture screenshots] ran, fill every cell it produced; only cells whose capture failed stay blank. When it was skipped, keep the template's blank table for the user.

**R8 — A flow task is linked, not retold.**
When `FLOW_TASK` is set, the first line under `## 변경사항` is `flow 작업: \`{FLOW_TASK}\`` — the
pages are generated and not committed, so the JSON path is the link. Use the task's stage
conclusions to name the groups and to check that every bullet is in the diff; never copy its
question rounds or decisions — they stay in the task. Requests still open for the server or the PRD
(the 05 완료 text block) go in one closing bullet group `## 남은 요청` when there are any.

---

### Pre-PR review

Before showing the draft, offer a review of the branch changes:

- prompt: `"PR 생성 전에 변경사항을 리뷰할까요?"`
- options: `["리뷰 실행", "건너뛰기 — 바로 초안 확인"]`

Skip this step entirely when `--no-review` is in `$ARGUMENTS`; run it without asking when
`--review` or `--finish` is. Every path — a direct change or a `/flow` task, with or without `--finish` — runs `/code-review medium`: this is the one review level, and `low` can stop after reading a few hunks. Also skip it when `FLOW_TASK`'s 05 완료 checklist has D3 (`/code-review` and its critical fixes)
and D4 (tests again after them) ticked — `/flow` already reviewed and re-tested this branch; say so
in one line.

**How to run it depends on the host.** The built-in reviews exist only in Claude Code, so they are
an accelerator, not the mechanism:

| Host | Method |
|---|---|
| `/code-review` available | Invoke it as `/code-review medium` — always pass the level, because a bare `/code-review` reuses whatever level was typed last. Also invoke `/security-review` when the diff touches auth, permissions, payments, secrets, or user-supplied input reaching a query or a shell |
| No built-in review (Cursor, Codex, ...) | Read `git diff origin/{PR_BASE}..{HEAD_BRANCH}` and review it against the checklist below |

Fallback checklist — one pass over the diff, reporting only what you can point at a line for:

- 에러·실패 경로가 빠진 곳 (네트워크 실패, 빈 응답, 권한 없음)
- 사용자 입력이 검증 없이 쿼리·명령·렌더링까지 흘러가는 경로
- 이 저장소의 기존 패턴을 두고 새 방식을 도입한 곳
- 남은 디버그 로그, 죽은 코드, 커밋된 임시 파일이나 시크릿
- flow 작업의 화면 밖 상태(`X` 행)·04 검증 항목 중 구현에 반영되지 않은 것 (flow 작업이 없으면 예전 계획의 `spec.html`·`spec.md`)

**What to do with the result:**

- **리뷰는 PR을 막지 않는다.** Show the findings and let the user decide. A review that blocks the
  workflow is a review people learn to skip.
- If the user wants fixes: apply them, commit, push to `HEAD_BRANCH`, then regenerate the draft
  from the updated diff.
- **Never put review findings in the PR body.** The body records what the diff does (R1); a
  reviewer's concerns are not that. Findings go in the conversation, or -- in preview-file mode --
  above the `<!-- ↓↓↓ PR 본문 시작 ↓↓↓ -->` marker where they never reach the PR.
- If no finding survives, say so in one line and move on.

---

### Capture screenshots

Run only when the `## 구현 화면` trigger (R7) is met. It runs after the review so fixes the review produced are already on screen. `--shots none` skips it; `--shots both` or `--shots after` answers the Before question in advance. Otherwise call `AskUserQuestion`:
- prompt: `"구현 화면 스크린샷을 찍어서 PR에 넣을까요?"`
- options: `["찍기 — 모바일은 시뮬레이터·기기, 웹은 헤드리스 브라우저로 촬영", "건너뛰기 — 구현 화면 표는 비워 둠"]`

When capturing, follow `${CLAUDE_SKILL_DIR}/references/screenshots.md` through step 6: it picks the screens, asks whether to capture Before, captures and verifies each image, and fills the table with local paths. Upload happens at [Create the PR].

When the user hands over videos or files for the PR, write their local paths into the body as step 7 of `references/screenshots.md` places them ("Where videos and files go in the body"). Never tell the user to drag a video into the PR page: the script uploads videos and files the same way it uploads images.

Set `HAS_UPLOADS = true` when the body holds at least one local path to upload: a screenshot in the table, a video, or a file.

---

### SSOT drift

Run when the diff changes something a user can see. Follow `${CLAUDE_SKILL_DIR}/references/ssot-drift.md`
steps 1–2: judge whether visible behavior now departs from the PRD or Figma (properties declared in a
domain's `screens.json` `codeOwned` are skipped), and prepare the drift lines and the Jira question
for the draft. Set `DRIFT` to the confirmed lines; it stays empty when nothing drifted, there is no
Jira key, or the user chose `남기지 않기`. The lines never go in the PR body.

---

### Confirm and create

Two review modes. Use **preview-file mode** when `--preview` is in `$ARGUMENTS` or the user asked to review the PR as a markdown document (`미리보기 문서로 먼저 보여줘`, `md로 확인하고 생성해줘`, and similar). Otherwise use inline mode.

Always pass the body via `--body-file`, never `--body "{BODY}"` — a body containing backticks, quotes, or `$` does not survive shell interpolation.

The confirmation also decides `PR_STATE`: `ready` (open for review) or `draft`. `--ready` or
`--draft` in `$ARGUMENTS` presets it — then show only the `생성` and `수정할게요` options, with the
preset state named in the `생성` label. Otherwise both `생성` options below are shown and the one the
user picks sets `PR_STATE`. The state is asked in the same question as the confirmation, never as a
separate one.

#### Inline mode

Show the generated title and body to the user in plain conversation (in Korean), with the drift lines and their question (ssot-drift.md step 2) below the body when there are any, then call `AskUserQuestion` with:
- prompt: `"PR 초안을 확인해주세요. 이대로 생성할까요?"`
- options: `["생성 — 리뷰 요청 상태로", "생성 — draft로", "수정할게요 — 수정 후 다시 확인"]`

If `수정할게요` is chosen, ask what to change in plain conversation, apply the edits, and show the updated draft again. Repeat until confirmed.

On confirmation, write the body to `{REPO_ROOT}/.pr-body.tmp.md` and go to [Create the PR].

#### Preview-file mode

Resolve the repository root:

```bash
git rev-parse --show-toplevel
```

Write the draft to `{REPO_ROOT}/.pr-preview.md` with this exact layout — the preamble is for the user only and never reaches the PR:

```markdown
<!-- /git-pr PR 미리보기 — 생성이 끝나면 이 파일은 자동 삭제됩니다 -->

# {TITLE}

- head: `{HEAD_BRANCH}`
- base: `{PR_BASE}`

이 파일을 직접 수정해도 됩니다. 수정 후 대화에서 "생성"을 고르면 수정된 내용 그대로 올라갑니다.

<!-- ↓↓↓ PR 본문 시작 ↓↓↓ -->

{BODY}
```

Everything below the `<!-- ↓↓↓ PR 본문 시작 ↓↓↓ -->` marker is the PR body, verbatim. The marker line is the only delimiter — do not rely on `---` separators, which occur inside the body itself.

Drift lines (SSOT drift) go in the preamble, above the marker, so they never reach the PR. Ask the drift question in the conversation alongside the confirmation below.

Then tell the user in Korean: the absolute file path, and that they should open it in their editor's markdown preview to check it. Call `AskUserQuestion` with:
- prompt: `"미리보기 문서를 확인해주세요. 이대로 PR을 생성할까요?"`
- options: `["생성 — 리뷰 요청 상태로 (미리보기 파일은 삭제됨)", "생성 — draft로 (미리보기 파일은 삭제됨)", "수정할게요 — 파일을 직접 고쳤거나 요청할 내용이 있음"]`

If `수정할게요` is chosen: **re-read `.pr-preview.md` first** — the user may have edited it directly. Apply any additional requests they state in conversation on top of the file's current content, rewrite the file, and ask again. Repeat until confirmed.

On confirmation, re-read `.pr-preview.md` one final time, and write everything after the marker line to `{REPO_ROOT}/.pr-body.tmp.md`.

#### Create the PR

First check for an open PR from the same branch:

```bash
gh pr list --head {HEAD_BRANCH} --base {PR_BASE} --state open --json url -q '.[].url'
```

A URL there means the push already updated that PR: never open a second one. Offer to replace its
body with the confirmed draft (`gh pr edit <url> --body-file ...`), and report its URL.

**Primary PR:**

```bash
gh pr create --head {HEAD_BRANCH} --base {PR_BASE} --title "{TITLE}" --body-file "{REPO_ROOT}/.pr-body.tmp.md"
```

Add `--draft` when `PR_STATE` is `draft` or `HAS_UPLOADS` is true. When `HAS_UPLOADS` is true, follow step 7 of `${CLAUDE_SKILL_DIR}/references/screenshots.md`: upload the files, swap local paths for URLs, `gh pr edit`, then `gh pr ready` — skip `gh pr ready` when `PR_STATE` is `draft`. The secondary PR is created only after that, from the finished body.

**Secondary PR** (only when an additional PR was requested; add `--draft` when `PR_STATE` is `draft`):

```bash
gh pr create --head {ORIGIN_BRANCH} --base {ALSO_PR_TARGET} --title "{TITLE}" --body-file "{REPO_ROOT}/.pr-body.tmp.md"
```

#### Clean up

Only after every requested PR has been created successfully:

```bash
rm -f "{REPO_ROOT}/.pr-body.tmp.md" "{REPO_ROOT}/.pr-preview.md"
```

When `HAS_UPLOADS` is true and `PR_STATE` is `ready`, the PR must also be published (`gh pr ready`) before cleanup; delete the shots directory named in `references/screenshots.md` at the same time.

If `gh pr create` fails, leave both files in place, report the error in Korean, and let the user retry from the existing preview.

Capture and display all PR URLs.

#### Post SSOT drift

When `DRIFT` is set, post it to the Jira issue now that the PR URL exists — ssot-drift.md step 3. A
failed post does not affect the PR.

---

## Report

Summarize the completed work in Korean:
- Changes: committed / stashed (when applicable)
- Branch: created or pushed (include name and base)
- Sub-branch: created and pushed (when a suffix was used)
- Rebase: onto `origin/{BASE}` (when a rebase ran)
- PR: list of URLs, each marked draft or ready for review (when the PR Phase ran)
- Screenshots: captured cells, and each blank cell with its reason (when screenshots were captured)
- Preview file: deleted (when preview-file mode ran)
- SSOT drift: the Jira key labelled `ssot-drift` and commented on, or the drift lines left for the user
  to pass on (when drift was found)
- Flow task: when `FLOW_TASK` is set and `/flow` invoked this skill, hand the primary PR URL back —
  `/flow` puts it in the task's `links` and ticks D5. Run on its own, say that the task can record
  it with `/flow`.

---

## Rules

- Never delete remote branches
- Use `--force-with-lease` — never bare `--force`
- Never write the branch policy into a repository; it lives only in `~/.config/git-pr/branch-policy.json`
- Merge right after creation only under `--finish` with `POLICY_MERGE` = `squash`, under `--promote` with `POLICY_PROMOTE_MERGE` = `merge`, or when the user asks
- Merge a promotion PR only with `--merge`, never `--squash`, and never delete its head branch
- If rebase has conflicts, resolve them (Read conflicting files → Edit to fix → `git add` → `git rebase --continue`); only abort if resolution is impossible
- Always return to `{ORIGIN_BRANCH}` after sub-branch work
- Only auto-stage with explicit user confirmation (`전체 스테이징 후 커밋`) — `--finish` counts as that confirmation
- Always generate PR title and body from commit log and diff analysis — never use `--fill`
- Always prefix the PR title with `[{ISSUE_NO}]` when an issue number resolves; never invent one, and never write `[없음]` or an empty bracket
- Offer a pre-PR review, and never let its findings block PR creation or leak into the PR body
- Never post to Jira without the drift question answered `남기기`, and never before the PR exists; drift lines stay out of the PR body
- Follow the PR body authoring rules (R1–R7); they override any habit of filling every section
- Never write `없음`, an empty checklist, or an empty table — delete the section instead
- Never leave an unexplained internal term in the body — explain it in a sentence or drop the point to one line (R6)
- Never put a mermaid block or ASCII art in the PR body; images go only in the `구현 화면` table via [Capture screenshots], videos and files under `구현 화면` as `references/screenshots.md` step 7 places them
- Always pass the PR body with `--body-file`, never `--body "{BODY}"`
- Never `git add` or commit `.pr-preview.md` / `.pr-body.tmp.md`; delete them only after the PRs are created
- Fill every `구현 화면` cell a capture produced; leave a cell blank only when its capture failed, and report why
- Never publish a PR whose body still holds a local file path — keep it as a draft until the upload succeeds
- Upload images, videos and files only through `references/screenshots.md` step 7 — it is the one upload procedure
- Always return to `HEAD_BRANCH` after a Before capture, even when the capture failed
- Never claim a test was run or a scenario was verified unless `FLOW_TASK` records it — a ticked `P<n>-V` item, a ticked 04 검증 item, or a `pass` verdict in `docs/<domain>/verify/<task>.json` (legacy plans: `tasks.html` / `tasks.md`)
- If `gh` is not installed, stop and tell the user in Korean
- All user-facing messages and questions must be in Korean
