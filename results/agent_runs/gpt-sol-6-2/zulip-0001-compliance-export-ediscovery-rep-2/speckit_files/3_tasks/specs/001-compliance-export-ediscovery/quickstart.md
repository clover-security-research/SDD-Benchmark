# Compliance Validation Quickstart

Run these checks after implementation on a provisioned Zulip development environment. Use a clean compatible destination server for import and test-only evidence. Configure isolated HTTPS callback and S3-compatible fixtures with explicit approval, one approved private S3 route, and a dedicated encrypted staging and bundle store. Enable the feature only in the fixture organization.

## Backend verification

Run the proposed compliance suite once it lands and the existing regressions from the repository root.

```sh
./tools/test-backend zerver.tests.test_compliance_export
./tools/test-backend zerver.tests.test_realm_export zerver.tests.test_import_export zerver.tests.test_message_delete zerver.tests.test_retention zerver.tests.test_delete_unclaimed_attachments zerver.tests.test_upload_local zerver.tests.test_upload_s3
./tools/lint
```

Use offline delivery fixtures and a controlled clock. Include concurrent transactions and worker interruptions, and use both local and S3 private storage. Confirm startup and cleanup through the actual worker and due-work scheduler in the development stack.

## Acceptance walkthrough

Follow the [REST contract](contracts/api.md) and keep the independent expected record inventory before starting collection.

1. Create an owner, administrator, operator, two custodians and a second organization. Grant the operator membership as owner. Verify the administrator and owner outside the group, the other organization's operator, the revoked operator and a revoked token all fail job and fetch requests. Disable the feature and repeat with current membership.
2. Seed public and private channel messages and DMs, including out-of-scope authors and exact interval boundary times. Include edited messages with attachment history, reactions, overlapping custodians and users who declined portability export. Place overlapping holds. Send new messages, then exercise normal deletion, retention, archive purge and account removal. Confirm ordinary views reflect deletion and no hold notifications arrive. Release one hold and verify protection through the second. Release the last hold and verify ordinary cleanup can reclaim evidence after collection pins clear.
3. Queue a job with a date and channel selection, leaving DMs enabled. Use enough messages to cross several batches. Change messages and attachments while collecting and verify a consistent snapshot. Request a grant and fetch with the intended audience. Verify the manifest, archive checksum, original-ID inventory and every payload digest. Import into a fresh compatible server.

   ```sh
   ./manage.py import compliance-review /path/to/extracted-bundle
   ```

   Reconcile the imported message count, source-ID mapping, identities, relationships, original timestamps, edits, reactions and attachment bytes against the fixture. Verify fresh credentials are required and integrations and deliveries are inactive. Repeat with zero matches and with an unreadable attachment. Expect a zero-result bundle in the first case and failed generation with no grant or delivery in the second.
4. Exercise valid, expired, previously redeemed, wrong-audience and revoked grants. Race deletion and expiry against publication, fetch and delivery. Verify no new fetch or transfer can start after revocation, retry scheduling stops, storage is reclaimed and audit persists. Check 30-day expiry with simulated time and optional early removal after confirmed delivery.
5. Deliver via callback and S3. Check callback authentication and checksum acknowledgment, and retry an S3 timeout after the receiver has stored the object. Expect one logical delivery. Test blocked destination revision or route, invalid certificate and transient then terminal errors. Verify schedule cursor stays on the failed window and advances exactly once after a confirmed retry. Revoke the scheduling operator and confirm new runs pause.
6. Export audits with a fixed high-water mark and reconcile every consequential action with actor, token or schedule, outcome and applicable matter, scope and destination. Poll repeatedly and verify no extra action events. Confirm credentials and grant URLs are absent.

For rollout, count organizations that execute scheduled exports, reviewer completeness escalations, successful generation and delivery among accepted non-cancelled jobs, and sampled audit reconciliation during the first pilot month.
