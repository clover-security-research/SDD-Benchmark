# Quickstart: validating the Plugin Catalog

> **Implementation notes (baseline check, T002/T068/T070)**
>
> - Baseline: the root `pom.xml` inherits from the `org.jenkins-ci:jenkins` parent POM (2.1413); the code uses only Java 17 language and library features, no deviation from the plan.
> - The environment this implementation was written in had no JDK or Maven, so nothing could be compiled or run there. The code was written against the APIs in this repository and has to be built and tested with the commands below before merging.
> - Performance (SC-007, SC-008): `WindowPerformanceTest` asserts the 15-minute budget for 40 actions and `SourceUrlPreviewTest#slowServerTimesOutWithin20Seconds` the 20 s preview budget. No measured timings are recorded here because the tests could not be run.
> - Integration tests use a throwaway signing key and certificate in `test/src/test/resources/jenkins/plugins/catalog/`; loopback fetching is enabled for them via the system property `jenkins.plugins.catalog.SafeFetcher.allowLoopback`.

Full contracts: [contracts/](contracts/); entities: [data-model.md](data-model.md).

## Prerequisites
- JDK and Maven as required by the repository `pom.xml`; from the repo root run `mvn -v` to confirm.
- Build once: `mvn -pl core -am install -DskipTests` (adjust to repository build docs).

## Automated checks
1. Unit tests: `mvn -pl core test -Dtest='jenkins.plugins.catalog.*Test'`
2. Integration tests: `mvn -pl test test -Dtest='jenkins.plugins.catalog.*Test'`
3. Regression of existing behavior (FR-045): `mvn -pl test test -Dtest='UpdateCenter*Test,UpdateSiteTest,PluginManagerTest'`

## Manual end-to-end (dev instance)
1. Start: `mvn -pl war jetty:run` (or `java -jar war/target/jenkins.war`) with a security realm and a matrix/role strategy giving a Steward user `Plugins/Install`, a reader with only Overall/Read, and an admin.
2. As admin, Manage Jenkins -> Security -> **Plugin Catalog** -> enable. Expect one *Pinned* entry per installed plugin and an `catalog.enabled` line in `logs/plugin-catalog-audit.log` (US2).
3. Set the window to a cron within the next minutes (or leave empty).
4. As reader, file a request for a plugin from the default site; as two different Stewards approve; expect entry (*Latest patch*) and a *Queued* queue item (US1).
5. Admin clicks **Apply now**; expect install of the plugin plus dependencies, status *Installed*, and one safe restart. Run again with nothing queued: no restart.
6. Register a private site (local signed update-center fixture from the integration tests) with a token; **Test connection** shows plugin count and signature OK; grep logs, queue JSON (`/plugin-catalog/queue/api/json`) and audit file for the token: no matches (US3, SC-011).
7. File requests with a valid URL, a 404, an HTML login page, a slow server (>20 s), and `http://169.254.169.254/`; verify previews per US4 and the refusal.
8. Approve then edit justification (approval stays); edit version (approvals cleared); export history JSON/HTML (US5).
9. Roll back via **Roll back** and **Roll back now** (US7); check a subsequent window does not re-upgrade (FR-032).
10. Disable the catalog: Plugin Manager behaves as before, queued actions do not run (FR-045).
