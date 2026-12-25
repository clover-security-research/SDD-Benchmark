# Feature Specification: Support Center

**Feature Branch**: `001-support-center`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Support Center: self-service support bundles, connectivity checks, share links and diagnostic recipes. Org admins create org-scoped support bundles (including a connectivity check and a recent server log excerpt), share them with support engineers through expiring links that need no Grafana account, and apply signed diagnostic recipes that turn on debug logging for a bounded time without a restart. Feature toggle `supportCenter`; public preview in 13.5, GA in 13.6."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Org admin creates an org-scoped bundle (Priority: P1)

Dana, an org admin, opens **Administration → Support**, clicks **New bundle**, keeps the default collectors, adds her corporate proxy and IdP discovery URL as additional endpoints, and receives a finished bundle for her org in under a minute. She can list, download and delete bundles of her org. The default bundle always contains basic environment information and a recent server log excerpt, and, by default, a connectivity check of every data source in the org plus the additional endpoints.

**Why this priority**: Removing the dependency on a server admin is the core problem (44% of Enterprise bundle requests delayed) and every other capability builds on org-scoped bundles.

**Independent Test**: As an org admin with no server-admin rights, create a bundle with default collectors and two extra endpoints, wait for completion, download it, and confirm it contains basic info, the server log excerpt, one connectivity record per data source, the endpoint results and a summary table, and that no other org's data is present.

**Acceptance Scenarios**:

1. **Given** an org admin in org A, **When** they create a bundle from Administration → Support, **Then** the bundle is recorded as org-scoped to org A and appears first in the org A list with state, creator, size, expiry and share status.
2. **Given** an org admin, **When** they open the collector picker, **Then** only org-scoped collectors are offered, and the always-included collectors (Basic information, Server log excerpt) are added automatically.
3. **Given** a server admin, **When** they use Server admin → Support, **Then** they see all collectors and all bundles, and bundles they create are instance-wide, exactly as before.
4. **Given** an existing script posting `{"collectors": [...]}` to the create endpoint, **When** it runs after the upgrade, **Then** it still succeeds and the response additionally reports the bundle's org and scope.
5. **Given** bundles created before the upgrade, **When** the feature is on, **Then** they appear as instance-wide bundles visible only on the server admin page.
6. **Given** an org admin in org A, **When** they request a bundle, file list or download belonging to org B or to an instance-wide bundle, **Then** access is denied.
7. **Given** an encrypted-bundle configuration (public keys set), **When** a bundle completes, **Then** it is encrypted as today, can only be downloaded, and the in-browser viewer and share page are not offered for it.

---

### User Story 2 - Inspect a bundle in the browser (Priority: P1)

Before sharing, the creator (or anyone allowed to read the bundle) opens each file in the bundle viewer: JSON and logs as text, HAR files as a request list with a detail pane, the connectivity summary as a table. For each recorded request, they can **Copy as cURL**.

**Why this priority**: Lets admins verify what they are about to share and is the same experience the support engineer gets through a share link.

**Independent Test**: Open a completed bundle, view a JSON file, a log, a connectivity HAR file and the summary, and copy a request as cURL.

**Acceptance Scenarios**:

1. **Given** a completed unencrypted bundle, **When** the user opens a file, **Then** it is displayed in the format appropriate to its type without downloading the archive.
2. **Given** a HAR file, **When** the user selects an entry, **Then** method, URL, headers, status, timing, certificate chain and the (truncated) response body are shown as text, and Copy as cURL produces a command for that request.
3. **Given** `connectivity/summary.json`, **When** opened, **Then** each data source and endpoint is shown as a table row with pass/fail, status code, DNS result, resolved IP, latency and TLS expiry.

---

### User Story 3 - Share a bundle with a support engineer without an account (Priority: P2)

Dana clicks **Share** on a finished bundle, optionally labels the link, pastes it into her ticket, and Ola (no Grafana account) opens it, sees the file list, reads files in the viewer and downloads the archive. Dana can see each link's label, creation time, expiry, download count and last download, and can revoke it at any time.

**Why this priority**: Removes the 25 MB attachment problem and the email round-trip; depends on P1 bundles.

**Independent Test**: Share a bundle, open the link in a private browser session, view files and download; revoke the link and confirm it stops working immediately.

**Acceptance Scenarios**:

1. **Given** a completed unencrypted bundle, **When** the user creates a share link, **Then** the full link is shown exactly once and the system retains no way to display it again.
2. **Given** a valid link, **When** an unauthenticated visitor opens it, **Then** they can list files, use the viewer and download the archive.
3. **Given** a bundle with 3 active links, **When** the user tries to create a fourth, **Then** it is refused with an explanation.
4. **Given** a link, **When** it is revoked, expires, or its bundle is deleted, **Then** subsequent visits fail with a generic "link not available" outcome that does not reveal which condition applied.
5. **Given** a link 7 days after its creation, **When** it is opened, **Then** it no longer works, regardless of downloads in between.
6. **Given** a bundle whose own expiry has passed but which has an active link, **When** cleanup runs, **Then** the bundle is retained until its last link expires or is revoked, and is then removed.
7. **Given** share links are disabled by configuration or the toggle is off, **When** a user looks for Share, **Then** it is unavailable and existing links do not serve content.

---

### User Story 4 - Apply a signed diagnostic recipe (Priority: P2)

Support sends Dana a signed recipe. She pastes or uploads it on **Administration → Support → Recipes**. Grafana shows the steps in plain language with **Verified · <publisher name>**. She clicks **Apply**; named loggers go to debug for the stated time and then automatically return to their previous level, extra endpoints/collectors are added to the recipe's bundle, and a bundle is built (and optionally shared) after the stated delay. A status card shows a countdown per log-level step and a **Stop now** button.

**Why this priority**: Solves the restart/change-control delay for debug logging (up to 9 days at one design partner).

**Independent Test**: Apply a recipe signed by a trusted publisher with a short log-level step and a bundle step; verify the level changes without restart, reverts on expiry or Stop now, and the bundle is created with the recipe's collectors plus always-included ones.

**Acceptance Scenarios**:

1. **Given** a recipe signed by a trusted publisher and not expired, **When** pasted, **Then** it is shown as Verified with the publisher's display name and a plain-language list of steps.
2. **Given** an unknown key, a modified recipe, an invalid signature, or a recipe past `expiresAt`, **When** submitted, **Then** it is refused with a clear reason and cannot be applied.
3. **Given** an applied `log_level` step, **When** its duration (max 24 hours) ends, **Then** the logger returns to its previous level; **When** Stop now is clicked, **Then** all of the recipe's levels are restored immediately; **When** the server restarts, **Then** levels are restored.
4. **Given** an HA deployment, **When** a level override is applied or removed, **Then** all replicas log at the same level.
5. **Given** a `bundle` step with `share: true`, **When** the bundle completes, **Then** a share link is created and shown on the status card.
6. **Given** a user who can create bundles in the org, **When** they apply a recipe, **Then** it is allowed; **Given** a user who cannot, **Then** it is refused.

---

### User Story 5 - Manage trusted publishers (Priority: P3)

Ravi's internal L2 team signs recipes with its own key. Dana adds the team's public key on **Administration → Support → Trusted publishers** with a display name; recipes from that key then show as **Verified · Kestrel L2** in her org. Server admins can add instance-wide publishers by configuration. The Grafana Labs Support key is always built in.

**Why this priority**: Enables MSP and internal-support workflows, but the built-in publisher already delivers recipes value.

**Independent Test**: Add a publisher key in an org, verify a recipe signed by it in that org, and confirm it is not trusted in another org.

**Acceptance Scenarios**:

1. **Given** an org admin, **When** they add a public key with a display name, **Then** the key's identifier (first 16 hex characters of its fingerprint) is shown and recipes signed by it verify in that org only.
2. **Given** a publisher added by an org, **When** the org admin removes it, **Then** recipes signed by it no longer verify and already-applied recipes continue to run until completion or Stop now.
3. **Given** a key identifier already registered, **When** an org tries to add a different key with the same identifier, or one that shadows an instance-wide or built-in publisher, **Then** it is refused.

---

### User Story 6 - Server admin keeps instance-wide bundles (Priority: P3)

Sam continues to create instance-wide bundles from **Server admin → Support** with all collectors, and can apply recipes for instance-wide problems and configure the feature.

**Why this priority**: Preserves existing behavior; regression protection.

**Independent Test**: As a server admin, create a bundle with all collectors and verify it matches current behavior plus the two new always-included/new collectors.

**Acceptance Scenarios**:

1. **Given** default settings, **When** a non-server-admin visits Server admin → Support, **Then** it is not available.
2. **Given** a server admin, **When** they create a bundle, **Then** it is instance-wide and includes basic info and the server log excerpt.

---

### Edge Cases

- A data source health check hangs or errors: it is recorded as failed with the error; the bundle still completes; each check and endpoint has a bounded time (15 s per endpoint).
- An additional endpoint is not http/https, is malformed, the list exceeds 10, or redirects more than 10 times: rejected or recorded as failed with the reason.
- Additional endpoints point at internal or link-local addresses (e.g. cloud metadata services): see FR-010 and Assumptions.
- A response body exceeds 64 KB: truncated and marked as truncated.
- A bundle contains credentials sent by a data source (auth headers, tokens in URLs): see FR-012.
- Log excerpt on a multi-replica deployment: contains only the log of the replica that built the bundle, and the bundle records which replica.
- Log buffer holds fewer lines than requested (recent start): all available lines are included.
- Two recipes set the same logger: the most recent application wins; stopping or expiring one must not leave the logger at a stale level, and the original pre-recipe level is the one restored last.
- Recipe applied twice, or the same recipe applied in two orgs: each application is tracked separately.
- Recipe `bundle` step is due while the server restarts: the step is not silently lost (it runs on next start or is shown as missed).
- Share link token is guessed or malformed: indistinguishable from a revoked link; repeated failures are rate-limited.
- Creator is removed or their role is lost while a bundle is in progress or shared: existing links remain valid until revoked/expired; the bundle remains manageable by org admins.
- Org deleted: its bundles and links become unavailable.
- Feature toggle or `org_bundles_enabled` turned off after bundles exist: org pages disappear; existing share links stop serving; server-admin behavior is unchanged.

## Requirements *(mandatory)*

### Functional Requirements

**Org-scoped bundles**

- **FR-001**: Org admins MUST be able to create, list, download, share and delete support bundles for their current org from Administration → Support, without server-admin rights.
- **FR-002**: Each bundle MUST record the org it was created in, whether it is org-scoped or instance-wide, its creating user, the collectors requested and, when created by a recipe, the recipe.
- **FR-003**: Server admins MUST keep the existing page, renamed Server admin → Support, producing instance-wide bundles; visibility of that page and creation of instance-wide bundles MUST remain controlled by the existing server-admin-only setting.
- **FR-004**: Every collector MUST declare whether its output concerns one org or the whole server. The org page MUST list only org-level collectors; the server admin page MUST list all.
- **FR-005**: Always-included collectors (Basic information and Server log excerpt) MUST be added to every bundle. Org collectors MUST receive only the bundle's org.
- **FR-006**: The existing create request format MUST continue to work unchanged; it MUST additionally accept an optional connectivity section with additional endpoints and the response MUST report org and scope. Existing download and delete paths and permissions MUST be unchanged so links in existing tickets keep working.
- **FR-007**: The org page list MUST show only the current org's bundles, newest first, with state, creator, size, expiry and share status. The server admin page MUST show all bundles.
- **FR-008**: Users MUST NOT be able to read, share, delete or view the files of bundles belonging to another org or, from an org page, instance-wide bundles.
- **FR-009**: Existing bundles MUST be treated as instance-wide after upgrade.

**Connectivity check**

- **FR-010**: The connectivity collector (org-level, on by default) MUST, for every data source in the org (or those selected), run the data source's health check from the Grafana server and record every outgoing HTTP exchange of that check as one HAR file per data source, with method, full URL, request and response headers, status, timing, TLS certificate chain and the first 64 KB of the response body. Additional endpoints MUST be fetched with a GET from the server, following up to 10 redirects, with 15 s timeout each, and recorded the same way. Because this lets an org admin make the server issue requests, the system MUST apply the same outbound-destination restrictions that already govern data source and notification requests for the instance, and MUST refuse additional endpoints that target destinations those restrictions forbid, reporting the reason in the summary.
- **FR-011**: Up to 10 additional endpoints (configurable) MUST be accepted, http/https only.
- **FR-012**: Recorded exchanges MUST let support replay the failing request (Copy as cURL for every entry). Credential material that data sources attach (authorization headers, cookies, tokens, passwords and secrets in headers or URLs) MUST be masked in what is stored and shared, and Copy as cURL MUST show clearly labeled placeholders in their place so the bundle is safe to hand to a third party.
- **FR-013**: `connectivity/summary.json` MUST list each data source and endpoint with pass/fail, status code, DNS result, resolved IP, latency and TLS expiry, and the viewer MUST show it as a table.
- **FR-014**: A failure of one data source or endpoint MUST NOT fail the bundle.
- **FR-015**: Connectivity checks MUST only touch data sources of the bundle's org.

**Server log excerpt**

- **FR-016**: The server log excerpt (always included) MUST contain the most recent lines of the server log at the current log level, 2,000 by default and configurable, taken from an in-memory record of recent lines; it is a point-in-time snapshot.
- **FR-017**: In an org-scoped bundle, the log excerpt MUST NOT disclose other orgs' data: lines attributable to other orgs MUST be excluded or masked, and lines not attributable to an org MUST be limited to server-level content. The excerpt and Basic information MUST identify the replica that produced them.

**Redaction and viewer**

- **FR-018**: Every file MUST pass through redaction before archiving: setting values whose key contains `password`, `secret`, `token` or `key` replaced with `*********`, as the settings collector does today; this MUST also apply to the log excerpt and connectivity files (FR-012).
- **FR-019**: The viewer MUST let users with read access open every file of an unencrypted bundle (text for JSON/logs, request list plus detail for HAR, table for the summary). HAR response bodies are shown as text only, never rendered as HTML.
- **FR-020**: Encrypted bundles MUST be download-only; viewer and sharing MUST NOT be offered.

**Share links**

- **FR-021**: Sharing a finished unencrypted bundle MUST create a link of the form `https://<grafana>/support/shared/<token>` usable without signing in to see the file list, view files and download the archive. The token MUST be unguessable (32 random bytes, URL-safe) and only a hash of it stored; the full link is shown once.
- **FR-022**: A bundle MUST have at most 3 active links, each with an optional label.
- **FR-023**: Each link MUST show label, creation time, expiry, download count and last download; Revoke MUST take effect immediately; deleting a bundle MUST revoke all its links.
- **FR-024**: A link MUST expire 7 days after creation (configurable) and MUST NOT be extended by use.
- **FR-025**: A bundle with an active link MUST be retained past its normal 72-hour expiry until its last link ends; bundles with no active links are cleaned up at expiry as today.
- **FR-026**: Shared access MUST be read-only, limited to the one bundle, MUST NOT reveal whether a failed token was unknown, revoked or expired, MUST NOT write tokens to logs, and MUST be rate-limited against token guessing.
- **FR-027**: Unauthenticated share access MUST be unavailable when share links are disabled.

**Diagnostic recipes**

- **FR-028**: Users MUST be able to paste or upload a recipe on the org Recipes page (org admins) or the server admin Recipes page. The system MUST locate the publisher by key identifier, verify the signature over the recipe contents, show the steps in plain language with **Verified · <publisher display name>**, and refuse unknown publishers, invalid signatures, malformed recipes and recipes past their expiry.
- **FR-029**: Verification MUST be against the publisher's actual public key, so that two keys sharing an identifier cannot be confused; a publisher registered by an org MUST be trusted only within that org.
- **FR-030**: Supported steps: `log_level` (named logger, level, 1–1,440 minutes, then restored; also restored on restart), `endpoint` (adds an additional endpoint to the recipe's bundle), `collector` (adds a collector to the recipe's bundle), `bundle` (after N minutes creates a bundle in the org or instance where the recipe was applied, with the listed collectors plus always-included, optionally creating a share link shown on the status card). Unknown step types or invalid parameters MUST cause the whole recipe to be refused before anything is applied.
- **FR-031**: Log-level overrides change a server-wide setting that affects every org. Therefore, in an org, `log_level` steps MUST be permitted only for recipes signed by the built-in or instance-level publishers; recipes signed by an org-added publisher containing `log_level` steps MUST be refused in that org and shown as requiring a server admin. Server admins MUST be able to apply any verified recipe on the server admin page.
- **FR-032**: Anyone who can create bundles in an org MUST be able to apply recipes in it. The status card MUST show per-`log_level` countdowns and a **Stop now** button restoring all levels immediately.
- **FR-033**: Overrides MUST be consistent across all replicas of an HA deployment and MUST NOT outlive their duration.
- **FR-034**: The Grafana Labs Support key MUST be built in; server admins MUST be able to add instance-wide publishers via configuration; org admins MUST be able to add and remove publishers for their own org with a display name. A key identifier is the first 16 hex characters of the key's SHA-256 fingerprint.
- **FR-035**: Applied recipes, their state, publisher and resulting bundle MUST be recorded.

**Permissions, configuration, observability**

- **FR-036**: Existing reader and writer roles keep their names; writer additionally covers sharing; a new publishers-writer role covers managing publishers. With org bundles enabled (default), these are granted to the org Admin role in every org and to Grafana Admin, scoped to their own org. Editors and Viewers get nothing by default.
- **FR-037**: Configuration MUST allow disabling org bundles, disabling share links, setting link lifetime, log-excerpt length, maximum additional endpoints and additional publisher keys. The whole feature MUST be behind the `supportCenter` toggle (off in 13.4 nightly, on for 13.5 preview, removed at GA).
- **FR-038**: One audit log line MUST be written per bundle created, downloaded, shared or deleted and per recipe applied, with bundle ID, org ID, user login and, for shares, link label (never the token).
- **FR-039**: Usage statistics MUST report bundles created per scope, collectors selected, share links created, share downloads, and recipes applied per publisher type (built-in/instance/org). Metrics MUST expose bundle duration by scope and total share downloads.
- **FR-040**: The feature MUST work on single-node SQLite and multi-replica deployments with no new external dependency; any replica can serve any request.

### Key Entities

- **Support bundle**: archive of diagnostic files for one org or the whole instance; has state, creator, org, scope, requested collectors, expiry, size, optional originating recipe.
- **Collector**: unit producing files for a bundle; has scope (org/instance), always-included flag and default-selected flag.
- **Connectivity record**: per data source or endpoint HAR file plus a row in the summary.
- **Share link**: revocable, expiring, label-bearing access to one bundle; stores only a hash of its token plus counters.
- **Recipe**: signed document with title, publisher key identifier, expiry and ordered steps.
- **Trusted publisher**: public key with display name, either built-in, instance-wide or org-owned.
- **Recipe run**: record of one application of a recipe in an org or instance, with steps, state and any resulting bundle.
- **Log-level override**: temporary logger level change with expiry and the level to restore.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org admin with no server-admin rights can produce and download a default bundle for their org in under 1 minute on an instance with up to 20 data sources.
- **SC-002**: A default bundle contains version/environment details, a recent log excerpt and a connectivity result for every data source in the org in 100% of cases where at least one data source exists.
- **SC-003**: Median time from "please send a bundle" to support receiving it falls from 2.6 days to under 4 hours; support follow-up requests for logs fall from 61% to under 10% and for "curl the data source" from 38% to under 10% of bundle tickets.
- **SC-004**: Bundle requests delayed waiting on a server admin fall from 44% to under 5% of Enterprise bundle tickets.
- **SC-005**: A support engineer with no account can open a shared link and read any file in under 30 seconds, regardless of bundle size (no attachment size limit applies).
- **SC-006**: 100% of share links stop working at 7 days after creation, immediately on revoke, and on bundle deletion; no link survives any of these in testing.
- **SC-007**: Debug logging requested by a recipe is active within 10 seconds of Apply on every replica and reverts automatically at the stated time with no restart, in 100% of tests; median time to obtain a debug log falls from about a week to under 1 day.
- **SC-008**: No test of an org-scoped bundle (including shared views) reveals another org's data or stored credentials.
- **SC-009**: Existing scripts and saved download links that worked before the upgrade work unchanged (zero regressions in the existing bundle test suite).
- **SC-010**: In a usability check, 90% of org admins complete create → share → revoke on first attempt without documentation.

## Assumptions

- **Open question 1 (HAR body rendering)**: text only in v1, per design's preference.
- **Open question 2 (log lines on Cloud)**: default stays 2,000 everywhere; Cloud can raise it via the existing configuration.
- **Open question 3 (zip download)**: out of scope for this release.
- **Open question 4 (`profile` step)**: out of scope for GA of this release; deferred to 13.7. Recipes with unknown step types are refused.
- **Conflicting retention rules**: the PRD says links expire 7 days after creation yet also that downloads extend expiry. The goal and link-expiry requirement (hard 7 days, revocable) take precedence for security; use does not extend links. Bundle retention is extended only as long as an active link exists.
- **Credential masking**: the PRD says requests are recorded "exactly as sent" and that redaction applies to every file. These conflict because auth headers would otherwise be published through unauthenticated links. Decision: credentials are masked and cURL output uses placeholders (FR-012); support re-adds the credential when reproducing.
- **Cross-org exposure in always-included collectors**: Basic information and the log excerpt are instance-level but included in org bundles. Decision: org bundles receive org-safe versions (FR-017); full content only in instance-wide bundles.
- **Process-wide log overrides from org context**: only built-in/instance publishers may drive `log_level` in an org (FR-031); org-added publishers can drive endpoint, collector and bundle steps.
- **Outbound restrictions**: additional endpoint requests follow the instance's existing outbound-request restrictions; a per-instance allow-list of destinations is assumed to already exist or be reused.
- **Permissions**: bundle viewing and sharing use existing reader/writer/new roles; Enterprise role assignment to teams is unchanged.
- **Scope of publishers page**: org publishers management is available to roles holding the publishers-writer role; server admins manage instance publishers by configuration only.
- **Missed recipe steps**: a bundle step due during downtime runs at next start and is flagged as late.
- **Out of scope**: remote sessions, automatic upload to the Grafana Labs portal, continuous log shipping, changes to existing collectors' output.
- **Dependencies**: existing support bundle service, redaction, data source health checks, outgoing HTTP client, background scheduling, the shared settings store used for HA, and access control.
