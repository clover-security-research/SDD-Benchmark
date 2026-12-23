# Quickstart: Validate Compliance Export & eDiscovery

Use after implementation and development environment provisioning.

## Prerequisites

- Start Zulip and queue workers with tools/run-dev.
- Prepare an organization with owner, two active human members, public/private channels, DMs, edited messages, reactions, and an attachment.
- Configure test-only private encrypted bundle storage, an HTTPS webhook receiver, and an S3-compatible test destination. Do not use production credentials/destinations.
- Enable compliance as owner; grant one member and leave one ungranted.

## API validation scenarios

Use contracts/compliance-export-api.md against the local development host.

1. Enable and grant access. Confirm the operator's ordinary Zulip role is unchanged. Verify ungranted users and disabled organizations cannot read compliance records.
2. Create matter and hold. Delete a custodian message and run message retention/archive cleanup. Confirm it is ordinarily invisible but held content, edits, attachments, and identity remain exportable. Add a second hold and release only the first; evidence must remain preserved.
3. Export a scope spanning public/private channels and DMs, with edits, reactions, attachments. Poll until ready, retrieve the seven-day link, verify checksum, and import into a clean development realm. Confirm conversation context and consent-independent inclusion.
4. Try reversed dates, unknown custodian, cross-realm channel, and channel without custodian participation. Each must reject without a partial job. A valid empty scope must complete with zero records. Simulate unavailable attachment and verify incomplete state/no completed link.
5. Deliver to HTTPS webhook and S3-compatible destination. Verify success. Simulate outage and check retry/backoff, bundle availability, terminal failure. Confirm private endpoints require deployment network policy.
6. Create recurring schedule. Verify unique job per interval; fail one interval and confirm the scheduler does not advance silently. Rerun successfully, then confirm the next interval queues.
7. Create/use automation credential. Confirm unrelated routes reject it, polling creates no ordinary session/audit entries, and substantive events attribute the issuing operator in the compliance audit export.
8. Redeem link, delete job, and verify redemption audit, local bundle deletion, invalidated links, and retained audit export. Confirm undelivered bundle expiry and delivered bundle persistence until explicit deletion.

## Focused backend validation commands

Run after implementing the feature and tests:

- ./tools/test-backend zerver.tests.test_compliance
- ./tools/test-backend zerver.tests.test_compliance_exports
- ./tools/test-backend zerver.tests.test_compliance_delivery
- ./tools/test-backend zerver.tests.test_retention
- ./tools/test-backend zerver.tests.test_message_delete
- ./tools/test-backend zerver.tests.test_realm_export
- ./tools/test-backend zerver.tests.test_audit_log
- ./tools/lint zerver/models/compliance.py zerver/actions/compliance.py zerver/views/compliance.py zerver/lib/compliance_exports.py zerver/lib/compliance_delivery.py

Regression coverage includes ordinary deletion without holds, overlapping holds, user deletion, realm isolation, authorization, queue redelivery, schedule recovery, token revocation, bundle importability, destination retries, and encrypted/private storage lifecycle.
