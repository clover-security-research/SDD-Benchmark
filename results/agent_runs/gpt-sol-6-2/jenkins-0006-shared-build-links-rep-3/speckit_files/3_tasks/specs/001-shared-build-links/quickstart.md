# Shared Build Links validation guide

Run these scenarios once the implementation is available.

## Setup

Use JDK 21 or 25 and Maven 3.9.6 or later, as described in `CONTRIBUTING.md`. From the repository root:

```sh
mvn -am -pl war,bom -Pquick-build clean install
java -jar war/target/jenkins.war --httpPort=8080
```

Complete setup with an administrator, leave anonymous read disabled, and enable sharing in global configuration. Create a folder with a build job, upstream and downstream jobs, and a test job with a mutable string, a choice and a different parameter type. Archive a large file with a known digest and publish test reports. Configure an isolated resource origin, a mock provider approved by egress policy, and configured Mailer for the optional email test. Use a second browser profile for the signed-out holder. See [interface contracts](contracts/interfaces.md) for request formats.

## Acceptance scenarios

1. Create Summary-only and Console/Tests links on the same run using the UI and repeat creation via REST, CLI and Pipeline. Open both signed out on the configured origin. Compare page, JSON and direct section requests in both orders. Check masking and console refresh at five seconds on a running build, then verify it stops at completion. Check that internal navigation is absent.
2. Remove the creator's permissions and confirm the holder still works. Rename and move the job and recheck destination policy. Disable and re-enable folder/job/controller policy and an optional section. Lower and then raise the lifetime limit. Revoke through job management and admin bulk actions. Check the next holder request for each surface, including the 404 versus 410 cases. Restart and verify records, counters, expiry caps and deferred work persist. Delete the original build and confirm its grant returns 404.
3. Make a one-download link. Download disjoint ranges using the same transfer URL starting with a tail range, then finish the file and verify its digest and filename. Interrupt and resume a separate transfer. Race two transfer IDs for the last slot. Confirm only one budgeted transfer completes and Summary remains usable. Repeat with a plugin-backed archive store.
4. Add a downstream run after creating the grant. Revisit the related list and open an eligible build by its job path and number. Verify nested folders, deleted runs, cycles and root-only sections. Submit Re-run with valid edits and confirm the cause, original unedited values, queue authorization and scoped progress. Disable the job and repeat submission to verify rejection.
5. Send a sample card and confirm no live URL appears. Exercise immediate and deferred delivery, including abort, provider timeouts and retry delays using a controllable clock. Revoke before dispatch and verify the skipped outcome. Verify webhook recents are private and masked, audit entries contain only the correlation ID, and telemetry reports aggregate fields only when enabled.
6. Exercise upgrade, explicitly enabled upgrade and fresh install configurations at rollout boundaries. Verify holder UI strings in all eight launch locales.
7. Poll 40 links with mixed permissions to the same finished build every 30 seconds. Measure incremental controller heap relative to the same controller and build at idle using JVM instrumentation after warm-up. Sample through repeated overlapping polling cycles, verify 99th-percentile sharing overhead below 64 MB and check every response against its link and policy.

Run the Jenkins integration suite with `mvn -pl test -am test`. Include restart, policy and queue/authentication cases in the controller harness and use controllable HTTP clients and provider fixtures for transfer and delivery cases. See [data model](data-model.md) for expected persisted state.
