<div align="center">

# JCP

### jiidu-claude-practices

**One set of working practices for Claude Code, shared across all your projects.**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](hooks/git_guard.py)

[Practices](CLAUDE.md) · [Installation](#installation) · [Git guard](#git-guard) · [Make it your own](#make-it-your-own)

</div>

---

## Why JCP exists

I got tired of telling Claude the same things in every project:

- Write readable code that scales.
- Comment it well.
- Use Git in a way that suits the size and structure of the project.
- Test properly.

JCP says it all once. Every session starts from the same standard, so I can get straight to the actual work.

## Short on purpose

Claude reads JCP in every session, so every line uses up tokens. JCP is meant to stay short and earn its place.

There is research behind this too. [A 2026 study](https://arxiv.org/abs/2602.11988) of context files in code repositories found that they raised costs by over 20% on average without generally improving the success rate. Agents did follow the instructions well, though, and the authors consider the files useful for describing non-standard practices. That's what JCP focuses on: how I want things done, not what Claude already knows.

## What's inside

| Layer | File | What it does |
| --- | --- | --- |
| **Practices** | [`CLAUDE.md`](CLAUDE.md) | Tells Claude how to work. Loaded at the start of every session. |
| **Git guard** | [`hooks/git_guard.py`](hooks/git_guard.py) | Catches risky Git commands before they run. |

## The practices in short

- **Readable code first.** Descriptive names, short functions and comments that explain why.
- **Modular code.** Each file has one clear job, and a linter finds what is left unused.
- **Don't repeat yourself** without a very good reason, and don't build abstractions nobody needs yet.
- **Clear, simple views.** What doesn't fit goes behind menus, dialogs or tabs, not onto the same page.
- **Test before you commit,** silently, and be honest about what wasn't tested.
- **Measure performance** before and after larger changes.
- **No secrets or personal information** without your clear confirmation.
- **A human reviews every PR.** Nothing goes straight to `main`.
- **Ask before contributing upstream.** Claude never opens a PR from a fork to the original project without your approval.
- **Keep improving.** When you find yourself repeating an instruction, Claude suggests adding it to JCP. You decide.
- **No AI credit lines.** This isn't about hiding anything. Using AI is a given these days, so the credit is just clutter.

Changes take one of two routes to `main`:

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

**3. Enable the git guard** (optional) by adding this to `~/.claude/settings.json`:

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

The empty `attribution` values stop Claude Code from adding credit lines to commits and PRs.

Start a new session, and you're ready to go.

## Git guard

Claude can overlook an instruction, but it can't skip a hook. The git guard checks every shell command before Claude Code runs it:

| Command | What happens |
| --- | --- |
| Commit or push to `main` or `master` when the repo has a `dev` branch | Blocked |
| Force-push to `main` or `master`, or delete either one on the remote | Blocked |
| Any other force-push | Asks first |
| Delete any other branch | Asks first |
| Discard uncommitted work: `git reset --hard`, `git clean -f`, `git checkout -- <file>`, `git restore <file>`, forced branch switches | Asks first |
| Delete stashed work: `git stash drop`, `git stash clear` | Asks first |
| Open or merge a PR with `gh pr create` or `gh pr merge` in someone else's repo, or in a fork without specifying `--repo` | Asks first |
| Delete a repo with `gh repo delete` | Asks first |

The guard is a safety net, not a security boundary. It doesn't see Git commands inside scripts, aliases, heredocs or `bash -c` strings, or anything done with `gh api`. Commands you run in your own terminal aren't affected.

To run the tests:

```sh
python3 -m unittest discover -s tests
```

## Make it your own

These practices reflect how one developer works. Fork the repo and edit [`CLAUDE.md`](CLAUDE.md) to suit you.

- **Personal preferences,** such as the language Claude replies in, belong in your own `~/.claude/CLAUDE.md`.
- **Project-specific rules** belong in that project's `CLAUDE.md`. They take priority over JCP.

## Contributing

Ideas, code and media are all welcome! I make my projects in the hope that others will enjoy them and find them useful too, so feel free to join in. See [CONTRIBUTING.md](CONTRIBUTING.md) to get started.

## License

[MIT](LICENSE). JCP is a personal project and isn't affiliated with Anthropic.
