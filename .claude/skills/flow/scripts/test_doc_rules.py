"""Document rules: MECE classification and the pattern-shaped writing rules, checked on a task's JSON,
and the page markup that keeps hierarchy in the grid instead of in rules and boxes."""

import copy
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import doccheck  # noqa: E402

FLOW = Path(__file__).with_name("flow.py")
CSS = Path(__file__).parent.parent / "assets" / "page.css"
HOME_DIR = tempfile.TemporaryDirectory()
os.environ["FLOW_HOME"] = HOME_DIR.name


def kinds(task):
    return [k for k, _, _ in doccheck.task_problems(task)]


def base():
    """A clean finished-looking task: every rule below passes on it."""
    return {
        "id": "t", "title": "Task",
        "stages": {
            "plan": {"status": "done", "summary": "범위를 정함", "conclusion": ["목록 화면만 만들어요."], "blocks": [
                {"type": "quote", "title": "기획서 발췌", "items": [
                    {"text": "목록을 보여 준다.", "source": "2-1"},
                    {"text": "빈 목록이면 안내 문구를 보여 준다.", "source": "2-1"},
                    {"text": "상세는 다음 작업에서 한다.", "source": "2-2"}]},
                {"type": "table", "title": "지금 구조", "columns": ["영역", "지금", "바뀌는 것"], "rows": [
                    ["목록", "앱 훅 <code>useList</code>가 서버 목록을 읽어요", "빈 상태를 더해요"]]}]},
            "tasks": {"status": "done", "summary": "Phase 2개", "conclusion": [
                "데이터: 목록 응답 타입을 더했어요 [[P1]].", "화면: 빈 목록 안내를 그려요 [[P2]]."], "blocks": [
                {"type": "checklist", "id": "P1", "title": "Phase 1 · 데이터", "items": [
                    {"id": "P1-1", "title": "목록 응답 타입", "done": True, "rows": [["파일", "<code>lib/api/list.ts</code>"]]},
                    {"id": "P1-V", "title": "검증: <code>yarn tsc</code> 통과", "done": True}]},
                {"type": "checklist", "id": "P2", "title": "Phase 2 · 화면", "items": [
                    {"id": "P2-1", "title": "빈 목록 안내", "done": True, "rows": [["파일", "<code>app/list.tsx</code>"]]},
                    {"id": "P2-V", "title": "검증: 화면에서 빈 목록 확인", "done": True}]}]},
        },
    }


class CleanTaskTest(unittest.TestCase):
    def test_clean_task_has_no_problems(self):
        self.assertEqual(doccheck.task_problems(base()), [])


class MutuallyExclusiveTest(unittest.TestCase):
    def test_same_quote_source_split_in_two_groups_fails(self):
        t = base()
        t["stages"]["plan"]["blocks"][0]["items"].append({"text": "정렬은 최신순이다.", "source": "2-1"})
        self.assertIn("quote-split", kinds(t))

    def test_two_tables_with_the_same_columns_fail(self):
        t = base()
        t["stages"]["plan"]["blocks"].append(copy.deepcopy(t["stages"]["plan"]["blocks"][1]) | {"title": "데몬 구조"})
        self.assertIn("same-columns", kinds(t))

    def test_same_sentence_in_two_places_fails(self):
        t = base()
        t["stages"]["done"] = {"status": "done", "summary": "PR 없음",
                               "conclusion": ["데이터: 목록 응답 타입을 더했어요."]}
        self.assertIn("duplicate", kinds(t))

    def test_item_decision_restating_its_question_fails(self):
        t = base()
        t["stages"]["grill"] = {"rounds": [{"id": "R1", "questions": [
            {"id": "Q1", "title": "빈 목록", "decision": "빈 목록이면 안내 문구와 새로고침 버튼을 같이 보여 줘요.", "appliedTo": "[[P2-1]]"}]}]}
        t["stages"]["tasks"]["blocks"][1]["items"][0]["rows"].append(
            ["결정", "빈 목록이면 안내 문구와 새로고침 버튼을 같이 보여 줘요 [[R1-Q1]]"])
        self.assertIn("duplicate", kinds(t))

    def test_same_image_in_two_tables_passes(self):
        t = base()
        t["stages"]["plan"]["blocks"].append({"slot": "design", "type": "table", "rows": [["목록 화면 초안", "-", "../images/list-screen-draft.png"]]})
        t["stages"]["done"] = {"status": "done", "summary": "s", "conclusion": ["c"], "blocks": [
            {"slot": "screens", "type": "table", "rows": [["목록 화면 초안", "-", "../images/list-screen-draft.png"]]}]}
        import copy
        import schema
        self.assertNotIn("duplicate", kinds(schema.expand(copy.deepcopy(t))))

    def test_short_or_different_sentences_pass(self):
        t = base()
        t["stages"]["done"] = {"status": "done", "summary": "PR 없음", "conclusion": ["PR은 만들지 않았어요."]}
        self.assertEqual(kinds(t), [])

    def test_conclusion_line_packing_three_blocks_fails(self):
        t = base()
        t["stages"]["tasks"]["conclusion"] = ["데이터와 화면과 마무리를 했어요 [[P1]] [[P2]] [[P3]]."]
        self.assertIn("packed", kinds(t))


class CellTest(unittest.TestCase):
    """A cell is plain lines: no table, small grey label or heading inside it, no column name repeated as a
    label, no run of sentences."""

    def cell(self, text):
        t = base()
        t["stages"]["plan"]["blocks"][1]["rows"][0][2] = text
        return kinds(t)

    def test_table_inside_a_cell_fails(self):
        self.assertIn("cell-nest", self.cell("<table><tr><td>a</td></tr></table>"))

    def test_small_label_inside_a_cell_fails(self):
        self.assertIn("cell-nest", self.cell("<small>근거</small> 빈 상태를 더해요"))

    def test_column_name_repeated_as_a_label_fails(self):
        self.assertIn("cell-label", self.cell("바뀌는 것: 빈 상태를 더해요"))

    def test_other_label_lines_pass(self):
        self.assertEqual(self.cell("화면: 빈 상태를 더해요<br>문구: 기획서 그대로"), [])

    def test_three_sentences_on_one_line_fail(self):
        self.assertIn("cell-prose", self.cell("빈 상태를 더해요. 문구는 기획서를 따라요. 아이콘은 없어요."))

    def test_table_inside_a_conclusion_line_fails(self):
        t = base()
        t["stages"]["plan"]["conclusion"] = ["<table><tr><td>목표</td><td>목록</td></tr></table>"]
        self.assertIn("cell-nest", kinds(t))

    def test_integration_test_conclusion_table_passes(self):
        t = base()
        t["type"] = "통합 테스트"
        t["stages"]["verify"] = {"status": "now", "summary": "s", "conclusion": [
            "<table><tr><td><b>상태</b></td><td>FAIL<table><tr><td><b>iOS 미통과</b></td><td>1건</td></tr></table></td></tr></table>"]}
        self.assertNotIn("cell-nest", kinds(t))

    def test_repeated_slot_shares_its_columns(self):
        t = base()
        a = t["stages"]["plan"]["blocks"][1] | {"slot": "scenarios", "title": "GA"}
        t["stages"]["plan"]["blocks"][1:] = [a, copy.deepcopy(a) | {"title": "IL"}]
        self.assertNotIn("same-columns", kinds(t))


class IntentTest(unittest.TestCase):
    """A plan item says why it is built — the purpose and what the questions decided — under its title."""

    def live(self):
        t = base()
        t["stages"]["tasks"]["status"] = "now"
        for b in t["stages"]["tasks"]["blocks"]:
            b["tests"] = {"core": "핵심", "items": ["항목"]}
        for b in t["stages"]["tasks"]["blocks"]:
            for it in b["items"]:
                if not it["id"].endswith("-V"):
                    it["rows"].insert(0, ["의도", "빈 목록에서도 사용자가 다음 행동을 알게"])
        return t

    def test_live_item_with_intent_passes(self):
        self.assertNotIn("no-intent", kinds(self.live()))

    def test_live_item_without_intent_fails(self):
        t = self.live()
        t["stages"]["tasks"]["blocks"][0]["items"][0]["rows"].pop(0)
        self.assertIn("no-intent", kinds(t))

    def test_finished_plan_is_not_rewritten(self):
        self.assertNotIn("no-intent", kinds(base()))


class CollectivelyExhaustiveTest(unittest.TestCase):
    def test_tasks_conclusion_missing_a_phase_fails(self):
        t = base()
        t["stages"]["tasks"]["conclusion"] = ["데이터: 목록 응답 타입을 더했어요 [[P1]]."]
        found = doccheck.task_problems(t)
        self.assertIn("uncovered", [k for k, _, _ in found])
        self.assertTrue(any("P2" in m for _, _, m in found))

    def test_citing_an_item_covers_its_phase(self):
        t = base()
        t["stages"]["tasks"]["conclusion"][1] = "화면: 빈 목록 안내를 그려요 [[P2-1]]."
        self.assertEqual(kinds(t), [])

    def test_item_without_a_file_fails(self):
        t = base()
        t["stages"]["tasks"]["blocks"][1]["items"].insert(1, {"id": "P2-2", "title": "타입 검사", "done": True, "rows": [["파일", "—"]]})
        self.assertIn("no-file", kinds(t))


class WritingTest(unittest.TestCase):
    def test_empty_text_block_fails(self):
        t = base()
        t["stages"]["plan"]["blocks"].append({"type": "text", "title": "서버에 요청할 것", "html": "없어요"})
        self.assertIn("empty-block", kinds(t))

    def test_bare_identifier_cell_fails(self):
        t = base()
        t["stages"]["plan"]["blocks"][1]["rows"].append(["상태", "<code>schema.ts</code>", "칩을 붙여요"])
        self.assertIn("bare-id", kinds(t))

    def test_labelled_identifier_cell_passes(self):
        t = base()
        t["stages"]["plan"]["blocks"][1]["rows"].append(["상태", "공용 스키마 <code>schema.ts</code>", "칩을 붙여요"])
        self.assertEqual(kinds(t), [])

    def test_bare_identifier_in_a_code_column_passes(self):
        t = base()
        t["stages"]["plan"]["blocks"][1]["rows"][0][2] = "<code>yarn build</code>"
        t["stages"]["plan"]["blocks"][1]["code"] = [2]
        self.assertNotIn("bare-id", kinds(t))

    def test_tilde_range_fails(self):
        t = base()
        t["stages"]["plan"]["conclusion"] = ["프로젝트가 1~2개면 나란히 놓아요."]
        self.assertIn("tilde", kinds(t))

    def test_tilde_in_applied_to_fails(self):
        t = base()
        t["stages"]["grill"] = {"rounds": [{"id": "R1", "questions": [
            {"id": "Q1", "title": "질문", "decision": "정함", "appliedTo": ["WT-1~3 사전 조건"]}]}]}
        self.assertIn("tilde", kinds(t))

    def test_numbered_cross_reference_fails(self):
        for text in ("늘 보이는 자리가 없으면 문제 3이 그대로예요.", "패널은 Phase 6에서 붙여요."):
            t = base()
            t["stages"]["plan"]["conclusion"] = [text]
            self.assertIn("rot-label", kinds(t), text)

    def test_phase_word_in_a_block_title_passes(self):
        self.assertNotIn("rot-label", kinds(base()))

    def test_intent_basis_with_numbered_reference_fails(self):
        t = base() | {"intent": [{"text": "목록을 한눈에 본다.", "state": "confirmed", "basis": "사람과 정함 · 문제 1, 2"}]}
        self.assertIn("rot-label", kinds(t))

    def test_follow_up_text_repeating_its_date_fails(self):
        t = base() | {"followUps": [{"date": "2026-12-02", "text": "2026-12-02 이름을 바꿈", "files": ["a.ts"], "sha": "abc1234"}]}
        self.assertIn("followup-date", kinds(t))

    def test_filler_word_fails(self):
        t = base()
        t["stages"]["plan"]["conclusion"] = ["목록 화면의 안정성 향상."]
        self.assertIn("filler", kinds(t))

    def test_problem_names_where_it_is(self):
        t = base()
        t["stages"]["plan"]["conclusion"] = ["프로젝트가 1~2개면 나란히 놓아요."]
        (_, where, _), = doccheck.task_problems(t)
        self.assertEqual(where, "plan 결론 1")


def flow(cwd, *args):
    return subprocess.run([sys.executable, str(FLOW), *args], cwd=cwd, capture_output=True, text=True)


class CheckCommandTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.docs = self.root / "docs"
        self.docs.mkdir()
        flow(self.root, "domain", str(self.docs), "d", "--title", "Domain")
        self.task = self.docs / "d" / "tasks" / "t.json"

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, t):
        self.task.write_text(json.dumps(t, ensure_ascii=False))
        flow(self.root, "build", str(self.docs))

    def test_live_task_with_a_problem_fails_check(self):
        t = base()
        t["stages"]["tasks"]["status"] = "now"
        t["stages"]["plan"]["conclusion"] = ["프로젝트가 1~2개면 나란히 놓아요."]
        self.write(t)
        r = flow(self.root, "check", str(self.docs))
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("1–2", r.stdout)

    def test_finished_task_prints_a_note_and_strict_fails(self):
        t = base()
        t["stages"]["plan"]["conclusion"] = ["프로젝트가 1~2개면 나란히 놓아요."]
        t["stages"]["done"] = {"status": "done", "summary": "PR 없음", "conclusion": ["PR은 만들지 않았어요."],
                               "blocks": [{"type": "checklist", "title": "PR 전", "items": [{"id": "D1", "title": "리뷰", "done": True}]}]}
        t["pruned"] = "2026-12-02"
        self.write(t)
        r = flow(self.root, "check", str(self.docs))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("문서 점검", r.stdout)
        self.assertEqual(flow(self.root, "check", str(self.docs), "--strict").returncode, 1)


class PageMarkupTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        docs = root / "docs"
        docs.mkdir()
        flow(root, "domain", str(docs), "d", "--title", "Domain")
        t = base() | {"followUps": [{"date": "2026-12-02", "text": "이름을 바꿈", "files": ["src/a.ts"], "sha": "abc1234"}],
                      "intent": [{"text": "목록을 한눈에 본다.", "state": "confirmed", "basis": "사람과 정함"}]}
        t["stages"]["screen"] = {"status": "done", "summary": "행 2개", "conclusion": ["목록 행을 정했어요."]}
        t["stages"]["tasks"]["blocks"][0]["items"][0]["rows"] += [["재사용", "첫째 재사용"], ["재사용", "둘째 재사용"]]
        (docs / "d" / "tasks" / "t.json").write_text(json.dumps(t, ensure_ascii=False))
        flow(root, "build", str(docs))
        cls.cover = (docs / "d" / "t" / "index.html").read_text()
        cls.plan = (docs / "d" / "t" / "01-plan.html").read_text()
        cls.tasks = (docs / "d" / "t" / "03-tasks.html").read_text()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_each_list_item_and_row_starts_its_own_line(self):
        # writing_check.py reports by source line; a page on one line hides where a problem is.
        for page in (self.cover, self.plan, self.tasks):
            body = page.split("<body>", 1)[1].split('<script type="application/json"', 1)[0]
            self.assertFalse([ln for ln in body.splitlines() if ln.count("<li") > 1 or ln.count("<tr") > 1 or ln.count('class="tn') > 1])

    def test_stage_nav_stacks_summaries_instead_of_dot_joining_them(self):
        steps = re.findall(r'<a class="step[^>]*>.*?</a>', self.plan)
        self.assertTrue(steps)
        self.assertFalse([x for x in steps if " · " in re.sub(r"<b>.*?</b>|title=\"[^\"]*\"", "", x)])
        self.assertFalse([ln for ln in self.plan.splitlines() if ln.count('class="step') > 1])

    def test_follow_ups_label_file_and_commit_instead_of_code_only_cells(self):
        self.assertIn("커밋 <code>abc1234</code>", self.cover)
        self.assertNotRegex(self.cover, r"<td><code>[^<]*</code></td>")

    def test_head_meta_is_spaced_not_dot_joined(self):
        meta = re.search(r'<p class="meta">(.*?)</p>', self.plan).group(1)
        self.assertNotIn(" · ", re.sub(r"<[^>]+>", "|", meta))

    def test_two_stage_page_groups_its_conclusion_by_stage(self):
        section = re.search(r'<section class="conclusion".*?</section>', self.plan, re.S).group(0)
        self.assertIn('<h3>기획</h3>', section)
        self.assertIn('<h3>화면 · SOT 맵</h3>', section)

    def test_repeated_row_label_is_written_once(self):
        item = re.search(r'<li id="P1-1".*?</li>\n?</ul>|<li id="P1-1".*?</dl>', self.tasks, re.S).group(0)
        self.assertEqual(item.count("<dt>재사용</dt>"), 1)
        self.assertEqual(item.count("<dd>"), 3)

    def test_intent_heading_sits_in_the_label_column(self):
        self.assertNotIn('class="intent-card"', self.cover)
        self.assertRegex(self.cover, r'<h2>이 기능의 의도')


class PageCssTest(unittest.TestCase):
    """Hierarchy comes from columns and space. A rule may stay only where it draws the app's own UI, a table's
    header and row lines, or the decision bar of a question card."""
    ALLOWED = {".mm", ".mock.banner", ".tt.empty", ".step.skip::before", ".fld textarea:focus", ".q .decision",
               "th", "thead th", "tbody > tr > td", ".page td table td", ".conclusion table td"}

    def test_no_rules_or_bars_mark_hierarchy(self):
        bad = []
        for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", CSS.read_text()):
            sel = sel.strip().split("\n")[-1].strip()
            if any(sel.startswith(a) for a in self.ALLOWED):
                continue
            if re.search(r"border(-top|-bottom|-left|-right)?\s*:(?!\s*(0|none)\b)", body) or \
               re.search(r"inset\s+-?\d+(\.\d+)?px\s+0\s+0\s+(var|#)|inset\s+0\s+-?\d+px\s+0\s+(var|#)", body):
                bad.append(sel)
        self.assertEqual(bad, [])

    def rule(self, selector):
        m = re.search(r"(?:^|\n)" + re.escape(selector) + r"\s*\{([^{}]*)\}", CSS.read_text())
        self.assertIsNotNone(m, selector)
        return m.group(1)

    def size(self, selector):
        body = self.rule(selector)
        token = re.search(r"font-size:\s*var\(--t-(\w)\)", body).group(1)
        return dict(re.findall(r"--t-(\w):\s*(\d+)px", CSS.read_text()))[token]

    def test_titles_sit_above_full_width_content(self):
        for sel in (".page > *", ".page > h2", ".conclusion h2", ".conclusion .cbody", ".stage-card h2", ".stage-card .cbody"):
            self.assertIn("grid-column: 1 / 13", self.rule(sel), sel)

    def test_body_text_is_16px_on_every_page(self):
        for sel in (".conclusion ul", "table", ".tbl", ".check .why", ".check .rows", ".q .rec-line, .sq .rec-line", ".q-ctx", ".page td table td", ".row > div", ".lead"):
            self.assertIn("font-size: var(--t-b)", self.rule(sel), sel)
        kept = r"(?:^|\n)(?:\.(?:nav|peek|toast|banner|mm-body|tt|bn|ex-row|dom|step|mdview)|details\.gate)[^{]*\{[^}]*\}"
        self.assertNotRegex(re.sub(kept, "", CSS.read_text()), r"font-size:\s*1[45]px")

    def test_body_lines_and_inline_code_are_16px_too(self):
        for sel in (".note", ".page > h2 small, .page > h2.screen small", ".cols h3", ".page > h3.minor small"):
            self.assertIn("font-size: var(--t-b)", self.rule(sel), sel)
        for sel in ("code", "a.ref"):
            self.assertRegex(self.rule(sel), r"\b1em var\(--mono\)", sel)

    def test_nothing_in_the_page_body_is_smaller_than_16px(self):
        chrome = (r"\.(?:nav|peek|toast|banner|savebar|mm|mm-body|tt|bn|bn-sub|bn-row|ex-\w+|dom|step|done-tasks|nav-\w+|legend|"
                  r"search|st-dot|k|k-rec|enum|pin|mk|fig)\b|details\.gate|button|body\.collapsed|\.share|\.mdview h1")
        small = re.compile(r"font-size:\s*(?:var\(--t-s\)|(?:[0-9]|1[0-5])(?:\.\d+)?px)|font:[^;]*\b0\.\d+em")
        bad = []
        for sel, body in re.findall(r"(?:^|\n)\s*([^{}@/\n][^{}]*)\{([^{}]*)\}", CSS.read_text()):
            if small.search(body) and not re.search(chrome, sel):
                bad.append(sel.strip())
        self.assertEqual(bad, [])

    def test_table_has_a_header_line_and_grey_row_lines(self):
        self.assertIn("border-bottom: 1px solid var(--faint)", self.rule("th"))
        self.assertIn("inset 0 -1px 0 var(--faint)", self.rule("thead th"))
        self.assertIn("border-bottom: 1px solid var(--hair)", self.rule("tbody > tr > td"))
        self.assertIn("border: 0", self.rule(".page td table td"))
        self.assertIn("border: 0", self.rule(".conclusion table td"))

    def test_table_header_text_is_14px(self):
        self.assertEqual(self.size("th"), "14")

    def test_question_card_keeps_the_earlier_card_style(self):
        self.assertIn("background: var(--tint)", self.rule(".q .q-why"))
        self.assertIn("border-left: 2px solid var(--st-done)", self.rule(".q .decision"))

    def test_done_checks_fold_small(self):
        self.assertIn("font-size: 14px", self.rule("details.gate"))

    def test_question_page_keeps_the_label_column(self):
        self.assertIn("grid-column: 1 / 4", self.rule(".page.grill > h2"))
        self.assertIn("grid-column: 4 / 13", self.rule(".page.grill > *"))

    def test_plan_items_sit_inside_their_phase(self):
        self.assertIn("margin-left: var(--gutter)", self.rule(".check li > label, .check .why, .check .rows"))

    def test_group_title_outranks_table_title_outranks_header(self):
        part, title, head = (int(self.size(s)) for s in (".page > h2.part", ".page > h2", "th"))
        self.assertGreater(part, title)
        self.assertGreater(title, head)

    def test_vertical_space_follows_the_baseline_unit(self):
        root = re.search(r":root\s*\{([^}]*)\}", CSS.read_text()).group(1)
        self.assertIn("--lh:", root)


if __name__ == "__main__":
    unittest.main()
