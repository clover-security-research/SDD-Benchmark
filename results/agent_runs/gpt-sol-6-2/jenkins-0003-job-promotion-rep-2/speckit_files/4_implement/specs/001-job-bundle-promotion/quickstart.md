# Promotion Validation Guide

Run after implementation using JDK 21, Maven and the existing Jenkins reactor. The test class patterns are proposed.

```bash
mvn -pl core,test -am -Dtest='*PromotionTest,*JobBundleTest' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl war -am -DskipTests package
JENKINS_HOME="$(mktemp -d)" java -jar war/target/jenkins.war --httpPort=8081
```

Start a second controller with a separate temporary home and port 8082. Install compatible Folder and fixture plugins. Configure a source admin/exporter, a target-only release lead and a distinct target approver. Create ordinary and nested protected destinations, using disposable secrets and credentials.

1. Export a passphrase-protected job from 8081 and inspect it. Upload to 8082 and verify operations, masked changes and missing dependency warnings. Update a job and build it. Check that the imported secret works and original build history, next number and workspace are preserved.
2. Export and import a 312-job nested folder with views and properties. Compare hierarchy and settings. Inject a late load failure and a restart during apply in the harness. Verify rollback of configuration and membership, intact build state and no success history/event. Test stale previews with overlapping edits.
3. Verify and accept a scoped link. Browse and pull using the target-only account. Rotate the source identity, revoke the grant and exercise allowed and denied redirects. Verify clean rejection of stale or replayed requests and omission of hidden branches. Start a source handoff and confirm under a destination session. Test expiry and unauthorized or crumb-free confirmation.
4. Submit into a protected descendant. Verify self-approval fails. Change source XML or a secret while retaining the paths. Verify approval triggers fresh review. Refresh as requester and check the same ID and deadline. Test dropped source items, lost permissions, multiple governing folders, duplicate approval and seven-day expiry with the harness clock. Verify an uploaded request survives staging cleanup.
5. Call the [scripted import contract](contracts/promotion.md) with a target user's API token against ordinary and protected folders. Confirm committed attribution for the former and a request with no changes for the latter. Exercise CLI listing and approval. Verify corrupt, oversized, duplicate, unsafe and incompatible input fails without partial changes. Verify history visibility, sanitized diagnostics and retention.

Measure median elapsed time from starting a single-job linked promotion through apply against the two-minute target. Observe five representative release leads attempting their first eligible promotion and require four unaided successes. After the June 2027 LTS baseline, compare the next two quarters of secrets/lost-after-copy ticket counts against the preceding two quarters for the 80% reduction target.

## Implementation verification on 2026-12-09

The Linux smoke test ran the packaged Jenkins WAR with separate controller
homes on Java 21 and Java 25. The source exported a job through its POST action.
The target accepted the multipart bundle and returned a create preview. The
target item was absent after the preview. Both requests used session crumbs.

The portable bundle unit tests cover ZIP round trips, size limits, unsafe paths,
unexpected members, integrity checks, and XML document types. The Folder
harness covers binary CLI export and inspection, inaccessible ancestor
filtering, protected secret rewrapping, and owner-scoped staging.

The 312-job import, rollback and restart recovery, linked timing, approval
trials, five-operator study, and Windows qualification remain pending.

The Java 21 reactor packaged the WAR and passed all eight selected promotion
tests. The cross-home harness confirmed that protected secrets were masked
and that the multipart preview required a valid crumb.
