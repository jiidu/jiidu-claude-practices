<div align="center">

# JCP

### jiidu-claude-practices

**One set of working practices for Claude Code, shared by every project.**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](hooks/git_guard.py)

[Practices](CLAUDE.md) · [Installation](#installation) · [Git guard](#git-guard) · [Make it your own](#make-it-your-own)

</div>

---

## Why JCP exists

So that Claude does not have to be told the same things every time:

- Write readable code that scales.
- Comment it well.
- Use the best Git practices for the project's structure and size.
- Test properly.

Without shared instructions, these have to be repeated in every project and every new session, and whatever is left unsaid is left to chance. JCP says them once. Every project then starts from the same standard, and a request can be about the work itself.

## What is in it

| Layer | File | What it does |
| --- | --- | --- |
| **Practices** | [`CLAUDE.md`](CLAUDE.md) | Guides the work. Read at the start of every session. |
| **Git guard** | [`hooks/git_guard.py`](hooks/git_guard.py) | Stops risky git commands before they run. |

## The practices in short

- **Readable code first.** Descriptive names, short functions, comments that explain why.
- **No repetition in code unless it is very well justified,** and no abstractions for needs that do not exist yet.
- **Test before committing,** and say honestly what was not tested.
- **Measure performance in larger changes,** and compare it to the starting point.
- **A human reviews every PR.** Nothing goes straight to `main`.
- **JCP improves itself.** When the same instruction keeps coming up, Claude suggests adding it, and you decide.
- **Forks stay quiet.** No PR goes to the original project unless you confirm that particular PR.
- **No AI credit lines.** Not to hide anything: using AI is practically self-evident nowadays, so the mention is only clutter.

Changes reach `main` by one of two routes:

```mermaid
flowchart LR
    small([Small change]) --> dev
    large([Larger change]) --> feature[feature/...]
    feature -- PR --> dev
    dev -- PR --> main
```

## Installation

You need [Claude Code](https://code.claude.com/docs), Git and Python 3.10 or newer.

**1. Clone the repo**

```sh
git clone https://github.com/jiidu/jiidu-claude-practices.git ~/jiidu-claude-practices
```

**2. Import the practices** by adding this line to `~/.claude/CLAUDE.md`:

```
@~/jiidu-claude-practices/CLAUDE.md
```

**3. Enable the git guard** (optional) by merging this into `~/.claude/settings.json`:

```json
{
  "attribution": { "commit": "", "pr": "" },
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "~/jiidu-claude-practices/hooks/git_guard.py",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

The empty `attribution` values stop Claude Code from adding its own credit lines to commits and PRs.

Changes to the practices take effect in the next session.

## Git guard

Instructions can be forgotten, a hook cannot. The git guard checks each shell command before Claude Code runs it:

| Command | Decision |
| --- | --- |
| Commit or push to `main` or `master` when the repo has a `dev` branch | Denied |
| Force-push to `main` or `master`, or delete it on the remote | Denied |
| Any other force-push | Asks you first |
| Delete any other branch | Asks you first |
| Throw away uncommitted work: `git reset --hard`, `git clean -f`, `git checkout -- <file>`, `git restore <file>`, a forced branch switch | Asks you first |
| Delete stashed work: `git stash drop`, `git stash clear` | Asks you first |
| `gh pr create` to a repo that is not your own, or from a fork without naming the target with `--repo` | Asks you first |

It catches mistakes, not deliberate evasion: git commands inside scripts, aliases or `bash -c` strings are not recognised, nor are PRs opened with `gh api`. Commands you run in your own terminal are not affected.

Run the tests with:

```sh
python3 -m unittest discover -s tests
```

## Make it your own

These are one developer's practices, so fork the repo and edit [`CLAUDE.md`](CLAUDE.md) to match how you work. Keep personal preferences, such as the language Claude replies in, in your own `~/.claude/CLAUDE.md`.

If a single project needs something different, write it in that project's own `CLAUDE.md`. The more specific instruction wins.

## License

[MIT](LICENSE). This is a personal project and is not affiliated with Anthropic.
