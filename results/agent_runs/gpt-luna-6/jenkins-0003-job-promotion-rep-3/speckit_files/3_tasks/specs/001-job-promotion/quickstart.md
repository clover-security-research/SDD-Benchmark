# Quickstart: Validate Job Bundles and Promotion

This guide is for implementation validation after the feature is built. It uses two local Jenkins controllers to exercise trust, preview, apply, portable bundles, protected-folder approval, automation identity, and audit history. Endpoint payloads and response fields are defined in [contracts/promotion-api.md](contracts/promotion-api.md); entity invariants are in [data-model.md](data-model.md).

## Prerequisites

- A built checkout of this Jenkins repository and a Java version supported by this checkout.
- Two isolated Jenkins homes and two local HTTP ports, for example `JENKINS_HOME=$PWD/.jenkins-source` on port `8081` and `JENKINS_HOME=$PWD/.jenkins-destination` on port `8082`.
- An administrator account on both controllers for initial setup; destination users with the expected item permissions; an automation user/API token for the automation scenario.
- A nested source folder with representative jobs, including a secret-backed field and a credential ID reference. Keep credential records separate on the source.

Start each controller in its own terminal, following the repository's development-server convention (`mvn -pl war hpi:run`) and configure a distinct `JENKINS_HOME` and HTTP port for each. Keep both homes isolated so the test can verify that destination history and workspaces are not overwritten by source data.

Set shell variables for the destination base URL and an authorized destination account/token. For HTTP automation, use Jenkins authentication and crumb handling as required by the configured security mode. Obtain a crumb from `GET /crumbIssuer/api/json` and send its returned field/value with POST requests when required.

## Scenario 1: Linked preview and all-or-nothing apply

1. In the destination UI, configure a folder-scoped source link to the source URL. Compare the displayed controller identity with the source controller, complete the source administrator acceptance, and verify the link becomes `ACTIVE`.
2. Create a destination job at a selected path and run it at least once. Record its build number, build history, and workspace contents.
3. As a destination user with create/configure permission, select a source job and request a preview. Confirm the response lists each item as `CREATE`, `UPDATE`, `UNCHANGED`, or `BLOCKED`; review the redacted configuration diff and warnings. Confirm no destination config or item changed before apply.
4. Apply using the returned `previewId`, `revision`, and `manifestDigest` according to the API contract. Confirm the updated job remains the same item and still has its prior build records, next build number, and workspace. Confirm newly created jobs begin with destination build numbering and source-only items absent from the import are untouched.
5. Cause one selected item to fail destination loading (for example, use a test-only invalid configuration fixture). Apply a multi-item preview and verify all affected destinations match their pre-apply versions, no new item remains, the transaction is rolled back/recoverable, and no promotion history/audit event was emitted for the failed transaction.

Expected outcome: a successful apply changes only selected paths and records importer attribution; a failed apply leaves all selected destination items unchanged.

## Scenario 2: Portable encrypted bundle

1. Export a nested folder as a file bundle using the UI or `POST /promotion/previews` multipart contract. Supply a passphrase and select an account that can inspect only part of the source tree.
2. Inspect the generated manifest and archive structure without printing secret payload contents. Confirm inaccessible items are omitted and identified, source metadata/plugin versions/relative paths are present, separately stored credentials are absent, and secrets are represented only by encrypted payload references.
3. Import the bundle into the second controller with the correct passphrase and request a preview. Verify secret fields are concealed, missing credential IDs are reported, and destination plugin/label warnings are visible.
4. Apply the preview, then run the imported job to verify the secret-backed behavior works after destination re-protection. Confirm the referenced credential ID is not silently created or copied.
5. Repeat with an incorrect passphrase, malformed archive, traversal entry, oversized expanded content, and a tampered digest. Each attempt must fail before destination changes and return a safe error code.

Expected outcome: imported `Secret` values work under destination protection; no source ciphertext is reused and no credential records are copied.

## Scenario 3: Protected folder approval and refresh

1. Protect a destination folder and create a promotion request as one user. Verify the apply endpoint returns `REQUESTED` and creates an open request rather than changing items.
2. Refresh the request after changing a linked source item. Confirm the item list remains fixed, the preview revision advances, and the requester can review the new redacted diff.
3. Attempt approval as the requester and as a user without folder configuration rights; both must be denied with no item changes.
4. Approve as a different authorized reviewer. Verify only the reviewed paths are applied using their current linked-source versions, the requester and approver identities are distinct and recorded, and per-item history includes the approval.
5. Verify an open request expires after its configured default period (seven days) and cannot be approved; verify refresh cannot extend or silently reset its original expiry.

Expected outcome: an approval is tied to a distinct authorized identity, a fixed item list, current reviewed source versions, and an expiry time.

## Scenario 4: Automation and audit history

1. Authenticate using a dedicated destination automation account/API token and request a preview, then apply it through the same JSON operations used by the UI.
2. Verify insufficient destination permissions fail even when the source link is trusted. Verify an authorized automation operation is attributed to the automation account rather than an administrator or source user.
3. Read the imported item's history as a user with item-read permission. Verify importer, source/bundle identity, manifest digest, previewed changes, and approver when applicable. Verify a user without item-read permission cannot read history.
4. Observe the promotion event through the configured audit integration and verify one committed event exists per created/updated item and none for unchanged, rejected, expired, or rolled-back items.

## Focused test commands

After the implementation adds the corresponding tests, run focused controller integration tests from the repository root:

```sh
mvn -pl test -Dtest=PromotionFlowTest test
```

Run the package-level unit tests for the archive codec and transaction coordinator from the core module:

```sh
mvn -pl core -Dtest='jenkins.promotion.*Test' test
```

The expected test suite should include archive bounds/path traversal, cryptographic envelope integrity and wrong passphrase, secret redaction, permission matrices, source identity/signature/replay checks, HTTP redirects, nested item paths, in-place update preservation, rollback/restart recovery, request expiry/refresh/approval, automation attribution, and audit event timing. These are validation instructions only; tests are not run as part of the planning step.
