<!---
    NOTE: DO NOT DELETE ANY COMMENTS OR SECTIONS OF THIS TEMPLATE.
    THEY ARE IMPORTANT FOR THE MAINTAINERS.
    IT IS OKAY TO LEAVE SECTIONS EMPTY AND BOXES UNCHECKED IF THEY DO NOT APPLY TO YOUR PR.
--->

## Description
<!--- Please include a summary of the changes. --->

The Troubleshooting log search filters individual lines before parsing log entries. Searching for a continuation line can lose the enclosing timestamp, severity, and other continuation lines.

- Parse complete timestamp-prefixed records before filtering, preserving their original indices and all continuation lines.
- Add an optional severity filter combined with the existing case-insensitive text search.
- Keep the full matching records when copying logs and reset warning/error navigation when filters change.
- Add a parser unit test suite and a Vue component regression test.


### Screenshot
<!--- Include screenshots if the changes are UI-related. --->

A production-bundle Chromium screenshot using a localhost mock API is available locally but not attached here. With text `device` and severity Warning selected, the timestamp, severity, matching text and remaining continuation line are retained.


### Issues Fixed or Closed
<!--- If this PR fixes or closes any issues, please list them here. --->
<!--- Close issue example: `- Closes #1` --->
<!--- Fix bug issue example: `- Fixes #2` --->
<!--- Resolve issue example: `- Resolves #3` --->

No related issue number claimed.


#### Roadmap Issues
<!--- If this PR solves any roadmap issues (https://github.com/LizardByte/roadmap/issues), please list them here. --->
<!--- e.g. `- Closes https://github.com/LizardByte/roadmap/issues/1` --->


## Testing
<!--- Describe the tests added or updated, the commands/checks run, and their results. --->
<!--- For bug fixes, include a regression test that fails without the fix and passes with it. --->
<!--- If automated tests are not applicable or are impractical, explain why and describe any manual validation. --->
<!--- Mention any relevant tests or checks you could not run. --->

- `npm ci --no-fund --no-audit`: PASS using the upstream pinned lockfile.
- `npx vitest run tests/web/log_entries.test.js tests/web/Troubleshooting.test.js --coverage --coverage.include=src_assets/common/assets/web/log_entries.js --maxWorkers=2`: 18/18 PASS; 100% coverage of the new helper (statements, branches, functions, lines).
- Regression against the unpatched component: FAIL as expected at the missing Warning entry assertion.
- `npm test -- --maxWorkers=2`: 347/347 PASS across 17 web test files.
- `npm run build`: production Vite Web UI build PASS.
- Chromium against the production bundle with local mock API: complete continuation lines, combined filters, exact clipboard, empty intersection and reset PASS.

Validation used upstream commit `cb33df7c0284853cf0746453b67dec1a01922236`. On 1 January 2027 the five fork blobs were verified byte-for-byte against the tested files; the three preexisting upstream blobs were unchanged and the two new paths absent at master `2154659d54ff1ae3a5c12e7e0b9bab53403d9601`. This does not claim remote CI or native runtime validation. The native binary and real stream were not validated; an isolated release-package launch was blocked by a missing runtime dependency.


## Type of Change
<!--- Select the type of change your PR introduces. You can select multiple types. --->
- [x] **feat**: New feature (non-breaking change which adds functionality)
- [x] **fix**: Bug fix (non-breaking change which fixes an issue)
- [ ] **docs**: Documentation only changes
- [ ] **style**: Changes that do not affect the meaning of the code (white-space, formatting, missing semicolons, etc.)
- [ ] **refactor**: Code change that neither fixes a bug nor adds a feature
- [ ] **perf**: Code change that improves performance
- [x] **test**: Adding missing tests or correcting existing tests
- [ ] **build**: Changes that affect the build system or external dependencies
- [ ] **ci**: Changes to CI configuration files and scripts
- [ ] **chore**: Other changes that don't modify src or test files
- [ ] **revert**: Reverts a previous commit
- [ ] **BREAKING CHANGE**: Introduces a breaking change (can be combined with any type above)


## Checklist
<!--- Please check all applicable boxes. If a box does not apply, leave it unchecked. --->
- [x] Code follows the style guidelines of this project
- [x] Code has been self-reviewed
- [x] Code has been commented, particularly in hard-to-understand areas
- [x] Code docstring/documentation-blocks for new or existing methods/components have been added or updated
- [x] Tests have been added or updated for new or modified functionality, including regression tests for bug fixes

### AI Usage
<!--- Check the box if AI tools were used while preparing this PR; otherwise, leave it unchecked. --->
See our [AI usage policy](https://docs.lizardbyte.dev/latest/developers/contributing.html#ai-usage).

- [x] AI tools were used while preparing this PR

<!--- You may optionally describe how AI helped. --->


AI assisted with bug reproduction, implementation, regression tests, and validation.

> This PR draft was generated with ChatGPT (GPT-6.2; reasoning level not disclosed by the runtime).
