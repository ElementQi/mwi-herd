# MWI Herd · 水桶牛

Read the current README and check `git status --short --branch` before editing. The public project is `ElementQi/mwi-herd`. If working in a copy inside another repository, check its instructions and confirm the Git root before any remote operation.

## Development workflow · 开发流程

1. Start a short-lived `feat/…`, `fix/…` or `docs/…` branch from current `main`. Keep unrelated changes separate. Preserve existing work.
2. For a bug, reproduce it with synthetic data and keep a regression test. For a userscript change, increment `@version` and preserve script identity, saved preferences and imported routes. Documentation-only changes need no version bump.
3. **Before opening a PR**, read [the PR template](.github/pull_request_template.md), inspect the complete diff against the base branch and run `git diff --check`. Use the same checklist for CLI-created PRs. Fill in actual results and explain skipped checks.
4. Push, open a PR or merge only within the user's authorization. Target `main`. Wait for Ubuntu/Chromium and Windows/Chrome CI and review any other reported checks on the latest PR commit. Squash merge when authorized, then verify the merged revision and its CI run.
5. GitHub CI runs checks only. Greasy Fork publication, releases and sync changes require separate authorization. Before distribution, verify the installed script in Tampermonkey with real game tabs and both LayU handoffs. Record what remains untested.

## Checks · 验证

Run from the project root with Node.js, Python, Playwright and Chrome. See [CI](.github/workflows/ci.yml) for the tested environment.

```sh
node --check mwi-allround.user.js
python -B -m unittest -v test_public
python -B test_smoke.py
```

These tests simulate game tabs, userscript storage and LayU. Report live testing separately. For a docs-only PR, check affected paths and links locally and let CI run the suite.

## Product boundaries · 产品约束

- Keep English and Simplified Chinese UI and guides in sync. Check System, Light and Dark themes, narrow screens and saved preferences. Preserve player-defined names. English UI does not imply support for another game server.
- Keep inventories separate. Verify character identity, match routes unambiguously and check the age of every selected member before party export. Never silently substitute stale data. Warn when presets are shared.
- Keep the game read-only. Drafts and highlighting are allowed. Never automate game actions or submit changes to the game server. Only hand off selected simulation data to LayU after a user action.
- Use fictional fixtures and screenshots. Keep the public route library empty. Exclude real names, IDs, exports, personal builds, local paths, credentials and browser data from commits, logs and PRs. Explain any site or permission change in the PR.
