# Quickstart: Validating the Plugin Catalog

These scenarios show that the feature works end to end. Details are in [data-model.md](data-model.md) and [contracts/](contracts/).

## Prerequisites

- JDK 21 or 25 and Maven 3.9.6 or later
- Test accounts: `admin` (Overall/Administer), `rita` and `priya` (Overall/Read, Plugins/Install), `ola` (Overall/Read), `audrey` (Overall/Read, Overall/SystemRead)
- An authorization strategy that lists new permissions, such as the matrix-auth plugin
- Overall/SystemRead enabled with `-Djenkins.security.SystemReadPermission=true`

## Build and test

```sh
# Build, including the frontend
mvn -am -pl war,bom -Pquick-build clean install

# Unit tests
mvn -pl core test -Dtest='jenkins/plugins/catalog/*Test'

# Functional tests; needs core and war installed first
mvn -pl test test -Dtest='jenkins/plugins/catalog/*Test'

# Frontend tests and lint, with Node and Yarn on the path
yarn test && yarn lint

# Development instance
mvn -pl war hpi:run
```

The functional tests that restart Jenkins (`CatalogRestartTest`, `CatalogRollbackRestartTest`, `CatalogWindowScaleTest`) start the installed WAR, so install `core` and `war` again after changing them. Like Jenkins itself, they need at least one font on the machine.

Some lifecycles can't restart themselves under `hpi:run`. In that case actions stay *Installed — restart pending* until you restart Jenkins. Use the packaged WAR or the functional tests to check automatic restarts.

## Scenarios

### 1. Turn on and delegate (User Story 1)

1. As `admin`, open **Manage Jenkins → Security → Plugin catalog** and turn it on. *Expected*: one *Pinned* entry per installed plugin.
2. Add an entry for a small plugin. As `rita`, queue its install. *Expected*: *Queued*.
3. As `rita`, POST to `/plugin-catalog/entries/create` and `/plugin-catalog/queue/applyNow`. *Expected*: 403 for both.
4. As `admin`, select **Apply now**. *Expected*: the plugin installs, Jenkins restarts safely, and the queue names `rita`.

### 2. Request and approve (User Story 2)

1. As `ola`, request a plugin. As `rita`, approve it.
2. As `ola`, change only the justification. *Expected*: one approval remains.
3. As `ola`, change the version. *Expected*: the approval is superseded.
4. Approve as `rita` and `priya`. *Expected*: *Approved*, with an entry and a queued action.
5. Submit an approval using an old digest. *Expected*: 409.
6. As `audrey`, export the history. *Expected*: a CSV with every event, and a justification such as `=1+1` shown as text.

### 3. Private site (User Story 3)

1. Serve signed metadata over HTTPS that requires a token, with a fork of a public plugin.
2. As `priya`, register it and test the connection. *Expected*: the plugin count and a valid signature.
3. Sign with another certificate and test again. *Expected*: `SIGNATURE_INVALID`.
4. Request the fork and approve it as `rita` and `admin`, then run a window. *Expected*: the fork is installed.
5. Search `$JENKINS_HOME`, the logs, pages and the queue API for the token. *Expected*: no match.
6. As `priya`, change the address. *Expected*: installs from the site pause until confirmed.
7. Compare **Manage Jenkins → Plugins** with its state before step 2. *Expected*: no difference.

### 4. Policies and warnings (User Story 4)

With an entry at 3.4 on *Latest patch* and a source listing 3.4.1, 3.4.2 and 3.5, where 3.4.2 has an active warning, run a window. *Expected*: 3.4.1 is installed and 3.4.2 is reported.

### 5. Roll back (User Story 5)

Upgrade a plugin, queue a second action, then select **Roll back now** on the first. *Expected*: only the rollback runs. After the next window, the bad version is still not installed.

### 6. Source URLs (User Story 6)

| Source URL | Expected |
|---|---|
| Public plugin file | Id, version, required core, dependencies and size, then a SHA-256 |
| Public login page or 404 | Status, content type and up to 2 KB as plain text |
| `http://127.0.0.1/`, `http://169.254.169.254/`, or a redirect to either | The same refusal message; the target receives nothing |
| A name that doesn't resolve | The same refusal message |
| A server that never finishes | Timeout within 20 seconds |
| A file replaced after approval | `CHANGED_SINCE_APPROVAL`; nothing installed |

### 7. Audit (User Story 7)

As `audrey`, open every catalog page. *Expected*: full details and no change controls. Trace one automatic upgrade to its window, entry and request, and find its line in the audit file.

## Before release

- Run a window with 40 actions and record its duration (SC-007: under 15 minutes, excluding running builds). *Measured on 2026-12-25* with a packaged WAR on JDK 21: 40 actions took 24.7 seconds, including the restart, with small plugins from a local site. Download time of real plugins comes on top.
- Record peak heap while loading the full `plugin-versions.json`. *Measured*: 181 MB, see R7 in [research.md](research.md).
- Check each page by keyboard and with a screen reader (WCAG 2.1 AA). *Done on 2026-12-25*: axe-core in headless Chromium found no violations caused by the catalog pages, for four roles, in light and dark themes and at a width of 320 pixels; every control was reached by keyboard with a visible focus. *Still open*: listening with a real screen reader. Known gaps in Jenkins itself: the shared layout has no `lang` attribute or main landmark, and `f:checkbox` and `f:textarea` on **Security** have no programmatic label.
