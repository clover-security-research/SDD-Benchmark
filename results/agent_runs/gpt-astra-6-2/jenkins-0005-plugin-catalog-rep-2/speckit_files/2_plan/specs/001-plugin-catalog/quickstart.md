# Plugin catalog validation guide

Use this guide on the implemented feature. Run commands from the checkout root with JDK 21 or 25 and Maven 3.9.6 or later. Use a disposable controller with restart support, a matrix authorization strategy and separate administrator, requester, two Steward and auditor accounts. Grant all five Overall/Read, each Steward Plugins/Install, and the auditor Overall/SystemRead. Give a sixth reader Overall/Manage for the delegation check.

## Build and launch

```sh
mvn -am -pl war,bom -DskipTests install
mvn -pl core,test -am -Dtest='*PluginCatalog*,PluginManagerTest,UpdateCenterTest' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl war -DjenkinsHome="$(mktemp -d)" hpi:run
```

Open `http://localhost:8080/jenkins/` and complete setup. The focused command includes existing Plugin Manager/Update Center regressions and planned catalog tests. Confirm the catalog tests actually ran in the core and harness Surefire reports. See [the build guide](../../CONTRIBUTING.md) for launch options.

Prepare controlled fixture repositories with valid test-signed metadata, archives and matching checksums. Include pipeline-graph-view 3.4.0, a required dependency, and a private git 5.7.0-nw3. Stage later versions and advisories separately so each scenario controls when a refresh can discover them. Permit the fixture vendor destination in the controller configuration. Keep signature verification enabled. Use the controller proxy and a private-site test token to check authenticated requests and redaction.

## Run the acceptance journey

1. Start with a plugin installed, the catalog off and no schedule. As administrator enable it under Manage Jenkins → Security. Compare the seeded Pinned version with Plugin Manager. Disable and re-enable, then confirm the entry's identity and creation time persist. Queue an install as Steward and remove its entry as administrator before Apply now. Verify the action cannot install and that removing an installed entry leaves the installed plugin available. Confirm the Overall/Manage reader cannot queue an upgrade.
2. As administrator set a maintenance schedule with a near-future firing time in the displayed controller zone. As requester file a justified pipeline-graph-view 3.4.0 request. Review the source, dependencies and warnings. Approve as Steward A twice and confirm Pending. Edit the justification and confirm that approval still counts. Change the artifact and confirm old sign-offs remain visible but require reconfirmation. Select the original artifact again, reconfirm as A and approve as B. Verify one Latest patch entry and one queued top-level action. Let the scheduled window run. After restart confirm Installed, version and request link as requester. As auditor export the chronological record and reconstruct identities, revisions and timestamps. Repeat with A as requester and first approver. On another pending request reject with a reason and confirm the queue is unchanged.
3. File a vendor request against a fixture landing page. Check response status, media type and a maximum 2 KB inert, redacted excerpt. Edit to a valid permitted archive through a permitted redirect, then check plugin ID, version, core, dependencies and size. Exercise wrapped multi-plugin site JSON and select one plugin. With a slow, oversized or disallowed redirect fixture, verify a bounded failure, no approval-to-install transition, at most 5 MB read and a result within 20 seconds. Replace a reviewed archive before the window and confirm identity mismatch blocks installation.
4. Register a private site as A, test it, and check signature status and plugin count. Try an incorrect certificate and verify the failure explanation. Confirm B cannot change A's credentials or delete A's site. With private and project sites offering git, place the private site first. Publish private 5.7.1-nw1, then run a window against the installed 5.7.0-nw3 Latest patch entry. Check the selected version and source in history. Verify private test-token values are absent from pages, JSON and logs. Remove a site while its source-specific action is pending and confirm a visible failure with earlier provenance intact.
5. Publish 3.4.1 and 3.5.0 and run a window for the 3.4.0 Latest patch entry. Expect 3.4.1. Run Roll back now during a controlled running build, allow the build to finish, and verify the previous version after safe restart. With no backup, select a listed version for the next window and verify it waits. Introduce a warning on a required transitive dependency or rollback target and verify “Skipped — security warning”, the advisory link and unchanged affected installation. Repeat with a checksum mismatch or missing dependency metadata and verify the visible failure reason.
6. Compare the Queue page with its JSON as a reader. Supply the reader's API token through a protected local netrc file. Check queued, running and completed rows against the [data model](data-model.md), including source, digest, actor, request and timestamps as available.

   ```sh
   curl --fail --silent --show-error --netrc-file "$CATALOG_NETRC" \
     http://localhost:8080/jenkins/plugin-catalog/queue/api/json
   ```

   Read the controller's `logs/plugin-catalog-audit.log` and the `jenkins.plugincatalog.audit` logger. Match window start and finish, decisions, action results and INFO downloads with the queue. Use a harness clock to check that completed actions age out at 400 days from completion and pending work survives. Walk every catalog page with a keyboard and screen reader, including site reordering, preview errors, sign-off and status updates. Check labels, focus, contrast and feedback against WCAG 2.1 AA.

## Measure the pilot

Queue 40 actions, record window start and recovery after the final required safe restart, and compare elapsed time with 15 minutes. Record build-drain time inside that interval and allow every build to finish. For each pilot month report request count, filing-to-approval time, median filing-to-installed time against one business day using the partner's business calendar, and rollbacks per completed install or upgrade. Compare administrator-holder counts using authorization records before and after delegation. Record the auditor's reconstruction, the number of warned versions installed (target zero), and whether a request reached Installed without administrator action after setup.
