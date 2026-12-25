# Validation after implementation

Use a disposable controller with a supported restart lifecycle, JDK 21, Maven and repository frontend prerequisites from CONTRIBUTING.md. From the repository root run the planned suites and development server:

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core,test -am -Dtest='PluginCatalog*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl war hpi:run
```

Confirm the new unit and harness suites actually ran in Surefire reports. Use harness sessions for restart checks when the development server cannot restart. Use controlled HTTP fixtures with signed metadata, test PEM, dummy token, known archives, warning feeds, controllable clock and recording proxy. Configure administrator, manager, reader Ola, SystemRead auditor and two distinct Stewards with baseline Read. Compare [interfaces](contracts/catalog.md) and [stored transitions](data-model.md).

1. Start with two installed plugins. Verify default off, enable under Security and inspect both pins. Change one policy, disable and re-enable. Confirm preservation. Try direct unauthorized POSTs with valid crumbs and authorized POSTs without crumbs. Confirm denial and unchanged state. Queue a third entry without cron, remove it and Apply now. Expect no installation or restart.
2. File pipeline-graph-view 3.4, approve once, edit justification and source, then inspect retained vote and diff. Race two final votes. Expect one entry and action. Repeat with self-vote, duplicate, commented rejection, closed edit and conflicting existing pin. Compare queue JSON to UI and export each history.
3. Set a valid schedule then an invalid one. Trigger the retained minute twice with a running build. Offer 3.4.1 and 3.5.0. Expect one window, patch only, one safe restart after drain and Installed only after startup. Repeat with opaque version, missing pin, incompatible core, failed source, hash mismatch and independent good action. Interrupt during replacement and verify reconciliation.
4. Register a private fork with custom token key. Test valid and wrong PEM, signature override in isolated fixtures, owner restrictions, conversion, keyboard and drag order, deletion and proxy traces. Put 5.7.1-nw1 ahead of a newer public build over 5.7.0-nw3. Verify private selection including dependencies and no token in unrelated requests, views, files in plaintext or logs.
5. Preview login HTML, 404, wrapped and plain multi-plugin metadata, redirected archive, changed archive, blocked redirect, oversized and slow responses. Check byte counts and elapsed time against 5 MB and 20 seconds. Correct failed previews and confirm vendor approval adds no global site.
6. Exercise scheduled backup rollback and immediate listed recovery without backup. Inject active warnings separately for both, direct installs, dependencies and automatic upgrades. Require zero warned installations and linked reasons. Check normal policy resumes next window.
7. Advance clock across restart and the 400-day boundary. Compare both audit sinks and reconstruct sampled requests before expiry. Review every page with keyboard, screen reader, contrast and zoom checks against WCAG 2.1 AA.
8. At each partner time 40 actions from window start through startup confirmation including drain, targeting under 15 minutes. Group filings by local month, measure filing to approval and confirmed installation using partner business calendars, report incomplete cases separately and require median installation below one business day. Divide completed rollbacks by completed upgrades, reporting unavailable for zero upgrades. Compare effective administrator holders from partner identity and authorization inventories before enablement and after rollout.
