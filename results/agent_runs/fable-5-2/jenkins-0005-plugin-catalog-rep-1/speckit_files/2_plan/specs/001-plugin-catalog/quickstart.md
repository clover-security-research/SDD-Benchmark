# Quickstart: validating the Plugin Catalog

Run and validation guide for the feature. Interfaces are in [contracts/](./contracts/), entities in [data-model.md](./data-model.md). Commands are run from the repository root.

## Prerequisites

- JDK 21 and Maven (see `CONTRIBUTING.md`); Node.js 24 or newer and Yarn for frontend work.
- For manual scenarios: three test users on the development controller, with a matrix-style authorization strategy:
  - `admin`: Overall/Administer
  - `steward1`, `steward2`: Overall/Read + Plugins/Install
  - `dev`: Overall/Read
  - `auditor`: Overall/Read + Overall/SystemRead (enable the permission with `-Djenkins.security.SystemReadPermission=true`)
- A local signed update site for private-site scenarios (the test helper added with this feature generates one; see `test/src/test/java/jenkins/plugincatalog/`).

## Build and run

```bash
# Build core and the WAR quickly
mvn -am -pl war,bom -Pquick-build clean install

# Start a development controller at http://localhost:8080/jenkins/
mvn -pl war hpi:run

# Rebuild frontend assets while developing pages
yarn start
```

## Automated checks

```bash
# Unit tests of the feature
mvn -pl core test -Dtest='jenkins.plugincatalog.*Test'

# Controller tests of the feature
mvn -pl test test -Dtest='jenkins.plugincatalog.*Test'

# Regression: existing plugin management must be unchanged
mvn -pl test test -Dtest='PluginManagerTest,UpdateCenter*Test,UpdateSiteTest'

# Formatting and lint
mvn spotless:apply
yarn lint
yarn test
```

Expected: all pass; no change is needed to any existing plugin-manager or update-center test.

## Manual scenarios

Each scenario lists the expected outcome; a scenario fails if any expectation is not met.

### 1. Off by default, first enable (US1, FR-001/002)

1. As `admin`, open `/plugin-catalog/`. **Expect**: a notice that the catalog is off. As `steward1`, POST an install action. **Expect**: `409`, nothing queued.
2. As `admin`, open **Manage Jenkins → Security**, tick **Enable plugin catalog**, save.
3. Open `/plugin-catalog/`. **Expect**: one entry per installed plugin, all *Pinned* to the installed version, added by `admin`; audit log has `catalog.enabled`.
4. Turn it off and on again. **Expect**: entries unchanged.

### 2. Steward install at a window (US1)

1. As `admin`, add an entry for a plugin that is not installed (source: the Jenkins project's site).
2. As `steward1`, click **Install**. **Expect**: queue shows *Queued*, queued by `steward1`.
3. As `dev`, POST the same install action. **Expect**: `403`.
4. As `steward1`, open `/manage/pluginManager/` and try `/plugin-catalog/createEntry`. **Expect**: no more access than before the feature; `403` for the entry action.
5. As `admin`, click **Apply now**. **Expect**: system log shows `Downloading <plugin> <version> from <address>`; queue entry becomes *Installed* with version, source, address and SHA-256; the controller restarts once running builds finish; the plugin is active afterwards.
6. Click **Apply now** with an empty queue. **Expect**: no restart.

### 3. Request with two approvals (US2)

1. As `dev`, file a request for a plugin from a registered site, with a justification. **Expect**: *Pending*; page shows version, dependencies, warnings, source.
2. As `steward1`, approve twice. **Expect**: one approval counted.
3. As `dev`, fix the justification. **Expect**: approval kept; history shows the edit.
4. As `dev`, change the plugin. **Expect**: approvals cleared; history and page say so.
5. As `steward1` and `steward2`, approve. **Expect**: *Approved*; entry with policy *Latest patch*; install queued and linked to the request.
6. As `dev`, try to approve another pending request. **Expect**: `403`.
7. As `steward1`, reject a request without a comment, then with one. **Expect**: refused, then *Rejected* and no longer editable.
8. As `auditor`, download the export of the approved request. **Expect**: a text file with requester, content, edits, approvals with users and times, outcome.

### 4. Patch upgrades and security warnings (US3)

1. With an entry at *Latest patch* and 3.4 installed, publish 3.4.1 on its source; run a window. **Expect**: 3.4.1 installed, attributed to the window and the entry.
2. Publish 3.5; run a window. **Expect**: nothing installed for the entry.
3. Publish 3.4.2 with an active warning; run a window. **Expect**: *Skipped — security warning* with advisory link; 3.4.1 stays.

### 5. Private site and in-house build (US4)

1. As `steward1`, register the signed test site with certificate and token; click **Test connection**. **Expect**: plugin count and "signature matched"; no response content.
2. Register a site with the wrong certificate. **Expect**: failure shown on the Sites page; none of its plugins appear in request search.
3. With `git` installed from the Jenkins project's site and the private site also listing `git`: open **Manage Jenkins → Plugins → Updates/Available** and run a window. **Expect**: the existing screens are unchanged and `git` is unchanged.
4. As `dev`, request `git` from the private site. **Expect**: the request page states that this replaces the build supplied by the Jenkins project's site. After two approvals and a window: the private build is installed.
5. Publish a newer in-house patch version; run a window. **Expect**: it is installed.
6. As `steward2`, try to edit, delete or move `steward1`'s site. **Expect**: `403`. As `admin`: allowed.
7. Search every page, `/plugin-catalog/**/api/json`, the system log, the audit log and a request export for the token value. **Expect**: not found; displayed addresses carry no token parameter.
8. Delete the site. **Expect**: plugins stay installed; their entries show "source missing" and cannot be installed or upgraded.

### 6. Link request (US5)

1. As `dev`, file a request with a link to a valid plugin file on a public host. **Expect**: within 20 seconds the preview shows id, version, required Jenkins version, dependencies, size.
2. Use a link that returns an HTML login page. **Expect**: status, content type and at most 2 KB shown as plain text (markup visible as text, nothing rendered); **Approve** is unavailable. As a second `dev`-level user, **expect** the excerpt to be hidden.
3. Use `http://127.0.0.1:8080/`, `http://169.254.169.254/latest/meta-data/`, an RFC 1918 address, and a public URL that redirects to one of them. **Expect**: "address not allowed", no excerpt, and no request reaches the target.
4. Use a link with `user:password@`. **Expect**: refused when filing.
5. Use a link that never answers and one larger than 5 MB. **Expect**: timeout and size-limit messages within 20 seconds.
6. Approve the request from step 1, replace the file behind the link, run a window. **Expect**: *Failed*, "file no longer matches what was approved"; nothing installed.

### 7. Rollback (US6)

1. After a window upgraded a catalog plugin from A to B, as `steward1` click **Roll back now**. **Expect**: A restored after a safe restart; audit log has the rollback.
2. Run further windows while B is still the newest matching version. **Expect**: B is not reinstalled. Publish C newer than B, or click **Upgrade**. **Expect**: upgrades resume.
3. Roll back to a version with an active warning. **Expect**: refused with advisory link.
4. Remove the entry, then try to roll back. **Expect**: refused.

### 8. Auditor (US7)

1. As `auditor`, open every catalog page. **Expect**: content visible; every POST action answers `403`.
2. Open `/plugin-catalog/queue/api/json` as `dev`. **Expect**: the fields of [contracts/queue-api.md](./contracts/queue-api.md), no credentials.
3. Check `logs/plugin-catalog-audit.log` in the controller's home directory. **Expect**: one line per event of [contracts/audit-log.md](./contracts/audit-log.md), each with actor and time.

### 9. Unchanged behaviour (SC-011)

1. With the catalog off, and again with it on, use **Manage Jenkins → Plugins** as `admin` (install, update, upload, advanced settings). **Expect**: identical behaviour to a build without the feature.
