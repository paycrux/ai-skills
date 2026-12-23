import json
import re
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FLOW = Path(__file__).with_name("flow.py")


# Personal settings live under $FLOW_HOME; point it at an empty folder so this machine's own
# settings never leak into a test. A test that needs them sets HOME_DIR's contents itself.
HOME_DIR = tempfile.TemporaryDirectory()
os.environ["FLOW_HOME"] = HOME_DIR.name


def run(cwd, *args):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True)


def flow(cwd, *args):
    return run(cwd, sys.executable, str(FLOW), *args)


def finish(fx, ticked=True):
    """Add a 05 완료 stage, all ticked and done unless ticked=False."""
    flow(fx.root, "add", str(fx.task), "done")
    t = json.loads(fx.task.read_text())
    st = t["stages"]["done"]
    for b in st["blocks"]:
        for it in b.get("items", []):
            it["done"] = ticked
    st.update({"status": "done", "conclusion": ["리뷰 · 수정 뒤 테스트 · PR 없음"]})
    fx.task.write_text(json.dumps(t, ensure_ascii=False))
    flow(fx.root, "build", str(fx.docs))


class Fixture:
    """A throwaway git repo with one domain, one task on branch feat/x, and src/ files."""

    def __init__(self, root, kind="기능 수정"):
        self.root = Path(root)
        self.docs = self.root / "docs"
        self.task = self.docs / "d" / "tasks" / "t.json"
        run(self.root, "git", "init", "-q", "-b", "main")
        run(self.root, "git", "config", "user.email", "t@t")
        run(self.root, "git", "config", "user.name", "t")
        (self.root / "src").mkdir()
        for name in ("a.ts", "b.ts", "c.ts", "a.test.ts"):
            (self.root / "src" / name).write_text("export {}\n")
        self.docs.mkdir()
        flow(self.root, "domain", str(self.docs), "d", "--title", "Domain")
        self.commit("init")
        run(self.root, "git", "switch", "-q", "-c", "feat/x")
        flow(self.root, "task", str(self.docs / "d"), "t", "--title", "Task", "--type", kind, "--stages", "tasks")

    def commit(self, msg):
        run(self.root, "git", "add", "-A")
        run(self.root, "git", "commit", "-q", "-m", msg)
        return run(self.root, "git", "rev-parse", "--short", "HEAD").stdout.strip()

    def plan(self, status, items):
        t = json.loads(self.task.read_text())
        t["stages"]["tasks"] = {"status": status, "summary": "s", "conclusion": ["c [[P1]]"],
                                "blocks": [{"slot": "phase", "type": "checklist", "id": "P1", "title": "P1", "items": items,
                                            "tests": {"core": "핵심 동작이 지켜지는지", "items": ["정상 경로"]}}]}
        self.task.write_text(json.dumps(t, ensure_ascii=False))
        flow(self.root, "build", str(self.docs))

    def check(self):
        return flow(self.root, "check", str(self.docs))


def item(i, *files, extra=()):
    return {"id": i, "title": i, "done": False,
            "rows": [["의도", f"{i}가 이루는 목적"], ["파일", " ".join(f"<code>{f}</code>" for f in files)], *extra]}


class PlanDriftTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_in_progress_prints_drift_without_failing(self):
        self.fx.plan("now", [item("P1-1", "src/a.ts:12", "src/b.ts")])
        (self.fx.root / "src" / "a.ts").write_text("export const a = 1\n")
        (self.fx.root / "src" / "c.ts").write_text("export const c = 1\n")
        r = self.fx.check()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("계획에 없는 변경 파일 1개 — src/c.ts", r.stdout)
        self.assertIn("계획에 있는데 안 바뀐 파일 1개 — src/b.ts", r.stdout)

    def test_done_with_drift_fails(self):
        self.fx.plan("done", [item("P1-1", "src/a.ts")])
        (self.fx.root / "src" / "c.ts").write_text("export const c = 1\n")
        r = self.fx.check()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("src/c.ts", r.stdout)

    def test_matching_plan_is_silent(self):
        self.fx.plan("done", [item("P1-1", "src/a.ts")])
        (self.fx.root / "src" / "a.ts").write_text("export const a = 1\n")
        self.fx.commit("fix")
        r = self.fx.check()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("계획", r.stdout)

    def test_paths_outside_repo_are_ignored(self):
        self.fx.plan("now", [item("P1-1", "~/elsewhere/x.ts", "src/a.ts")])
        (self.fx.root / "src" / "a.ts").write_text("export const a = 1\n")
        r = self.fx.check()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("x.ts", r.stdout)


class ReproTestTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(self.tmp.name, "버그 수정")
        (self.fx.root / "src" / "a.test.ts").write_text("expect(a).toBe(1)\n")
        self.sha = self.fx.commit("repro")

    def tearDown(self):
        self.tmp.cleanup()

    def plan(self, status="now", sha=None):
        self.fx.plan(status, [item("P1-1", "src/a.ts", extra=(
            ["테스트", "<code>src/a.test.ts</code>"], ["실패 커밋", f"<code>{sha or self.sha}</code>"]))])

    def test_pruned_bug_fix_keeps_its_repro_rows(self):
        self.plan("done")
        (self.fx.root / "src" / "a.ts").write_text("export const a = 1\n")
        self.fx.commit("fix")
        finish(self.fx)
        self.assertEqual(flow(self.fx.root, "prune", str(self.fx.task)).returncode, 0)
        r = self.fx.check()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_untouched_test_passes(self):
        self.plan()
        (self.fx.root / "src" / "a.ts").write_text("export const a = 1\n")
        self.fx.commit("fix")
        r = self.fx.check()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_test_edited_after_failing_commit_fails(self):
        self.plan()
        (self.fx.root / "src" / "a.test.ts").write_text("expect(a).toBe(2)\n")
        r = self.fx.check()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("재현 테스트가 실패 커밋", r.stdout)
        self.fx.commit("edit test")
        self.assertEqual(self.fx.check().returncode, 1)

    def test_unknown_commit_fails(self):
        self.plan(sha="deadbee")
        r = self.fx.check()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("deadbee", r.stdout)

    def test_finished_bug_fix_without_repro_fails(self):
        self.fx.plan("done", [item("P1-1", "src/a.ts")])
        (self.fx.root / "src" / "a.ts").write_text("export const a = 1\n")
        self.fx.commit("fix")
        r = self.fx.check()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("재현 테스트(테스트 · 실패 커밋 행)도 verify 단계도 없어요", r.stdout)



class PruneTimingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(self.tmp.name)
        self.fx.plan("done", [item("P1-1", "src/a.ts")])
        (self.fx.root / "src" / "a.ts").write_text("export const a = 1\n")
        self.fx.commit("fix")

    def tearDown(self):
        self.tmp.cleanup()

    def current(self):
        return flow(self.fx.root, "current", str(self.fx.root)).stdout

    def test_implementation_only_is_not_finished(self):
        r = self.fx.check()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        p = flow(self.fx.root, "prune", str(self.fx.task))
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("05 완료 단계가 없어요", p.stderr)
        self.assertIn("구현만 끝남", self.current())
        self.assertIn("진행 중", (self.fx.docs / "d" / "index.html").read_text())

    def test_unticked_review_or_retest_blocks_prune(self):
        finish(self.fx, ticked=False)
        p = flow(self.fx.root, "prune", str(self.fx.task))
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("05 완료 체크리스트", p.stderr)
        self.assertNotIn("정리하지 않았어요", self.fx.check().stdout)

    def test_finished_task_without_pr_must_be_pruned(self):
        finish(self.fx)
        r = self.fx.check()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("끝난 작업인데 정리하지 않았어요", r.stdout)
        self.assertIn("끝났는데 정리 전", self.current())
        p = flow(self.fx.root, "prune", str(self.fx.task))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        r = self.fx.check()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("끝났는데", self.current())


class StubItemTest(unittest.TestCase):
    """An item built on an in-memory stub stays unfinished even when ticked: the page draws it 🟡 and the
    task cannot reach 05 완료 or be pruned until the stub row is removed."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(self.tmp.name)
        self.fx.plan("done", [item("P1-1", "src/a.ts", extra=[["stub", "2차 인증 API가 아직 없음"]]) | {"done": True},
                              item("P1-2", "src/b.ts") | {"done": True}])

    def tearDown(self):
        self.tmp.cleanup()

    def card(self, iid):
        page = (self.fx.docs / "d" / "t" / "03-tasks.html").read_text()
        start = page.index(f'<li id="{iid}"')
        return page[start:page.index("</li>", start)]

    def test_ticked_stub_item_is_drawn_yellow_not_done(self):
        stub, real = self.card("P1-1"), self.card("P1-2")
        self.assertIn("🟡", stub)
        self.assertIn("2차 인증 API가 아직 없음", stub)
        self.assertNotIn('class="done"', stub)
        self.assertIn('class="done"', real)
        self.assertNotIn("🟡", real)

    def test_stub_row_passes_the_row_label_check(self):
        self.assertNotIn("행 라벨 'stub'", self.fx.check().stdout)

    def test_stub_blocks_prune_and_shows_in_progress(self):
        finish(self.fx)
        p = flow(self.fx.root, "prune", str(self.fx.task))
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("stub 1건", p.stderr)
        r = self.fx.check()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("stub 1건", r.stdout)
        self.assertNotIn("정리하지 않았어요", r.stdout)
        out = flow(self.fx.root, "current", str(self.fx.root)).stdout
        self.assertIn("진행 중 (stub 1건)", out)
        self.assertNotIn("끝났는데 정리 전", out)

    def test_current_keeps_the_stage_hint_beside_the_stub_count(self):
        out = flow(self.fx.root, "current", str(self.fx.root)).stdout
        self.assertIn("진행 중 (stub 1건)", out)
        self.assertIn("구현만 끝남", out)

    def test_removing_the_stub_row_lets_the_task_finish(self):
        finish(self.fx)
        t = json.loads(self.fx.task.read_text())
        it = t["stages"]["tasks"]["blocks"][0]["items"][0]
        it["rows"] = [r for r in it["rows"] if r[0] != "stub"]
        self.fx.task.write_text(json.dumps(t, ensure_ascii=False))
        p = flow(self.fx.root, "prune", str(self.fx.task))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_feature_page_counts_stub_items(self):
        self.assertEqual(flow(self.fx.root, "feature", str(self.fx.docs), "gift", "--title", "선물", "--root", "main").returncode, 0)
        fd = self.fx.docs / "features" / "gift"
        f = json.loads((fd / "feature.json").read_text())
        f["rows"] = [{"id": "shop", "title": "기프트샵", "domain": "d", "task": "t", "approved": True}]
        (fd / "feature.json").write_text(json.dumps(f, ensure_ascii=False))
        flow(self.fx.root, "build", str(self.fx.docs))
        self.assertIn("진행 중 (stub 1건)", (fd / "index.html").read_text())


class RecommendedReasonTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(self.tmp.name)
        flow(self.fx.root, "add", str(self.fx.task), "grill")

    def tearDown(self):
        self.tmp.cleanup()

    def question(self, choice, by, user=False):
        t = json.loads(self.fx.task.read_text())
        answer = {"choice": choice, "why": ""}
        if user:
            answer["by"] = "user"
        q = {"id": "Q1", "title": "Q", "intent": "i", "recommended": "a",
             "options": [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}],
             "recommendation": "A를 추천해요. 화면을 떠나지 않아요.", "answer": answer}
        if not user:
            q.update({"decision": "A로 해요.", "appliedTo": "P1-1",
                      "reason": {"text": "화면을 떠나지 않게 하려고", "by": by}})
        t["stages"]["grill"] = {"rounds": [{"id": "R1", "questions": [q]}]}
        t["intent"] = [{"text": "x", "state": "guess", "basis": "PRD"}]
        self.fx.task.write_text(json.dumps(t, ensure_ascii=False))
        flow(self.fx.root, "build", str(self.fx.docs))

    def test_recommended_reason_on_recommended_choice_passes(self):
        self.question("a", "recommended")
        r = self.fx.check()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        page = (self.fx.docs / "d" / "t" / "02-grill.html").read_text()
        self.assertIn("추천대로 고름", page)

    def test_recommended_reason_on_other_choice_fails(self):
        self.question("b", "recommended")
        r = self.fx.check()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("추천과 다른 답인데", r.stdout)

    def test_changes_says_which_reason_to_write(self):
        self.question("a", None, user=True)
        self.assertIn("by: recommended", flow(self.fx.root, "changes", str(self.fx.docs)).stdout)
        self.question("b", None, user=True)
        self.assertIn("by: inferred", flow(self.fx.root, "changes", str(self.fx.docs)).stdout)


class LogGuardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(self.tmp.name)
        self.fx.plan("done", [dict(item("P1-1", "src/a.ts"), done=True)])
        (self.fx.root / "src" / "a.ts").write_text("export const a = 1\n")
        self.sha = self.fx.commit("fix")

    def tearDown(self):
        self.tmp.cleanup()

    def log(self, cwd, *args):
        return flow(cwd, "log", str(self.fx.docs), "-m", "follow-up", *args)

    def follow_ups(self):
        return json.loads(self.fx.task.read_text()).get("followUps", [])

    def assert_logged(self, r):
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual([u["sha"] for u in self.follow_ups()], [self.sha])

    def test_finished_task_from_repo_root_is_logged(self):
        finish(self.fx)
        self.assert_logged(self.log(self.fx.root, "--file", "src/a.ts"))

    def test_finished_task_from_subfolder_is_logged(self):
        finish(self.fx)
        self.assert_logged(self.log(self.fx.root / "src", "--file", "src/a.ts"))

    def test_finished_task_from_outside_the_repo_is_logged(self):
        finish(self.fx)
        with tempfile.TemporaryDirectory() as elsewhere:
            self.assert_logged(self.log(elsewhere, "--file", "src/a.ts"))

    def test_absolute_file_path_is_logged(self):
        finish(self.fx)
        self.assert_logged(self.log(self.fx.root, "--task", "t", "--file", str(self.fx.root / "src" / "a.ts")))

    def test_unfinished_task_is_refused(self):
        r = self.log(self.fx.root, "--file", "src/a.ts")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("아직 끝나지 않은 작업", r.stderr)
        self.assertEqual(self.follow_ups(), [])

    def test_missing_file_is_refused(self):
        finish(self.fx)
        r = self.log(self.fx.root, "--task", "t")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--file이 없어요", r.stderr)
        self.assertEqual(self.follow_ups(), [])

    def test_commit_that_did_not_touch_the_file_is_refused(self):
        finish(self.fx)
        (self.fx.root / "src" / "b.ts").write_text("export const b = 1\n")
        other = self.fx.commit("other")
        r = self.log(self.fx.root, "--file", "src/a.ts", "--sha", other)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("바꾸지 않았어요", r.stderr)
        self.assertEqual(self.follow_ups(), [])


class TaskBaseTest(unittest.TestCase):
    def test_base_limits_drift_to_the_tasks_own_commits(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            (fx.root / "src" / "a.ts").write_text("export const earlier = 1\n")
            base = fx.commit("an earlier task on this branch")
            fx.plan("done", [dict(item("P1-1", "src/b.ts"), done=True)])
            (fx.root / "src" / "b.ts").write_text("export const mine = 1\n")
            self.assertIn("src/a.ts", fx.check().stdout)
            t = json.loads(fx.task.read_text())
            t["base"] = base
            fx.task.write_text(json.dumps(t, ensure_ascii=False))
            flow(fx.root, "build", str(fx.docs))
            self.assertNotIn("src/a.ts", fx.check().stdout)


class SharedBranchTest(unittest.TestCase):
    def test_files_a_sibling_task_on_the_branch_planned_are_not_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            fx.plan("done", [dict(item("P1-1", "src/a.ts"), done=True)])
            flow(fx.root, "task", str(fx.docs / "d"), "u", "--title", "Second", "--type", "기능 수정", "--stages", "tasks")
            second = fx.docs / "d" / "tasks" / "u.json"
            t = json.loads(second.read_text())
            t["stages"]["tasks"] = {"status": "done", "summary": "s", "conclusion": ["c [[P1]]"], "blocks": [
                {"slot": "phase", "type": "checklist", "id": "P1", "title": "P1", "items": [dict(item("P1-1", "src/b.ts"), done=True)]}]}
            second.write_text(json.dumps(t, ensure_ascii=False))
            flow(fx.root, "build", str(fx.docs))
            for name in ("a.ts", "b.ts"):
                (fx.root / "src" / name).write_text("export const x = 1\n")
            fx.commit("both tasks")
            r = fx.check()
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertNotIn("계획에 없는", r.stdout)
            (fx.root / "src" / "c.ts").write_text("export const c = 1\n")
            self.assertIn("src/c.ts", fx.check().stdout)


class ConfigTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(self.tmp.name)
        self.fx.plan("now", [item("P1-1", "src/a.ts")])

    def tearDown(self):
        self.tmp.cleanup()

    def config(self, data, css=None):
        (self.fx.docs / "flow.config.json").write_text(json.dumps(data, ensure_ascii=False))
        if css is not None:
            (self.fx.docs / "flow.css").write_text(css)
        return flow(self.fx.root, "build", str(self.fx.docs))

    def test_style_is_inlined_and_hidden_page_is_not_written(self):
        flow(self.fx.root, "add", str(self.fx.task), "verify")
        self.config({"style": "flow.css", "hide": ["page:verify", "block:checklist"]}, ":root{--ink:#123456}")
        page = (self.fx.docs / "d" / "t" / "03-tasks.html").read_text()
        self.assertIn("--ink:#123456", page)
        self.assertNotIn('id="P1-1"', page)
        self.assertFalse((self.fx.docs / "d" / "t" / "04-verify.html").exists())
        self.assertNotIn("04-verify.html", (self.fx.docs / "d" / "t" / "index.html").read_text())
        r = self.fx.check()
        self.assertNotIn("flow.config.json", r.stdout)
        self.assertNotIn("HTML:", r.stdout)

    def test_bad_entries_fail_check(self):
        self.config({"style": "missing.css", "hide": ["field:why", "page:nope"], "theme": 1})
        r = self.fx.check()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        for word in ("missing.css", "field:why", "page:nope", "theme"):
            self.assertIn(word, r.stdout)


class FeatureTitleTest(unittest.TestCase):
    def test_sub_issue_titles_follow_the_teams_learned_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            self.assertEqual(flow(fx.root, "feature", str(fx.docs), "gift", "--title", "선물", "--root", "main").returncode, 0)
            fd = fx.docs / "features" / "gift"
            (fd / "issues" / "shop.md").write_text("# shop")

            def save(jira, title):
                f = json.loads((fd / "feature.json").read_text())
                f["jira"].update(jira)
                f["rows"] = [{"id": "shop", "story": "COMP-1", "title": title, "domain": "d",
                              "issueBody": "issues/shop.md", "approved": True}]
                (fd / "feature.json").write_text(json.dumps(f, ensure_ascii=False))
                return fx.check().stdout

            self.assertIn("jira.titlePrefix가 없어요", save({}, "기프트샵"))
            self.assertIn("팀 접두어 [FE]로 시작하지 않아요", save({"titlePrefix": "[FE]"}, "[프론트] 기프트샵"))
            out = save({"titlePrefix": "[FE]"}, "[FE] 기프트샵")
            self.assertNotIn("titlePrefix", out)
            self.assertNotIn("접두어", out)
            self.assertNotIn("접두어", save({"titlePrefix": ""}, "기프트샵"))


class CodeOwnedTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def owned(self, rows):
        (self.fx.docs / "d" / "screens.json").write_text(json.dumps({"screens": [], "codeOwned": rows}, ensure_ascii=False))
        flow(self.fx.root, "build", str(self.fx.docs))
        return self.fx.check()

    def test_declared_property_with_file_line_passes_and_is_listed(self):
        r = self.owned([{"what": "Card flip animation", "at": "src/a.ts:12-30", "why": "motion is not designed"}])
        self.assertNotIn("codeOwned", r.stdout)
        page = (self.fx.docs / "d" / "index.html").read_text()
        self.assertIn("Card flip animation", page)
        self.assertIn("src/a.ts:12-30", page)

    def test_missing_what_or_evidence_fails(self):
        r = self.owned([{"what": "Fade-in", "at": "src/a.ts"}, {"what": "Slide", "at": "src/a.ts:12-5"}, {"at": "src/b.ts:3"}])
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("codeOwned Fade-in", r.stdout)
        self.assertIn("codeOwned Slide", r.stdout)
        self.assertIn("codeOwned: what", r.stdout)


def set_personal(config=None, files=None):
    """Write $FLOW_HOME/config.json (plus files next to it); none clears it."""
    home = Path(os.environ["FLOW_HOME"])
    shutil.rmtree(home, ignore_errors=True)
    home.mkdir(parents=True)
    for name, text in (files or {}).items():
        (home / name).write_text(text)
    if config is not None:
        (home / "config.json").write_text(json.dumps(config, ensure_ascii=False))


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(self.tmp.name)
        set_personal()

    def tearDown(self):
        set_personal()
        self.tmp.cleanup()

    def team(self, wf):
        (self.fx.docs / "flow.config.json").write_text(json.dumps({"workflow": wf}, ensure_ascii=False))

    def test_release_stage_has_its_page_and_checklist(self):
        r = flow(self.fx.root, "add", str(self.fx.task), "release")
        self.assertEqual(r.returncode, 0, r.stderr)
        t = json.loads(self.fx.task.read_text())
        self.assertEqual([i["id"] for i in t["stages"]["release"]["blocks"][0]["items"]], ["L1", "L2", "L3"])
        flow(self.fx.root, "build", str(self.fx.docs))
        self.assertTrue((self.fx.docs / "d" / "t" / "06-release.html").exists())

    def test_every_core_stage_is_required_and_labels_only_rename(self):
        set_personal({"off": ["grill"], "labels": {"tasks": "작업 쪼개기"}})
        r = flow(self.fx.root, "workflow", str(self.fx.docs))
        self.assertEqual(r.returncode, 1)
        self.assertIn("off는 기본 단계는 모두 필수라서", r.stdout)
        flow(self.fx.root, "add", str(self.fx.task), "grill")
        flow(self.fx.root, "build", str(self.fx.docs))
        page = self.fx.docs / "d" / "t"
        self.assertTrue((page / "02-grill.html").exists())
        self.assertIn("작업 쪼개기", (page / "03-tasks.html").read_text())
        self.team({"required": ["grill"]})
        set_personal({"labels": {"tasks": "작업 쪼개기"}})
        r = flow(self.fx.root, "workflow", str(self.fx.docs))
        self.assertEqual(r.returncode, 1)
        self.assertIn("workflow.required는", r.stdout)
        self.team({"labels": {"verify": "QA"}})
        r = flow(self.fx.root, "workflow", str(self.fx.docs))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("코어 · 필수", r.stdout)

    def test_bad_team_and_personal_entries_fail(self):
        self.team({"required": ["nope"], "order": 1})
        set_personal({"off": ["zzz"], "labels": {"yyy": "x"}, "style": "missing.css", "theme": 1,
                      "custom": [{"key": "Bad Key"}]})
        r = flow(self.fx.root, "workflow", str(self.fx.docs))
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.fx.check().returncode, 1)
        for word in ("workflow.required", "order", "off는", "yyy", "missing.css", "theme", "Bad Key", "id가 있어야"):
            self.assertIn(word, r.stdout)

    def test_done_still_needs_its_record_to_finish(self):
        self.fx.plan("done", [dict(item("P1-1", "src/a.ts"), done=True)])
        r = flow(self.fx.root, "prune", str(self.fx.task))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("05 완료 단계가 없어요", r.stderr)
        finish(self.fx)
        self.assertEqual(flow(self.fx.root, "prune", str(self.fx.task)).returncode, 0)

    def test_personal_style_reaches_only_this_persons_pages(self):
        home = Path(os.environ["FLOW_HOME"])
        set_personal({"style": "my.css"})
        (home / "my.css").write_text(":root { --st-now: #2f6f5e }")
        flow(self.fx.root, "build", str(self.fx.docs))
        self.assertIn("--st-now: #2f6f5e", (self.fx.docs / "d" / "t" / "index.html").read_text())
        set_personal()
        flow(self.fx.root, "build", str(self.fx.docs))
        self.assertNotIn("--st-now: #2f6f5e", (self.fx.docs / "d" / "t" / "index.html").read_text())

    def test_own_stage_runs_its_check_and_teammates_see_a_plain_page(self):
        set_personal({"id": "mine", "custom": [{"key": "perf", "title": "성능 측정", "after": "verify",
                                               "instructions": "perf.md", "check": "test -f perf-ok"}]},
                     files={"perf.md": "# perf"})
        self.assertEqual(flow(self.fx.root, "add", str(self.fx.task), "mine:perf").returncode, 0)
        t = json.loads(self.fx.task.read_text())
        self.assertEqual(t["stages"]["mine:perf"]["title"], "성능 측정")
        del t["stages"]["mine:perf"]["title"]
        self.fx.task.write_text(json.dumps(t, ensure_ascii=False))
        self.assertIn("mine:perf: title이 없어요", self.fx.check().stdout)
        t["stages"]["mine:perf"].update({"title": "성능 측정", "status": "done", "conclusion": ["측정함"]})
        self.fx.task.write_text(json.dumps(t, ensure_ascii=False))
        flow(self.fx.root, "build", str(self.fx.docs))
        self.assertTrue((self.fx.docs / "d" / "t" / "x-mine-perf.html").exists())
        self.assertIn("성능 측정", (self.fx.docs / "d" / "t" / "index.html").read_text())
        self.assertIn("perf.md", flow(self.fx.root, "brief", str(self.fx.task), "--stage", "mine:perf").stdout)
        r = self.fx.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn("test -f perf-ok", r.stdout)
        (self.fx.root / "perf-ok").write_text("")
        self.assertNotIn("mine:perf", self.fx.check().stdout)
        set_personal()
        flow(self.fx.root, "build", str(self.fx.docs))
        self.assertNotIn("없는 단계", self.fx.check().stdout)
        teammate = (self.fx.docs / "d" / "t" / "x-mine-perf.html").read_text()
        self.assertIn("성능 측정", teammate)
        self.assertIn("측정함", teammate)
        self.assertIn("성능 측정", (self.fx.docs / "d" / "t" / "index.html").read_text())

    def test_attach_collects_more_data_on_a_core_stage(self):
        set_personal({"id": "mine", "attach": [{"stage": "verify", "title": "성능 측정", "instructions": "perf.md",
                                               "fields": ["score", "lcp"]}]}, files={"perf.md": "# perf"})
        flow(self.fx.root, "add", str(self.fx.task), "verify")
        self.assertIn("perf.md", flow(self.fx.root, "brief", str(self.fx.task), "--stage", "verify").stdout)
        self.assertIn("성능 측정", flow(self.fx.root, "workflow", str(self.fx.docs)).stdout)

        def verify(ext):
            t = json.loads(self.fx.task.read_text())
            t["stages"]["verify"].update({"status": "done", "conclusion": ["확인함"]})
            if ext is not None:
                t["stages"]["verify"]["ext"] = {"mine": ext}
            self.fx.task.write_text(json.dumps(t, ensure_ascii=False))
            flow(self.fx.root, "build", str(self.fx.docs))

        verify(None)
        self.assertIn("score, lcp", self.fx.check().stdout)
        verify({"score": 92, "inferred": ["score"], "unknown": {"lcp": "실기기 측정 불가"}})
        self.assertIn("ext.mine.title이 없어요", self.fx.check().stdout)
        verify({"title": "성능 측정", "score": 92, "inferred": ["score"], "unknown": {"lcp": "실기기 측정 불가"}})
        self.assertNotIn("이 없어요", self.fx.check().stdout)
        page = (self.fx.docs / "d" / "t" / "04-verify.html").read_text()
        self.assertIn("붙임 · 성능 측정", page)
        self.assertIn("실기기 측정 불가", page)
        self.assertIn("사람 확인 안 된 추정 1건 · 모르는 값 1건", flow(self.fx.root, "brief", str(self.fx.task)).stdout)
        set_personal()
        flow(self.fx.root, "build", str(self.fx.docs))
        teammate = (self.fx.docs / "d" / "t" / "04-verify.html").read_text()
        self.assertIn("붙임 · 성능 측정", teammate)
        self.assertIn("실기기 측정 불가", teammate)
        self.assertNotIn("이 없어요", self.fx.check().stdout)
        self.assertEqual(json.loads(self.fx.task.read_text())["stages"]["verify"]["ext"]["mine"]["score"], 92)

    def test_bad_attach_entries_fail(self):
        set_personal({"id": "mine", "attach": [{"stage": "nope"}, {"stage": "verify", "fields": ["unknown"], "extra": 1}]})
        r = flow(self.fx.root, "workflow", str(self.fx.docs))
        self.assertEqual(r.returncode, 1)
        for word in ("'nope'", "inferred · title · unknown", "extra", "instructions"):
            self.assertIn(word, r.stdout)

    def test_own_commands_run_on_request_or_after_build(self):
        set_personal({"commands": [
            {"name": "notes", "title": "옵시디언에 복사", "run": "echo synced > \"$FLOW_DOCS/../synced.txt\"", "on": "build"},
            {"name": "broken", "run": "exit 3", "on": "build"},
            {"name": "export-mine", "title": "내 형식으로 내보내기", "run": "echo \"task=$FLOW_TASK\""}]})
        r = flow(self.fx.root, "build", str(self.fx.docs))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.fx.root / "synced.txt").exists())
        self.assertIn("내 명령 broken (broken): 실패 (3)", r.stdout)
        self.assertNotIn("export-mine", r.stdout)
        r = flow(self.fx.root, "run", str(self.fx.docs), "export-mine", "--task", str(self.fx.task))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"task={self.fx.task.resolve()}", r.stdout)
        r = flow(self.fx.root, "run", str(self.fx.docs), "nope")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("notes, broken, export-mine", r.stderr)
        self.assertIn("옵시디언에 복사 · build 뒤마다", flow(self.fx.root, "workflow", str(self.fx.docs)).stdout)
        set_personal({"commands": [{"name": "x"}, {"name": "y", "run": "true", "on": "always"}]})
        r = flow(self.fx.root, "workflow", str(self.fx.docs))
        self.assertEqual(r.returncode, 1)
        self.assertIn("commands x: run", r.stdout)
        self.assertIn("commands y: on은", r.stdout)

    def test_share_copies_are_written_only_on_export(self):
        flow(self.fx.root, "add", str(self.fx.task), "grill")
        flow(self.fx.root, "build", str(self.fx.docs))
        share_dir = self.fx.docs / "d" / "t" / "share"
        self.assertFalse(share_dir.exists())
        self.assertIn("내보내기", (self.fx.docs / "d" / "t" / "index.html").read_text())
        r = flow(self.fx.root, "export", str(self.fx.task), "--to", "plan", "--format", "html")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((share_dir / "plan.html").exists())
        self.assertEqual(self.fx.check().returncode, 0, self.fx.check().stdout)

    def test_ext_is_kept_by_prune_and_its_ids_are_ignored(self):
        flow(self.fx.root, "add", str(self.fx.task), "grill")
        t = json.loads(self.fx.task.read_text())
        t["ext"] = {"mine": {"minutes": 30}}
        t["stages"]["tasks"] = {"status": "done", "summary": "s", "conclusion": ["c [[P1]]"], "blocks": [
            {"slot": "phase", "type": "checklist", "id": "P1", "title": "P1", "items": [
                {"id": "P1-1", "title": "a", "done": True, "rows": [["메모", "x"]], "ext": {"mine": {"id": "P1-1"}}}]}]}
        t["intent"] = [{"text": "i", "state": "confirmed", "basis": "b"}]
        t["stages"]["grill"] = {"rounds": [{"id": "R1", "title": "r", "questions": [
            {"id": "Q1", "title": "q", "intent": "i", "decision": "d", "reason": {"text": "r", "by": "user"},
             "appliedTo": "[[P1-1]]", "body": "x", "ext": {"mine": {"seen": True}}}]}]}
        self.fx.task.write_text(json.dumps(t, ensure_ascii=False))
        finish(self.fx)
        self.assertNotIn("겹쳐요", self.fx.check().stdout)
        self.assertEqual(flow(self.fx.root, "prune", str(self.fx.task)).returncode, 0)
        t = json.loads(self.fx.task.read_text())
        self.assertEqual(t["ext"], {"mine": {"minutes": 30}})
        self.assertEqual(t["stages"]["tasks"]["blocks"][0]["items"][0]["ext"], {"mine": {"id": "P1-1"}})
        self.assertEqual(t["stages"]["grill"]["rounds"][0]["questions"][0]["ext"], {"mine": {"seen": True}})
        self.assertNotIn("body", t["stages"]["grill"]["rounds"][0]["questions"][0])

    def test_unconfirmed_record_is_counted_shown_and_does_not_block(self):
        flow(self.fx.root, "add", str(self.fx.task), "grill")
        t = json.loads(self.fx.task.read_text())
        t["intent"] = [{"text": "i", "state": "guess", "basis": "대화"}]
        t["skipped"] = [{"stage": "tasks", "stop": "계획 승인", "why": "꺼짐"}]
        t["stages"]["grill"] = {"rounds": [{"id": "R1", "title": "r", "questions": [
            {"id": "Q1", "title": "q", "intent": "i", "recommended": "yes", "answer": {"choice": "yes"},
             "decision": "d", "reason": {"text": "대화에서 유추", "by": "inferred"}, "appliedTo": "[[P1-1]]"}]}]}
        t["stages"]["tasks"] = {"status": "done", "summary": "s", "conclusion": ["c [[P1]]"], "blocks": [
            {"slot": "phase", "type": "checklist", "id": "P1", "title": "P1", "items": [
                {"id": "P1-1", "title": "a", "done": True, "by": "inferred", "rows": [["파일", "<code>src/a.ts</code>"]]}]}]}
        self.fx.task.write_text(json.dumps(t, ensure_ascii=False))
        finish(self.fx)
        t = json.loads(self.fx.task.read_text())
        d5 = t["stages"]["done"]["blocks"][0]["items"][4]
        d5.update({"done": False, "unknown": "PR을 물을 수 없음 — 05 꺼짐"})
        self.fx.task.write_text(json.dumps(t, ensure_ascii=False))
        flow(self.fx.root, "build", str(self.fx.docs))
        brief = flow(self.fx.root, "brief", str(self.fx.task)).stdout
        self.assertIn("사람 확인 안 된 추정 2건 · 건너뛴 멈춤 1건 · 모르는 값 1건", brief)
        cover = (self.fx.docs / "d" / "t" / "index.html").read_text()
        self.assertIn("사람 확인 없이 남은 것", cover)
        self.assertIn("계획 승인", cover)
        r = self.fx.check()
        self.assertIn("모르는 값 1건", r.stdout)
        self.assertNotIn("skipped", r.stdout)
        self.assertEqual(flow(self.fx.root, "prune", str(self.fx.task)).returncode, 0)
        t = json.loads(self.fx.task.read_text())
        self.assertEqual(t["skipped"][0]["stop"], "계획 승인")

    def test_bad_record_entries_fail(self):
        t = json.loads(self.fx.task.read_text())
        t["skipped"] = [{"stage": "nope"}]
        t["stages"]["tasks"] = {"status": "now", "summary": "s", "conclusion": [], "blocks": [
            {"slot": "phase", "type": "checklist", "id": "P1", "title": "P1", "items": [{"id": "P1-1", "title": "a", "by": "ai", "unknown": " "}]}]}
        self.fx.task.write_text(json.dumps(t, ensure_ascii=False))
        flow(self.fx.root, "build", str(self.fx.docs))
        r = self.fx.check()
        self.assertEqual(r.returncode, 1)
        for word in ("skipped[0]", "by는", "unknown에는"):
            self.assertIn(word, r.stdout)


class LegacyMarkdownTest(unittest.TestCase):
    """A .md under docs/ outside a domain gets a rendered view page beside it; the source is untouched."""

    def test_md_gets_a_view_page_and_index_links_to_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            plans = fx.docs / "old" / "plans"
            plans.mkdir(parents=True)
            src = "# Tasks\n\n- [x] done\n\nsee [spec](../spec.md#a) and <!-- note --> </script>\n"
            (plans / "tasks.md").write_text(src)
            (fx.docs / "old" / "spec.md").write_text("# Spec\n")
            flow(fx.root, "build", str(fx.docs))

            view = plans / "tasks.md.html"
            self.assertTrue(view.exists())
            self.assertEqual((plans / "tasks.md").read_text(), src)
            index = (fx.docs / "index.html").read_text()
            self.assertIn('href="old/plans/tasks.md.html"', index)
            self.assertNotIn('href="old/plans/tasks.md"', index)
            html = view.read_text()
            self.assertIn('"../spec.md"', html)
            self.assertNotIn("<!-- note", html.split('id="md-data">')[1].split("</script>")[0])
            self.assertIn("*.md.html", (fx.docs / ".gitignore").read_text())
            self.assertEqual(fx.check().returncode, 0, fx.check().stdout)

            (plans / "tasks.md").unlink()
            flow(fx.root, "build", str(fx.docs))
            self.assertFalse(view.exists())


class DocsForTest(unittest.TestCase):
    """Finding the docs tree from a path must not leave the repo or die on an unreadable entry."""

    def setUp(self):
        sys.path.insert(0, str(FLOW.parent))
        import workflow
        self.workflow = workflow

    def test_walk_stops_at_the_repo_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            outer = Path(tmp)
            (outer / "stray").mkdir()
            (outer / "stray" / "domain.json").write_text("{}")
            repo = outer / "repo"
            (repo / "src").mkdir(parents=True)
            run(repo, "git", "init", "-q")
            self.assertIsNone(self.workflow.docs_for(repo / "src"))

    def test_unstatable_entry_is_skipped(self):
        # Stands in for macOS /.resolve, whose stat fails with EINVAL.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bad").mkdir()
            (root / "d").mkdir()
            (root / "d" / "domain.json").write_text("{}")
            real = Path.exists

            def exists(path, *a, **kw):
                if path.parent.name == "bad":
                    raise OSError(22, "Invalid argument", str(path))
                return real(path, *a, **kw)

            from unittest import mock
            with mock.patch.object(Path, "exists", exists):
                self.assertEqual(self.workflow.docs_for(root), root.resolve())

    def test_current_runs_in_a_repo_without_docs(self):
        with tempfile.TemporaryDirectory() as tmp:
            run(tmp, "git", "init", "-q")
            r = flow(tmp, "current")
            self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()


class TableRowLinkTest(unittest.TestCase):
    """A table block with rowIds makes each row's first cell an ID that [[...]] can point at."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def blocks(self, *blocks):
        t = json.loads(self.fx.task.read_text())
        t["stages"]["tasks"] = {"status": "now", "summary": "s", "conclusion": ["[[IL-1]] 확인"], "blocks": list(blocks)}
        self.fx.task.write_text(json.dumps(t, ensure_ascii=False))
        flow(self.fx.root, "build", str(self.fx.docs))

    def page(self):
        return "".join(p.read_text() for p in (self.fx.docs / "d").rglob("*.html"))

    def scenarios(self, *ids):
        return {"type": "table", "title": "시나리오", "rowIds": True, "columns": ["ID", "화면", "결과"],
                "rows": [[i, f"{i} 화면", "Pass"] for i in ids]}

    def test_reference_to_a_table_row_passes_check_and_links_to_the_row(self):
        self.blocks(self.scenarios("IL-1", "W2"), {"type": "text", "title": "문제", "html": "[[W2]] 참고"})
        out = self.fx.check()
        self.assertNotIn("가리키는 것이 없어요", out.stdout + out.stderr)
        html = self.page()
        self.assertIn('<tr id="IL-1">', html)
        self.assertRegex(html, r'<a class="ref" data-raw="W2" href="[^"]*#W2">W2</a>')

    def test_rows_stay_plain_without_row_ids(self):
        table = self.scenarios("IL-1")
        del table["rowIds"]
        self.blocks(table)
        self.assertIn("[[IL-1]]가 가리키는 것이 없어요", self.fx.check().stdout)
        self.assertNotIn('<tr id="IL-1">', self.page())

    def test_a_row_id_used_twice_is_reported(self):
        self.blocks(self.scenarios("IL-1", "IL-1"))
        self.assertIn("행 ID IL-1가 겹쳐요", self.fx.check().stdout)


class ItemHierarchyTest(unittest.TestCase):
    """A plan item reads title > intent > files and reuse: the intent (and decisions) sit right under the
    title, then the other rows in one fixed order."""

    def test_intent_and_decisions_come_before_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            fx.plan("now", [{"id": "P1-1", "title": "행 ID 등록", "done": False, "rows": [
                ["재사용", "C의 <code>row_id</code>"], ["결정", "[[R1-Q2]] 칸이 정함"], ["파일", "<code>model.py</code>"],
                ["의도", "다른 표에서 이 행을 바로 가리키게"]]}])
            html = (fx.docs / "d" / "t" / "03-tasks.html").read_text()
            item = html[html.index('id="P1-1"'):]
            order = [item.index(x) for x in ("행 ID 등록", "다른 표에서 이 행을", "칸이 정함", "<dt>파일</dt>", "<dt>재사용</dt>")]
            self.assertEqual(order, sorted(order))
            self.assertIn('class="why"', item)
            self.assertNotIn("<dt>의도</dt>", item)

    def test_question_page_keeps_its_label_column(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            t = json.loads(fx.task.read_text())
            t["stages"]["grill"] = {"rounds": [{"id": "R1", "questions": [
                {"id": "Q1", "title": "Q", "intent": "i", "recommended": "a",
                 "options": [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}]}]}]}
            fx.task.write_text(json.dumps(t, ensure_ascii=False))
            flow(fx.root, "build", str(fx.docs))
            self.assertIn('<main class="page grill"', (fx.docs / "d" / "t" / "02-grill.html").read_text())


class QuestionCardTest(unittest.TestCase):
    """A decided question reads: title, the reason it is asked as a plain line, the decisions as a list,
    the person's reason as 의도, then where it was applied."""

    def page(self, decision):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            t = json.loads(fx.task.read_text())
            t["stages"]["grill"] = {"rounds": [{"id": "R1", "questions": [
                {"id": "Q1", "title": "Q", "intent": "왜 묻는지 한 줄", "recommended": "a",
                 "options": [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}],
                 "answer": {"choice": "a", "why": ""}, "decision": decision, "appliedTo": "P1-1",
                 "reason": {"text": "화면을 떠나지 않게", "by": "recommended"}}]}]}
            fx.task.write_text(json.dumps(t, ensure_ascii=False))
            flow(fx.root, "build", str(fx.docs))
            html = (fx.docs / "d" / "t" / "02-grill.html").read_text().replace("\n", "")
            return html[html.index('id="R1-Q1"'):]

    def test_intent_line_sits_under_the_title_without_a_label(self):
        card = self.page(["A로 해요"])
        self.assertNotIn("왜 묻나요", card)
        self.assertRegex(card, r'</div><p class="q-why">왜 묻는지 한 줄</p>')

    def test_decisions_are_a_list_and_reason_is_intent(self):
        card = self.page(["A로 해요", "B는 안 해요"])
        self.assertIn('<div class="decision"><b>결정</b><ul class="decided"><li>A로 해요</li><li>B는 안 해요</li></ul>', card)
        self.assertIn('<div class="reason"><b>의도 · 추천대로 고름 · 추천 이유</b>화면을 떠나지 않게</div>', card)
        self.assertNotIn("고른 이유</b>", card)
        self.assertIn('<div class="applied">반영한 곳: P1-1</div></div>', card)

    def test_a_decision_written_as_sentences_is_listed_per_sentence(self):
        card = self.page("A로 해요. B는 안 해요.")
        self.assertIn('<ul class="decided"><li>A로 해요.</li><li>B는 안 해요.</li></ul>', card)


class QuestionUnderItsRowTest(unittest.TestCase):
    """On the question page each open question card sits right under the case row it points at — by the
    row's ask, its status chip, or a [[C…]] reference in its 케이스 context — inside the same table."""

    def page(self, blocks, questions, share=None):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            t = json.loads(fx.task.read_text())
            opts = [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}]
            t["stages"]["grill"] = {"blocks": blocks, "rounds": [{"id": "R1", "questions": [
                {"id": qid, "title": f"Question {qid}", "intent": "i", "recommended": "a", "options": opts, "to": "plan", **extra}
                for qid, extra in questions]}]}
            fx.task.write_text(json.dumps(t, ensure_ascii=False))
            flow(fx.root, "build", str(fx.docs))
            if share:
                flow(fx.root, "export", str(fx.task), "--to", "plan", "--format", share)
                return (fx.docs / "d" / "t" / "share" / f"plan.{share}").read_text()
            return (fx.docs / "d" / "t" / "02-grill.html").read_text().replace("\n", "")

    def order(self, html, *marks):
        at = 0
        for m in marks:
            found = html.find(m, at)
            self.assertNotEqual(found, -1, f"{m} missing after the marks before it in {marks}")
            at = found + len(m)

    def test_each_card_follows_its_row(self):
        cols = ["Decide", "Now", "Status"]
        html = self.page([{"slot": "cases", "type": "cases", "id": "C1", "title": "List", "columns": cols, "rows": [
            {"id": "C1-1", "ask": "R1-Q1", "cells": ["first", "x"], "status": [{"q": "R1-Q1"}]},
            {"id": "C1-2", "cells": ["second", "x"], "status": [{"q": "R1-Q2"}]},
            {"id": "C1-3", "cells": ["third", "x"], "status": [{"q": "R1-Q5"}]},
            {"id": "C1-4", "cells": ["fourth", "x"], "status": [{"label": "-"}]}]}],
            [("Q1", {}), ("Q2", {}), ("Q3", {"context": [["케이스", "[[C1-2]]"]]}),
             ("Q4", {"context": [["케이스", "[[C1]]"]]}),
             ("Q5", {"answer": {"choice": "a"}, "decision": "Go with A"})])
        block = html[html.index('<table class="cases"'):html.index('id="R1-Q4"')]
        self.order(block, 'id="C1-1"', "</table>", 'id="R1-Q1"', 'id="C1-2"', "</table>", 'id="R1-Q2"', 'id="R1-Q3"',
                   'id="C1-3"', 'id="C1-4"', "</table>")
        # The table breaks after each row that has cards; every piece repeats the column header.
        self.assertEqual(block.count('<table class="cases"'), 3)
        self.assertEqual(block.count("<thead>"), 3)
        self.assertIn('data-row-for="R1-Q1"', block)
        self.assertIn('data-preview-for="R1-Q1"', block)
        self.order(html, 'id="R1-Q4"', "지난 질문", 'id="R1-Q5"')

    def test_one_row_blocks_each_carry_their_own_card(self):
        def block(bid, rid, tag, title=""):
            return {"slot": "cases", "type": "cases", "id": bid, "title": title, "columns": ["Decide", "Status"],
                    "rows": [{"id": rid, "ask": tag, "cells": [rid], "status": [{"q": tag}]}]}
        html = self.page([block("C1", "C1-1", "R1-Q1", "List"), block("C1b", "C1-2", "R1-Q2")], [("Q1", {}), ("Q2", {})])
        self.order(html, 'id="C1-1"', "</table>", 'id="R1-Q1"', 'id="C1-2"', "</table>", 'id="R1-Q2"')

    def test_plan_share_copy_keeps_each_card_under_its_row(self):
        blocks = [{"slot": "cases", "type": "cases", "id": "C1", "title": "List", "columns": ["Decide", "Status"], "rows": [
            {"id": "C1-1", "ask": "R1-Q1", "cells": ["first"], "status": [{"q": "R1-Q1"}]},
            {"id": "C1-2", "ask": "R1-Q2", "cells": ["second"], "status": [{"q": "R1-Q2"}]}]}]
        questions = [("Q1", {}), ("Q2", {})]
        html = self.page(blocks, questions, share="html")
        self.order(html, 'id="C1-1"', "</table>", "Question Q1", 'id="C1-2"', "</table>", "Question Q2")
        md = self.page(blocks, questions, share="md")
        self.order(md, "| first |", "Question Q1", "| second |", "Question Q2")


class DonePageTest(unittest.TestCase):
    """The done page is the PR: its sections and the implemented screens as images. The D checklist and
    attachments fold into one closed section at the bottom."""

    def test_done_page_mirrors_the_pr(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            t = json.loads(fx.task.read_text())
            img = "https://github.com/user-attachments/assets/0f1e2d3c"
            t["stages"]["done"] = {"status": "done", "summary": "PR #1", "conclusion": ["PR #1을 열었어요."], "blocks": [
                {"slot": "pr", "type": "checklist", "items": [{"id": "D1", "title": "SOT 근거", "done": True}]},
                {"slot": "screens", "type": "table", "rows": [["맨 위 캔버스", "-", img]]},
                {"slot": "notes", "type": "text", "html": "<ul><li>새 세션 id는 돌려받지 못해요</li></ul>"},
                {"slot": "changes", "type": "text", "title": "시아 버튼", "html": "<ul><li>귀퉁이에 붙어요</li></ul>"}],
                "ext": {"me": {"title": "옵시디언 기록", "unknown": {"vault": "개인 저장소"}}}}
            fx.task.write_text(json.dumps(t, ensure_ascii=False))
            flow(fx.root, "build", str(fx.docs))
            self.assertNotIn("slot", fx.check().stdout)
            html = (fx.docs / "d" / "t" / "05-done.html").read_text().replace("\n", "")
            order = [html.index(x) for x in ('<h2 class="part">구현사항</h2>', "<h2>시아 버튼</h2>", "<h2>특이사항</h2>",
                                             "<h2>구현 화면</h2>", '<details class="gate">', "SOT 근거")]
            self.assertEqual(order, sorted(order))
            self.assertIn(f'<img src="{img}"', html)
            self.assertNotIn("옵시디언 기록", html)
            self.assertEqual(html.count("완료 점검"), 1)


class PhaseFlowTest(unittest.TestCase):
    """A Phase reads 테스트 → 구현 → 검증: the core test and its test list first, then the items, then P<n>-V."""

    def test_phase_reads_tests_then_build_then_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            fx.plan("now", [item("P1-1", "src/a.ts"), {"id": "P1-V", "title": "검증: 테스트 통과", "done": False, "rows": []}])
            html = (fx.docs / "d" / "t" / "03-tasks.html").read_text().replace("\n", "")
            order = [html.index(x) for x in ('<h3 class="flow-step">테스트</h3>', "핵심 동작이 지켜지는지", "<li>정상 경로</li>",
                                             '<h3 class="flow-step">구현</h3>', 'id="P1-1"', '<h3 class="flow-step">검증</h3>', 'id="P1-V"')]
            self.assertEqual(order, sorted(order))

    def test_live_phase_without_tests_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            fx.plan("now", [item("P1-1", "src/a.ts")])
            t = json.loads(fx.task.read_text())
            del t["stages"]["tasks"]["blocks"][0]["tests"]
            fx.task.write_text(json.dumps(t, ensure_ascii=False))
            flow(fx.root, "build", str(fx.docs))
            self.assertIn("핵심 테스트", fx.check().stdout)


class PlanPageTest(unittest.TestCase):
    def test_design_is_links_and_images(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            t = json.loads(fx.task.read_text())
            t["stages"]["plan"] = {"status": "done", "summary": "s", "conclusion": ["c"], "blocks": [
                {"slot": "design", "type": "table", "rows": [["맨 위 캔버스", "[Figma](https://www.figma.com/design/abc)", "images/top.png"]]}]}
            fx.task.write_text(json.dumps(t, ensure_ascii=False))
            flow(fx.root, "build", str(fx.docs))
            self.assertNotIn("slot", fx.check().stdout)
            html = (fx.docs / "d" / "t" / "01-plan.html").read_text()
            self.assertIn('href="https://www.figma.com/design/abc"', html)
            self.assertIn('<img src="images/top.png"', html)

    def test_screen_map_on_a_task_page_has_no_api_line(self):
        import types
        import render
        ctx = types.SimpleNamespace(rich=lambda x: x, site=types.SimpleNamespace(domains={"d": {"info": {}, "tasks": {}, "screens": {"api": "API-LINE", "base": "abc", "screens": []}, "dir": Path(".")}}))
        self.assertNotIn("API-LINE", render.sot_map(ctx, "d", {"S1"}, show_meta=False))

    def test_task_screen_part_shows_only_the_map(self):
        import types
        from unittest import mock
        import render
        ctx = types.SimpleNamespace(domain="d", href=lambda p: p, site=types.SimpleNamespace(domain_page=lambda d: "d/index.html"))
        with mock.patch.object(render, "task_sot_ids", return_value={"S1"}), mock.patch.object(render, "sot_map", return_value="<MAP>") as m:
            self.assertEqual(render.screen_refs(ctx, {}), "<MAP>")
        self.assertEqual(m.call_args.kwargs.get("show_meta"), False)


class TaskSearchTest(unittest.TestCase):
    """Search on a task page covers that task's pages 1–6 only, questions included, and opens with Ctrl/⌘+F."""

    def test_index_scopes_entries_to_their_task_and_holds_questions(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            t = json.loads(fx.task.read_text())
            t["stages"]["grill"] = {"rounds": [{"id": "R1", "questions": [
                {"id": "Q1", "title": "버튼 자리", "intent": "왜", "recommended": "a",
                 "options": [{"value": "a", "label": "A"}], "decision": ["귀퉁이에 붙여요"]}]}]}
            fx.task.write_text(json.dumps(t, ensure_ascii=False))
            flow(fx.root, "build", str(fx.docs))
            data = json.loads((fx.docs / "flow-search.js").read_text().split("= ", 1)[1].rstrip(";\n"))
            q = [e for e in data if e["k"] == "질문"]
            self.assertTrue(q and q[0]["s"] == "d/t" and "귀퉁이에 붙여요" in q[0]["x"])
            self.assertIn('data-task="d/t"', (fx.docs / "d" / "t" / "02-grill.html").read_text())

    def test_page_script_scopes_and_takes_ctrl_f(self):
        js = (Path(__file__).resolve().parent.parent / "assets" / "page.js").read_text()
        self.assertIn('e.key === "f"', js)
        self.assertIn("dataset.task", js)
        self.assertIn("e.s === SCOPE", js)


class PartBlockTest(unittest.TestCase):
    """The group heading over several tables comes from the slot, so every document of a kind has the same
    groups; a part block written by hand in a core stage is refused."""

    def test_slot_draws_its_group_heading_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            t = json.loads(fx.task.read_text())
            t["type"] = "통합 테스트"
            row = ["GA-1", "Pass", "Pass", "주문 완료", "회원", "결제하기", "이벤트가 한 번 나감", "값: 정상", "값: 정상"]
            t["stages"]["verify"] = {"status": "now", "summary": "s", "conclusion": ["c"], "blocks": [
                {"slot": "scenarios", "type": "table", "title": "GA", "rows": [row]},
                {"slot": "scenarios", "type": "table", "title": "IL", "rows": [["IL-1"] + row[1:]]}]}
            fx.task.write_text(json.dumps(t, ensure_ascii=False))
            flow(fx.root, "build", str(fx.docs))
            html = "".join(p.read_text() for p in (fx.docs / "d").rglob("04-*.html"))
            self.assertEqual(html.count('<h2 class="part">시나리오 및 결과</h2>'), 1)
            self.assertIn('<span class="k done">Pass</span>', html)
            self.assertIn('class="tbl-scroll"', html)
            self.assertNotIn("slot", fx.check().stdout)

    def test_appendix_tables_sit_under_their_group_heading(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            t = json.loads(fx.task.read_text())
            t["type"] = "통합 테스트"
            t["stages"]["verify"] = {"status": "now", "summary": "s", "conclusion": ["c"], "blocks": [
                {"slot": "method", "type": "text", "html": "본 검증은 시나리오를 나눴다."},
                {"slot": "appendix", "type": "table", "name": "부록 C. GA 확인", "title": "C-1. 할 일과 명령",
                 "columns": ["플랫폼", "할 일"], "rows": [["iOS", "디버그 실행"]]}]}
            fx.task.write_text(json.dumps(t, ensure_ascii=False))
            flow(fx.root, "build", str(fx.docs))
            html = (fx.docs / "d" / "t" / "04-verify.html").read_text()
            self.assertRegex(html, r'<h2 class="part">테스트 방법론<small>본 검증은 시나리오를 나눴다.</small></h2>\s*'
                                   r'<h2>부록 C. GA 확인</h2>\s*<h3 class="minor">C-1. 할 일과 명령</h3>')

    def test_hand_written_part_in_a_core_stage_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            t = json.loads(fx.task.read_text())
            t["stages"]["tasks"]["blocks"].insert(0, {"type": "part", "title": "부록"})
            fx.task.write_text(json.dumps(t, ensure_ascii=False))
            self.assertIn("'부록': slot이 없어요", fx.check().stdout)


class AttachSkipTypesTest(unittest.TestCase):
    """An attachment with skipTypes is not asked for, checked or shown on tasks of those types."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(self.tmp.name)
        self.fx.plan("done", [dict(item("P1-1", "src/a.ts"), done=True)])
        home = Path(os.environ["FLOW_HOME"])
        (home / "attach").mkdir(exist_ok=True)
        (home / "attach" / "map.md").write_text("draw the map\n")

    def tearDown(self):
        for name in ("config.json", "attach/map.md"):
            (Path(os.environ["FLOW_HOME"]) / name).unlink(missing_ok=True)
        self.tmp.cleanup()

    def config(self, skip):
        (Path(os.environ["FLOW_HOME"]) / "config.json").write_text(json.dumps({"id": "me", "attach": [
            {"stage": "tasks", "title": "여정 그림", "instructions": "attach/map.md", "fields": ["journeys"], "skipTypes": skip}]},
            ensure_ascii=False))
        flow(self.fx.root, "build", str(self.fx.docs))

    def test_attachment_applies_to_other_types(self):
        self.config(["통합 테스트"])
        self.assertIn("붙인 값(여정 그림)이 없어요", self.fx.check().stdout)

    def test_skipped_type_is_not_checked_or_shown(self):
        self.config(["기능 수정"])
        self.assertNotIn("여정 그림", self.fx.check().stdout)
        page = (self.fx.docs / "d" / "t" / "03-tasks.html").read_text()
        self.assertNotIn("여정 그림", page)


class TableHeadingTest(unittest.TestCase):
    """A table block's title carries its sub line, and a rowIds row's first cell links to the row itself."""

    def test_sub_line_and_row_anchor(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            t = json.loads(fx.task.read_text())
            t["stages"]["tasks"] = {"status": "now", "summary": "s", "conclusion": ["c"], "blocks": [
                {"type": "table", "title": "IL", "sub": "입력 필드 자리수 제한", "rowIds": True,
                 "columns": ["ID", "화면"], "rows": [["IL-1", "회원가입"]]}]}
            fx.task.write_text(json.dumps(t, ensure_ascii=False))
            flow(fx.root, "build", str(fx.docs))
            html = (fx.docs / "d" / "t" / "03-tasks.html").read_text()
            self.assertIn("<h2>IL<small>입력 필드 자리수 제한</small></h2>", html)
            self.assertIn('<td><a class="rowid" href="#IL-1"><b>IL-1</b></a></td>', html)


class BackrefTest(unittest.TestCase):
    """A rowIds row lists, under its ID, every row or item in the task that points at it."""

    def test_row_lists_what_points_at_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            t = json.loads(fx.task.read_text())
            t["stages"]["tasks"] = {"status": "now", "summary": "s", "conclusion": ["c"], "blocks": [
                {"type": "table", "title": "문제", "rowIds": True, "columns": ["ID", "문제"], "rows": [["W2", "중복 호출"]]},
                {"type": "table", "title": "IL", "rowIds": True, "columns": ["ID", "결과"],
                 "rows": [["IL-1", "문제 [[W2]]"], ["IL-2", "[[W2]]과 같음"], ["IL-3", "없음"]]},
                {"type": "checklist", "title": "순서", "items": [{"id": "O1", "title": "[[W2]] 확인", "done": True}]}]}
            fx.task.write_text(json.dumps(t, ensure_ascii=False))
            flow(fx.root, "build", str(fx.docs))
            html = (fx.docs / "d" / "t" / "03-tasks.html").read_text()
            row = re.search(r'<tr id="W2">(.*?)</tr>', html, re.S).group(1)
            self.assertIn('class="backrefs"', row)
            self.assertIn('data-raw="IL-1"', row)
            self.assertIn('data-raw="IL-2"', row)
            self.assertNotIn('data-raw="IL-3"', row)
            self.assertNotIn('data-raw="O1"', row)
            self.assertNotIn('class="backrefs"', re.search(r'<tr id="IL-3">(.*?)</tr>', html, re.S).group(1))


class TableWidthsTest(unittest.TestCase):
    def test_widths_render_fixed_columns(self):
        from render import open_table
        html = open_table({"columns": ["ID", "문제"], "widths": [1, 3]})
        self.assertIn('class="tbl cols cw-25-75"', html)
        self.assertIn("col:nth-child(1){width:25%}", html)
        self.assertIn("<colgroup><col><col></colgroup>", html)

    def test_a_column_thinner_than_one_reference_gets_a_floor(self):
        from render import open_table
        html = open_table({"columns": ["ID", "문제", "시나리오"], "widths": [5, 90, 5]})
        self.assertIn("col:nth-child(1){width:88px}", html)
        self.assertIn("col:nth-child(2){width:90%}", html)
        self.assertIn("col:nth-child(3){width:88px}", html)

    def test_bad_widths_fall_back(self):
        from render import open_table
        self.assertEqual(open_table({"columns": ["ID", "문제"], "widths": [1]}), '<table class="tbl">')
        self.assertEqual(open_table({"columns": ["ID"], "widths": [0]}), '<table class="tbl">')

    def test_min_width_wraps_in_a_scroller(self):
        from render import open_table, close_table
        b = {"columns": ["ID", "문제"], "widths": [1, 3], "minWidth": 1600}
        self.assertIn('<div class="tbl-scroll"><table class="tbl cols cw-25-75-m1600">', open_table(b))
        self.assertIn("{min-width:1600px}", open_table(b))
        self.assertEqual(close_table(b), "</table></div>")


class TableGroupsTest(unittest.TestCase):
    B = {"type": "table", "rowIds": True, "columns": ["ID", "iOS", "Android", "화면", "iOS", "Android"],
         "groups": [{"title": "결과", "from": 1, "span": 2}, {"title": "플랫폼", "from": 4, "span": 2}],
         "rows": [["GA-1", "Pass", "Fail", "메뉴 목록", "담김", "안 담김"]]}

    def test_two_header_rows(self):
        from render import table_head
        head = table_head(self.B)
        self.assertIn('<th rowspan="2">ID</th><th colspan="2" class="grp">결과</th>', head)
        self.assertIn('<tr class="sub"><th>iOS</th><th>Android</th><th>iOS</th><th>Android</th></tr>', head)

    def test_preview_names_grouped_columns(self):
        from model import table_rows
        (rid, node), = table_rows(self.B)
        self.assertEqual(node["title"], "메뉴 목록")
        self.assertIn(["결과 iOS", "Pass"], node["rows"])
        self.assertIn(["플랫폼 Android", "안 담김"], node["rows"])

    def test_overlapping_groups_are_ignored(self):
        from model import column_groups
        bad = dict(self.B, groups=[{"title": "a", "from": 1, "span": 2}, {"title": "b", "from": 2, "span": 2}])
        self.assertEqual(column_groups(bad), [])


class SearchIndexTest(unittest.TestCase):
    def test_rows_and_badges_are_indexed(self):
        from render import search_badges, search_text
        self.assertEqual(search_text("A<br>B [[W2]] <code>x</code>"), "A B W2 x")
        self.assertEqual(search_badges('<span class="k done">Pass 3/13</span> <span class="k out">확인 필요</span>'), ["Pass", "확인 필요"])
        self.assertEqual(search_badges(["GA-1", '<span class="k v-fail">Fail</span>']), ["Fail"])
        self.assertEqual(search_text([["시나리오", "[[BS-2]]"]]), "시나리오 BS-2")


class FileLinkTest(unittest.TestCase):
    def test_markdown_links_open_files(self):
        from render import md_links, safe_html
        out = md_links(safe_html("영상 [a.mp4](file:///tmp/a.mp4) [[W2]] [x](javascript:alert(1))"))
        self.assertIn('<a class="file" href="file:///tmp/a.mp4" target="_blank" rel="noopener">a.mp4</a>', out)
        self.assertIn("[[W2]]", out)
        self.assertNotIn('href="javascript', out)


class SubLineTest(unittest.TestCase):
    """A block's sub line is a text field: it takes the same inline HTML as the body, not raw tags."""

    def test_heading_sub_keeps_safe_tags(self):
        from render import heading
        out = heading({"title": "Targets", "sub": "<code>git log a..b</code> (checked) <script>x</script>"})
        self.assertIn("<code>git log a..b</code>", out)
        self.assertNotIn("&lt;code&gt;", out)
        self.assertIn("&lt;script&gt;", out)

    def test_part_sub_keeps_safe_tags(self):
        from unittest import mock
        import render
        ctx = mock.Mock()
        ctx.site.hidden.return_value = False
        out = render.blocks(ctx, {"blocks": [{"type": "part", "title": "Verify", "sub": "<code>yarn test</code>"}]})
        self.assertIn("<code>yarn test</code>", out)


class InlineLayoutTest(unittest.TestCase):
    """A text block may hold a figure, a captioned table and a grid: they are drawn, never printed as raw tags."""

    def ctx(self):
        from types import SimpleNamespace
        from render import Ctx
        return Ctx(SimpleNamespace(domains={}), "gift/T-1/01-plan.html", "gift", "T-1")

    def test_layout_tags_are_drawn_without_their_attributes(self):
        from render import safe_html
        out = safe_html('<table><caption>결과</caption></table><div class="grid" onclick="x()"><span><code>/a</code></span></div>'
                        '<h3>제목</h3><small class="note">참고</small><span class="k ok">통과</span>')
        self.assertEqual(out, '<table><caption>결과</caption></table><div><span><code>/a</code></span></div>'
                              '<h3>제목</h3><small>참고</small><span class="k ok">통과</span>')

    def test_a_tag_named_inside_code_stays_text(self):
        from render import safe_html
        self.assertEqual(safe_html("<code><div></code>"), "<code>&lt;div&gt;</code>")
        self.assertIn("&lt;img", self.ctx().rich('<code><img src="images/a.png"></code>'))

    def test_figure_image_is_drawn_from_page_or_domain_path(self):
        for src in ("../images/a.png", "images/a.png"):
            out = self.ctx().rich(f'<figure>\n<img src="{src}" alt="앱 화면" style="max-height:520px">\n<figcaption>왼쪽</figcaption></figure>')
            self.assertIn('<img src="../images/a.png" alt="앱 화면" loading="lazy">', out)
            self.assertIn("<figcaption>왼쪽</figcaption></figure>", out)
            self.assertNotIn("style", out)
            self.assertNotIn("&lt;", out)

    def test_unsafe_image_stays_text(self):
        for src in ("javascript:alert(1)", "data:image/svg+xml,x", "../../../secret.png"):
            self.assertNotIn("<img", self.ctx().rich(f'<img src="{src}" onerror="alert(1)">'))
        self.assertNotIn("onerror", self.ctx().rich('<img src="images/a.png" onerror="alert(1)">'))

    def test_alt_text_cannot_leave_its_attribute(self):
        from render import copy_marks
        out = copy_marks(self.ctx().rich('<img src="images/a.png" alt="[x](https://e.com) [[W2]] “문구”">'))
        self.assertEqual(out.count("<a "), 1)
        self.assertNotIn("<span", out)

    def test_export_puts_the_image_inside_the_file(self):
        from types import SimpleNamespace
        from share import ShareCtx
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "gift/images").mkdir(parents=True)
            (Path(tmp) / "gift/images/a.png").write_bytes(b"png")
            ctx = ShareCtx(SimpleNamespace(domains={}, docs=Path(tmp)), "gift", "T-1", {})
            self.assertIn('<img src="data:image/png;base64,', ctx.rich('<img src="../images/a.png" alt="a">'))


class OldPythonTest(unittest.TestCase):
    """macOS ships Python 3.9: a quote reused inside a nested f-string (3.12+ only) breaks every command."""

    def test_no_nested_fstring_reuses_its_quote(self):
        import io
        import tokenize
        start = getattr(tokenize, "FSTRING_START", None)
        if start is None:
            self.skipTest("this Python cannot even parse the 3.12 form, so importing render already proves it")
        quote = lambda t: t.lstrip("rRbBfFuU")[0]
        for f in sorted(Path(__file__).parent.glob("*.py")):
            stack = []
            for tok in tokenize.generate_tokens(io.StringIO(f.read_text()).readline):
                if tok.type in (start, tokenize.STRING) and stack:
                    self.assertNotEqual(quote(tok.string), stack[-1], f"{f.name}:{tok.start[0]}")
                if tok.type == start:
                    stack.append(quote(tok.string))
                elif tok.type == tokenize.FSTRING_END:
                    stack.pop()
