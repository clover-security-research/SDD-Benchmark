# Quickstart: Validating Compliance Export & eDiscovery

Prerequisites: provisioned dev environment (`./tools/provision`), `COMPLIANCE_EXPORT_ENABLED = True` in `zproject/dev_settings.py` (tests override it).

## Automated validation

```bash
./tools/test-backend zerver.tests.test_compliance_permissions \
  zerver.tests.test_compliance_holds zerver.tests.test_compliance_export \
  zerver.tests.test_compliance_delivery zerver.tests.test_compliance_audit \
  zerver.tests.test_compliance_tokens zerver.tests.test_retention
./tools/lint zerver/ zproject/
```

Expected: all pass; each story below maps to a test module.

## Manual scenarios (dev server, `./tools/run-dev`)

1. **Role (US1)**: as owner, `PATCH /api/v1/realm` setting `can_perform_compliance_actions_group` to a group containing Vera. `GET /api/v1/compliance/holds` as Vera → 200; as owner (not in group) → 403 `COMPLIANCE_ACCESS_DENIED`; Vera `PATCH /realm` → refused.
2. **Hold (US2)**: `POST /compliance/holds` for a custodian; delete one of their messages as admin and run `./manage.py archive_messages` with a retention policy → message still present; release → deletion works.
3. **Export (US3)**: create private channel + DMs for a non-consenting user, `POST /compliance/exports`; when `completed`, download and import into a fresh dev DB with `./manage.py import`; verify reactions, edits, attachments; grep bundle for `api_key`/`password`.
4. **Delivery (US4)**: run a local HTTPS webhook receiver and MinIO; configure both (add them to `COMPLIANCE_OUTBOUND_ALLOWED_HOSTS`); confirm notice/upload, forced 500s produce retried attempts; a `http://169.254.169.254/` destination is rejected.
5. **Jobs (US5)**: second realm cannot see job ids of the first (identical 404); download URL fails after 5 minutes.
6. **Audit (US6)**: `GET /compliance/audit` shows one record per action above; attempts to `UPDATE` rows via psql fail.
7. **Token (US7)**: mint, use on `/compliance/exports`, confirm `/api/v1/users/me` with the token → 401; revoke → refused and logged.

Contracts: [compliance-api.md](contracts/compliance-api.md). Entities: [data-model.md](data-model.md).
