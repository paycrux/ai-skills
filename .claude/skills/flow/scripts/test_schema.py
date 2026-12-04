"""The document format comes first: every block of a core stage fills one named slot whose title, columns
and row labels are fixed, and the page draws each slot in its fixed place."""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import schema  # noqa: E402

FLOW = Path(__file__).with_name("flow.py")
HOME_DIR = tempfile.TemporaryDirectory()
os.environ["FLOW_HOME"] = HOME_DIR.name


def task():
    return {
        "id": "t", "title": "Task",
        "stages": {
            "plan": {"status": "done", "summary": "범위를 정함", "conclusion": ["목록 화면만 만들고 상세는 다음 작업이에요."], "blocks": [
                {"slot": "sources", "type": "quote", "items": [{"text": "목록을 보여 준다.", "source": "2-1"}]},
                {"slot": "scope", "type": "table", "rows": [["목록", "함", "기획서 2-1"], ["상세", "안 함", "기획서 2-2"]]},
                {"slot": "now", "type": "table", "rows": [["목록 화면", "앱 훅 <code>useList</code>가 서버 목록을 읽어요", "빈 상태를 더해요", "기획서에 빈 상태가 있어요"]]},
                {"slot": "design", "type": "table", "rows": [["목록", "[Figma](https://www.figma.com/design/k?node-id=1-2)", "-"]]}]},
            "screen": {"status": "done", "summary": "행 1개", "conclusion": ["목록 [[S1]]을 정했어요."]},
            "tasks": {"status": "now", "summary": "Phase 1개", "conclusion": ["화면: 빈 목록 안내를 그려요 [[P1]]."], "blocks": [
                {"slot": "phase", "type": "checklist", "id": "P1", "title": "Phase 1 · 화면", "items": [
                    {"id": "P1-1", "title": "빈 목록 안내", "done": False, "rows": [["파일", "<code>app/list.tsx</code>"], ["SOT", "[[S1]]"]]},
                    {"id": "P1-V", "title": "검증: 화면에서 빈 목록 확인", "done": False}]}]},
        },
    }


def kinds(t):
    return [k for k, _, _ in schema.validate(t)]


class ValidateTest(unittest.TestCase):
    def test_slotted_task_passes(self):
        self.assertEqual(schema.validate(task()), [])

    def test_block_without_slot_fails(self):
        t = task()
        t["stages"]["plan"]["blocks"].append({"type": "text", "title": "범위 밖", "html": "리브랜딩"})
        self.assertIn("no-slot", kinds(t))

    def test_unknown_slot_fails(self):
        t = task()
        t["stages"]["plan"]["blocks"].append({"slot": "notes", "type": "text", "html": "메모"})
        self.assertIn("unknown-slot", kinds(t))

    def test_single_slot_used_twice_fails(self):
        t = task()
        t["stages"]["plan"]["blocks"].append({"slot": "now", "type": "table", "rows": [["데몬", "도구가 없어요", "도구를 더해요", "시아가 써요"]]})
        self.assertIn("slot-twice", kinds(t))

    def test_wrong_type_fails(self):
        t = task()
        t["stages"]["plan"]["blocks"][3] = {"slot": "design", "type": "text", "html": "글로 쓴 설명"}
        self.assertIn("slot-type", kinds(t))

    def test_columns_other_than_the_slots_fail(self):
        t = task()
        t["stages"]["plan"]["blocks"][2]["columns"] = ["영역", "지금", "바뀌는 것"]
        self.assertIn("columns", kinds(t))

    def test_row_with_wrong_cell_count_fails(self):
        t = task()
        t["stages"]["plan"]["blocks"][2]["rows"].append(["데몬", "도구가 없어요"])
        self.assertIn("cells", kinds(t))

    def test_scope_value_outside_the_set_fails(self):
        t = task()
        t["stages"]["plan"]["blocks"][1]["rows"].append(["검색", "나중에", "대화"])
        self.assertIn("scope-value", kinds(t))

    def test_same_first_cell_twice_fails(self):
        t = task()
        t["stages"]["plan"]["blocks"][2]["rows"].append(["목록 화면", "정렬이 없어요", "정렬을 더해요", "기획서"])
        self.assertIn("row-twice", kinds(t))

    def test_item_row_label_outside_the_list_fails(self):
        t = task()
        t["stages"]["tasks"]["blocks"][0]["items"][0]["rows"].append(["메모", "나중에"])
        self.assertIn("row-label", kinds(t))

    def test_problem_slot_needs_its_problem_name(self):
        t = task()
        t["stages"]["plan"]["blocks"].append({"slot": "problem-cause", "type": "text", "html": "원인"})
        self.assertIn("no-name", kinds(t))

    def test_problem_slots_repeat_per_problem(self):
        t = task()
        t["stages"]["plan"]["blocks"] += [
            {"slot": "problem-cause", "type": "text", "name": "빈 화면", "html": "목록 훅이 오류를 삼켜요 <code>useList.ts:12</code>"},
            {"slot": "problem-cause", "type": "text", "name": "느린 로딩", "html": "요청이 두 번 나가요 <code>list.tsx:40</code>"}]
        self.assertEqual(kinds(t), [])

    def test_screen_conclusion_must_point_at_sot_rows(self):
        t = task()
        t["stages"]["screen"]["conclusion"] = ["화면을 정리했어요."]
        self.assertIn("screen-ref", kinds(t))

    def test_plan_conclusion_must_not_repeat_screen_rows(self):
        t = task()
        t["stages"]["plan"]["conclusion"] = ["목록 [[S1]]을 만들어요."]
        self.assertIn("plan-ref", kinds(t))

    def test_more_than_five_conclusion_lines_fail(self):
        t = task()
        t["stages"]["plan"]["conclusion"] = [f"사실 {i}이에요." for i in range(6)]
        self.assertIn("conclusion-count", kinds(t))

    def test_own_stage_is_free_form(self):
        t = task()
        t["stages"]["hyunsu:notes"] = {"title": "메모", "status": "done", "conclusion": ["메모를 남겼어요."],
                                       "blocks": [{"type": "text", "title": "아무거나", "html": "자유"}]}
        self.assertEqual(kinds(t), [])


class InferTest(unittest.TestCase):
    def test_known_titles_map_to_slots(self):
        cases = [("plan", {"type": "quote", "title": "기획서 발췌"}, "sources"),
                 ("plan", {"type": "table", "title": "디자인"}, "design"),
                 ("plan", {"type": "table", "title": "지금 구조"}, "now"),
                 ("plan", {"type": "diagram", "title": "서버 · 앱 흐름"}, "flow"),
                 ("tasks", {"type": "checklist", "id": "P3", "title": "Phase 3 · 화면"}, "phase"),
                 ("verify", {"type": "checklist", "title": "버그"}, "bugs"),
                 ("done", {"type": "checklist", "title": "PR 전"}, "pr"),
                 ("done", {"type": "text", "title": "서버 · 기획에 요청할 것", "html": "없어요"}, "drop"),
                 ("plan", {"type": "table", "title": "데몬 변경"}, None)]
        for stage, block, want in cases:
            self.assertEqual(schema.infer(stage, block), want, block)

    def test_new_stage_skeleton_is_slotted(self):
        from model import stage_skeleton
        for key in ("plan", "verify", "done", "release"):
            for b in stage_skeleton(key).get("blocks", []):
                self.assertIn("slot", b, (key, b))


def flow(cwd, *args):
    return subprocess.run([sys.executable, str(FLOW), *args], cwd=cwd, capture_output=True, text=True)


class PageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.docs = self.root / "docs"
        self.docs.mkdir()
        flow(self.root, "domain", str(self.docs), "d", "--title", "Domain")
        self.file = self.docs / "d" / "tasks" / "t.json"

    def tearDown(self):
        self.tmp.cleanup()

    def build(self, t):
        self.file.write_text(json.dumps(t, ensure_ascii=False))
        r = flow(self.root, "build", str(self.docs))
        self.assertEqual(r.returncode, 0, r.stderr)
        return (self.docs / "d" / "t" / "01-plan.html").read_text()

    def test_slot_draws_its_fixed_title_and_columns_in_slot_order(self):
        t = task()
        blocks = t["stages"]["plan"]["blocks"]
        t["stages"]["plan"]["blocks"] = [blocks[3], blocks[2], blocks[0], blocks[1]]
        page = self.build(t)
        heads = re.findall(r"<h2[^>]*>([^<]+)", page.split('class="conclusion"', 1)[1])
        self.assertEqual([h for h in heads if h != "결론"][:4], ["근거 문장", "범위", "지금 구조", "디자인"])
        self.assertIn("<th>바꾸는 것</th><th>근거</th>", page)

    def test_migrate_apply_fills_slots_it_can_infer(self):
        t = task()
        for b in t["stages"]["plan"]["blocks"]:
            b.pop("slot")
        t["stages"]["plan"]["blocks"][0]["title"] = "기획서 발췌"
        t["stages"]["plan"]["blocks"][2]["title"] = "지금 구조"
        t["stages"]["plan"]["blocks"][3]["title"] = "디자인"
        t["stages"]["plan"]["blocks"][1]["title"] = "범위 정리"
        self.file.write_text(json.dumps(t, ensure_ascii=False))
        r = flow(self.root, "migrate", str(self.docs), "--apply")
        out = json.loads(self.file.read_text())
        slots = [b.get("slot") for b in out["stages"]["plan"]["blocks"]]
        self.assertEqual(slots, ["sources", None, "now", "design"])
        self.assertIn("범위 정리", r.stdout)


QA_CONCLUSION = ("<table><tbody>"
                 "<tr><td><b>상태</b></td><td><span class=\"k v-fail\">FAIL</span> 재검증 전"
                 "<table><tbody><tr><td><b>Android 미통과</b></td><td>1건: Fail 1</td></tr></tbody></table></td></tr>"
                 "<tr><td><b>목표</b></td><td>v1에 들어온 PR을 릴리즈 전에 확인</td></tr>"
                 "<tr><td><b>검증 환경</b></td><td>iOS 시뮬레이터, Android 실기기</td></tr>"
                 "<tr><td><b>달성</b></td><td>시나리오 2개 실행</td></tr>"
                 "<tr><td><b>링크</b></td><td>PR 본문</td></tr></tbody></table>")


def qa():
    """An integration test (통합 테스트) task in the v1.0.102 form: its plan and verify fill the type's slots."""
    row = ["GA-1", "Pass", "Fail", "주문 완료", "회원", "결제하기", "이벤트가 한 번 나감", "값: 정상", "값: 빠짐"]
    return {
        "id": "v1", "title": "v1 QA", "type": "통합 테스트",
        "stages": {
            "plan": {"status": "done", "summary": "커밋 1개", "conclusion": ["대상은 커밋 1개예요."], "blocks": [
                {"slot": "targets", "type": "table", "rows": [["abc1234", "#1", "-", "GA 이벤트", "GA", "1"]]}]},
            "verify": {"status": "now", "summary": "FAIL", "conclusion": [QA_CONCLUSION], "blocks": [
                {"slot": "scenarios", "type": "table", "title": "GA", "sub": "GA 이벤트 개선", "rows": [row]},
                {"slot": "findings", "type": "table", "title": "Android", "rows": [["B1", "값이 빠짐", "결제하기", "[[GA-1]]", "결함<br>Android Fail"]]},
                {"slot": "scenarios", "type": "table", "title": "IL", "sub": "입력 자리수", "rows": [["IL-1"] + row[1:2] * 2 + row[3:]]},
                {"slot": "tally", "type": "text", "html": "iOS Pass 2"},
                {"slot": "verdicts", "type": "table", "rows": [["GA", "GA 이벤트", "1", "Pass 1/1", "Fail 1/1"]]},
                {"slot": "method", "type": "text", "html": "본 검증은 커밋 1개를 시나리오 2개로 나눴다."},
                {"slot": "appendix", "type": "table", "name": "부록 C. GA 확인", "title": "C-1. 할 일과 명령",
                 "columns": ["플랫폼", "할 일", "명령이나 위치"], "rows": [["iOS", "디버그 실행", "<code>xcrun simctl launch</code>"]]},
                {"slot": "findings", "type": "table", "title": "iOS", "rows": [["W1", "값이 늦음", "결제하기", "[[GA-1]]", "확인 필요"]]}]},
        },
    }


class TypeSlotTest(unittest.TestCase):
    def test_integration_test_fills_its_own_slots(self):
        self.assertEqual(schema.validate(qa()), [])

    def test_verify_conclusion_is_the_labelled_table(self):
        t = qa()
        t["stages"]["verify"]["conclusion"] = ["Fail 1건이에요 [[B1]]."]
        self.assertIn("conclusion-shape", kinds(t))

    def test_feature_slots_do_not_apply_to_it(self):
        t = qa()
        t["stages"]["verify"]["blocks"].append({"slot": "states", "type": "checklist", "items": []})
        self.assertIn("unknown-slot", kinds(t))

    def test_verdict_outside_the_list_fails(self):
        t = qa()
        t["stages"]["verify"]["blocks"][0]["rows"][0][1] = "OK"
        self.assertIn("verdict-value", kinds(t))

    def test_finding_kind_outside_the_list_fails(self):
        t = qa()
        t["stages"]["verify"]["blocks"][1]["rows"][0][4] = "버그"
        self.assertIn("verdict-value", kinds(t))

    def test_table_options_belong_to_the_slot(self):
        t = qa()
        t["stages"]["verify"]["blocks"][0]["widths"] = [1] * 9
        self.assertIn("slot-option", kinds(t))

    def test_repeated_slot_needs_its_group_title(self):
        t = qa()
        del t["stages"]["verify"]["blocks"][0]["title"]
        self.assertIn("no-title", kinds(t))

    def test_expand_draws_the_v1_0_102_order(self):
        blocks = schema.expand(qa())["stages"]["verify"]["blocks"]
        heads = [(b["type"], b.get("title")) for b in blocks]
        self.assertEqual(heads, [
            ("part", "결과"), ("text", "판정 집계"), ("table", "기능별 판정"),
            ("part", "문제"), ("table", "Android"), ("table", "iOS"),
            ("part", "시나리오 및 결과"), ("table", "GA"), ("table", "IL"),
            ("part", "테스트 방법론"), ("group", "부록 C. GA 확인"), ("table", "C-1. 할 일과 명령")])
        self.assertEqual(blocks[9]["sub"], "본 검증은 커밋 1개를 시나리오 2개로 나눴다.")
        self.assertEqual(blocks[7]["sub"], "GA 이벤트 개선")
        self.assertEqual(blocks[7]["minWidth"], 1700)
        self.assertTrue(blocks[4]["rowIds"])
        self.assertTrue(blocks[11]["minor"])

    def test_old_titles_map_to_the_type_slots(self):
        for title, kind, key in (("부록 A. 테스트 환경", "table", "env"), ("기능별 판정", "table", "verdicts"),
                                 ("결과", "part", "drop"), ("판정 집계", "text", "tally"), ("Android", "table", "findings"),
                                 ("부록 C. GA 확인", "text", "drop")):
            self.assertEqual(schema.infer("verify", {"type": kind, "title": title}, "통합 테스트"), key, title)
        self.assertEqual(schema.infer("verify", {"type": "table", "title": "GA", "columns": schema.QA_RESULT}, "통합 테스트"), "scenarios")
        self.assertEqual(schema.infer("verify", {"type": "part", "title": "테스트 방법론", "sub": "검증은 …"}, "통합 테스트"), "method")
        self.assertEqual(schema.infer("verify", {"type": "table", "title": "C-1. 할 일과 명령", "minor": True}, "통합 테스트"), "appendix")


if __name__ == "__main__":
    unittest.main()
