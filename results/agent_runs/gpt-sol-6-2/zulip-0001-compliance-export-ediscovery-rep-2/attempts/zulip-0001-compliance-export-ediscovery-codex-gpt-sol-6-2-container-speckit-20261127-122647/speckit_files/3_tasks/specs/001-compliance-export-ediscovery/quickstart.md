# Quickstart · Compliance Export & eDiscovery API

Run this guide once the feature is implemented. Use a provisioned development checkout, two test realms, and a clean compatible Zulip instance for import. Use synthetic accounts and content. Prepare a TLS test receiver and S3-compatible test bucket with at-rest encryption, limited test credentials, and deployment-approved endpoints. Enable the proposed `COMPLIANCE_EXPORT_ENABLED` deployment setting and allowlist the source realm.

```sh
./tools/provision
./tools/run-dev
```

Use the [HTTP contract](contracts/compliance.md) for routes and payloads. Use separate Basic-auth credentials for the owner, ordinary operator, and second-realm operator. For example, after assigning the permission, list the source realm's jobs:

```sh
curl --fail-with-body -u "$OPERATOR_EMAIL:$OPERATOR_API_KEY" \
  "$SOURCE_URL/api/v1/compliance/jobs"
```

## Acceptance workflow

1. **Delegation.** As owner, add a regular member to the compliance group. Verify the member can create a job and remains denied at an owner-only endpoint. Verify the owner without membership, removed operator and disabled organization cannot list compliance jobs. With the second realm's credentials, try a known source job ID and verify a 404. Re-enable access for remaining steps.
2. **Hold.** Create public and private channel messages and two-party and group DMs involving a custodian. Add an edit that detaches a file, another current attachment and reactions. Include another participant's responsive message and an unrelated conversation. Place two holds on the same custodian, manually delete held and unheld messages and run retention and archive cleanup with controlled fixture timestamps. Remove the custodian account. Verify ordinary clients see deletion and no hold notifications. Release one hold and verify protected evidence survives cleanup. After the final release, verify eligible unpinned evidence is pruned.
3. **Export and import.** Before releasing the final hold, create jobs with and without channel filters and with explicit UTC bounds. Poll for readiness, obtain an authorized grant, download, and verify the archive checksum. On the clean instance, run the following with disposable review subdomain and local paths:

   ```sh
   mkdir -p "$UNPACKED_BUNDLE"
   tar -xzf "$BUNDLE_FILE" -C "$UNPACKED_BUNDLE"
   ./manage.py import "$REVIEW_SUBDOMAIN" "$UNPACKED_BUNDLE"
   ```

   Compare original IDs through the manifest and review by author, conversation, time, content, history, reactions and upload bytes. Verify DMs remain in filtered results and unrelated rows and secrets are absent. Force a required file to be unavailable and verify failed state with no grant. Repeat with a valid empty scope and verify ready with zero messages. In automated tests, synchronize an edit/deletion with snapshot capture and compare both valid execution orders.
4. **Delivery.** Configure an HTTPS callback to return 503 once and then acknowledge. Verify stable delivery ID, visible retries, access via the callback grant and an audited identity. Verify a one-time S3-compatible upload against the bundle checksum and check encryption at rest. Run two incremental windows and verify the second lower bound equals the first successful exclusive cutoff. Force terminal failure, verify cursor stays fixed, recover the same window, then disable the schedule and verify no new run. Use a different realm and an unapproved destination to check rejection. Simulate a worker restart between capture and publication and another between destination acknowledgment and the success transaction.
5. **Tokens, expiry and audit.** Issue a scoped token, poll jobs repeatedly and verify audit count does not grow. Verify hold and schedule operations are denied. Independently revoke a token and remove its issuer's group membership, then verify denial. Delete a ready job and advance the test clock past another bundle's expiry. Check previous operator and callback grants are unusable and cleanup is retried after a storage failure. Export audit records and reconcile actors, matter, scope, outcomes and destinations across holds, creation, delivery, access, deletion and token lifecycle. Verify events remain after artifact and custodian removal.
6. **Compatibility.** Run normal portability with the organization owner's existing consent modes. Check scope, availability and confidential audit filtering. Test visibility and usability of compliance settings on narrow layouts and in both themes, including under a session without permission.

## Automated verification

Run the existing suites for related paths, plus the planned feature suite when it exists. Run lint on the implementation's changed paths and follow the repository UI testing checklist.

```sh
./tools/test-backend zerver.tests.test_realm_export zerver.tests.test_import_export zerver.tests.test_retention
./tools/test-backend zerver.tests.test_compliance_export
./tools/test-js-with-node
./tools/lint
```
