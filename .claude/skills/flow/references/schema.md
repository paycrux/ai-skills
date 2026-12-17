# Schema — the document format, fixed before any data is collected

A flow document is a form, not a blank page. Before writing a single sentence, decide which slot each
fact goes in. A slot fixes the block's type, its title on the page, its table columns, its row labels
and where it sits. The page draws every slot in its fixed place on the grid, so what a reader sees is
decided by this file, never by the wording of one session.

The source of truth is `scripts/schema.py` (`SLOTS`, `TYPE_SLOTS`, `ROW_LABELS`, `SCOPE_VALUES`). `flow.py check`
validates every unfinished task against it and fails (exit 1) on a block that does not fit; a finished
task gets the same list as notes, and `flow.py check --strict` fails on those too.

## Order of work

1. **Collect into slots.** Read the PRD, the code and the conversation with the slot list open. Each
   fact lands in exactly one slot and one row. A fact that fits no slot is either not needed or belongs
   in a conclusion line.
2. **Classify (MECE) inside each slot.** One axis per slot: `scope` splits by feature, `now` by area of
   the code, Phases by layer or screen. Two rows never describe the same thing; nothing the task touches
   is left without a row.
3. **Then write the sentences** — conclusions last, one fact each, pointing at the slot rows by ID.

## Slots

A block is `{"slot": "<key>", "type": "<type>", …data}`. Leave `title` and `columns` out — the slot
supplies them (a Phase keeps its own `title`; a `problem-*` block names its problem in `name`).
A slot not marked *repeat* holds one block: add rows to it instead of opening a second block.

| Stage | Slot | Type | Page title | Columns / data | Holds |
|---|---|---|---|---|---|
| `plan` | `sources` | quote | 근거 문장 | `items: [{text, source}]` | Sentences the task depends on, verbatim, from the PRD (`source`: section) or the conversation (`source`: `대화 12/02`). Items of one source stay together |
| `plan` | `scope` | table | 범위 | 항목 · 이 작업 · 근거 | One row per feature. 이 작업 is `함`, `안 함` or `질문`. Out-of-scope work is a `안 함` row, never a separate text block |
| `plan` | `now` | table | 지금 구조 | 영역 · 지금 · 바꾸는 것 · 근거 | One row per area of the code (screen, store, daemon, server). 지금 is the current behavior, 바꾸는 것 the change and what it is for, 근거 the `file:line` read with what it is (`데몬 MCP 서버 <code>conductorMcp.ts:191</code>`). App and server areas share this one table |
| `plan` | `flow` | diagram | 서버 · 앱 흐름 | `src`, `height` | The Archify sequence (SKILL.md Step 1) |
| `plan` | `design` | table | 디자인 | 화면 · 링크 · 이미지 | Links (`[Figma](url)`) and images only, one row per screen — no prose. The 이미지 cell shows the image |
| `plan` | `problem-cause` | text, repeat | `<name>` · 증상과 원인 | `name`, `html` | A new problem in an unfinished task: symptom, cause, `file:line` evidence |
| `plan` | `problem-fixes` | table, repeat | `<name>` · 수정안 | 수정안 · 바꾸는 곳 · 장점 · 단점 | One row per candidate fix |
| `plan` | `problem-pick` | text, repeat | `<name>` · 추천 | `name`, `html` | The recommended fix and why |
| `grill` | `cases` | cases, repeat | its own `title` | `questions.md` § Draw the cases first | One table per screen state family |
| `tasks` | `routes` | routes | 화면 경로 | written by `flow.py routes` | |
| `tasks` | `phase` | checklist, repeat | its own `title` (`Phase 2 · 화면`) | `id: P<n>`, `tests`, `items` | One Phase, drawn 테스트 → 구현 → 검증. `tests`: `core` (the one behavior kept), `items` (test cases), `file` |
| `verify` | `states` | checklist | 화면 밖 상태 확인 | `items` | |
| `verify` | `bugs` | checklist | 버그 | `items` | |
| `done` | `changes` | text, repeat | group 구현사항, each block's own `title` (optional) | `html`: a `<ul>` | The PR's 구현사항, one block per PR subsection, the same lines as the PR |
| `done` | `notes` | text | 특이사항 | `html`: a `<ul>` | The PR's 특이사항 |
| `done` | `review` | text | 핵심 리뷰 포인트 | `html`: a `<ul>` | The PR's 핵심 리뷰 포인트 |
| `done` | `screens` | table | 구현 화면 | 화면 · 전 · 후 | 전 / 후 hold the image URLs uploaded to the PR (`https://github.com/user-attachments/assets/…`) or a file path; the page shows the images. `-` where there is no image |
| `done` | `requests` | table | 서버 · 기획에 요청할 것 | 받는 쪽 · 요청 · 근거 | Only when there is a request — no block means none |
| `done` | `pr` | checklist | 완료 점검 | D1–D5 | The gate; the page folds it and the attachments into one closed section at the bottom |
| `release` | `deploy` | checklist | 배포 | L1–L3 | |

Checklist item `rows` take labels only from: `의도` · `결정` · `파일` · `SOT` · `재사용` · `패턴` · `테스트` ·
`실패 커밋` · `증상` · `재현` · `원인` · `blocker` · `stub`. `의도` and `결정` are drawn under the title as body lines,
the rest small below in this order. Several rows with one label (two `결정`) are written in a
row; the page shows the label once. A `stub` row (what is still missing behind an in-memory stub) draws
the item 🟡 even when `done` and keeps the task from 05 완료 and `prune` until it is removed.

Own stages (`<id>:<key>`) are free-form: their blocks keep their own titles and are not validated.

### What a slot fixes besides title and columns

Every document of a kind must look the same, so how a table is drawn is part of the slot, never of the
block. A block that sets one of these itself fails (`slot-option`).

| Slot key | Effect on the page |
|---|---|
| `part` | The group title the slot sits under (`결과`, `문제`). The page draws it once, above the first slot of the group. A hand-written `part` block in a core stage fails |
| `widths` | Column ratio, one positive number per column, so sibling tables line up |
| `minWidth` | Below this width (px) the table scrolls sideways; its header then follows the page as a fixed copy, because CSS sticky stops inside a scroll box |
| `groups` | A header over several columns (`결과` over `iOS`, `Android`) |
| `rowIds` | Each first cell (`GA-1`, `B2`) is an ID `[[GA-1]]` links to, with a hover preview and a list of the places that cite it |
| `verdicts` | Columns whose first line is one value from a fixed list, drawn as a badge. Write the bare value (`Pass`, `결함`); `check` fails on another (`verdict-value`) |
| `code` | Columns whose header already says the cell is a command, path or file (`명령`, `읽은 방법`): a bare `<code>` there needs no label |
| `titled` | A repeat slot whose blocks each keep their own `title` — the group name (`GA`, `IL`) |
| `named` | A repeat slot whose blocks each carry a `name`; the title reads `<name> · <slot title>` |

## Slots by task type

A task type may replace a stage's slots. Today one does: `통합 테스트` (integration test — a release
QA run over the PRs merged since the last release). Its `plan` and `verify` take the slots below
instead of the feature slots above; its other stages keep the feature slots.

| Stage | Slot | Type | Group | Page title | Columns / data |
|---|---|---|---|---|---|
| `plan` | `targets` | table | | 대상 머지 | 커밋 · PR · Jira · 내용 · 시나리오 묶음 · 시나리오 수 |
| `plan` | `basis` | table | | 근거로 읽은 것 | 근거 · 읽은 방법 · 쓴 곳 |
| `plan` | `env` | table | | 환경 | 항목 · 값 · 근거 |
| `plan` | `build` | table | | 빌드와 실행 | 구분 · 명령 · 설명 |
| `verify` | `tally` | text | 결과 | 판정 집계 | Counts per verdict and platform, one line each |
| `verify` | `verdicts` | table | 결과 | 기능별 판정 | 묶음 · 기능 · 시나리오 수 · iOS · Android |
| `verify` | `open` | table | 결과 | 끝까지 확인하지 못한 시나리오 | ID · 화면과 진입 · iOS · Android |
| `verify` | `legend` | table | 결과 | 판정과 문제 구분 | 표시 · 뜻 |
| `verify` | `findings` | table, repeat, titled | 문제 | its own `title` (`Android`, `iOS`, `두 플랫폼 공통`, `환경 이슈`) | ID · 문제 · 재현 · 시나리오 · 구분; 구분's first line is `결함`, `확인 필요` or `환경 이슈` |
| `verify` | `criteria` | table | 시나리오 및 결과 | 출처와 판정 기준 | 묶음 · PR · Jira · 기존 flow 문서 · 시나리오를 가져온 곳 · 판정 기준과 주의 · 시나리오별 출처 · Maestro |
| `verify` | `scenarios` | table, repeat, titled | 시나리오 및 결과 | its own `title` (the group, `GA`) and `sub` (what the group covers) | ID · 결과 iOS · 결과 Android · 화면과 진입 · 사전 조건 · 단계 · 기대 결과 · 플랫폼 iOS · 플랫폼 Android; the two 결과 cells start with `Pass`, `Partial`, `Fail`, `Blocked`, `N/T` or `N/A` |
| `verify` | `method` | text | 테스트 방법론 | drawn as the group's lead line | How the run was set up and judged |
| `verify` | `env` | table | 테스트 방법론 | 부록 A. 테스트 환경 | 항목 · iOS · Android |
| `verify` | `devices` | table | 테스트 방법론 | 부록 B. 실기기가 필요한 시나리오 | ID · 시나리오 · 실기기가 필요한 이유 · 시뮬레이터 대체 |
| `verify` | `appendix` | table, repeat, titled, named | 테스트 방법론 | `name` as a heading (`부록 C. GA 확인`), then each table's `title` small (`C-1. 할 일과 명령`) | its own `columns` and `code` — one appendix per way of checking |

This is the form of the v1.0.102 release QA document; keep it as it is. The `verify` conclusion of an
integration test is one label | value table, not lines: rows `상태`, `목표`, `검증 환경`, `달성`, `링크`
in this order, each label in `<b>` (`<tr><td><b>상태</b></td><td>…</td></tr>`). The `상태` and `달성`
cells may hold a small label | value table of their own (미통과 counts per platform, the scenario IDs
per verdict); the page stacks it, label line above value. This conclusion is the one place a table
sits inside a cell (`conclusion-shape`; `cell-nest` does not apply to it).

## Conclusions

- 2–5 lines per stage, one fact each (`check` fails above 5). A line that cites three or more Phases
  packs several facts — split it.
- `plan` and `screen` share page 01, so they must not overlap: the `screen` conclusion speaks only of
  SOT rows and every line cites one (`[[S5]]`); the `plan` conclusion speaks of scope and never cites an
  SOT row.
- The `tasks` conclusion covers every Phase — cite each `[[P<n>]]` (or one of its items) at least once.
- A conclusion line is plain text with references. A table, `<small>` or heading inside it fails
  (`cell-nest`); write `라벨: 값` lines instead.

## Cells

A cell holds plain lines, one fact per line, joined with `<br>`.

- No hierarchy inside a cell: no table, no `<small>` grey label, no heading (`cell-nest`). When a cell
  needs a label, write `라벨: 값` as plain text.
- Never repeat the column's own name as a label inside its cell (`cell-label`): under `기대 결과`,
  write the result, not `기대 결과: …`.
- No prose: three or more sentences on one line fail (`cell-prose`). Split them into lines, or move
  the explanation into the slot that holds it.
- Sentences in a cell follow the sentence rules in `SKILL.md` (Communication Style § Sentence rules):
  one fact per sentence, the actor named, one term per thing, at most two short sentences per line.

## What `check` reports

| Kind | Means |
|---|---|
| `no-slot`, `unknown-slot`, `slot-type` | A block outside the form — the message names the likely slot |
| `slot-twice` | The same slot opened twice — one kind of content split in two |
| `columns`, `cells` | A table whose columns differ from its slot's, or a row with the wrong number of cells |
| `row-twice` | Two rows with the same first cell in `scope`, `now` or `problem-fixes` |
| `scope-value` | 이 작업 is not 함 / 안 함 / 질문 |
| `row-label` | A checklist row label outside the list above |
| `stub` | A 05 완료 stage marked `done` while an item still carries a `stub` row |
| `screen-ref`, `plan-ref`, `conclusion-count` | The conclusion rules above |
| `duplicate` | One sentence stated in two places (conclusion, table row, `결정` row, a grill decision). Keep it where it was applied and cite it by ID elsewhere |
| `quote-split`, `same-columns` | One classification split in two. Blocks of one repeat slot (one scenario table per group) share their columns by design and are not reported |
| `slot-option`, `no-title`, `no-name` | A block setting what its slot fixes (`widths`, `rowIds` …); a `titled` or `named` repeat block without its group name |
| `verdict-value`, `conclusion-shape` | A verdict cell outside its list; an integration test conclusion that is not the labelled table (상태 · 목표 · 검증 환경 · 달성 · 링크) |
| `no-tests` | A Phase of an unfinished plan with items but no `tests` (`core` and `items`) |
| `no-intent` | An item of an unfinished plan with no `의도` row (`P<n>-V` items are exempt) |
| `cell-nest`, `cell-label`, `cell-prose` | The cell rules above |
| `packed`, `uncovered`, `no-file` | A conclusion line with several Phases; a Phase no conclusion line covers; an item with no file (fold it into its `P<n>-V`) |
| `bare-id` | A table cell that is only an identifier — say where it comes from (`데몬 MCP 서버 <code>conductorMcp.ts</code>`). Columns the slot marks `code` are exempt |
| `empty-block`, `tilde`, `rot-label`, `filler`, `followup-date` | Writing rules: no placeholder blocks, ranges with `–`, no `문제 3` / `Phase 6` pointers, no filler words, no date repeated in a follow-up line |

## Upgrading earlier documents

`flow.py migrate <docs>` lists the blocks of unfinished tasks that have no slot and the slot each one's
title names; `--apply` writes them, drops the empty `서버 · 기획에 요청할 것` placeholder and rebuilds.
A block whose title names no slot is listed for you to move by hand — usually into a `now` or `scope`
row. For an integration test it also maps the earlier free titles (`부록 A. 테스트 환경` → `env`, `Android` →
`findings`, a table with the scenario columns → `scenarios`, a small `C-1.` table → `appendix` under the
`부록 C.` heading before it), turns the `테스트 방법론` divider's text into `method`, drops the empty dividers
and strips the table options the slot now owns.
