import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import regress  # noqa: E402


def which_from(*found):
    return lambda name: f"/bin/{name}" if name in found else None


class AgentCommandTest(unittest.TestCase):
    def test_claude_command_is_unchanged(self):
        self.assertEqual(regress.agent_command("claude", "claude", "/flow go", None),
                         ["claude", "-p", "/flow go", "--output-format", "json",
                          "--permission-mode", "bypassPermissions", "--no-session-persistence"])

    def test_model_goes_to_every_agent(self):
        for agent in regress.AGENTS:
            cmd = regress.agent_command(agent, agent, "/flow go", "some-model")
            self.assertIn("some-model", cmd, agent)
            self.assertEqual(cmd[cmd.index("some-model") - 1], "--model" if agent != "codex" else "-m", agent)

    def test_codex_runs_exec_without_approvals_and_mentions_the_skill(self):
        cmd = regress.agent_command("codex", "/bin/codex", "/flow gift-sort continue", None)
        self.assertEqual(cmd[:2], ["/bin/codex", "exec"])
        for flag in ("--json", "--dangerously-bypass-approvals-and-sandbox", "--ephemeral"):
            self.assertIn(flag, cmd)
        self.assertEqual(cmd[-1], "$flow gift-sort continue")

    def test_cursor_prints_json_and_forces_changes(self):
        cmd = regress.agent_command("cursor", "/bin/cursor-agent", "/flow go", None)
        self.assertEqual(cmd[0], "/bin/cursor-agent")
        for flag in ("-p", "--force"):
            self.assertIn(flag, cmd)
        self.assertEqual(cmd[cmd.index("--output-format") + 1], "json")
        self.assertEqual(cmd[-1], "/flow go")


class ReadAnswerTest(unittest.TestCase):
    def test_claude_list_output_gives_cost_and_result(self):
        out = json.dumps([{"type": "system"}, {"type": "result", "total_cost_usd": 0.42, "result": "done"}])
        self.assertEqual(regress.read_answer("claude", out), (0.42, "done"))

    def test_codex_takes_the_last_agent_message_and_no_cost(self):
        events = [{"type": "thread.started"},
                  {"type": "item.completed", "item": {"type": "agent_message", "text": "reading first"}},
                  {"type": "item.completed", "item": {"type": "command_execution", "command": "ls"}},
                  {"type": "item.completed", "item": {"type": "agent_message", "text": "stopped at approval"}},
                  {"type": "turn.completed", "usage": {"input_tokens": 10, "output_tokens": 5}}]
        out = "\n".join(json.dumps(e) for e in events) + "\nnot json\n"
        self.assertEqual(regress.read_answer("codex", out), (None, "stopped at approval"))

    def test_cursor_result_object_has_no_cost(self):
        out = json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "done"})
        self.assertEqual(regress.read_answer("cursor", out), (None, "done"))

    def test_broken_output_gives_empty_answer(self):
        for agent in regress.AGENTS:
            self.assertEqual(regress.read_answer(agent, ""), (None, ""), agent)


class CostTextTest(unittest.TestCase):
    def test_claude_shows_dollars(self):
        self.assertEqual(regress.cost_text("claude", 1.234), "$1.23")

    def test_agents_without_cost_say_unknown(self):
        for agent in ("codex", "cursor"):
            self.assertEqual(regress.cost_text(agent, None), "모름")


class PreflightTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def install(self, rel):
        d = self.home / rel / "flow"
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text("---\nname: flow\n---\n")

    def test_missing_tool_is_named_with_how_to_get_it(self):
        exe, problem = regress.preflight("codex", self.home, which_from())
        self.assertIsNone(exe)
        self.assertIn("codex", problem)

    def test_missing_skill_points_to_install(self):
        exe, problem = regress.preflight("codex", self.home, which_from("codex"))
        self.assertIsNone(exe)
        self.assertIn("install.sh --codex --global", problem)

    def test_codex_reads_its_global_install(self):
        self.install(".codex/skills")
        self.assertEqual(regress.preflight("codex", self.home, which_from("codex")), ("/bin/codex", None))

    def test_codex_does_not_read_claude_skills(self):
        self.install(".claude/skills")
        self.assertIsNone(regress.preflight("codex", self.home, which_from("codex"))[0])

    def test_cursor_falls_back_to_agent_binary_and_reads_claude_skills(self):
        self.install(".claude/skills")
        self.assertEqual(regress.preflight("cursor", self.home, which_from("agent")), ("/bin/agent", None))

    def test_claude_needs_its_skill(self):
        self.install(".claude/skills")
        self.assertEqual(regress.preflight("claude", self.home, which_from("claude")), ("/bin/claude", None))


if __name__ == "__main__":
    unittest.main()
