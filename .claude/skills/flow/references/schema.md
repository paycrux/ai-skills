# Schema — the document format, fixed before any data is collected

A flow document is a form, not a blank page. Before writing a single sentence, decide which slot each
fact goes in. A slot fixes the block's type, its title on the page, its table columns, its row labels
and where it sits. The page draws every slot in its fixed place on the grid, so what a reader sees is
decided by this file, never by the wording of one session.

The source of truth is `scripts/schema.py` (`SLOTS`, `ROW_LABELS`, `SCOPE_VALUES`). `flow.py check`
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
| `plan` | `design` | text | 디자인 | `html` | Where the design lives: Figma nodes, drafts |
| `plan` | `problem-cause` | text, repeat | `<name>` · 증상과 원인 | `name`, `html` | A new problem in an unfinished task: symptom, cause, `file:line` evidence |
| `plan` | `problem-fixes` | table, repeat | `<name>` · 수정안 | 수정안 · 바꾸는 곳 · 장점 · 단점 | One row per candidate fix |
| `plan` | `problem-pick` | text, repeat | `<name>` · 추천 | `name`, `html` | The recommended fix and why |
| `grill` | `cases` | cases, repeat | its own `title` | `questions.md` § Draw the cases first | One table per screen state family |
| `tasks` | `routes` | routes | 화면 경로 | written by `flow.py routes` | |
| `tasks` | `phase` | checklist, repeat | its own `title` (`Phase 2 · 화면`) | `id: P<n>`, `items` | One Phase |
| `verify` | `states` | checklist | 화면 밖 상태 확인 | `items` | |
| `verify` | `bugs` | checklist | 버그 | `items` | |
| `done` | `pr` | checklist | PR 전 | D1–D5 | |
| `done` | `requests` | table | 서버 · 기획에 요청할 것 | 받는 쪽 · 요청 · 근거 | Only when there is a request — no block means none |
| `release` | `deploy` | checklist | 배포 | L1–L3 | |

Checklist item `rows` take labels only from: `파일` · `SOT` · `재사용` · `패턴` · `결정` · `blocker` ·
`증상` · `재현` · `원인` · `테스트` · `실패 커밋`. Several rows with one label (two `결정`) are written in a
row; the page shows the label once.

Own stages (`<id>:<key>`) are free-form: their blocks keep their own titles and are not validated.

## Conclusions

- 2–5 lines per stage, one fact each (`check` fails above 5). A line that cites three or more Phases
  packs several facts — split it.
- `plan` and `screen` share page 01, so they must not overlap: the `screen` conclusion speaks only of
  SOT rows and every line cites one (`[[S5]]`); the `plan` conclusion speaks of scope and never cites an
  SOT row.
- The `tasks` conclusion covers every Phase — cite each `[[P<n>]]` (or one of its items) at least once.

## What `check` reports

| Kind | Means |
|---|---|
| `no-slot`, `unknown-slot`, `slot-type` | A block outside the form — the message names the likely slot |
| `slot-twice` | The same slot opened twice — one kind of content split in two |
| `columns`, `cells` | A table whose columns differ from its slot's, or a row with the wrong number of cells |
| `row-twice` | Two rows with the same first cell in `scope`, `now` or `problem-fixes` |
| `scope-value` | 이 작업 is not 함 / 안 함 / 질문 |
| `row-label` | A checklist row label outside the list above |
| `screen-ref`, `plan-ref`, `conclusion-count` | The conclusion rules above |
| `duplicate` | One sentence stated in two places (conclusion, table row, `결정` row, a grill decision). Keep it where it was applied and cite it by ID elsewhere |
| `quote-split`, `same-columns` | One classification split in two |
| `packed`, `uncovered`, `no-file` | A conclusion line with several Phases; a Phase no conclusion line covers; an item with no file (fold it into its `P<n>-V`) |
| `bare-id` | A table cell that is only an identifier — say where it comes from (`데몬 MCP 서버 <code>conductorMcp.ts</code>`) |
| `empty-block`, `tilde`, `rot-label`, `filler`, `followup-date` | Writing rules: no placeholder blocks, ranges with `–`, no `문제 3` / `Phase 6` pointers, no filler words, no date repeated in a follow-up line |

## Upgrading earlier documents

`flow.py migrate <docs>` lists the blocks of unfinished tasks that have no slot and the slot each one's
title names; `--apply` writes them, drops the empty `서버 · 기획에 요청할 것` placeholder and rebuilds.
A block whose title names no slot is listed for you to move by hand — usually into a `now` or `scope`
row.
