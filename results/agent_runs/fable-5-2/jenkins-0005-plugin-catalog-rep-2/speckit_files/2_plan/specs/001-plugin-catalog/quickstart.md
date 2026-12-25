# Quickstart: validating the Plugin Catalog

**Feature**: `001-plugin-catalog` | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This is a run-and-check guide. It contains no implementation; it describes how to prove the feature works once built.

## Prerequisites

- JDK 21 or 25, Maven, and Node/Yarn as described in `CONTRIBUTING.md`.
- A scratch `JENKINS_HOME` (the development server uses `war/work`).

## Build and run

```bash
# from the repository root
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl war hpi:run            # Jenkins at http://localhost:8080/jenkins/
```

## Automated checks

```bash
# pure logic (policy resolution, dependency planning, destination guard, redaction, audit encoding, HTTP parsing)
mvn -pl core test -Dtest='jenkins.plugincatalog.*Test'

# controller-level tests (permissions, endpoints, signature trust, windows, rollback, restart reconciliation)
mvn -pl test test -Dtest='jenkins.plugincatalog.*Test'

# formatting and front-end lint
mvn spotless:check
yarn lint
```

Expected: all pass. The suites named `*SecurityTest` cover SC-009 and SC-010 and must not be skipped.

## Manual setup

1. Complete the setup wizard, then enable security with a matrix-style authorization (in tests, `MockAuthorizationStrategy`) and create these users:

   | User | Permissions |
   |---|---|
   | `admin` | Overall/Administer |
   | `steward1`, `steward2` | Overall/Read, Plugins/Install |
   | `dev` | Overall/Read |
   | `auditor` | Overall/Read, Overall/SystemRead |

2. Serve a private update site locally for the site scenarios: a directory with a signed `update-center.json` (and optionally a signed `plugin-versions.json`) plus plugin files, and its signing certificate in PEM form. The integration tests generate such a site; the same fixture generator can be reused. Because the catalog requires HTTPS for tokens, token scenarios need the fixture served over HTTPS with a certificate the JVM trusts.

## Scenarios

Each scenario lists what to do and what must be observed. References point at the spec's user stories.

### 1. Off by default; bootstrap (US1-1, US1-6)

- As `dev`, open `/plugin-catalog/` → `404`.
- As `admin`, **Manage Jenkins → Security → Plugin catalog**, tick *Enabled*, save.
- Open `/plugin-catalog/` → one entry per installed plugin, each *Pinned* to its installed version, added by `admin`. The installed plugin list is unchanged.
- `logs/plugin-catalog-audit.log` has a `catalog.enabled` line with `actor":"admin"`.

### 2. Delegated install (US1-2…5, US1-7)

- As `admin`, add an entry for a plugin that is not installed, policy *Latest patch*.
- As `steward1`, click **Install** → the queue shows the action as *Queued*, queued by `steward1`; the plugin is not installed.
- As `steward1`, request `/pluginManager/` → refused. POST `/plugin-catalog/applyNow`, `/plugin-catalog/addEntry` → `403`. POST `/plugin-catalog/entry/<plugin-without-entry>/install` → `404`.
- As `admin`, **Apply now** → action becomes *Installed — restart pending*, the controller enters "preparing for restart", and after restart the action shows *Installed*.

### 3. Request with two sign-offs (US2)

- As `dev`, **Request a plugin**, pick a plugin from the default site, add a justification → request #1, *Pending*.
- As `dev`, POST approve on it → `403`.
- As `steward1`, approve; approve again → still one approval.
- As `dev`, edit only the justification → approval remains. Change the version → approval cleared; page shows "changed since approval"; history shows both events.
- As `steward1` and `steward2`, approve → *Approved*; the catalog has an entry (*Latest patch*) linked to the request; the queue has an install linked to it.
- As `steward1`, reject another pending request without a comment → refused; with a comment → *Rejected*, comment visible to `dev`.
- As `auditor`, export request #1 → JSON file with filing, edit, cleared approval, approvals, with users and times.

### 4. Maintenance window (US3)

- As `admin`, set the window to a cron expression a few minutes ahead. Queue an install as `steward1`. Sign everyone out.
- At the scheduled minute: `window.started` and `window.finished` audit lines with `actor":"SYSTEM"`; the plugin is installed and the controller restarts once running builds have finished.
- With an entry at *Latest patch* and the fixture site offering a newer patch and a newer major: the patch is installed at the next window; the major is not.
- Mark the target version with a warning in the fixture's `warnings` block → the action shows *Skipped — security warning* with the advisory link.
- Trigger **Apply now** twice quickly → the second answers `409`; only one run is recorded.

### 5. Queue and API (US4)

- As `dev`, open `/plugin-catalog/queue/` and fetch `/plugin-catalog/queue/api/json` → the same items and fields (see [contracts/queue-api.md](./contracts/queue-api.md)).
- As an anonymous user without Overall/Read → refused.
- As `auditor`, every catalog page opens; every POST from the action tables answers `403`.

### 6. Private update site (US5)

- As `steward1`, register the fixture site with its certificate and a token. It appears ahead of the Jenkins project's site, owned by `steward1`.
- **Test connection** → plugin count and "signature valid"; nothing else from the response.
- Reopen the site form as `steward1` and as `admin` → the token field is empty.
- Search the whole `JENKINS_HOME`, the system log, the audit log, the queue API and all catalog pages for the token value after a window has downloaded from the site → the only match is the encrypted value in the configuration file, never the clear text.
- Re-sign the fixture metadata with a different certificate, or remove the signature, and run a window → the site shows the failure and its actions are *Skipped — site unavailable*.
- Register the fixture's certificate for site A only, then point a second site at metadata signed by it → rejected for the second site.
- As `steward2`, try to edit, delete or move `steward1`'s site → `403`.
- As `steward1`, change the address of a site that has bound entries → site shows "change awaiting confirmation"; its actions are skipped; `steward1` cannot confirm; `steward2` can.
- With an existing entry for a plugin bound to the default site, register a private site that also lists it → the entry's source is unchanged and the Plugin Manager's *Updates* and *Available* tabs show exactly what they showed before.

### 7. Source URL (US6)

- File a request with a URL to a small plugin file on a public test host → parsed preview with id, version, required core, dependencies, size and checksum.
- File requests with each of these URLs and confirm the preview says the destination is not allowed and shows no response content: `http://localhost:8080/jenkins/`, `http://127.0.0.1/`, `http://[::1]/`, `http://169.254.169.254/`, `http://10.0.0.1/`, the controller's own host name, `file:///etc/passwd`, and a public URL that redirects to any of the above.
- A URL that returns an HTML page → status, content type and at most 2 KB of text, with markup shown literally. As a second `dev`-level user, the excerpt is not visible.
- A URL that never answers → timeout message within 20 seconds.
- Approve a source-URL request, then change the file behind the URL, then run a window → *Failed — content changed since approval*; nothing installed.
- File many previews in a row as one user → later ones report the rate limit without a fetch (check `preview.refused` audit lines).

### 8. Rollback (US7)

- Upgrade a catalog plugin through a window. As `steward1`, **Roll back now** → only that action runs, safe restart, previous version active afterwards.
- Run another window → the version rolled back from is not reinstalled; publish a newer one in the fixture → it is installed.
- Attempt a rollback to a version with an active warning → refused with the advisory link.

## Performance check (SC-006, SC-007)

- With the fixture site offering 40 small plugins and 40 queued installs, **Apply now** completes downloads and reaches the restart in under 15 minutes.
- Every preview request returns within 20 seconds, including against a host that accepts the connection and never responds.

## Accessibility check (SC-013)

- Operate every catalog page with the keyboard only, including moving a site with **Move up** / **Move down**.
- Run the project's usual accessibility tooling against the catalog pages; no WCAG 2.1 AA violations.
