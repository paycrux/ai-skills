"""Tests for `ai-skills version`. Run: python3 scripts/test_ai_skills_version.py"""
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parent.parent / "bin" / "ai-skills"


def git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def commit_version(repo, version):
    (repo / "install.sh").write_text(f'#!/bin/bash\nVERSION="{version}"\n', encoding="utf-8")
    git(repo, "add", "install.sh")
    git(repo, "commit", "-q", "-m", version)


def run_version(installed, remote):
    """Install `installed`, then let origin/main move on to `remote`; return `ai-skills version` output."""
    home = Path(tempfile.mkdtemp())
    origin = home / "origin"
    origin.mkdir()
    git(origin, "init", "-q", "-b", "main")
    git(origin, "config", "user.email", "test@example.com")
    git(origin, "config", "user.name", "test")
    commit_version(origin, installed)
    clone = home / ".ai-skills" / "repo"
    git(home, "clone", "-q", str(origin), str(clone))
    commit_version(origin, remote)
    env = {**os.environ, "HOME": str(home)}
    out = subprocess.run(["bash", str(CLI), "version"], env=env, capture_output=True, text=True, check=True).stdout
    return re.sub(r"\x1b\[[0-9;]*m", "", out)


class VersionTest(unittest.TestCase):
    def test_an_older_install_is_told_to_update(self):
        out = run_version("0.13.17", "0.13.18")
        self.assertIn("업데이트 가능: v0.13.17 → v0.13.18", out)

    def test_an_install_above_the_remote_is_told_the_remote_went_back_and_to_reinstall(self):
        # #46 shipped 0.14.0 by mistake and #47 lowered main to 0.13.17. Anyone who updated in
        # between holds 0.14.0, which is above the remote; they must still reinstall the 0.13.x line.
        out = run_version("0.14.0", "0.13.18")
        self.assertIn("원격 버전이 v0.13.18로 낮아졌습니다", out)
        self.assertIn("'ai-skills update' 를 실행해 v0.13.18로 다시 설치하세요", out)
        self.assertNotIn("업데이트 가능", out)


if __name__ == "__main__":
    unittest.main()
