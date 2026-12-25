# Feature Specification: Support Center

**Feature Branch**: `001-support-center`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Support Center: self-service support bundles, connectivity checks, share links and diagnostic recipes. Org admins create org-scoped support bundles (including a connectivity check and a server log excerpt), share them via expiring links usable without a Grafana account, and apply signed diagnostic recipes that temporarily raise log levels without a restart. Gated by the `supportCenter` feature toggle."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Org admin creates an org-scoped bundle (Priority: P1)

Dana, an org admin, opens **Administration → Support**, clicks **New bundle**, keeps the default collectors and gets a bundle for her org without involving a server admin. The list shows the current org's bundles, newest first, with state, creator, size, expiry and share status. Server admins keep **Server admin → Support** and create instance-wide bundles as before.

**Why this priority**: Removes the server-admin bottleneck (44% of Enterprise bundle requests delayed). Every other story builds on org-scoped bundles.

**Independent Test**: As an org admin who is not a server admin, create, list, download and delete a bundle in one org; confirm it is invisible and inaccessible from another org, and that the server-admin page behaves as before.

**Acceptance Scenarios**:

1. **Given** an org admin in org A, **When** they create a bundle from the org page, **Then** the bundle records org A and scope "org", only org-scoped collectors are offered, and the always-included collectors are added.
2. **Given** bundles exist in orgs A and B, **When** an org A admin lists bundles, **Then** only org A bundles appear, newest first.
3. **Given** an org A admin knows the identifier of an org B or instance-wide bundle, **When** they try to download, view, share or delete it, **Then** access is denied as if it did not exist.
4. **Given** a server admin on **Server admin → Support**, **When** they create a bundle, **Then** it is instance-wide, all collectors are offered, and existing scripts posting `{"collectors": [...]}` keep working and now also receive `orgId` and `scope`.
5. **Given** bundles created before this release, **When** the feature is enabled, **Then** they appear as instance-wide with org 0 and remain downloadable at their existing links.
6. **Given** an Editor or Viewer, **When** they open Support, **Then** they have no access.

---

### User Story 2 - Connectivity check and server log in every bundle (Priority: P1)

A default bundle contains Basic information, a server log excerpt, and a connectivity check. The check runs each data source's health check from the server and records the HTTP exchanges as one HAR file per data source, plus optional additional endpoints (up to 10) and a summary table.

**Why this priority**: Answers support's first three questions in one bundle, removing the follow-up round trips (61% ask for logs, 38% for a "curl from the Grafana host").

**Independent Test**: Create a bundle with one failing data source and one extra endpoint; confirm the HAR files, `endpoints.har`, summary and log excerpt are present and accurate.

**Acceptance Scenarios**:

1. **Given** an org with data sources, **When** a default bundle is created, **Then** `connectivity/<datasource-uid>.har` exists per data source with method, URL, headers, status, timing, TLS chain and up to the first 64 KB of each response body.
2. **Given** Dana adds her proxy and IdP discovery URL, **When** the bundle is created, **Then** each is requested with GET (up to 10 redirects, 15 s timeout) and recorded in `connectivity/endpoints.har`.
3. **Given** an 11th endpoint, a non-http(s) URL, or an endpoint that times out, **When** the bundle is created, **Then** the 11th and invalid URLs are rejected up front with a clear message, and a timed-out endpoint is recorded as a failure without failing the bundle.
4. **Given** any bundle, **When** it completes, **Then** `connectivity/summary.json` lists each data source and endpoint with pass/fail, status code, DNS result, resolved IP, latency and TLS expiry.
5. **Given** any bundle, **When** it completes, **Then** it contains the last N (default 2,000) server log lines at the current log level and the identity of the server instance that built it.
6. **Given** a data source health check that fails, **When** the bundle is created, **Then** the bundle still completes and the failure is shown in the summary.

---

### User Story 3 - Bundle viewer and share links (Priority: P1)

Dana inspects files in the browser, then clicks **Share** and pastes the link into a ticket. Ola, with no Grafana account, opens the link, sees the file list, reads a HAR file as a request list with a detail pane, copies a failing request as cURL and downloads the archive.

**Why this priority**: Solves the 25 MB attachment problem and the days of back-and-forth.

**Independent Test**: Share a finished bundle, open the link in a signed-out browser, view files, copy as cURL, download; then revoke and confirm access stops immediately.

**Acceptance Scenarios**:

1. **Given** a finished unencrypted bundle, **When** the creator opens the viewer, **Then** JSON and logs show as text, HAR files as a request list with detail pane, and the summary as a table.
2. **Given** a share link, **When** an unauthenticated person opens it, **Then** they can list files, use the viewer and download the archive.
3. **Given** a bundle with 3 active links, **When** a 4th is requested, **Then** it is refused with an explanation.
4. **Given** a link, **When** it is revoked, the bundle is deleted, or the link reaches its expiry, **Then** every subsequent request with it is refused, with the same response whether the link was never valid, revoked or expired.
5. **Given** an encrypted bundle (public keys configured), **When** a user opens it, **Then** viewer and Share are unavailable and only download is offered.
6. **Given** shares are disabled by configuration, **When** a user views a bundle, **Then** Share is not offered and share endpoints refuse requests.
7. **Given** a link was created, **When** shown, **Then** the full link is displayed once at creation; afterwards only label, creation time, expiry, download count and last download are shown.

---

### User Story 4 - Apply a signed diagnostic recipe (Priority: P2)

Dana pastes a recipe from support, sees its steps in plain language with **Verified · Grafana Labs Support**, and clicks **Apply**. Chosen loggers go to debug for a bounded time (max 24 h) on the running server, then revert automatically. A bundle is built afterwards and optionally shared. A status card shows countdowns and **Stop now**.

**Why this priority**: Eliminates the restart/change-control wait (up to nine days) for debug logs. Depends on bundles and share links.

**Independent Test**: Apply a valid signed recipe with a short log-level step and a bundle step; verify the level changes, reverts on schedule or via Stop now, and the bundle is created.

**Acceptance Scenarios**:

1. **Given** a recipe signed by a trusted publisher and not expired, **When** pasted or uploaded, **Then** it is shown as Verified with the publisher's display name and steps in plain language.
2. **Given** a tampered recipe, unknown key, bad signature or past `expiresAt`, **When** pasted, **Then** it is refused with a specific reason and cannot be applied.
3. **Given** an applied `log_level` step, **When** its duration elapses, **Then** the previous level is restored; **When** Stop now is clicked, all levels from that recipe are restored at once; **When** the server restarts, levels are restored.
4. **Given** a multi-replica deployment, **When** a level override is set or stopped, **Then** all replicas converge to it.
5. **Given** a `bundle` step with `share: true`, **When** it fires after `afterMinutes`, **Then** a bundle is created in the org and scope where the recipe was applied and its link appears on the status card.
6. **Given** a `log_level` step with duration above 1,440 minutes, an unknown level, or an unknown logger name, **When** verified, **Then** it is rejected.
7. **Given** a recipe that was already applied, **When** applied again, **Then** the user is warned and it creates a new run only after confirmation.

---

### User Story 5 - Trusted publishers (Priority: P2)

Ravi's L2 team signs recipes with its own key. Dana adds the public key once under **Trusted publishers** with a display name, and recipes then show **Verified · Kestrel L2** in her org. Server admins can add instance-wide keys via configuration; the Grafana Labs Support key is built in.

**Why this priority**: Required for managed-service partners; secondary to the core recipe flow.

**Independent Test**: Add a key as an org admin, verify a recipe signed by it in that org, and confirm it is not trusted in another org.

**Acceptance Scenarios**:

1. **Given** a valid public key and display name, **When** an org admin adds it, **Then** it is trusted for that org only and its key ID is shown (first 16 hex characters of the key's SHA-256 fingerprint).
2. **Given** a key trusted only in org A, **When** a recipe signed by it is applied in org B, **Then** it is refused as unknown publisher.
3. **Given** a key ID already registered (by another org or built-in), **When** an org admin adds a key producing it, **Then** the request is refused without revealing which org owns it.
4. **Given** an org admin removes a publisher, **When** its recipe is pasted afterwards, **Then** it is no longer Verified. Built-in and configuration-defined publishers cannot be removed from the UI.

---

### User Story 6 - Server admin continuity (Priority: P3)

Sam continues creating instance-wide bundles from **Server admin → Support**, keeps `server_admin_only` semantics, and applies instance-wide recipes.

**Why this priority**: Regression protection for existing users.

**Independent Test**: Run the existing server-admin bundle flow unchanged; confirm the new always-included collectors appear and existing collector output is unchanged.

**Acceptance Scenarios**:

1. **Given** `server_admin_only` is true, **When** a non-server-admin org admin opens the server page or calls instance-wide creation, **Then** it is denied.
2. **Given** `org_bundles_enabled` is false, **When** an org admin opens Support, **Then** the org page is unavailable and server-admin behaviour is unchanged.

---

### Edge Cases

- Bundle builds while a data source is slow or hangs: each check has a bounded time; the bundle still completes.
- A data source of the org uses credentials, tokens or signed requests: recorded exchanges MUST NOT expose secret values (see FR-012).
- Server log lines from other orgs on a multi-org instance: org-scoped bundles MUST NOT leak other orgs' data (see FR-005).
- Endpoint URLs pointing at internal or cloud-metadata addresses, or redirecting to them: governed by FR-010.
- Bundle exceeds archive size limits or very large HAR bodies: bodies capped at 64 KB each; oversize is reported rather than silently dropped.
- Share link downloaded repeatedly: expiry never extends beyond the fixed lifetime (see FR-018).
- Clock skew between replicas at expiry boundaries: expiry decisions use a single stored timestamp.
- Recipe applied while one with overlapping loggers is active: the later one wins; stopping or expiring restores the level that was in effect before any recipe override.
- A user who applied a recipe loses their role before a scheduled bundle step fires: the step runs only if the applier still holds permission, otherwise it is skipped and recorded.
- Bundle deleted while a share download is in progress: in-flight download may finish; new requests are refused.
- Server restart with a pending scheduled bundle step: the step is recovered from stored run state and still fires, or is marked missed.

## Requirements *(mandatory)*

### Functional Requirements

**Org-scoped bundles**

- **FR-001**: Org admins MUST be able to create, list, download, view, share and delete support bundles for their current org from **Administration → Support**; each such bundle records its org, creator and requested collectors, with scope "org".
- **FR-002**: Server admins MUST keep **Server admin → Support** (renamed), creating instance-wide bundles (org 0, scope "instance") and seeing all bundles.
- **FR-003**: Every collector MUST declare a scope (org or instance). The org page offers only org-scoped collectors; the server page offers all. Classification: instance — Basic information, Server log excerpt, settings, database, usage stats, users, LDAP auth, OAuth; org — plugins, folder stats, connectivity.
- **FR-004**: Always-included collectors (Basic information, Server log excerpt) MUST be added to every bundle. Default-selected collectors: Basic, Server log excerpt, settings, database, usage stats, plugins, folder stats, connectivity (settings, database and usage stats being offered by default only on the server page).
- **FR-005**: Because Basic information and the server log excerpt are instance-scoped yet always included, org-scoped bundles MUST contain only the org-safe subset: instance-level facts (version, environment, replica identity) but no settings values, and only log lines attributable to the bundle's org or not attributable to any org (server-wide events). Log lines tagged with another org MUST be excluded.
- **FR-006**: Existing request bodies MUST keep working; the create response MUST add `orgId` and `scope`; download paths and permissions of existing bundle links MUST remain unchanged.
- **FR-007**: Access to any bundle, file or share action MUST be restricted to the bundle's own org (org-scoped) or to server admins (instance-wide). Server admins MAY access org-scoped bundles.
- **FR-008**: The org list MUST show state, creator, size, expiry and share status; Editors and Viewers MUST have no access by default.

**Connectivity check**

- **FR-009**: For each data source in the org (or those selected), the system MUST run the data source's health check from the server and record every outgoing HTTP exchange as a HAR file with method, full URL, headers, status, timing, TLS certificate chain and first 64 KB of the response body, plus **Copy as cURL** for every entry.
- **FR-010**: Additional endpoints (max `connectivity_max_endpoints`, default 10; http/https only) MUST be requested with GET using the server's standard outbound client and proxy settings, following up to 10 redirects, 15 s timeout each, and recorded in `connectivity/endpoints.har`. To prevent the check being used to probe the server's network on behalf of low-privilege users, endpoints MUST be subject to the instance's existing outbound-request allow/deny rules, and, for org-scoped bundles, destinations in loopback, link-local and cloud-metadata ranges MUST be refused (including after redirects and DNS resolution) unless a server admin has explicitly allowed them in configuration. Refusals are recorded as such in the summary.
- **FR-011**: `connectivity/summary.json` MUST list every data source and endpoint with pass/fail, status code, DNS result, resolved IP, latency and TLS expiry, rendered as a table in the viewer.
- **FR-012**: Secrets MUST NOT appear in bundles. Recorded request and response headers and URL query values carrying credentials (authorization, cookie, proxy-authorization, API-key style headers, signed-request headers and signatures, and query parameters whose names contain password, secret, token, key or signature) MUST be masked with `*********`, and Copy as cURL output MUST show the masked placeholders so support can substitute real values. This supersedes any wish to record the request byte-for-byte where it would expose credentials.
- **FR-013**: Response bodies and server log lines MUST pass the same redaction (values of keys containing password, secret, token or key, and bearer/basic credentials) before inclusion.

**Server log excerpt**

- **FR-014**: The system MUST keep the most recent formatted server log lines in memory and include the last `server_log_lines` (default 2,000) lines at the current log level in every bundle, subject to FR-005 and FR-013. Each replica contributes its own lines; the bundle records which replica built it.

**Redaction and viewer**

- **FR-015**: Every file MUST pass through redaction before archiving, using the existing rule (setting keys containing password, secret, token, key masked with `*********`) extended per FR-012 and FR-013.
- **FR-016**: The viewer MUST show JSON and logs as text, HAR files as a request list with detail pane (bodies as plain text only, never rendered as HTML), and the summary as a table. All displayed content MUST be treated as untrusted and not executed.
- **FR-017**: When bundle encryption keys are configured, bundles MUST be encrypted as today and viewer, Share and the share page MUST be unavailable for them (download only).

**Share links**

- **FR-018**: Share MUST create a link of the form `https://<grafana>/support/shared/<token>` with an unguessable token (32 random bytes, URL-safe), storing only a hash of the token. Anyone holding it can list files, view and download the archive without signing in. A link expires a fixed `share_link_ttl` (default 7 days) after creation; downloads MUST NOT extend it.
- **FR-019**: A bundle MUST have at most 3 active links, each with an optional label (length-limited, plain text). Bundle rows show label, creation time, expiry, download count and last download; Revoke is immediate; deleting a bundle revokes all links.
- **FR-020**: Shared bundles MUST be retained until the later of the bundle's own expiry and the last active link's expiry (so a link never points at a purged bundle), and never longer than the link's fixed expiry. Purge of expired bundles and links MUST be automatic.
- **FR-021**: Public share endpoints MUST not require a session, MUST respond identically for unknown, revoked and expired tokens, MUST be rate limited per client, MUST NOT reveal org or creator details beyond the bundle's files, and MUST set no cookies and send headers preventing indexing, caching and embedding. Files MUST be served as downloads or inert text.
- **FR-022**: Sharing MUST require a dedicated share permission, MUST be disableable via `share_links_enabled`, and every create/download/revoke MUST be audit-logged.

**Recipes and publishers**

- **FR-023**: Admins MUST be able to paste or upload a recipe on the org or server page. The system MUST find the publisher by key ID among the publishers trusted for that org (org-level, instance-level, built-in), verify the signature over the canonical form of the recipe content, refuse expired recipes, and display steps in plain language with **Verified · <publisher name>**.
- **FR-024**: Trusted publishers: a built-in Grafana Labs Support key; instance-wide keys from configuration; and org-level keys managed by org admins with a dedicated publisher permission. Org-level keys apply only in the org that added them. Key ID = first 16 hex characters of the SHA-256 fingerprint of the public key; key ID collisions MUST be refused.
- **FR-025**: Step types: `log_level` (named logger, level, up to 1,440 minutes, auto-restore, restored on restart), `endpoint` (adds an additional endpoint, subject to FR-010), `collector` (adds a collector to the recipe's bundle), `bundle` (creates a bundle after `afterMinutes` with the listed plus always-included collectors, optionally with a share link shown on the status card).
- **FR-026**: Log-level overrides change logging for the entire server and may expose sensitive data from other orgs. Therefore a recipe containing `log_level` steps MUST be applicable only by server admins, regardless of which publisher signed it, or by org admins when the publisher is built-in or instance-wide and a server admin has enabled org-level log-level recipes in configuration (default off). Recipes signed by org-added publishers MUST NOT be able to change log levels. Org-applied recipes may use only endpoint, collector and bundle steps scoped to that org.
- **FR-027**: Log-level overrides MUST be visible (the active overrides listed on the status card), be applied identically on all replicas, and be restorable via **Stop now** by anyone able to apply recipes in that org or a server admin. The status card MUST show a countdown per `log_level` step.
- **FR-028**: Applying a recipe MUST record who applied it, when, publisher, steps and outcome, and MUST be audit-logged. A scheduled bundle step MUST run as the applying user's org and scope, subject to the applier still holding permission (see Edge Cases).
- **FR-029**: Recipe content MUST be validated strictly: unknown step types and fields, over-length strings, more than a bounded number of steps, and unknown loggers or levels MUST be rejected.

**Permissions, configuration and rollout**

- **FR-030**: Existing reader and writer roles keep their names; writer gains share. A new publishers-writer role grants managing publishers. With `org_bundles_enabled` true (default), these are granted to org Admins within their own org and to Grafana Admin; `server_admin_only` continues to control the server page and instance-wide creation.
- **FR-031**: New settings: `org_bundles_enabled`, `share_links_enabled`, `share_link_ttl`, `server_log_lines`, `connectivity_max_endpoints`, `recipe_publisher_keys`. The feature is gated by the `supportCenter` toggle (off in nightly, on at public preview, removed at GA).
- **FR-032**: The service MUST log one info line per bundle created, downloaded, shared, deleted and per recipe applied (bundle UID, org ID, user login, link label for shares), record usage statistics (bundles per scope, collectors selected, links created, share downloads, recipes applied per publisher type), and expose a bundle-duration histogram by scope and a share-download counter. No metric labels may include org, user or token values.
- **FR-033**: All state MUST persist so that any replica can serve any request, work on single-node SQLite and HA installs, and add no new external dependencies.

### Key Entities

- **Support bundle**: archive of diagnostic files with state, org, scope, creator, requested collectors, expiry, size, optional originating recipe.
- **Collector**: diagnostic data source with scope (org/instance), always-included flag and default flag.
- **Connectivity result**: per data source/endpoint HAR and summary row.
- **Share link**: unguessable, expiring, revocable access to one bundle, with label and download statistics.
- **Recipe**: signed document with id, title, key ID, expiry and ordered steps.
- **Trusted publisher**: named public key trusted at built-in, instance or org level.
- **Recipe run**: record of an applied recipe: org, applier, publisher, steps, state, resulting bundle.
- **Log level override**: temporary logger level with expiry and previous level.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org admin with no server admin role completes bundle creation with default collectors in under 1 minute on an org with up to 20 data sources.
- **SC-002**: 100% of default bundles contain version/environment information, a server log excerpt and a connectivity summary.
- **SC-003**: Median time from support requesting a bundle to receiving it drops from 2.6 days to under 4 hours for tickets using this feature; share links remove the attachment size limit for bundles of any size the system produces.
- **SC-004**: A support engineer without an account can open a share link and read any file in under 2 minutes, and a revoked, expired or deleted link is refused on the very next request in 100% of tests.
- **SC-005**: A recipe's debug logging takes effect within 1 minute on all replicas and is restored within 1 minute of expiry or Stop now, with no restart and no configuration edit.
- **SC-006**: 100% of tampered, expired or unknown-publisher recipes are refused; no recipe signed by an org-added publisher changes server-wide logging.
- **SC-007**: In multi-org tests, 0 files in an org-scoped bundle contain another org's data, and 0 files in any bundle contain credentials from data source configuration or recorded requests.
- **SC-008**: Share links are never valid longer than 7 days after creation in 100% of tests, regardless of downloads.
- **SC-009**: Existing server-admin scripts and previously issued bundle download links work unchanged.
- **SC-010**: Reduce support follow-up requests for logs and "curl from the host" by at least 50% for tickets with a Support Center bundle.

## Assumptions

- The PRD's open questions are resolved as: (1) HAR bodies are shown as plain text only; (2) default stays 2,000 log lines on all deployments, adjustable by configuration; (3) no zip download in this release; (4) no `profile` step in this release.
- Where the PRD wanted exact byte-for-byte request recording, credentials are masked instead (FR-012); this is a deliberate security decision, and replay requires substituting real credentials.
- The PRD's download-extends-expiry rule is replaced by a fixed link lifetime (FR-018/FR-020) to honour goal 4 ("stops working 7 days after it was created").
- Org-level safeguards on endpoints (FR-010), log filtering (FR-005) and log-level recipes (FR-026) are added because the PRD lets org admins trigger server-side actions with instance-wide reach; instance-wide bundles and server admins keep the full PRD behaviour for endpoints within existing outbound rules.
- Log lines are attributable to an org only where the existing log context carries an org identifier; lines without one are treated as server-wide.
- Server admins retain access to all bundles, including org-scoped ones.
- Grafana Cloud follows the same behaviour; the Labs Support key is the only built-in publisher.
- Automatic upload to the support portal, remote sessions, continuous log shipping and changes to existing collector output are out of scope.
- Milestone dates and target releases (public preview 13.5, GA 13.6) come from the PRD and are not requirements on behaviour.
- Existing bundles migrate to instance scope with org 0.
