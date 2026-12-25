# Quickstart: validating Offboarding and Handover

Details: [data-model.md](data-model.md), [contracts/ocs-api.md](contracts/ocs-api.md), [contracts/hr-events.openapi.yaml](contracts/hr-events.openapi.yaml).

## Prerequisites
- A dev instance on this branch with `notifications` available, cron or `occ background-job:worker`, and a mail catcher.
- Users: `lead` (admin of group `team`), `leaver` and `successor` (both in `team`), `outsider`, and `admin`.
- `leaver` has files, a nested folder to mark Personal, a public link, shares to a user, a group, an email address and a federated address, and a share received from `outsider`.

## Automated checks
```bash
build/autoloaderchecker.sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding/tests
npm run test -- apps/offboarding
npm run lint
```

## Scenario 1: plan and cutoff (User Stories 1, 4, 6)
1. As `lead`, `POST /plans` for `leaver` with a future date. Expect a plan in `scheduled`/`in_handover`, a leaver notification and a successor notification.
2. Repeat the POST for the same leaver. Expect the same plan updated, not a second.
3. Set the date to today and confirm. Expect immediate cutoff. Run cron.
4. Expect eight steps `done`, plan `completed`, leaver disabled with sessions gone, files under "Handover from leaver (date)", links and recipients working, successor in `team` (and group admin only where `lead` administers), the `admin` group not granted, an out-of-office reply, a report to `lead` and `successor`, and audit entries naming `lead`.
5. As `outsider`, expect a "Re-share with successor" notification, and one click re-shares.

## Scenario 2: preview and personal folders (Stories 2, 3)
1. With an open plan, as `successor` see the read-only "Handover from leaver" folder in web and over WebDAV. Edit, rename, move and delete are refused. A new file added by `leaver` appears with no delay. Share an item with a colleague.
2. As `leaver`, mark a nested folder Personal. As `successor`, confirm the folder is absent from files, deleted files and versions. Confirm `lead` sees only count and size.
3. Download the personal ZIP. Run cutoff. Confirm the folder is gone from storage, trash and versions, and the successor's earlier share exists on the transferred file.
4. Confirm the leaver cannot mark or unmark after cutoff starts, and received one reminder 3 days before.

## Scenario 3: failure and retry (Story 6)
Set a tiny quota on `successor` and run cutoff. Expect `failed` at step 3 and an audit entry. Fix the quota, run `occ offboarding:retry <id>`. Expect the run to resume at step 3 and the report to note the retry.

## Scenario 4: HR connector (Story 5)
1. As admin, create a connector and store the secret shown once.
2. Send an unsigned sample event while in Setup. Expect it in the delivery log and no plan.
3. Send a correctly signed `created` event (signature over `<timestamp>.<raw body>`). Expect 202 with a plan id, the connector Live, and a plan labelled with its source.
4. Resend the same event id: 200 `ok`, no change. Send an unsigned event, a stale timestamp, and an unknown email: no plan changes; the unknown email appears as unmatched.
5. Point the callback at an unlisted host or `http://127.0.0.1`: not used. Add the host to the allow-list and see callbacks arrive on each status change. Stop the receiver and confirm retries at 1, 5, 15 and 60 minutes.
6. Poll `GET /events/{id}`: payload plus last callback attempt.
7. Pause the connector (events rejected), rotate the secret (stays Live), check audit entries.

## Scenario 5: regression
`occ files:transfer-ownership` and the personal-settings transfer behave as before (existing `apps/files` tests pass).
