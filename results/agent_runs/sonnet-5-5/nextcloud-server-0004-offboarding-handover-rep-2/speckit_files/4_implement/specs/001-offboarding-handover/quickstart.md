# Quickstart: Validating Offboarding and Handover

## Prerequisites
- Dev instance on this branch, cron/background jobs running (`php occ background-job:worker` or `php cron.php`), `notifications` and `activity` apps enabled, mail configured (or a dev mail catcher).
- `php occ app:enable offboarding`
- Users: `lead` (admin of group `team`), `ben` (in `team`, also in a second group), `succ`, `admin`; ben owns files, two folders to mark personal, shares of each type including a public link.

## Automated checks
```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests
build/autoloaderchecker.sh
npm run test -- apps/offboarding
```
Integration (HR endpoint, preview via WebDAV): `build/integration` feature `offboarding*.feature`.

## Scenarios
1. **Start a plan (US1)**: as `lead`, `POST /plans` (see [plans-ocs-api](contracts/plans-ocs-api.md)) for `ben`. Expect notifications to ben and succ, a second POST updates the same plan, an unauthorised user gets 403.
2. **Preview (US3)**: as `succ`, `PROPFIND /remote.php/dav/files/succ/` lists "Handover from Ben"; `PUT`/`DELETE` inside it fail; modify a file as ben and see it within a minute.
3. **Personal folders (US4)**: as `ben`, mark two folders, download ZIP, confirm `succ` no longer sees them (including trash/versions).
4. **Cutoff (US2/US5)**: set `cutoff_at` to the past (or use a last working day of today), run `php occ background-job:execute <CutoffJob id>`; verify disabled login, shares/links intact, groups/admin handed over (not `admin`), OOO set, report delivered, personal data gone. Force a step failure, then `php occ offboarding:plans:retry <id>`.
5. **HR connector (US6)**: create a connector (UI or API), then send signed events per [hr-events](contracts/hr-events.md): created, duplicate, unknown email, stale timestamp, updated, cancelled; check callbacks in the delivery log, polling, pause and rotate.
6. **Admin & audit (US7)**: delegate the Offboarding section to a group, confirm member access scope, and check audit log entries.

Expected outcomes follow the acceptance scenarios in [spec.md](spec.md). Contributors must also validate on a live instance manually before submitting.
