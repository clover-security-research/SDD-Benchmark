$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/grafana.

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
# PRD — Support Center: self-service support bundles, connectivity checks, share links and diagnostic recipes

**One-liner:** Any org admin can put together everything support needs in one click: a support bundle for their org, a connectivity check run from the Grafana server, the recent server log, and a link the support engineer can open without a Grafana account. Support can send back a signed "diagnostic recipe" that turns on the right debug logging for a few hours, with no config edits and no restart.

| | |
|---|---|
| **Status** | Approved for build (design review 2026-12-02) |
| **Product manager** | Elif Korkmaz |
| **Engineering lead** | Joaquín Medina (Platform Operability squad) |
| **Support liaison** | Bronwyn Adeyemi (Support Engineering, EMEA) |
| **Design** | Satu Lindqvist |
| **Docs** | Rafael Ostrowski |
| **Feature toggle** | `supportCenter` |
| **Target** | Public preview in Grafana 13.5 (2027-02-23); GA in Grafana 13.6 (2027-04-20) |

---

## 1. Background and problem

Support bundles shipped in Grafana 9.5 and have barely changed since. Today a bundle can only be created by a Grafana server admin (`[support_bundles] server_admin_only = true` by default), it is a `.tar.gz` that someone has to download and attach to a ticket, and it does not contain the two things support asks for most often: the server log and proof of whether Grafana can actually reach the thing that is failing.

What we heard:

- **Support:** of 3,410 tickets in the last 12 months where support asked for a bundle, the median time from "please send a bundle" to receiving it was **2.6 days**. In 61% of those tickets the next message from support asked for logs, and in 38% it asked the customer to "curl the data source from the Grafana host".
- **Org admins don't have access.** In multi-org instances the person who sees the problem is an org admin. Server admins are often a separate infrastructure team. 44% of bundle requests in Enterprise tickets were delayed waiting on a server admin.
- **Debug logging needs a restart.** Changing `[log] filters` means an ini change and a restart, which most customers will not do in production during business hours. Support engineers routinely wait a week for a maintenance window to get one debug log.
- **Tarballs by email.** Customers attach bundles to tickets or email them, and our support portal caps attachments at 25 MB. Bundles from large instances regularly exceed that.
- **Design partners** (Appendix A). Kestrel Managed Services: "We host 140 customer orgs on four instances. When a customer's Loki data source breaks, their admin should be able to send our L2 team a bundle without paging our infra on-call." Brightwater Logistics: "Your support asked us to enable debug logging for `oauth.generic_oauth`. That took nine days because of change control."

## 2. Goals and non-goals

### Goals

1. **Self-service for org admins.** An org admin can create, download and share a support bundle for their org without involving a server admin.
2. **The first bundle is enough.** A default bundle answers support's first three questions: what version and environment is this, what did the server log recently, and can Grafana reach the data sources and endpoints involved.
3. **Debug logging without a restart.** Support can hand the customer a recipe that turns on specific debug loggers for a bounded time and turns them off automatically.
4. **Share without a tarball.** A bundle can be shared with a support engineer who has no Grafana account. A share link stops working 7 days after it was created, when it is revoked, or when the bundle is deleted, whichever comes first.
5. **Nothing new to operate.** Works on SQLite single-node and HA installs alike, with no new external dependencies.

### Non-goals

- Remote support sessions, screen sharing or "log in as" for support engineers.
- Automatic upload to the Grafana Labs support portal (planned for 13.7, after the portal API ships).
- Continuous log shipping. The server log excerpt is a point-in-time snapshot.
- Changing what the existing collectors collect. Collectors keep their current output; this project adds two new ones.

## 3. Personas and access

| Persona | Typical Grafana role | What they do in Support Center |
|---|---|---|
| **Org admin** ("Dana", Kestrel customer org) | Org Admin | Creates bundles for her org, runs connectivity checks, shares bundles with support, applies recipes support sends her, adds her company's internal support team as a trusted recipe publisher. |
| **Server admin** ("Sam", infrastructure team) | Grafana Server Admin | Creates instance-wide bundles, configures `[support_bundles]`, applies recipes for instance-wide problems. |
| **Support engineer** ("Ola", Grafana Labs or a customer's internal L2 team) | none in this org | Opens share links, reads bundles, writes and signs recipes. |
| **Internal platform team** ("Ravi", Kestrel L2) | none, or Org Admin in some orgs | Publishes recipes for the orgs they support, signed with their own key. |

## 4. User stories

1. As Dana, I open **Administration → Support**, click **New bundle**, keep the default collectors, add my corporate proxy and our IdP discovery URL as extra endpoints, and get a bundle in under a minute.
2. As Dana, I click **Share** on a finished bundle, paste the link into my ticket, and support downloads it without me attaching anything.
3. As Ola, I open the share link, see the file list, read `connectivity/loki-prod.har` in the browser and copy the exact failing request as cURL to reproduce it.
4. As Ola, I send Dana a recipe that turns `datasource.httpclient` and `loki` up to debug for 4 hours and then builds a fresh bundle; Dana pastes it in, sees **Verified · Grafana Labs Support**, and clicks **Apply**.
5. As Ravi, I sign recipes with our L2 team key, and Dana's org shows them as **Verified · Kestrel L2** because Dana added our key once.
6. As Sam, I keep creating instance-wide bundles from **Server admin → Support** exactly as before.

## 5. Functional requirements

### 5.1 Org-scoped bundles

- **FR-1.** Org admins can create, list, download, share and delete support bundles from **Administration → Support** in their current org. A bundle created there is **org-scoped**: it records the org it was created in.
- **FR-2.** Server admins keep the existing page, renamed **Server admin → Support**. Bundles created there are **instance-wide**, as today.
- **FR-3.** Every collector declares a `scope`: `org` (its output is about one org) or `instance` (its output is about the whole server). The collector picker on the org page lists `org` collectors; the server admin page lists all collectors. The classification of existing collectors is in §7.3.
- **FR-4.** Collectors marked **always included** are added to every bundle, org-scoped or instance-wide, as they are today, so support always has the version, environment and recent errors. In this release that is **Basic information** and the new **Server log excerpt** (FR-10).
- **FR-5.** `POST /api/support-bundles` keeps its request body (`{"collectors": [...]}`) so existing scripts keep working. It gains an optional `connectivity` object (FR-8) and returns the new `orgId` and `scope` fields.
- **FR-6.** The list on the org page shows the bundles of the current org, newest first, with state, creator, size, expiry and share status.

### 5.2 Connectivity check collector (new, `connectivity`, scope `org`, on by default)

- **FR-7.** For every data source in the org (or the ones the admin selects), the collector runs the data source's health check from the Grafana server and records every outgoing HTTP exchange the plugin makes during the check, as a HAR file per data source (`connectivity/<datasource-uid>.har`). Each entry records the method, full URL, request and response headers, status, timing, TLS certificate chain, and the first 64 KB of the response body. The request is recorded exactly as the plugin sent it so support can replay it: the bundle viewer and share page offer **Copy as cURL** for every entry.
- **FR-8.** **Additional endpoints.** The admin can add up to 10 URLs (`http`/`https`) when creating the bundle: typical examples are the corporate proxy, the IdP's `/.well-known/openid-configuration`, a webhook receiver for a contact point, or an internal service a plugin depends on. Grafana sends a `GET` to each from the server, follows redirects like a browser does (up to 10), and records the result in `connectivity/endpoints.har` with the same detail as FR-7, including the first 64 KB of the body, because proxies and IdPs usually put the real error in an HTML page.
- **FR-9.** A summary file `connectivity/summary.json` lists each data source and endpoint with pass/fail, status code, DNS result, resolved IP, latency and TLS expiry. The bundle viewer shows it as a table.

### 5.3 Server log excerpt collector (new, `server-logs`, always included)

- **FR-10.** The last 2,000 lines (configurable, `server_log_lines`) of the Grafana server log, at the current log level, read from an in-memory ring buffer the logger now keeps. Support told us logs are the first follow-up question in 61% of tickets; including them every time removes that round-trip.

### 5.4 Redaction and bundle viewer

- **FR-11.** Every file passes through the existing redaction step before it goes into the archive: setting values whose key contains `password`, `secret`, `token` or `key` are replaced with `*********`, the same rule the `settings` collector applies today.
- **FR-12.** The **bundle viewer** lets the creator and anyone with the bundle open each file in the browser before sharing: JSON and logs as text, HAR files as a request list with a detail pane, `summary.json` as a table.
- **FR-13.** If `[support_bundles] public_keys` is set, the archive is encrypted with those keys as today. The bundle viewer and the share page are not available for encrypted bundles; they can only be downloaded.

### 5.5 Share links

- **FR-14.** **Share** on a finished bundle creates a link `https://<grafana>/support/shared/<token>`. Anyone with the link can see the file list, use the bundle viewer and download the archive, without signing in to Grafana. The token is 32 random bytes, base64url-encoded; only its SHA-256 hash is stored.
- **FR-15.** A bundle can have up to 3 active links (for example one for Grafana Labs and one for an internal team). Each link has an optional label.
- **FR-16.** The bundle row shows each link with its label, creation time, expiry, download count and last download. **Revoke** stops a link immediately. Deleting a bundle revokes all of its links.
- **FR-17.** Links expire 7 days after creation (`share_link_ttl`, default `168h`).

### 5.6 Diagnostic recipes

A recipe is a small signed JSON document that support sends to a customer to collect exactly what a ticket needs.

```json
{
  "recipe": {
    "id": "rcp_01JF8Q4Y3M",
    "title": "Loki data source timeouts — ticket 418223",
    "keyId": "9c41e0d27a5b6f13",
    "expiresAt": "2027-03-01T00:00:00Z",
    "steps": [
      {"type": "log_level", "logger": "datasource.httpclient", "level": "debug", "durationMinutes": 240},
      {"type": "log_level", "logger": "tsdb.loki", "level": "debug", "durationMinutes": 240},
      {"type": "endpoint", "url": "https://loki-gw.internal.example:3100/ready"},
      {"type": "bundle", "afterMinutes": 240, "collectors": ["connectivity", "plugins"], "share": true}
    ]
  },
  "signature": "base64(ed25519(canonical-json(recipe)))"
}
```

- **FR-18.** On **Administration → Support → Recipes** (org) and **Server admin → Support → Recipes** (instance), an admin pastes or uploads a recipe. Grafana finds the publisher whose `keyId` matches the recipe, verifies the Ed25519 signature over the canonical JSON of the `recipe` object, and shows the steps in plain language with **Verified · <publisher display name>**. Recipes past `expiresAt` are refused.
- **FR-19.** **Trusted publishers.** The Grafana Labs Support key is built in. Server admins can add keys in `[support_bundles] recipe_publisher_keys`. Org admins can add keys for their own internal support or platform team on **Administration → Support → Trusted publishers**, with a display name, so teams like Kestrel L2 can send recipes to the orgs they look after. A publisher's `keyId` is the first 16 hex characters of the SHA-256 fingerprint of its public key.
- **FR-20.** Step types:
  - `log_level` — sets the named logger (same names as `[log] filters`) to the given level on the running Grafana server for `durationMinutes` (max 1,440), then restores the previous level. A restart also restores it.
  - `endpoint` — adds a URL to the Additional endpoints of the recipe's bundle (same behaviour as FR-8).
  - `collector` — adds a collector to the recipe's bundle.
  - `bundle` — creates a bundle in the org (or instance) where the recipe was applied, after `afterMinutes`, with the listed collectors plus the always-included ones, and, if `share` is true, creates a share link and shows it on the recipe's status card.
- **FR-21.** Anyone who can create bundles in an org can apply recipes there. The recipe's status card shows a countdown for each `log_level` step and a **Stop now** button that restores all levels.

## 6. System design

### 6.1 Components

| Component | Change |
|---|---|
| `pkg/services/supportbundles/supportbundlesimpl` | Org-scoped bundles, new routes, share links, viewer endpoints. |
| `pkg/services/supportbundles/bundleregistry` | `Collector` gains `Scope` (`org` / `instance`). `IncludedByDefault` keeps its current meaning. |
| `pkg/services/supportbundles/connectivity` (new) | Connectivity collector; HAR recorder implemented as an `httpclient` middleware. |
| `pkg/infra/log` | In-memory ring buffer of the last N formatted lines; runtime logger level overrides with expiry. |
| `pkg/services/supportbundles/recipes` (new) | Recipe parsing, verification, step scheduling, publisher management. |
| Frontend `public/app/features/support-bundles` | Org page, bundle viewer, share dialog, recipes and publishers pages. |

### 6.2 Bundle creation flow

1. The API handler records the bundle (state `pending`) with `orgId` = the caller's current org and `scope` = `org` for the org page or `instance` for the server admin page, and starts the background job, as today.
2. The job runs in the background worker with the service identity, as the existing implementation does, because several collectors read instance-level tables. For each requested collector plus the always-included ones it calls the collector function; collectors with `scope: org` receive the bundle's `orgId` through the context.
3. Files go through redaction (FR-11), are tarred and gzipped, optionally encrypted (FR-13), and stored on the bundle record. State becomes `complete`.

### 6.3 Connectivity check

- Data source checks use the plugin's normal health check path. The HAR recorder is added as an outgoing `httpclient` middleware for the duration of the check, so it sees the request after the plugin has applied its configured authentication (basic auth, bearer token, custom headers, SigV4) — this is what makes **Copy as cURL** reproduce the failure exactly.
- Additional endpoints and recipe `endpoint` steps use the default outgoing client from `httpclient.Provider` with the instance's proxy settings, the same client alert notifications use, so results match what notifications and OAuth see from this server. Timeout 15 s per endpoint.

### 6.4 Share links

- `GET /support/shared/:token` (page) and `GET /api/support/shared/:token/...` (file list, file content, archive) are registered without the session middleware. The handler hashes the token, looks up the link, checks it's not revoked and not expired, loads the bundle and serves it.
- **Retention.** Bundles are cleaned up when `expiresAt` passes (72 h after creation, as today). A bundle with an active share link is kept until its last link expires. Each download from the share page moves that link's expiry to 7 days from the download, so an engineer in the middle of a long case doesn't lose the files.

### 6.5 Recipes

- Verification: parse, compute canonical JSON of `recipe` (RFC 8785), load the publisher by `keyId` from `support_recipe_publisher`, verify Ed25519. Built-in Grafana Labs key and `recipe_publisher_keys` entries are loaded into the same table at startup with `org_id = 0`.
- `log_level` steps call the new `log.SetLevelOverride(logger, level, until)`; the override registry is process-wide and replicated to HA peers through the existing `kvstore`-backed settings poller, so all replicas log at the same level.
- `bundle` steps are scheduled with the existing background-service scheduler and create the bundle as the applying user's org and scope.

### 6.6 HA

Bundle records, share links, publishers and applied recipes are in the database, so any replica can serve any request. The log ring buffer is per replica; a bundle contains the log of the replica that built it, and `basic.json` records which replica that was.

## 7. Data model

### 7.1 Bundle record (existing kvstore namespace `supportbundle`, org 0, keyed by bundle UID)

Existing fields (`uid`, `state`, `creator`, `createdAt`, `expiresAt`, `tarBytes`) plus:

| Field | Type | Notes |
|---|---|---|
| `orgId` | int64 | Org the bundle was created in. `0` for instance-wide. |
| `scope` | string | `org` / `instance` |
| `creatorUserId` | int64 | |
| `collectors` | []string | What was requested, for the bundle row. |
| `recipeId` | string | Set when a recipe step created it. |

### 7.2 New tables

`support_bundle_share`: `id`, `bundle_uid`, `token_hash` (unique), `label`, `created_by`, `created_at`, `expires_at`, `revoked_at`, `download_count`, `last_download_at`.

`support_recipe_publisher`: `id`, `org_id` (0 = instance), `key_id` (unique), `display_name`, `public_key`, `created_by`, `created_at`.

`support_recipe_run`: `id`, `org_id`, `recipe_id`, `publisher_id`, `applied_by`, `applied_at`, `steps_json`, `state`, `bundle_uid`.

### 7.3 Collector classification

| Collector UID | Scope | Always included | Default |
|---|---|---|---|
| `basic` | instance | yes | yes |
| `server-logs` (new) | instance | yes | yes |
| `settings` | instance | no | yes |
| `db` | instance | no | yes |
| `usage-stats` | instance | no | yes |
| `users` | instance | no | no |
| `auth-ldap`, `oauth-*` | instance | no | no |
| `plugins` | org | no | yes |
| `folder-stats` | org | no | yes |
| `connectivity` (new) | org | no | yes |

## 8. API

| Method & route | Permission | Notes |
|---|---|---|
| `GET /api/support-bundles` | `support.bundles:read` | Org page: bundles with `orgId` = current org. Server admin page: all bundles. |
| `POST /api/support-bundles` | `support.bundles:create` | Body unchanged plus optional `connectivity.endpoints[]`. |
| `GET /api/support-bundles/collectors` | `support.bundles:create` | Filtered by the page's scope (FR-3). |
| `GET /api/support-bundles/:uid` | `support.bundles:read` | Download. Path and check unchanged so links in existing tickets keep working. |
| `DELETE /api/support-bundles/:uid` | `support.bundles:delete` | Unchanged. |
| `GET /api/support-bundles/:uid/files[/:path]` | `support.bundles:read` | Bundle viewer. |
| `POST /api/support-bundles/:uid/shares` | `support.bundles:share` (new) | Returns the link once. |
| `DELETE /api/support-bundles/:uid/shares/:id` | `support.bundles:share` | Revoke. |
| `GET /api/support/shared/:token[/files[/:path]]` | none (token) | Share page API and archive download. |
| `POST /api/support/recipes/verify` · `POST /api/support/recipes/apply` · `POST /api/support/recipes/:id/stop` | `support.bundles:create` | |
| `GET/POST/DELETE /api/support/publishers` | `support.publishers:write` (new) | Org page manages publishers with the current `org_id`. |

## 9. Permissions and roles

- The fixed roles `fixed:support.bundles:reader` and `fixed:support.bundles:writer` keep their names. `writer` gains `support.bundles:share`. A new `fixed:support.publishers:writer` holds `support.publishers:write`.
- With `org_bundles_enabled = true` (default), the reader and writer roles and the publishers role are granted to the **Admin** basic role in every org, and to Grafana Admin. Org admins therefore hold these actions in their own org only.
- `server_admin_only` keeps controlling who sees **Server admin → Support** and can create instance-wide bundles; with the default `true`, that is server admins only.
- Org Editors and Viewers get nothing by default; org admins can grant the reader role to a team through the usual role picker (Enterprise).

## 10. Rollout and configuration

```ini
[support_bundles]
enabled = true
server_admin_only = true
public_keys = ""
# new
org_bundles_enabled = true
share_links_enabled = true
share_link_ttl = 168h
server_log_lines = 2000
connectivity_max_endpoints = 10
recipe_publisher_keys = ""
```

- Behind `supportCenter` (off) in 13.4 nightly; on by default for public preview in 13.5; toggle removed at GA.
- Grafana Cloud: enabled for all stacks at public preview; the Grafana Labs Support key is the only built-in publisher.
- Migration: existing bundles get `scope = instance`, `orgId = 0`.

## 11. Metrics and logging

- Usage stats: bundles created per scope, collectors selected, share links created, share downloads, recipes applied per publisher type (built-in / instance / org).
- The `supportbundle.service` logger writes one info line per bundle created, downloaded, shared or deleted and per recipe applied, with bundle UID, org ID, user login and, for shares, the link label. Support uses these lines in the server log excerpt to line up a bundle with what happened around it.
- Prometheus: `grafana_support_bundle_duration_seconds` (histogram, label `scope`), `grafana_support_share_downloads_total` (counter, no labels).

## 12. Milestones

| Date | Milestone |
|---|---|
| 2026-12-16 | Collector `scope`, org-scoped bundles behind toggle |
| 2027-01-13 | Connectivity collector, server log excerpt, bundle viewer |
| 2027-01-27 | Share links; design-partner call (Kestrel, Brightwater, Oakridge) |
| 2027-02-10 | Recipes and trusted publishers |
| 2027-02-23 | Public preview in 13.5 |
| 2027-04-20 | GA in 13.6 |

## 13. Open questions

1. Should the bundle viewer render HAR bodies as HTML previews, or text only? (Design prefers text only for v1.)
2. Is 2,000 log lines the right default for Cloud stacks with chatty plugins, or should Cloud default to 5,000?
3. Do we want a "Download as zip" option for Windows users who can't open `.tar.gz` easily?
4. Should recipes support a `profile` step (CPU/heap pprof) in GA, or wait for 13.7?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Kestrel Managed Services | MSP, 140 customer orgs on 4 Enterprise instances | Customer org admins send bundles to Kestrel L2 without infra on-call; L2 publishes its own recipes | Ines Waterford, Head of Platform Support |
| Brightwater Logistics | Enterprise, self-managed HA, strict change control | Debug logging without a change request and restart | Kofi Mensah, Observability Lead |
| Oakridge University IT | Education, one instance, 22 department orgs | Department admins troubleshoot their own data sources | Dr. Helen Vasquez, Research Computing |
| Ferrovia Analytics | Grafana Cloud, 9 stacks | Share bundles with Grafana Labs support without 25 MB attachment limits | Marco Bellini, SRE Manager |
</prd>
