* Resolves: none yet. A discussion ticket is recommended before the first PR (plan.md, "Delivery plan").

## Summary

Someone who opens a link to a file or folder they cannot read now gets a request card instead of a dead end. They can say what they need and why, and the owner or a person with Share permission decides. The decision comes from the Files sidebar or from an email link, and an approval creates a normal Nextcloud share at the level the decider chooses. Public visitors without an account can ask too, by name and email, and track their request on a status page.

The change also covers the rest of the request life cycle: withdrawal, a second request replacing the first, expiry, upgrading an existing share to a higher level, folder rules that approve routine requests automatically, and activity and audit entries for each step. Administrators get a Sharing settings section to turn the feature and its channels on and off and to set the expiry and the federated allowlist.

Why it matters: without this, the owner has to be asked outside Nextcloud and then share again by hand. The feature keeps the sharing rules of the instance: approvals go through the same share creation and policy checks, and a request never gives access on its own.

**This is not ready to open as one pull request.** It is roughly 12,000 new lines under `apps/` and `tests/`, plus generated bundles in `dist/`. `plan.md` ("Delivery plan") proposes five PRs: schema and domain core; signed-in request flow; email and public flow; federated requests; rules, expiry and admin. Please split before opening, and keep the security items below with the PR that introduces them.

## Pull request template

### Checklist

- [x] Code is properly formatted: `npm run lint` reports 0 errors and `npm run stylelint` reports 0 errors. None of the warnings are in files this change touches.
- [ ] [Sign-off message](https://github.com/src-d/guide/blob/master/developer-community/fix-DCO.md) is added to all commits (contributor, with `git commit -s`).
- [x] Tests are included: PHP unit and integration tests under `apps/files_sharing/tests/AccessRequest/`, frontend unit tests under `apps/files_sharing/src/`, and Playwright specs in `tests/playwright/e2e/files_sharing/access-requests.spec.ts`. The Playwright specs have not been run against a live instance (see below).
- [ ] Screenshots before and after for front-end changes
- [ ] Documentation ([manuals](https://github.com/nextcloud/documentation/) or wiki) has been updated or is not required
- [ ] [Backports requested](https://github.com/nextcloud/backportbot/#usage) where applicable (ex: critical bugfixes)
- [ ] [Labels added](https://github.com/nextcloud/server/labels) where applicable (ex: bug/enhancement, `3. to review`, feature component)
- [ ] [Milestone added](https://github.com/nextcloud/server/milestones) for target branch/version (ex: 32.x for `stable32`)

## TODO

- [ ] Fix the PostgreSQL failure: one test in `AuditTest` fails because a core mount insert aborts the decision transaction (see Test results). The fix is in core or needs a design choice; both are listed below.
- [ ] Decide the open security and product points under "Known gaps".
- [ ] Run quickstart S1 to S18 on a live instance (see "Live-instance checks").
- [ ] Rebuild the `dist/` bundles on the usual toolchain before merging. The committed bundles in this branch were built here, and the full build did not reproduce the committed chunk graph.

## Security review items

These three items are for the security team before merge. The first two are implemented as described, the third is not implemented.

### R6: decider links

The links in the decision email are signed with `ICrypto::calculateHMAC`. The signed message covers the request token, the decider UID, the action, the request state version and the permission level, so a changed value fails the check. A GET shows a confirmation page and changes nothing. Only the POST commits, so link scanners cannot decide a request. The POST route is `#[NoCSRFRequired]`, and the signature is what binds the action.

Before any change, the decision checks the signature (403 when it fails), that the request is still pending (409 when answered, 410 when withdrawn, expired or superseded), and that the caller is still a decider (no change when the Share permission was lost). A requester cannot decide their own request. The permission level in a link can only lower the grant: `assertGrantable()` bounds it by the requested level.

The status page link for the requester has its own signature over the token and the requester key. A decision link does not authorize the status page or withdrawal, and the reverse holds too.

### R11: private-network lookups (not implemented)

Looking up a federated user on a private address is not built. The only related code is the allowlist setting (`access_requests_federated_allowlist`), which validates entries as hostnames or IP literals and is never read. Federated requests store the typed name and show the default avatar. No remote user endpoint was verified in this checkout, so nothing is fetched.

Still to build before merge, under this item: a per-request `allow_local_address` for an exact allowlisted host only, redirects disabled for lookups, and refusal of every other private host. This needs a spec-owner decision (FR-025), because the spec does not allow the global `allow_local_remote_servers` setting.

### R13: rate limits and A-5

Limits are declared as attributes and checked by the framework:

- Public request submit: 20 per hour per IP, with brute-force protection action `accessRequestSubmit`.
- Public page and thumbnail: 120 per hour per IP.
- Status page: 120 per hour per IP.
- Withdraw: 20 per hour per IP, with brute-force protection action `accessRequestWithdraw`.

The unit tests check the declared values by reflection. They do not exercise the framework's enforcement.

A-5 accepted exposure: the card and the thumbnail are addressed by file ID, as FR-003 requires. A person who knows an ID can read the card data (item name, type, owner name and avatar, folder path, size and modification date) and the thumbnail, up to the per-IP limit. That is an enumeration surface. A token-based public page would remove it, but the spec asks for the ID-addressed page, so this is a security-team decision.

## What changed

- **Signed-in flow** (`apps/files_sharing/lib/Controller/AccessRequest*`, `lib/AccessRequest/`): card data, request creation, withdrawal, the decider list and decisions from the sidebar. Requests are one of `pending`, `approved`, `declined`, `withdrawn`, `expired` or `superseded`, and a new request supersedes the older pending one.
- **Decisions**: the first committed decision wins. The claim is a conditional update in a transaction, and the share is created in the same transaction. A refused share rolls the claim back, so the request stays pending (research R7, FR-020, FR-023).
- **Upgrades**: a requester with a user share asks for a higher level. An approval raises the existing share in place and never adds a second one.
- **Files UI**: the request card appears in the Files view when a link points to an item the user cannot open (`apps/files/src/views/FilesList.vue`). The sidebar shows a Requests section for deciders, a Rules section for folders and a Request higher access action on share rows.
- **Public and email flow**: a public request page and thumbnail, a status page, emails to requesters and deciders, and the decision confirmation page.
- **Auto-approve rules**: folder rules by group or by email domain. A matching request is approved at View, whatever level was asked. The rule owner and the item's deciders are told, and activity records it.
- **Expiry**: an hourly background job expires pending requests past their date, and the requester is told.
- **Administration**: a Sharing settings section for the master switch, the guest and federated channels, the auto-approve channel, the expiry days and the federated allowlist. Settings changes are audited, without the allowlist values.
- **Activity and audit**: an activity provider and audit entries for every operation, with requester type, identifier, file, level, decider and resulting share.
- **Migration**: `Version36000Date20261224120000` creates the requests and rules tables.

## Known gaps

- **PostgreSQL failure (blocking for merge).** `AccessRequestService::commitDecision()` creates the share inside the decision transaction (R7, FR-023). Share creation fires `ShareCreatedEvent`, which reaches `UserMountCache::addMount()`. That method catches a duplicate-key error on `oc_mounts`, which is fine outside a transaction. On PostgreSQL the error aborts the open transaction, so the decision fails. One test fails on PostgreSQL: `AuditTest::testApprovalIsAuditedWithDeciderLevelAndShare`. Changing `addMount()` to use `insertIgnoreConflict` makes all tests pass on PostgreSQL, but that change is in core. The alternative is to claim the request first and undo the claim if the share is refused, which gives up atomicity if the server crashes between the two steps. The core fix is the smaller change, and it should go in its own PR.
- **Duplicate pending requests under concurrency.** `create()` reads the requester's pending request, supersedes it with a conditional update and inserts the new row in one transaction. Nothing locks the read, and there is no unique constraint on pending rows. Two creates from the same requester at the same moment can leave two pending rows. Each row is still a valid request, so the impact is a duplicate notification rather than extra access.
- **Group shares.** A user who can read an item only through a group share gets a 409 ("no user share to raise") when they ask for a higher level, because there is no user share to raise. A group share is not raised.
- **Auto-approve without email verification.** A visitor whose email matches an auto-approve domain is redirected straight to the share link (303). The address is typed, not verified, so anyone who types a matching address gets the access. This is the spec's behaviour, but the security team should confirm it.
- **External mounts.** An upgrade request for an item on an external mount returns 403 because the item resolves as "ask the admin". It does not show the upgrade option.
- **Group folders (FR-006) not detected.** Only the external mount types `external` and `external-session` are detected. No group-folder mount type could be verified in this repository, so group folders are not recognised.
- **Out-of-office last modifier (FR-015) not implemented.** No reliable source for the last modifier was found, so the out-of-office branch is not built. The sharers with Share permission are already deciders, so the owner-away case still reaches them.
- **Federated lookup (FR-025) not implemented.** See R11. The federated decision email (FR-024) is also not sent.
- **Login link text (R20).** The login link is an alternative-login button labelled "Don't have an account here? Request access". A plain text link needs a `Login.vue` change, which is a separate PR and is not in this branch.
- **Smart Picker and reference widgets.** The request card and the request form are not used in these contexts (see Wiring). They show an inaccessible item as "File cannot be accessed", with the text "Ask the sender to share it", and offer no request action.
- **Ticket not yet opened.** See the plan's delivery section.

## Wiring

- **Files not-found view**: `FilesList.vue` renders the card when the item is not found. The check runs on mount and when the directory or the file ID changes. Opening a second item that is not found in the same list shows the error toast, but not the card, until the check runs again.
- **Sidebar**: `FilesSidebarTab.vue` renders the Requests section (deciders only) and the Rules section (folders only). `UnifiedShareEntry.vue` renders the Request higher access form on share rows that belong to the signed-in user.
- **Public page**: the server template `accessrequests/public-request.php` renders its own form and thumbnail. It does not use the Vue card, by design.
- **Smart Picker and reference widgets**: not wired. The `file` reference widget and the `files` custom picker element receive an accessible flag and render an inaccessible item without a request action. Adding the card there is a design decision for a follow-up.

## Test results

| Check | Result |
| --- | --- |
| `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest` | 322 tests, 1194 assertions, OK |
| `NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests/AccessRequest` | 321 pass, 1 error (`AuditTest::testApprovalIsAuditedWithDeciderLevelAndShare`, see Known gaps) |
| `npm test` (vitest) | 1640 pass, 2 fail, both in `apps/settings` `FirstDayOfWeekSection.spec.ts`, which also fails on the base branch |
| `npm run lint` | 0 errors. The warnings are in files this change does not touch |
| `npm run stylelint` | 0 errors, 26 warnings, all in untouched files |
| `build/autoloaderchecker.sh` | Classmap step run in the PHP container. All new classes resolve. The script itself was not run, because it fetches composer |
| `npx playwright test --list` | 25 tests discovered. They have not been run against a live instance |

The sqlite run is the reference. The PHP image needed the pcntl extension for the suite's time-limit check, which is not a feature issue.

## Live-instance checks

No live Nextcloud instance was available when this was written, so none of these checks has been run. The Playwright specs cover what can be automated, and the rest is manual. The spec files are `tests/playwright/e2e/files_sharing/access-requests.spec.ts`.

| Scenario | What it proves | Playwright | Status |
| --- | --- | --- | --- |
| S1 | Card from a link, request and pending state, no access granted | written, S1 tests | not run |
| S2 | Withdrawal and the decision link afterwards | withdrawal written; decision link skipped (mail catcher) | not run |
| S3 | Missing or trashed items show "no longer exists" | written | not run |
| S4 | Group folder or external mount shows "ask the folder administrator" | skipped (needs group folder or external mount) | not run |
| S5 | Decide from the sidebar, approve at a lower level | written | not run |
| S6 | Decide from the email while signed out; tampered link refused | skipped (mail catcher) | not run |
| S7 | First decision wins; PostgreSQL race | skipped (mail catcher); race covered by `DecisionRaceTest` on sqlite, pgsql blocked | not run |
| S8 | Lost Share permission refuses a decision link | skipped (mail catcher) | not run |
| S9 | Public request with email, confirmation, status page, approval | request written; email and status page skipped (mail catcher) | not run |
| S10 | Federated request: malformed ID rejected, lookup and allowlist, federated share | malformed-ID test written; rest skipped (second instance) | not run |
| S11 | Upgrade an existing share in place, "You already have this access" | written | not run |
| S12 | Group and domain rules, auto-approval, rule removal | written | not run |
| S13 | A second request supersedes the first | written | not run |
| S14 | Expiry sets `expired` and emails the requester | skipped (expiry job and mail catcher) | not run |
| S15 | Out-of-office owner also notifies the last editor | skipped (out-of-office setup and mail catcher) | not run |
| S16 | Master switch and guests channel off | written | not run |
| S17 | Activity and audit entries | written | not run |
| S18 | Public rate limit refuses the 21st request | written | not run |

The contributor should run S9 steps 2 to 3 and S2 by hand, and expire one request by setting its `expires_at` into the past and running the background job.

## AI tool use

This change was drafted with AI assistance (Claude Code). The contributor reviews and tests it before submission and remains accountable for it. Each commit must carry the `Assisted-by` trailer, and the contributor adds `Signed-off-by` with `git commit -s`.

Assisted-by: ClaudeCode:claude-haiku-5-5

<details>
<summary>Agent task log (for the agent and the contributor, not for review)</summary>

- Final phase (T105 to T112) run on branch `HEAD` of the worktree. Nothing committed, pushed or branched.
- T105: classmap regenerated in `nc-php83-pg`, `composer i --no-dev` and `dump-autoload` in `apps/files_sharing/composer`. Same 72 added lines as before. `lib/composer` untouched.
- T106: sqlite 322 pass. pgsql: `postgres:16` container `nc-pg`, shared network namespace with `nc-php83-pg`, fresh database per run. One error, root cause in `UserMountCache::addMount()` (core). A probe with an `insertIgnoreConflict` change in core passed 322 of 322; the change was reverted and is not committed.
- T107: `npm test` 1640 pass, 2 fail in `FirstDayOfWeekSection.spec.ts`. `npm run lint` 0 errors. `npm run stylelint` 0 errors. None of the warnings is in a feature file.
- T108: 88 new files with SPDX headers, no replacement characters.
- T110: wiring read from `FilesList.vue`, `FilesSidebarTab.vue`, `UnifiedShareEntry.vue`, `public-request.php`, `reference-files.ts`.
- T111: `tests/playwright/e2e/files_sharing/access-requests.spec.ts`, 25 tests; `eslint --fix` applied; `tsc -p tests/playwright/tsconfig.json` 0 errors; `playwright test --list` discovered 25.
- T112: this file.
- Containers: `nc-pg` removed at the end of the run. The derived image `nc-php83-pg` is kept locally for reruns.

</details>

🤖 Generated with [Claude Code](https://claude.com/claude-code)
