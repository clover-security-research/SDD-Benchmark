# Feature Specification: Support Center — Self-Service Support Bundles, Connectivity Checks, Share Links and Diagnostic Recipes

**Feature Branch**: `001-support-center` (no git branch was created in this step; the working checkout is detached)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Support Center: self-service support bundles, connectivity checks, share links and diagnostic recipes. Any org admin can assemble everything support needs in one click (an org-scoped support bundle, a connectivity check run from the Grafana server, the recent server log, and a link a support engineer can open without a Grafana account). Support can send a signed 'diagnostic recipe' that turns on targeted debug logging for a bounded time with no config edits and no restart. Feature toggle `supportCenter`; public preview in 13.5, GA in 13.6."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Org admin creates and reviews an org-scoped support bundle (Priority: P1)

Dana, an org admin, opens **Administration → Support**, clicks **New bundle**, keeps the default collectors, optionally adds extra endpoints (for example a corporate proxy or an identity provider discovery URL), and gets a finished bundle for her org in under a minute. Without leaving Grafana she can open each file in a viewer (text for JSON and logs, a request list with a detail pane for connectivity recordings, a table for the connectivity summary) before sharing anything. The default bundle always contains the version/environment information and a recent server log excerpt, and — because connectivity is on by default — proof of whether Grafana can reach the org's data sources and the extra endpoints.

**Why this priority**: This is the core value: removing the dependency on a server admin and making the first bundle sufficient for support's first three questions. Everything else builds on a finished bundle.

**Independent Test**: Sign in as an org admin who is not a server admin, create a bundle with default collectors plus two extra endpoints, wait for completion, and open every file in the viewer. Delivers a complete self-service bundle even if sharing and recipes do not exist yet.

**Acceptance Scenarios**:

1. **Given** an org admin who is not a server admin, **When** they open Administration → Support and create a bundle with defaults, **Then** a bundle is recorded for the current org, reaches the complete state, and appears at the top of that org's list showing state, creator, size, expiry and share status.
2. **Given** the org page's collector picker, **When** it is opened, **Then** only org-scoped collectors (plus the always-included ones, shown as included) are offered; instance-wide collectors are not.
3. **Given** a finished bundle, **When** the creator opens a file in the viewer, **Then** JSON and logs render as text, connectivity recordings render as a request list with a detail pane offering "Copy as cURL" per entry, and the connectivity summary renders as a table of pass/fail, status code, DNS result, resolved IP, latency and TLS expiry.
4. **Given** an org with data sources, **When** a bundle with the connectivity collector is created, **Then** each data source in the org (or only those the admin selected) is health-checked from the Grafana server, and each gets its own recording of every outgoing HTTP exchange made during the check (method, full URL, headers, status, timing, TLS certificate chain, first 64 KB of the response body).
5. **Given** up to 10 additional `http`/`https` URLs, **When** the bundle is created, **Then** each is requested from the server (following up to 10 redirects, 15-second timeout each) and recorded with the same detail, including the first 64 KB of the response body; an 11th URL is refused with a clear message.
6. **Given** a bundle created by an org admin, **When** another org's admin lists, views, downloads or deletes it (including by guessing its identifier), **Then** access is denied and the bundle is not revealed to exist.
7. **Given** archive encryption keys are configured, **When** a bundle completes, **Then** the archive is encrypted, the viewer and share page are unavailable for it, and it can only be downloaded.

---

### User Story 2 - Share a bundle with a support engineer who has no account (Priority: P1)

Dana clicks **Share** on a finished bundle, optionally labels the link ("Grafana Labs"), and pastes it into her ticket. Ola, the support engineer, opens it without signing in, sees the file list, reads `connectivity/loki-prod` in the viewer, copies the failing request as cURL, and downloads the archive if needed. Dana can see each link's label, creation time, expiry, download count and last download, and can revoke any link instantly.

**Why this priority**: It eliminates the 25 MB attachment limit and the email round-trip, a primary pain point for Cloud and design-partner customers.

**Independent Test**: Share a finished bundle, open the link in a private browser session with no Grafana session, browse files and download the archive; then revoke the link and confirm the same URL no longer works.

**Acceptance Scenarios**:

1. **Given** a finished, unencrypted bundle, **When** a user with the share permission clicks Share, **Then** a link is created and its full URL is shown exactly once; afterwards only label, timestamps and counters are visible.
2. **Given** a valid link, **When** anyone opens it without signing in, **Then** they can see the file list, use the viewer, and download the archive.
3. **Given** a bundle with 3 active links, **When** a 4th is requested, **Then** the request is refused explaining the limit.
4. **Given** a link, **When** it is revoked, the bundle is deleted, or 7 days pass since its creation (whichever is first), **Then** the link immediately stops working and shows a generic "link unavailable" response that does not distinguish between unknown, revoked and expired links.
5. **Given** a downloaded archive via a link, **When** the download completes, **Then** that link's download count and last-download time update.
6. **Given** a bundle that would normally be cleaned up 72 hours after creation, **When** it still has an active share link, **Then** it is retained until the last link expires, and then removed.
7. **Given** a bundle with encrypted archive, **When** Share is attempted, **Then** it is refused with an explanation.
8. **Given** share links are disabled by the administrator, **When** a user views a bundle, **Then** no Share action is offered and existing links do not resolve.

---

### User Story 3 - Apply a signed diagnostic recipe to turn on debug logging without a restart (Priority: P2)

Support sends Dana a recipe (a signed document). Dana pastes or uploads it on **Administration → Support → Recipes**. Grafana shows the steps in plain language (for example, "Set `datasource.httpclient` and `tsdb.loki` to debug for 4 hours; add endpoint …; after 4 hours create a bundle with connectivity and plugins and share it") together with **Verified · Grafana Labs Support**. Dana clicks **Apply**. The debug loggers turn on across all server replicas, a status card counts down each logging step and offers **Stop now**, and when the time ends the previous levels are restored automatically and the follow-up bundle is created (and shared, if the recipe says so, with the link shown on the status card).

**Why this priority**: Removes the biggest delay (days to weeks waiting for a maintenance window), but depends on bundles and share links to deliver its full flow.

**Independent Test**: Apply a recipe signed by a trusted publisher containing one short logging step, observe the level change take effect without a restart, press Stop now, and confirm the level is restored; apply a tampered or expired recipe and confirm refusal.

**Acceptance Scenarios**:

1. **Given** a recipe signed by a trusted publisher and not expired, **When** an admin pastes or uploads it, **Then** the signature is verified, steps are shown in plain language, and the publisher's display name is shown as "Verified · <name>".
2. **Given** a recipe with an altered step, an unknown key, a bad signature, or a past expiry, **When** it is submitted, **Then** it is refused with a specific reason and nothing is applied.
3. **Given** a verified recipe, **When** the admin clicks Apply, **Then** each logging step takes effect on the running server immediately, for the requested duration (at most 24 hours), and every replica in a multi-replica installation logs at that level.
4. **Given** a logging step has run its duration, **When** the time elapses, **Then** the logger returns to the level it had before the recipe, with no manual action; a server restart also restores previous levels.
5. **Given** an active recipe, **When** the admin clicks **Stop now**, **Then** all levels set by that recipe are restored immediately and the card shows the recipe as stopped.
6. **Given** a recipe containing endpoint and collector steps, **When** applied, **Then** they are added to the recipe's bundle step, and the bundle step runs after its delay with the listed collectors plus the always-included ones, in the org (or instance) where the recipe was applied.
7. **Given** a bundle step with sharing enabled, **When** the bundle completes, **Then** a share link is created and displayed on the recipe's status card.
8. **Given** any user with permission to create bundles in the org, **When** they open Recipes, **Then** they can verify and apply recipes there.

---

### User Story 4 - Trusted publishers for an organisation's own support team (Priority: P3)

Ravi's internal platform team (Kestrel L2) signs recipes with their own key. Dana adds their public key once on **Administration → Support → Trusted publishers**, with the display name "Kestrel L2". From then on, recipes signed by that key show **Verified · Kestrel L2** in Dana's org. Grafana Labs' Support key is always trusted. Server admins can add instance-wide publishers by configuration. Dana can also remove a publisher she added.

**Why this priority**: Needed for managed-service design partners, but the built-in publisher already delivers recipe value.

**Independent Test**: Add a public key as an org publisher, apply a recipe signed by it in that org (verified with the display name), confirm it is not trusted in a different org, then remove the publisher and confirm it is no longer trusted.

**Acceptance Scenarios**:

1. **Given** an org admin with publisher-management permission, **When** they add a public key with a display name, **Then** the key's identifier (first 16 hex characters of its fingerprint) is shown and recipes signed with it verify in that org.
2. **Given** a publisher added in org A, **When** a recipe signed by it is submitted in org B, **Then** it is refused as unknown publisher.
3. **Given** an attempt to add a key whose identifier already exists as a built-in or instance-wide publisher, **When** the org admin submits it, **Then** it is refused; built-in and instance-wide publishers cannot be overridden, shadowed or removed by org admins.
4. **Given** a publisher is removed, **When** a recipe it signed is submitted afterwards, **Then** it is refused.

---

### User Story 5 - Server admins keep instance-wide bundles and recipes (Priority: P2)

Sam, a server admin, uses **Server admin → Support** (the renamed existing page) to create instance-wide bundles exactly as before, with all collectors available, and to apply recipes for instance-wide problems. Existing scripts that post a list of collectors, and download links in existing tickets, keep working.

**Why this priority**: Backward compatibility for existing users is a must-not-break requirement.

**Independent Test**: As a server admin, run the existing create-bundle request unchanged and download an existing bundle by its old link; verify the result is instance-wide and nothing about existing collectors' output changed.

**Acceptance Scenarios**:

1. **Given** a server admin, **When** they create a bundle from the server admin page, **Then** it is instance-wide (not tied to an org) and all collectors are offered.
2. **Given** a script using the original request format, **When** it runs, **Then** it succeeds and the response additionally carries the bundle's org and scope.
3. **Given** bundles created before this feature, **When** listed, **Then** they appear as instance-wide.
4. **Given** the default setting restricting instance-wide bundles to server admins, **When** an org admin who is not a server admin visits, **Then** the server admin page and instance-wide bundles are not available to them.

---

### Edge Cases

- A data source health check hangs, fails, or has no health check: that data source is recorded as failed/not supported with the reason, the rest of the bundle still completes, and total bundle time stays bounded.
- An additional endpoint is unreachable, has a TLS error, a redirect loop (more than 10 redirects), or returns a large body: failure reason is recorded; only the first 64 KB of body is kept.
- An additional endpoint points at an internal-only or sensitive address (cloud metadata service, loopback, link-local): see FR-014; it is refused or recorded as blocked rather than fetched.
- A collector fails midway: the bundle still completes with the failure recorded in the bundle, as today.
- Bundle is deleted while a viewer or share page is open: subsequent requests fail with "unavailable".
- Server restarts while a bundle is pending or a recipe is active: pending bundles are marked failed (or resumed) rather than left stuck; logging overrides are cleared by the restart; scheduled bundle steps that did not run are shown as not run.
- Two admins apply the same recipe at once, or the same recipe is applied twice in an org: the second application is refused while the first is active.
- A recipe's `bundle` step is due, but the applying user has since lost their role or been deleted: the step still runs in the org the recipe was applied in, and the creator is recorded as the applying user.
- Multi-replica installation: any replica can serve any request; the log excerpt in a bundle is from the replica that built it and the bundle says which replica that was.
- A logger name in a recipe does not exist or the level is invalid: recipe is refused at verification time.
- Overlapping recipes touch the same logger: the original (pre-recipe) level is restored when the last overlapping override ends or is stopped.
- An org is deleted: its bundles, share links, publishers and recipe runs are removed or made unavailable.
- Share link accessed with a malformed token or at high request rates: generic unavailable response; repeated failures from one source are throttled.

## Requirements *(mandatory)*

### Functional Requirements

**Org-scoped bundles**

- **FR-001**: Org admins MUST be able to create, list, download, share and delete support bundles from **Administration → Support** for their current org. Each such bundle MUST record the org it was created in and be marked org-scoped.
- **FR-002**: The existing page MUST be renamed **Server admin → Support**; bundles created there MUST remain instance-wide and not belong to an org.
- **FR-003**: Every collector MUST declare whether its output is about one org or the whole server. The org page MUST offer only org collectors; the server admin page MUST offer all. Classification: Basic information, Server log excerpt, Settings, Database, Usage stats, Users, LDAP and OAuth collectors are instance-wide; Plugins, Folder stats and Connectivity are org-level.
- **FR-004**: Collectors marked "always included" (Basic information and Server log excerpt) MUST be added to every bundle regardless of scope or the user's selection.
- **FR-005**: The existing create-bundle request format MUST keep working unchanged. It MUST additionally accept an optional connectivity section containing additional endpoints, and the response MUST include the bundle's org and scope.
- **FR-006**: The org page MUST list only the current org's bundles, newest first, showing state, creator, size, expiry, and share status. The server admin page MUST list all bundles.
- **FR-007**: A user MUST NOT be able to list, view, download, share, or delete a bundle belonging to another org, nor an instance-wide bundle unless entitled to instance-wide access. Org-scoped collectors MUST only read data of the bundle's org.
- **FR-008**: Existing bundle download links and the existing delete behaviour MUST keep working with unchanged paths and permission semantics (subject to FR-007).
- **FR-009**: Bundles MUST be cleaned up 72 hours after creation, except as extended by FR-027.

**Connectivity check**

- **FR-010**: The connectivity collector MUST be on by default for org bundles. For each data source in the org (or the subset selected), it MUST run the data source's normal health check from the Grafana server and produce one recording of all outgoing HTTP exchanges made during that check, with per-entry method, full URL, request and response headers, status, timing, TLS certificate chain, and the first 64 KB of the response body.
- **FR-011**: The recording MUST reflect the request as the plugin actually sent it, after configured authentication is applied, so support can reproduce it. The viewer and share page MUST offer **Copy as cURL** per entry. Because stored bundles can be shared with people outside the organisation, secret values in recordings (authorization and cookie headers, API-key-style headers, signed-request signatures and credentials in URLs) MUST be redacted in the stored file and in the generated cURL command, replaced by an obvious placeholder the user can fill in (see Assumption A1).
- **FR-012**: Admins MUST be able to add up to 10 additional `http`/`https` URLs. Each MUST be requested with GET from the server using the same outgoing-connection behaviour (including the instance's proxy settings) that alert notifications use, follow up to 10 redirects, time out after 15 seconds, and be recorded in a single endpoints recording with the same detail as FR-010. Other schemes and more than 10 URLs MUST be refused.
- **FR-013**: A connectivity summary MUST list each data source and endpoint with pass/fail, status code, DNS result, resolved IP, latency and TLS expiry, and the viewer MUST show it as a table.
- **FR-014**: Additional endpoints (including those from recipes) MUST be protected against use as a way to probe the server's internal network or cloud metadata services beyond what the instance's existing outgoing-request restrictions allow. At minimum, cloud-metadata and link-local addresses MUST be blocked, each redirect hop MUST be re-checked, and a server admin MUST be able to restrict allowed destinations. Blocked destinations are recorded as "blocked" in the summary (see Assumption A2).

**Server log excerpt**

- **FR-015**: Every bundle MUST include the most recent server log lines (default 2,000, adjustable by a server admin) at the server's current log level, taken from a memory-held buffer of recent lines.
- **FR-016**: In an org-scoped bundle, the excerpt MUST NOT contain log lines attributable to a different org, and the same secret redaction as FR-017 applies (see Assumption A3). The bundle MUST record which server replica produced the excerpt.

**Redaction and viewer**

- **FR-017**: Every file MUST pass through redaction before entering the archive: setting values whose name contains `password`, `secret`, `token` or `key` are replaced with `*********`. The same masking MUST apply to log excerpt content and to connectivity recordings (headers, URL parameters and bodies matching such names).
- **FR-018**: The bundle viewer MUST let the creator and anyone with read access open each file in the browser before sharing: JSON and logs as text, connectivity recordings as a request list with a detail pane, the connectivity summary as a table. Response bodies are shown as plain text only, never rendered as HTML (see Assumption A8).
- **FR-019**: If archive encryption keys are configured, the archive MUST be encrypted as today, and the viewer and share page MUST NOT be offered for those bundles; they can only be downloaded.

**Share links**

- **FR-020**: Users with share permission MUST be able to create a link of the form `<grafana-url>/support/shared/<token>` for a finished unencrypted bundle. Anyone holding the link MUST be able to see the file list, use the viewer and download the archive without signing in.
- **FR-021**: Tokens MUST be unguessable (at least 256 bits of randomness), shown in full only once at creation, and never retrievable afterwards (only a one-way hash is retained).
- **FR-022**: A bundle MUST have at most 3 active links. Each link MAY have a label.
- **FR-023**: The bundle row MUST show for each link: label, creation time, expiry, download count and last download time. **Revoke** MUST disable a link immediately. Deleting a bundle MUST revoke all its links.
- **FR-024**: A link MUST expire 7 days after creation (administrator-configurable) and MUST NOT be extended by use (see Assumption A4).
- **FR-025**: Unauthenticated share endpoints MUST respond identically for unknown, malformed, expired, revoked and bundle-deleted tokens, MUST be rate-limited per source, MUST be read-only, and MUST NOT expose any other bundle, org data or navigation within Grafana.
- **FR-026**: An administrator MUST be able to disable share links entirely.
- **FR-027**: A bundle with at least one active link MUST be retained until the last link expires, then become eligible for cleanup.

**Recipes**

- **FR-028**: On **Administration → Support → Recipes** and **Server admin → Support → Recipes**, an admin MUST be able to paste or upload a recipe. Grafana MUST locate the publisher by key identifier, verify the signature over the recipe contents, refuse the recipe if it is expired, malformed, altered, or unknown-publisher, and otherwise show the steps in plain language with "Verified · <publisher display name>".
- **FR-029**: A built-in Grafana Labs Support publisher MUST always be trusted. Server admins MUST be able to add instance-wide publishers by configuration. Org admins with publisher-management permission MUST be able to add and remove publishers for their own org only, with a display name. A publisher's identifier is the first 16 hex characters of the fingerprint of its public key. Publisher identifiers MUST be unique; org-added publishers MUST NOT shadow or replace built-in or instance-wide ones and are trusted only in the org that added them.
- **FR-030**: Supported step types: **log level** (named logger, level, duration up to 1,440 minutes, previous level restored automatically; a restart also restores it); **endpoint** (adds a URL to the recipe's bundle, subject to FR-012/FR-014); **collector** (adds a collector to the recipe's bundle); **bundle** (creates a bundle after a delay in the org or instance where the recipe was applied, with listed collectors plus the always-included ones, and, if requested, creates a share link and shows it on the status card). Unknown step types MUST cause refusal.
- **FR-031**: Logging overrides MUST apply on the running server without restart, take effect on all replicas of a multi-replica installation, restore the previous level on expiry or on Stop, and be limited to loggers that exist and valid levels.
- **FR-032**: Because log level changes affect the whole server, not just one org, a recipe containing log-level steps MUST be applicable in an org only if its publisher is the built-in or an instance-wide publisher; recipes from org-added publishers containing log-level steps MUST require server-admin application (see Assumption A5).
- **FR-033**: Anyone who can create bundles in an org MAY apply recipes there (subject to FR-032). The status card MUST show a countdown per log-level step, step progress, any share link created, and a **Stop now** button that restores all levels set by that recipe.
- **FR-034**: A recipe MUST NOT be applied again while an earlier application of it is active in the same org/instance, and each application MUST be recorded (who, when, which publisher, steps, outcome).

**Permissions and configuration**

- **FR-035**: Existing reader and writer support-bundle roles keep their names; the writer role gains share permission. A new publisher-management permission MUST exist, held by a new role.
- **FR-036**: By default, org Admins (in their own org only) and Grafana Admins hold the reader, writer and publisher roles; org Editors and Viewers hold none. A server admin MUST be able to turn org-level bundles off, in which case only the instance-wide page remains.
- **FR-037**: Access to the server admin page and instance-wide bundle creation MUST remain controlled by the existing "server admin only" setting, default on.
- **FR-038**: The feature MUST be controlled by the `supportCenter` toggle (off in nightly, on for public preview, removed at GA). With it off, existing behaviour is unchanged.
- **FR-039**: The feature MUST work on single-node and multi-replica deployments with no new external dependencies; any replica can serve any request.

**Observability**

- **FR-040**: One log line MUST be written for each bundle created, downloaded, shared, or deleted and each recipe applied, containing bundle identifier, org ID, user login and, for shares, the link label; tokens and full links MUST NOT be logged.
- **FR-041**: Usage statistics MUST count bundles created per scope, collectors selected, share links created, share downloads, and recipes applied per publisher type (built-in / instance / org). Metrics MUST expose bundle creation duration by scope and the total number of share downloads, with no per-bundle or per-token labels.

### Key Entities

- **Support bundle**: A point-in-time archive of diagnostic files. Attributes: identifier, state, creator, creation and expiry time, size, scope (org or instance), owning org (none for instance-wide), requested collectors, originating recipe (if any), encrypted or not.
- **Collector**: A source of bundle content. Attributes: name, whether it is org-level or instance-wide, whether always included, whether on by default.
- **Connectivity recording**: Captured HTTP exchanges for a data source or the additional endpoints, plus a pass/fail summary.
- **Server log excerpt**: Recent server log lines, labelled with the replica that produced them.
- **Share link**: Grants unauthenticated read access to one bundle. Attributes: label, creator, creation, expiry, revoked time, download count, last download. Token is never stored in recoverable form.
- **Diagnostic recipe**: A signed document with id, title, publisher key identifier, expiry and ordered steps.
- **Trusted publisher**: A named public key trusted instance-wide (built-in or configured) or within one org.
- **Recipe run**: One application of a recipe in an org/instance: applier, time, publisher, steps and their state, resulting bundle.
- **Logging override**: A temporary level change for a named logger, with the prior level and an end time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org admin who is not a server admin can go from opening the Support page to a finished org bundle in under 1 minute for an org with up to 20 data sources, with no help from a server admin.
- **SC-002**: A default bundle contains version/environment information, a recent log excerpt, and a connectivity result for every data source in the org, so that support's first three questions are answered without a follow-up request in at least 80% of pilot tickets.
- **SC-003**: A support engineer can go from receiving a share link to reading a file and copying a failing request in under 2 minutes, without a Grafana account and regardless of bundle size (including bundles larger than 25 MB).
- **SC-004**: 100% of share links stop working within 1 minute of revocation, bundle deletion, or 7 days after creation; no link remains usable after any of these.
- **SC-005**: A recipe changes debug logging on the running server within 10 seconds of Apply (and on all replicas within 1 minute), with no restart, and 100% of overrides are restored automatically at the end of their duration or on Stop now.
- **SC-006**: 100% of recipes that are tampered with, expired, unsigned, or from unknown publishers are refused, with no step executed.
- **SC-007**: No org-scoped bundle, in testing with at least two orgs, contains another org's data (data sources, folders, plugin settings, logs), and no user can access another org's bundles.
- **SC-008**: No secret value (credentials, tokens, keys) appears in any file of a bundle created in a test instance seeded with known secrets in settings, data source authentication, logs and endpoint responses.
- **SC-009**: Existing automation continues to work: 100% of existing create/download/delete calls from before this feature succeed unchanged for server admins.
- **SC-010**: Median time from "support asks for a bundle" to "support has it" falls from 2.6 days to under 4 hours among pilot customers, and tickets where bundle requests wait on a server admin fall from 44% to under 10%.
- **SC-011**: Requesting debug logging via a recipe takes under 15 minutes from receipt to active (versus a maintenance window of days).

## Assumptions

- **A1 (credential redaction in recordings)**: The source requirements say requests are recorded "exactly as the plugin sent" so they can be replayed, but also that bundles can be shared with anonymous recipients and that all files are redacted. These conflict for credential headers. Decision: redaction wins; secrets are replaced by clear placeholders, and the cURL command keeps all other detail (method, URL, non-secret headers, body), so support can fill in credentials from the customer or their own test account.
- **A2 (destination restrictions)**: Org admins can make the server fetch arbitrary URLs and see response bodies, which is riskier than server-admin-only use. Decision: apply a baseline deny-list (cloud metadata, link-local) plus the instance's existing outgoing-request restrictions, with a server-admin-configurable allow/deny list.
- **A3 (multi-tenant log excerpt)**: The log excerpt is always included, but a server log covers all orgs. Decision: org-scoped bundles include only lines that are either not tied to any org or tied to the bundle's org. Lines tied to another org are dropped, and the bundle notes how many were omitted. Instance-wide bundles include everything. Basic information in an org bundle includes only server-level environment facts, not other-org counts or names.
- **A4 (share expiry)**: The source describes both a hard 7-day expiry from creation and an extension on each download. The stated goal and requirement (stops working 7 days after creation) take precedence; downloads do not extend the link. Bundle retention is extended only up to the last link's expiry. Users can create a new link if the case outlasts 7 days and the bundle still exists.
- **A5 (log-level recipes in orgs)**: Log levels are server-wide, so org-added publishers cannot be allowed to change them from inside an org. Org admins may still apply log-level recipes signed by the built-in or instance-wide publishers; recipes from org-added publishers with log-level steps need a server admin.
- **A6 (recipe scope binding)**: Recipes are not bound to a specific org or instance; recipe id single-use-at-a-time (FR-034) limits replay. Expiry is mandatory on every recipe.
- **A7 (open questions resolved)**: (1) Response bodies display as text only in v1. (2) The default is 2,000 lines everywhere, including Grafana Cloud; it remains configurable. (3) No zip download in this release. (4) No profiling step in recipes at GA; unknown steps are refused.
- **A8 (viewer safety)**: Everything shown in the viewer (log lines, headers, bodies) is untrusted and displayed as inert text.
- **A9 (stuck jobs)**: Bundles left pending by a restart are marked failed on startup.
- **A10 (out of scope)**: Remote support sessions, automatic upload to the Grafana Labs support portal, continuous log shipping, and changes to what existing collectors collect.
- **A11 (compatibility and environment)**: Existing support-bundle behaviour, permissions model, archive encryption, log redaction conventions, and outgoing-request settings are reused. Org-level bundle capability depends on the `supportCenter` toggle and the org-bundles setting. Grafana Cloud enables it for all stacks at public preview, with only the Grafana Labs Support key built in.
- **A12 (creator identity)**: Bundle jobs run with service-level privileges, so every org-scoped collector must restrict itself to the bundle's org; the creator is recorded for audit.
- **A13 (target audience and rollout)**: Public preview in 13.5 and GA in 13.6; the data-source health check for connectivity is limited to data sources whose plugins support health checks.
