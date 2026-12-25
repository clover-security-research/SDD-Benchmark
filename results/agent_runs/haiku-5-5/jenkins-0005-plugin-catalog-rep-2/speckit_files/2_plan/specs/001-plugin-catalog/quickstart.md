# Quickstart: Validating the Plugin Catalog

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide runs the feature end to end on a local controller and maps each step to a user story's Independent Test. It does not repeat implementation detail; see the contracts for routes, permissions and JSON shape.

## Prerequisites

- JDK 21 (or 25), Maven, and the repository checked out at this branch's commit.
- Network access for the first build (Maven dependencies and the default update site). A proxy is honoured through the controller's proxy settings (NFR-003).
- A local HTTP fixture server that serves:
  - a signed private update-site metadata document and its certificate (see [contracts/private-update-site.md](./contracts/private-update-site.md)),
  - an unsigned metadata document and a login-page response (for the failure cases),
  - a plugin file with a known SHA-256.
- Three test users: `dev` (Overall/Read only), `steward` (Overall/Read + Plugins/Install), and `admin` (Overall/Administer). Two approvers are needed, so use `steward` and `admin`, or add a second steward.

## 1. Build and start a controller

From the repository root (commands as documented in `CONTRIBUTING.md`):

```bash
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl war hpi:run
```

Open `http://localhost:8080/jenkins/`. Confirm the catalog is off by default: `/plugin-catalog/` returns 404 (contracts/web-and-permissions.md, FR-043).

## 2. Enable the catalog (User Story 3, FR-001)

Before enabling, note the installed plugins and versions (Manage Jenkins → Plugins → Installed).

1. As `admin`, go to Manage Jenkins → Security and enable the plugin catalog.
2. Open `/plugin-catalog/`.

**Expected**: one *Pinned* entry per installed plugin, each at its installed version. No plugin is installed, upgraded or removed. The audit view (`/plugin-catalog/audit/`) shows "catalog enabled" with `admin` and a time.

## 3. Add, edit and remove an entry (User Story 3)

1. As `admin`, add an entry for an available public plugin with policy *Latest patch*.
2. Change its policy to *Pinned*, then remove it.

**Expected**: each change is audited with `admin` and a time. Removing the entry leaves the plugin installed (confirm in Installed) and cancels any queued action for it.

## 4. Steward permission boundaries (User Story 2, FR-041)

Sign in as `steward` (Overall/Read + Plugins/Install only).

- Queue an upgrade for a catalog plugin via the Install/Upgrade action. **Expected**: an action is queued with status Queued.
- Try to add an entry, change a policy, change the window, press Apply now and toggle the catalog. **Expected**: each is refused with 403, and nothing changes.
- Confirm no uninstall or removal action is offered on a catalog plugin.

## 5. Request a plugin and approve it (User Story 1, P1)

This is the headline path.

1. As `dev` (Overall/Read only), file a request for a plugin and version listed on a registered site. Include a justification.
   **Expected**: status Pending; the request page shows the plugin, version, dependencies, active security warnings and the site (FR-018).
2. As `steward`, approve. **Expected**: one approval; status Pending.
3. As `steward` again, approve. **Expected**: still one approval; status Pending (US1 scenario 5).
4. As `admin`, approve. **Expected**: status Approved; a catalog entry is created (*Pinned* if a version was named, otherwise *Latest patch*); an install action is queued (US1 scenario 2).
5. Run a window (Apply now, or let the schedule run). **Expected**: the plugin and any missing dependencies install; the controller restarts once no jobs are running; the queue shows Installed with resolved version, site, download address (no token), and SHA-256 (US1 scenario 3).
6. Check `/plugin-catalog/requests/{id}/approvals.json`. **Expected**: both approvers and times, plus the justification (US8 scenario 3).

Negative case: file a second request, reject it with a comment as `admin`. **Expected**: Rejected, no catalog entry, nothing queued (US1 scenario 4).

## 6. Source-address request and preview (User Story 6, FR-015 to FR-017, NFR-001, NFR-005)

1. As `dev`, file a request whose source is a valid update-site address on the fixture server. **Expected**: preview shows plugin id, version, required core, dependencies and size.
2. File a request whose address returns a login page. **Expected**: preview shows HTTP status, content type and the first 2 KB of the response; the request saves as a draft and **cannot be approved** (HTTP 409).
3. File a request to a host that does not respond within 20 s. **Expected**: a timeout message within 20 s.
4. Follow a redirect chain on the fixture server. **Expected**: the final response is used.
5. File a request to `http://127.0.0.1/...` and to a host name that resolves to a loopback or private address. **Expected**: refused unless `allowPrivateNetworkPreviews` is on (NFR-005). Enabling the allowance is an audited administrator action.

## 7. Private update site (User Story 5, FR-006 to FR-011)

1. As `steward`, register a private site with its metadata address, signing certificate and token. **Expected**: the site is placed before the default site.
2. Choose Test connection. **Expected**: the number of plugins found and the signature result.
3. Register the same fixture metadata signed with a different certificate. **Expected**: Sites page shows `SIGNATURE_FAILED`; its plugins are not offered or installed (US5 scenario 2).
4. Use a fixture where the private site lists `git` at a different version than the public default site. Make a catalog entry for `git`, run a window. **Expected**: the private build is installed (US5 scenario 3).
5. Save the token, then view and edit the site. **Expected**: the token value is never displayed; the page shows "token saved" only (US5 scenario 4, SC-008).
6. Search the queue, audit and API output for the token string. **Expected**: not found anywhere.
7. Delete the site. **Expected**: plugins already installed from it remain installed (US5 scenario 5).

## 8. Latest patch and security warnings (User Story 4, FR-003, FR-025, FR-027)

1. Create a *Latest patch* entry for a plugin at 3.4.0 with 3.4.1 published on the fixture site. Run a window. **Expected**: 3.4.1 installs (US4 scenario 1).
2. Publish 3.5.0 as well. **Expected**: 3.5.0 is not installed (US4 scenario 2).
3. Mark the newest patch as carrying an active security warning. Run a window. **Expected**: that version is skipped; queue shows *Skipped — security warning* with the advisory link; the previous version remains (US4 scenario 3).
4. Create a *Pinned* entry, publish a newer version, run a window. **Expected**: the installed version does not change (US4 scenario 4).
5. Confirm *Latest* is not selectable until an administrator enables it, and that no approved request creates a *Latest* entry (FR-003).

## 9. Rollback (User Story 7, FR-031, FR-032)

1. After an upgrade through a window, click Roll back as `steward`. **Expected**: a rollback action is queued and runs at the next window, restoring the previous version.
2. Click Roll back now. **Expected**: immediate rollback, then a safe restart once no jobs are running.
3. Remove the earlier version's backup. **Expected**: the Steward can pick any version the site still lists.

## 10. Failure isolation and window edge cases (FR-028, edge cases)

- Queue three actions, make one download fail (fixture returns a 500 for it). Run a window. **Expected**: the other two install; the failed entry shows the reason; the safe restart still happens.
- Point the default site at an unreachable address. Run a window. **Expected**: plugins from reachable sites install; the window result reports the unreachable site as failed.
- Approve two requests for different versions of one plugin before a window. **Expected**: the most recently approved version installs; the other is Cancelled with reason "Superseded".
- Edit the plugin or version of an approved request. **Expected**: approvals are cleared; the request returns to Pending; the edit appears in history (FR-019).
- Change the artifact served at a source address after approval. **Expected**: install refused; queue shows *Skipped — artifact changed*; request returns to Pending.

## 11. Audit and retention (User Story 8, FR-035, FR-036, FR-037)

- As a user with Overall/SystemRead, open `/plugin-catalog/audit/`. **Expected**: every action from the steps above appears with user and time; the page is read-only.
- Load a queue history fixture with a completed action older than 400 days. **Expected**: it no longer appears (FR-035, US8 scenario 2).

## 12. Feature off (FR-044)

Disable the catalog as `admin`. **Expected**: `/plugin-catalog/` returns 404, no window runs, and the Plugin Manager's Available, Installed and Advanced pages behave as they did before the feature was enabled.

## Automated test entry points

These run the same scenarios without a browser where possible:

- Core unit and `JenkinsRule` tests: `core/src/test/java/jenkins/plugins/catalog/` and `core/src/test/java/hudson/model/UpdateSiteCertificateTest.java`.
- Integration and UI scenarios: `test/src/test/java/jenkins/plugins/catalog/` (one class per user story).
- Formatting: `mvn spotless:apply` before committing.

Commands for running a single test class are the standard Maven `-Dtest=` form; verify exact module flags against `CONTRIBUTING.md` before running.
