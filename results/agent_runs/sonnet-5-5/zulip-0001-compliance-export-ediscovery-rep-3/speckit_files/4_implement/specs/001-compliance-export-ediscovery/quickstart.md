# Quickstart: Validating Compliance Export & eDiscovery

Run inside the Zulip dev environment (see `docs/development/`). Prerequisites:
`./tools/provision` is current; set `COMPLIANCE_EXPORT_ENABLED = True` in
`zproject/dev_settings.py` (tests override it per case).

## Automated validation

```bash
./tools/lint zerver/lib/compliance*.py zerver/models/compliance.py zerver/views/compliance.py
./tools/run-mypy
./tools/test-backend zerver.tests.test_compliance_access \
  zerver.tests.test_compliance_holds zerver.tests.test_compliance_export \
  zerver.tests.test_compliance_delivery zerver.tests.test_compliance_tokens \
  zerver.tests.test_compliance_audit zerver.tests.test_retention \
  zerver.tests.test_realm_export zerver.tests.test_openapi
./tools/test-js-with-node   # only if the org-settings entry (research R-14) is added
```

Test modules map to spec stories: access -> US1/SC-006; holds -> US2/SC-003/SC-004;
export -> US3/SC-001/SC-002/SC-008; delivery -> US4/SC-011; jobs/tokens/audit -> US5-US7/SC-005/SC-007.

## Manual end-to-end scenarios (dev server, `./tools/run-dev`)

1. **Role**: as an owner, add `hamlet` to the compliance group via `PATCH /realm`; confirm `GET /api/v1/compliance/holds` succeeds for `hamlet` and returns `403` for the owner and for an admin outside the group.
2. **Hold**: `POST /holds` with a matter and custodian `cordelia`; as `cordelia` delete a message, then run `./manage.py archive_messages` and `./manage.py compliance_scheduler`; verify the message is still present in `ArchivedMessage` and its transaction has `legal_hold_protected=True`, and that `cordelia`'s client showed no difference. `DELETE /holds/{id}` and confirm vacuuming resumes.
3. **Export**: `POST /exports` for `cordelia` with a date range; poll `GET /exports/{id}` until `succeeded`; `POST .../download`, fetch the URL, and inspect `manifest.json` (counts, checksums, no `api_key`/`password`). Load the tarball with `./manage.py import` into a scratch realm and compare conversations.
4. **Failure honesty**: delete an attachment file on disk before running an export; expect `partially_failed` and an entry in `manifest.omissions`.
5. **Delivery**: point a webhook at a local HTTPS receiver and an S3 destination at a local MinIO; verify delivery, retry after stopping the receiver, and that `GET` responses and audit rows never show credentials. Try `https://169.254.169.254/` and an `http://` URL; both must be rejected.
6. **Schedule**: create a daily schedule, advance time in a test, and confirm consecutive jobs have contiguous `[start, end)` ranges.
7. **Tokens/audit**: mint a token, call `GET /exports` with it, confirm `GET /api/v1/messages` with it fails, remove the owner from the group and confirm the token stops working; fetch `GET /audit_log?matter_id=...` and confirm one entry per action, including the denied attempt.
8. **Isolation**: repeat job/status/download calls with another realm's export id and with a nonexistent id; responses must be byte-identical.
