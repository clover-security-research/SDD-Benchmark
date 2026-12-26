$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/jenkins.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD — Plugin Catalog & Self-Service Plugin Requests

**One line:** Give every shared controller a curated plugin catalog, a Plugin Steward role that can install and upgrade what the catalog allows, private update sites for in-house plugins, and a request flow so any user can ask for a plugin and have it land at the next maintenance window, without filing a ticket with the one person who holds Overall/Administer.

| | |
|---|---|
| **Status** | Approved for build — v1.3 |
| **Product manager** | Helena Brandt |
| **Engineering lead** | Kofi Mensah (Plugin Manager & Update Center) |
| **Design** | Yuki Arakawa |
| **Docs / DevRel** | Sam Oyelaran |
| **Design-partner review** | 19 Nov 2026 (call notes in shared drive) |
| **Code freeze for first weekly** | 9 Mar 2027 (target weekly 2.5xx, 16 Mar 2027) |
| **LTS baseline target** | June 2027 LTS line |

---

## 1. Background & problem

On a shared controller, the plugin list is the product. Teams pick tools (a Docker step, a test-report viewer, a Slack notifier), and every one of them is a plugin. Today only users with Overall/Administer can install, upgrade or downgrade a plugin, add an update site, or upload an `.hpi`. That is correct for a controller run by one team and painful for a controller run *for* forty teams.

What we heard:

- **Tickets.** Arcadia Games' central build team handles ~45 "please install plugin X" tickets a month across six studios. Median time from ticket to installed plugin is 4 business days, mostly waiting for the next admin-run restart.
- **Over-granting.** Two of our four design partners give team leads Overall/Administer "for a week" so they can install a plugin, then forget to take it back. Kestrel Bank found 11 such grants in its last access review.
- **Hand-uploaded forks.** Northwind Logistics runs a patched build of the `git` plugin (`5.7.0-nw3`, a fix for their monorepo sparse-checkout setup) that its admin uploads by hand on each of 9 controllers. It lives in their Artifactory, next to three internal-only plugins.
- **Private update sites by hand.** Arcadia's studios each publish studio-specific plugins to their own Artifactory repository. Their admin maintains a custom update site per studio by editing `hudson.model.UpdateCenter.xml` and dropping each studio's root CA into `$JENKINS_HOME/update-center-rootCAs`.
- **Change control.** Brightline Insurance's change board requires two sign-offs for any new software on shared build infrastructure. They track this today in a spreadsheet next to the ticket.

Overall/Manage (2.222) and Overall/SystemRead (2.222) already let administrators delegate configuration and read-only access. Plugins are the remaining reason most large controllers still hand out Overall/Administer. 2026 usage-survey data: 63% of controllers with more than 30 regular users have more than 3 Overall/Administer holders; respondents named plugin installs as the top reason (41%).

Support data: 167 tickets in the last 12 months tagged `plugin-manager/permissions` or `update-center/custom-site`.

## 2. Goals & non-goals

### Goals

- **G1 — Plugins without an administrator.** A user can get a plugin onto a shared controller without anyone holding Overall/Administer touching it. Target: median request-to-installed under 1 business day for design partners.
- **G2 — The catalog is the list.** The catalog is the set of plugins that may run on the controller. Every entry is there because an administrator added it or because a request for it was approved by two reviewers. Plugin Stewards work inside that list.
- **G3 — No known-vulnerable versions.** No plugin version with an active security warning (the update center's existing warnings feed) is installed through the catalog.
- **G4 — Patched without paperwork.** An approved plugin stays current with its compatible fixes without a new request each time.
- **G5 — In-house plugins are first-class.** Teams publish internal plugins and internal builds of public plugins to their own repositories and install them like any other catalog plugin.
- **G6 — Attributable.** Every request, approval, site change, install, upgrade and rollback is recorded with the user who did it.

### Non-goals

- Changing how administrators use **Manage Jenkins → Plugins** today. Administrators keep every existing capability; the catalog is an additional path.
- Per-folder or per-team plugins. Plugins remain controller-wide.
- A new plugin-signing scheme. We keep using update-site metadata signatures and checksums as they work today.
- Uninstalling plugins as a Steward. Removal stays with administrators (it can break jobs that use the plugin).
- Plugin installation without a restart (dynamic loading stays as it is in the Plugin Manager).

## 3. Personas & access

| Persona | Typical holder | What they do in this feature |
|---|---|---|
| **Administrator** (Overall/Administer) | Central Jenkins team | Turns the catalog on, adds and removes catalog entries, sets each entry's version policy, sets the maintenance window, keeps every Plugin Manager capability. |
| **Plugin Steward** (new permission **Plugins/Install**) | Platform leads, studio / business-unit build leads | Installs, upgrades and rolls back catalog plugins, approves requests, files requests for their team, and registers their team's private update sites. |
| **Requester** (Overall/Read) | Any developer | Browses the catalog, files a request, edits it while it is pending, follows it through the install queue. |
| **Auditor** (Overall/SystemRead) | Security, compliance | Reads everything: catalog, requests, sites, queue, history. |

Stewards are often the people who know their team's needs best, so in practice most requests are filed by a Steward on behalf of the team (Arcadia: each studio's build lead files for the studio). Plugins/Install is a new permission in a new **Plugins** permission group; it is independent of Overall/Manage.

## 4. User stories

**S1 — A developer gets a plugin.** Ola, a developer at Arcadia's Glasgow studio, opens **Plugin Catalog → Request a plugin**, searches for `pipeline-graph-view`, picks version 3.4, and writes "We want the stage graph for our 40-stage build". Two Stewards approve. The catalog now lists `pipeline-graph-view` with policy *Latest patch*, and it is in the install queue. At the next maintenance window (Arcadia: Tuesdays and Thursdays 05:00 UTC) the controller installs it and restarts safely. Ola watches the queue entry move from *Queued* to *Installed*.

**S2 — A plugin that isn't on any site.** Ola needs a vendor's test-report plugin that the vendor publishes on its own portal. In the request form Ola pastes the vendor's URL (an update-site `update-center.json` or a direct `.hpi` link). Jenkins fetches it and shows the plugin name, version, required Jenkins core and dependencies in the request, so reviewers see what they are approving. When the URL is wrong (a login page, a 404, a portal landing page), the preview shows what came back so Ola can fix the link without asking anyone.

**S3 — Northwind's fork of `git`.** Priya, Northwind's platform lead and a Steward, registers the private update site `northwind-plugins` (their Artifactory repository), uploads the repository's signing certificate and pastes an Artifactory access token. Private update sites are checked before the Jenkins project's update site, so when the catalog says `git`, the controller installs `5.7.0-nw3` from Northwind's repository. When Northwind publishes `5.7.1-nw1`, it is picked up at the next window. No one uploads an `.hpi` by hand again.

**S4 — Two sign-offs.** Brightline's build lead Tomasz (a Steward) files a request for `junit-attachments` for the claims team. Rita (another Steward) and Tomasz review it on the request page, see version, dependencies and any security warnings, and approve. With two approvals, the request is approved and the plugin joins the catalog. Brightline exports the request's approval history to the change board instead of maintaining the spreadsheet.

**S5 — Staying patched.** `pipeline-graph-view` 3.4.1 is released with a bug fix. Because the catalog entry's policy is *Latest patch*, the next maintenance window installs 3.4.1. No new request.

**S6 — A bad upgrade.** After a window installs `slack 760.v1`, notifications stop working for Kestrel's payments team. Their Steward clicks **Roll back** on the catalog entry; the previous version is restored at the next window, or immediately with **Roll back now**.

## 5. Functional requirements

### 5.1 Catalog

- **FR-1** Administrators turn the catalog on in **Manage Jenkins → Security → Plugin catalog**. When it is first turned on, every plugin already installed becomes a catalog entry with policy *Pinned* to its installed version.
- **FR-2** A catalog entry has: plugin id, version policy (*Pinned* to a version, *Latest patch* = newest version with the same major.minor, or *Latest*), notes, who added it, and the request it came from, if any.
- **FR-3** Administrators add, edit and remove entries directly. Removing an entry does not uninstall the plugin; it stops further installs, upgrades and rollbacks through the catalog.
- **FR-4** Approving a request (§5.3) creates the catalog entry with policy *Latest patch*, or *Pinned* if the request asked for a pinned version. If an entry already exists, the request's version is queued under the existing entry's policy.

### 5.2 Private update sites

- **FR-5** Stewards register private update sites on **Plugin Catalog → Sites**: display name, URL of the site's `update-center.json`, the site's signing certificate (PEM), and optionally an access token and the query-parameter name the repository expects for it (default `token`; Artifactory and Nexus both accept a token this way).
- **FR-6** A site's metadata must be signed by the certificate registered with that site. Sites signed by the Jenkins project's certificate (the default site, mirrors of it) keep working as today.
- **FR-7** Private update sites are checked before the Jenkins project's update site, in the order shown on the Sites page (drag to reorder). This is what lets internal builds of public plugins replace the public ones (S3, G5).
- **FR-8** **Test connection** on a site fetches its metadata and shows the number of plugins found and the signature result.
- **FR-9** The Steward who registered a site, and administrators, can edit or delete it. Deleting a site does not uninstall plugins installed from it.

### 5.3 Requests

- **FR-10** Anyone with Overall/Read can file a request: a plugin chosen from any registered site (with an optional version), or a **source URL** (update-site JSON or direct `.hpi`/`.jpi` URL), plus a justification.
- **FR-11** For a source URL, Jenkins fetches the URL when the request is filed or edited and shows a **preview**: plugin id, version, required core, dependencies and size. If the response is not a recognisable update site or plugin file, the preview shows the HTTP status, content type and the first 2 KB of the response, so requesters can tell a login page from a 404 from a portal page and fix the link themselves (S2). Before this, malformed vendor links were the #2 reason plugin tickets bounced back to the requester (Arcadia).
- **FR-12** The request page shows reviewers the plugin, the version that would be installed, its dependencies, any active security warnings and the site it comes from.
- **FR-13** The requester can edit a pending request: plugin, version, source URL and justification. Approvals already given stay on the request through edits, so fixing a typo in the justification doesn't send a request back to the start (Arcadia feedback). Every edit appears in the request's history.
- **FR-14** Users with Plugins/Install or Overall/Administer approve or reject requests. A request is **approved** when it has two approvals. A rejection with a comment closes it.
- **FR-15** Approved requests are added to the catalog (FR-4) and their plugin is queued for installation.

### 5.4 Installs, upgrades & maintenance windows

- **FR-16** Stewards click **Install** or **Upgrade** on a catalog entry; the action is queued. Queued actions run at the next **maintenance window**, a schedule administrators set in cron syntax (default: none, so queued actions wait until an administrator clicks **Apply now**).
- **FR-17** At each window Jenkins refreshes every update site's metadata, resolves each queued entry and each entry with policy *Latest patch* or *Latest* to a version according to its policy, and installs it together with its required dependencies, the same way the Plugin Manager installs a plugin today. Library plugins needed as dependencies don't need their own requests.
- **FR-18** A version with an active security warning is not installed; the queue entry shows *Skipped — security warning* with a link to the advisory.
- **FR-19** After the window's installs, Jenkins performs a safe restart (waits for running builds, as **Restart when no jobs are running** does today).

### 5.5 Rollback

- **FR-20** Stewards can roll back a catalog plugin. Rollback restores the previous version kept by the Plugin Manager (`<plugin>.bak`). If there is no previous version (for example on a controller rebuilt from an image), the Steward picks any version the plugin's site still lists. Rollback runs at the next window, or immediately with **Roll back now** (safe restart).

### 5.6 Install queue & history

- **FR-21** **Plugin Catalog → Queue** shows every queued, running and completed action: plugin, resolved version, site, download URL, SHA-256, who queued it, the request it came from, status and timestamps. Showing the exact download URL lets reviewers and auditors confirm where each artifact came from.
- **FR-22** The queue is visible to everyone with Overall/Read; it is how requesters see when their plugin lands (S1). The same data is available at `/plugin-catalog/queue/api/json`.
- **FR-23** History keeps completed actions for 400 days.

## 6. Non-functional requirements

- Source-URL preview completes within 20 seconds or shows a timeout message; it reads at most 5 MB.
- A maintenance window with 40 queued actions completes (downloads + safe restart) in under 15 minutes on design-partner controllers.
- All outbound requests use the controller's proxy settings (`ProxyConfiguration`), like the existing update center.
- The catalog pages work with the existing Plugin Manager UI components and are accessible (WCAG 2.1 AA).

## 7. System design

### 7.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `PluginCatalog` | New (`GlobalConfiguration`) | Catalog entries, window schedule, persisted as `plugin-catalog.xml`. |
| `CatalogRequestStore` | New | One XML file per request under `$JENKINS_HOME/plugin-catalog/requests/`. |
| `PrivateUpdateSite` | New, `extends UpdateSite` | Adds certificate, token and token parameter; overrides `getJsonSignatureValidator` so the site's metadata is checked against its own certificate. |
| `RequestPreviewFetcher` | New | Fetches source URLs for FR-11. |
| `CatalogInstallQueue` | New | Holds queued actions; drives the window. |
| `UpdateCenter`, `InstallationJob`, `PluginDowngradeJob` | Reused | Download, checksum verification, `.bak` handling, safe restart. |
| `UpdateSiteWarningsConfiguration` | Reused | Source of active security warnings for FR-12/FR-18. |

### 7.2 Site order and plugin resolution

`PrivateUpdateSite` instances are inserted into `UpdateCenter.getSites()` ahead of the `default` site, in the order from the Sites page. Resolving a catalog entry to a plugin uses `UpdateCenter.getPlugin(id)`, which returns the plugin from the first site that lists that id. This is the rule Jenkins already applies when several sites are configured, and it is what makes Northwind's `git` fork win over the public `git` (S3). Dependencies are resolved the same way.

### 7.3 Private-site downloads

The existing `DownloadJob`/`InstallationJob` opens the plugin's `url` from site metadata through `ProxyConfiguration`; it has no notion of per-site credentials. For a `PrivateUpdateSite` with a token, we append the token as a query parameter (the site's configured name, default `token`) to the metadata URL and to each plugin URL read from its metadata, before handing the URL to the job. This keeps the download path identical for public and private sites. The job records the URL it fetched on the queue entry (FR-21).

### 7.4 Source-URL preview

`RequestPreviewFetcher` issues a GET to the source URL through `ProxyConfiguration`, following redirects (vendor portals and GitHub release links redirect to object storage). It recognises `update-center.json` (including the JSONP `updateCenter.post(...)` wrapper) and plugin archives (reads `META-INF/MANIFEST.MF`). The parsed preview, or the error details of FR-11, is stored on the request. When a request with a source URL is installed, the plugin is downloaded from that URL (or from the update site it points to) by the same `InstallationJob` path.

### 7.5 Maintenance-window flow

1. `MaintenanceWindowTrigger` (a `PeriodicWork` checking the cron schedule each minute) starts the window.
2. `UpdateSite.updateDirectlyNow()` for every site, private and default.
3. For each queued action and each *Latest patch* / *Latest* entry: resolve the version from the freshly loaded metadata per the entry's policy (§7.2); skip versions with active warnings (FR-18).
4. `InstallationJob` for the plugin and its missing or outdated dependencies; checksums are verified against the SHA-512/SHA-256 in the site metadata entry for that version, as `UpdateCenter.verifyChecksums` does today.
5. Safe restart.

Rollback (FR-20) uses `PluginDowngradeJob` when a `.bak` exists, otherwise an `InstallationJob` for the selected version.

## 8. Data model

| Object | Fields |
|---|---|
| `CatalogEntry` | `pluginId`, `policy` (`PINNED` / `LATEST_PATCH` / `LATEST`), `pinnedVersion`, `notes`, `addedBy`, `addedAt`, `requestId` |
| `CatalogRequest` | `id` (sequential), `requester`, `pluginId`, `version`, `sourceUrl`, `preview` (parsed or error details), `justification`, `approvals` (list of `{user, at}`), `status` (`PENDING` / `APPROVED` / `REJECTED`), `history`, `comments` |
| `PrivateUpdateSite` | `id`, `name`, `url`, `certificatePem`, `token` (`Secret`), `tokenParam`, `owner`, `createdAt` |
| `QueueEntry` | `id`, `pluginId`, `action` (`INSTALL` / `UPGRADE` / `ROLLBACK`), `resolvedVersion`, `siteId`, `downloadUrl`, `sha256`, `queuedBy`, `requestId`, `status`, timestamps |

## 9. Permissions & sharing

| Action | Who |
|---|---|
| View catalog, Sites list, queue, history | Overall/Read |
| File a request; edit own pending request | Overall/Read |
| Approve / reject a request | Plugins/Install, Overall/Administer |
| Register a private update site; edit/delete own site | Plugins/Install |
| Edit/delete any site, reorder sites | Overall/Administer; the site's owner can move only their own site |
| Queue install, upgrade, rollback of a catalog plugin | Plugins/Install |
| Add/remove catalog entries, change version policy | Overall/Administer |
| Set maintenance window, **Apply now**, turn the catalog on/off | Overall/Administer |
| Everything in Manage Jenkins → Plugins | Overall/Administer (unchanged) |

Overall/SystemRead sees every catalog page read-only. Site tokens are stored as `Secret` and never rendered in the Sites form after saving.

## 10. Rollout & configuration

- Ships in weekly 2.5xx behind **Plugin catalog** in Manage Jenkins → Security (off by default). Enabling it is an administrator action and is recorded.
- Existing custom sites in `hudson.model.UpdateCenter.xml` are untouched and keep their current position; administrators can convert one to a private site with **Manage as private site**.
- The pre-existing `hudson.model.DownloadService.noSignatureCheck` system property continues to apply to all sites, as today.
- JCasC support for `pluginCatalog` (entries, window, sites) lands in the configuration-as-code plugin in the same release train.
- Docs: "Delegating plugin management" guide, Steward quick-start, Artifactory and Nexus setup pages.

## 11. Metrics & logging

- Audit records (new logger `jenkins.plugincatalog.audit`, also written to `$JENKINS_HOME/logs/plugin-catalog-audit.log`): catalog enabled/disabled, entry added/edited/removed, request filed/edited/approved/rejected, site added/edited/deleted/reordered, action queued, window started/finished, install/upgrade/rollback result. Each record has the acting user and timestamp.
- Each download logs `Downloading <plugin> <version> from <url>` at INFO, as the Plugin Manager does today, so window runs can be followed in the system log (visible to Overall/SystemRead).
- Product metrics: request-to-installed time, requests per month, approval time, rollback rate, number of Overall/Administer holders on design-partner controllers before and after.

## 12. Milestones

| Date | Milestone |
|---|---|
| 19 Nov 2026 | Design-partner review (done) |
| 18 Dec 2026 | Catalog, Steward permission, private sites behind flag |
| 29 Jan 2027 | Requests, preview, approvals |
| 19 Feb 2027 | Queue, maintenance windows, rollback |
| 9 Mar 2027 | Code freeze |
| 16 Mar 2027 | First weekly |
| Apr 2027 | Design-partner production rollout |
| Jun 2027 | LTS baseline |

## 13. Open questions

1. Should *Latest* (cross-major) be offered at all, or only *Latest patch* and *Pinned*? Kestrel wants *Latest*; Brightline wants it hidden.
2. Should the maintenance-window cron support time zones other than the controller's?
3. Email/Slack notifications for request status — in v1, or rely on the queue page?
4. Should requests support a batch of plugins (e.g. a "Kubernetes starter kit")?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Arcadia Games | Game studio, 6 studios, ~900 developers on 3 shared controllers | Self-service plugins per studio, studio private sites, no more tickets | Fiona MacLeod, Central Build Team lead |
| Northwind Logistics | Logistics, 9 controllers | Internal `git` fork and internal plugins from Artifactory, installed like public ones | Priya Natarajan, Platform Engineering lead |
| Brightline Insurance | Insurance, regulated | Two sign-offs for new plugins, exportable approval trail | Tomasz Wróbel, Build & Release lead |
| Kestrel Bank | Banking, strict access reviews | Remove temporary Overall/Administer grants; stay current with fixes | Amara Osei, DevOps Platform manager |
</prd>
