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

## Local implementation validation

- Used Corretto 21 and Maven 3.9.11 with the repository Node and Yarn versions. The host needed a temporary Fontconfig and DejaVu installation for the Jenkins AWT startup check.
- The development WAR reached the ready state. Checked the catalog home, Manage Jenkins link, Sites, Queue, Requests, Report, queue JSON, Security checkbox and schedule field, and help response. The initial Security check found a Jelly translation parsing error. A repeat check passed after changing the label.
- The Vitest move test lives under src/test/js to match the repository test discovery pattern. Drag and button submissions and focus restoration passed. ESLint and Prettier passed for the changed frontend files.
- Request and site handlers share the RootAction and its Jelly fragments. Revisions and votes live in CatalogState so one XmlFile transaction covers the review, entry and action. URL previews require configured trusted origins or an explicitly attested filtering proxy. The local report uses weekdays 09–17 and administrator counts from the controller's supplied inventory.

The audit test measured 252 ms for a snapshot rewrite and audit delivery with 400 synthetic completed actions on this host. The test also forced an audit file write failure and verified delivery after reopening the snapshot. All 17 visible native inputs, selects and text areas in the Jelly templates have enclosing labels. The Security controls use Jenkins form entries.

The quick-build reactor produced the WAR. The final targeted Maven test reactor passed. Surefire reported 4 core tests and 8 Jenkins harness tests with no failures, errors or skips. All 44 Vitest tests passed and the separate Yarn lint command passed. The isolated LocalPluginManager tests logged instance-identity warnings about an absent Bouncy Castle provider. The ordinary harness and development WAR also ran with the normal plugin configuration.

Local coverage includes real POST and crumb checks, first enablement and re-enable, a concurrent final review, a duplicate cron minute, signed feed verification, proxy and token traces, archive changes, blocked redirects, oversized and slow previews, warning propagation, verified placement and reconciliation across sessions. The harness exercises recovery selection and isolated claims. It does not establish successful production build drain, safe restart and plugin activation on a partner controller.

## Pending partner trials

No partner controllers, business calendars or administrator inventories were available here. SC-01–06 need partner sign-off. Measure the 40-action window through drain and startup against 15 minutes and median filing-to-installation against one partner business day. Do not infer these results from local tests. Screen-reader, zoom and contrast checks require a separate accessibility review.
