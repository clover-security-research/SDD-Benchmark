# Quickstart: validating the Plugin Catalog

Prerequisites: JDK and Maven as in `CONTRIBUTING.md`; run from the repo root.

1. Build core and run unit tests:
   `mvn -pl core test -Dtest='jenkins.plugincatalog.*Test'`
2. Run end-to-end tests (JenkinsRule):
   `mvn -pl test test -Dtest='jenkins.plugincatalog.*Test'`
3. Manual run: `mvn -pl war jetty:run` (see the `run` skill/`CONTRIBUTING.md`), then:
   - **Story 2**: Manage Jenkins → Security → turn on the catalog. Check that installed plugins appear as *Pinned*. Grant a user only Plugins/Install and confirm that they can't turn the catalog on or off, edit policies, or use Apply now.
   - **Story 1**: As a plain Overall/Read user, file a request with a justification. Approve as two different users. Press Apply now and watch the queue go from *Queued* to *Installed*.
   - **Story 3**: Register a private site with a test certificate. Check Test connection (plugin count, signature result). Confirm that the token never appears in pages, `/plugin-catalog/queue/api/json`, system log or audit log.
   - **Story 4**: File requests with a plugin file URL, a metadata URL, a login page URL, a 404 URL and `http://127.0.0.1/` and `http://169.254.169.254/`. Check the previews (loopback and metadata are refused and show no content).
   - **Story 5**: Serve 3.4.1 and 3.5.0 for a *Latest patch* entry at 3.4.0 and expect 3.4.1. Mark a version with a security warning and expect *Skipped — security warning*. Roll back and expect the previous version.
   - **Story 6**: Export a request's approval history. Check that Overall/SystemRead sees the pages read-only.
4. Regression: with the catalog off, run the existing `UpdateCenter*Test` and `PluginManager` tests and confirm there are no changes (SC-010).

Expected outcomes are those in the acceptance scenarios of [spec.md](spec.md); details in [data-model.md](data-model.md) and [contracts/](contracts/).
