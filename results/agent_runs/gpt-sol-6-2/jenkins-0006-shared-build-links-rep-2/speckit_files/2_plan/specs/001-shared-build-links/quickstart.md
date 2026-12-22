# Shared Build Links Validation Guide

Run after implementing the interfaces in the [contract](contracts/shared-build-links.md). Use JDK 21 or 25 and Maven as described in `CONTRIBUTING.md`.

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl war hpi:run
```

On a disposable controller, enable sharing with a 30-day maximum and deny anonymous Job/Read. Create a release engineer with Job/Read and a job owner with Job/Configure. Install Mailer, JUnit, Folders and Pipeline for their scenarios. Configure a resource root on a separate host for resource routing coverage, an SMTP test sink, and approved local chat receiver fixtures with success, error and redirect responses. Create a job that emits an annotated masked log, publishes test cases, and archives a file. Add one allowed choice and one protected parameter to the rerun job.

## Creation and scope

Create Summary + Console and Summary + Tests links to the same build. Open both in a signed-out window, then repeat with the request order reversed. Compare HTML, status JSON and direct section access. Confirm the console text has the same masking and polling stops after completion. Repeat on both routes by testing with and without a configured resource root.

Use the same authorized account via the CLI and Pipeline. For the shell invocation, supply `JENKINS_URL` and an auth file containing a test user and API token, and download the controller’s CLI jar from its CLI page. In Pipeline, bind the auth file as a credential and run the command in a shell step with stdout captured.

```sh
java -jar jenkins-cli.jar -s "$JENKINS_URL" -auth "@$JENKINS_AUTH_FILE" \
  share-build release 1 --label Vendor --expiry 7 --sections console
```

Repeat via the build creation POST with the same inputs. Disable the Job/Read implication and verify that creation now requires explicit Run/Share. Confirm the three entry points reject the same invalid inputs and return separately usable URLs for valid inputs.

## Lifecycle and related builds

Restart with live links and history, move and rename the job and its parent folder, then verify the same links still resolve. Verify creator departure preserves the source and previously approved related builds. Before removing the creator, trigger a downstream build after creation and confirm it appears on reload. Verify direct browsing is limited to eligible related builds, including after policy changes and deletion. Toggle Console and controller, job and folder sharing, revoke as job owner and by controller bulk action, lower the maximum, and delete a source. Check statuses against the contract, including for previously viewed content.

## Transfers, reruns and delivery

- Archive a 1–3 GB fixture. Allocate a one-download transfer as described in the contract. Request only the tail, then request the remaining byte intervals with the same transfer URL. Reassemble and compare SHA-256 with the original. In a separate run, interrupt and resume using `curl --continue-at - --output image.bin "$TRANSFER_URL"`. Race a second transfer against the first, verify one completed download, and check the exhaustion message and Summary.
- Submit a rerun with an allowed choice change. Check the queue identity, protected parameter replay, cause and holder status. Repeat with an invalid choice and with the job disabled, and verify no build queues. Confirm a separate holder page cannot read the first submission’s status.
- Test delivery on each channel. Check sanitized errors, rejected unapproved redirects, recent destinations and deferred delivery after success or abort. Restart while waiting to retry, verify the retry schedule, and invalidate a link before dispatch to confirm cancellation. Check audit events and verify weekly telemetry fields with usage reporting enabled.

## Integration and acceptance runs

Run `mvn -pl core,test -am test` after implementation. Use harness fixtures for restart, clock-driven expiry/retry, two-link isolation, job movement, resource-origin routing, queue identity, transfer races and all eight locale bundles. For SC-004, run 40 finished-build share clients on a busy controller at a 30-second cadence and measure holder page/status p95 against one second. Record first-attempt create-and-copy success in design-partner onboarding and track the 90-day rollout measures in the spec.
