# Quickstart: Validating Legal Hold and eDiscovery

Prerequisites: a dev instance of this checkout with SQLite or PostgreSQL, users `laura` (admin or member of the delegated legal group), `tom`, `jdoe`, `ann`, one guest account, the `notifications` app and a mail setup (e.g. mailpit).

## Setup

```bash
php occ app:enable legal_hold
php occ config:app:set --value="..." legal_hold  # optional: reminder intervals, retention
php occ legal-hold:cases           # empty list proves the command is wired
```

Grant the "Legal hold & eDiscovery" section to a group in Administration settings → Delegation.

## Scenarios (map to user stories; contracts in [contracts/](contracts/), entities in [data-model.md](data-model.md))

1. **Case and team (US1)**: as `laura` create a case via the UI or `POST /cases`; add `tom` and the guest. Check the list for `laura`, `tom`, guest, an admin; confirm another manager sees nothing. Expect case-opened rows in the case log and admin audit log.
2. **Hold and preservation (US2)**: add `jdoe` as notified custodian. As `jdoe` delete a file, overwrite another, empty the trash, then `php occ trashbin:expire` and `php occ versions:expire`. Expect all contents recoverable from the case, expiry no-ops for `jdoe`. Remove the custodian; expiry resumes and `php occ background-job:execute <PreservedCleanupJob id>` purges copies.
3. **Notices (US3)**: add a notified custodian, expect an in-app notification and mail within a minute; acknowledge as that user only; advance time (fake `last_reminder_at`) and run the `ReminderJob` to see 14 d then 90 d behaviour.
4. **Silent hold (US4)**: add `ann` silently; log in as `ann` and walk Files, trash, versions, tags, sharing, activity, settings, quota; compare with an unheld control user. Trying to add `ann` as member must be refused.
5. **Search (US5)**: run a search with date and phrase across two custodians; run the jobs via `occ background-job:worker`; check grouping, incomplete flags (e.g. disabled provider), and refusal for a non-custodian.
6. **Review (US6)**: open `/apps/legal_hold/cases/{id}/items/files:jdoe:{fileid}` directly, tag it, delete the file as `jdoe`, reopen (served from preserved copy). A reference for a non-custodian account and a non-member user must both return refusal.
7. **Export (US7)**: export items tagged *Responsive*; unzip and verify `sha256sum` against `loadfile.csv`; paste a list with a deleted item, an invalid line and 50,001 lines.
8. **Delivery (US8)**: run a local WebDAV test server; test connection, deliver, stop it and watch retries. A loopback endpoint must be refused until an admin approves it as on-premises; editing the endpoint removes approval.
9. **Close/admin (US9)**: close a case with a custodian also held elsewhere; `php occ legal-hold:held`; try `occ app:disable legal_hold` while holds are active.

## Automated tests

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold/tests
build/autoloaderchecker.sh          # after adding PHP files
npm run test --workspace=apps/legal_hold   # or the repo's Vitest entry point
```

Authorisation matrix (SC-008), silent-hold surface comparison (SC-002) and the multi-process preservation stress run (SC-001, `apps/legal_hold/tests/stress`) are required before release.
