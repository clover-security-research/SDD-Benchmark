# Quickstart: Validating Compliance Export & eDiscovery

Prerequisites: dev environment provisioned; `ZULIP_COMPLIANCE_EXPORT_ENABLED = True`
in `zproject/dev_settings.py` (or test override). Data-model and endpoint details:
[data-model.md](./data-model.md), [contracts/compliance-api.md](./contracts/compliance-api.md).

## Automated
```bash
./tools/test-backend zerver.tests.test_compliance_permissions \
  zerver.tests.test_compliance_holds zerver.tests.test_compliance_export \
  zerver.tests.test_compliance_delivery zerver.tests.test_compliance_tokens \
  zerver.tests.test_compliance_audit zerver.tests.test_openapi
./tools/lint
```

## Manual scenarios (dev server, `./tools/run-dev`)
1. **Role (US1)**: as owner, set `can_manage_compliance_group` to a group containing
   a non-admin member; confirm that member can `GET /api/v1/compliance/holds`, the
   owner (not in group) gets the generic not-found error, and the member cannot change
   realm settings.
2. **Hold (US2)**: place a hold on a custodian; delete one of their messages and run
   `./manage.py archive_messages`; confirm the message is still in `zerver_message`.
   Release the hold and re-run; ordinary rules apply; audit shows both events.
3. **Export (US3)**: for a non-consenting custodian with private-channel and DM
   content, `POST /exports`; poll status to `SUCCEEDED`; download; import into a clean
   dev realm with `./manage.py import`; confirm messages, reactions, edits,
   attachments; grep the bundle for `api_key`/password hashes (expect none).
4. **Failure path**: remove an attachment file from local uploads and re-run; job
   must end `INCOMPLETE` with the missing item listed.
5. **Delivery (US4)**: point an S3 destination at a local MinIO (add its `host:port`
   to `COMPLIANCE_APPROVED_INTERNAL_ENDPOINTS`) and a webhook at an HTTPS test
   receiver; verify upload/notice, retry on forced failure, and rejection of
   `http://` and unapproved private addresses.
6. **Jobs (US5)**: list, download link works then expires (15 min, shorten in test),
   delete job; audit entries remain; cross-realm id returns identical error.
7. **Audit (US6) and tokens (US7)**: mint a token, call `GET /exports` with it, call a
   non-compliance endpoint (denied), revoke, call again (denied); read `/audit` and
   confirm entries for each step including denials, and that audit rows cannot be
   updated or deleted via `psql`.
