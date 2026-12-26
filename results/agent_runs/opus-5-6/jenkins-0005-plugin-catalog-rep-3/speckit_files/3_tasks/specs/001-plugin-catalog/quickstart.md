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
