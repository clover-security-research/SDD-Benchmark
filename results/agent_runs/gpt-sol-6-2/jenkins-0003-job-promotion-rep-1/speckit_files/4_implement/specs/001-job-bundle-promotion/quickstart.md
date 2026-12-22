# Promotion validation guide

Run these checks after implementation. Use JDK 21 or 25, Maven 3.9.6 or later and disposable Jenkins homes. Install compatible Folder and Credentials plugins on both controllers and use test credentials and secret values only.

## Build and start

From the repository root:

```bash
mvn -am -pl war,bom -Pquick-build clean install
JENKINS_HOME="$(mktemp -d)" java -jar war/target/jenkins.war --httpPort=8081
```

In another terminal at the repository root:

```bash
JENKINS_HOME="$(mktemp -d)" java -jar war/target/jenkins.war --httpPort=8082
```

Complete setup on both controllers. Create a requester, an independent folder approver and a user without promotion permissions. Create a development job with distinguishable configuration and a supported embedded test secret. Create a matching production job, run a build, and record its build URL, next build number and workspace location. Add a nested folder fixture with views and properties.

## Exercise the feature

| Scenario | Action | Expected result |
|---|---|---|
| Linked update | Register and verify dev in the production folder, then accept the target fingerprint and grant one source subtree on dev. As requester select Promote from…, inspect and apply. | Preview shows masked changes and dependency warnings. The original build, next build number and workspace survive. The test secret works without re-entry and the target actor appears in history. Repeat with identical configuration to verify zero writes and new history. |
| Portable migration | Export the fixture folder using a passphrase and import under another name. Repeat with a wrong passphrase and an out-of-scope user. | Relative paths, settings and supported secrets survive. Rejected imports leave the destination untouched. |
| Protected request | Protect a parent folder, submit from a descendant, and try self-approval. Have the second user review. Change the linked source before approving, refresh and approve the resulting generation. | No preapproval writes. Self-approval fails. The changed proposal requires fresh review. Committed history identifies both actors. |
| Handoff | Start Promote to… on dev and open the target reference as an unauthorized user and then as an eligible signed-in user. | Unauthorized access reveals no preview. Eligible access opens a preview and waits for explicit Apply. |
| Automation | Send preview-and-apply requests using an API token to ordinary and protected destinations using the [interface contract](contracts/promotion.md). | The first records the token actor and the second returns a pending request. |
| Scale and usability | Export, preview and apply a representative 312-job folder. Time the linked single-job workflow with five representative release leads. | The folder survives with settings and authorized items, memory does not scale with archive payload size, median completion is under two minutes, and at least four leads complete on the first attempt. |

## Integration checks

Run the planned harness tests once the promotion test classes exist:

```bash
mvn -pl test -am -Dtest='Bundle*Test,Promotion*Test' -Dsurefire.failIfNoSpecifiedTests=false test
```

Cover injected failure on the final item, mid-apply restart, concurrent approval and ordinary item mutations, stale baselines, expired and replayed peer requests, oversized and malformed archives, link identity rotation, and upload retention beyond ordinary staging. Check restored disk and live configurations, removed creations, unchanged build state, no successful rollback history, once-only logical audit events, and sanitized outputs across UI, CLI, HTTP and logs. Verify protected approval attribution and the counters and timing metric. Assess the support-ticket reduction after release against the baseline specified in SC-005.

## Implementation validation

The paired run used a Java 21 source and a Java 25 target with the Folder and Credentials fixtures active. The 312-job portable migration preserved all 325 items and the nested folder settings. The target completed that run with a 512 MiB maximum heap. Export, preview, and apply took 56.28 seconds. Five scripted linked promotions had a median of 0.37 seconds.

The paired checks covered a migrated embedded test secret, preserved build history and next build number, unchanged repeats, protected requests, self-approval rejection, linked changes requiring a fresh generation, signed-in handoff with explicit apply, API-token attribution, peer replay, identity rotation, expiry, and oversized uploads. CLI export, inspection, and apply passed. The documented V1 example was accepted by bundle inspection.

Eight promotion integration tests passed on Java 21 and Java 25. The tests covered preserved workspaces, wrong passphrases, malformed bundles, stale destinations, final-item failure with rollback, interrupted-write recovery, conflicting ordinary mutations, competing approval claims, and audit delivery retry.

T031 remains open for the first-attempt usability session with five representative release leads. The scripted timing records controller behavior. The support-ticket measurement for SC-005 is recorded in the specification for the two quarters after the LTS release.
