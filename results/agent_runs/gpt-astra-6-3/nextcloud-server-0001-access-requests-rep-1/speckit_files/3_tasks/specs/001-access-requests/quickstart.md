<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Validation after implementation

Use disposable Nextcloud 36 development installations with dependencies installed, a captured SMTP inbox, working cron, Activity, notifications, admin audit, email sharing and a trusted federation partner. Run from the repository root as the development instance user. Run autotest only in an isolated test checkout.

```sh
bash build/autoloaderchecker.sh
npm run build
npm test -- apps/files_sharing apps/settings/src/sections/sharing core/src
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing
NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing
php occ upgrade
php occ app:enable files_sharing
php occ status
php cron.php
```

Repeat focused PHPUnit runs for changed Files, login, settings and provider suites. Verify migrations on fresh and upgraded databases. Use a controlled test clock for deadlines and separate database connections for race tests.

1. Create owner, Mia, Lukas and an unrelated account in Administration. Upload a folder and nested file. Give Lukas Edit & share through overlapping direct, group and team paths. Copy the internal link. Confirm owner opens normally and Mia sees only permitted fields. Check separate preview, deleted file, unsupported mount and disabled master against the [contract](contracts/interfaces.md).
2. Submit Edit as Mia with 1000 characters, reject 1001. Verify no access, one confirmation and one notice per channel per decider. Set owner absence and verify a recent non-sharing modifier receives advisory only. Preview all email links signed out. Confirm no change. Approve View as Lukas, then approve in Files as owner. Expect read only, one revocable owner share, cleared notices and Lukas named. Remove Lukas and confirm access persists.
3. Request Edit & share under Mia’s share. Grant Edit and compare provider ID, count and permissions. Repeat with a removed upgrade share, owner transfer and deleted item. Expect stale errors. Decline a fresh request with a note and reapply immediately.
4. Replace a pending request and use its old link. Withdraw the successor signed out. Race decisions, withdrawal, replacement and expiry against the [state model](data-model.md). Verify one result per request. Test days 1, 30 and 90, reject 0, fractional and 91. Advance past deadline before cron, verify refusal, run cron and check notice within one day. Simulate provider refusal, interruption after persistence and failed delivery. Verify pending on clean refusal and no duplicate grant on recovery.
5. Follow login request link signed out. Test email and trusted VPN federation separately, including missing contact, invalid discovery, allowed avatar redirect and blocked destination. Verify correct ordinary share types and password enforcement. Toggle outgoing channels independently. Mix types and items from one IP, expect retry guidance on submission 21 and recovery after an hour.
6. Add matching group and domain rules at parent and child. Verify nearest then earliest attribution, immediate local View and same-tab protected share plus mail after mailbox proof. Check unverified replacement, subdomain, remote, higher level, revoked creator, disabled automation and removed rules. Expect no automatic grant and existing shares unchanged.
7. Compare every lifecycle and rule event in owner and decider Activity and admin audit by reference. Verify no metrics while opted out. Opt in and compare known event counts and ratios with the plan. Over the first full month verify fewer than 2% not-found opens. Time unaided trials per requester group and record mobile actions and sufficiency ratings against SC-01 and SC-03. Count landing steps explicitly. Require exact permissions and complete traceability in every SC-04 and SC-05 trial.

The human contributor must repeat live checks before submission.
