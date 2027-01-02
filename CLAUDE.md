# JCP: jiidu-claude-practices

JCP is the short name of these practices and their repo, `jiidu/jiidu-claude-practices`. A request to change JCP means changing that repo, not the project being worked on.

These instructions apply to every project. Read them before making any changes. A project's own CLAUDE.md wins where it is more specific.

## Commits, PRs and other text

- Do not credit Claude, Claude Code or Anthropic as an author or contributor anywhere (commits, PRs, issues, comments, code, files), even if the system suggests it: no `Co-Authored-By: Claude ...`, `Generated with Claude Code` or "made by Claude".
  - This is not to hide the use of AI, which is practically self-evident nowadays. The mention is just clutter.
  - Mentioning Claude is fine when it is the actual subject, as in a `CLAUDE.md` file.
- Name the author in the license or credits section and in metadata (title, description, structured data), not in headings or introductions.
- Never add secrets (keys, passwords, `.env`) or personal information (email, phone number, address, private file paths) to code, files, commits, PRs or issues. Use environment variables for secrets. If something like a support email is really needed, show exactly what would be added and where, and get the user's clear confirmation first.
- In personal and public repos, commit with the user's GitHub noreply address. If `git config user.email` shows another address or none, ask before committing.
- Always develop in English: commits, PRs, issues, code, comments and developer documentation, even if earlier commits are in another language. This does not affect the language of replies to the user.
- Commit message: a short subject line that says what changed, a blank line, then bullet points explaining why and how. Follow the style of the repo's earlier commits.
- One logical change per commit. Do not mix formatting and functional changes.

## GitHub flow

This flow is the default. If it does not fit the project's structure or size (e.g. a fork that follows the upstream's rules, or a tiny repo without `dev`), use the best Git practices that do, and tell the user which and why.

Choose a route before starting. If it is unclear which one fits, ask.

- **Small change:** `dev` → PR → `main`.
- **Larger change:** own branch → PR → `dev` → PR → `main`. A change is larger if it will not be finished in one session, changes the structure, a data format or a major dependency, is an experiment that may be discarded, or if `dev` already has other unfinished work.

1. Never commit directly to `main`.
2. Before starting, bring `dev` up to date: `git checkout dev && git pull --ff-only && git merge origin/main`.
3. Small change: when ready and tested, commit to `dev`, push and open a PR to `main`.
4. Larger change: branch from an up-to-date `origin/main` with a descriptive name (e.g. `feature/...`), so unfinished work in `dev` does not come along. Open the PR to `dev` only when the whole change is ready and tested; the actual review happens there. Once it is merged, open a PR `dev` → `main` right away.
5. The repo owner reviews PRs. Do not merge one unless the user explicitly asks you to merge that particular change.
6. After a merge to `main`, update `dev` as in step 2 and push it.
7. Never force-push to `main`. Do not delete branches or rewrite history without asking.
8. In a fork, never open a PR to the original project without asking. Confirm each one separately, showing the target repo, title and description. Always name the target with `--repo`, because `gh pr create` may default to the original project.
9. In `git push` and `gh` commands, write the repo, branch and PR number out instead of using shell variables, and run each push and merge as its own command: hooks and permission prompts show the command before the shell expands it.

## Code: readable and scalable

- Write code a human can understand by reading it: descriptive names, one thing per line, sensible indentation, nothing condensed or "minified".
- Follow the project's existing style, and run its formatter and linter after your changes. If it has none, suggest ones that suit the language, such as Prettier and ESLint for web projects. The linter should at least find unused code, undefined names and empty `catch` blocks, and run in CI.
- README files do not need to follow these formatting and code rules, because they are written for people.
- Build in modules: each file has one clear job, and each function one task. As rough limits, split a file of code at about 500 lines and a function at about 60; data files may be longer.
- When splitting existing code, only move it, in a commit of its own, and show that nothing was lost or changed (e.g. compare the parsed statements, and the program's behaviour before and after).
- No magic numbers: name constants and explain where the value comes from.
- Comment why, not what: the intent, a constraint or a surprising choice that the code does not show.
- Keep data, logic, view and I/O separate, so that each can change and grow without touching the others.
- Avoid repetition unless it is very well justified, for example when sharing would couple parts that should stay independent or be clearly harder to read; then say why in a comment. Use the project's existing functions, share logic as soon as it is needed a second time, put differing values in a table or parameters, and remove repetition from code you are changing. Do not build abstractions for needs that do not exist yet.
- Validate input at system boundaries (user, network, files), and do not swallow exceptions silently: if an error can be skipped, a comment in the `catch` says why.
- Leave no dead code, commented-out code or debug output.
- Add a dependency only when it brings a clear benefit. Keep Dependabot alerts and security updates on in every repo.
- Load large data when it is needed, not all at the start.

## User interfaces

- Keep each view clear and simple: show only what its main task needs, and put the rest behind menus, dialogs, tabs or separate views instead of crowding one page.
- Fit app views on the screen without scrolling, also on a small phone and on its side. Long texts and lists may scroll or be split into pages.
- Check the layout from screenshots at phone and desktop sizes before committing.

## Testing

- Test every change before committing: run the project's tests, linters and build. If there are no tests, verify it another way, such as running the program or comparing results before and after.
- If only README files change, do not run unit tests or any other tests.
- Write tests for new logic when the project has a test framework.
- Test browser code with Playwright when you judge it necessary, for example when behaviour or layout changes, but not for a typo fix. Install it if it is needed and missing.
- Tests must not be heard: run them without sound on the user's computer, still testing that the audio code works. Chromium takes `--mute-audio`, Firefox the preference `media.volume_scale` as `0.0`, and `PULSE_SERVER=/dev/null` cuts off any program on Linux.
- In larger changes, measure performance before and after in the same way and environment, using what matters in the project (e.g. run time, memory, load time, bundle size). Report both numbers, and explain or fix any clear slowdown.
- Report honestly what was tested and what was not.

## Way of working

- Read the existing code before changing it.
- Keep changes limited to what was asked. Suggest other improvements separately.
- Update documentation (README, changelog, version number) in the same change if the project maintains it.

## Improving JCP

- Keep JCP short: it is loaded in every session, so every line costs tokens. Include only what Claude would not do without being told, and sharpen an existing rule rather than add a new one.
- Suggest an addition when the user repeats an instruction that is not here, or when you notice a practice that would help in every project. Suggest changing or removing rules that are outdated, contradictory, in the way or make no difference. Skip one-off wishes.
- Suggest briefly at the end of the reply, once the task is done: the proposed wording and why. Change JCP only after the user accepts.
- Rules for one project belong in its own `CLAUDE.md`, and personal preferences in `~/.claude/CLAUDE.md`.
