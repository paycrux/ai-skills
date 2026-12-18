# Issue Number & Base Branch Resolution

Two lookups the PR phase needs only sometimes. Read this when you reach the step that calls for it.

## Contents

- [Issue number resolution](#issue-number-resolution)
- [Base branch resolution](#base-branch-resolution)
- [Branch policy](#branch-policy)

## Issue number resolution

The PR title carries the issue number as a `[{ISSUE_NO}]` prefix. Resolve it in this order and stop
at the first hit.

1. **Flags** — `--no-issue` in `$ARGUMENTS` → no prefix, skip the rest. `--issue <no>` → use that
   value verbatim.

2. **Task id** — the `id` of a `/flow` task JSON changed by this branch, the authoritative source
   when the branch has one. The file name is the id:

   ```bash
   git diff origin/{PR_BASE}..{HEAD_BRANCH} --name-only -- 'docs/*/tasks/*.json'
   ```

   With no flow task, fall back to the `이슈:` header of a legacy plan document from the removed
   `/task-plan` skill: `tasks.html`, or `tasks.md` for older plans. Locate it — prefer one changed by
   this branch, otherwise the `docs/*/plans/tasks.*` matching the branch topic:

   ```bash
   git diff origin/{PR_BASE}..{HEAD_BRANCH} --name-only -- '**/tasks.html' '**/tasks.md'
   ```

   Then (`<li>이슈:` in HTML, `> 이슈:` in markdown):

   ```bash
   grep -m1 -E '^> 이슈:|<li>이슈:' {TASKS_FILE} | sed -E 's/^> 이슈:|<li>이슈:|<\/li>.*$//g; s/^ +| +$//g'
   ```

   Use the value unless it is `없음` or empty.

3. **Branch name** — match `HEAD_BRANCH` against a Jira-style key: 2–10 letters, a hyphen, then
   digits, standing as its own segment.

   ```bash
   echo "{HEAD_BRANCH}" | grep -oE '(^|[/_-])[A-Za-z]{2,10}-[0-9]+([/_-]|$)' | head -1
   ```

   Strip the surrounding delimiters and uppercase the result (`abc-123` → `ABC-123`). Do not ask
   the user to confirm it.

   > Only this pattern counts. A bare number elsewhere in the branch name (`feat/v2-migration`,
   > `fix/500-error`) is not an issue number — fall through to the next step.

4. **Ask** — offer two choices:
   - prompt: `"PR 제목에 붙일 이슈 번호를 알려주세요."`
   - options: `["직접 입력 — 이슈 번호를 입력하면 제목 앞에 [번호]로 붙임", "없음 — 이슈 번호 없이 제목만 사용"]`

   On `직접 입력`, ask for the number in plain conversation (in Korean) and use it verbatim.

## Base branch resolution

When the user selects `master (or main)`, determine which name actually exists in the repository.

1. Query both candidates on the remote:

   ```bash
   git ls-remote --heads origin master main
   ```

2. Decide:
   - **Only one exists** → use that name as `BASE` (do not ask the user)
   - **Both exist** → ask:
     - prompt: `"원격에 master와 main이 모두 있어요. 어느 쪽을 사용할까요?"`
     - options: `["master", "main"]`
   - **Neither exists** → tell the user in Korean:
     `"원격에 master/main 브랜치가 없어요. 브랜치명을 직접 입력해주세요."` and wait for input

3. Store the resolved value in `BASE` and continue.

## Branch policy

A personal file, never committed to any repository: `~/.config/git-pr/branch-policy.json`. It maps
`owner/repo` to the branch PRs target and whether the PR is merged right after it is created.

```json
{ "repos": { "owner/repo": { "base": "staging", "merge": "none",
  "promote": { "from": "staging", "to": "main", "merge": "merge" } } } }
```

`promote` is optional and only `--promote` reads it: the shared root that is promoted (`from`), the
one it goes into (`to`), and whether the promotion PR is merged right after it is created (`merge`
for a regular merge commit, `none` to stop at the PR).

1. Find the repository key:

   ```bash
   gh repo view --json nameWithOwner -q .nameWithOwner
   ```

2. Read the entry. No file, or no entry for this key → `POLICY` is empty and every step asks as
   before. Never create or edit the file on your own; when the user states a new rule for a repo
   ("이 저장소는 staging으로"), offer to add it.

3. Resolve `base`:
   - A plain name (`staging`, `main`) → use it.
   - A pattern ending in `*` (`release/v*`) → the highest version among the matching remote heads:

     ```bash
     git ls-remote --heads origin 'release/v*' | sed 's#.*refs/heads/##' | sort -V | tail -1
     ```

     No match → fall back to asking.

4. Store `POLICY_BASE` and `POLICY_MERGE` (`none` or `squash`). `--base` in `$ARGUMENTS` always wins
   over `POLICY_BASE`.
5. Store `POLICY_PROMOTE_FROM`, `POLICY_PROMOTE_TO` and `POLICY_PROMOTE_MERGE` (`merge` or `none`)
   from `promote`, or leave them empty.
