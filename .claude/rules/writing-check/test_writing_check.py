"""Tests for writing_check.py — run: python3 -B -m unittest discover -s <this dir> -p 'test_*.py'"""

import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("writing_check.py")


def check(text, name="doc.md", *flags):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / name
        path.write_text(text, encoding="utf-8")
        result = subprocess.run(
            ["python3", "-B", str(SCRIPT), *flags, str(path)], capture_output=True, text=True
        )
        lines = [line.replace(str(path), name) for line in result.stdout.splitlines()]
        return result.returncode, lines


def rules(lines):
    return [line.split("  ")[1] for line in lines]


class CleanDocument(unittest.TestCase):
    def test_clean_markdown_exits_zero_with_no_output(self):
        code, lines = check("## 개요\n\n11월에 앱을 쓴 사람은 1,426,988명이다.\n")
        self.assertEqual((code, lines), (0, []))

    def test_missing_file_exits_two(self):
        result = subprocess.run(
            ["python3", "-B", str(SCRIPT), "/nonexistent/file.md"], capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 2)


class OutputFormat(unittest.TestCase):
    def test_reports_path_line_rule_content_and_exits_one(self):
        code, lines = check("## 개요\n\n2~3번 방문한 사람\n")
        self.assertEqual(code, 1)
        self.assertEqual(lines, ["doc.md:3  range-tilde  2~3번 방문한 사람"])


class RangeTilde(unittest.TestCase):
    def test_flags_tilde_between_numbers(self):
        _, lines = check("11/1~28 네 주\n0.29~0.38\n")
        self.assertEqual(rules(lines), ["range-tilde", "range-tilde"])

    def test_ignores_home_paths_inline_code_and_fenced_code(self):
        text = "`~/Desktop/a~1` 경로\n파일은 ~/x 에 있다\n```\n2~3\n```\n"
        self.assertEqual(check(text), (0, []))

    def test_en_dash_range_passes(self):
        self.assertEqual(check("2–3번, 28.0–28.7%\n"), (0, []))


class Filler(unittest.TestCase):
    def test_flags_filler_words(self):
        _, lines = check("전반적으로 정리했다\n안정성 향상을 위해 바꿨다\n")
        self.assertEqual(rules(lines), ["filler", "filler"])


class LongSentence(unittest.TestCase):
    LONG = " ".join(["단어"] * 26) + "."

    def test_flags_sentence_over_25_words(self):
        _, lines = check(self.LONG + "\n")
        self.assertEqual(rules(lines), ["long-sentence"])

    def test_counts_each_sentence_on_a_line_separately(self):
        short = " ".join(["단어"] * 20) + "."
        self.assertEqual(check(f"{short} {short}\n"), (0, []))

    def test_br_splits_sentences(self):
        half = " ".join(["단어"] * 15)
        self.assertEqual(check(f"{half}<br>{half}\n"), (0, []))

    def test_tables_headings_and_code_are_not_counted(self):
        words = " ".join(["단어"] * 30)
        text = f"## {words}\n\n| a | b |\n|---|---|\n| {words} | x |\n\n```\n{words}\n```\n"
        self.assertEqual(check(text), (0, []))

    def test_table_inside_blockquote_is_a_table(self):
        words = " ".join(["단어"] * 30)
        text = f"> | a | b |\n> | --- | --- |\n> | {words} | x |\n"
        self.assertEqual(check(text), (0, []))

    def test_html_elements_on_one_line_are_separate_sentences(self):
        half = " ".join(["단어"] * 15)
        page = f"<html><body>\n<ul><li>{half}</li><li>{half}</li></ul><p>2</p><p>3</p>\n</body></html>\n"
        self.assertEqual(check(page, "page.html"), (0, []))

    def test_flags_long_sentence_in_html_paragraph(self):
        page = f"<html><body>\n<p>{self.LONG}</p>\n</body></html>\n"
        _, lines = check(page, "page.html")
        self.assertEqual(rules(lines), ["long-sentence"])


class HeavyWord(unittest.TestCase):
    def test_flags_heavy_forms(self):
        text = (
            "배포에 있어서 주의한다\n"
            "값이 저장되어진다\n"
            "취소하는 것이 가능하다\n"
            "검증을 진행했다\n"
            "점검을 수행한다\n"
            "서버에 의해 거절된다\n"
        )
        _, lines = check(text)
        self.assertEqual(rules(lines), ["heavy-word"] * 6)

    def test_plain_forms_pass(self):
        text = "배포에서 주의한다\n값을 저장한다\n취소할 수 있다\n진행 상황을 본다\n서버가 거절한다\n"
        self.assertEqual(check(text), (0, []))


class JoinedNumbers(unittest.TestCase):
    def test_flags_numbers_joined_with_middle_dot(self):
        _, lines = check("정상 0–17% · 회귀 34–50% 라 25% 로 올리자\n")
        self.assertEqual(rules(lines), ["dot-joined"])

    def test_middle_dot_between_words_passes(self):
        self.assertEqual(check("2026년 11월 · 출처 GA4 컴포즈\n컴포즈·하삼동 비교\n"), (0, []))

    def test_flags_numbers_joined_with_slash(self):
        _, lines = check("1회 36%/32%\n컴포즈 142.7만 명 / 하삼동 21.8만 명\n")
        self.assertEqual(rules(lines), ["slash-joined", "slash-joined"])

    def test_pass_counts_and_dates_pass(self):
        self.assertEqual(check("통과 3/3, 11/1 시작\n"), (0, []))


class RotLabels(unittest.TestCase):
    def test_flags_cross_references_dates_and_basis_lines(self):
        text = "- 첫 열기 멈춤 (문제 2)\n- 흰 띠 (11-24 발견)\n상태는 11-24 기준.\n아래 표의 수치는 iOS 기준.\n"
        _, lines = check(text)
        self.assertEqual(rules(lines), ["rot-label"] * 4)


class Headings(unittest.TestCase):
    def test_flags_catch_all_headings(self):
        _, lines = check("## 기타\n### 표 보충\n## 개요\n")
        self.assertEqual(rules(lines), ["catch-all-heading", "catch-all-heading"])

    def test_flags_question_headings(self):
        _, lines = check("## 무엇이 문제였나?\n")
        self.assertEqual(rules(lines), ["question-heading"])


class MarkdownTables(unittest.TestCase):
    def test_flags_before_after_chain_in_cell(self):
        text = "| 시트 | 판정 |\n|---|---|\n| A | 7초 → 0.4초 |\n"
        _, lines = check(text)
        self.assertEqual(lines, ["doc.md:3  cell-chain  7초 → 0.4초"])

    def test_arrow_between_words_in_cell_passes(self):
        text = "| 문제 | 원인 |\n|---|---|\n| 반복 | 한 바퀴가 1분을 넘음<br>판정이 갈림 → 결국 3번 중 1번 통과로 낮춤 |\n"
        self.assertEqual(check(text), (0, []))

    def test_flags_empty_cell_outside_first_column(self):
        text = "| 항목 | 회원 | 비회원 |\n|---|---|---|\n| 앱을 쓴 사람 | | 3명 |\n"
        _, lines = check(text)
        self.assertEqual(rules(lines), ["empty-cell"])

    def test_empty_first_cell_is_a_merge_and_passes(self):
        text = "| 기기 | 플랫폼 | 값 |\n|---|---|---|\n| 폴드3 | Android | 3 |\n| | iOS | - |\n"
        self.assertEqual(check(text), (0, []))

    def test_cell_holding_only_inline_code_is_not_empty(self):
        text = "| 필드 | 타입 |\n|---|---|\n| 이름 | `string` |\n| `foo` | `bar` |\n"
        self.assertEqual(check(text), (0, []))

    def test_row_of_only_code_cells_is_not_a_separator(self):
        text = "| a | b |\n|---|---|\n| `foo` | |\n"
        _, lines = check(text)
        self.assertEqual(rules(lines), ["empty-cell"])

    def test_row_of_code_cells_is_still_checked(self):
        text = "| 필드 | 값 |\n|---|---|\n| `foo` | 2~3번 |\n"
        _, lines = check(text)
        self.assertEqual(rules(lines), ["range-tilde"])

    def test_flags_table_indented_inside_list(self):
        text = "- 결과\n  | a | b |\n  |---|---|\n  | 1 | 2 |\n"
        _, lines = check(text)
        self.assertEqual(rules(lines), ["indented-table"] * 3)


class SlackDraft(unittest.TestCase):
    TEXT = "공유드립니다.\n\n```\n표\n```\n\n- 컴포즈 36%\n• 하삼동 32%\n1. 참고\n"

    def test_flags_code_blocks_and_lists_in_slack_mode(self):
        _, lines = check(self.TEXT, "draft.md", "--slack")
        self.assertEqual(
            rules(lines),
            ["slack-code-block", "slack-code-block", "slack-list", "slack-list", "slack-list"],
        )

    def test_same_text_passes_without_slack_mode(self):
        self.assertEqual(check(self.TEXT, "draft.md"), (0, []))


class Html(unittest.TestCase):
    PAGE = """<!doctype html>
<html><head><style>
.a::after { content: "1~2"; }
</style></head>
<body>
<h2>기타</h2>
<table>
<tr><th>구간</th><th>회원</th></tr>
<tr><td>2~3번</td><td></td></tr>
</table>
<p><code>a~1</code> 정상 0–17% · 회귀 34–50%</p>
<script>const r = "3~4";</script>
</body></html>
"""

    def test_checks_visible_text_cells_and_headings_with_source_lines(self):
        code, lines = check(self.PAGE, "report.html")
        self.assertEqual(code, 1)
        self.assertEqual(
            lines,
            [
                "report.html:6  catch-all-heading  기타",
                "report.html:9  range-tilde  2~3번",
                "report.html:9  empty-cell  (empty)",
                "report.html:11  dot-joined  정상 0–17% · 회귀 34–50%",
            ],
        )


if __name__ == "__main__":
    unittest.main()
