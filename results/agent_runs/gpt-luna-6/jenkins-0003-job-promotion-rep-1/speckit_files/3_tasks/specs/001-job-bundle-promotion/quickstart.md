# Quickstart: Validate Job Bundle Promotion

This guide defines the feature's runnable validation scenarios. Run against disposable Jenkins test instances and non-production controllers. Bundle and item details are described in [data-model.md](data-model.md); external operations are described in [contracts/promotion-api.yaml](contracts/promotion-api.yaml) and [contracts/promotion-cli.md](contracts/promotion-cli.md).

## Prerequisites

- A working checkout with the repository's supported JDK and Maven wrapper/environment configured.
- The feature's core tests compiled in the Jenkins Maven build.
- For end-to-end linked scenarios, two disposable Jenkins controllers on HTTPS with compatible plugins, working configured proxy settings where applicable, and test users with the permissions described below.
- One controller pair accepted by both sides through the source administrator's identity verification and source-root scoping flow.
- Test item configurations with nested jobs, a known `hudson.util.Secret`, credential IDs (without credential values), plugin references, and label expressions.
- A test-only way to inject a deterministic failure during the second item of a multi-item apply.

## Build and focused tests

From the repository root, compile the core module and run the feature test classes after they are added:

```bash
mvn -pl core -DskipTests package
mvn -pl core -Dtest='jenkins.promotion.**.*Test' test
```

The focused suite should contain bundle codec/limit tests, item-group capability tests, JenkinsRule service tests, Stapler permission/CSRF tests, linked-controller protocol tests, approval state tests, rollback tests, history tests, and CLI tests. The wildcard is a class-selection pattern for the feature package; if the local Surefire version requires explicit class names, pass the implemented test classes separated by commas.

## Scenarios

### 1. Export, inspect, preview, and update an existing job

1. On the source controller, create a job with a `Secret` field and a credential ID. On the destination, create the same job path with an existing build, non-default next build number, and workspace.
2. As a user allowed to inspect/configure the source, export the job with a passphrase, then inspect the archive without the passphrase.
3. Preview and apply it to the destination with the passphrase.
4. Verify the preview says `UPDATE`, shows only redacted differences, identifies the credential ID, and reports plugin/label compatibility findings.
5. Verify the job configuration changes, the destination build record/number/workspace remain, and the imported secret works after destination re-protection. Search the bundle, preview, CLI output, and logs for readable secret text; none should contain it.

Expected result: existing item updated in place; no build/workspace data copied; history attributes the change to the destination caller.

### 2. Import a nested folder bundle without deleting destination-only items

1. Export a folder with nested jobs and item-level settings. Include one child the exporter cannot inspect.
2. Import into a separate destination folder containing an unrelated destination-only item.
3. Preview and apply the bundle.

Expected result: the bundle marks the export partial, all included relative paths are preserved, included items are created/updated, and the destination-only item remains unchanged.

### 3. Establish a link and promote without a source user account

1. As a destination folder configurator, create a link invitation and compare the displayed source identity/context path.
2. As source Overall/Administer, accept the invitation, verify the destination identity, and restrict it to a test source root. Complete the pairing on the destination.
3. Use a destination-only user with create permission to browse, preview, and promote a source job.
4. Repeat with a wrong URL, context path, sign-in page, revoked link, and untrusted certificate.

Expected result: the eligible source tree is browsable without a per-user source account; the destination records its signed-in user. Invalid identities/URLs fail with actionable diagnostics and do not change destination items.

### 4. Protect a destination folder and approve from a second identity

1. Protect a test destination folder. Submit an import as requester A.
2. Confirm it creates an OPEN request and no destination item changes. Refresh the request after changing source configuration.
3. Attempt approval as requester A (must fail), then approve as requester B with folder configure permission.
4. Change the linked source's selected item list after review and repeat approval; then test approval after seven days using a controlled clock.

Expected result: self-approval is denied; requester refresh keeps the request open; a different authorized user approves; stale item lists require renewed review; expired requests cannot apply.

### 5. Verify all-or-restore behavior and history

1. Import a multi-item bundle containing both a new item and updates to existing items.
2. Inject a failure after the first item mutation.
3. Compare every destination item/configuration with its recorded before-state; repeat without failure.
4. Read history as an authorized user and as a user lacking item read permission.

Expected result: failure restores all changed item configurations and removes new items while preserving unrelated destination items; successful apply creates one history entry per created/updated item; unauthorized history access is denied.

### 6. Validate CLI/API parity and configured bounds

1. Run the export, inspect, preview-only import, apply import, request list/refresh/approve commands in [contracts/promotion-cli.md](contracts/promotion-cli.md) with an API-token identity.
2. Repeat the same operations through the documented HTTP contract with an API token and an interactive session with a valid crumb.
3. Try an incorrect passphrase, corrupt/oversized archive, unsafe archive path, unavailable plugin/credential, and concurrent approval/apply.

Expected result: UI/API/CLI share permission, preview, protection, state-transition, and redaction behavior; limits and invalid input reject safely without partial changes.

## Useful focused command

To rerun one feature test during implementation, substitute its concrete class name:

```bash
mvn -pl core -Dtest=PromotionServiceTest test
```
