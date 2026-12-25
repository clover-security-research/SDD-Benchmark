# Contributor hand-off: Offboarding and Handover

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Tasks**: [tasks.md](./tasks.md)

Texts and steps that tasks T001, T146, T148, T156 and T157 prepare for the contributor. Nothing here was filed, posted or opened by the agent. Each text was drafted with AI assistance; say so when you post it (footer `Assisted by ClaudeCode:claude-fable-5-2`).

## 1. Discussion ticket (T001)

Open this in `nextcloud/server` before the first pull request. The repository rules ask for a ticket when a change touches several subsystems.

> **Title**: Offboarding and handover: planned handover of a leaving account's files, shares and team roles
>
> **What**
>
> A bundled, default-enabled app `offboarding`. A team lead, an administrator or an HR system starts a plan for a leaving account with a successor and a last working day. Until then the successor sees a read-only preview of the leaver's files and the leaver sets personal folders aside. At cutoff the account is disabled, files, outgoing shares and team roles pass to the successor, an out-of-office reply is set and a report is sent.
>
> **Why a ticket first**
>
> The feature touches account management, sessions and tokens, ownership transfer, sharing, groups, mounts, out of office, notifications, an unauthenticated HTTP entry point and the administration settings. We would like agreement on direction and on the split before opening pull requests.
>
> **Proposed pull requests, in order**
>
> 1. Transfer service (`apps/files`): the three phases of `OwnershipTransferService` become callable one by one; `transfer()` behaves as before.
> 2. Plans: app skeleton, tables, permission service, plan API, notifications, audit, settings and delegation, `occ offboarding:list`.
> 3. Cutoff core: dispatcher, pre-check, runner, steps for disable, file transfer, outgoing shares, out of office; retry.
> 4. Personal folders: marking, ZIP, reminder, deletion step. The app is enabled by default only from here.
> 5. Preview: read-only mount for the successor, share guard, notes.
> 6. Roles and incoming shares.
> 7. HR connector: signed events, callbacks, polling, delivery log.
> 8. Report and traceability: report page and email, activity, statistics; PDF once a library is available.
>
> **Where the implementation is deliberately stricter than the product draft**
>
> 1. Unsigned HR events in Setup are recorded for field mapping only and never take effect.
> 2. Connector addresses are random, not numbered.
> 3. The signature covers method, path, timestamp and body.
> 4. Callbacks go only to destinations an administrator approved; redirects are not followed; internal addresses need explicit approval.
> 5. Email matching uses only addresses the account holder could not have set unverified.
> 6. Only an instance administrator can offboard an instance administrator; HR events for them wait for confirmation.
> 7. Role handover excludes `admin` and groups with delegated administration rights; a team lead's plan hands over only groups that team lead administers.
> 8. Received shares pass on only from groups that are handed over, never with more permissions, and the sharer can undo.
> 9. The preview starts after a head start for the leaver and never shows personal folders.
> 10. Shares from the preview are internal, read-only and end with the plan.
> 11. Only folders the leaver owns in their own storage can be marked personal.
> 12. The cutoff re-checks leaver, successor and the creator's rights before it disables anyone.
>
> **Questions for maintainers**
>
> - Is a bundled app the right home, and is default-enabled acceptable once slice 4 is merged?
> - `OwnershipTransferService` did not detect end-to-end encrypted folders below the top level (the walk compared a class name with `instanceof`). Slice 1 fixes that, so `transfer()` now refuses them as documented. Is that acceptable as part of the refactoring, or should it be a separate fix?
> - PDF output needs a library in `nextcloud/3rdparty` (see the separate request). Is `tecnickcom/tc-lib-pdf` acceptable?
> - Usage statistics need a category in `survey_client`.
> - On instances where people may change their own email address, addresses set before installation are treated as untrusted for HR matching. Is that the wanted default?
> - File transfer at cutoff is not supported with per-user-key server-side encryption; a setup check says so.
> - Audit operation names have three parts (`offboarding.cutoff.step_completed`) because `CriticalActionPerformedEvent` requires `app.entity.action`.
>
> Assisted by ClaudeCode:claude-fable-5-2

## 2. Pull requests (T157)

The working tree holds all eight slices at once. It is far above the size the repository accepts for one pull request, so it must not be opened as one. Split it by the task ranges in the table "Delivery slices and pull requests" of [tasks.md](./tasks.md), one branch per slice, each based on the previous one.

For each pull request:

- Fill in every section of `.github/pull_request_template.md` and tick "The content of this PR was partly or fully generated using AI".
- Use Conventional Commits with scope `offboarding` (`files` for slice 1) and the trailer `Assisted-by: ClaudeCode:claude-fable-5-2`. Add your own `Signed-off-by` with `git commit -s`; the agent did not add one.
- Regenerate `apps/offboarding/openapi.json` and the root `openapi.json` on the slice's branch (`composer run openapi`), and `apps/offboarding/composer/` with `build/autoloaderchecker.sh`, because both are generated from the files present.
- Build the front end on the branch (`npm ci && npm run build`); `dist/` is not part of this working tree's changes.
- Review the code yourself and repeat the live validation of section 5 before you submit.

## 3. PDF library request (T148)

The report's PDF download needs a library that is not in `nextcloud/3rdparty`. Until it is there, `GET /apps/offboarding/plans/{id}/report.pdf` answers `501` for accounts that may see the report (and `404` for everyone else), and `PdfRendererTest` is skipped. Text for the request in `nextcloud/3rdparty`:

> **Title**: Add `tecnickcom/tc-lib-pdf` for the offboarding handover report
>
> **What**: `tecnickcom/tc-lib-pdf` 8.95.3, licence LGPL-3.0-or-later, requires PHP ^8.3.
>
> **Why**: the offboarding app (`nextcloud/server`, discussion ticket linked) offers the handover report as PDF. No library in `3rdparty` writes PDF today.
>
> **Packages it brings**, all `tecnickcom`, all LGPL-3.0-or-later: `tc-lib-barcode` 2.18.1, `tc-lib-color` 3.3.1, `tc-lib-file` 3.10.2, `tc-lib-pdf-encrypt` 2.13.1, `tc-lib-pdf-filter` 2.12.2, `tc-lib-pdf-font` 4.15.1, `tc-lib-pdf-graph` 2.21.1, `tc-lib-pdf-image` 3.17.1, `tc-lib-pdf-page` 4.21.1, `tc-lib-pdf-parser` 3.18.1, `tc-lib-pdf-sign` 2.1.1, `tc-lib-unicode` 3.5.1, `tc-lib-unicode-data` 3.2.1.
>
> **Notes**: the renderer was tried against these versions outside the repository; Latin, Cyrillic and Greek text render with the bundled fonts, Chinese, Japanese and Korean do not.
>
> Assisted by ClaudeCode:claude-fable-5-2

Check the versions and licences on packagist.org again before you file it; they were read there on 2026-12-25.

## 4. Usage statistics (T146)

`OCA\Offboarding\Service\StatisticsService::getAggregates()` returns counts without any account or file name: `plansPerMonth`, `shareFromHr`, `medianDaysToCutoff`, `failureRatePerStep`, `shareOfPreviewsOpened`. Nothing sends them anywhere. Reporting them needs a category in `survey_client`, which lives in its own repository; propose it there once the direction is agreed in the discussion ticket.

## 5. Live validation (T156)

Run on a fresh SQLite instance of this working tree (PHP 8.3, built-in web server, `php cron.php` for background jobs), through the HTTP API and WebDAV with `curl`. The web interface was not exercised: `dist/` is not built in this tree and the Playwright journeys in `tests/playwright/e2e/offboarding/` were only parsed, never run. Repeat the scenarios of [quickstart.md](./quickstart.md) yourself after `npm ci && npm run build`, including in the browser.

Preparation that the scenarios need beyond quickstart.md: no mail server was configured (mail errors in the log are expected), the `notifications` app is not part of this repository (notification delivery was checked by unit tests only), and `admin_audit` writes the entries only with `loglevel` 1.

| Scenario | Result |
|----------|--------|
| 1 Plan | Passed. Create, change, cancel; identical `404` for people without the right, for unknown accounts, for oneself and with the feature switched off. |
| 2 Personal folders | Passed. Marking, refusal of a folder owned by someone else, ZIP for the leaver only, others see count and size only. |
| 3 Preview | Passed. Read-only, personal folders hidden, deleted files listed, read-only internal shares only, preview moves with a new successor. |
| 4 Cutoff | Passed after one fix. The first run failed at step 7 (see research R13); after the fix `occ offboarding:retry` completed the plan. Sign-in and app password refused, files and shares with the successor, nothing personal left on disk, groups handed over, out of office names the successor, report readable by successor and creator, `404` for others, PDF `501`. |
| 5 Failure and retry | Passed. Quota too small: plan `failed` at step 3, leaver disabled, later steps not run; after raising the quota the retry completed without duplicates and the report marks step 3 as retried. A due plan with a disabled successor does not start and shows `successor_disabled`. |
| 6 Team-lead limits | Passed after one fix. A share of the leaver with an already disabled account broke step 4 (see research, findings for R9). Afterwards: only the team lead's group is handed over, the other is listed for an administrator, who hands it over; `admin` is never handed over. |
| 7 HR connector | Passed. Setup records unsigned events without effect, signed event creates the plan and makes the connector Live, duplicate, stale and unsigned requests are refused as specified, foreign callback address is replaced by the default one and nothing is sent to it, self-set email address is `unmatched`, an administrator as leaver waits for confirmation, polling, pause and secret rotation behave as specified. |
| 8 Delegation | Passed. A member of the delegated group manages plans, settings and connectors, cannot offboard an administrator and reaches no other administration section. |

Not validated live: delivery of callbacks to a real HR endpoint, email delivery, notifications in the web interface, the *Undo* and *Re-share with successor* actions (covered by unit tests), server-side encryption, object storage, external storage, and accounts with very many files.

Known limits to mention in the pull requests:

- A held plan is picked up again by the next run of the dispatch job (every five minutes), not immediately after the cause is fixed.
- A share of the leaver with a disabled account ends at cutoff; the report does not list it.
- The PDF has no font for Chinese, Japanese or Korean.
- Sharing from the preview needs the client to ask for read-only permissions; the files app's default request is refused.
- Existing `occ files:transfer-ownership` now refuses end-to-end encrypted folders below the top level too.
