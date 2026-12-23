# Quickstart: Compliance Export & eDiscovery Validation

This guide defines implementation validation scenarios. It is not an operator setup guide. Use a disposable development realm with the compliance feature enabled, a private artifact-storage test backend, a local HTTPS webhook/S3-compatible test service, and test users representing owner, granted operator, read-only auditor, ordinary member, and deactivated custodian.

## Prerequisites

- Provisioned Zulip development environment and PostgreSQL test database.
- Compliance migration applied and a realm with `compliance_exports_enabled=true`.
- Private local/S3 test artifact storage with the configured encryption key.
- Mock/local endpoints for webhook and S3 tests; do not use production customer credentials.
- Fixture conversations in public and private channels and one-to-one/group DMs, with edits, reactions, attachments, custodians, non-custodian participants, and archived messages.

## Automated backend validation

Run the focused backend collection after implementation:

```bash
./tools/test-backend zerver.tests.test_compliance
```

Lint the changed backend files and API schema:

```bash
./tools/lint zerver/models/compliance.py zerver/actions/compliance.py zerver/views/compliance.py zerver/lib/compliance_authorization.py zerver/lib/compliance_exports.py zerver/lib/compliance_storage.py zerver/worker/compliance_exports.py zerver/tests/test_compliance.py
```

Expected result: all focused tests and linters pass. This planning step does not create implementation code or run these commands.

## Validation scenarios

1. **Grant and feature gate**: Owner grants an ordinary realm member operator access. Confirm that member can call compliance endpoints without gaining realm settings/user/channel administration. Confirm an ungranted member, admin without a grant, and all users while the setting is disabled are denied with no data disclosure.
2. **Hold lifecycle and retention**: Create a hold for active and deactivated custodians. Trigger manual message deletion and retention archival, then the ordinary archive vacuum. Verify held content, edit history, reactions, and attachments remain exportable; verify non-custodian content in the same original archive transaction follows ordinary vacuum. Add overlapping holds, release one, then all; confirm final release only makes content eligible for normal cleanup and does not delete immediately.
3. **Custodian deletion**: Delete/deactivate a held custodian through the supported user lifecycle. Verify identity snapshots and held content remain intelligible and the hold remains active until explicit release.
4. **Scope and full-fidelity bundle**: Export a custodian scope over public/private channels and DMs, with and without channel filters and both bounded/unbounded UTC dates. Confirm DMs remain included with channel filtering, full in-range conversation context is included, and edits/reactions/attachments/configuration are present. Restore into a clean test realm and compare the bundle manifest and restored records with the source scope.
5. **Validation and empty scope**: Submit unknown/cross-realm custodians, channels, and invalid date ranges. Confirm rejection before job creation. Request a valid empty scope and confirm successful empty manifest. Inject an attachment or serialization failure and confirm the job identifies it and is not reported complete.
6. **Asynchronous status, idempotency, and deletion**: Observe queued, in-progress, completed, and failed states. Retry worker delivery events and confirm no duplicate artifact/job or cursor advance. Delete a completed job and bundle; confirm download fails but audit events remain.
7. **Delivery and endpoint safety**: Deliver webhook notices over HTTPS and upload to a customer-hosted S3-compatible test endpoint. Simulate timeouts, invalid credentials, 4xx, 5xx, redirects, and unreachable endpoints. Confirm safe retries/backoff, private endpoint support, metadata/link-local rejection, secret redaction, and artifact retention after failure.
8. **Scheduling and successful boundary**: Run a schedule successfully, fail the next run and then succeed a later run. Confirm the later run starts at the prior successful boundary and contains all intervening content.
9. **Automation and auditor access**: Create a compliance-only credential, use it for permitted APIs, attempt an unrelated administrative API, revoke it, and remove the operator grant. Confirm immediate denial. Confirm polling adds no normal session/audit-list noise, material actions remain in compliance audit, and an auditor grant can read/export audit records but cannot create holds or exports.
10. **Download, expiry, and audit completeness**: Request short-lived download URLs, advance expiry for undelivered and delivered artifacts under policy, and verify every issuance and deletion is recorded. Compare actor, matter, scope, safe destination metadata, outcome, and timestamp for hold, export, delivery, download, delete, schedule, token, and audit-export events.

## Expected outcome

The feature is acceptable only when no unauthorized role can access compliance data, no held content is vacuumed while an overlapping hold remains active, every completed bundle restores with declared fidelity, failed work is never represented as complete, delivery secrets remain confidential, failed recurring runs do not skip content, and audit history survives artifact/job removal.
