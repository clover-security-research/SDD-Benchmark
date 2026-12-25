# Quickstart: Validating the Plugin Catalog

Shows that the feature works end to end. Details: [endpoints](./contracts/http-endpoints.md), [data model](./data-model.md), [configuration](./contracts/configuration.md).

## Prerequisites

- JDK 21 or 25, Maven 3.9.6+; Node and Yarn are installed by the build
- Build: `mvn -am -pl war,bom -Pquick-build clean install`

## Automated checks

```sh
# Unit tests
mvn -am -pl core test -Dtest='jenkins/plugins/catalog/**' -Dsurefire.failIfNoSpecifiedTests=false

# Integration tests (needs a build that includes test classes)
mvn -am -pl war,bom -Pquick-build -Dmaven.test.skip=false -DskipTests clean install
mvn -pl test test -Dtest='jenkins/plugins/catalog/**'

# Regression
mvn -pl test test -Dtest='PluginManager*Test,UpdateCenter*Test,UpdateSite*Test'

# Front end
yarn test && yarn lint
```

Expected: all pass, existing tests unmodified.

## Manual setup

1. Run the WAR directly, because scenarios need a real restart, and allow the auditor permission:

   ```sh
   JENKINS_HOME=/tmp/catalog-home java -Djenkins.security.SystemReadPermission=true -jar war/target/jenkins.war
   ```

   Use a lifecycle that can restart; on Linux `java -jar` can.
2. Install the Matrix Authorization plugin and create users:

   | User | Permissions |
   |---|---|
   | `admin` | Overall/Administer |
   | `tomasz`, `priya` | Overall/Read, Plugins/Install |
   | `ola` | Overall/Read |
   | `audit` | Overall/Read, Overall/SystemRead |

3. For scenarios 3 and 4, serve a signed update site over HTTPS from **another machine or container**. Loopback and the controller's own addresses are refused by design. Its TLS certificate must be trusted by the controller's JVM. Metadata must follow the [site contract](./contracts/private-site-metadata.md).

## Scenarios

| # | Story | Steps | Expected |
|---|---|---|---|
| 0 | Off | Open `/plugin-catalog` before enabling | 404; Plugins page unchanged |
| 1 | US1 | Enable in **Security → Plugin catalog**. Add an entry. As `tomasz`, click **Install**. As `admin`, click **Apply now** | Installed plugins appear pinned; action waits, then installs; one safe restart; status *Installed* |
| 2 | US2 | As `ola`, request a plugin. Approve as `tomasz` and `priya` | One approval is not enough; two create the entry and queue it. Changing the version after one approval voids it |
| 2b | US2 | As `tomasz`, request and try to approve | Refused; needs two others |
| 3 | US3 | As `priya`, register the site and test it. Request its fork of an installed plugin; approve as `tomasz` and `admin`; apply | Plugin count and signature shown; source change flagged; fork installed. Other plugins on that site stay on their approved source |
| 3b | US3 | As `priya`, change the site's certificate | Site awaits confirmation; `priya` cannot confirm, `tomasz` can |
| 4 | US4 | As `ola`, request by link: a plugin file, a login page, `http://127.0.0.1:8080/`, a private address | Preview; first 2 KB as text; the same generic refusal for the last two |
| 5 | US5 | Publish a patch and apply; publish a new minor version and apply | Patch installed under the policy's name; minor version only reported; no restart the second time |
| 6 | US6 | Roll back with **Roll back now**, then **Apply now** | Only the rollback runs; the bad version does not return |
| 7 | US7 | As `audit`, open every page, export a request, try a direct `POST` | All readable; `POST` gives 403; the trail identifies source, requester and approvers |

Direct call check, which must return 403 and queue nothing:

```sh
curl -i -u ola:$API_TOKEN -X POST http://localhost:8080/plugin-catalog/entry/git/install
```

Queue check, which must show no query strings or tokens:

```sh
curl -s -u ola:$API_TOKEN http://localhost:8080/plugin-catalog/queue/api/json?pretty=true
```

## Before release

- Search `$JENKINS_HOME` and logs (all loggers at `ALL`) for the test token: no plain or URL-encoded match.
- Time a window with 40 queued actions: under 15 minutes including restart.
- Reorder sites using only the keyboard; check announcements with a screen reader.
- Security team reviews `fetch/`, `site/` and `window/PluginFileInstaller`.
