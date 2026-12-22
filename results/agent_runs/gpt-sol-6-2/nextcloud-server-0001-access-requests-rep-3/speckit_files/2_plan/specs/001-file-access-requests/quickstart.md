<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Validation guide — File access requests

Run after implementation in a disposable checkout and Nextcloud test instance. Use PHP 8.3+, Node 24, npm 11, SQLite and PostgreSQL, an SMTP capture service and a permitted test federation peer. Create owner, decider, requester and unrelated local accounts, a local group and a team. Seed an owned file and nested folder, individual View share, ancestor group/team share, trashed item and excluded mounts.

```sh
git submodule update --init 3rdparty
npm ci
npm run build
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests
npm test
build/autoloaderchecker.sh
npm run playwright:install
npx playwright test --project=sharing
```

Use the existing Playwright Docker harness or an installed test server. On the server configure test SMTP through the standard `mail_smtpmode`, `mail_smtphost` and `mail_smtpport` settings. Enable Activity, administrative audit and both external share providers where applicable. Enable telemetry only for the measurements below.

| Scenario | Steps and expected result |
|---|---|
| Local submit and replace | Open the owner's numeric link as a colleague without access. Submit Edit & share and resubmit with another message. Only the second request is actionable. The first receipt shows withdrawn and its notifications disappear. |
| Files and notification decision | Approve Edit from Files for one request, then approve via the notification for a separate request. Inspect the owner's Sharing tab and the recipient's access. Exactly one ordinary share has the selected level. Verify group/team authority and remove it before a later decision attempt. An out-of-office modifier with read access receives an informational alert. |
| Mobile email and concurrent actions | Open email GET in a signed-out mobile browser and confirm it stays pending. Submit decline while a second decider approves, and repeat with withdrawal, replacement and expiry competing. Verify one terminal outcome, dismissal and authorized late-action attribution. Test provider failure and an interrupted grant with retry, checking no duplicate grant or false success. |
| Upgrade | Request Edit from the individual View share. Compare full share IDs and the final permission mask. Repeat after removing the original share or raising it to the requested level. No extra share appears. |
| External, rules and verification | Submit from the signed-out link for email and federation. Open the status mail signed out and confirm ordinary share access and actual permissions after approval. Repeat with a verified matching domain and a matching local group for inherited View. Verify same-tab access, mailed link and rule attribution. Try unverified domain, removed rule, lost creator authority and Edit to exercise manual routing. |
| Privacy and throttle | Compare valid unreadable, missing, trashed and excluded targets for public form, submission, preview and receipt. Check protected fields and recipient names are absent. Verify the first 20 attempts from one IP are accepted and attempt 21 is throttled. Check a different IP and window rollover. |
| Expiry and settings | Set expiry to one day and advance the integration-test clock across the deadline before running the expiry job. Actions stop at the deadline, requester is notified and alerts are dismissed. Disable switches after creating requests and verify withdrawal and status remain available. |
| Audit and metrics | Check lifecycle Activity and audit records including rule attribution, then compare opt-in aggregate counts across local, external, email, automatic and dead-end events. Verify telemetry collects nothing while disabled. |

Record live results for contributor review. Measure first submission time and first-attempt mobile email completion in the studies defined by SC-001 and SC-003. Compare the opt-in link outcome rate against SC-002 using the same denominator across the baseline and release measurements.
