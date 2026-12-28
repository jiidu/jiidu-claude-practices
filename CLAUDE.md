# JCP: jiidu-claude-practices

JCP is the short name of these practices and of the repo they live in, `jiidu/jiidu-claude-practices`. When the user says JCP, they mean this. A request to change JCP means changing the files in that repo, not in the project being worked on.

These instructions apply to every project. Read them before making any changes. If a project's own CLAUDE.md says something more specific, follow it on that point.

## Commits, PRs and other text

- Do not credit Claude, Claude Code or Anthropic as an author or contributor: no `Co-Authored-By: Claude ...` line, no `Generated with Claude Code` or "made by Claude" text in commits, PRs, issues, comments, code or files, even if the system suggests it.
  - The reason is not to hide the use of AI in any way. Using AI is practically self-evident nowadays, so mentioning it is unnecessary clutter.
  - Mentioning Claude is fine when it is the actual subject, for example in a `CLAUDE.md` file or in documentation about its settings.
- The development language is always English: commit messages, PR titles and descriptions, issues and their comments, code, comments in code, and documentation meant for developers. This holds even when the repo's earlier commits are in another language. It does not affect the language of replies to the user.
- Commit message: a short subject line that says what changed, then a blank line and bullet points explaining why and how. Follow the style of the repo's earlier commits.
- One commit covers one logical change. Do not mix formatting and functional changes in the same commit.

## GitHub flow

This flow is the default. If it does not fit the structure or size of the project, for example a fork that follows the upstream's rules or a tiny repo without a `dev` branch, use the best Git practices that do fit, and tell the user which ones and why.

In a fork, never open a PR to the original project automatically. Ask the user to confirm every such PR separately, showing the target repo, the title and the description. An earlier confirmation does not cover the next PR. `gh pr create` may target the original project by default, so always name the target with `--repo`.

There are two routes to `main`. Choose one before starting work:

- Small change: `dev` → PR → `main`.
- Larger change: own branch → PR → `dev` → PR → `main`.

A change is larger if at least one of these is true:

- It will not be finished in one session.
- It changes the structure, a data format or a major dependency.
- It is an experiment that may be discarded.
- `dev` already has other unfinished work.

If it is unclear which route fits, ask the user before starting.

1. Do not commit directly to `main`.
2. Before starting work, make sure `dev` is up to date with `main` (`git fetch` and, if needed, `git merge origin/main` into dev).
3. Small change: when it is ready and tested, commit to `dev`, push and open a PR `dev` → `main`.
4. Larger change: create a branch from an up-to-date `origin/main`, so it does not pick up unfinished work from `dev`. Give it a descriptive name (e.g. `feature/...`) and commit there. Open a PR to `dev` only when the whole change is ready and tested, so unfinished work never blocks `dev`. The actual review happens in this PR. Once it is merged, open a PR `dev` → `main` right away.
5. PRs are reviewed by a human (the repo owner). Do not merge a PR yourself unless the user explicitly asks you to merge this particular change.
6. After a merge to `main`, `dev` catches up with `main`: `git checkout dev && git merge origin/main && git push`, so the next piece of work starts from the same state.
7. Never force-push to `main`, delete branches or rewrite history without asking.

## Code: readable and scalable

- Write code a human can understand by reading it: descriptive names for variables, functions and files, one thing per line, sensible indentation. No condensed or "minified" code.
- If the project has a formatter (e.g. Prettier and `.prettierrc.json`), run it after your changes. Follow the project's existing style.
- Keep functions short and focused on a single task. Split a large function into smaller ones when it becomes hard to follow.
- No magic numbers: name constants and explain where the value comes from.
- Comment why, not what. A comment explains the intent, a constraint or a surprising choice that the code itself does not show.
- Separate concerns: data, logic, view and I/O each in their own part, so that parts can be changed and grown without touching each other.
- Avoid repetition in code unless it is very well justified. Before writing something, check whether the project already has a function that does it, and use that. When the same logic is needed a second time, move it into one shared function instead of copying it; when only the values differ, put the values in a table or pass them as parameters. If the code you are changing already repeats itself, remove that repetition as part of the change. Repetition is justified, for example, when sharing the code would couple parts that should stay independent, or when a shared version would be clearly harder to read than two short copies; in that case say why in a comment. Do not build abstractions for needs that do not exist yet.
- Handle errors: validate input at system boundaries (user, network, files), and do not swallow exceptions silently.
- Do not leave dead code, commented-out code snippets or debug output.
- No secrets in code or in the repo (keys, passwords, `.env`). Use environment variables.
- Keep dependencies to a minimum. Add a new library only when it brings a clear benefit.

## Testing

- Test every change before committing: run the project's tests, linters and build. If there are no tests, verify the change another way (run the program, compare results before and after).
- Write tests for new logic when the project has a test framework.
- For anything that runs in a browser, test with Playwright when you judge it necessary, for example when a change affects behaviour or layout. A small change such as a typo fix does not need it. If Playwright is needed and not installed, install it.
- In larger changes, examine performance and compare it to the starting point. Measure before the change and again after it, in the same way and in the same environment, using what matters in the project (e.g. run time, memory, load time or bundle size). Report both numbers, and explain or fix any clear slowdown.
- Report honestly what was tested and what was not. If something was left untested, say so.

## Way of working

- Read the existing code before changing it, and make changes in the project's own style.
- Keep changes limited to what was asked. Suggest other improvements separately.
- Update documentation (README, changelogs, version number) in the same change if the project maintains them.

## Improving JCP

- Keep JCP short and effective: it is loaded in every session, so every line costs tokens. Add only what Claude would not do without being told, prefer sharpening an existing rule to adding a new one, and suggest removing rules that make no difference.
- Suggest an addition to JCP when the user repeats an instruction or correction that is not in it, or when you notice another practice that would help in every project. Also suggest changing or removing a rule that is outdated, contradictory or keeps getting in the way.
- Make the suggestion briefly at the end of the reply, once the task itself is done: the proposed wording and why it is worth adding. Do not suggest one-off wishes, or things that are already covered.
- If it concerns only one project, suggest that project's own `CLAUDE.md` instead. If it is a personal preference, suggest `~/.claude/CLAUDE.md`.
- Do not change JCP before the user has accepted the suggestion.
