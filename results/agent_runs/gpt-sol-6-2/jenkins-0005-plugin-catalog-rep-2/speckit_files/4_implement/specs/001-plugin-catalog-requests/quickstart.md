# Plugin Catalog Validation Guide

Run these scenarios after implementation. Use a disposable Jenkins home, JDK 21 or 25, Maven 3.9.6 or newer, and a restart-capable standalone controller. Prepare a fixture repository with signed metadata, an optional token, verified HPI/JPI artifacts, dependency and warning fixtures, patch and minor versions, and a retained backup. Allow fixture destinations in controller Security settings. Configure separate admin, requester, two Stewards and SystemRead auditor identities.

## Build and run

From the repository root:

```sh
mvn -pl core,test -am -Dtest='PluginCatalog*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -am -pl war,bom -Pquick-build clean install
JENKINS_HOME="$(mktemp -d)" java -jar war/target/jenkins.war --httpPort=8080
```

The focused test pattern is proposed for the implementation. The quick-build profile builds the WAR without running tests.

## Scenarios

1. **First enable and delegation.** Install a fixture plugin through the legacy Plugin Manager before enabling. Enable the catalog and confirm its installed version is pinned. Disable and re-enable to verify the original entry persists. Directly submit mutations as an Overall/Read user and as a SystemRead-only auditor, expecting denial. Confirm the auditor can read all catalog pages and export approvals.
2. **Request to installation.** As requester, file for an unwarned fixture with a required dependency. Approve as Steward A, edit justification, then approve as Steward B. Replay or race the second approval with the same candidate revision. Expect two distinct sign-offs, one admission and one initial install action. Repeat with a material edit and require two sign-offs on the new revision. Confirm rejection requires a comment. With no cron, verify queuing waits. Configure a near-term cron window for the delegated journey and confirm Installed after safe restart with no further administrator action.
3. **Site ownership and precedence.** Register two signed private sites listing the same plugin as the project site. Check signature status, count and absence of token values in views and logs. Move a site as its owner and verify root and dependency resolution use the new precedence. Confirm unrelated Stewards cannot edit, delete or move it. Delete the source and verify the installed plugin remains.
4. **Vendor previews.** Preview signed plain/wrapped metadata and a direct archive. Select a single candidate from multi-plugin metadata. Exercise login-page, oversized, slow and denied-redirect fixtures via the controller proxy. Expect the limits and sanitized diagnostics in the [interface contract](contracts/plugin-catalog.md). Verify preview-only evidence cannot authorize an unverified install.
5. **Maintenance and recovery.** Anchor Latest patch to 3.4 and advertise 3.4.1 and 3.5 in verified inventory. Expect 3.4.1. With a build running, confirm safe restart waits for drain and overlap starts no second batch. Repeat with a warned dependency and a separate valid action. Expect the affected action to link the advisory and the independent action to proceed. Test deleted entries, unavailable sources, corrupted artifacts and interruption/restart recovery. Confirm Roll back now validates a backup, records restart and holds the restored version against automatic upgrade. Exercise fallback from a site and warned or missing rollback versions.
6. **History and release.** Inspect `/plugin-catalog/queue/api/json` as Overall/Read and compare provenance, statuses, actors and timestamps against the UI. Use a controllable clock in tests to verify retention just before and after 400 days and confirm approvals remain exportable. Review focus order, screen-reader names, errors, keyboard operation and contrast. Validate JCasC binding and export confidentiality with the companion release.
7. **Design-partner measurement.** Time a 40-action eligible run from window start through confirmed restart, recording build drain separately. Measure median business-day request-to-installed duration in the partner's business calendar, monthly request count, filing-to-second-approval time, rollback rate per applied change, and baseline/follow-up Overall/Administer holder counts. Verify against SC-001 through SC-007 in [the specification](spec.md).
