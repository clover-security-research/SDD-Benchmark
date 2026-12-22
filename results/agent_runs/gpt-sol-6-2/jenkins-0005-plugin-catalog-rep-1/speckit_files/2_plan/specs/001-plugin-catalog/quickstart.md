# Plugin Catalog Validation

Run from the repository root after implementing the plan. Use JDK 21 or 25, Maven 3.9.6+, and the frontend toolchain provisioned by the reactor. See `CONTRIBUTING.md`.

```sh
mvn -pl core,test -am test -Dtest='*PluginCatalog*' -Dsurefire.failIfNoSpecifiedTests=false
mvn -pl war -am package -DskipTests
JENKINS_HOME="$(mktemp -d)" java -Djenkins.security.SystemReadPermission=true -jar war/target/jenkins.war --httpPort=8080
```

Name the domain and harness suites to match `*PluginCatalog*` and check the reactor reports include tests from both modules. For manual verification, use a disposable restart-capable controller, an installed fixture plugin and controlled signed test repositories with compatible releases and dependency and advisory fixtures. Configure separate administrator, reader, two Steward and auditor accounts. Assign the auditor Overall/Read and Overall/SystemRead, and assign the Stewards Overall/Read and Plugins/Install. Use a proxy and public test endpoints for ordinary vendor previews. Use controlled mock transports in automated tests for destination-policy and timing cases.

| Scenario | Steps and expected results |
|---|---|
| Enablement and authorization | Start with the feature off and verify no catalog execution. Enable it and confirm installed plugins are pinned. Disable and re-enable with work queued and confirm it resumes eligibility. Verify a Steward cannot change policy, remove entries, Apply now or use legacy administration. Check read-only access and direct endpoint permissions. |
| Approval and activation | Submit as reader. Approve twice as one Steward, then edit justification and confirm a single approval remains. Change source or version and confirm the approval revision resets. Sign off as two distinct Stewards and verify one entry and queue intent. With cron configured, let a window process it while a build runs. Confirm Pending restart until the build finishes and Installed after restart. Reject another request with a comment and verify no action. |
| Policy, site and rollback | Register and test an authenticated signed private site, then resolve overlapping public and private plugin IDs in priority order. For a 3.4 entry exercise 3.4.1 and 3.5, then mark the selected patch warned and verify advisory skip. Exercise dependency failure, missing and corrupt artifacts, deletion of a bound site and removal of a queued entry. Test immediate rollback from backup and source, no-schedule Apply now, duplicate window triggers and the automatic upgrade hold after rollback. |
| Vendor preview and trust | Submit public metadata and archive URLs. Test JSON, JSONP and multi-plugin selection, then login and missing pages, redirect rejection, oversized content and timeout. Check the 20-second, 5 MB and 2 KB limits. Establish independent trust, then change served bytes and confirm integrity failure before installation. |
| Audit and restart recovery | Inspect the UI and queue API while queued, running and terminal. Export decisions as reviewer and auditor. Check actors, timestamps, SHA-256 and request linkage, and verify secrets are absent from form output, export, diagnostics and logs. Stop the fixture between replacement and activation and verify recovery. Use an injected clock for 399- and 400-day retention assertions. |
| Release acceptance | Walk the workflow with keyboard and screen reader and review WCAG 2.1 AA. Run the 40-action window with builds finishing in time and measure through restart. Measure design-partner request-to-installed time and first-attempt submission and tracking, verify zero administrator actions after setup on the representative path, and capture before/after administrator holder counts with the same method. Validate companion-plugin configuration and both repository setup guides. |

To verify the machine-readable queue, authenticate with a disposable reader API token and run:

```sh
curl --fail --user "${CATALOG_READER_USER}:${CATALOG_READER_API_TOKEN}" \
  http://localhost:8080/plugin-catalog/queue/api/json
```

Compare the result with the [interface contract](contracts/plugin-catalog.md) and the visible queue. Use the [data model](data-model.md) for lifecycle and retention expectations.
