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

## Audit measurements

The controller appends events to `$JENKINS_HOME/plugin-catalog-audit.jsonl` and emits the same events to `jenkins.plugincatalog.audit` at INFO. Join `request-submitted` and `request-accepted` on the request ID for time to approval. An `action` event lists its action ID first, followed by its linked request IDs. Join successful activation events to submission events to calculate request-to-installed time. Count submissions by UTC calendar month and divide successful rollback events by all activated actions to calculate rollback rate. The audit and approval records remain available after terminal queue rows expire.

## Configuration as Code integration

`CatalogConfiguration.applyConfiguration` validates and applies ordered sites, entries, and controller-local cron as one snapshot transaction. The configuration provider passes imported site credentials as `Secret` values keyed by site ID. Configuration projections exclude saved tokens. The companion plugin's integration and round-trip validation remain release acceptance items.

## Release acceptance record

The signed local fixtures contain a 3.4 series, a later release with an advisory, and a required dependency. The repository signing key used to create the fixtures was discarded. The harness stages those archives and restarts its controller session to test activation recovery.

On a disposable controller running the packaged WAR, a window downloaded 40 distinct signed fixture plugins and reconciled all 40 as Installed in 39.9 seconds from the window start. A 12-second freestyle build was running at dispatch and finished successfully before the single safe restart. The audit recorded 40 verified downloads and 40 installed outcomes.

Production pilot work is pending. Before the 16 March 2027 weekly target, confirm the timing on the production-like fleet, keyboard and screen-reader checks, companion configuration integration, and acceptance criteria with the design partner. For the April production pilot and June LTS target, record business-day turnaround, administrator interventions and holder counts, approval and warning outcomes, and first-attempt usability using the same measurement definitions and account roster.

The catalog Jelly views passed XML validation. The markup review checked that fields have labels, tables have column headers, related actions use native links and buttons, and the navigation and disclosure controls work without custom keyboard handling. Record assistive-technology results on the deployment theme during release acceptance.

The packaged-controller smoke check returned HTTP 200 for the catalog, requests, sites, queue, history, and Security configuration pages.

All 13 catalog tests passed across the reactor and the focused evidence rerun. The final Maven package build succeeded with the queue export fix, including the evidence test against the default JSON URL.
