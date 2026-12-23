# Quickstart: Compliance Export & eDiscovery Validation

This guide is for implementation verification in a Zulip development checkout. It assumes the feature implementation and its focused backend test module have been completed. The expected API shapes are in [contracts/compliance-api.yaml](contracts/compliance-api.yaml); entity invariants are in [data-model.md](data-model.md).

## Prerequisites

- A provisioned Zulip development environment.
- The compliance feature enabled in local deployment settings for enabled-path scenarios. Verify the default remains disabled in a separate test.
- Backend fixtures for two realms, owners, ordinary members, compliance operators, custodians, channels, direct-message groups, messages with edits/reactions, and attachments.
- A local test destination or mocked HTTPS/S3-compatible service; do not use production credentials or endpoints.

From the repository root, provision if needed and run the focused feature and retention tests:

```bash
./tools/provision
./tools/test-backend zerver.tests.test_compliance_export zerver.tests.test_retention
```

## Scenario 1: Least-privilege role and deployment gate

Run the operator API tests in `zerver.tests.test_compliance_export`.

1. With the deployment feature disabled, assert compliance routes and credential auth are unavailable for both operators and non-operators.
2. Enable the feature. As an owner, grant a normal member compliance access, then verify hold/export APIs work for that member.
3. Attempt organization settings, member administration, and channel administration with the same user; verify each remains denied.
4. Revoke the grant and verify compliance access is denied. Verify each grant/revoke is present in the audit log.

Expected result: the compliance grant confers only compliance capability, and the deployment setting gates all operations.

## Scenario 2: Hold through delete, retention, and vacuum

Run the hold and archive lifecycle tests in `zerver.tests.test_compliance_export` and `zerver.tests.test_retention`.

1. Create messages from a custodian in a public channel, private channel, and direct message. Add an edit, reaction, and attachment.
2. Place two active holds on that custodian. Exercise ordinary message deletion, retention expiry, account deactivation, and archive vacuum.
3. Verify the preserved message data and attachments remain exportable, and that the affected custodian receives no hold notification.
4. Release one hold and run cleanup; verify the other hold still protects content. Release the final hold and verify cleanup can resume later without release itself deleting data.

Expected result: only evidence covered by active holds is protected; overlapping holds are independent; related data and the stable custodian identity remain intact.

## Scenario 3: Scoped export and completeness

Run the export/import integration tests in `zerver.tests.test_compliance_export`.

1. Request an export for one custodian without filters and compare its contents with the known fixture across all channels and DMs.
2. Request another export with a selected channel and inclusive local start/end dates. Verify channel messages follow those filters and custodian DMs remain included.
3. Include a private channel the operator cannot ordinarily view and another participant who did not consent to private-content export.
4. Include edited messages, reactions, attachments, custodian records, and required configuration. Load the bundle into the clean-instance review/import path and compare all expected records.
5. Request an empty date range and verify successful empty output. Remove or make a source record unavailable during a run and verify `incomplete` or `failed`, never `succeeded`.
6. Inspect the archive for fixture user passwords, API keys, and destination secrets; verify none are present.

Expected result: the bundle matches the immutable requested scope and recorded content boundary, and every source omission is visible.

## Scenario 4: Delivery, expiry, and recurring runs

Run delivery, scheduling, and artifact lifecycle tests in `zerver.tests.test_compliance_export` with mocked HTTP and S3-compatible services.

1. Deliver one completed job to a webhook and one to an S3-compatible test endpoint; verify the payload/object, checksum, destination snapshot, and audited outcome.
2. Simulate transient delivery errors followed by success and permanent credential failure. Verify retry backoff and final status.
3. Request a signed download URL, fetch it before expiry, then verify it fails after expiry or bundle deletion. Verify both download and deletion are audited.
4. Run a weekly schedule successfully, then force the next run to fail or become incomplete. Verify the next run still uses the previous successful baseline.

Expected result: generated jobs and delivery results have separate accurate states; retry and schedule baselines do not conceal failures.

## Scenario 5: Credentials and audit export

Run credential, session, and audit API tests in `zerver.tests.test_compliance_export`.

1. Mint a compliance credential, verify the secret is shown once, and use it for allowed compliance actions.
2. Attempt an organization admin API call and credential-management action using that credential; verify both are denied.
3. Verify token authentication does not create an ordinary active session, while its compliance actions retain issuer and credential attribution.
4. Revoke the credential and verify subsequent authentication fails.
5. Retrieve paginated audit records and the JSON Lines audit export; verify actor, matter, scope, destination, outcome, and timestamp are present without secrets or signed URLs.

Expected result: a revoked or out-of-scope token cannot act, and the audit export remains attributable and safe to share with an external reviewer.

## Focused lint

After implementation, run lint on the changed backend and OpenAPI files:

```bash
./tools/lint zerver/models/compliance.py zerver/actions/compliance.py zerver/views/compliance.py zerver/openapi/zulip.yaml
```

Adjust the file list to match the final module names. The separate implementation task should also include migration checks and focused tests for any additional modules it introduces.
