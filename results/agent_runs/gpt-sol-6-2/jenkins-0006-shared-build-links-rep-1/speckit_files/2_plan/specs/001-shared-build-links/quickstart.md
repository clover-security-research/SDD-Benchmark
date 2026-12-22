# Quickstart validation

Run after implementation from the repository root with JDK 21 or 25 and Maven 3.9.6+. Use a disposable Jenkins home, install compatible folders, JUnit, Pipeline and Mailer adapters for their scenarios, and configure a local SMTP sink and permitted test chat endpoint.

```sh
mvn -am -pl war,bom -Pquick-build clean install
java -DJENKINS_HOME="$(mktemp -d)" -jar war/target/jenkins.war --httpPort=8080
```

Set the Jenkins URL. Optionally configure and test a distinct resource root with a separate browser origin. Create an administrator, a Job/Configure owner, a read-only creator and a second creator. Disable anonymous Overall/Read and Job/Read. Enable preview sharing and create a folder containing parameterized upstream and downstream jobs with recorded causes, published JUnit results, an annotated masked console and an archived file large enough to interrupt. Enable external reruns and allow one string and one choice edit.

| Scenario | Actions and expected result |
| --- | --- |
| Create and scope | Create two links selecting different sections. Open each in signed-out browsers and alternate page and JSON calls. Use direct section requests and conditional headers. Check status, content isolation, no-store and absent unauthorized fields. Repeat on both origins with a context path and verify ordinary Jenkins routes stay restricted. Test the eight locale bundles |
| Automation | Create equivalent links with the same actor using dialog, REST, CLI and Pipeline. Compare response fields and negative validation, and toggle the Job/Read implication with and without an explicit grant |
| Running build | Keep a console-enabled link open for a running build. Observe five-second updates and stop at completion. Confirm annotations and masked text download match the build console and a fresh finished page starts no poll |
| Lifecycle and inventory | Extend a live owned link, Share again and compare independent state. Disable sharing at each policy level, check Gone on the next request, then re-enable and verify restoration for live links. Revoke through creator, owner and admin controls including filtered bulk selection. Lower the max, advance past expiry, remove the creator, restart, move/rename and finally delete the job. Confirm required outcomes and audit records without usable URLs |
| Related | Follow upstream and downstream links, then add a new related build in an already authorized job. Check deduplication, cycles, deleted builds and direct requests for a build outside the graph. Related views have no rerun or artifact access |
| Downloads | Create a three-download link. Use the holder flow to open a transfer, interrupt after partial progress, then resume the same URL using `curl -C - -o artifact.partial "$TRANSFER_URL"` with the bytes already in that file. Compare the completed file to the source and verify one completed download. Complete a second transfer, then compete for the final slot with two new transfers. Check the cap, filename and exhaustion notice. Repeat with an abandoned reservation, restart and changed representation |
| Rerun | Submit an allowed edit and observe queue-to-build progress and the exact cause text from the spec. Submit an invalid choice, a change to an unapproved parameter type and a request after disabling the job. Check queue size and ensure a second link cannot read the first link’s status |
| Delivery | Test each supported chat card and email using local sinks. Defer delivery for a running build and abort it. Confirm the final result and link. Simulate retryable responses and verify 1/5/15 minute spacing, restart recovery, cancellation on revocation and redacted failure diagnostics. Check that disallowed egress is denied and private recents are masked |
| Rollout and metrics | Boot a clean controller with the rollout setting and upgrade a pre-feature home. Check default-on and default-off respectively. Exercise telemetry with opt-in off and on and inspect weekly aggregates |

Run the feature’s controller tests in the test reactor after implementation. Use the unit tests to cover policy deadlines, traversal, authorization and accounting transitions. Use harness time control for expiry, reservation leases and retries.

```sh
mvn -pl test -am -Dtest='jenkins.share.*Test' -Dsurefire.failIfNoSpecifiedTests=false test
```

For SC-004, serve 40 links with mixed section selections to one representative release, polling at 30-second intervals. Compare with the same controller at idle using Java Flight Recorder and heap samples, record p99 additional serving memory and check every response against expected link scope. For SC-005 use the lifecycle and interrupted-transfer scenarios above. For SC-006 observe representative users doing create, copy and signed-out open without assistance and record first-attempt completion. Track anonymous permission changes, recipient time to first view and sharing support tickets during the LTS observation window for SC-001–003.
