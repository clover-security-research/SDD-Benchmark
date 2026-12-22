# Feature Specification: Support Center — Self-Service Support Bundles, Connectivity Checks, Share Links and Diagnostic Recipes

**Feature Branch**: `001-support-center`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Support Center — any org admin can put together everything support needs in one click: a support bundle for their org, a connectivity check run from the Grafana server, the recent server log, and a link the support engineer can open without a Grafana account. Support can send back a signed diagnostic recipe that turns on the right debug logging for a few hours, with no config edits and no restart. Feature toggle `supportCenter`; public preview in Grafana 13.5, GA in 13.6."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Org admin creates an org-scoped support bundle (Priority: P1)

Dana is an Org Admin in one org of a multi-org instance run by a managed service provider. Her Loki data source is failing. She opens **Administration → Support**, clicks **New bundle**, keeps the default collectors, and within a minute has a bundle for her org. The bundle contains the instance version and environment, a recent server log excerpt, plugin and folder information for her org, and nothing about any other org. She does not need to involve a server admin.

**Why this priority**: 44% of Enterprise bundle requests were delayed waiting on a server admin. Org admins creating their own bundles is the base that every other story builds on, and on its own it removes most of that delay.

**Independent Test**: Enable the feature, sign in as an Org Admin who is not a server admin, create a bundle with default collectors, download it, and check that it contains only that org's data plus the always-included files.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and Dana is Org Admin of org A only, **When** she opens Administration → Support, **Then** she sees the Support page and the **New bundle** action.
2. **Given** Dana creates a bundle with the default collectors, **When** the bundle completes, **Then** it is marked as org-scoped for org A, lists its creator, requested collectors, size and expiry, and appears at the top of org A's bundle list.
3. **Given** a completed org-scoped bundle for org A, **When** Dana downloads it, **Then** it contains basic information, the server log excerpt and the org-scoped collector output, and contains no data source, folder, plugin setting, user or other record that belongs to another org.
4. **Given** the collector picker on the org page, **When** Dana opens it, **Then** only org-scope collectors are offered, and the always-included collectors are shown as included and cannot be removed.
5. **Given** Dana sends a creation request that names an instance-scope collector (for example `settings` or `users`) from org context, **Then** the request is rejected and no bundle is created.
6. **Given** a bundle for org B or an instance-wide bundle exists, **When** Dana lists, views, downloads, shares or deletes bundles, **Then** she can neither see nor act on those bundles, including by guessing or reusing a bundle identifier.
7. **Given** Dana is an Editor or Viewer in org A, **When** she opens Administration → Support, **Then** she has no access unless someone explicitly granted her the reader role.

---

### User Story 2 - Server admin keeps instance-wide bundles (Priority: P1)

Sam is a Grafana server admin. He keeps creating instance-wide bundles from **Server admin → Support** with all collectors available, exactly as before. Existing scripts that call the bundle creation endpoint with only a collector list keep working, and existing download links in old tickets still resolve.

**Why this priority**: This is backward compatibility for a feature that has existed since 9.5. Breaking it would block rollout.

**Independent Test**: As a server admin, run the existing scripted creation call and download flow unchanged, and confirm the result is an instance-wide bundle with the same collector output as before.

**Acceptance Scenarios**:

1. **Given** Sam is a server admin, **When** he opens Server admin → Support, **Then** he sees all collectors and every bundle on the instance, org-scoped and instance-wide.
2. **Given** an existing script posts `{"collectors": [...]}` as before, **When** the request is made by a server admin, **Then** an instance-wide bundle is created and the response additionally contains the bundle's org and scope.
3. **Given** bundles created before the upgrade, **When** the upgrade completes, **Then** they are shown as instance-wide bundles that are not tied to any org, and their existing download addresses still work for authorised users.
4. **Given** `server_admin_only = true` (the default), **When** an Org Admin who is not a server admin tries to reach Server admin → Support or create an instance-wide bundle, **Then** access is denied.

---

### User Story 3 - Connectivity check from the Grafana server (Priority: P2)

When creating a bundle, Dana can include a connectivity check. For each data source in her org (or the ones she picks), Grafana runs the data source's health check from the server and records the outgoing HTTP traffic. She can also add up to 10 extra URLs, such as her corporate proxy or her identity provider's discovery document, and Grafana fetches each from the server. The bundle then holds a per-data-source request log, an endpoints request log and a summary table showing pass/fail, status, DNS, resolved IP, latency and TLS expiry for each target.

**Why this priority**: In 38% of bundle tickets support's next question was to "curl the data source from the Grafana host". This removes that round trip, but it depends on Story 1.

**Independent Test**: Create a bundle in an org with one working and one failing data source plus one extra endpoint, then check the summary and request logs in the bundle.

**Acceptance Scenarios**:

1. **Given** org A has data sources `loki-prod` (unreachable) and `prom-prod` (healthy), **When** Dana creates a bundle with the connectivity collector, **Then** the bundle has one request log per data source and a summary in which `loki-prod` fails and `prom-prod` passes, each with status code, DNS result, resolved IP, latency and TLS expiry where applicable.
2. **Given** Dana adds her IdP discovery URL as an extra endpoint, **When** the bundle completes, **Then** the endpoints request log contains the request, the redirect chain (up to 10 hops), response headers, status, timing, TLS certificate chain and the first 64 KB of the response body.
3. **Given** a data source that authenticates with basic auth, a bearer token, custom headers or signed requests, **When** its exchange is recorded, **Then** credential-bearing header values (for example `Authorization`, `Cookie`, `Set-Cookie`, proxy authorisation, API-key headers and configured custom auth headers) and credentials in URLs are replaced with the redaction marker before the file is stored. The header names stay visible.
4. **Given** Dana tries to add 11 endpoints, a URL with a scheme other than `http`/`https`, or malformed input, **When** she submits, **Then** the request is rejected with a clear message.
5. **Given** an extra endpoint resolves to, or redirects to, a loopback, link-local (including cloud instance metadata), or otherwise blocked address and the request comes from an org-scoped bundle, **When** the check runs, **Then** Grafana does not fetch that address. The summary records the target as blocked, with no response body.
6. **Given** an endpoint that does not respond, **When** 15 seconds pass, **Then** the check gives up on that endpoint, records a timeout, and continues with the rest.

---

### User Story 4 - Share a bundle with a support engineer who has no Grafana account (Priority: P2)

Dana clicks **Share** on a finished bundle, optionally labels the link (for example "Grafana Labs ticket 418223"), and pastes the link into her ticket. Ola, the support engineer, opens it without signing in, sees the file list, reads files in the browser and downloads the archive. Dana sees each link's label, creation time, expiry, download count and last download, and can revoke it at any time.

**Why this priority**: The support portal caps attachments at 25 MB, and bundles from large instances often exceed that. Share links remove the download-and-reattach step, but they only matter once bundles exist.

**Independent Test**: Create a share link for a completed bundle, open it in a signed-out browser, download the archive, then revoke it and confirm the link stops working at once.

**Acceptance Scenarios**:

1. **Given** a completed, unencrypted bundle, **When** Dana clicks Share, **Then** a link is shown exactly once, and the bundle row shows the link's label, creation time, expiry, download count (0) and last download (none).
2. **Given** a valid link, **When** Ola opens it without a Grafana session, **Then** he can see the file list, view files and download the archive, and nothing else in Grafana becomes reachable through the link.
3. **Given** a bundle already has 3 active links, **When** Dana tries to create a fourth, **Then** the request is refused until one is revoked or expires.
4. **Given** a link, **When** Dana revokes it, the bundle is deleted, or 7 days (the configured link lifetime) pass since the link was created, **Then** any further use of the link fails with a uniform "not found" response that does not reveal which of these happened.
5. **Given** a share link was created and Ola downloads through it on day 5, **When** day 7 after creation passes, **Then** the link stops working. Downloads never extend a link past its creation-based lifetime.
6. **Given** a bundle encrypted with `public_keys`, **When** anyone tries to share it or open it in the viewer, **Then** the Share and viewer actions are unavailable and only download by an authorised user is possible.
7. **Given** `share_links_enabled = false`, **When** an admin views a bundle, **Then** no Share action is offered and the share endpoints refuse requests.
8. **Given** an attacker tries random tokens, **When** many invalid tokens are submitted, **Then** every attempt fails the same way and repeated failures from one client are rate-limited.

---

### User Story 5 - Bundle viewer (Priority: P2)

Before sharing, Dana (and later Ola, through the share link) can open each file of a bundle in the browser: JSON and logs as text, request logs as a request list with a detail pane and **Copy as cURL** for each entry, and the connectivity summary as a table.

**Why this priority**: Customers want to see what they are sending before they share it, and support wants to read without extracting archives. It depends on Stories 1 and 3.

**Independent Test**: Open a completed bundle in the viewer, check each file renders in the right form, and use Copy as cURL on a request entry.

**Acceptance Scenarios**:

1. **Given** a completed unencrypted bundle, **When** Dana opens the viewer, **Then** she sees all files, and JSON and log files render as plain text.
2. **Given** a request log, **When** she selects an entry, **Then** a detail pane shows method, URL, request and response headers, status, timing, certificate chain and body (as text, never rendered as HTML), and **Copy as cURL** produces a command that reproduces the request with redacted secrets left as placeholders.
3. **Given** the connectivity summary file, **When** she opens it, **Then** it renders as a table of targets with pass/fail, status, DNS, resolved IP, latency and TLS expiry.
4. **Given** a request for a file path that is not in the bundle (including path traversal attempts), **Then** the request fails with "not found".

---

### User Story 6 - Apply a signed diagnostic recipe (Priority: P3)

Ola sends Dana a recipe that turns `datasource.httpclient` and `tsdb.loki` up to debug for 4 hours, adds an endpoint to check, and then builds a fresh bundle and shares it. Dana pastes it into **Administration → Support → Recipes**, sees **Verified · Grafana Labs Support** with the steps written in plain language, and clicks **Apply**. A status card shows a countdown for each log-level change and a **Stop now** button. When the time is up, the levels go back to what they were and the bundle is built.

**Why this priority**: Customers with strict change control wait days or weeks to enable debug logging. This is high value but builds on bundles, connectivity and sharing.

**Independent Test**: Sign a recipe with a trusted key, apply it, confirm the logger level changes on the running server without a restart, then expires (or is stopped) and the bundle is created.

**Acceptance Scenarios**:

1. **Given** a recipe signed by a trusted publisher and not expired, **When** Dana pastes it, **Then** she sees "Verified · <publisher display name>" and every step described in plain language, and nothing is applied until she clicks Apply.
2. **Given** a recipe with an invalid signature, an unknown key, a key not trusted in the current org, a past expiry, an unknown step type, a log duration over 1,440 minutes, or a modified field after signing, **When** she pastes it, **Then** it is refused with a reason and cannot be applied.
3. **Given** Dana applies the recipe, **When** it runs, **Then** the named loggers log at debug level on every server replica without a restart, and after `durationMinutes` (or on **Stop now**, or on restart) they go back to their previous level.
4. **Given** the recipe contains a `bundle` step with `afterMinutes: 240` and `share: true`, **When** 240 minutes pass, **Then** a bundle is created in the org where the recipe was applied, with the listed collectors plus the always-included ones and the recipe's endpoint and collector steps, linked to the recipe, and a share link is created and shown on the recipe's status card to users who can manage that bundle.
5. **Given** a recipe applied in org context, **When** its steps name instance-scope collectors, **Then** those steps are refused at verification time with an explanation.
6. **Given** a recipe applied from org context by an Org Admin who is not a server admin, **When** it raises log levels, **Then** the server log excerpt in any org-scoped bundle still contains only lines safe for that org (see FR-033), and the override stays within the configured limits on duration and concurrent overrides.
7. **Given** the same recipe (same `id`) was already applied in this org, **When** someone tries to apply it again while it is still active, **Then** the second apply is refused.

---

### User Story 7 - Trusted recipe publishers for internal support teams (Priority: P3)

Ravi's internal L2 team signs recipes with its own key. Dana adds that key once on **Administration → Support → Trusted publishers** with the display name "Kestrel L2". From then on, recipes signed with that key show as **Verified · Kestrel L2** in Dana's org, and only in Dana's org.

**Why this priority**: Managed service providers want to run their own support flow, but this only matters once recipes exist.

**Independent Test**: Add a publisher key in org A, verify a recipe signed with it in org A (accepted) and in org B (refused).

**Acceptance Scenarios**:

1. **Given** Dana holds the publishers permission in org A, **When** she adds an Ed25519 public key with a display name, **Then** the publisher is listed with its key ID (first 16 hex characters of the key's SHA-256 fingerprint), display name, creator and creation time.
2. **Given** a publisher added in org A, **When** a recipe signed with its key is pasted in org B, **Then** it is refused as "untrusted publisher".
3. **Given** the built-in Grafana Labs Support key and keys configured by the server admin, **When** any org verifies a recipe signed with them, **Then** it is accepted with that publisher's display name, and org admins cannot edit or delete those publishers.
4. **Given** an org admin adds a key whose key ID matches an existing built-in, instance-level or same-org publisher, **Then** the request is refused. If the same key is added in another org, that does not affect this org.
5. **Given** an org admin tries to use a display name that imitates a built-in publisher (for example "Grafana Labs Support"), **Then** the request is refused, and org-added publishers are always labelled as org-added in the verification banner.
6. **Given** a publisher is deleted, **When** a recipe signed with that key is pasted afterwards, **Then** it is refused. Recipes already applied keep running until they finish or are stopped.

---

### Edge Cases

- A bundle's collector fails: the failure is recorded in the bundle (which collector, error message without secrets), the other collectors still run, and the bundle completes.
- An org has hundreds of data sources: the connectivity check runs them with bounded concurrency and per-check timeouts, so one slow data source cannot block the bundle forever; the bundle is still produced if the overall time budget is exceeded, with the remaining checks marked as not run.
- A data source plugin has no health check or is not running: the summary marks it as "not checked" with the reason.
- An extra endpoint returns a body larger than 64 KB: only the first 64 KB is kept and the entry is marked truncated.
- An extra endpoint returns HTML containing scripts: it is stored and shown as text only and is never rendered or executed in the viewer or share page.
- The server log ring buffer holds fewer lines than configured, for example just after a restart: the excerpt contains what is available, and the file says when the buffer started.
- In HA, the bundle is built on a different replica than the one Dana's request hit: the bundle contains the log of the replica that built it, and basic information records which replica that was.
- A replica restarts while a log-level override is active: that replica starts at its configured level, and the recipe status shows the override as ended for that replica if it can no longer be applied.
- Two recipes raise the same logger: the most verbose active override wins, and each one expires on its own schedule. When both have ended, the configured level comes back.
- A recipe's `bundle` step is due while the instance is down: it runs as soon as the scheduler resumes, as long as the recipe run has not been stopped.
- A bundle with an active share link reaches its 72-hour expiry: the bundle is kept until its last active link expires or is revoked, and is removed after that.
- The org is deleted: all of its bundles, share links, recipe runs and org-level publishers are removed, and its active log-level overrides are restored.
- The feature toggle is turned off: the org Support page, share endpoints and recipe endpoints become unavailable, existing share links stop working, active log-level overrides are restored, and the existing server admin flow works as before.
- A user who created a bundle loses the reader permission or is removed from the org: they can no longer see the bundle. The bundle and any share links keep working until they expire, are revoked or are deleted by another authorised admin.

## Requirements *(mandatory)*

### Functional Requirements

#### Scope, access and org isolation

- **FR-001**: Org admins MUST be able to create, list, view, download, share and delete support bundles for their current org from **Administration → Support**, without being a server admin, when `org_bundles_enabled` is true (default) and the `supportCenter` feature is enabled.
- **FR-002**: Server admins MUST keep the existing bundle page, renamed **Server admin → Support**, and bundles created there MUST be instance-wide, with the same collector output as today.
- **FR-003**: Every bundle MUST record its scope (`org` or `instance`), its org (none for instance-wide), its creator, the collectors requested, and the recipe that created it, if any.
- **FR-004**: Whether a request acts on an org-scoped or an instance-wide bundle MUST be decided by the server from the caller's verified permissions and the explicit target, never by which page the request came from. An instance-wide operation MUST require server admin rights (or, when `server_admin_only = false`, the instance-level permission granted under the existing rules).
- **FR-005**: Every operation on an existing bundle (view, list, download, file view, share, revoke, delete) MUST check that the bundle belongs to the caller's current org, or that the caller is authorised for instance-wide bundles. This includes the existing download address, which keeps its path. Bundles that fail this check MUST behave as if they do not exist.
- **FR-006**: Every collector MUST declare a scope: `org` (output is only about one org) or `instance` (output is about the whole server). Org-scoped bundles MUST only run org-scope collectors plus the always-included collectors. The server MUST reject requests from org context that name instance-scope collectors, whether they come from the UI, the API or a recipe.
- **FR-007**: A collector classified as `org` MUST limit its output to the bundle's org. In particular, the existing plugin information and folder information collectors, which today return data for all orgs, MUST return only the bundle org's plugin settings and folders when run for an org-scoped bundle, and keep their current output for instance-wide bundles.
- **FR-008**: The collector classification MUST be: `basic` (instance, always included), `server-logs` (instance, always included), `settings`, `db`, `usage-stats` (instance, default on), `users`, `auth-ldap`, `oauth-*` (instance, default off), `plugins`, `folder-stats`, `connectivity` (org, default on).
- **FR-009**: The collector picker MUST list only org-scope collectors on the org page and all collectors on the server admin page, with defaults preselected and always-included collectors shown as fixed.
- **FR-010**: The bundle creation endpoint MUST still accept the existing request body (a list of collectors) unchanged, MUST accept an optional connectivity section with additional endpoints, and MUST return the bundle's org and scope in addition to the existing fields.
- **FR-011**: The org bundle list MUST show only the current org's bundles, newest first, with state, creator, size, expiry and share status. The server admin list MUST show all bundles with their scope and org.
- **FR-012**: Bundles that existed before the upgrade MUST be treated as instance-wide with no org.
- **FR-013**: Org Editors and Viewers MUST get no Support Center access by default. Fine-grained grants (for example the reader role given to a team) MUST stay within the org they were granted in.

#### Connectivity check collector

- **FR-014**: The connectivity collector MUST run the health check of every data source in the bundle's org, or of the data sources the admin selected (which MUST belong to that org), from the Grafana server, and record every outgoing HTTP exchange the plugin makes during the check as one request log per data source.
- **FR-015**: Each recorded exchange MUST contain method, full URL, request and response headers, status, timing, TLS certificate chain and up to the first 64 KB of the response body, with a truncation marker when the body was cut.
- **FR-016**: Before storage, recorded exchanges MUST have credential material redacted: values of `Authorization`, `Proxy-Authorization`, `Cookie`, `Set-Cookie`, any header named in the data source's custom-header or API-key configuration, any header whose name contains `token`, `secret`, `password`, `key`, `auth` or `signature`, user-info in URLs, and query parameters whose name contains those terms. Header and parameter names MUST stay visible so the request can still be understood and replayed once the reader supplies their own credentials.
- **FR-017**: Admins MUST be able to add up to `connectivity_max_endpoints` (default 10) additional `http`/`https` URLs per bundle. Grafana MUST send a `GET` to each from the server using the instance's standard outgoing client and proxy settings, follow up to 10 redirects, apply a 15-second timeout per endpoint, and record the results in one endpoints request log with the same detail and redaction as FR-015 and FR-016.
- **FR-018**: For org-scoped bundles and recipes applied in org context, additional endpoints and every redirect target MUST be refused when they resolve to loopback, link-local (including cloud instance-metadata addresses), unspecified or multicast addresses, or to destinations a server admin has blocked. Grafana MUST check the resolved address at connection time, not only the hostname. Server admins MAY configure an allow list that permits specific private ranges. Instance-wide bundles created by server admins are not subject to the default block list beyond loopback and instance metadata.
- **FR-019**: The collector MUST produce a summary listing each data source and endpoint with pass/fail, status code, DNS result, resolved IP, latency and TLS expiry, and a reason for any target that was blocked, timed out or not checked.
- **FR-020**: Connectivity checks MUST run with bounded concurrency and an overall time budget per bundle, so that a bundle always finishes.

#### Server log excerpt

- **FR-021**: Every bundle MUST include a server log excerpt holding the last `server_log_lines` (default 2,000) lines the server logged at the current log level, taken from an in-memory buffer on the replica that builds the bundle. The excerpt MUST record which replica it came from and when the buffer started.
- **FR-022**: Log lines MUST be redacted before storage in the same way as FR-016 for credential-like key/value pairs.

#### Redaction, encryption and viewer

- **FR-023**: Every file MUST pass through one bundle-wide redaction step before archiving. The step applies the existing settings rule (values whose key contains `password`, `secret`, `token` or `key` become `*********`) plus the header, URL and log rules in FR-016 and FR-022. Collectors that already redact MUST keep doing so.
- **FR-024**: When `public_keys` is configured, archives MUST be encrypted as today, and the viewer and share actions MUST be unavailable for those bundles. Only download by authorised users is possible.
- **FR-025**: Users with read access to a bundle MUST be able to open each file in a bundle viewer: JSON and logs as plain text, request logs as a request list with a detail pane and **Copy as cURL**, and the connectivity summary as a table.
- **FR-026**: The viewer and share page MUST never render or execute bundle content as HTML or script. File requests MUST be limited to paths that exist in the bundle.

#### Share links

- **FR-027**: Users with the new share permission MUST be able to create a share link for a completed, unencrypted bundle they can access. The link MUST contain a token of at least 32 random bytes. Only a one-way hash of the token is stored, and the full link is shown to the creator only once.
- **FR-028**: Anyone holding a valid link MUST be able to see the bundle's file list, use the viewer and download the archive without a Grafana session. The link MUST NOT give access to anything else, and requests through it MUST NOT create or use a Grafana session.
- **FR-029**: A bundle MUST have at most 3 active links, each with an optional label (max 100 characters, shown as text only).
- **FR-030**: A link MUST stop working at the earliest of: `share_link_ttl` (default 168 h) after it was created, when it is revoked, or when its bundle is deleted. Downloads MUST NOT extend a link's lifetime. Invalid, expired and revoked tokens MUST all get the same "not found" response.
- **FR-031**: The bundle row MUST show each link's label, creation time, expiry, download count and last download time. **Revoke** MUST take effect immediately on all replicas.
- **FR-032**: A bundle with an active share link MUST be kept past its normal 72-hour expiry until its last active link expires or is revoked, and MUST then be removed along with its link records. Share endpoints MUST be rate-limited per client against token guessing, and links MUST be disabled entirely when `share_links_enabled = false` or the feature is off.

#### Org safety of instance-level content

- **FR-033**: Because the server log excerpt is instance-level, org-scoped bundles (which may then be shared without authentication) MUST include only lines that are not attributable to another org: lines tagged with a different org MUST be excluded, and lines carrying user, data source or request detail without an org attribution MUST be excluded from org-scoped bundles. Instance-wide bundles include the full excerpt. The excerpt file MUST state that filtering was applied.
- **FR-034**: Basic information in org-scoped bundles MUST NOT include data about other orgs (it may include version, build, runtime and replica details).

#### Diagnostic recipes

- **FR-035**: Admins MUST be able to paste or upload a recipe on **Administration → Support → Recipes** (org) and **Server admin → Support → Recipes** (instance). Grafana MUST check the recipe structure, find the publisher by key ID among the publishers trusted in this context (built-in and instance-level publishers, plus publishers of the current org when in org context), verify the Ed25519 signature over the canonical JSON (RFC 8785) of the `recipe` object, refuse recipes that are past `expiresAt`, malformed, contain unknown fields or step types, or fail verification, and show the steps in plain language with **Verified · <publisher display name>** (org-added publishers visibly marked as such).
- **FR-036**: Nothing in a recipe MUST take effect until an authorised user explicitly applies it after verification. Grafana MUST verify the signature again on apply, against the same bytes that were shown.
- **FR-037**: Supported step types MUST be:
  - `log_level`: sets a named logger (same names as the `[log] filters` setting) to the given level on all running replicas for `durationMinutes` (1–1,440), then restores the previous level. A restart also restores it.
  - `endpoint`: adds a URL to the additional endpoints of the recipe's bundle (FR-017, FR-018 apply).
  - `collector`: adds a collector to the recipe's bundle (FR-006 applies).
  - `bundle`: after `afterMinutes` (0–1,440), creates a bundle in the org (or instance) where the recipe was applied with the listed collectors plus the always-included ones, and if `share` is true creates a share link visible on the recipe's status card to users who can manage that bundle.
- **FR-038**: Anyone who can create bundles in an org MUST be able to apply recipes there. Applying a recipe in instance context MUST require instance-wide bundle rights. Every applied recipe MUST be recorded with its org, recipe ID, publisher, the user who applied it, when, its steps, its state and any bundle it produced.
- **FR-039**: The recipe status card MUST show a countdown for each active `log_level` step, the time of any pending `bundle` step, and a **Stop now** action that restores all levels, cancels pending steps and takes effect on all replicas.
- **FR-040**: Log-level overrides MUST be limited: at most a configurable number of active overrides at once on the instance (default 10), `trace` level only from instance context, and only for logger names the server knows. When overrides overlap, the most verbose active one applies.
- **FR-041**: A recipe ID MUST NOT be applied again in the same org while an earlier run of it is still active.

#### Trusted publishers

- **FR-042**: The Grafana Labs Support public key MUST be built in. Server admins MUST be able to add instance-level publishers through `recipe_publisher_keys`. Built-in and configured publishers MUST be read-only in the UI.
- **FR-043**: Users with the new publishers permission MUST be able to list, add (Ed25519 public key and display name) and delete trusted publishers for their current org on **Administration → Support → Trusted publishers**. These publishers are trusted only in that org.
- **FR-044**: A publisher's key ID MUST be the first 16 hex characters of the SHA-256 fingerprint of its public key, computed by Grafana and not taken from user input. Key IDs MUST be unique within the trust set of an org (that org plus instance-level and built-in publishers). The same key MAY be added independently by different orgs.
- **FR-045**: Org-added publishers MUST NOT use display names that match or imitate the built-in or instance-level publisher names.

#### Permissions and configuration

- **FR-046**: The existing reader and writer roles MUST keep their names. The writer role MUST gain the new share permission. A new publishers writer role MUST hold the publishers permission. With `org_bundles_enabled = true`, these roles MUST be granted to the Admin basic role in every org (scoped to that org) and to Grafana Admin.
- **FR-047**: `server_admin_only` MUST keep controlling who can see Server admin → Support and create instance-wide bundles (server admins only with the default `true`).
- **FR-048**: New settings MUST be supported with these defaults: `org_bundles_enabled = true`, `share_links_enabled = true`, `share_link_ttl = 168h`, `server_log_lines = 2000`, `connectivity_max_endpoints = 10`, `recipe_publisher_keys = ""`. Invalid values MUST fall back to the defaults with a startup warning.
- **FR-049**: All new behaviour MUST be behind the `supportCenter` feature toggle (off by default in 13.4 nightly, on by default at 13.5 public preview). With the toggle off, behaviour MUST match today's.

#### Observability and audit

- **FR-050**: Grafana MUST write one info-level log line for each bundle created, downloaded (by a user or through a share link), shared, revoked or deleted, and for each recipe applied or stopped and each publisher added or removed. Each line includes the bundle UID, org ID, user login (or share link label and ID), and never the share token.
- **FR-051**: Grafana MUST report usage statistics for bundles created per scope, collectors selected, share links created, share downloads, and recipes applied per publisher type (built-in, instance, org). It MUST expose a bundle-duration measure split by scope and a count of share downloads, following the repository's metric naming and cardinality rules.
- **FR-052**: Bundles, share links, publishers, recipe runs and log-level overrides MUST be stored so that any replica can serve any request, on both single-node SQLite and HA installs, without new external dependencies.

### Key Entities

- **Support bundle**: An archive of collector output. Attributes: UID, state (pending, complete, error), scope (org or instance), org, creator (name and user ID), requested collectors, recipe that created it (optional), created and expiry times, size, encrypted flag, archive content.
- **Collector**: A registered source of bundle content. Attributes: UID, display name, description, scope (org or instance), always-included flag, default-selected flag.
- **Share link**: Unauthenticated read access to one bundle. Attributes: ID, bundle, token hash, label, creator, created at, expires at, revoked at, download count, last download at.
- **Connectivity result**: Per-target outcome stored in the bundle. Attributes: target (data source or URL), pass/fail, status code, DNS result, resolved IP, latency, TLS expiry, reason (blocked, timeout, not checked), and recorded exchanges.
- **Trusted publisher**: A public key trusted to sign recipes. Attributes: ID, org (none for instance-level and built-in), key ID, display name, public key, origin (built-in, configured, org-added), creator, created at.
- **Diagnostic recipe**: A signed document from a publisher. Attributes: ID, title, key ID, expiry, ordered steps (`log_level`, `endpoint`, `collector`, `bundle`), signature.
- **Recipe run**: One application of a recipe. Attributes: ID, org, recipe ID, publisher, applied by, applied at, steps, state (active, completed, stopped, failed), resulting bundle.
- **Log-level override**: A temporary change of one logger's level. Attributes: logger name, level, valid until, recipe run, previous level.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org admin with no server admin rights can create and download a default bundle for their org in under 1 minute from opening the Support page, on an org with up to 50 data sources.
- **SC-002**: The median time from support asking for a bundle to receiving it falls from 2.6 days to under 1 day within the first quarter after public preview.
- **SC-003**: The share of bundle tickets where support's next message asks for logs falls from 61% to under 20%, and the share asking the customer to "curl the data source from the Grafana host" falls from 38% to under 10%.
- **SC-004**: Bundle requests delayed waiting on a server admin fall from 44% to under 10% of Enterprise bundle tickets.
- **SC-005**: A support engineer can open a shared bundle and download it without an account in under 30 seconds, with no 25 MB attachment limit involved.
- **SC-006**: Debug logging requested by support takes effect within 1 minute of the customer applying a recipe, on every replica, with no configuration edit or restart, and reverts automatically within 1 minute of the requested duration.
- **SC-007**: In security testing, no org-scoped bundle, viewer, share link or recipe gives access to another org's data, instance-level secrets, credential header values or blocked internal network addresses (0 findings).
- **SC-008**: 100% of existing scripted bundle creation and download calls made by server admins keep working unchanged after upgrade.
- **SC-009**: Revoked, expired and deleted share links stop working within 5 seconds on every replica.

## Assumptions

- **Cross-org isolation over the PRD's literal classification**: The PRD classifies `plugins` and `folder-stats` as org-scope collectors and also says existing collectors keep their current output. Today both return data for every org. Because Support Center is aimed at multi-tenant instances (for example 140 customer orgs), the spec requires these collectors to filter to the bundle's org when run for an org-scoped bundle (FR-007). Instance-wide output is unchanged.
- **Org scope is enforced on every bundle access**: The existing download handler checks only a global permission and loads bundles by UID from instance-level storage. Granting the roles to org admins would otherwise let them read other orgs' or instance-wide bundles. The spec requires a per-bundle org check on every operation (FR-005) and server-side scope decisions (FR-004).
- **Credential redaction in recorded traffic**: The PRD asks for requests "exactly as the plugin sent it" after authentication is applied, so that cURL reproduces the failure, and also for the existing redaction step. These conflict: unredacted traffic would put data source credentials into bundles that can be shared without authentication. Credentials are redacted and header names kept (FR-016), and Copy as cURL leaves placeholders. The existing "redaction step" lives in the settings provider rather than the bundle pipeline, so a bundle-wide redaction step is added (FR-023).
- **Outbound request protection for additional endpoints**: Letting org admins make the server fetch arbitrary URLs and read back 64 KB of the response would expose internal services and cloud metadata. Org-context endpoint checks block loopback, link-local/metadata and similar addresses at connection time, including after redirects, with an admin-configurable allow list (FR-018).
- **Share link lifetime is fixed at creation**: PRD §6.4 says each download moves the link's expiry to 7 days after the download, while Goal 4 and FR-17 say links stop working 7 days after creation. The goal is followed: downloads never extend a link (FR-030). Bundles with active links are kept until the last link ends.
- **Server log excerpt filtering in org bundles**: The ring buffer holds every org's log lines, and org bundles can be shared publicly. The full excerpt is reserved for instance-wide bundles, and org bundles get an org-filtered excerpt (FR-033). This keeps most of the "logs every time" value for single-org problems.
- **Publisher trust is per org**: The PRD makes `key_id` globally unique. That would let one org block another from adding a key, or make an org's publisher trusted elsewhere. Uniqueness and lookup are per trust set (FR-044), and org publishers are trusted only in their org.
- **Log-level overrides are instance-wide but bounded**: Org admins can apply recipes that raise log levels for the whole instance, as the PRD intends. To limit the impact on performance and disclosure, overrides have a maximum duration, a cap on how many can be active at once, `trace` only from instance context, and they only affect known logger names (FR-040).
- **Rate limiting and uniform errors** on share endpoints are standard protections for bearer-token links and were added (FR-030, FR-032).
- **Recipes need explicit apply**: Pasting only verifies and previews. Signature verification runs again on apply (FR-036).
- **Open questions resolved**: (1) HAR bodies are shown as text only in v1, never rendered as HTML. (2) The default stays at 2,000 log lines everywhere, and Cloud can configure it. (3) "Download as zip" is out of scope for v1. (4) No `profile` (pprof) step in this release; it is deferred to 13.7.
- **Retention**: Bundles keep the existing 72-hour lifetime. Recipe runs and publisher records stay until deleted or until their org is deleted.
- **Out of scope**: remote sessions, "log in as" for support, automatic upload to the Grafana Labs support portal, continuous log shipping, and changes to instance-wide output of existing collectors.
- **Dependencies**: existing support bundle service and collector registry, access control fixed roles, outgoing HTTP client provider with proxy settings, plugin health-check path, logging infrastructure, background scheduler, key-value store and SQL store, and the HA settings propagation mechanism.
- **Constitution**: `.specify/memory/constitution.md` is an unfilled template, so the repository's AGENTS.md principles apply (follow existing patterns, tests for new behaviour, separate frontend and backend changes, security against XSS and injection).
