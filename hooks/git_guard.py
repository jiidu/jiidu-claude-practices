#!/usr/bin/env python3
"""PreToolUse hook that guards the GitHub flow described in CLAUDE.md.

Reads the pending Bash call as JSON from stdin and answers with a permission
decision. It catches mistakes, not deliberate evasion: git commands hidden in
scripts, aliases or `bash -c` strings are not recognised.
"""

import json
import os
import re
import shlex
import subprocess
import sys

PROTECTED_BRANCHES = {"main", "master"}
WORK_BRANCH = "dev"

DENY = "deny"
ASK = "ask"

COMMAND_SEPARATORS = ";&|()\n"
ENV_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")

GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
PUSH_OPTIONS_WITH_VALUE = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}
NEW_BRANCH_OPTIONS = {"-b", "-B", "-c", "-C", "--create", "--force-create"}


def split_commands(command_line):
    """Split a shell command line into simple commands, each a list of words."""
    lexer = shlex.shlex(command_line, posix=True, punctuation_chars=COMMAND_SEPARATORS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        words = list(lexer)
    except ValueError:
        # Unbalanced quotes, e.g. in a heredoc: a rough split still finds git.
        words = re.sub(r"([;&|()\n]+)", r" \1 ", command_line).split(" ")

    commands = [[]]
    for word in words:
        if word and set(word) <= set(COMMAND_SEPARATORS):
            commands.append([])
        elif word:
            commands[-1].append(word)
    return [command for command in commands if command]


def has_short_flag(arguments, letter):
    return any(re.match(rf"^-[A-Za-z]*{letter}", argument) for argument in arguments)


def positional_arguments(arguments, options_with_value=frozenset()):
    positionals = []
    skip_next = False
    for argument in arguments:
        if skip_next:
            skip_next = False
        elif argument in options_with_value:
            skip_next = True
        elif not argument.startswith("-"):
            positionals.append(argument)
    return positionals


class Repository:
    """The repository a command runs in, and the branch it would be on."""

    def __init__(self, directory):
        self.directory = directory
        self.branch = self._git("branch", "--show-current")

    def _git(self, *arguments):
        try:
            result = subprocess.run(
                ["git", "-C", self.directory, *arguments],
                capture_output=True,
                text=True,
            )
        except OSError:
            return ""
        return result.stdout.strip() if result.returncode == 0 else ""

    def has_branch(self, name):
        references = (f"refs/heads/{name}", f"refs/remotes/origin/{name}")
        return any(
            self._git("rev-parse", "--verify", "--quiet", reference)
            for reference in references
        )

    def follow_checkout(self, arguments):
        """Remember a branch switch made earlier in the same command line."""
        for option, value in zip(arguments, arguments[1:]):
            if option in NEW_BRANCH_OPTIONS:
                self.branch = value
                return
        positionals = positional_arguments(arguments)
        if len(positionals) == 1 and self.has_branch(positionals[0]):
            self.branch = positionals[0]


def check_commit(arguments, repository):
    if "--dry-run" in arguments or repository.branch not in PROTECTED_BRANCHES:
        return None
    # A repository without a work branch does not use the dev -> main flow.
    if not repository.has_branch(WORK_BRANCH):
        return None
    return DENY, f"Do not commit directly to {repository.branch}. Work on {WORK_BRANCH}."


def push_targets(refspecs, current_branch):
    targets = set()
    for refspec in refspecs:
        target = refspec.lstrip("+").split(":")[-1]
        target = target.removeprefix("refs/heads/")
        targets.add(current_branch if target in {"HEAD", "@"} else target)
    return targets or {current_branch}


def check_push(arguments, repository):
    if "--dry-run" in arguments or has_short_flag(arguments, "n"):
        return None

    # The first positional argument is the remote, the rest are refspecs.
    refspecs = positional_arguments(arguments, PUSH_OPTIONS_WITH_VALUE)[1:]
    targets = push_targets(refspecs, repository.branch)
    if {"--all", "--branches", "--mirror"} & set(arguments):
        targets |= {name for name in PROTECTED_BRANCHES if repository.has_branch(name)}
    protected_targets = ", ".join(sorted(targets & PROTECTED_BRANCHES))

    is_forced = (
        any(argument.startswith("--force") for argument in arguments)
        or "--mirror" in arguments
        or has_short_flag(arguments, "f")
        or any(refspec.startswith("+") for refspec in refspecs)
    )
    is_deletion = (
        "--delete" in arguments
        or has_short_flag(arguments, "d")
        or any(refspec.startswith(":") for refspec in refspecs)
    )

    if protected_targets and (is_forced or is_deletion):
        return DENY, f"Never force-push to or delete {protected_targets}."
    if protected_targets and repository.has_branch(WORK_BRANCH):
        return DENY, f"Do not push to {protected_targets}. Push {WORK_BRANCH} and open a PR."
    if is_forced:
        return ASK, "Force-push rewrites the history of the remote branch."
    if is_deletion:
        return ASK, "This deletes a remote branch."
    return None


def check_branch(arguments, repository):
    is_deletion = "--delete" in arguments or has_short_flag(arguments, "[dD]")
    return (ASK, "This deletes a local branch.") if is_deletion else None


CHECKS = {"commit": check_commit, "push": check_push, "branch": check_branch}


def parse_git_command(words, directory):
    """Return (directory, subcommand, arguments) of a git command."""
    index = 1
    while index < len(words) and words[index].startswith("-"):
        if words[index] == "-C" and index + 1 < len(words):
            directory = os.path.join(directory, os.path.expanduser(words[index + 1]))
        index += 2 if words[index] in GIT_OPTIONS_WITH_VALUE else 1
    if index >= len(words):
        return directory, None, []
    return directory, words[index], words[index + 1 :]


def evaluate(command_line, directory):
    """Return the strictest (decision, reason) for a command line, or None."""
    repositories = {}
    findings = []
    for words in split_commands(command_line):
        while words and ENV_ASSIGNMENT.match(words[0]):
            words = words[1:]
        if not words:
            continue
        if words[0] == "cd" and len(words) > 1:
            directory = os.path.join(directory, os.path.expanduser(words[-1]))
            continue
        if os.path.basename(words[0]) != "git":
            continue

        git_directory, subcommand, arguments = parse_git_command(words, directory)
        path = os.path.realpath(git_directory)
        if path not in repositories:
            repositories[path] = Repository(path)
        repository = repositories[path]

        if subcommand in {"checkout", "switch"}:
            repository.follow_checkout(arguments)
        elif subcommand in CHECKS:
            finding = CHECKS[subcommand](arguments, repository)
            if finding:
                findings.append(finding)

    denials = [finding for finding in findings if finding[0] == DENY]
    return next(iter(denials or findings), None)


def main():
    call = json.load(sys.stdin)
    command_line = call.get("tool_input", {}).get("command", "")
    finding = evaluate(command_line, call.get("cwd") or os.getcwd())
    if finding:
        decision, reason = finding
        output = {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": reason,
        }
        print(json.dumps({"hookSpecificOutput": output}))


if __name__ == "__main__":
    main()
