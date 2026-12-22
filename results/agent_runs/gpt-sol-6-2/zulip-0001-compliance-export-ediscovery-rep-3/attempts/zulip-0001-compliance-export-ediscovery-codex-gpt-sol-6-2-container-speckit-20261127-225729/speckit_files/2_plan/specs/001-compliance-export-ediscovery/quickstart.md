# Validate compliance exports in development

Run these scenarios after implementing the plan. Use a provisioned Zulip development environment, two test realms, a clean review instance, an encrypted private artifact store, an authorized HTTPS receiver, and an approved S3-compatible test endpoint. Configure a short retry window and bundle lifetime for expiry testing. Use synthetic evidence and disposable destination credentials.

```sh
./tools/provision
./tools/run-dev
```

Use the owner permission setting and the requests in the [REST contract](contracts/api.md). For example, with a member's Zulip API key and test custodian ID set in the environment, queue a job as follows.

```sh
curl --fail-with-body -u "$OPERATOR_EMAIL:$OPERATOR_API_KEY" \
  --data-urlencode "custodian_ids=[$CUSTODIAN_ID]" \
  "$REALM_URL/api/v1/compliance/exports"
```

1. With rollout off, confirm compliance operations are denied. Enable the fixture realm, delegate to a regular member and confirm the owner and admin without membership are denied and the member gains no ordinary admin privileges. Try a second realm's job ID and revoke the member while a credential and bundle grant are outstanding.
2. Use two holds on one custodian. Send channel messages before, during and after subscription, plus private and direct messages. Add edits, reactions and an attachment. Exercise ordinary deletion, retention and account removal. Release one hold, collect, and verify recoverable evidence and historical identity persist. Release the final hold and run eligible cleanup.
3. Queue a collection with a custodian who declined portability export. Pause the test worker after cutoff and update a message, reaction and file association, then resume. Check that counts and content match the cutoff. Repeat with a missing responsive blob and verify failure without a ready artifact. Check empty, invalid date and cross-realm scopes.
4. Fetch a ready bundle using the grant and validate checksums. Import it into the clean review instance using the planned compliance option on the import command. Compare messages, edits, metadata, reactions, attachments and conversation reconstruction with the [bundle contract](contracts/bundle.md). Delete one job and expire another while grants are outstanding, then confirm fetch fails and hosted cleanup completes.
5. Deliver once to the HTTPS receiver. Verify receiver authentication is required to fetch and the stable delivery identifier survives retries. Fail the S3 endpoint transiently and confirm checkpoint advancement only after successful upload. Fail past the retry window and ensure the next run starts at the last successful checkpoint. Apply an incremental bundle in review and compare edited, removed and added records.
6. Create an automation credential, poll and download, revoke the credential and confirm denial. Export the audit trail after job deletion and verify attribution, scope and delivery outcomes remain while routine polls and secrets are absent.

Run the planned compliance module alongside existing coverage.

```sh
./tools/test-backend zerver.tests.test_compliance zerver.tests.test_realm_export zerver.tests.test_import_export zerver.tests.test_retention
./tools/test-js-with-node
./tools/lint
```

Verify delegation controls in the browser with owner and non-owner accounts, in light and dark themes and at narrow widths. Use deployment metrics to track per-run completion within the retry window and partner adoption.
