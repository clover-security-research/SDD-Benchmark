# Quickstart: validating Offboarding and Handover on a live instance

This guide proves the feature end-to-end. Contract details are in [contracts/](contracts/) and entities in [data-model.md](data-model.md).

## Prerequisites
- A dev instance on this branch with cron set to run `cron.php` every minute (or run `php cron.php` by hand), the Notifications and Activity apps enabled, and mail configured (a local mail catcher is fine).
- `occ app:enable offboarding` if it is not enabled by default.
- Users: `admin`, `ana` (group admin of *Sales-North*), `ben` (member of *Sales-North* and *Lecturers-2027*, group admin of *Lecturers-2027*), `carol` (outsider who shared a file with ben), `dave` (no relation).
- Ben has files, a nested folder, a user share, a group share, a mail share, a password-protected public link with expiry, a registered device and an app password.
- A small HTTP listener on localhost to act as the HR callback target, and a way to sign requests (`openssl dgst -sha256 -hmac "$SECRET"` over `<timestamp>.<body>`).

## Scenarios
1. **Plan lifecycle (US1)**: as `ana`, start offboarding for `ben` (last working day in the future, herself as successor). Check status `in_handover`, notifications and email, **My offboarding** for `ben`. Edit the successor, then cancel. Confirm `dave` cannot start a plan for ben and that a past date goes straight to cutoff.
2. **Cutoff (US2, US5)**: create a plan with cutoff in one to two minutes and run cron. Expect eight completed steps, `completed` status, ben disabled with tokens dead, the transferred files under *Handover from Ben (date)*, identical public link URL, password and expiry, successor in both groups and admin of *Lecturers-2027*, `admin` group not handed over, carol notified with *Re-share with successor*, out-of-office set, report mail and PDF.
3. **Failure and retry**: give the successor a tiny quota, run cutoff, confirm `failed` at the files step with administrators notified, fix the quota, then retry with `occ offboarding:retry <id>` and confirm completed steps are not repeated.
4. **Preview (US3)**: as the successor, browse *Handover from Ben* in web and over WebDAV. Confirm that new files appear live, that trash and versions are browsable, that writes are refused, that sharing works, and that notes show in the sidebar.
5. **Personal folders (US4)**: as `ben`, mark two folders, download the ZIP, then run cutoff. Confirm they are gone from the successor's Files, trash, versions and from ben's trash. Check the plan shows only count and size to everyone else.
6. **HR connector (US6, US7)**: create a connector, send an unsigned event in Setup (stored, no plan), release it, send a signed `created`, a duplicate, an `updated`, a `cancelled`, an unmatched email and an event for an `admin` member. Send an event with a stale timestamp and with a bad signature on a Live connector (`401`). Make the callback target fail then succeed and check the retry timing, the poll endpoint and a callback host outside the allow-list.
7. **Administration (US8)**: toggle *Team leads can start offboarding*, delegate the section to a group, run `occ offboarding:plans`, `occ offboarding:connectors`, and review the audit log for a full lifecycle.

## Automated checks
```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding/tests
build/autoloaderchecker.sh
npm run lint && npm run test -- apps/offboarding
```
Behat features for plans, preview, personal erase and HR events live in `build/integration/features/offboarding*.feature`.
