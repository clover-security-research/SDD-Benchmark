# Validation quickstart

Use JDK 21 and Maven 3.9.6 or later. Prepare Unix and Windows agent images with Java, an externally retained host key and access to the configured HTTPS controller URL. Run manual scenarios on a disposable Jenkins home after implementation.

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl war hpi:run
```

Use the [interface contract](contracts/interfaces.md) for enrollment and CLI inputs. With CLI access configured, run `java -jar jenkins-cli.jar -s "$JENKINS_URL" -auth @"$JENKINS_AUTH_FILE" list-agent-pools`, then run token create and revoke for the test pool. Confirm the default use and expiry, and verify that the revoked token returns 401 without disconnecting the existing member.

1. Configure two pools with distinct allowed labels, an administrator, a maintainer delegated to only one pool and a reader. Queue matching Freestyle and Pipeline builds plus an unlabelled build. Launch from Bootstrap. Expect the matching build to start within 60 seconds of boot and the unlabelled build to stay off the pooled agent. Smoke-test all four bootstrap formats on their indicated platforms.
2. Exercise settings, credentials, Keep and removal through the UI and CLI. Verify scoped delegation, ceiling protection, denied cross-pool actions, and authorized bootstrap disclosure. Request pool JSON and XML with `depth=1` and a deeper view and verify that secrets are absent from every projection.
3. Use approved mock inventory endpoints for allow, deny, timeout, invalid reply and policy-disallowed redirect. Confirm inventory labels are filtered, explicit denial survives allow fallback, and diagnostic tests neither consume uses nor create members. Check activity and telemetry for redaction.
4. Rebuild with the retained key at full capacity. Expect the same node and workspace with refreshed labels and executors. Move with source approval and destination capacity. Check both audit streams and verify failed moves preserve source membership. Try a conflicting name, unauthorized label and an outdated connection credential after removal and recreation. Verify authorization holds through native node operations.
5. Race requests for the last seat, last use and same normalized name. Race pool deletion and revocation with in-flight admission. Exercise restart recovery around commit and verify members, counts and activity agree. Use a controllable clock for rotation and retention coverage. In the UI, disconnect two agents, mark one Keep, let retention expire and verify that only the continuously offline non-kept member is removed. Repeat with a reconnect before the deadline.
6. Run the completed harness coverage using `mvn -am -pl test -Dtest='*AgentPool*Test,WebSocketAgentsTest,JNLPLauncherTest' -Dsurefire.failIfNoSpecifiedTests=false test`. On an eight-vCPU reference controller, run 300 simultaneous enrollments with sufficient seats and uses. Record completion within 60 seconds, unrelated completion before a stalled hook times out, and no-hook p95 below 500 ms. Record deployment adoption measures separately after release.
7. Restart with `-Djenkins.agentpools.enabled=false` and verify the navigation, endpoints and commands are unavailable. For migration, map Swarm name to `requestedName`, labels to `labels` and executors to `executors`. Verify each value still passes pool authorization and replace the Swarm launch step with enrollment and the inbound launcher.
