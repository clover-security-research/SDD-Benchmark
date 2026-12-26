# Quickstart: Validating the Plugin Catalog

Use this guide to prove the feature works end to end. Details: [data model](./data-model.md), [contracts](./contracts/).

## Prerequisites

- The JDK and Maven versions required by the root `pom.xml`. Node and Yarn are installed by the build.
- For manual checks: two update sites you control, one signed with your own certificate and requiring a token over HTTPS.
  They must not run on the controller's own addresses, which the feature refuses by design.

## Build and automated tests

```bash
# Build without tests
mvn -am -pl war,bom -Pquick-build clean install

# Unit tests
mvn -pl core test -Dtest='jenkins.plugincatalog.**'

# Functional tests; first build without quick-build, which skips compiling test classes (see CONTRIBUTING.md)
mvn -pl test test -Dtest='jenkins.plugincatalog.**'

# Regression: existing plugin management must not change
mvn -pl test test -Dtest='PluginManager*Test,UpdateCenter*Test,UpdateSiteTest,DownloadServiceTest'

# Format and frontend checks
mvn spotless:apply
yarn lint && yarn test
```

Expected: all pass, with no change to the existing tests.

## Run

```bash
mvn -pl war hpi:run -Djenkins.security.SystemReadPermission=true
```

Create users `admin` (Overall/Administer), `tomasz`, `mei`, `priya` (Overall/Read, Plugins/Install), `ola` (Overall/Read) and
`audrey` (Overall/Read, Overall/SystemRead). If this way of running does not support restarting, expect *Installed — restart
required* and restart by hand.

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | As `admin`, turn the catalog on in Manage Jenkins → Security | Every installed plugin is listed as *Pinned*; the audit log has `catalog.enabled` |
| 2 | As `admin`, add an entry. As `tomasz`, click **Install**. As `admin`, click **Apply now** | *Queued* → *Installed* after restart, attributed to `tomasz` |
| 3 | As `tomasz`, open Manage Jenkins → Plugins, and POST an install for a plugin without an entry | Both refused |
| 4 | As `ola`, request a plugin. Approve as `tomasz` twice, then `mei` | Count stays at 1, then *Approved*; an entry with *Latest patch* and a queued action exist |
| 5 | As `tomasz`, file a request and approve it | Refused with an explanation; audited |
| 6 | Open a request as `mei`; as `ola`, change the plugin; click **Approve** as `mei` | Refused; asked to review the current content |
| 7 | As `priya`, register the signed site that also lists `git`; run a window | `git` is untouched; Manage Jenkins → Plugins offers the same as before |
| 8 | Get `git` from that site approved and run a window. As `admin`, set *Latest patch*; publish a newer build within it; run again | Both installed from the site |
| 9 | As `priya`, change the site's address; run a window | Nothing is installed from the site until confirmed by `admin`, or by `tomasz` and `mei` |
| 10 | Offer a version, or a dependency, with an active warning; run a window | Neither installed; *Skipped — security warning* with the advisory link; no restart |
| 11 | Roll back an upgraded plugin with **Roll back now**; run a window | Previous version returns; the bad version is not reinstalled |
| 12 | File source links to a plugin, a login page, a 404, a slow server, and `http://169.254.169.254/` | Preview; excerpt as plain text; the same; timeout by 20 s; refusal that reveals nothing |
| 13 | Approve a source link after retrieving the file, then replace the file; run a window | *Content changed since approval*; nothing installed |
| 14 | As `audrey`, open every page, trace one plugin, then try every action | Everything readable; every change refused |

### Queue data

```bash
curl -g -u "ola:$API_TOKEN" "$JENKINS_URL/plugin-catalog/queue/api/json?tree=actions[plugin,version,status,sha256,downloadAddress]{0,5}"
```

Expected: the shape in [queue-api.md](./contracts/queue-api.md), without any query string in `downloadAddress`.

### Token search

Use a unique token such as `canary-7f3a91`, go through scenarios 7–9 including a wrong token and an unreachable host, then:

```bash
grep -rlaF 'canary-7f3a91' "$JENKINS_HOME"
```

Expected: no matches. Also search the console output, saved copies of each page, and the CSV export.

## Results

Recorded on 2026-12-26 for the release notes. JDK 21 on Linux.

### Automated

| Check | Result |
|---|---|
| Unit tests `jenkins.plugincatalog.**` | 260 passed |
| Functional tests `jenkins.plugincatalog.**`, including real restarts and killed processes | 138 passed |
| Regression command | 68 run, 0 failed, 2 skipped by the tests themselves; no existing test changed |
| SpotBugs on core, `spotless:apply`, `yarn lint`, `yarn test` | No findings, no changes, passed |

The restart tests start `jenkins.war` in its own process and need a font. The machine used has none, so
`JAVA_TOOL_OPTIONS=-Dsun.awt.fontconfig=<file>` pointed them to one. This is a requirement of the machine, not of the feature.

### On a running controller

A controller was started from the built `jenkins.war` with `matrix-auth` 3.3.1 and `configuration-as-code`
2165.vcf993974c8eb_, against `updates.jenkins.io`, and driven by HTTP requests rather than by a person in a browser.

| # | Performed | Result |
|---|---|---|
| 1 | Yes, turned on by configuration as code instead of the Security page | Installed plugins listed as *Pinned*; `catalog.enabled` audited |
| 2 | Yes | `locale` installed after the restart, queued by `tomasz` |
| 3 | Yes | Page and install both refused with 403 |
| 4 | Yes | Second approval by `tomasz` did not count; *Approved* with `mei`; entry with *Latest patch* and queued action |
| 5 | Yes | 403 with an explanation |
| 6 | Yes | 409, asked to review the current content |
| 7 | With another site | `updates.jenkins.io` was registered as a private site with the certificate that signs it (another certificate was refused). A window left a plugin approved from the default site alone, and Plugin Manager and update centre offered the same as before |
| 8 | First half | `timestamper` was requested, approved twice and installed from the private site. Publishing a newer build needs a site of one's own; covered by `PrivateSiteTest` and `PolicyUpgradeTest` |
| 9 | Yes | Skipped as unconfirmed; the editor could not confirm (403); installed once `tomasz` and `mei` had confirmed |
| 10 | Plugin only | `scp` 1.8 skipped because of its real active warning, not installed. The dependency case is covered by `MaintenanceWindowTest` and `InstallPlannerTest` |
| 11 | Yes | `build-timestamp` 1.1.0 → 1.1.1 → 1.1.0; the next window did not install 1.1.1 again |
| 12 | Except for the slow server | Plugin previewed; page and 404 shown as escaped text; metadata address, controller and unknown name give the same message. The timeout is covered by `SourceLinkPreviewTest` and `GuardedHttpClientTest` |
| 13 | Unchanged file only | Retrieved, approved twice and installed. A replaced file is covered by `SourceLinkInstallTest` |
| 14 | Yes | Every page readable; all ten changes tried returned 403 |

The queue data had the documented shape. The token search found nothing in the Jenkins home or the console output, with the
private site that has the token configured but unreachable. No private site with a token could be reached: it must not be on an
address of the controller, and no second machine was available. `TokenSearchTest` covers working and failing requests to one.

### Configuration as code

Loading the example from [configuration-as-code.md](./contracts/configuration-as-code.md) with other plugins worked, also when
it was loaded again at the next start. An entry that names an unknown site was shown as *Source unavailable*. The export
contained the entries and sites; the token was encrypted. An older Jenkins refuses to start with a file that contains
`pluginCatalog` (`UnknownAttributesException`), so remove that section before going back.

### Returning to an older Jenkins

The same Jenkins home was started with 2.580.3, and then with the new version again.

- `matrix-auth` 3.3.1 skips the unknown permission with a warning in the log (*Skipping a non-existent permission*, once per
  user). Jenkins starts, all other permissions keep working, and nobody gains access.
- **The grants of Plugins/Install are lost once the older Jenkins saves its configuration**, and have to be given again after
  the next upgrade. Keep a copy of `config.xml`.
- Plugins installed by the catalog stay installed and active.
- Entries, requests and queue records are kept in files of their own and were all there after upgrading again.

### Checks that need a person

- Screen readers (for example NVDA with Firefox and VoiceOver with Safari): changes on the queue page are announced once and do
  not interrupt reading; alerts at the top of a request are read before the Approve button is reached; tables, their scrolling
  regions and buttons with the same label can be told apart; the message is announced after an action was refused.
- Contrast was calculated from the theme's variables, for the light theme and for the same colours with light text on a dark
  background, not measured in a browser. Check with the dark-theme plugin.
- Zoom to 400 % and keyboard-only use in a browser. They were reviewed in the markup only.
- The separate security review named in [plan.md](./plan.md), Risks, still has to be done by someone else before merging.
