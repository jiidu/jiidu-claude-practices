import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "hooks" / "git_guard.py"


def create_repository(directory, branches):
    """Create a repository with the given branches, checked out on the first."""

    def git(*arguments):
        subprocess.run(["git", "-C", directory, *arguments], check=True, capture_output=True)

    git("init", "-b", branches[0])
    git(
        "-c", "user.name=Test", "-c", "user.email=test@example.com",
        "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-m", "Initial",
    )
    for branch in branches[1:]:
        git("branch", branch)


def decide(command, directory):
    call = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": directory}
    result = subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps(call), capture_output=True, text=True, check=True,
    )
    if not result.stdout:
        return None
    return json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"]


class GitGuardTest(unittest.TestCase):
    def assert_decisions(self, branches, expectations):
        with tempfile.TemporaryDirectory() as directory:
            create_repository(directory, branches)
            for command, expected in expectations.items():
                with self.subTest(branch=branches[0], command=command):
                    self.assertEqual(decide(command, directory), expected)

    def test_on_main(self):
        self.assert_decisions(["main", "dev"], {
            "git commit -m x": "deny",
            "git add . && git commit -m 'a; b'": "deny",
            "git add .\ngit commit -m x": "deny",
            "GIT_EDITOR=true git -c a.b=c commit": "deny",
            "git push": "deny",
            "git push -u origin HEAD": "deny",
            "git checkout dev && git commit -m x": None,
            "git switch -c fix && git commit -m x": None,
            "git status": None,
            "echo git commit": None,
        })

    def test_on_dev(self):
        self.assert_decisions(["dev", "main", "old"], {
            "git commit -m 'Never git push --force origin main'": None,
            "git commit -m \"$(cat <<'EOF'\nDon't push main\nEOF\n)\"": None,
            "git push": None,
            "git push -u origin dev": None,
            "git fetch && git merge origin/main && git push": None,
            "git push origin main": "deny",
            "git push origin dev:main": "deny",
            "git push --force origin main": "deny",
            "git push origin +main": "deny",
            "git push origin :main": "deny",
            "git push --all": "deny",
            "git checkout main && git commit -m x": "deny",
            "git push --force-with-lease": "ask",
            "git push -f origin dev": "ask",
            "git push origin --delete old": "ask",
            "git branch -D old": "ask",
            "git branch -a": None,
            "git branch -D old; git push origin main": "deny",
        })

    def test_discarding_uncommitted_work(self):
        with tempfile.TemporaryDirectory() as directory:
            create_repository(directory, ["dev", "main"])
            Path(directory, "notes.txt").touch()
            expectations = {
                "git reset --hard": "ask",
                "git reset --hard HEAD~1": "ask",
                "git reset HEAD notes.txt": None,
                "git reset --soft HEAD~1": None,
                "git clean -fd": "ask",
                "git clean -xdf": "ask",
                "git clean --force": "ask",
                "git clean -nfd": None,
                "git clean -n": None,
                "git checkout -- .": "ask",
                "git checkout .": "ask",
                "git checkout notes.txt": "ask",
                "git checkout HEAD -- notes.txt": "ask",
                "git checkout main notes.txt": "ask",
                "git checkout -f main": "ask",
                "git checkout main": None,
                "git checkout HEAD~0": None,
                "git checkout -b fix origin/main": None,
                "git checkout unknown": None,
                "git switch main": None,
                "git switch --discard-changes main": "ask",
                "git restore notes.txt": "ask",
                "git restore --staged notes.txt": None,
                "git restore -S -W notes.txt": "ask",
                "git stash": None,
                "git stash pop": None,
                "git stash drop": "ask",
                "git stash clear": "ask",
                "git commit -m 'Explain git reset --hard'": None,
            }
            for command, expected in expectations.items():
                with self.subTest(command=command):
                    self.assertEqual(decide(command, directory), expected)

    def test_repository_without_dev(self):
        self.assert_decisions(["main"], {
            "git commit -m x": None,
            "git push": None,
            "git push --force": "deny",
        })

    def test_follows_directory_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            create_repository(directory, ["main", "dev"])
            self.assertEqual(decide(f"cd {directory} && git commit", "/"), "deny")
            self.assertEqual(decide(f"git -C {directory} commit", "/"), "deny")

    def test_outside_repository(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertIsNone(decide("git commit -m x", directory))


if __name__ == "__main__":
    unittest.main()
