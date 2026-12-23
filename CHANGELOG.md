# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.13.21] - 2026-12-23

### Fixed

- `flow`: 텍스트 블록에 쓴 `<figure>` · `<img>` · `<figcaption>` · `<caption>` · `<div>` · `<span>` · `<h3>`가 그려지지 않고 태그 글자 그대로 페이지에 나오던 문제를 고침. 이미지는 `src`와 `alt`만 읽고, 누르면 원본이 열림. `style` · `class` 같은 나머지 속성은 버림. `<code>` 안에 적은 태그 이름은 지금처럼 글자로 보임

## [0.13.20] - 2026-12-23

### Changed

- `rules/writing.md`: "한 문장에 사실 하나, 15어절 이하" 규칙(ASD-STE100)을 절차 문서와 `/flow` 문서에만 적용함. 채팅 · PR 본문 · 보고서 · Slack 초안은 이어지는 사실을 한 문장에 쓸 수 있음. 행위자 밝히기, 쉬운 단어 쓰기, 25어절 넘는 문장 검사는 모든 글에 그대로 적용됨
- `flow` · `skill-creator`: 스킬에 적힌 글쓰기 규칙 요약을 위 범위에 맞춤. `/flow` 문서의 문장 규칙은 바뀌지 않음
- `skill-creator`: 예시의 모델 이름을 `claude-opus-5-6` · `claude-sonnet-5-6`으로 바꿈

## [0.13.19] - 2026-12-18

### Fixed

- `ai-skills version`: 설치본 버전이 원격보다 높으면 "업데이트 가능: v0.14.0 → v0.13.18"처럼 거꾸로 안내하던 문제를 고침. #46이 0.14.0으로 올렸다가 #47이 0.13.17로 내린 사이에 업데이트한 사람이 이 경우임. 이제 "원격 버전이 v0.13.18로 낮아졌습니다"라고 알리고 `ai-skills update`로 다시 설치하라고 안내함. `ai-skills update`는 지금도 0.13.x로 다시 설치함

## [0.13.18] - 2026-12-18

### Changed

- `rules/*.md`: 세 룰 파일 맨 위에 Claude Code의 `paths` 설정을 넣음. 룰이 모든 세션에 들어가지 않고, 맞는 파일을 열거나 고칠 때만 읽힘

| 룰 | 읽히는 파일 |
|---|---|
| `writing` | `.md` · `.html` |
| `react-typescript` | `.ts` · `.tsx` · `.js` · `.jsx` |
| `frontend-design` | `.tsx` · `.jsx` · `.css` · `.scss` · `.html` |

- `install.sh`: Cursor `.mdc`로 바꿀 때 원본의 `paths` 머리말을 떼고 Cursor 머리말만 붙임. CRLF로 저장된 파일도 뗌. Codex는 룰을 그대로 복사하므로 머리말이 남음
- `CLAUDE.md`: 채팅으로 바로 쓰는 PR 본문 · Slack 초안 · 보고 · 요약 전에는 `rules/writing.md`를 직접 읽으라는 줄을 넣음. `writing`은 `.md` · `.html` 파일을 다룰 때만 저절로 읽히기 때문

### Fixed

- `scripts/bump-version.py`: 항목을 버전 제목 아래로 옮길 때 표 앞뒤의 빈 줄을 지우던 문제를 고침. 빈 줄이 없으면 표가 바로 위 항목의 글자로 보였음. 0.13.16 항목의 표도 다시 띄움

## [0.13.17] - 2026-12-18

### Fixed

- `flow` 02 질문 페이지: 답이 없는 질문 카드를 그 질문이 가리키는 케이스 행 바로 아래에 그림. 전에는 `cases` 블록의 표를 다 그린 뒤 카드를 표 아래에 한꺼번에 쌓아서, 읽는 사람이 행과 카드를 맞추려고 위아래로 오갔음
- 행은 `ask`나 상태 칩 `q`로 찾고, 없으면 카드의 `케이스` 칸에 적힌 `[[C…]]` 행으로 찾음. 블록 id만 가리키는 카드는 전처럼 표 아래에 둠
- 카드가 붙은 행 뒤에서 표를 끊고, 다음 행 묶음은 열 머리를 다시 그림. 한 행에 질문이 여럿이면 그 행 뒤에 차례로 옴
- 기획 공유본(`flow.py export --to plan`)의 HTML과 Markdown도 같은 순서로 그림
- `SKILL.md` Step 3와 `references/questions.md` § Draw the cases first에 질문과 행을 1:1로 붙여 그린다는 규칙을 적음. 이 배치를 얻으려고 블록을 행 하나짜리로 쪼개지 않아도 됨

## [0.13.16] - 2026-12-18

### Changed

- `git-pr`: 업로드 스크립트 이름을 `upload-images.sh`에서 `upload-files.sh`로 바꿈. 이미지뿐 아니라 동영상과 파일도 올림
- 예전 스크립트는 png·jpg·gif·webp 말고는 형식을 `application/octet-stream`으로 보냈음. GitHub가 "extension does not match the content type"으로 거절했음
- 이제 확장자마다 맞는 형식을 보냄. 목록은 GitHub 공식 문서의 첨부 파일 목록을 따름. 실제로 올려 본 것은 png·mp4·html
- 목록에 없는 확장자와 크기 한도를 넘은 파일은 브라우저를 열기 전에 멈춤

| 종류 | 한도 |
|---|---|
| 이미지 | 10MB |
| 동영상(mp4·mov·webm) | 무료 플랜 10MB, 유료 플랜 100MB |
| 그 밖의 파일 | 25MB |

- `references/screenshots.md` 7단계를 업로드 절차의 정본으로 삼음. 동영상은 주소를 한 줄에 단독으로 둬야 재생기로 보임. 표 안에서는 링크로만 보임
- 비공개 저장소에 올린 파일은 저장소 권한이 있는 사람만 열 수 있다는 안내를 넣음
- 사전 리뷰는 직접 고친 변경, `/flow` 작업, `--finish` 모두 `/code-review medium`으로 함. `--finish`가 `low`로 돌던 것을 바꿈
- PR을 만들기 전에 같은 브랜치의 열린 PR을 확인함. 있으면 새 PR을 만들지 않음

### Added

- `git-pr --promote`: 공유 루트를 다음 루트로 올리는 PR을 만듦(예: `staging` → `main`). 일반 머지 커밋으로만 머지함. 정책 파일의 `promote` 항목에서 두 브랜치를 읽음
- `upload-files.sh --from-body <본문 파일>`: 본문에서 로컬 경로를 찾아 올림. 올린 주소로 본문의 경로를 바꿔 씀
- `upload-files.sh --check-login <owner/repo>`: 업로드 세션에 로그인한 GitHub 사용자를 출력함. 로그인이 없으면 exit 3과 로그인 명령을 냄
- 고정 브라우저 프로필이 없으면 `playwright-cli` 캐시에 남은 예전 세션 프로필을 복사해 로그인을 살림
- `scripts/upload-files.test.sh`: 가짜 `playwright-cli`·`gh`·`curl`로 업로드 스크립트를 검사함

### Fixed

- 업로드 정책을 GitHub에 직접 요청함. 새 PR 페이지에는 `file-attachment` 요소가 없어서, 로그인된 세션도 로그인 안 됨으로 판단하던 문제를 고침

### Migration

- `scripts/upload-images.sh`를 직접 부르던 곳이 있으면 `upload-files.sh`로 바꾸세요. 설치 스크립트가 예전 파일을 지웁니다

## [0.13.15] - 2026-12-18

### Changed

- `flow`가 기획서를 볼 때마다 먼저 노션 원본의 최종 수정 시각을 확인함. 계획을 쓰거나 고칠 때, 질문 라운드를 정리할 때, 단계를 시작할 때, 보고나 Slack 초안을 쓸 때가 해당함
- 수정 시각이 저장된 값과 다르면 원본을 다시 받아 `prd.md`를 덮어쓰고 `lastEdited`를 바꿔 커밋함. 예전 판은 git 기록에만 남음
- 다시 받은 뒤에는 이 작업이 인용한 문장만 지금 문장과 비교함. 달라진 항목만 사용자에게 먼저 알림
- 기획서를 인용한 보고에는 `노션 원본 MM-DD HH:MM 기준`을 붙임
- 노션에 접근할 수 없으면 사본으로 계속하지 않음. 사본 날짜를 밝히고 사용자에게 알림
- 도메인 `domain.json`에 기획서 출처와 수정 시각을 적는 `prd` 목록을 둠

### Added

- `_shared/notion/fetch_notion_markdown.py`: `--edited [--since <시각>]` 옵션 추가. 본문 없이 페이지 수정 시각만 한 번 조회함. 저장된 시각과 다르면 exit 5
- `fetch_notion_markdown.py --metadata`가 본문보다 수정 시각을 먼저 읽음. 두 호출 사이에 고친 내용이 다음 확인에서 바뀐 것으로 잡힘

## [0.13.14] - 2026-12-16

### Added

- `flow` 체크리스트 항목에 `["stub", "<빠진 것>"]` 행을 추가함. API가 없어 in-memory stub으로 세운 항목에 이 행을 붙임
- stub 행이 있는 항목은 `done`이어도 페이지에서 완료로 그리지 않음. 🟡 `stub · 실제로 쓸 수 없음` 배지와 노란 체크로 그림
- stub 행이 남은 작업은 끝난 작업으로 치지 않음. `flow.py prune`은 거부하고, `flow.py check`는 05 완료를 `done`으로 둔 작업을 실패로 보고함
- `flow.py current`와 기능 문서 페이지는 stub이 남은 작업을 `진행 중 (stub n건)`으로 보여 줌

## [0.13.13] - 2026-12-04

### Added

- `flow` 회귀 시험 `scripts/regress.py`: `--agent claude|codex|cursor` 옵션 추가. Codex는 `codex exec`, Cursor는 `cursor-agent -p`(없으면 `agent -p`)로 사례를 돌림. 기본값은 `claude`이고 지금 동작은 그대로임. `--model`은 고른 도구에 넘김
- 사례를 돌리기 전에 도구와 그 도구가 읽을 flow 스킬이 있는지 확인함. 없으면 설치 방법을 알려 주고 exit 1로 끝남
- Codex와 Cursor는 비용을 알려 주지 않아서 사례별 비용과 합계를 "모름"으로 출력함

## [0.13.12] - 2026-12-04

### Changed

- `rules/writing.md`: dotfiles 원본과 다시 맞춤. 그동안 빠져 있던 검사 안내, 9번(범위는 `–`), 데이터 보고서 · Slack 초안 · 고쳐 쓰기 절이 들어옴. 이 사본이 낡아서 `install.sh`가 `~/.claude/rules`의 새 규칙을 옛 판으로 덮고 있었음
- `rules/writing.md`: 10번 규칙 추가. ASD-STE100을 80%쯤 따른 짧은 문장(한 문장에 사실 하나, 서술 15어절 · 지시 12어절 이하, 능동문, 한 용어에 한 뜻, 쉬운 말, 명사 셋까지, 절차는 명령형 한 동작). `/flow` 문장 규칙의 일반형이고, `flow` · `skill-creator` 요약에도 한 구절씩 반영
- `rules/writing.md`: 한 화면을 넘거나 그림·비교가 있어야 이해되는 설명은 HTML 페이지로 만든다는 기준 추가(볼트 노트 · PR 본문 · 커밋 메시지 · Slack 초안 · CHANGELOG · 도구가 읽는 파일은 제 형식 유지)
- `rules/writing.md`: 7번 규칙에 흐름 · 상태 · 셋 이상의 관계는 글 대신 Mermaid 그림으로 그린다는 기준 추가(Slack 초안 제외)
- `rules/react-typescript.md`: 바깥 글 "The Big List of Slop"의 슬롭 패턴을 규칙으로 더함. 방금 한 작업의 결과를 다시 검사하지 않고 보장은 타입에 담음. `extra?: Record<string, unknown>` 같은 타입 없는 부수 값을 금지함. JSON · URL · HTML 같은 구조 형식은 정규식 대신 표준 API로 다룸. 한 번만 쓰는 클로저 · 헬퍼 · 타입은 그 자리에 둠. props `interface`와 `handleSubmit` 같은 핸들러는 예외임
- `rules/react-typescript.md`: 저장소 언어 규칙에 맞춰 본문을 영어로 옮김. 규칙 내용은 그대로임

### Added

- `rules/writing-check/writing_check.py`: `writing.md`의 패턴 규칙 검사를 함께 배포함. 25어절이 넘는 문장(`long-sentence`)과 `~에 있어서` · `~되어지다` · `~을 진행하다` 같은 무거운 표현(`heavy-word`)을 새로 잡고, 인용(`>`) 안의 표를 표로 읽음

## [0.13.11] - 2026-12-04

### Fixed

- `flow`: 표 · 묶음 제목 아래 한 줄(`sub`)에 쓴 `<code>` 같은 태그가 글자 그대로 보이던 문제를 고침. 본문 칸과 같은 규칙으로 허용한 태그만 서식으로 그림

## [0.13.10] - 2026-12-03

### Added

- `flow`: 문서의 모든 문장을 ASD-STE100(항공 정비 문서용 통제 영어)을 80% 정도 따른 문장 규칙으로 씀. 한 문장에 사실 하나, 서술 15어절 이하, 주어를 밝힌 능동문, 한 용어에 한 뜻, 비유 금지. 표 칸은 `<br>` 한 줄에 짧은 문장 두 개까지, 결론은 5줄 제한을 지키도록 같은 축을 합침. 근거 인용은 원문 그대로 둠(`SKILL.md` Communication Style)
- `flow`: 문서 서식(`references/schema.md`, `scripts/schema.py`)을 먼저 정함. 핵심 단계의 블록은 모두 정해진 칸(`slot`) 하나를 채우고, 칸이 블록 종류 · 화면 제목 · 표 열 · 놓이는 순서를 정함. 기획은 근거 문장 · 범위(함 / 안 함 / 질문) · 지금 구조(영역 · 지금 · 바꾸는 것 · 근거) · 흐름도 · 디자인, 완료의 서버 · 기획 요청은 요청이 있을 때만 표로 씀. 체크리스트 행 라벨은 정해진 목록에서만 고름
- `flow`: `flow.py check`가 문서를 점검함. 서식 밖 블록, 같은 칸을 두 번 연 블록, 열 · 칸 수가 다른 표, 두 곳에 같은 말, 한 줄에 Phase 3개 이상을 담은 결론, 결론이 다루지 않은 Phase, 파일 없는 항목, 출처 없이 식별자만 있는 표 칸, `~` 범위, `문제 3` 같은 번호 가리킴, 날짜로 시작하는 후속 수정 글을 잡음. 기획 결론은 SOT 행을 가리키지 않고 화면 결론은 SOT 행을 가리켜 01 페이지에서 겹치지 않게 함. 진행 중 작업은 실패, 끝난 작업은 안내로만 알리고 `--strict`면 끝난 작업도 실패
- `flow`: 작업 종류 `통합 테스트`(릴리즈 전 QA)를 더함. v1.0.102 QA 문서의 검증 모양을 그대로 서식으로 고정함. 기획은 대상 머지 · 근거로 읽은 것 · 환경 · 빌드와 실행, 검증은 결과(판정 집계 · 기능별 판정 · 끝까지 확인하지 못한 시나리오 · 판정과 문제 구분) · 문제(플랫폼마다 한 표) · 시나리오 및 결과(출처와 판정 기준, 묶음마다 시나리오 표) · 테스트 방법론(부록 A · B, 부록 C · D의 작은 표) 칸을 씀. 검증 결론은 상태 · 목표 · 검증 환경 · 달성 · 링크 행을 가진 표
- `flow`: 칸이 묶음 제목, 열 폭, 가로 스크롤 최소 폭, 묶음 머리글(결과 → iOS, Android), 행 ID, 판정 배지, 코드 열을 정함. 같은 칸의 표는 문서가 달라도 같은 모양이고, 블록이 이 값을 직접 적으면 check가 잡음
- `flow`: 표 첫 칸의 행 ID(`GA-1`, `B2`)를 `[[GA-1]]`로 가리킬 수 있고, 가리키면 미리보기가 뜨며 그 행에 "참조" 목록이 붙음. 판정 칸 첫 줄에 `Pass` · `Fail` · `결함`처럼 값만 적으면 배지로 그림
- `flow`: 모든 페이지에서 `/` 또는 ⌘K로 검색함. 이름 · 내용 검색과 종류 · 판정 · 위치 필터가 있고, 렌더러가 docs 맨 위에 검색 색인 `flow-search.js`를 만듦. 칸에 적은 파일 경로는 파일 링크로 열림
- `flow`: check가 칸 안 표 · 작은 회색 라벨 · 제목, 열 이름을 칸 안 라벨로 되풀이한 줄, 한 줄에 문장 세 개 이상, 결론 줄 안의 표, 판정 목록 밖의 값, 행 ID 중복을 잡음. 묶음마다 반복하는 칸(시나리오 표)은 열이 같아도 "열이 같은 표"로 잡지 않음
- `flow`: 개인 설정 붙임(`attach`)에 `skipTypes`를 더함. 적은 작업 종류에서는 그 붙임을 묻지도, 점검하지도, 보여 주지도 않음

### Changed

- `flow`: 페이지를 선 없는 12열 격자와 6px 기준선으로 다시 짬. 제목은 내용 위, 내용은 본문 전체 폭에 두고, 묶음 제목 > 표 제목 > 표 머리글을 글자 크기로 나눔. 결론 위 굵은 선 같은 구분선을 걷어냄(표 선과 질문 카드 결정 막대는 아래 항목대로 다시 그음)
- `flow`: 구현 계획 항목을 Phase 제목 안으로 들여 쓰고, 제목 > 의도 > 파일 · 재사용 순서로 그림. 항목 첫 행 `의도`에 이 구현으로 이루려는 목적을 적고, 질문에서 정한 `결정`과 함께 제목 바로 아래 본문으로 보여 줌. 진행 중 계획에서 의도 없는 항목은 check가 잡음. 질문 페이지는 왼쪽 3열 섹션 제목 · 오른쪽 카드 배치를 그대로 씀
- `flow`: 질문 카드에서 `왜 묻나요` 라벨을 빼고 질문 제목 아래 한 줄로 보여 줌. 결정은 결정한 것 하나씩 리스트로 쓰고(예전 한 줄 결정은 문장마다 나눠 보여 줌), `고른 이유`는 `의도`로 이름을 바꿈
- `flow`: 05 완료 페이지를 연 PR 그대로 그림. 구현사항 · 특이사항 · 핵심 리뷰 포인트 칸과, PR에 올린 GitHub 이미지 주소로 보여 주는 구현 화면 표(화면 · 전 · 후)를 더함. D1–D5 점검과 붙임은 아래 접힌 `완료 점검`으로 옮김
- `flow`: 구현 계획의 Phase를 테스트 → 구현 → 검증 순서로 그림. Phase마다 `tests`에 핵심 테스트와 테스트 항목을 적고, 진행 중 계획에서 빠지면 check가 잡음
- `flow`: 기획의 디자인 칸을 글이 아닌 화면 · 링크 · 이미지 표로 바꿈. 작업 페이지의 화면 · SOT 맵 위 안내 줄과 API · 기준 커밋 줄을 뺌. 붙임 값이 그림(`.html`)이나 이미지면 페이지에 바로 보여 줌
- `flow`: 페이지 안 검색을 `Ctrl+F` · `⌘F`로 열고, 작업 페이지에서는 그 작업의 1–6단계만 찾음(질문 카드 · 인용 포함). 단계 필터를 더함
- `flow`: 1–6 페이지 본문 글자를 16px로 맞추고(결론 · 표 열 이름 · 항목 이름표 · 메모 · 코드 · 참조 포함, 제목과 배지만 예외), 완료 점검은 14px로 접어 두며 값 없는 붙임은 뺌
- `flow`: 표에 머리글 아래 선과 행 사이 회색 선을 다시 긋고, 머리글 글자는 14px로 줄임. 행 ID · 참조 하나보다 좁은 칸(시나리오 등)은 88px 아래로 줄지 않음
- `flow`: 질문 카드는 바뀐 구성을 그대로 두고 예전 스타일을 입힘 — 질문 이유는 회색 상자, 결정 · 의도 · 반영한 곳은 초록 왼쪽 선 안
- `flow`: SKILL.md에서 두 번 적힌 내보내기 명령과 서식 우선 규칙을 하나로 합치고, 디자인 칸 설명을 여정 그림 목록에서 기획 단계 쓰기로 옮김
- `flow`: 표 머리글은 화면 위에 붙어 따라옴(CSS sticky). 옆으로 스크롤하는 넓은 표만 머리글 복사본이 따라옴. 붙임 제목 옆에 저장 위치(`stages.grill.ext.…`)를 그리지 않고, 미확인 붙임은 읽히는 이름으로 보여 줌
- `flow`: 머리말과 왼쪽 단계 목록의 요약을 ` · `로 잇지 않고 칸 · 줄로 나눔. 여러 단계가 한 페이지에 나오면 결론을 단계 이름으로 묶음. 후속 수정은 날짜 · 글 · 파일 · 커밋을 라벨과 함께 보여 줌
- `flow`: 생성 HTML을 목록 항목 · 표 행 · 내비 항목마다 줄을 나눠 출력함. writing checker가 문제 위치를 줄로 짚을 수 있음
- `git-pr`: PR 초안 확인 질문에서 리뷰 요청 상태로 만들지 draft로 만들지 함께 고름(`생성 — 리뷰 요청 상태로` / `생성 — draft로`). `--draft` · `--ready`로 미리 정하면 확인 질문에는 생성·수정만 나옴. 스크린샷을 올린 PR도 draft를 골랐으면 `gh pr ready`를 건너뜀
- `rules/writing.md`: 항목 하나에 결과와 결정이 있으면 나눠 쓰기(6), 표와 줄 고르기(7), 의미가 사라지는 표시·메타 문장 금지(8), `Structure` / `Tables` / `Documents that report results` 묶음 추가. 비교는 열로, 표 하나에 질문 하나, 열 하나에 속성 하나, 섹션은 효과 요약으로 시작, 회고·측정 문서의 `개요`와 `결과` 모양

### Fixed

- `flow`: Python 3.9–3.11(macOS 기본 python3)에서 `render.py`를 읽다 문법 오류로 모든 명령이 멈추던 것을 고침 — 바깥 f-string과 같은 따옴표를 안쪽에서 다시 쓴 세 곳
- `flow`: 검색 결과 강조가 `&amp;` 같은 문자 표기 안쪽을 자르던 것, 판정 칸에 값만 적은 행이 검색 판정 필터에 안 잡히던 것, 붙임 경로의 `..`가 도메인 폴더 밖 파일을 끌어오던 것을 고침

### Migration

- 진행 중인 작업이 있으면 `flow.py migrate <docs>`로 칸을 못 찾는 블록을 확인한 뒤 `flow.py migrate <docs> --apply`. 제목으로 칸을 알 수 있는 블록은 채우고 빈 `서버 · 기획에 요청할 것` 자리는 지움. 칸을 못 찾은 블록(예: 별도 `데몬 변경` 표)은 `지금 구조`나 `범위` 행으로 옮겨 씀. 끝난 작업은 그대로 둬도 됨
- 릴리즈 QA 문서는 작업 종류를 `통합 테스트`로 두고 같은 `migrate --apply`를 실행함. 옛 제목(`부록 A. 테스트 환경` 등)과 시나리오 표는 칸으로 옮겨지고, 블록에 적은 `widths` · `groups` · `rowIds` · `minWidth`는 칸으로 넘어가 지워짐. 플랫폼별 문제 표, 판정 집계 글, 부록 C · D 표, 테스트 방법론 글도 칸으로 옮겨지고 결론 표는 그대로 둠
- 진행 중인 작업은 기획의 `디자인` 글 블록을 화면 · 링크 · 이미지 표로 옮기고, 구현 계획의 Phase마다 `tests`(핵심 테스트 · 테스트 항목)를 적어야 `flow.py check`를 통과함
- 개인 스타일(`~/.config/flow/*.css`)에 `.page table { display: block; overflow-x: auto; }`가 있으면 지움. 표가 스크롤 상자가 되어 머리글이 화면 위에 붙지 않음

## [0.13.9] - 2026-11-23

### Changed

- `flow`: `flow.py start`가 워크트리를 직접 만들지 않음(orca 연동 제거). 워크트리가 없는 줄은 브랜치와 기준(`origin/<루트>`)을 보여 주고 종료 코드 2로 멈추며, 에이전트가 세션 환경의 워크트리 스킬·규칙대로(없으면 `git worktree add`) 만든 뒤 같은 명령을 다시 실행하면 이어서 진행함. `FLOW_NO_ORCA` 환경 변수는 없어짐

### Fixed

- `notion-do` · `create-prd` · `flow`: Notion을 읽기 전에 `fetch_notion_markdown.py --check`로 `notion-cli` 설치·로그인을 먼저 확인함. 없으면 한 줄로 알리고 바로 `npm i -g @coastal-programs/notion-cli`로 설치하고, 로그인이 안 돼 있으면 `! notion-cli auth login`을 안내함. 공식 Notion CLI(`brew install --cask notion-cli`, 실행 파일 `ntn`)만 있거나 이름만 같은 다른 도구가 있으면 그 사실을 알리고 같은 패키지를 설치함. 패키지 정체와 설치 절차는 `_shared/README.md`에 정리 (#29)
- `flow`: 한 브랜치에 flow 작업이 둘 이상 있으면 `flow.py check`가 다른 작업이 계획한 파일을 계획에 없는 변경으로 잡던 문제 수정

## [0.13.8] - 2026-11-23

### Added

- `git-pr`: `--finish`(또는 "마무리해줘" · "정리해서 올려줘")로 전체 커밋 → `/code-review low` → PR 초안 확인 → PR까지 질문 없이 진행. base 브랜치와 머지 여부는 개인 파일 `~/.config/git-pr/branch-policy.json`에서 읽고(`release/v*`는 가장 높은 버전으로 해석), 정책이 `squash`인 저장소만 PR 직후 머지함. 정책 파일이 없으면 기존처럼 질문함

## [0.13.7] - 2026-11-19

### Changed

- `flow`: 끝나지 않은 작업에서 새 문제를 찾으면 같은 작업의 기획(`plan`) 단계로 돌아가 원인 · 근거 `file:line` · 수정안 비교표 · 추천을 적고, 고를 것이 있으면 질문 라운드를 연 뒤 구현 계획으로 돌아감. 외부 문서나 후속 수정 기록(`followUps`)에는 쓰지 않음. `flow.py log`는 끝난 작업에서 커밋으로 바뀐 파일만 기록하고, 그 밖의 호출은 거부함. 회귀 사례 `reinvestigate-in-plan` 추가

## [0.13.6] - 2026-11-19

### Added

- `git-pr`: 화면에 보이는 동작이 기획서·Figma와 달라진 PR이면 초안에서 확인받은 뒤 원래 지라 이슈에 `ssot-drift` 라벨과 무엇이 달라졌는지 댓글을 남김(SSOT를 갱신하면 라벨을 떼서 닫음). 애니메이션처럼 팀이 디자인하지 않는 속성은 `flow`의 `screens.json` `codeOwned`에 `file:line` 근거와 함께 선언해 불일치에서 뺌

## [0.13.5] - 2026-11-19

### Fixed

- `flow`: `docs/`에 flow 도메인이 없는 저장소에서 macOS로 `flow.py`를 실행하면 서브커맨드가 시작되기 전에 `OSError`로 죽던 문제. docs 폴더를 찾으며 상위 폴더를 `/`까지 올라가다 `/.resolve`처럼 stat이 `EINVAL`로 실패하는 시스템 항목을 만났기 때문. 이제 저장소 루트(`.git`이 있는 폴더)에서 탐색을 멈추고, 읽을 수 없는 항목은 건너뜀

## [0.13.4] - 2026-11-13

### Fixed

- `flow`: `docs/index.html`의 "그 밖의 문서"에서 예전 `.md`를 누르면 마크다운 원문이 그대로 보이던 문제. `build`가 `.md`마다 같은 폴더에 `<파일>.md.html` 보기 페이지를 만들어 렌더링해 보여주고(문서 안 `.md` 링크와 `#제목` 앵커도 동작, 오프라인이면 원문), 원본 `.md`는 건드리지 않음. 생성 페이지는 `docs/.gitignore`에 들어감

## [0.13.3] - 2026-11-13

### Fixed

- `flow`: 폭 900px 이하에서 페이지가 깨지던 문제. 접힌 사이드바가 68px 세로 띠로 본문 위에 남던 것을 숨기고, 의도 카드 제목에 부제가 붙어 보이던 것을 다음 줄로 내리고, 페이지 머리가 ☰ 버튼과 겹치지 않게 위 여백과 제목 크기를 줄이고, 긴 `code`가 화면 밖으로 나가지 않게 줄바꿈함

## [0.13.2] - 2026-11-12

### Fixed

- 설치 스크립트: `PATH`의 `bash`가 4.1 이상(Homebrew bash, Linux)이면 `ai-skills update`가 설치 배너만 출력한 뒤 `Update 실패`로 끝나던 문제. 지울 예전 스킬(예: `tracker`)이 있거나 파일을 하나라도 복사하면 `install.sh`가 메시지 없이 종료됐음. Linux에서는 `ai-skills update`도 `git pull` 직후, 첫 대상의 `━━━ Updating` 줄이 나오기 전에 멈췄음. 원인은 `set -e` 아래에서 0에서 시작하는 `((count++))`가 실패로 처리되는 bash 동작이고, `install.sh` · `bin/ai-skills`의 10곳을 `count=$((count + 1))`로 바꿈

## [0.13.1] - 2026-11-11

### Changed

- 설치 스크립트와 `flow`가 시작할 때 `git` · `python3`(3.9 이상)를 확인하고, 없으면 지금 설치할지 물은 뒤 동의하면 설치함(macOS: Homebrew 또는 `xcode-select --install`, Linux: `apt-get` · `dnf`)
- `flow`: macOS 기본 Python 3.9에서 실행되지 않던 문제를 고침 — Python 3.12 이상에서만 되는 f-string 문법 두 곳과, 읽을 수 없는 상위 폴더를 만나면 멈추던 docs 폴더 찾기

## [0.13.0] - 2026-11-11

### Added

- `flow` 스킬 추가 — 기획서와 Figma 링크를 받아 화면 하나를 PR까지 끌고 가는 흐름. 결과는 `docs/<작업명>/`의 HTML 페이지 묶음(`index` + 단계 6개)이고, 브라우저로 웹페이지처럼 넘겨 봄
  - 단계: 01 기획 → 02 화면 · SOT 맵 → 03 질문 → 04 구현 계획 · 구현 → 05 검증 → 06 완료. 사람이 멈추는 곳은 질문 답, 계획 승인, 막힌 항목, 완료 확인 네 군데
  - 모든 페이지 맨 위에 `결론` 블록. 다음 단계는 앞 단계의 결론만 읽어서, 이어받는 세션이 문서 전체를 다시 읽지 않음. 왼쪽 단계 목록과 개요 페이지는 이 결론에서 `build.py`가 만듦 — 진행도를 손으로 맞추지 않음
  - 02 SOT 맵: 앱 저장소에서 쓰던 `sot-map` 스킬의 방법론을 가져옴. Figma 화면 요소마다 값의 출처를 Data · Computed · Action · 확인 필요 · 범위 제외로 나누고 화면 밖 상태까지 적음. 마커 위치는 Figma 구조 정보로 계산하고(컴포넌트 안쪽은 `merge-xml`로 합침), 글자는 스크린샷 기준 — 레이어 이름과 화면 글자가 다른 경우가 있음
  - spec 문서는 없음. 화면 동작은 02, 결정은 03이 맡음
  - 03 질문: 페이지에서 바로 답하고, 결정된 뒤에도 고칠 수 있음. 고친 답은 Claude가 다시 반영할 때까지 주황으로 표시되고 `check`가 실패함. 결정은 키워드 나열이 아니라 사람이 읽는 문장으로
  - 저장은 서버 없이: 크롬 계열 브라우저에서 `폴더 연결`(File System Access API)로 `data/inbox.json`에 쓰고, `build.py apply`가 문서에 반영. 페이지를 iframe으로 묶지 않는 이유는 파일로 연 페이지의 iframe에서는 폴더 선택이 막히기 때문
  - 버그 리포트는 05에 쌓이고, 고치는 일은 04에 `B1 수정` 항목으로
  - 디자인: 레이아웃 · 그리드 · 타이포 · 본문 배치는 바젤 스타일(12단 그리드, 제목은 왼쪽 3단 · 본문은 오른쪽 9단, Pretendard). 바탕과 글자는 흑백이고 라이트/다크는 시스템 설정을 따름. 선은 최소로 — 결론 블록 위 한 줄과 표 머리글 아래 한 줄만, 나머지 구획은 여백과 푸른 회색 면. 색은 번호에만: 단계 번호와 결론 점은 초록 완료 · 파랑 진행 중 · 주황 질문·결정 대기, SOT 마커는 빨강 · 확인 필요 주황 · 범위 제외 회색. 번호와 배지는 둥글게
  - SOT 맵은 모바일 · 태블릿 · 웹 프레임을 모두 다룸. 세로 프레임은 표 옆에, 가로 프레임은 페이지 폭으로 표 위에 고정. 한 화면의 여러 브레이크포인트는 `screens`에 따로 넣음
- `skill-report` 스킬 추가 — 작업 중 스킬이 불편하거나 버그 같으면 말한 그대로 `paycrux/ai-skills` GitHub 이슈로 올림. 리포트 작업은 `claude -p` 또는 `codex exec`로 띄운 읽기 전용 별도 세션이 이슈 내용을 쓰고(스킬 소스에서 해당 규칙 찾기, 열린 중복 이슈면 댓글) 스크립트가 `gh`로 올림. 지금 세션에는 URL 한 줄만 돌아옴. 공개 저장소라 프로젝트 · 회사 정보는 빼고 올림

### Changed

- 설치본(`~/.claude/skills`)에서 직접 고쳐져 저장소에 없던 HTML 계획 형식을 가져옴: `task-plan`의 `tasks.html`/`spec.html` 템플릿, `_shared/plan-format.md`, `implement`·`qa`·`tracker`·`git-pr`의 HTML 계획 읽기, `md_to_adf.py`의 HTML 입력, `git-pr/scripts/upload-images.sh`
- `flow`: Claude Code · Codex · Cursor 어디서 불러도 같은 스킬로 동작. 스크립트 경로를 Claude 전용 변수 `${CLAUDE_SKILL_DIR}` 대신 'SKILL.md가 있는 폴더'로 적고, 세션 시작 훅이 없는 에이전트는 먼저 `flow.py current`를 실행. 새 컨텍스트 검증 `flow.py verify`는 `claude -p`와 `codex exec`(읽기 전용 샌드박스) 중 지금 에이전트를 씀(`--agent`로 지정). 코드 리뷰 · `git-pr` 호출도 에이전트별로 적음
- `flow`: 기능 문서 `feature.json`과 작업 JSON에 내 컴퓨터의 절대 경로(`repo` · `worktree` · `home.worktree` · `feature.doc`)를 저장하지 않음. 워크트리와 기능 문서는 실행할 때 브랜치 이름으로 각자 컴퓨터에서 찾고, 예전 문서에 남은 경로는 `check`가 알림
- `flow`: 기획서 하나가 지라 스토리 여러 개에 걸치면 **기능 문서**(`docs/features/<id>/feature.json`)를 씀. 기획 섹션 → 스토리 → `[프론트]` 이슈 → 브랜치 · 워크트리 → flow 작업을 한 표로 묶고, 각 줄의 진행도는 그 줄의 flow 작업 JSON에서 계산함. 기능 페이지는 아무 작업도 인용하지 않는 기획 섹션과 스냅샷에 없는 섹션을 노란 줄로 표시. 작업 페이지 머리에서 기능 페이지로 올라감
- `flow`: `flow.py start` — 승인된 줄마다 지라 `[프론트]` 하위 이슈(이미 있으면 재사용), orca 최상위 워크트리(상위 워크트리 없음 확인), `feat/<키>` 브랜치(upstream 해제), flow 작업 뼈대를 만들고 결과를 기능 문서에 씀. 단계마다 저장해서 실패 뒤 다시 실행하면 이어서 함
- `flow`: `flow.py jira start|done` — 전환 경로를 기능 문서에 한 번 기록해 두고 한 단계씩 옮김. 완료 단계는 완료 댓글 후 이동. 개발계 배포처럼 조건이 붙은 전환은 하지 않고 '사람이 옮길 것'으로 표시
- `flow`: `flow.py current` — 체크아웃한 브랜치의 flow 작업 요약 머리말(SessionStart 훅용)
- `flow`: 생성물(페이지 · `share/` · `.receipts/`)을 커밋하지 않음. `build`가 `docs/.gitignore`에 블록을 관리하고, 이미 커밋된 생성물은 `migrate --apply`가 git에서 뺌. `flow.py open`은 build 후 엶
- `flow`: 완료 단계에 `/code-review`(지적된 것만 수정), 후속 수정 한 줄 기록(`flow.py log`), 끝난 작업 정리(`flow.py prune`)
- `flow`: 기능 문서의 사용자 노출 문구를 화면 · 언제 · 형태 · 문구 · 작업 5칸으로 정리. 언제는 사용자가 한 행동이나 처한 상태를 문장으로, 형태는 스낵바 · 확인 모달 등(모달은 버튼 이름까지), 여러 줄 모달은 한 항목, 같은 문구도 화면마다 한 줄, N 같은 치환값과 "~와 동일" 출처는 언제 칸에 적음. `[프론트]` 이슈 설명 템플릿의 문구 표도 같은 칸으로. 언제 · 형태가 없는 예전 문서는 위치 · 문구 · 작업 3칸 그대로 보이고, 첫 칸이 줄바꿈되지 않아 표가 깨지던 문제도 고침. 회귀 사례 `feature-copy-context` 추가
- `flow`: 기능 페이지의 표 머리가 스크롤해도 위에 붙어 있음. 기획서 스냅샷이 여러 개면 기획 섹션 × 작업 표를 스냅샷별로 묶고, 줄의 `prd`(또는 `"<스냅샷>#1-1 ~ 1-3"`)로 그 스냅샷 안에서만 점을 찍음 — 페이지마다 1부터 다시 세는 절 번호가 다른 기획서 절에 점을 찍던 문제. 어느 스냅샷인지 모르는 번호는 점 대신 노란 줄로 표시. `"1 ~ 3"`처럼 상위 절 범위도 읽음
- `flow`: SOT 맵에 들어오는 길, API → 정규화 함수 → 화면 요소 상자, 파라미터 → UI → API 요청 값 상자. `flow.py routes`가 작업이 건드리는 경로 · 시트를 뽑아 작업 경로 맵을 씀

### Removed

- `task-plan` · `implement` · `qa` 스킬 — `flow`로 합침. 업데이트하면 설치본에서 지워짐
- `tracker` 스킬 — flow 기능 문서로 대체. 세션끼리 메시지로 일을 시키던 관제는 없애고, 보기는 기능 페이지가 맡음. 완료 댓글 · 이슈 설명 템플릿은 `flow/templates/`로 옮김

## [0.12.0] - 2026-09-17

### Added

- `tracker`: 기획서 스냅샷과 변경 확인. 처음 기획서를 받을 때 마크다운을 `docs/<name>/기획-snapshot.md`로 메타 플랜 옆에 커밋해 둠. 한 스토리의 하위 이슈가 전부 병합되면 "기획서가 그동안 바뀌었는지 확인할까요?"를 한 번 묻고, **사용자가 원할 때만** 노션을 다시 받아 `diff`를 뜸. 바뀐 `##` 섹션을 메타 플랜의 섹션↔스토리 매핑으로 옮겨 어느 이슈가 영향을 받는지까지 보고하고, 반영 여부는 사용자가 정함. 구현 중에는 노션을 다시 읽지 않음 — 돌아가는 구현 아래에서 기획이 움직이면 얻는 것보다 잃는 게 큼
  - 노션 기획서가 하위 페이지로 갈라져 있으면 페이지마다 스냅샷 파일과 헤더 줄을 하나씩. 자식 페이지를 고쳐도 부모의 `last_edited_time`은 움직이지 않음
- `tracker`: `templates/issue-list.template.md` — 지라 하위 이슈 목록을 묻는 고정 문구

### Changed

- `tracker`: 지라 하위 이슈는 **스토리당 1개**가 기본. 더 쪼개는 건 기획서가 독립적으로 나가는 화면을 갈라놓았을 때뿐이고, 그 섹션 제목을 `근거` 열에 적음("이슈가 커 보인다"는 근거가 아님). 목록은 고정 템플릿으로 묻고, 답으로 바뀌는 것은 추가·삭제·제목·분할 네 가지뿐. 담당·순서·라벨은 묻지 않음 — 세션마다 질문이 달라지던 원인
- `tracker`: 스토리 워크트리를 만든 직후 `orca worktree list --json`으로 상위 워크트리가 없는지 확인하는 단계를 필수로. 붙어 있으면 `orca worktree set --no-parent` 후 재확인, 그래도 남으면 멈춤. 지금까지는 "붙어 있으면 고쳐라"가 조건부 문장이라 확인하는 세션과 안 하는 세션이 갈렸음. 문서에서 "부모"는 지라 이슈에만 쓰고 워크트리 쪽은 "상위 워크트리"로 분리 — 하위 이슈가 스토리 브랜치에서 갈라진다는 브랜치 규칙을 워크트리 배치에 잘못 적용하던 원인
- `tracker`: 오케스트레이션 등급을 Step 1에서 한 번 판정해 메타 플랜 `오케스트레이션:` 머리말에 적고, 매 보고 첫 줄에 띄움(1: orca로 탭까지 연다 / 2: 열린 탭에 메시지만 / 3: 사용자가 직접). 등급의 수단이 실제로 실패했을 때만 재판정하고, 그때는 한 단계 내리면서 그 사실을 보고함 — 조용히 폴백하지 않음. 워크트리를 맡은 세션 이름은 작업 트리 표의 `세션` 열에 적어, 실행할 때마다 작업 디렉터리로 다시 추측하지 않음
- `tracker`: 지라를 매 실행마다 **읽음**. `acli jira workitem search --jql "key in (...)"` 한 번으로 전부 긁어 보고 표에 `지라` 열로 파일 상태와 나란히 표시. 지라가 파일보다 뒤처져 있으면 앞으로 밀고 민 사실을 보고에 한 줄, 앞서 있으면 되돌리지 않고 차이를 알림. 이전에는 쓰기만 해서 전환 실패나 사람이 손으로 옮긴 것이 아무 데도 안 남았음
- `tracker`: 메타 플랜 `## 기록`은 작업 트리 표와 `git log`가 담지 못하는 것만(기준 커밋을 옮긴 rebase, cherry-pick, 치명적 판단, 범위 변경, 기획서 변경 반영 여부). 상태 전이는 적지 않음 — 표의 `상태` 열이 이미 움직였음. 스토리가 병합되면 그 스토리 줄은 한 줄로 접음
- `task-plan`·`implement`: 의사결정 기록 위치를 셋으로 나눔. **항목 하나를 바꾼 결정은 그 항목의 `결정:` 서브 불릿**(`재사용:`/`패턴:` 옆)에 남고 체크한 뒤에도 지우지 않음 — "간격은 피그마 기준(사용자 지시)", "문구는 기획서대로"처럼 무엇이 정했는지까지. 동작이 바뀌면 `spec.md`, 어느 항목에도 안 붙으면 `진행 기록` 한 줄. 지금까지는 결정이 날짜별 `진행 기록`에 쌓여 나중에 어느 항목 얘기였는지 되짚어야 했음

## [0.11.0] - 2026-09-14

### Added

- `tracker` 스킬 추가 — 지라 스토리 여러 개에 걸친 작업의 관제 세션. 처음 한 번 `/tracker <노션> <지라 스토리들> <피그마>`로 링크를 주면 메타 플랜을 쓰고, 스토리마다 `[프론트]` 개발 하위 이슈와 orca 최상위 워크트리를 만듦. 그다음부터는 `/tracker`만 치면 모든 워크트리의 파일을 읽어 상태를 모으고, 다음 단계가 스킬이면 직접 실행 — tracker가 그 워크트리 세션이면 스스로, 다른 세션이 맡고 있으면 메시지로. 스킬이 끝나거나 결과 보고·유휴 알림이 오면 다시 치지 않아도 다음 단계로 넘어가고, 계획 검토·막힌 질문·기기 확인·PR에서만 멈춤
  - 기본 배치: 스토리마다 orca 최상위 워크트리(`--no-parent`) 하나. 하위 이슈 브랜치는 스토리 브랜치에서 따서 그 워크트리 안에서 `git switch`로 하나씩. 하위 워크트리·chain 브랜치는 요청할 때만
  - 루트는 `origin/<루트>`에서 따고 upstream 해제. 루트에는 커밋·푸시·강제 푸시 금지, 들여올 땐 rebase, 병합은 squash. PR은 갈라져 나온 곳으로
  - 메타 플랜은 스토리 브랜치에 커밋해 git으로 관리
  - 지라: 하위 이슈 설명에 `## 기획 리뷰`, 완료 시 댓글(구현 요약·미결·커밋), 상태는 워크플로를 한 단계씩 밟아 `개발 완료`까지(COMP: `계획 → 개발예정 → 개발진행중`). 이슈 생성은 목록 승인 후
  - 완료 판정은 보고가 아니라 파일(`tasks.md` 체크, `git log`). 막힌 질문은 작업 중인 탭에서 묻고 tracker는 중계하지 않음
  - RN 앱은 `/qa` 대신 `## 기기 확인` 체크리스트. orca 설치 훅 부산물(`package-lock.json`)은 사용자가 말하기 전엔 커밋하지 않음
  - 설계 근거는 스토리 여섯 건의 실사용 기록: 메타 플랜이 한 워크트리에만 있어 다른 워크트리가 못 봄, 커밋이 없어 앞 범위 코드를 뒤 범위가 못 씀, 같은 탈퇴 모달·문구 상수를 두 범위가 따로 만듦, orca가 실행 위치의 워크트리를 부모로 자동 등록, tracker가 같은 탭인데도 `/implement`를 사용자에게 입력하라고 넘김

- `git-pr`: `구현 화면` 스크린샷 촬영 — UI가 바뀐 PR이면 찍을지 묻고, 찍으면 표를 채워서 PR을 올림. `--shots both|after|none`으로 질문 생략
  - 모바일: `scripts/shot-mobile.sh`로 iOS 시뮬레이터·Android 기기에서 딥링크로 화면을 열어 캡처. After는 라이트/다크 두 벌. 앱 저장소의 `renew-shot.sh`에서 촬영 부분만 가져오고, 박혀 있던 scheme·번들 ID는 `.git/git-pr-shot.env`로 뺌
  - 웹: `/browse`로 캡처. 프로젝트에 다크 모드가 있을 때만 다크 칸 추가
  - Before는 따로 물어봄. base 브랜치로 잠깐 `git switch --detach` 했다가 돌아옴. 작업 트리가 더럽거나, 네이티브 코드·의존성이 바뀐 브랜치면 Before를 건너뜀
  - 찍은 칸은 전부 채우고 실패한 칸만 비움. 찍은 이미지는 전부 Read로 열어 스플래시·에러 화면이 아닌지 확인
  - 업로드는 `gh attach`. PR 번호가 있어야 올릴 수 있어서 draft로 만들고 → 이미지 업로드 → 본문 교체 → `gh pr ready`. 이미지 없는 본문이 리뷰어에게 보이는 순간이 없음
  - R2(본문 이미지 금지)와 "`구현 화면` 표는 비워 둔다" 규칙을 촬영한 경우에 한해 완화

### Changed

- `task-plan`: `/tracker`가 넘긴 작업이면 `tasks.md` 머리말에 `> 메타 플랜: {절대경로} — {이슈 키}`를 적고 메타 플랜의 해당 이슈 블록을 기획 원본으로 씀. 모달·상태 프레임까지 디자인 노드를 그 화면 항목으로 옮겨, 구현자가 메타 플랜을 따로 찾지 않게 함. `## 확인 필요` 각 줄 끝에 `막는 항목:` 또는 `구현 영향 없음`
- `implement`: 확인 필요가 남아 있어도 시작함. 답을 기다리는 항목만 `— **blocker**:`로 표시하고 건너뛴 뒤 독립 작업을 끝내고 한 번에 물음. `구현 영향 없음` 질문은 완료를 막지 않음(남겨두고 완료 보고에 나열). RN/Expo 프로젝트는 `/qa`를 제안하지 않고 `## 기기 확인` 체크리스트를 씀
- `~/AGENTS.md`(전역 규칙, 이 저장소 밖): 공유 루트 브랜치는 직선 이력 유지(rebase·squash, 루트 강제 푸시 금지) 절 추가, "두 번째 호출자" 규칙에 메타 플랜 예외, "서브에이전트 금지" 규칙에 보이는 대화형 세션 위임 허용(완료는 파일로 판정)

### Removed

- `qa-guide` 스킬 제거. 재설치 시 설치본에서도 삭제됨 (`install.sh`의 `removed_skills`)
  - `scripts/md_to_adf.py`는 `skills/_shared/jira/md_to_adf.py`로 옮겨 보존. 지금 쓰는 스킬은 없고, 지라 설명에 섹션을 쓰는 일이 다시 필요해서 남긴 것
  - 잔여 참조 정리: `qa/SKILL.md`의 "QA 가이드 섹션이 있으면 우선 실행" 항목, `rules/writing.md` 머리말, `skill-creator/references/directory-structure.md` 예시, `README.md` 섹션·트리·`/qa` 각주
- `git-pr`: PR 본문의 `## 테스트 케이스` 섹션 제거 — 템플릿·예시·R7 조건, `tasks.md` 진행 기록에서 검증 흔적을 전사하던 규칙 전부. 본문은 `변경사항` + (UI 변경 시) `구현 화면`만 남음
  - `references/resolution.md`가 "`## 테스트 케이스`와 같은 방식으로 `tasks.md`를 찾는다"고 가리키던 부분은 찾는 명령을 그 자리에 옮겨 적음
  - `README.md`의 git-pr 작성 규칙 목록에 남아 있던 "테스트는 `tasks.md`에 기록된 검증 내역만 옮겨 적음" 줄 삭제
  - `implement`: 진행 기록에 실행한 명령만 적는 규칙은 유지하고, 근거로 들던 "`/git-pr`이 테스트 케이스로 전사한다" 문장만 삭제

### Fixed

- `_shared/notion/fetch_notion_markdown.py`: 노션 URL에서 페이지 ID를 잘못 뽑던 버그 두 개. `?v=<view-id>`가 붙은 링크(데이터베이스 뷰에서 복사한 형태)에서 마지막 UUID인 뷰 ID를 페이지 ID로 잡았고, 뽑아낸 ID를 쓰지 않고 원본 URL을 그대로 `notion-cli`에 넘겨 `app.notion.com/p/...` 형태가 거부됐음. 이제 쿼리스트링을 뗀 경로에서 ID를 찾고, 찾은 ID를 CLI에 넘김. `/create-prd`와 `/notion-do`도 같은 스크립트를 쓰므로 함께 고쳐짐
- `_shared/notion/fetch_notion_markdown.py`: 노션 첨부 이미지가 한 시간짜리 서명 S3 URL(줄당 약 1.5KB)로 내려와 문서가 불어나던 문제 — 이미지 자리와 대체 텍스트는 남기고 URL을 `notion-image`로 바꿈(실측 30.8KB → 23.7KB). 원래 URL이 필요하면 `--keep-image-urls`
- `_shared/jira/md_to_adf.py`: `**`x`**`처럼 굵게 안의 코드를 굵게+코드 표시로 내보내 지라가 문서 형식(ADF) 오류로 거부하던 문제 — 지라는 코드 표시를 링크 외 다른 표시와 겹칠 수 없음. 코드 구간에서는 링크 표시만 남김. 실사용에서 하위 이슈 7건 생성이 모두 이 오류로 한 번 실패했음

## [0.10.0] - 2026-08-27

### Fixed

- `skill-creator`: `references/frontmatter-spec.md`의 `model:` 예시가 `claude-opus-4-6`, `references/agent-authoring.md`가 `claude-sonnet-4-6`으로 두 세대 전 모델을 가리키고 있던 것을 `claude-opus-5` / `claude-sonnet-5`로 갱신. `effort:` 설명의 "Opus 4.6 only"도 특정 모델을 못 박지 않는 문구로 교체
- `qa`: `/task-plan`이 v0.4.4에서 없앤 `README.md` / `ui-spec.md` / `progress.md`를 여전히 읽으라고 지시하던 문제 수정. 이제 `docs/<name>/plans/`의 `tasks.md` + `spec.md`만 읽고, 테스트 대상은 `spec.md`의 흐름·상태·엣지 케이스에서 도출. `tasks.md`에 `/qa-guide`가 쓴 `## QA 가이드`가 있으면 그 시나리오 표를 우선 실행
  - 결과 기록 대상을 없어진 `progress.md`에서 `tasks.md`의 `## 진행 기록` 한 줄로 변경 (기존 지시는 대상 파일이 없어 항상 실패했음)
  - 리포트 경로를 `docs/<name>/qa-report.md` → `docs/<name>/plans/qa-report.md`로 이동
  - 인자 없이 호출할 때의 자동 탐지 대상을 `docs/*/plans/tasks.md`의 헤더 `상태: 진행중`으로 명시
- `README.md`: 삭제된 `/investigate` 스킬 섹션, 0.8.0에서 제거된 mermaid 규칙과 `mermaid-forms.md` 참조, task-plan 경량화 때 없어진 `ui-spec.md` 언급 제거
- `install.sh`: `cleanup_legacy_skills`에 `investigate` 추가 — 통합 이전에 설치한 사용자 디스크에 스킬 디렉터리가 그대로 남아 있었음 (실제로 `~/.cursor/skills/investigate`가 남아 있는 것을 설치 테스트에서 확인)
- `install.sh`: Cursor `.mdc` 룰 변환이 `react-typescript`·`frontend-design` 두 개를 하드코딩하고 있어 새 룰이 Cursor에 설치되지 않던 문제 수정. `rules/*.md`를 순회하도록 바꿔 룰 파일을 추가해도 설치 스크립트를 고칠 필요가 없음. 설명·globs는 `rule_mdc_meta`에서 이름으로 찾고, 항목이 없는 룰도 일반 설명으로 설치됨 (Claude·Codex는 `copy_dir`를 쓰므로 영향 없음)

### Added

- `skill-creator`: `references/host-integration.md` 신설. 스킬 / 서브에이전트 / hook / 룰 중 어느 층에 넣을지 판단하는 표, 스킬 번들 `agents/`와 프로젝트 `.claude/agents/`의 구분, hook을 써야 하는 경우와 쓰면 안 되는 경우, 그리고 **호스트 이식성** — 이 저장소는 Claude Code·Cursor·Codex에 모두 설치되므로 `AskUserQuestion`·MCP·빌트인 스킬·hook은 전부 선택적 가속 장치이고 주 경로가 되면 안 된다는 규칙
  - Step 6 검증 체크리스트에 3개 추가: 번들 경로 실재 여부, 이식 가능한 주 경로, **다른 스킬이 만드는 파일을 읽는다면 그 스킬이 아직 그 파일을 만드는지** (스킬이 썩는 가장 흔한 경로)
- `browse`: `## 언제 browse를 쓰는가` 섹션 신설. 테스트·QA·검증·회귀·버그 재현은 browse 필수, 공개 문서 한 페이지 조회나 로그인된 실제 브라우저 세션이 필요한 작업은 호스트 기본 도구. 도구를 섞으면 쿠키·세션·`@e` ref·`snapshot -D` 기준 스냅샷이 갈라져 diff와 재현 단계가 신뢰를 잃기 때문
- `qa`: 브라우저 조작을 전부 `$B`로 하도록 규칙 추가 — `claude-in-chrome`·Playwright MCP 등 다른 브라우저 도구와 섞어 쓰지 않고, `NEEDS_SETUP`이어도 우회하지 않고 빌드 후 진행
- `qa-guide`: `scripts/md_to_adf.py` 신설. 마크다운 → ADF 변환을 모델 프롬프트에서 스크립트로 내림 — 헤딩·문단·중첩 불릿·순서 리스트·표(빈 셀 패딩 포함)·코드블록·수평선과 `code`/`strong`/`em`/`strike`/`link` 인라인 마크를 지원하고, `--section "## QA 가이드"`로 섹션만 잘라내며, `taskList`/`taskItem`을 **구조적으로 만들 수 없음**(`- [ ]`는 `[ ]`로 시작하는 일반 불릿). 결과로 "taskItem 0개인지 확인" 검증 단계가 불필요해짐
- `git-pr`: PR 생성 전 리뷰 단계 추가 (`--review` / `--no-review`). Claude Code에서는 빌트인 `/code-review`를 호출하고(인증·권한·결제·시크릿·사용자 입력이 diff에 걸리면 `/security-review`까지), 빌트인이 없는 호스트에서는 diff를 직접 읽어 체크리스트로 리뷰하는 폴백 경로. **리뷰는 PR 생성을 막지 않고, 결과를 PR 본문에 쓰지 않음** — 본문은 diff에서 확인되는 사실만 담는다는 R1이 유지됨
- `git-pr`: `references/resolution.md` 분리 — 특정 분기에서만 필요한 이슈 번호 해석·base 브랜치 해석을 SKILL.md에서 빼냄 (477 → 467줄). R1–R7 작성 규칙은 PR 본문을 쓸 때마다 필요하므로 인라인 유지
- `skills/_shared/` 신설 — 둘 이상의 스킬이 쓰는 코드를 두는 자리. `SKILL.md`가 없어 스킬 탐색에서 무시되고, 밑줄 접두사로 스킬이 아님을 표시. 왜 여기 있는지와 참조 방법을 `_shared/README.md`에 기록
  - `fetch_notion_markdown.py`가 `create-prd/scripts/`와 `notion-do/scripts/`에 md5까지 같은 사본으로 두 벌 있었음. CI가 없어 어긋나도 아무도 못 알아채는 상태였고, 한쪽만 고치면 다른 쪽이 조용히 뒤처짐. `skills/_shared/notion/`에 한 벌만 두고 양쪽이 `${CLAUDE_SKILL_DIR}/../_shared/notion/`으로 참조
  - 두 스킬 중 하나가 소유하는 방식을 쓰지 않은 이유 — 이 저장소는 스킬을 자주 지운다(지금까지 7개). 소유 스킬이 사라지면 의존하는 쪽이 같이 죽음
  - `install.sh`에 `cleanup_moved_scripts` 추가 — 기존 설치본의 사본 두 개와 빈 `scripts/` 디렉터리를 제거. `copy_dir`가 `skills/`를 재귀 복사하므로 설치 로직 자체는 변경 없음(`--only skills`도 그대로 동작)
- `rules/writing.md` 신설 — `/task-plan`·`/implement`·`/qa-guide`·`/skill-creator`에 네 벌로 복사돼 있던(그리고 이미 서로 어긋나 있던) `Communication Style` 블록의 원본. 각 스킬에는 한 문단 요약 + 이 파일 링크 + 스킬별 적용 범위 한 줄만 남김. 룰 파일이 설치되지 않은 환경에서도 요약만으로 동작하도록 자립적으로 작성

### Changed

- `task-plan`: 5줄짜리 Flow를 실행 가능한 단계로 확장. 계획이 필요한 작업인지 먼저 판단(Step 0), 코드베이스 탐색의 목적·중단 시점 명시(Step 2), **Phase 분해 기준 신설**(Step 3) — Phase는 끝났을 때 검증 가능한 단위, 순서는 타입·상수 → 데이터·API → 상태·훅 → UI → 화면 연결, 3–6개 항목, 의존성은 한 방향
  - `tasks.md`(무엇을 어떤 순서로)와 `spec.md`(무엇이 맞는 동작인지)의 경계를 표로 고정하고 같은 내용을 양쪽에 쓰지 않도록 규칙화
  - 리뷰 요청 형식 고정 — 문서 경로 / Phase 목록 / 확인 필요 건수
  - 호스트 이식성 규칙 추가: 모든 질문과 보고는 평문 대화가 기본. 구조화된 질문 도구는 있으면 쓰되 없어도 동작해야 함
- `implement`: 구현 완료 후 "컨텍스트가 무거우므로 **새 대화에서** `/qa`를 실행해주세요" 안내 제거. 리포트가 파일로 나가므로 대화를 갈아탈 이유가 없음 — 지금 이어서 실행할지 묻고, 새 세션을 원하는지는 사용자가 정함
- `skill-creator`: 문서 분리 기준을 "내용 종류"에서 **"매번 필요한가, 가끔 필요한가"**로 교체. 매번 참조하는 규칙을 `templates/`로 빼면 읽기 한 번만 늘고 절약이 0이므로 인라인 유지가 맞고, 특정 분기에서만 필요한 것만 `references/`로 보냄. `No inline policies` 체크 항목을 `Conditional content extracted`로 대체하고 `writing-guide.md`의 원칙 1·5와 안티패턴 목록도 같은 기준으로 정정
- `git-pr`: 상단 안내를 `AskUserQuestion` 전제에서 "있으면 쓰고, 없으면 같은 질문을 평문으로"로 교체 — Cursor·Codex에서도 모든 단계가 동작해야 함

### Removed

- `caveman` 스킬 삭제. v0.9.0에서 다른 스킬의 자동 적용을 이미 끊어 직접 호출로만 남아 있었고, "출력 토큰 65% 절감"은 구 모델 기준 측정치라 현행 모델에서는 근거가 약함. `install.sh`가 기존 설치본에서 자동 제거

## [0.9.0] - 2026-08-25

### Changed

- `task-plan`, `implement`, `qa-guide`, `skill-creator`: `## Communication Style` 섹션에서 `caveman` 자동 적용을 제거하고, "구현하지 않은 사람이 읽는다"는 기준의 서술 규칙으로 교체. 압축이 아니라 이해 가능성이 목표 — 배경 → 결론 순서, 구현자만 아는 용어는 한 문장으로 풀거나 삭제, 배경 설명이 두세 문장을 넘으면 문단 대신 한 줄로 접기. `/caveman`은 사용자가 직접 호출할 때만 동작
- `git-pr`: PR 제목을 `[이슈번호] 요약` 형태로 생성. 이슈 번호는 `--issue <no>` 플래그 → `tasks.md` 헤더의 `> 이슈:` → 브랜치명의 Jira 키(`ABC-123`) 순으로 찾고, 아무 데서도 안 나오면 직접 입력할지 생략할지 물어봄. `--no-issue`를 주면 묻지 않고 요약만 사용. 브랜치명에 그냥 들어간 숫자(`fix/500-error`)는 이슈 번호로 보지 않음
- `git-pr`: R6(`####` 판단 근거 블록) 규칙에 리뷰어 기준 조항 추가 — 최대 3문장, 용어는 풀거나 빼고, 배경이 3문장을 넘으면 블록을 쓰지 말고 불릿 한 줄로 접음. diff를 읽어야만 이해되는 문단은 삭제
  - `pr-body.example.md`에 나쁜 예/좋은 예 비교 블록 추가, `pr-body.template.md`의 `####` 자리 안내 문구 교체
- `implement`: Phase마다 접근법을 요약하고 승인을 받던 게이트 제거 — 계획은 `task-plan`에서 이미 합의된 것으로 보고 Phase를 안내만 한 뒤 바로 구현하고, 끝나면 다음 Phase로 자동 진행. 중단 지점을 예전의 "Phase 시작 전 매번"에서 실제로 사람이 필요한 순간으로 옮긴 것
  - 구현 사이클을 `구현 → 검증 → 기록`으로 변경. 검증은 프로젝트에 실제로 있는 명령(타입체크·린트·테스트·빌드)을 변경 범위에 맞춰 실행하고, 실패는 Phase 안에서 고쳐서 재실행. 같은 이유로 두 번 실패하면 계획이 틀렸다는 신호로 보고 중단
  - 중단 조건표 신설: 문서가 정하지 않은 결정 / PRD에 없는 사용자 노출 문구 / 공유 컴포넌트 수정·새 라이브러리 도입 / 검증 2회 실패 / 되돌리기 어려운 작업 / 사용자만 할 수 있는 일. 그 외(파일 배치, 네이밍, 헬퍼 분리, Phase 내부 순서, 자기 실수 수정)는 묻지 않고 진행
  - 중단 시 답에 의존하지 않는 작업은 뒤 Phase까지 먼저 끝낸 뒤 한 번에 모아서 질문
  - 중단된 작업 재개 시 "이어서 할까요?" 확인 제거 — 어디서부터 이어가는지만 한 줄로 알리고 계속. 단 `## 확인 필요`에 미답변 항목이 있으면 코드 작성 전에 먼저 질문
  - `## 진행 기록`에 `검증:` 줄 추가 — 실제로 실행한 명령만 기록 (`/git-pr`이 이 줄을 PR 테스트 케이스로 전사하므로 실행하지 않은 검증은 PR의 허위 기재가 됨)
- `implement`: `## 진행 기록`을 "무엇을 구현했는지" 기록에서 "체크리스트가 못 담는 것"만 남기는 기록으로 변경 — 체크박스에 이미 있는 구현 내역·파일 목록을 다시 쓰지 않고, 구현 중 내린 결정과 이유·계획과 달라진 점·블로커만 한 줄씩. Phase 완료 기본형은 `- Phase N 완료` 한 줄
- `implement`: 전체 완료 시 진행 기록에 요약을 다시 쓰지 않고 `- 전체 구현 완료` 한 줄만 추가

### Added

- `task-plan`: `## 확인 필요` 섹션 신설 — 계획만으로 결정 못 하는 항목을 한 줄 질문으로 모아두고, **답을 받으면 질문 줄을 삭제하고 결정된 내용만 남김**. 항목이 다 없어지면 섹션 자체를 삭제 (`tasks.template.md`에 자리 추가)
- `implement`: 중단할 때 **먼저 `spec.md`에 기록하고 그다음 대화로 질문**하는 2단계로 변경. `## 결정이 필요한 부분` 섹션에 `지금 상태 / 왜 막히는지 / 선택지 / 추천`을 사람이 읽을 수 있는 형태로 적는다 — 대화는 스크롤에 묻히고 다음 세션이 못 읽지만 설계서는 남기 때문. 선택지는 기술이 아니라 사용자가 보게 될 결과로 비교하고(`응답을 캐시한다` ✗ → `재진입이 즉시 뜨지만 다른 기기 변경이 1분 늦게 보인다` ✓), 답을 받으면 블록을 지우고 결정된 내용을 흐름·상태·엣지 케이스 본문에 녹임
  - 계획 단계 질문(`tasks.md`의 `## 확인 필요`)과 구현 중 막힌 결정(`spec.md`의 `## 결정이 필요한 부분`)을 구분 — 같은 항목을 양쪽에 쓰지 않음
  - 재개 시와 전체 완료 시 두 섹션의 미답변 항목을 확인 — 열린 질문이 남아 있으면 완료 처리하지 않음
- `implement`: 중단 시 쓰는 고정 양식(`### 확인이 필요합니다`) 추가 — 막힌 지점 / 필요한 것 / 선택지 / 추천 / 답을 받으면 할 일. 선택지와 추천을 같은 메시지에 넣고, 사용자 노출 문구는 지어내지 않고 반드시 질문

## [0.8.0] - 2026-08-05

### Added

- `git-pr`: PR 본문을 마크다운 문서로 먼저 확인하는 미리보기 모드 추가 (`--preview` 또는 "미리보기 문서로 먼저 보여줘" 류 요청). 레포 루트에 `.pr-preview.md`를 만들어 에디터 마크다운 프리뷰로 확인한 뒤 생성하며, PR이 실제로 만들어진 뒤에만 미리보기 파일을 삭제 (생성 실패 시엔 남겨서 재시도 가능)
  - 미리보기 파일을 사용자가 직접 수정해도 됨 — `수정할게요` 선택 시 파일을 다시 읽는 것부터 시작해 사용자의 편집 내용을 기준으로 삼음
  - 프리앰블(제목/head/base)과 본문 경계는 `<!-- ↓↓↓ PR 본문 시작 ↓↓↓ -->` 마커로 구분 — 본문 안에 `---`가 들어가므로 구분선을 경계로 쓰지 않음

### Removed

- `git-pr`: PR 본문의 mermaid 다이어그램 기능 전면 제거. 다이어그램이 이해를 돕기보다 방해하는 경우가 잦았음 — 그림이 불릿보다 시선을 먼저 가져가는데, 정작 담긴 정보는 불릿보다 적어서 리뷰어가 정보량이 더 적은 쪽을 먼저 읽게 됨. "언제 그릴지"를 판정하는 규칙을 다듬는 방향도 검토했으나, 판정 기준을 아무리 좁혀도 경계 사례에서 득실이 분명치 않아 기능 자체를 걷어내는 쪽을 택함
  - R2를 "다이어그램을 그릴지 판단하는 게이트"에서 "산문과 불릿만 사용한다"는 금지 규칙으로 교체. 흐름이 불릿으로 설명이 안 될 만큼 얽혀 있으면 그림을 그릴 게 아니라 그룹을 쪼개라는 지침으로 대체
  - `templates/mermaid-forms.md` 삭제 (다이어그램 형태 5종 + 공통 제약)
  - `pr-body.template.md`의 mermaid 블록 자리, `pr-body.example.md`의 다이어그램 관련 안내 문구 삭제

### Changed

- `git-pr`: PR 본문 전달을 `--body "{BODY}"`에서 `--body-file`로 교체 — 본문에 백틱·따옴표·`$`가 들어가면 셸 인터폴레이션에서 깨지던 문제
- `git-pr`: frontmatter `allowed-tools`에 `Read, Write, Edit` 추가 — 기존에도 템플릿 읽기와 충돌 해결 편집을 지시하면서 선언이 빠져 있었음

## [0.7.0] - 2026-08-05

### Changed

- `git-pr`: PR 본문 템플릿 전면 개편 — 노이즈 제거가 목적. 기존 `구현사항` / `특이사항` / `핵심 리뷰 포인트` / `구현 화면` / `테스트 케이스` 5개 고정 섹션을 `변경사항` / `구현 화면` / `테스트 케이스` 3개로 축소하고, 뒤 2개는 조건을 만족할 때만 출력
  - `변경사항`: 커밋 순서 나열 대신 사용자가 체감하는 기능/시나리오 단위로 그룹핑해 소제목(`###`)을 만들고, 그룹당 불릿 5개 상한. 판단 근거가 필요할 때만 `####` 부연설명 추가
  - `특이사항` / `핵심 리뷰 포인트` 제거 — 항상 존재하는 섹션이라 채울 내용이 없으면 "없음"을 쓰거나 지어내게 되던 문제
  - 조건 미충족 섹션은 제목과 구분선까지 삭제 — "없음", 빈 체크리스트, 빈 표를 남기지 않음
- `git-pr`: PR 본문 작성 규칙 R1–R7 신설 — diff로 확인 가능한 사실만 기록, 백틱은 식별자(경로·함수명·명령어·환경변수)에만 사용하고 한글 설명문에는 사용 금지(한 불릿에 백틱 3개 초과 시 재작성), "전반적으로 개선"·"안정성 향상" 등 내용 없는 표현 금지
- `git-pr`: mermaid 다이어그램을 "그릴지"와 "무엇으로 그릴지"로 분리. 불릿만으로 순서 파악이 안 되는 덩어리에만 그리고, 형태는 변경 성격에 따라 flowchart / sequenceDiagram / stateDiagram-v2 / erDiagram 중 선택 (기존엔 `flowchart LR` 고정)
- `git-pr`: `테스트 케이스`를 자동 생성에서 전사 방식으로 변경 — `tasks.md`의 `## 진행 기록`에 남은 실제 검증 내역만 옮겨 적고, 기록이 없으면 섹션 삭제. 테스트 파일이 diff에 추가된 것은 실행 증거로 보지 않으며, 시나리오를 사용자에게 되묻지 않음
- `git-pr`: `SKILL.md` 문서를 영어로 전환. `AskUserQuestion` prompt/options 등 실행 시 사용자에게 노출되는 문자열은 한국어 유지

### Added

- `git-pr/templates/` 추가 — `pr-body.template.md`(골격), `pr-body.example.md`(문장 톤 샘플), `mermaid-forms.md`(다이어그램 형태 5종 + 공통 제약). `SKILL.md`에 인라인으로 있던 템플릿을 분리해 `task-plan` 스킬의 `templates/` 컨벤션에 맞춤

## [0.6.1] - 2026-07-07

### Changed

- `install.sh --update`: 변경된 파일마다 diff를 보여주고 overwrite/skip/show-diff를 묻던 프롬프트를 제거 — `--update` 실행 시 변경된 파일은 항상 최신 버전으로 자동 반영
- `install.sh`: 설치 완료 시 물어보던 "Browse 지금 빌드할까요?" 프롬프트 제거 — browse 바이너리는 `/qa`, `/browse` 스킬이 실제로 처음 사용될 때 없으면 그때 빌드 여부를 확인 (`.claude/skills/qa/SKILL.md`, `.claude/skills/browse/SKILL.md`의 기존 Setup 단계)

## [0.6.0] - 2026-07-07

### Added

- `create-prd` 스킬 추가 — 큰 마크다운 문서(로컬 파일 또는 Notion URL/page ID)를 H2 제목 기준으로 분할해 `docs/<name>/prd/`에 섹션별 파일 + 목차가 있는 `0-overview.md`를 생성
- `notion-do` 스킬 추가 — Notion 링크를 `notion-cli`로 읽어와 요약/추출/질문답변/변환/번역 등 사용자가 요청하는 임의의 작업을 수행하는 범용 Notion 액션 스킬
- `install.sh`: 실행 초반에 `/dev/tty`를 무조건 열어보던 로직을 제거하고, 실제 프롬프트가 필요한 시점에만 지연 바인딩하는 `ensure_tty()`로 교체. `--claude --global --update`처럼 필요한 플래그가 모두 주어진 비대화형 실행(CI, 파이프 등)은 더 이상 터미널을 요구하지 않음

### Fixed

- `install.sh`: 컨트롤링 터미널이 없는 환경에서 `error()`가 정의되기도 전에 호출되어 알아보기 힘든 `command not found` 오류로 죽던 문제 수정 — 이제 각 프롬프트 지점에서 안전한 기본값으로 대체(기존 설치 감지 시 fresh install, 파일 변경 diff 시 skip, browse 빌드 시 skip)하고 상황을 안내하는 경고를 출력
- `qa-guide`: QA 가이드를 별도 `qa-guide.md` 파일 대신 `tasks.md` 안의 `## QA 가이드` 섹션으로 작성하도록 변경 — task-plan 산출물을 `tasks.md` 하나로 유지. `tasks.md` 헤더에 Jira 이슈 키가 있으면 `acli`로 해당 섹션을 이슈 설명에도 동기화(acli 미설치/미로그인 시 스킵하고 안내만 표시)

## [0.5.2] - 2026-07-07

### Added

- `ai-skills install` 명령 추가 — 아직 설치하지 않은 에디터(claude/cursor/codex)를 추가로 설치할 때 사용. `~/.ai-skills/repo`를 pull한 뒤 `install.sh`에 인자를 그대로 위임하며, 옵션 없이 실행하면 `install.sh` 자체의 에디터/범위 대화형 선택으로 진입

### Changed

- `ai-skills update`: 기록된 설치 대상이 1개뿐이어도 항상 어떤 것을 업데이트할지 확인하는 대화형 프롬프트를 표시하도록 변경 (기존엔 대상이 1개면 프롬프트 없이 바로 진행)
- `README.md`에 `ai-skills install` 사용법 추가, `ai-skills update` 설명 문구 수정

## [0.5.1] - 2026-07-07

### Added

- `ai-skills update`: 기록된 설치 대상이 둘 이상이면 어떤 것을 업데이트할지 번호로 고르는 대화형 프롬프트 추가 (기존엔 항상 전부 갱신)
- `ai-skills update`에 `--claude` / `--cursor` / `--codex` 필터 플래그 추가 — 지정한 대상만 업데이트
- `ai-skills update --all` 추가 — 프롬프트 없이 기록된 모든 대상 업데이트 (기존 동작과 동일)
- `README.md` "업데이트 (`ai-skills` CLI)" 섹션에 대화형 프롬프트 예시와 필터 플래그 표 추가

## [0.5.0] - 2026-07-07

### Added

- **Codex 지원** (`install.sh --codex`) — Cursor 미러링 방식으로 `~/.codex/`(전역) 또는 `./.codex/`(프로젝트)에 skills·rules 복사, Codex가 읽는 `AGENTS.md`(전역 `~/.codex/AGENTS.md` / 프로젝트 루트)에 스킬 참조 병합. rules는 `.mdc`가 아닌 일반 `.md`로 설치. 대화형 메뉴·`--help`·예시에 Codex 추가. `ai-skills update`도 기록된 codex 대상을 동일하게 순회 갱신
- `ai-skills` 전역 CLI 추가 (`bin/ai-skills`) — `curl | bash` 전체 재다운로드 없이 한 줄로 업데이트
  - `ai-skills update`: `~/.ai-skills/repo`를 pull한 뒤 `~/.ai-skills/installs.json`에 기록된 모든 설치 대상을 저장된 mode/scope로 `install.sh --update` 재실행 (project scope는 기록된 `target_dir` 상위에서 실행해 타깃을 정확히 복원)
  - `ai-skills version`: 로컬 설치 버전과 원격 최신 버전(`origin/HEAD`)을 비교해 출력
  - 에이전트 훅(Claude SessionStart / Cursor sessionStart / Codex hooks.json)에 의존하지 않는 순수 셸 도구 — 어떤 에이전트를 쓰든 동일하게 동작
- `install.sh`: 비-`--local` 설치 시 저장소를 `~/.ai-skills/repo`에 **영구 clone**으로 유지 (기존 `mktemp` + `trap rm` 임시 clone 대체, `git pull --ff-only`로 갱신)
- `install.sh`: 설치 완료 후 `~/.ai-skills/installs.json`에 `{mode, scope, target_dir}` 기록 (동일 `target_dir` dedupe), `~/.ai-skills/bin/ai-skills` 배치 + `chmod +x`, 셸 rc(`~/.zshrc`/`~/.bashrc`)에 전용 마커(`# AI-SKILLS-PATH:START/END`)로 PATH 1회 등록 (idempotent)

### Changed

- `README.md` 설치 섹션에 `ai-skills update` / `ai-skills version` 사용법 추가, 기존 `curl | bash ... --update`는 "최초 설치 또는 CLI 미등록 환경용"으로 재배치
- `--local` 설치는 영구 clone / 설치 기록 / CLI·PATH 등록을 전부 스킵 (개발·테스트 경로 유지)

## [0.4.9] - 2026-07-07

### Added

- `caveman` 스킬 번들 추가 — [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) (MIT License)에서 vendoring
  - `.claude/skills/caveman/SKILL.md`, `README.md`, `LICENSE` 추가 (원 저작권 고지 보존)
  - `README.md`에 `/caveman` 섹션 및 프로젝트 구조 다이어그램 항목 추가

### Changed

- `task-plan`, `implement`, `qa-guide`, `skill-creator`: `## Communication Style` 섹션의 `caveman` 적용을 "설치되어 있으면"에서 필수 적용으로 변경 — 이제 저장소에 번들되어 있으므로 무조건 사용

## [0.4.8] - 2026-07-07

### Changed

- `task-plan`, `implement`, `qa-guide`, `skill-creator`: added a `## Communication Style` section instructing each skill to apply the (optional, personally-installed) `caveman` skill to conversational chatter and free-text prose sections, to cut down on verbose output
  - Scope: chat responses (approach summaries, completion/validation reports, review prompts) AND free-text prose inside generated documents (개요, 엣지 케이스 설명, 진행 기록 등)
  - Explicitly excluded: structured elements — tables, checklists, header fields, code blocks, file paths — stay in normal format regardless of caveman mode
  - Guarded with "if available" at the time — later bundled directly into the repo, see 0.4.9

## [0.4.7] - 2026-07-01

### Removed

- `evaluate` 스킬 제거 (deprecated) — 체크리스트 기반 코드 품질 평가 워크플로우 전체 폐기
- `finalize` 스킬 제거 (deprecated) — 작업 문서 최종 정리(임시 문서 삭제 + Implementation Map 병합) 워크플로우 전체 폐기
- `install.sh`: `cleanup_legacy_skills()`에 `evaluate`, `finalize` 추가 — `--update` 실행 시 기존 설치에서 자동 삭제
- `install.sh`: 버전 `0.4.7`으로 갱신

### Changed

- `implement` 스킬에서 `evaluate`/`finalize` 관련 참조 제거
  - Step 3 완료 처리에서 "`/evaluate` 실행 제안" 항목 삭제
  - `evaluate.md` 기반 위반사항 수정 워크플로우였던 "Step 5: Evaluation-Based Fixes" 섹션 전체 삭제
  - Rules에서 "Evaluation-based fixes are limited to violation items" 항목 삭제
- `skill-creator/references/directory-structure.md`: "Full" 복잡도 예시를 `/evaluate` → `/skill-creator`로 교체 (더 이상 존재하지 않는 스킬을 예시로 두지 않기 위함)
- `README.md`: `/evaluate`, `/finalize` 섹션 및 프로젝트 구조 다이어그램에서 관련 항목 제거
- `install.sh`: Cursor용 `AGENTS.md` 워크플로우 표에서 `evaluate` 행 제거

### Migration

- `--update`로 재설치하면 `.claude/skills/evaluate/`, `.claude/skills/finalize/`가 자동 삭제됩니다.
- 이전에 `/evaluate`로 생성한 `evaluate.md`, `/finalize`가 정리한 산출물은 **사용자 산출물**이므로 자동 삭제되지 않습니다. 필요 시 수동 정리하세요.
- 코드 품질 체크가 필요하면 별도 도구를 사용하거나 직접 리뷰하세요. 작업 문서 정리가 필요하면 수동으로 임시 문서를 삭제하세요.

```bash
curl -fsSL https://raw.githubusercontent.com/paycrux/ai-skills/main/install.sh | bash -s -- --claude --global --update
```

## [0.4.6] - 2026-07-01

### Changed

- `qa-guide` 스킬을 슬림화된 task-plan 산출물에 맞춰 정렬
  - 참조 문서를 `docs/<name>/plans/tasks.md` + `spec.md` 두 개로 축소 — `README.md` / `progress.md` / `findings.md` 참조 전부 제거
  - 자동 감지를 `docs/*/plans/tasks.md` 헤더의 `상태: 진행중 | 완료` grep으로 변경
  - jira-issue 인자 매칭을 `tasks.md` 헤더 `이슈:` 필드 기준으로 변경
  - `test-case`의 "휴먼 테스트" 요소를 가볍게 흡수: "사전 준비"를 "사전 조건" / "테스트 데이터" 두 섹션으로 분리, 2개 이상 상태/옵션 조합이 있는 시나리오는 별도 매트릭스 없이 같은 시나리오 표에 조합별 행을 추가하는 규칙 도입
- `finalize` 스킬에서 `test-cases.md` 관련 참조 제거 (Step 1 문서 읽기, preserve 표, 완료 리포트, Rules)

### Removed

- `test-case` 스킬 제거 (deprecated) — agent-browser/e2e 자동화를 겨냥한 조합 매트릭스, 표준화 액션 동사, 셀렉터 힌트, YAML 자동화 메타데이터 등 무거운 산출물을 폐기하고, 사람이 읽는 유용한 부분만 `qa-guide`로 이관
- `install.sh`: `cleanup_legacy_skills()`에 `test-case` 추가 — `--update` 실행 시 기존 설치에서 자동 삭제
- `install.sh`: 버전 `0.4.6`으로 갱신

### Migration

- `--update`로 재설치하면 `.claude/skills/test-case/`가 자동 삭제되고 `qa-guide/SKILL.md`가 새 버전으로 덮어쓰기 됩니다.
- 이전에 `/test-case`로 생성한 `test-cases.md`는 **사용자 산출물**이므로 자동 삭제되지 않습니다. 필요 시 수동 정리하세요. 앞으로 인간이 읽는 테스트 문서는 `/qa-guide`로 생성합니다.
- agent-browser/e2e 자동화 파싱용 산출물이 필요하다면 이번 변경으로 더 이상 제공되지 않으니, 별도 도구나 직접 작성이 필요합니다.

```bash
curl -fsSL https://raw.githubusercontent.com/paycrux/ai-skills/main/install.sh | bash -s -- --claude --global --update
```

## [0.4.5] - 2026-05-20

### Changed

- `implement` 스킬을 슬림화된 task-plan 산출물에 맞춰 정렬
  - 참조 문서를 `tasks.md` + `spec.md` 두 개로 축소 — `README.md` / `findings.md` / `ui-spec.md` / `progress.md` 참조 전부 제거
  - 경로를 `docs/<name>/plans/`로 통일 (자동 감지는 `docs/*/plans/tasks.md` 헤더의 `상태: 진행중` grep)
  - Phase 진행 기록을 별도 `progress.md`가 아닌 `tasks.md`의 `## 진행 기록` 섹션에 누적
  - 전체 완료 처리는 `tasks.md` 헤더 `상태:` 필드를 `완료`로 변경 (별도 `README.md` 상태 갱신 제거)
  - Approach summary 입력 출처를 `findings.md` 대신 `tasks.md` Phase task의 sub-bullet(재사용/패턴) + `spec.md`로 변경
- `rules/react-typescript.md`: 단일 "성능" 섹션을 **렌더링**과 **메모이제이션** 두 섹션으로 분리
  - **렌더링** (React 기본기): 안정적 key, 렌더링 주체 격리, 상태 위치, 파생 값 — 리렌더 이슈는 이 구조적 해결을 먼저 시도
  - **메모이제이션**: `useMemo` / `useCallback` / `React.memo`는 **사용자가 명시적으로 요청할 때만** 도입 — 측정 없이 선제적으로 추가 금지
  - 기존 `컴포넌트 패턴`의 key 규칙과 파생 값 규칙은 `렌더링` 섹션으로 이동
  - `implement` Rules 및 Step 2-2에도 "렌더링 구조 우선, 메모이제이션은 사용자 요청 시에만" 명시
- `install.sh`: 버전 `0.4.5`로 갱신

### Migration

- `--update`로 재설치하면 `implement/SKILL.md`와 `rules/react-typescript.md`가 diff 확인 후 덮어쓰기 됩니다. 이번 변경으로 ai-skills 자체에서 새로 삭제되는 파일은 없습니다 (기존 `cleanup_legacy_skills` / `cleanup_legacy_agents` / `cleanup_task_plan_legacy`로 충분).
- 사용자가 이전 `implement` 버전으로 만든 `docs/<name>/` 하위의 `README.md` / `findings.md` / `ui-spec.md` / `progress.md`는 **사용자 산출물**이므로 설치 스크립트가 자동 삭제하지 않습니다. 필요 시 수동 정리하세요. 새로 시작하는 작업은 `docs/<name>/plans/tasks.md`의 `## 진행 기록`만 사용합니다.
- `react-typescript.md`를 커스터마이즈했다면 `--update` 시 diff가 표시되니 확인 후 덮어쓰기/스킵을 선택하세요.

```bash
curl -fsSL https://raw.githubusercontent.com/paycrux/ai-skills/main/install.sh | bash -s -- --claude --global --update
```

## [0.4.4] - 2026-05-20

### Changed

- `task-plan` 스킬 전면 슬림화 — SKILL.md 570→69줄, 산출물을 `tasks.md` + `spec.md` 2개로 축소
  - 작업 종류(버그 수정 / 기능 개발 / 기능 수정)는 `tasks.md` 헤더 메타데이터로만 표시 — 별도 템플릿 분기 제거
  - 코드베이스 탐색 결과(재사용 컴포넌트, 라이브러리 패턴, 관련 파일)는 Phase 항목의 sub-bullet로 인라인
  - Figma 노드는 task 라인에 인라인 링크로 표기, 한 노드가 여러 sub-area에 매핑되면 task 라인을 분리
  - "기능 수정" 작업은 원본 plans에 `참조:` 헤더 링크만 추가, 원본 파일은 수정하지 않음
  - PR 생성은 `/git-pr`에 위임 (Creating-PR / PRD-change 섹션 제거)

### Removed

- `task-plan/templates/`: `README.template.md`, `findings.template.md`, `progress.template.md`, `ui-spec.template.md` 제거
- `task-plan/references/`: `compliance-checklist.md`, `design-handling.md`, `exploration-strategy.md` 폴더 통째로 제거
- SKILL.md에서 grill-me 인터뷰 / 타입 분기 / compliance check / context monitor / inline fallback / task completion / session handoff 섹션 제거

### Fixed

- `install.sh`: `cleanup_task_plan_legacy()` 추가 — `--update` 실행 시 폐기된 `task-plan/references/`, `task-plan/agents/`, 레거시 템플릿 파일(`README`, `findings`, `progress`, `ui-spec`) 자동 정리

## [0.4.3] - 2026-04-22

### Added

- `git-pr` 스킬 추가 — 브랜치 작업 + PR 생성 통합 인터랙티브 워크플로우
  - 새 브랜치 생성 / 현재 브랜치 사용 두 가지 모드 지원 (`--mode git|pr|both`)
  - 서브 브랜치(-dev/-stg) 생성 및 리베이스 플로우
  - 리베이스 충돌 발생 시 파일별 분석 → 사용자 승인 → 해결 루프 자동 처리
  - PR 초안 자동 생성 — 커밋 로그와 diff stat 분석으로 제목·본문 초안 작성 후 사용자 확인. 구현사항·특이사항·핵심 리뷰 포인트·테스트 케이스 자동 채움, 구현 화면은 사용자가 직접 추가
  - 모든 사용자 안내 메시지 한국어 처리

### Changed

- `git-branch`, `pr` 스킬을 `git-pr`로 통합 및 삭제
- `task-plan` 스킬: opusplan 모델 감지 및 서브에이전트 위임 로직 제거 — Claude Code가 세션 중 모델 전환을 지원하지 않아 실효성이 없고, v0.4.0의 "서브에이전트 없이 직접 실행" 원칙과도 충돌하여 삭제
- `investigate` 스킬 삭제

### Fixed

- install.sh: `cleanup_legacy_skills()` 추가 — `--update` 실행 시 레거시 스킬 디렉토리(`git-branch/`) 자동 정리

## [0.4.2] - 2026-04-08

### Changed

- 모든 스킬 산출물(템플릿 + 인라인 출력 예시)을 한국어로 통일
  - `task-plan`, `study`, `evaluate`, `implement`, `finalize`, `test-case`, `skill-creator` — 언어 규칙을 "산출물은 한국어로 작성"으로 변경
  - `evaluate/templates/report.md`, `project-context-block.md` — 헤더/라벨 한글화
  - `test-case/templates/test-cases.template.md` — 헤더/라벨/주석 한글화
  - `study/SKILL.md` — 케이스 스터디 구조 템플릿 한글화
  - `implement/SKILL.md` — 접근법 요약, progress 기록, QA 안내 메시지 한글화
  - `finalize/SKILL.md` — 구현 맵 테이블, 완료 리포트, 에지 케이스 메시지 한글화
- CLAUDE.md Language Rules 예외에 skill output templates 추가

## [0.4.1] - 2026-04-06

### Added

- `/finalize` 스킬 추가 — 구현, 평가, QA 완료 후 작업 문서를 최종 정리. spec.md에 Implementation Map을 병합하고 임시 문서(findings, tasks, progress, evaluate, qa-report, qa-guide)를 삭제. `/finalize <task-folder-name>`으로 호출.
- spec.md `Implementation Map` 섹션 도입 — spec 항목별로 구현 파일과 기술 결정을 매핑하여, 다른 AI 에이전트(Codex, Gemini, Cursor 등)가 파일 탐색 없이 바로 코드로 진입 가능

## [0.4.0] - 2026-04-06

### Changed

- **아키텍처: 서브에이전트 전면 제거** — 모든 스킬이 서브에이전트 대신 메인 대화에서 직접 실행. 독립 에이전트 컨텍스트 간 중복 파일 읽기가 사라져 토큰 소모 대폭 감소.
- `/implement` — `implement-engineering` / `implement-react` 에이전트 위임 제거, 코드 직접 구현
- `/evaluate` — 5개 병렬 에이전트를 메인 대화의 단일 체크리스트 평가로 대체
- `/task-plan` — `evaluate-docs` 에이전트를 인라인 문서 품질 검사로 대체, 코드베이스 탐색도 Explore 서브에이전트 대신 직접 수행
- `/qa` — 버그 수정을 implement 에이전트 위임 대신 직접 실행
- CLAUDE.md — "전문 에이전트 사용" 규칙을 "직접 구현 (서브에이전트 없음)"으로 교체
- AGENTS.md (Cursor) — 직접 구현 워크플로우에 맞게 전면 재작성
- evaluate 리포트 템플릿 간소화 (에이전트별 섹션 제거)
- install.sh 버전을 v0.4.0으로 업데이트

### Removed

- 에이전트 파일 8개 삭제: `implement-engineering.md`, `implement-react.md`, `evaluate-react.md`, `evaluate-engineering.md`, `evaluate-a11y.md`, `evaluate-security.md`, `evaluate-performance.md`, `evaluate-docs.md`
- 삭제된 에이전트의 메모리 디렉토리 제거
- install.sh에서 `--only agents` 옵션 제거
- install.sh에서 "skills가 agents에 의존" 로직 제거

### Added

- install.sh: `cleanup_legacy_agents()` 추가 — `--update` 실행 시 레거시 에이전트 파일과 빈 `agents/` 디렉토리 자동 정리
- README.md: v0.3.1 → v0.4.0 마이그레이션 가이드 추가

## [0.3.1] - 2026-04-06

### Added

- `.claude/docs/` 폴더 추가 — 프로젝트별 UI 패턴 레퍼런스 문서 저장 위치
- `docs/partner-jirisan.md` — white_label admin/partner 앱용 Jirisan DataTable 패턴 레퍼런스
- `docs/partner-option-group-factory.md` — white_label admin/partner 앱용 OptionGroupFactory (Advanced Search) 패턴 레퍼런스
- install.sh: `docs/` 폴더 설치 지원 및 `--only docs` 옵션 추가

### Changed

- task-plan: white_label + admin/partner 작업 시 Figma에서 table/search-filter UI 감지 → 해당 패턴 문서 참조 후 ui-spec.md에 `## Pattern Reference` 섹션으로 embed
- CLAUDE.md: 레포 내 모든 기록은 영어로 작성하는 언어 규칙 추가

## [0.3.0] - 2026-04-01

### Changed

- 평가/구현 에이전트 출력 템플릿을 영어로 전환 — "Write results in Korean" → "Write results in the user's language"
- investigate 스킬 삭제 → task-plan 스킬에 bug 타입 분기로 통합 (증상 수집 → 가설 생성 → 검증 루프)
- useEffect 의존성 배열 규칙을 exhaustive-deps에서 무한루프 방지 중심으로 변경
- evaluate-react의 Hook 규칙에서 eslint-disable 관련 항목 제거, 무한루프 판단 기준 추가

### Added

- evaluate, qa, test-case 스킬에 task-plan progress.md 연동 섹션 추가
- qa 스킬 browse 바이너리 탐색에 `.cursor/` 경로 지원

### Removed

- `/investigate` 스킬 및 템플릿 파일 5개 (SKILL.md, findings.md, hypothesis.md, save-policy.md, symptom-block.md)
- install.sh AGENTS.md에서 investigate 스킬 참조 제거

## [0.2.1] - 2026-04-01

### Added

- browse 바이너리 탐색에 `.cursor/` 경로 지원 (프로젝트 로컬 + 글로벌)

### Changed

- browse 내부 상태 디렉토리를 `.gstack/`에서 `.ai-skills/`로 마이그레이션 (chromium-profile, sidebar 등)

## [0.2.0] - 2026-04-01

### Added

- /browse 스킬 추가 — 헤드리스 브라우저로 웹 앱 탐색/테스트/스크린샷
- /qa 스킬 추가 — task-plan 문서 기반 브라우저 QA 검증
- install.sh에 browse 셋업 안내 (Playwright Chromium)
- /implement 완료 후 /qa 검증 안내 메시지 추가

## [0.1.1] - 2026-04-01

### Added

- 평가 에이전트 3종 추가: evaluate-a11y (접근성), evaluate-security (보안), evaluate-performance (성능)
- /evaluate가 5개 에이전트 병렬 실행으로 확장 (기존 2개 → 5개)
- /investigate 스킬 추가 — 체계적 디버깅 + 근본원인 분석

### Changed

- evaluate 에이전트를 skills 내장에서 프로젝트 agents 디렉토리로 이동
- evaluate-docs 에이전트 경로를 프로젝트 agents 디렉토리로 변경
- 평가 리포트 템플릿에 접근성/보안/성능 섹션 추가
- install.sh: --only skills 시 agents도 함께 설치 (의존성)
- install.sh: Cursor용 AGENTS.md에 investigate 스킬 및 신규 에이전트 반영

## [0.1.0] - 2026-04-01

### Added

- 초기 skills 구성 (evaluate, task-plan)
- 에이전트 추가 (evaluate-react, evaluate-engineering, evaluate-docs)
- `install.sh` 배포 스크립트 추가
- `install.sh`에 `--claude`/`--cursor`, `--global`/`--project` 옵션 지원
- skill-creator 스킬 추가

### Changed

- evaluate skill을 모듈화 구조로 리팩토링
- task-plan skill을 모듈화 구조로 리팩토링
- README 전면 개선 및 CURSOR_SETUP_GUIDE 제거

### Fixed

- CLAUDE.md 문서 수정
- install.sh 버그 수정
- 업데이트 시 커스텀 내용 덮어쓰기 경고 추가
