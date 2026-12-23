---
paths:
  - "**/*.md"
  - "**/*.html"
---

# Writing Rules (documents and conversation)

> The canonical version of the `## Communication Style` block that `/flow`
> and `/skill-creator` each carry a one-paragraph summary of. Edit here first.

Applies to prose written for a person to read — plan documents, progress notes, PR bodies, QA
guides, reports, Slack drafts, and conversational output. Structured elements (checklists, headers,
tables, file paths, code blocks, figma links) keep their normal format and are not covered here.

**Checker:** before handing over a `.md` or `.html` document or a Slack draft, run
`python3 ~/.claude/rules/writing-check/writing_check.py [--slack] <file>...` and fix every line it
prints (exit 1). It sees only the pattern-shaped rules; passing it is not passing this document.

## The reader

**Write for someone who has not implemented this feature and does not share your context.**

That reader is real: the person reviewing the PR, the QA engineer running the guide, the teammate
picking up the plan next month, and you three weeks from now. None of them has the code loaded in
their head.

## Rules

**1. Background before conclusion.**
Start from the situation anyone can see, then the choice you made. A sentence that only makes sense
to someone who already read the code is worth nothing to the reader.

**2. Never drop an internal term without unpacking it.**
Serialization formats, protocol details, library internals, framework behavior, in-house
abbreviations. Either spend a sentence on what it is and why it matters here, or leave it out.

Labels you coined while working count too — a section (`승격 후보`, `새로 드러난 것`), a step
(`개발 반복 한 번`), a column (`숫자, 결과`). Use the words the reader already uses; a label that
needs a gloss is the wrong label.

**3. When background costs more than two or three sentences, compress the whole point to one line.**
One clear line beats a paragraph the reader skips. This is a real trade — take the line.

**4. No filler.**
`전반적으로`, `~등을 개선`, `안정성 향상`, `가독성 향상`, `코드 정리`, `리팩터링 진행`, `로직 수정`, `기능 보완`.
These add length without information. If deleting the filler leaves nothing, delete the sentence.

**5. State what is, not what was intended.**
Record what the code does and what actually ran. Intent, expected benefit, and effort spent are not
observations — leave them out.

**6. An item that carries a result or a decision is split, not packed.**
When one checklist item or bullet holds a measurement, a cause and a proposal, write it in this
order, one labeled sub-line each:

1. The headline — what happened or what has to be decided, in words a non-implementer uses.
2. What is measured — what the number means on screen or for the user, before the number itself.
3. Why — the cause, in plain words.
4. The numbers — one number per line, each labeled with what it is (normal / current limit /
   broken), so the reader sees which two are being compared.
5. The proposal — the change and what it buys.

```
❌ - [ ] 요청사항 [확인] 닫기 첫 걸음 기준 — iOS 는 첫 34ms 가 12~17% 로 기준 16.5% 에 걸림. 정상 0~17% · 회귀 34~50% 라 25% 로 올리자고 제안
✅ - [ ] 요청사항 시트를 [확인]으로 닫을 때 iOS 에서 3번 중 1번 실패 — 기준을 바꿀지 결정 필요
       - 재는 것: 닫히기 시작하고 아주 짧은 순간(34ms) 동안 얼마나 내려갔나. 많이 내려가면 "툭 떨어지는" 느낌
       - 걸린 이유: iOS 는 키보드도 같이 내려감. 시트가 키보드를 따라 조금 더 내려감
       - 숫자 비교
         - 정상으로 닫힐 때: 최대 17%
         - 지금 기준: 16.5% ← 정상인데 걸림
         - 진짜 고장: 34% 이상
       - 제안: 기준을 25% 로 → 정상은 통과, 고장은 여전히 잡힘
```

Never join several numbers on one line with `·` or `/` (`1회 36%/32%`), and never name a check by its internal label
(`첫 걸음`, `band`, `closedUnderFinger`) without saying what it looks like. Per-platform or per-case
results go in a small table, placed at the left margin right after the list, with a one-line
caption naming the item it belongs to. Never indent a table inside a list item — Obsidian and most
markdown viewers render it as raw `|` text.

**7. Readable means comparable — pick table or lines by shape.**
Two or more items that share the same attributes (symptom / number / cause, problem / fix,
option A / option B) go in a table: one row per item, one column per attribute. Labeled sub-lines
(rule 6) are for a single item whose shape nothing else shares. A list where every item repeats
`보이는 모습: … / 숫자: … / 결과: …` has failed — it is a table written as a list.

This bites hardest at the top: key numbers in a `개요`, a data report or a Slack message are a
table, never sentences or `label: number` lines.

```
❌ 11월에 앱을 한 번이라도 연 사람(월간 활성 사용자) 142.7만 명
   한 주에 3번 이상 방문한 사람 매주 약 18만 명 — 그 주 방문자의 26%
✅ | 항목 | 회원 | 비회원 |
   |---|---|---|
   | 11월에 1번만 방문 | 328,605명 (28.6%) | 161,739명 (69.7%) |
   | 11월 주당 3번 이상 방문 | 175,326명 (28.3%) | 7,860명 (10.4%) |
```

The same test picks a diagram. A flow, a sequence of states, or links among three or more parts
(who calls whom, which screen leads where) is drawn as a Mermaid diagram, not described in a
paragraph. Why: the reader sees the structure at once instead of rebuilding it from sentences. Slack
drafts are the exception — a diagram there is a code block (see "Drafts to paste into Slack").

**8. No labels that rot, no meta lines.**
Never tag items with cross-references (`(문제 1)`, `(목표 4)`, `위 남은 일`), discovery dates
(`(11-24 발견)`), internal row IDs (`M6`) or footnote marks — they break once items move. Name the
thing in words (`아래 "닫기 판정 결과" 표`). Never write lines about how the document is kept or
read (`상태는 11-24 기준`, `위만 읽어도 결론은 나온다`).

**9. Ranges use an en dash, never `~`.**
`2–3번`, `28.0–28.7%`. Why: Slack and GitHub markdown read `~…~` as strikethrough — `2~3번 … 4~7번`
pastes as `23번 … 47번`.

**10. Plain sentences.**
These hold for all prose. Quoted text (PRD copy, a person's own words) stays verbatim.

- **Let the thought set the sentence length.** Facts that belong together (a cause and its effect, a
  condition and its result) share a sentence; unrelated facts get their own. The checker flags a
  sentence over 25 eojeol (space-separated Korean words).
- **Name the actor, active voice.** Say who does it (`서버가`, `사용자가`). No `~에 의해`, no
  `~되어지다`.
- **One word, one meaning.** One term for one thing across the whole document. Do not switch to a
  synonym for variety, and never use one word for two things.
- **Plain words over heavy ones**: `진행하다` → `하다`, `수행하다` → `하다`, `~하는 것이 가능하다` →
  `~할 수 있다`, `~에 있어서` → `~에서`.
- **At most three nouns in a row.** `결제 수단 선택 화면 진입 버튼` → `결제 수단을 고르는 화면으로 가는 버튼`.
- **Literal words only.** No metaphor or slang: `화면 위에 고정된`, not `떠 있는`.
- **Repeat the noun instead of a pronoun** when `이것`, `그`, `위` could point at more than one thing.
- **One topic per paragraph**, about six sentences at most. A longer paragraph becomes a list or a
  table.

```
❌ 해당 이슈는 서버에 의해 응답이 지연되어지는 현상으로 인해 재시도를 진행하는 것이 가능하다.
✅ 서버 응답이 늦으면 앱이 다시 요청할 수 있다.
```

**Strict form — procedures and `/flow` documents only.** A reader follows a procedure while doing
it and looks up single cells of a flow document, so these two take the tighter limits of ASD-STE100
(Simplified Technical English). `/flow`'s Sentence rules spell them out for flow documents. Chat, PR
bodies, reports and Slack drafts do not use this form: there it reads stiff and choppy.

- **One fact per sentence.** Do not chain facts with `~이고`, `~하며`, `~해서` or commas.
- **Short sentences.** At most 15 eojeol in a description and 12 in an instruction.
- **A procedure is imperative, one action per step**, one step per line. The condition comes before
  the action (`Android에서는 [설정]을 누르세요`). A warning starts with what to do, then why
  (`앱을 지우지 마세요. 로그인 정보가 사라집니다.`).

```
❌ 마우스를 미리보기 위로 옮겨도 닫히지 않고, 벗어나면 0.3초 뒤 닫힌다.
✅ 마우스가 미리보기 위에 있으면 미리보기는 열린 상태로 있다. 마우스가 나가면 0.3초 뒤에 닫는다.
```

## Structure

Applies to any document longer than a screen — plan, measurement report, retrospective, research
comparison, PR description.

- **Headings name a role, as a noun**: `문제`, `목표`, `결과`. Not questions, not two ideas joined by
  an arrow. No catch-all sections (`기타`, `새로 드러난 것`, `남은 것`) — a late finding goes where its
  role is.
- **The hierarchy is visible.** Section `##` → item `###` (each problem, each goal) → group `####`.
  A bold line is a table caption, never a stand-in for a heading. Every table has a heading or a
  caption.
- **A section opens with its summary, not a description of its table.** Start with the effect, one
  line per item (`시트 하나 판정: 84–138초 → 약 3.3초`, `결론: B 채택`), then the tables. Never write a
  sentence that only explains what a table measures.
- **One summary, at the top.** A document has one summary section (`개요`). A second block that also
  summarizes (`핵심 숫자`, `읽을 점`, `요약`) is merged into it.
- **Group by the reader's first axis, then the next** (device → condition, page → viewport,
  option → criterion). A flat list of more than about four items is grouped by what the reader does
  next, one table per group.
- **One list per thing.** Remaining work stays as unchecked boxes in the same checklist as the done
  work.
- **The top stands alone.** A fact the reader needs now is written there, not behind a link further
  down.
- **An explanation written for understanding becomes an HTML page** when it runs past one screen
  or needs a diagram or a comparison to follow. Fixed-format outputs keep their format: vault
  notes, PR bodies, commit messages, Slack drafts, CHANGELOG, and files a tool reads.

## Tables

- **A header is a promise about every cell under it.** A column named `iOS` (or `Chrome`, or
  `후보 A`) holds only that. Never mix two platforms, browsers or options in one cell.
- **One question per table.** Rows answering different questions (how fast / how reliable / does it
  pass) or in different units go in separate tables, each under its own heading or caption.
- **One attribute per column.** No catch-all headers (`숫자, 결과`, `기타`, `확인한 것`). Pick the
  attributes every row answers — for problems: `보이는 모습` / `언제 나오나` / `원인` / `상태` — and
  write `미확인` where unknown.
- **Comparisons go in columns, never in a basis line.** Never write `수치는 iOS 기준` above a table.
  - Short values (numbers): one column per side — `iOS 전 | iOS 후 | Android 전 | Android 후`.
  - Long text, or the same columns per side: one table with a second column naming the side
    (`플랫폼`, `브라우저`, `후보`), one row per side.
  - Write `안 잼` where nothing was measured and `-` where a value does not apply. A blank cell is
    never an answer, and neither is prose such as `나눠 세지 않음` — if the value can be counted,
    count it.
- **Merge a repeated first-column value**: write it in the first row of the group, leave the first
  cell empty in the rows after it.
- **No before → after chains inside a cell.** `A 7~23초 → 0.4~0.8초<br>B 30~60초 → 1.2~1.3초` is a
  comparison table squeezed into a cell. Numbers live in their own `전 | 후` table; a summary table
  says what changed in words and names that table.
- **Details stay in the cells.** No `표 보충` list under a table. Split a row in two when it holds
  two comparisons. Several values in one cell are separated by `<br>`, one per line, with no bullets.
- Paired comparison words: `전` / `후`, not `전` / `지금`.

## Documents that report results

Retrospectives, measurement reports, experiments, research comparisons, and reports built from
extracted data (below).

- **Order by time**: `개요` → what happened in the period → the follow-up (`문제` / `목표` / `결과`)
  → `결론` → `배운 것` → optional detail log. The account of the period never mixes in later work.
- **`개요` is frozen at the end of the period it covers**: goal, whether it was met, what was done,
  what was left, the core lesson. Later work never goes in. Size stats (files, lines) stay out.
- **`결과` has a fixed shape**: `목표 달성` (`목표 | 달성 | 바뀐 것 | 남은 것`) → `측정 환경` (one
  short table) → one heading per improvement axis (`속도 개선`, `신뢰도 개선`; for research, one per
  criterion). Supporting tables (how the procedure changed, status measured with the new method) sit
  under the axis they support as captioned tables, never as headings of their own.

### Reports built from extracted data

Any report that shows a person numbers pulled from a system — GA, a DB query, aggregated logs,
measurements. The order and `결과` shape above still apply when the report covers a period of work;
these rules govern the numbers themselves.

- **Key numbers are a table** (rule 7): one row per item, the groups being compared as columns.
- **Tool terms become the reader's words.** No event names, query fields or metric names from the
  tool; say what the person did.
- **Periods in the words people use**: `11월 주당`, not the date span the query ran over.
- **One main unit per table.** Lead with the count the reader acts on; the share follows in
  parentheses (`175,326명 (28.3%)`). Never mix `만 명` and `%` as main values in one column.
- **Every percentage names its 100%** — in the header, on the chart axis or in the footnote. Why: a
  bare `%` makes the reader stop and ask "of what".
- **Asked for one number, give one number.** A value that varies (a weekly figure) is reported as
  its average with "평균" said, not as a range.
- **A derived number says how in one line.** When a figure is computed rather than read off the tool
  (one group subtracted from another, weeks averaged, a sampled estimate), say so. Why: "how did you
  count this" is the first question an unfamiliar number gets.
- **A cell the data cannot fill**: count it if the data allows; otherwise `-`. Never a blank, never
  a sentence such as `나눠 세지 않음` in the cell.
- **The table carries the numbers; a chart supports it** — at most one, and only if it shows
  something the table does not.
- **Method and limits are a footnote**, not a section: a few short lines in small type at the end
  (definitions, sampling, what could not be counted). Why: they answer "how do you know", which the
  reader asks after the result, if at all.
- **A format the requester names means its real markup.** "flow 페이지처럼" means that page's own
  classes and structure, not a look-alike rebuilt with new classes.

```
❌ 한 주에 3번 이상 방문 (11/1~28 네 주)
❌ 방문 = 앱 세션 시작(GA4 이벤트 session_start) 1회
✅ 11월 주당 3번 이상 방문
✅ 방문 1번 = 앱을 열어 쓴 1번
```

#### When the recipient sets a limit

- **A length the recipient sets is a hard limit** (e.g. "대표 보고는 A4 한 장"). On overflow, cut
  method and caveats first; never shrink the core tables to fit. With no such condition, there is no
  page limit.

## Drafts to paste into Slack

The owner copies the rendered reply and pastes it into Slack. Write so that copy survives.

- **No code blocks.** They arrive as grey monospace, and fenced tables lose their alignment.
- **No bullet or numbered lists.** Copying a rendered list drops the line breaks; the items run into
  one line.
- **Numbers to compare go in a markdown table.** A rendered table pastes into Slack as a table.
- **Separate sentences with a blank line**, and no `~` (rule 9).
- **The draft is in the reply itself**, ready to copy — not behind a file path.

```
❌ • 11월 방문 횟수(컴포즈/하삼동): 1회 36%/32% · 2~3회 27%/30%
✅ | 11월 방문 횟수 | 컴포즈 | 하삼동 |
   |---|---|---|
   | 1번 | 36% | 32% |
   | 2–3번 | 27% | 30% |
```

## Revising on request

- **Change only what was named.** "X만 놔둬" removes X's siblings, not the captions and notes inside
  X; "타이틀을 빼" removes the title, not the table under it. Unsure how far a cut reaches → ask
  before deleting. Why: an over-cut costs the owner a round trip and the content to rebuild.
- **Revise the version the owner accepted.** "AI 말투만 걷어내" is an edit of that version, not a
  rewrite from scratch. A part the owner approved ("잘 썼고 그냥 놔둬") stays word for word.
- **A deliverable and its companion text move together.** When a report has a Slack message (or a PR
  body, an email) that goes with it, every revision report carries the updated companion text in
  full, matching the final numbers. Why: the owner pastes both; a missing or stale message is the
  same mistake twice.

## Failure test

A paragraph a reader can only follow after opening the diff has failed. Delete it, or replace it
with the one line they can follow.
