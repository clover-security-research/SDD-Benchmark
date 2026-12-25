# Quickstart: validating History Import

## Prerequisites
- Provisioned dev environment (`./tools/provision`); `HISTORY_IMPORT_ENABLED = True` in `zproject/dev_settings.py`.
- Sample exports: `zerver/tests/fixtures/{slack_fixtures,mattermost_fixtures,microsoft_teams_fixtures}`.

## Automated
```bash
./tools/test-backend zerver.tests.test_history_import \
  zerver.tests.test_history_import_fetch zerver.tests.test_openapi
./tools/test-js-with-node
./tools/lint zerver web
```

## Manual end-to-end (dev server, `./tools/run-dev`)
1. As an owner of an org with `#design` and existing DMs, open
   Organization settings → Import history → Start import, choose
   Mattermost, point to the fixture zip (upload) — preview shows
   `#design → existing #design`. Start; confirm merged channel, original
   senders/timestamps, chronological order, no unread badge, no "Imported" label.
2. Repeat as a non-owner administrator: owners get a Notification Bot DM; run
   does not start until Approve; Decline discards credentials.
3. Serve a fixture on `http://127.0.0.1` / a private IP: confirm file
   downloads from the private-IP host work and `127.0.0.1`/`169.254.169.254`
   are refused and listed in the summary.
4. Expire a link, `PATCH` a fresh one (same archive): preview/approval kept;
   a different archive is rejected.
5. Kill the worker mid-run, restart: run resumes with no duplicates.
6. Toggle server setting off and change the group: access is denied.

Expected outcomes follow the acceptance scenarios in [spec.md](spec.md); API
shapes in [contracts/rest-api.md](contracts/rest-api.md); entities in
[data-model.md](data-model.md).
