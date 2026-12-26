# Validate Plugin Catalog & Self-Service Plugin Requests

Run these scenarios on the implemented feature. Use a disposable controller and fixture plugins suitable for the checkout's Jenkins core version. Source and lifecycle expectations are in [the contracts](contracts/) and [the data model](data-model.md).

## Build and run

From the repository root, use JDK 21 or 25 and Maven 3.9.6 or later. Build the WAR and test dependencies, then exercise the catalog tests planned for the core and test modules. Confirm the Surefire summaries include catalog cases in both modules. The reactor flag below lets prerequisite modules with no matching cases build.

```sh
java -version
mvn -version
mvn -am -pl war,bom -DskipTests install
mvn -am -pl core,test -Dtest='*PluginCatalog*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl war hpi:run -DjenkinsHome="$(mktemp -d)"
```

Open the development controller at `http://localhost:8080/jenkins/`. For the safe-restart acceptance run, use a restart-capable controller with a persistent test home and the built `war/target/jenkins.war`. Use JenkinsSessionExtension in automated tests to run assertions across sessions on the same home.

## Prepare the controller

Create an administrator, Ola with Overall/Read, Tomasz and Rita with Overall/Read and Plugins/Install, and an auditor with Overall/Read and Overall/SystemRead. Enable permission delegation with the test harness's authorization strategy or an equivalent matrix configuration. Install one fixture plugin before enabling the catalog. Keep ordinary Plugin Manager signature checking enabled.

Use controlled fixture sites serving signed metadata and matching archives. Prepare a project-style site with pipeline-graph-view 3.4, 3.4.1 and 3.5, and a private site with git 5.7.0-nw3 followed by 5.7.1-nw1. Publish the later versions only when the scenario calls for them. Supply each release's required dependencies. Provide a vendor landing page, a wrapped vendor update site and a vendor archive. Configure allowed fixture destinations and a recording controller proxy. For history and retention checks use a controllable clock in the harness.

## Acceptance runs

| Exercise | Expected observation |
| --- | --- |
| Enable the catalog as administrator in Manage Jenkins → Security. Edit the seeded entry, disable, then re-enable. Inspect it as a Steward. | Catalog starts disabled. The installed version is initially pinned. The edit survives re-enablement. A Steward can queue an eligible action. Only an administrator can change the policy, set a schedule or Apply now. Existing Plugin Manager administration still works. |
| Have Ola request pipeline-graph-view 3.4 with a justification. Have Tomasz approve twice and Rita approve once. Leave the schedule empty, restart the controller, then set a window in the displayed controller time zone. Hold one build open at window end, then finish it. | Ola sees pending after the first distinct approval. Exactly one Latest patch entry and one queued install link back to the request. Work survives restart. Safe restart waits for the build, and Installed appears only after Jenkins loads the expected version. Publish 3.4.1 and 3.5. The following window upgrades to 3.4.1. |
| Register the private site as Tomasz, test its certificate and token, then drag it ahead of the project site. File a request for the internal git release and obtain two distinct approvals for its Latest patch entry (use an unseeded git fixture). Queue the resulting install through that approval. Publish the private patch after the first window. Repeat the connection test with a mismatched certificate. | Success reports verification and plugin count. Both versions resolve from the first site listing git. The failing test explains verification failure. Rita can view the site but cannot edit it. Token values are absent from returned forms, queue, logs and exports. The proxy records metadata and archive traffic. |
| Have Ola file the vendor landing page, then replace it with the archive. Repeat with wrapped metadata listing two plugins. Test a slow response, an oversized response and a redirect to a destination outside the configured policy using the fixture transport. | Preview shows status, type and at most 2 KB of inert diagnostic text for the landing page. Valid previews show ID, version, size, core and dependencies. A wrapped site requires selection of one candidate. Bound the entire preview to 20 seconds and 5 MB. The recording transport observes no disallowed destination fetch. |
| Have Tomasz file a request and approve it. Edit its justification as Tomasz, inspect the revision history and have Rita approve. Export as the auditor. Separately reject a pending request with a comment. | The export identifies both approvals, reviewed revisions, edit, times and resulting queue link. A second approval by the same identity leaves the request pending. Rejection closes the request without an entry or action. Verify the auditor can browse all pages and export with read-only controls. |
| Queue a rollback as Rita, first using a local backup and Roll back now, then on a fresh fixture without a backup using an eligible listed version for the next window. | Verify the actual restored plugin version after safe restart and the actor and timestamps in the results. The continuing catalog policy applies again in the next evaluation. |
| Approve a version, publish an active advisory for it before execution and inspect the queue. Repeat for a required dependency and a rollback target. Separately remove an entry after queueing, remove a site, provide an unsatisfied dependency, and return an artifact with a checksum mismatch. | Each affected action has an attributable result. Warned targets show “Skipped — security warning” with the advisory. An unresolved required dependency blocks the parent. Removal leaves installed versions in place. An entirely skipped run causes no restart. |
| Start overlapping triggers and reload the controller during a window in the harness. Compare the queue page and its JSON as Ola, then repeat as a user without access. Advance the clock to either side of 400 days after completion. | One queue action produces one installation. Visible JSON values match the page, including download identity, digest, actor, times and request link when known. Both interfaces enforce read authorization. Pruning uses completion time and preserves pending work. |

For a direct API check, use the controller URL including its context path. Curl prompts for the account's API token when passed only the username.

```sh
JENKINS_URL=http://localhost:8080/jenkins
curl --fail --silent --show-error --user ola "$JENKINS_URL/plugin-catalog/queue/api/json"
```

Traverse filing, review, site reorder and queue results by keyboard. Inspect focus, accessible names, diagnostic announcements and contrast against WCAG 2.1 AA. Compare the dedicated audit history with the changes made during each run.

## Design-partner measurements

On a representative controller, queue 40 actions, log window start, build-drain start/end, and the first successful controller availability check after restart. Include drain time in the under-15-minute target. Record action results and loaded versions alongside the timing. From partner histories report monthly submission count, filing-to-approval time, filing-to-installed time in business hours, and rollback rate. Agree the business calendar with each partner and compare administrator counts before and after delegation. Check the median filing-to-installed time against one business day and verify the scheduled two-Steward flow required zero administrator actions after setup.

## Local acceptance record — 2026-12-25

A loopback signed repository supplied 40 distinct plugins named `catalog-fixture-1` through `catalog-fixture-40`, all at version `1.2.0`. A freestyle build held an executor when the maintenance window started at 23:40:16.614 UTC. Drain started at 23:40:22.230 and Jenkins announced that builds had drained at 23:40:25.261. A supervisor restarted the same controller home after its safe-restart exit. At 23:40:42.290 the queue API reported 40 installed actions and the controller had 40 active fixture wrappers with the expected versions. Elapsed time through the HTTP availability check was **25.68 seconds**, including drain and restart.

These measurements describe a local fixture. Partner calendars, production filing-to-installed latencies and administrator counts before and after delegation were unavailable. The March weekly and June LTS release owners have yet to confirm inclusion.

Chromium filed a request as Ola and submitted approvals as Tomasz and Rita using Enter. The audit log attributed both votes to their respective accounts. The catalog, request detail, Sites, Maintenance, History, Queue and rollback pages returned HTTP 200, exposed keyboard focus and produced zero axe-core WCAG 2.1 A/AA violations in the page content. This automated check does not certify WCAG conformance.

A second run exercised scheduled dispatch with one filed request and 39 tracking entries. After setup, Ola filed the request, Tomasz and Rita approved it, and SYSTEM executed the scheduled window. The audit showed zero administrator interventions between filing and installation. The window started at 23:43:32.211 UTC, drain ran from 23:43:51.940 to 23:43:55.034, the controller recorded availability at 23:44:10.112, and the first successful queue read followed at 23:44:10.281. All 40 fixture wrappers loaded version `1.2.0` in **38.07 seconds**. The fixture monthly report counted one request, 654 ms to approval, 39,575 ms median filing-to-install business time, zero pending requests, zero failed actions and zero rollbacks out of 40 changes. Its synthetic calendar used weekdays in UTC from 00:00 to 23:59:59.

The Sites journey also changed the position with the arrow keys, checked the live status announcement and submitted the move with Enter. Audit history recorded the expected site ID, position and actor.

The Maven WAR/BOM build passed on Amazon Corretto 21 and 25. The focused suites passed on both JDKs with three core tests and fourteen Jenkins harness tests, including a persisted-controller restart, advisory-blocked dependency, private repository and proxy checks. SpotBugs reported zero findings on the final JDK 21 build.
