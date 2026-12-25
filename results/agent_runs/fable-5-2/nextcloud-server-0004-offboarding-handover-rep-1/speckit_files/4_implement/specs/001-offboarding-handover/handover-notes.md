# Hand-over Notes: Offboarding and Handover

**Feature**: `001-offboarding-handover` | **Written for**: the human contributor | **Task**: T159 (with the results asked for by T154, T156, T157 and T158)

Nothing in this note has been reported, posted or committed by the agent. The working tree holds all changes, uncommitted.

## 1. Before anything is submitted

- **Open a discussion ticket first.** `AGENTS.md` asks for one for a feature of this size; the dompdf dependency also needs maintainer agreement.
- **Do not submit this as one pull request.** The change is about 30,000 lines. Split it along the ten delivery slices of [plan.md](./plan.md) and the slice table in [tasks.md](./tasks.md).
- **Each pull request** needs the AI disclosure, the `Assisted-by` trailer on every commit and your own `Signed-off-by` (`git commit -s`). The agent added no sign-off.
- **Test it yourself on a live instance.** The agent's runs below support your testing and do not replace it.
- **Compiled front-end assets are not in the working tree.** Run `npm ci && npm run build` and commit the resulting `dist/` files with the slice they belong to. The build was run once and succeeded; its output was removed again because it re-hashed shared chunks of other apps.

## 2. Manual security review (AGENTS.md "Security")

Please read these files line by line. Access control and authentication code written with AI help must be verified by a human.

| File | What to verify |
|---|---|
| `apps/offboarding/lib/Controller/HrEventController.php` | Public, unauthenticated endpoint. Signature is checked on the raw body before anything is parsed or stored; body size limit; brute-force and rate limits; the same answer for an unknown connector and a bad signature; nothing from the body is logged. |
| `apps/offboarding/lib/Hr/` | `SignatureVerifier` (constant-time comparison, timestamp window, replay of event IDs), `FieldMapper` and `AccountMatcher` (no account enumeration through answers), `CallbackSender` (only approved destinations, no redirects, no local addresses, secret never in a log or delivery-log row), `EventProcessor` (a connector can act only on plans it may touch). |
| `apps/offboarding/lib/Cutoff/Step/Disable.php` | Order of disabling, token invalidation and remote wipe; that a retry cannot re-enable or skip anything; that app passwords stop working. |
| `apps/offboarding/lib/Service/PlanAuthorizationService.php` | The only place that decides who may see or change a plan. Check every role (instance admin, delegated offboarding admin, group admin, team lead, leaver, successor, connector, occ) and that "not visible" is answered as 404 by the controllers. |
| `apps/offboarding/lib/Listener/PreviewShareListener.php` | Shares created from a preview are capped at read, limited to the allowed share types, and cannot be widened by a later update. |

Also worth a careful look, although T159 does not name them:

- `apps/offboarding/lib/Mount/` — the read-only preview and the exclusion of personal folders are enforced by storage wrappers; a gap here exposes a leaver's personal files.
- `apps/offboarding/lib/Report/PdfRenderer.php` — dompdf runs with remote resources, PHP and JavaScript off and a chroot to an empty folder; every value is escaped.
- `apps/files/lib/Service/OwnershipTransferService.php` — shared with `occ files:transfer-ownership`.

If you find a vulnerability, report it through HackerOne, not as a GitHub issue.

## 3. Decisions the agent took that need your confirmation

1. **dompdf (T066)**: `dompdf/dompdf` 3.1.6 was checked on Packagist (LGPL-2.1) and added to the **working tree of the `3rdparty` submodule**, uncommitted: `composer.json`, `composer.lock`, `composer/*`, `dompdf/`, `sabberworm/`. It pulls `dompdf/php-font-lib` 1.0.2, `dompdf/php-svg-lib` 1.0.2 and, beyond what the task listed, `sabberworm/php-css-parser` 9.5.0; `masterminds/html5` was already there. This is the content for a pull request to `nextcloud/3rdparty`, which is yours to open after maintainers agree. Without the library the PDF endpoint answers 501 and everything else works.
2. **Out-of-office end date** is `9999-12-30`, not `9999-12-31` as research 2 planned: the calendar event the `dav` app derives ends one day later, and year 10000 is rejected.
3. **`RunCutoff` and `ProcessHrEvent` are not declared in `info.xml`** although T060 and T135 say so. They are queued jobs with an argument; declaring them would run them once without one. Only the three timed jobs are declared.
4. **Reading shares of a disabled account**: the cutoff disables the leaver first, so later steps read the leaver's shares with `onlyValid: false`, including one call in `OwnershipTransferService::restoreOutgoingShares()` that only the new deferred path uses.
5. **Password confirmation** is also required for saving and deleting notes and for marking and unmarking personal folders, which is stricter than [contracts/ocs-api.md](./contracts/ocs-api.md).
6. **The personal settings section is shown to successors and plan creators too** (decision 3 in tasks.md, still to be confirmed by the spec owner).
7. **Provider presets** for Personio, Workday and BambooHR in the connector form are field-mapping guesses and were not checked against those products.

## 4. Known gaps and limitations

- **Oracle**: the unique index on (`connector_id`, `event_id`) in the event table has a nullable `event_id`; behaviour with several NULL rows was not tested on Oracle. MySQL/MariaDB and Oracle were not run at all.
- **Retry with a new successor** records an activity but sends the new successor no notification.
- **Deleted leaver account**: a plan in `executing` or `failed` stays open and blocks a re-created account with the same user ID. `/plans` and `/plans/mine` show closed plans of an earlier account with the same ID.
- **`PlanFormatter`** hides the plan message from an offboarding admin once the leaver account is gone.
- **Sidebar note tab** is offered for any read-only folder of another owner; the server decides whether there is a note.
- **Preview shares** are not re-created if a preview disappears and comes back (successor changed and changed back).
- **Old incoming share rows** addressed to the disabled leaver stay in the share table after the share was moved to the successor.
- **Audit lines** are written only when `admin_audit` is enabled.
- **PDF fonts**: the bundled DejaVu fonts have no CJK glyphs and dompdf does not shape Arabic; see research item 7 below.
- **Telemetry (FR-059)**: only `occ offboarding:plans:list --stats`; the survey category belongs to another repository.

## 5. What was run, and the results

Environment: PHP 8.3.8 in the Nextcloud CI container, this checkout (Nextcloud 36 dev), local primary storage.

| Check | Result |
|---|---|
| PHPUnit `apps/offboarding/tests`, SQLite | 828 tests, 3880 assertions, 1 skipped (the "library missing" case, because dompdf is present) |
| PHPUnit `apps/offboarding/tests`, PostgreSQL 16 (T154) | passed (827 tests at that time; later changes did not touch `lib/Db/`) |
| PHPUnit `apps/files/tests/Service/OwnershipTransferServiceTest.php` | 9 tests passed; 1 warning that comes from core `Mount/Manager.php` |
| Behat `build/integration/offboarding_features` (SQLite) | 38 scenarios, 990 steps, all passed |
| php-cs-fixer | clean for all hand-written files |
| Psalm | no finding in the feature's files; run in a container without the ldap, imagick, gd and ftp extensions, so findings elsewhere are noise from that |
| OpenAPI | app specs generated without errors, root `openapi.json` merged |
| Vitest `apps/offboarding` | 12 files, 46 tests passed |
| ESLint, Stylelint | clean |
| `npm run build` | succeeded |
| Playwright `tests/playwright/e2e/offboarding/` | **not run** (no browser in this environment) |
| Translation check (T155) | user-visible strings go through `t()`/`n()`; none embeds a folder name or secret |

### FR-060 (T156)

`occ files:transfer-ownership` on the live instance: full transfer and `--path` transfer succeed, a user share is re-owned and readable, an unknown user gives the usual error, options and help are unchanged. The existing unit test of `transfer()` passes unchanged. The personal *Transfer ownership* setting was not clicked through in a browser.

### Research items to verify (T157)

| # | Item | Result |
|---|---|---|
| 1 | Remote wipe after disable | Verified: the wipe check answers `{"wipe":true}` after cutoff; the app password gets 401. |
| 2 | Far-future out-of-office date | `9999-12-31` fails, `9999-12-30` works (decision 2). How clients display it: not verified. |
| 3 | Mount refresh without re-login | Verified. |
| 4 | Clients treat the preview as read-only | Server side verified (`RMG` permissions, writes get 403). Desktop and mobile clients: not verified. |
| 5 | Server-side encryption with per-user keys | **Not verified.** |
| 6 | Preview shares capped at read | Verified for user and group shares, also after a permission update. |
| 7 | dompdf with right-to-left and CJK names | **Not verified visually.** A real PDF is produced in the unit test with the hardened options. |
| 8 | File IDs and link tokens unchanged | Verified on local storage. Object storage: not verified. |

### Quickstart scenarios (T158)

Run on SQLite through Behat or by hand: plan lifecycle, preview, personal folders and notes, cutoff (also scheduled through `cron.php`), roles, HR connector including callbacks, refused destinations, unmatched and held events, rotate, pause and delete, and administration. On PostgreSQL only the unit tests were run, not the scenarios.

Not verified live: notifications and e-mails (no notifications app, no mail server), the PDF download endpoint, everything in the browser, and the reshare-request and incoming-share-withdraw actions (unit tests only).

### Bugs found by the live run and fixed

All have a unit test.

- `AuditService`: placeholder style made `admin_audit` throw, so audited actions answered 500 when it was enabled.
- `PreviewShareMountListener`: threw on combined group shares and broke the recipient's file listing.
- `PersonalFolderService::getShares()`: answered 500 and missed shares of a disabled leaver.
- `Cutoff\Step\OutOfOffice`: failed on the far-future date.
- `TransferShares`, `IncomingShares` and the deferred share restore: did not find shares of the disabled leaver, so shares did not continue.

## 6. How to test it yourself

1. `git submodule update --init`, then keep the uncommitted dompdf change in `3rdparty` (or expect 501 for the PDF).
2. `npm ci && npm run build`.
3. Install a fresh instance; the app is enabled by default. Set up system cron (the setup check "Offboarding on time" warns otherwise).
4. Follow [quickstart.md](./quickstart.md) scenario by scenario, at least on SQLite and PostgreSQL.
5. `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests` and `cd build/integration && ./run.sh offboarding_features/`.
