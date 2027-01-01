#!/usr/bin/env python3
"""PreToolUse hook that guards the GitHub flow described in CLAUDE.md.

It also asks before git commands that throw away uncommitted work, before
opening or merging a PR in a repository that is not the user's own, and before
deleting a repository.

Reads the pending Bash call as JSON from stdin and answers with a permission
decision. It catches mistakes, not deliberate evasion: git commands hidden in
scripts, aliases, heredocs or `bash -c` strings are not recognised.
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

# A backslash at the end of a line, unless it is itself escaped.
LINE_CONTINUATION = re.compile(r"(?<!\\)((?:\\\\)*)\\\n")
# Group 3 is the rest of the first line, which still belongs to the command.
HEREDOC = re.compile(
    r"(?<!<)<<-?[ \t]*(['\"]?)(\w+)\1([^\n]*)\n(?:.*?\n)?\t*\2[ \t]*(?=\n|$)", re.DOTALL
)
# Group 1 is the file name, when it is attached to the operator.
REDIRECTION = re.compile(r"^\d*(?:>>|>|<)(.*)$", re.DOTALL)

SHELL_KEYWORDS = {"if", "then", "elif", "else", "while", "until", "do", "!", "{"}
# Programs that run another command, and their options that take a value.
WRAPPERS = {
    "command": set(),
    "env": {"-u", "--unset", "-C", "--chdir"},
    "exec": {"-a"},
    "nice": {"-n", "--adjustment"},
    "nohup": set(),
    "sudo": {"-u", "--user", "-g", "--group", "-D", "--chdir"},
    "time": {"-f", "--format", "-o", "--output"},
    "timeout": {"-k", "--kill-after", "-s", "--signal"},
}

GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
PUSH_OPTIONS_WITH_VALUE = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}
NEW_BRANCH_OPTIONS = {"-b", "-B", "-c", "-C", "--create", "--force-create", "--orphan"}

REPO_OPTIONS = ("--repo", "-R")
# Group 1 is the repository of a PR given as a URL.
PR_URL = re.compile(r"^(https?://[^/]+/[^/]+/[^/]+)/pull/\d+")
# Leaves room for the other checks within the 10 s hook timeout in the README.
GH_TIMEOUT_SECONDS = 4

DISCARDS_CHANGES = (ASK, "This throws away uncommitted changes, which git cannot bring back.")


def split_commands(command_line):
    """Split a shell command line into simple commands, each a list of words."""
    command_line = HEREDOC.sub(r"\3", command_line)
    command_line = LINE_CONTINUATION.sub(r"\1", command_line)
    lexer = shlex.shlex(command_line, posix=True, punctuation_chars=COMMAND_SEPARATORS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        words = list(lexer)
    except ValueError:
        # Unbalanced quotes: a rough split still finds git.
        words = re.sub(r"([;&|()\n]+)", r" \1 ", command_line).split(" ")

    commands = [[]]
    for word in words:
        if word and set(word) <= set(COMMAND_SEPARATORS):
            commands.append([])
        elif word:
            commands[-1].append(word)
    return [command for command in commands if command]


def without_redirections(words):
    kept = []
    skip_next = False
    for word in words:
        redirection = REDIRECTION.match(word)
        if skip_next:
            skip_next = False
        elif redirection:
            skip_next = not redirection.group(1)
        else:
            kept.append(word)
    return kept


def unwrap(words):
    """Return the variables set for a command, and the command without its prefixes.

    Prefixes are shell keywords, variables and wrappers, as in `then A=1 sudo git push`.
    """
    variables = {}
    while words:
        if ENV_ASSIGNMENT.match(words[0]):
            name, value = words[0].split("=", 1)
            variables[name] = value
            words = words[1:]
        elif words[0] in SHELL_KEYWORDS:
            words = words[1:]
        elif os.path.basename(words[0]) in WRAPPERS:
            wrapper = os.path.basename(words[0])
            words = words[1:]
            while words and words[0].startswith("-"):
                words = words[2:] if words[0] in WRAPPERS[wrapper] else words[1:]
            if wrapper == "timeout":
                # The duration comes before the command.
                words = words[1:]
        else:
            break
    return variables, words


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

    def is_revision(self, name):
        return bool(self._git("rev-parse", "--verify", "--quiet", f"{name}^{{commit}}"))

    def has_path(self, path):
        return os.path.exists(os.path.join(self.directory, path))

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
    # With --tags and no refspecs, git pushes the tags but not the current branch.
    only_tags = "--tags" in arguments and not refspecs
    targets = set() if only_tags else push_targets(refspecs, repository.branch)
    if {"--all", "--branches", "--mirror"} & set(arguments):
        targets |= {name for name in PROTECTED_BRANCHES if repository.has_branch(name)}
    protected_targets = ", ".join(sorted(targets & PROTECTED_BRANCHES))

    rewrites_history = (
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

    if protected_targets and (rewrites_history or is_deletion):
        return DENY, f"Never force-push to or delete {protected_targets}."
    if protected_targets and repository.has_branch(WORK_BRANCH):
        return DENY, f"Do not push to {protected_targets}. Push {WORK_BRANCH} and open a PR."
    if rewrites_history:
        return ASK, "Force-push rewrites the history of the remote branch."
    if is_deletion:
        return ASK, "This deletes a remote branch."
    return None


def check_branch(arguments, repository):
    is_deletion = "--delete" in arguments or has_short_flag(arguments, "[dD]")
    return (ASK, "This deletes a local branch.") if is_deletion else None


def is_forced(arguments):
    return "--force" in arguments or has_short_flag(arguments, "f")


def check_reset(arguments, repository):
    return DISCARDS_CHANGES if "--hard" in arguments else None


def check_clean(arguments, repository):
    is_dry_run = "--dry-run" in arguments or has_short_flag(arguments, "n")
    if is_dry_run or not is_forced(arguments):
        return None
    return ASK, "This deletes untracked files, which git cannot bring back."


def check_checkout(arguments, repository):
    if is_forced(arguments):
        return DISCARDS_CHANGES
    if NEW_BRANCH_OPTIONS & set(arguments):
        return None
    if "--" in arguments:
        paths = arguments[arguments.index("--") + 1 :]
        return DISCARDS_CHANGES if paths else None

    positionals = positional_arguments(arguments)
    if len(positionals) == 1:
        # Like git, read a single name as a branch or commit first, then as a path.
        name = positionals[0]
        restores_files = not repository.is_revision(name) and repository.has_path(name)
    else:
        restores_files = len(positionals) > 1
    return DISCARDS_CHANGES if restores_files else None


def check_switch(arguments, repository):
    discards = is_forced(arguments) or "--discard-changes" in arguments
    return DISCARDS_CHANGES if discards else None


def check_restore(arguments, repository):
    is_staged = "--staged" in arguments or has_short_flag(arguments, "S")
    is_worktree = "--worktree" in arguments or has_short_flag(arguments, "W")
    # Unstaging alone leaves the files as they are.
    return None if is_staged and not is_worktree else DISCARDS_CHANGES


def check_stash(arguments, repository):
    if arguments and arguments[0] in {"drop", "clear"}:
        return ASK, "This deletes stashed changes."
    return None


CHECKS = {
    "branch": check_branch,
    "checkout": check_checkout,
    "clean": check_clean,
    "commit": check_commit,
    "push": check_push,
    "reset": check_reset,
    "restore": check_restore,
    "stash": check_stash,
    "switch": check_switch,
}


def run_gh(directory, *arguments):
    """Return the output of a gh command, or an empty string if it fails."""
    try:
        result = subprocess.run(
            ["gh", *arguments],
            cwd=directory,
            capture_output=True,
            text=True,
            timeout=GH_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def named_repository(arguments):
    """Return the value of --repo or -R, or None if neither is given."""
    for index, argument in enumerate(arguments):
        if argument in REPO_OPTIONS:
            return "".join(arguments[index + 1 : index + 2])
        if argument.startswith("--repo="):
            return argument.removeprefix("--repo=")
        if re.match(r"^-R.", argument):
            return argument.removeprefix("-R").removeprefix("=")
    return None


def is_own_repository(name, directory):
    """Tell whether OWNER/REPO, or a URL ending in it, belongs to the gh user."""
    user = run_gh(directory, "config", "get", "-h", "github.com", "user")
    owner = name.rstrip("/").split("/")[-2:-1]
    return bool(user) and owner == [user]


def check_gh(arguments, environment, directory):
    subcommand = positional_arguments(arguments, REPO_OPTIONS)[:2]
    if subcommand == ["pr", "merge"]:
        return check_pr_merge(arguments, environment, directory)
    if subcommand == ["repo", "delete"]:
        return ASK, "This deletes a whole repository on GitHub."
    if subcommand in (["pr", "create"], ["pr", "new"]):
        return check_pr_target("opens", arguments, environment, directory)
    return None


def check_pr_merge(arguments, environment, directory):
    # A PR given as a URL decides the repository, whatever --repo says.
    urls = [PR_URL.match(argument) for argument in positional_arguments(arguments, REPO_OPTIONS)]
    targets = [url.group(1) for url in urls if url]
    for target in targets:
        if not is_own_repository(target, directory):
            return ASK, f"This merges a PR in {target}, which is not your own repo."
    if targets:
        return None
    return check_pr_target("merges", arguments, environment, directory)


def check_pr_target(action, arguments, environment, directory):
    """Ask if the PR that a command opens or merges is not in the user's own repository."""
    target = named_repository(arguments) or environment.get("GH_REPO")
    if target:
        if is_own_repository(target, directory):
            return None
        return ASK, f"This {action} a PR in {target}, which is not your own repo."

    # Without --repo, gh may pick the original project of a fork as the target.
    description = run_gh(directory, "repo", "view", "--json", "nameWithOwner,isFork")
    if not description:
        return ASK, "Could not find out which repo this PR is in. Name it with --repo."
    repository = json.loads(description)
    if repository["isFork"]:
        return ASK, "This repo is a fork, so the PR may be in the original project. Name the target with --repo."
    if not is_own_repository(repository["nameWithOwner"], directory):
        return ASK, f"This {action} a PR in {repository['nameWithOwner']}, which is not your own repo."
    return None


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
        variables, words = unwrap(without_redirections(words))
        environment = {**os.environ, **variables}
        if not words:
            continue
        if words[0] == "cd" and len(words) > 1:
            directory = os.path.join(directory, os.path.expanduser(words[-1]))
            continue
        program = os.path.basename(words[0])
        if program == "gh":
            finding = check_gh(words[1:], environment, directory)
            if finding:
                findings.append(finding)
        if program != "git":
            continue

        git_directory, subcommand, arguments = parse_git_command(words, directory)
        path = os.path.realpath(git_directory)
        if path not in repositories:
            repositories[path] = Repository(path)
        repository = repositories[path]

        if subcommand in CHECKS:
            finding = CHECKS[subcommand](arguments, repository)
            if finding:
                findings.append(finding)
        if subcommand in {"checkout", "switch"}:
            repository.follow_checkout(arguments)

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
