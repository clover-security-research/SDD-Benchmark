# Quickstart: Plugin Catalog & Self-Service Plugin Requests

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contract**: [contracts/catalog-web.md](contracts/catalog-web.md)

This guide is a validation run, not an implementation guide. It shows how to build Jenkins core with the feature, start a controller, and check each user story end to end. Implementation detail lives in [data-model.md](data-model.md), [research.md](research.md) and the tasks file.

## Prerequisites

- JDK 21 or 25 (see `CONTRIBUTING.md`).
- Apache Maven 3.9.6 or later.
- Network access to a Jenkins update site, or a local HTTP server for the private-site steps.
- A local test update site (see Setup step 3) that serves signed metadata and a small `.hpi`.

## Setup

1. **Build core** (the quick build skips tests):

   ```sh
   mvn -am -pl war,bom -Pquick-build clean install
   ```

2. **Run the controller** from the source tree:

   ```sh
   mvn -pl war hpi:run
   ```

   Sign in as an administrator. Create three users: `requester` (only `Overall/Read`), `steward-a` and `steward-b` (both with `Plugins/Install`). The `Plugins/Install` permission appears in the matrix under the new *Plugins* group.

3. **Prepare a private test site.** Generate a test certificate, sign a metadata file that lists a small plugin, and serve it over HTTP from a local directory. Keep the test key out of the repository.

## Validation scenarios

Each step names the spec story it checks. Expected outcomes are in the right-hand column of each table.

### A. Enable the catalog (US3, FR-001, FR-042)

| Step | Action | Expected |
|---|---|---|
| A1 | As administrator, open `/pluginCatalog/` | Catalog is off; no entries exist. |
| A2 | Turn the catalog on in Settings | One *Pinned* entry per installed plugin, each at its installed version. An audit record `CATALOG_ENABLED` exists. |
| A3 | As `steward-a`, open the Settings page | Access denied (403) for turning the catalog on or off. |
| A4 | Remove one entry | The plugin stays installed and no catalog install, upgrade or rollback runs for it. |

### B. Request and approve a plugin (US1, FR-013, FR-020 to FR-022)

| Step | Action | Expected |
|---|---|---|
| B1 | As `requester`, file a request for the test plugin with a justification | Request saved as *Pending*, visible to reviewers. |
| B2 | As `steward-a`, approve | Request still *Pending* with one approval. |
| B3 | As `requester`, approve their own request | Refused; the approval is not counted. |
| B4 | As `steward-b`, approve | Request *Approved*. A catalog entry with policy *Latest patch* exists, and an install action is *Queued*. |
| B5 | As `requester`, file a second request and reject it with a comment | *Rejected*; comment shown; no entry or queue action created. |

### C. Maintenance window installs and upgrades (US2, FR-023 to FR-031)

| Step | Action | Expected |
|---|---|---|
| C1 | With no window set, wait a few minutes | The queued action stays *Queued*; nothing installed. |
| C2 | Click **Apply now** as administrator | The queued install runs; status moves to *Installed*; the Queue shows resolved version, site, download URL and SHA-256. |
| C3 | Publish a newer version on the test site and run the window | The *Latest patch* entry installs the newer patch without a new request (US2-3). |
| C4 | Publish a version with an active security warning and run the window | The action shows *Skipped — security warning* with an advisory link (US2-4). |
| C5 | Serve a plugin whose checksum does not match its metadata | *Failed — checksum mismatch*; the installed version is unchanged (FR-028). |
| C6 | Start a build, then run the window | Installs complete; the restart waits for the build to finish (FR-029). |
| C7 | Check the system log | Each download is logged at INFO with plugin, version and URL (FR-031). |

### D. Private sites (US4, FR-006 to FR-011)

| Step | Action | Expected |
|---|---|---|
| D1 | As `steward-a`, register the test site with name, metadata URL, PEM certificate and token | Saved. The token is not shown on the form afterwards. |
| D2 | Click **Test connection** | Shows plugin count and *signature matched*. |
| D3 | Point the site at metadata signed by another certificate, then test | Rejected, with the failure on the Sites page; no plugin from that site installed (US4-3). |
| D4 | Move the private site to the top and queue an install of a plugin listed on both sites | The private build is installed and its download URL is on the private site (US4-4). |
| D5 | As `steward-b`, try to edit `steward-a`'s site | Refused (US4-6). |

### E. Source URL preview (US5, FR-014 to FR-016)

| Step | Action | Expected |
|---|---|---|
| E1 | File a request with a valid update-site URL | Preview shows plugin id, version, required core, dependencies and size. |
| E2 | File a request with a URL returning 404 | Request saved and marked *Preview failed*; preview shows HTTP status, content type and first 2 KB. |
| E3 | File a request with a URL that never answers | Timeout message within 20 seconds (US5-5). |
| E4 | File a request with a `ftp://` URL | Refused: only `http` and `https` are accepted. |
| E5 | Edit only the justification of an approved-twice request | Both approvals remain (US5-6). |
| E6 | Change the plugin or source URL of a twice-approved request | Approvals cleared; status *Pending* (US5-7). |

### F. Rollback (US6, FR-032, FR-033)

| Step | Action | Expected |
|---|---|---|
| F1 | After an upgrade, click **Roll back** as `steward-a` | Rollback queued; the next window restores the previous version from `.bak`. |
| F2 | Click **Roll back now** | Rollback runs immediately, followed by a safe restart. |
| F3 | Remove the entry while a rollback is queued, then run the window | The rollback does not run (US6-4). |

### G. Queue, history and audit (US7, FR-034 to FR-037)

| Step | Action | Expected |
|---|---|---|
| G1 | Open `/pluginCatalog/queue/` as `requester` | All actions visible with the FR-034 fields. |
| G2 | Open `/pluginCatalog/queue/api/json` | Validates against [contracts/queue-entry.schema.json](contracts/queue-entry.schema.json); matches the HTML page. |
| G3 | Open the catalog pages as a user with `Overall/SystemRead` only | All pages readable; no action controls shown or accepted. |
| G4 | Check the audit log after the steps above | One record per catalog change with actor and timestamp (FR-037, SC-004). |

## Automated checks

Run the feature's tests after implementation (the test classes are listed in the plan's Source Code section):

```sh
mvn -pl core test -Dtest='jenkins.plugins.catalog.*Test,hudson.model.UpdateCenterTest'
mvn spotless:apply
```

The first command checks the new package and the update center behaviour that must not change (FR-041). The second applies the repository's formatting rules.

## Done when

- Scenarios A to G pass on a controller with the catalog on, and the same controller still behaves as before in Manage Jenkins → Plugins (FR-041, US3-4).
- The automated checks pass.
- Open decisions R1 to R4 in [research.md](research.md) have an owner recorded.
