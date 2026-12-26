# Feature Specification: Support Center — self-service support bundles, connectivity checks, share links and diagnostic recipes

**Feature Branch**: `001-support-center`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Support Center: self-service support bundles, connectivity checks, share links and diagnostic recipes" (approved for build, design review 2026-12-02; feature toggle `supportCenter`; public preview in Grafana 13.5, GA in 13.6)

## User Scenarios & Testing *(mandatory)*

Personas used below: **Dana** (org admin of one customer org on a multi-org instance), **Sam** (Grafana server admin, infrastructure team), **Ola** (support engineer with no Grafana account on this instance), **Ravi** (member of an internal L2/platform team that publishes recipes).

### User Story 1 - Org admin creates a support bundle for their own org (Priority: P1)

Dana sees a problem in her org. She opens **Administration → Support**, clicks **New bundle**, keeps the default collectors and gets a finished bundle she can download, without involving a server admin. The bundle is about her org only; she can list, download and delete the bundles of her org and nothing else.

**Why this priority**: 44% of Enterprise bundle requests wait on a server admin. Self-service for org admins is the core of the feature, and every other story builds on org-scoped bundles. It is also where the organization boundary must hold: an org admin must gain nothing about other orgs or the instance.

**Independent Test**: On an instance with two orgs, sign in as an admin of org A only, create a bundle from the org page, download it, and confirm (a) no server admin was needed, (b) the bundle contains only org A data plus basic version/environment information, (c) bundles of org B and instance-wide bundles cannot be listed, downloaded, viewed, shared or deleted by that admin, even when their identifiers are known.

**Acceptance Scenarios**:

1. **Given** Dana is an admin of org A and not a server admin, **When** she opens Administration → Support, **Then** she sees the bundles of org A, newest first, each with state, creator, size, expiry and share status, and a **New bundle** action.
2. **Given** Dana is on the New bundle form, **When** the collector picker loads, **Then** it offers only org-scoped collectors (plugins, folder information, connectivity), with the always-included items shown as included and not removable.
3. **Given** Dana submits the form with defaults, **When** the bundle finishes, **Then** it is recorded as org-scoped for org A, and its contents describe org A only (for example, folder and plugin information for org A, not for other orgs).
4. **Given** Dana knows the identifier of a bundle created in org B or of an instance-wide bundle, **When** she tries to download, view, share or delete it, **Then** the request is refused in the same way as for a bundle that does not exist.
5. **Given** Dana calls the bundle creation API directly and names an instance-scoped collector (for example users, settings or database information), **When** the request is processed, **Then** it is rejected and no bundle is created.
6. **Given** an Editor or Viewer of org A, **When** they look for Administration → Support or call its API, **Then** they have no access by default.

---

### User Story 2 - Server admin keeps creating instance-wide bundles (Priority: P1)

Sam opens **Server admin → Support** (the existing page, renamed) and creates, lists, downloads and deletes instance-wide bundles exactly as before. Existing scripts and download links in old tickets keep working for him.

**Why this priority**: The feature must not regress what exists. Instance-wide bundles carry the most sensitive collectors and must remain reserved for the people who can create them today.

**Independent Test**: With the feature enabled, run an existing bundle-creation script as a server admin and confirm that the request and its result are unchanged apart from the added fields, that the bundle is instance-wide, and that all collectors are offered on the server admin page.

**Acceptance Scenarios**:

1. **Given** Sam is a server admin, **When** he opens Server admin → Support, **Then** he sees all bundles (instance-wide and org-scoped), and the collector picker lists all collectors.
2. **Given** an existing script that posts `{"collectors": [...]}` as a server admin, **When** it runs after the upgrade, **Then** it creates an instance-wide bundle and the response additionally reports the bundle's org and scope.
3. **Given** bundles created before the upgrade, **When** the feature is enabled, **Then** they appear as instance-wide bundles, are visible only to people with instance-level access, and their existing download links still work for those people.
4. **Given** `server_admin_only = true` (default), **When** an org admin who is not a server admin tries to open Server admin → Support or to create an instance-wide bundle, **Then** access is refused.

---

### User Story 3 - The first bundle answers "can Grafana reach it?" (Priority: P2)

Dana's Loki data source is failing. When she creates a bundle, the connectivity check runs each of her org's data source health checks from the Grafana server and records what happened on the wire. She also adds her corporate proxy and her IdP's discovery URL as additional endpoints. The bundle then shows, per data source and endpoint, whether it was reachable, how the name resolved, how long it took, what the server answered and when its certificate expires.

**Why this priority**: In 38% of tickets support's next message asks the customer to curl the data source from the Grafana host. Putting that evidence in the first bundle removes a round-trip. It ranks below P1 because it is a collector added to the org-scoped bundle.

**Independent Test**: In an org with one healthy and one unreachable data source, create a bundle with one additional endpoint, and confirm the bundle contains one recording per data source, one recording for the endpoints, and a summary that marks each item pass or fail with status, name resolution, address, latency and certificate expiry, and that no recording contains a usable credential.

**Acceptance Scenarios**:

1. **Given** an org with several data sources, **When** Dana creates a bundle with the connectivity check on and no selection, **Then** every data source of her org is checked and each gets its own recording file named after the data source.
2. **Given** Dana selects two specific data sources, **When** the bundle is built, **Then** only those two are checked, and a data source that does not belong to her org cannot be selected.
3. **Given** Dana enters two additional endpoint URLs, **When** the bundle is built, **Then** Grafana requests each one from the server, follows up to 10 redirects, and records every hop in the endpoints recording, including up to the first 64 KB of each response body.
4. **Given** Dana enters an 11th endpoint, a URL that is not `http`/`https`, or a URL whose destination is not allowed (see FR-021), **When** she submits, **Then** the request is rejected with a message that names the offending entry, and no request is sent to it.
5. **Given** a data source that authenticates with a password, token, signed request or custom secret header, **When** its exchange is recorded, **Then** the recording shows that the credential was present but not its value, and **Copy as cURL** produces a command with a clearly marked placeholder where the credential goes.
6. **Given** a finished bundle, **When** Dana opens the connectivity summary in the bundle viewer, **Then** it is shown as a table with one row per data source and endpoint.

---

### User Story 4 - The first bundle includes the recent server log and can be read in the browser (Priority: P2)

Every bundle contains an excerpt of the recent server log, so support does not have to ask for it. Before sharing anything, Dana opens the bundle in the **bundle viewer** and checks what is in it: JSON and logs as text, connectivity recordings as a request list with a detail pane, the connectivity summary as a table.

**Why this priority**: Logs are support's first follow-up question in 61% of tickets, and customers need to see what they are about to send. It depends on bundles (P1) and complements the connectivity check.

**Independent Test**: Create an instance-wide bundle and an org-scoped bundle on a multi-org instance, open both in the viewer, and confirm the instance-wide one holds the last 2,000 log lines of the server that built it, while the org-scoped one holds only log lines that belong to its org.

**Acceptance Scenarios**:

1. **Given** Sam creates an instance-wide bundle, **When** it finishes, **Then** it contains the most recent server log lines (2,000 by default, configurable) at the level the server was logging at.
2. **Given** Dana creates an org-scoped bundle on an instance with several orgs, **When** it finishes, **Then** its log excerpt contains only lines attributable to her org, and states that it is a filtered excerpt.
3. **Given** a finished, unencrypted bundle that Dana is allowed to read, **When** she opens it in the bundle viewer, **Then** she sees the file list and can open each file in the appropriate view, with every file's content displayed as inert text or data, never rendered as a web page.
4. **Given** the instance encrypts bundles (`public_keys` set), **When** Dana looks at a bundle, **Then** the viewer and Share are unavailable with an explanation, and the bundle can only be downloaded.
5. **Given** a bundle built on one server of an HA install, **When** it is opened, **Then** the basic information states which server built it and the log excerpt is that server's log.

---

### User Story 5 - Share a bundle with a support engineer who has no account (Priority: P3)

Dana clicks **Share** on a finished bundle, optionally labels the link, and pastes it into her ticket. Ola opens the link without signing in, sees the file list, reads a connectivity recording in the browser, copies a failing request as cURL, and downloads the archive. Dana can see how often each link was used and revoke it at any time.

**Why this priority**: Removes tarballs-by-email and the 25 MB attachment limit. It follows the bundle and viewer stories because it exposes their output to someone outside the instance, so it needs them to be right first.

**Independent Test**: Share a bundle, open the link in a browser with no Grafana session, read a file and download the archive; then revoke the link and confirm it stops working immediately; separately confirm an unrevoked link stops working 7 days after it was created regardless of use.

**Acceptance Scenarios**:

1. **Given** a finished, unencrypted bundle Dana may share, **When** she clicks Share, **Then** she is shown the link exactly once, and afterwards the bundle row lists the link by label, creation time, expiry, download count and last download, but never the link itself.
2. **Given** a valid link, **When** Ola opens it without a Grafana session, **Then** she sees the file list, can use the bundle viewer including Copy as cURL, and can download the archive, and sees nothing else of the instance.
3. **Given** a bundle with 3 active links, **When** Dana tries to create a fourth, **Then** she is told the limit is reached.
4. **Given** an active link, **When** Dana clicks Revoke or deletes the bundle, **Then** the link stops working immediately.
5. **Given** an active link that is used every day, **When** 7 days have passed since it was created, **Then** it no longer works.
6. **Given** a link that is wrong, revoked, expired or belongs to a deleted bundle, **When** anyone opens it, **Then** they get the same "not available" answer in every case.
7. **Given** a bundle whose normal retention ends while it still has an active link, **When** cleanup runs, **Then** the bundle is kept until its last link is expired or revoked, and removed after that.
8. **Given** share links are disabled by the operator (`share_links_enabled = false`) or the feature toggle is off, **When** anyone opens a previously issued link, **Then** it does not work.

---

### User Story 6 - Apply a diagnostic recipe from support (Priority: P4)

Ola sends Dana a signed recipe that turns two loggers up to debug for 4 hours, checks one extra endpoint and then builds a fresh bundle. Dana pastes it into **Administration → Support → Recipes**, sees what it will do in plain language and who signed it (**Verified · Grafana Labs Support**), and clicks **Apply**. A status card counts down each log-level step and offers **Stop now**. No configuration change and no restart are needed; the levels go back by themselves.

**Why this priority**: Removes the wait for a maintenance window to get one debug log. It depends on bundles, the log excerpt and (optionally) share links, and changes the behaviour of the running server, so it comes after them.

**Independent Test**: Apply a correctly signed, unexpired recipe with a log-level step and a bundle step; confirm the logger becomes more verbose within moments on every server of the install, returns to its configured level when the time is up or on Stop now, and that the bundle appears at the scheduled time. Confirm that a tampered, expired or unknown-publisher recipe cannot be applied.

**Acceptance Scenarios**:

1. **Given** a recipe signed by a publisher trusted in the place where it is pasted, **When** the admin submits it for verification, **Then** every step is listed in plain language (including which loggers change and for how long, which URLs will be contacted, which collectors will run, and whether a share link will be created) together with **Verified · <publisher display name>** and where that trust comes from.
2. **Given** a recipe whose content was altered after signing, whose signer is not trusted here, whose `expiresAt` has passed, or which contains a step type or value Grafana does not understand, **When** it is submitted, **Then** it is refused with the reason and cannot be applied.
3. **Given** a verified recipe, **When** the admin clicks Apply, **Then** it is verified again at that moment, each log-level step takes effect on the running server without a restart, and the status card shows a countdown per step.
4. **Given** an applied recipe with log-level steps, **When** the duration ends, the admin clicks Stop now, or the server restarts, **Then** every affected logger is back at its configured level.
5. **Given** a recipe with a bundle step applied on the org page, **When** the delay has passed, **Then** a bundle is created in that org with the listed collectors (only those allowed for an org-scoped bundle) plus the always-included ones and the recipe's endpoints; if the step asks for sharing and the admin who applied it may share bundles, a share link is created and shown on the status card to people who may share that bundle.
6. **Given** a recipe applied on Server admin → Support → Recipes by Sam, **When** its bundle step runs, **Then** the bundle is instance-wide.
7. **Given** Dana (org admin, not server admin) submits a recipe that changes log levels and was signed by a publisher her own org added, **When** it is verified, **Then** she is told that log-level steps require a publisher trusted by the instance, and the recipe cannot be applied by her.

---

### User Story 7 - An org trusts its own support team as a recipe publisher (Priority: P5)

Ravi's L2 team signs recipes with its own key. Dana adds that key once on **Administration → Support → Trusted publishers** with the display name "Kestrel L2". From then on, recipes signed by Ravi show as **Verified · Kestrel L2** in Dana's org, and only there.

**Why this priority**: Lets MSPs and internal platform teams use recipes for the orgs they look after. Valuable to design partners, but it only matters once recipes exist.

**Independent Test**: Add a publisher key in org A; verify a recipe signed with it in org A (accepted), in org B (refused as unknown publisher) and on the server admin page (refused as unknown publisher).

**Acceptance Scenarios**:

1. **Given** Dana may manage publishers in org A, **When** she adds a public key with a display name, **Then** the publisher appears in org A's list with its key identifier, who added it and when.
2. **Given** a publisher added in org A, **When** a recipe signed by it is submitted in org B or on the server admin page, **Then** it is refused as coming from an unknown publisher.
3. **Given** the built-in Grafana Labs Support publisher and publishers configured by the server admin, **When** Dana views Trusted publishers, **Then** she sees them as trusted by the instance, cannot edit or remove them, and cannot add a publisher whose display name matches or imitates theirs.
4. **Given** Dana removes a publisher, **When** a recipe signed by it is submitted afterwards, **Then** it is refused.
5. **Given** a recipe verified through an org-added publisher, **When** it is displayed, **Then** the verification label makes clear that the publisher was added by this organization and is not vouched for by the instance or by Grafana Labs.

---

### Edge Cases

- **Org with no data sources**: the connectivity check produces an empty summary and the bundle still completes.
- **Very many data sources or slow targets**: each check is time-boxed; checks that do not finish are recorded as failed with the reason, and the bundle completes with what was collected.
- **A collector fails**: the bundle still completes with the other collectors' output, as today.
- **Additional endpoint redirects to a destination that is not allowed**, or its name resolves to one: the request stops at that hop and the hop is recorded as blocked.
- **Additional endpoint URL contains a username/password or a token in its query string**: the value is masked in everything recorded.
- **Response larger than 64 KB or binary**: the body is truncated at 64 KB and marked as truncated; binary content is not shown as text.
- **Log buffer holds fewer lines than requested** (for example just after start): the excerpt contains what is available.
- **Admin switches org**: the org page always shows and acts on the org they are currently in.
- **Org is deleted**: its bundles, share links, publishers and recipe runs are removed, and its links stop working.
- **Bundle is deleted while being viewed through a share link**: subsequent requests get the "not available" answer.
- **Bundle still pending, failed or timed out**: it cannot be viewed or shared; a pending bundle cannot be deleted until it finishes (as today).
- **Two recipes override the same logger**: the most verbose requested level applies while any override is active, and the logger returns to its configured level when the last one ends — never to another recipe's level.
- **The same recipe is applied again while it is still running in the same place**: refused; it can be applied again after it has ended, until its `expiresAt`.
- **The admin who applied a recipe loses their rights, or the feature is turned off, before a scheduled bundle step runs**: the step is skipped and the status card says why.
- **Server restarts while a recipe is running**: log levels return to configured values; a bundle step that is still pending runs at its scheduled time and the status card notes that the log-level steps ended early.
- **Recipe asks for sharing but share links are disabled, the bundle is encrypted, or the applying admin may not share**: the bundle is created without a link and the status card says so.
- **Feature toggle `supportCenter` off**: the product behaves as it does today; none of the new pages, routes, collectors or share links are reachable.
- **`org_bundles_enabled = false`**: the org page and org-scoped bundles are unavailable; instance-wide behaviour is unchanged.

## Requirements *(mandatory)*

Requirement numbers are this specification's own. The PRD's requirement or section is given in brackets where one applies. Requirements marked **[added]** are not in the PRD; the reason for each is in Assumptions.

### Functional Requirements

**Org-scoped and instance-wide bundles**

- **FR-001** [PRD FR-1]: People who hold the bundle permissions in an org (org admins by default) MUST be able to create, list, download, view, share and delete support bundles for that org from Administration → Support. A bundle created there is org-scoped and records the org it was created in.
- **FR-002** [PRD FR-2]: The existing page MUST remain available as Server admin → Support. Bundles created there are instance-wide. Who may use it is governed by `server_admin_only` as today (server admins only by default).
- **FR-003** [PRD FR-3, §7.3]: Every collector MUST declare a scope, `org` or `instance`, as classified in the PRD's collector table. The collector list for the org page contains only `org` collectors; the list for the server admin page contains all collectors.
- **FR-004** [added]: The scope of a bundle and the collectors allowed in it MUST be decided by the server from what the caller is permitted to do, never from which page or parameter the request claims. A request for an org-scoped bundle that names an `instance` collector MUST be rejected. A request for an instance-wide bundle from someone without instance-level access MUST be rejected.
- **FR-005** [added]: Every operation on a specific bundle (download, view files, delete, create or revoke share links, see its links) MUST check that the bundle is org-scoped to the caller's current org, or that the caller has instance-level access. A caller who fails the check MUST get the same answer as for a bundle that does not exist. Holding a bundle permission in one org MUST NOT give access to another org's bundles or to instance-wide bundles.
- **FR-006** [PRD FR-6, §8]: The org page list MUST show only org-scoped bundles of the current org, newest first, with state, creator, size, expiry and share status. The server admin list shows all bundles with their scope and org.
- **FR-007** [PRD FR-5]: The bundle creation request MUST keep accepting its current body unchanged, MAY carry an optional connectivity section (selected data sources, additional endpoints), and its response MUST additionally report the bundle's org and scope. A request in today's format from a caller with instance-level access MUST keep producing an instance-wide bundle.
- **FR-008** [PRD §6.2, added constraint]: In an org-scoped bundle, every `org` collector MUST output data about that org only. Collectors that today report across all orgs (plugin settings, folder information) MUST be limited to the bundle's org when run for an org-scoped bundle; their output in instance-wide bundles stays as it is today.
- **FR-009** [PRD FR-4, modified]: Basic information and the server log excerpt MUST be included in every bundle. In an org-scoped bundle the server log excerpt is limited as described in FR-016.
- **FR-010** [PRD §10]: Bundles that exist before the upgrade MUST be treated as instance-wide and belonging to no org.
- **FR-011** [PRD §7.1]: A bundle MUST record its org, scope, creator, the collectors that were requested, and the recipe that created it, if any.

**Connectivity check**

- **FR-012** [PRD FR-7]: The connectivity collector (scope `org`, on by default) MUST run the health check of every data source in the bundle's org, or of the data sources the admin selected, from the Grafana server, and record every outgoing HTTP exchange made during each check in one recording file per data source (`connectivity/<datasource-uid>.har`). Each entry records method, full URL, request and response headers, status, timing, TLS certificate chain and up to the first 64 KB of the response body. Only data sources of the bundle's org may be checked.
- **FR-013** [PRD FR-7, modified]: Recordings MUST NOT contain usable credentials. Values of authentication headers (including authorization, proxy authorization, cookies, API-key and signature headers, and any header the data source stores as a secret), credentials embedded in URLs or query strings, and secrets or tokens in recorded request or response bodies MUST be replaced by a mask that shows a credential was present. The rest of the request is recorded as sent.
- **FR-014** [PRD FR-7, modified]: The bundle viewer and the share page MUST offer **Copy as cURL** for every recorded entry. The copied command reproduces the request's method, URL, non-secret headers and body, with a clearly marked placeholder wherever a credential was masked.
- **FR-015** [PRD FR-8]: When creating a bundle, the admin MAY add up to 10 additional endpoint URLs (`http` or `https`; limit set by `connectivity_max_endpoints`). Grafana sends a `GET` to each from the server using the instance's outbound proxy settings, follows up to 10 redirects, waits at most 15 seconds per endpoint, and records every hop in `connectivity/endpoints.har` with the same detail and masking as FR-012 and FR-013. Requests over the limit or with an invalid URL MUST be rejected as a whole, naming the offending entry.
- **FR-021** [added]: Requests to additional endpoints (from the form or from a recipe) MUST NOT be usable to read from the Grafana server itself or from infrastructure-internal services. At minimum: loopback, link-local (including cloud instance-metadata addresses) and unspecified addresses MUST be refused; any outbound allow-list or deny-list the operator already applies to data source requests MUST also apply; the rule MUST be enforced on the address actually connected to, for the first request and for every redirect hop; and Grafana MUST NOT attach any of its own credentials or session data to these requests. Other private-network addresses remain allowed, since internal proxies, IdPs and gateways are the purpose of the feature.
- **FR-022** [PRD FR-9]: The collector MUST write `connectivity/summary.json`, listing each data source and endpoint with pass/fail, status code, name-resolution result, resolved address, latency and TLS certificate expiry.

**Server log excerpt**

- **FR-016** [PRD FR-10, modified]: The server MUST keep the most recent log lines in memory (2,000 by default, `server_log_lines`), at the level it is logging at. An instance-wide bundle contains the whole excerpt. An org-scoped bundle contains only the lines attributable to the bundle's org; lines attributable to another org or to no org are left out, and the file states that it is filtered.
- **FR-017** [added]: Share-link tokens, recipe signatures' private material and credentials masked under FR-013 MUST NOT be written to the server log by this feature, so that they cannot reappear in a later log excerpt. In particular, the token part of a share-link address MUST be masked wherever requests are logged.

**Redaction and bundle viewer**

- **FR-018** [PRD FR-11, modified]: Every file MUST pass through a redaction step before it is put into the archive. The step applies the rule the settings collector applies today (values whose key contains `password`, `secret`, `token` or `key` become `*********`) to all structured files, in addition to the masking required by FR-013. No collector's file may bypass it.
- **FR-019** [PRD FR-12]: Anyone allowed to read a bundle (FR-005), and anyone holding a valid share link for it, MUST be able to open each of its files in the browser: JSON and logs as text, recordings as a request list with a detail pane, the connectivity summary as a table.
- **FR-020** [added; resolves PRD open question 1]: The viewer and the share page MUST display all bundle content as inert text or data. Recorded bodies are never rendered as HTML, and file content is never served in a way that lets a browser execute or render it as a page on the Grafana site. Only files that are part of the bundle can be requested.
- **FR-023** [PRD FR-13]: When the instance encrypts bundles, the bundle viewer, Share and the share page MUST be unavailable for those bundles; they can only be downloaded.

**Share links**

- **FR-024** [PRD FR-14]: People holding the new share permission for a bundle they may access MUST be able to create a share link for a finished, unencrypted bundle. The link has the form `https://<grafana>/support/shared/<token>`. Anyone with the link can see the file list, use the bundle viewer and download the archive without signing in, and can reach nothing else.
- **FR-025** [PRD FR-14]: The token MUST be unguessable (32 random bytes), MUST be shown only once at creation, and MUST NOT be stored or retrievable afterwards; only a one-way fingerprint is kept.
- **FR-026** [PRD FR-15]: A bundle MUST have at most 3 active links at a time. Each link has an optional label (plain text, limited length).
- **FR-027** [PRD FR-16]: The bundle row MUST show each link's label, creation time, expiry, download count and last download to people who may share that bundle. Revoke MUST stop a link immediately. Deleting a bundle MUST revoke all of its links.
- **FR-028** [PRD FR-17, Goal 4]: A link MUST stop working 7 days after it was created (`share_link_ttl`, default `168h`), when it is revoked, or when its bundle is deleted, whichever comes first. Using a link MUST NOT extend its life.
- **FR-029** [PRD §6.4]: A bundle with an active link MUST be kept until its last link has expired or been revoked, then removed by normal cleanup. New links can be created only during the bundle's normal retention period (72 hours from creation), so a bundle's total lifetime is bounded.
- **FR-030** [added]: The share page and its data MUST answer identically for unknown, expired and revoked links and for links whose bundle is gone; MUST limit repeated failed attempts; and MUST NOT disclose the link to third parties (for example through referrer information or search indexing).
- **FR-031** [PRD §10]: Share links MUST be unavailable, including previously issued ones, when `share_links_enabled = false` or the feature toggle is off.

**Diagnostic recipes**

- **FR-032** [PRD FR-18]: On Administration → Support → Recipes (org) and Server admin → Support → Recipes (instance), an admin MUST be able to paste or upload a recipe. Grafana identifies the publisher from the recipe's key identifier, verifies the signature over the recipe content, and shows every step in plain language with **Verified · <publisher display name>** and the origin of the trust (Grafana Labs, this instance, or this organization).
- **FR-033** [PRD FR-18, added detail]: A recipe MUST be refused if its signature does not verify against the publisher's full public key, if no matching publisher is trusted in the place where it is submitted, if `expiresAt` has passed, if it is malformed or oversized, or if it contains any step type, field or value Grafana does not support. A refused recipe has no effect. Verification MUST be repeated when the recipe is applied; a prior verification result supplied by the client is not trusted.
- **FR-034** [PRD FR-19]: Trusted publishers are: the built-in Grafana Labs Support key; keys the operator lists in `recipe_publisher_keys` (both trusted throughout the instance); and keys that people holding the new publishers permission (org admins by default) add for their own org with a display name. A publisher's key identifier is the first 16 hexadecimal characters of the SHA-256 fingerprint of its public key.
- **FR-035** [added]: A publisher added by an org MUST be trusted only for recipes submitted in that org. Org admins MUST see and manage only their own org's publishers, and see instance-trusted publishers read-only. One org's publishers MUST NOT be visible to, usable by, or able to block or collide with those of another org or of the instance. An org-added publisher's display name MUST NOT match or imitate an instance-trusted publisher's name.
- **FR-036** [PRD FR-20]: Supported step types:
  - `log_level` — raises the named logger (same names as `[log] filters`) to the given level on the running server for `durationMinutes` (at most 1,440), then returns it to its configured level. A restart also returns it.
  - `endpoint` — adds a URL to the additional endpoints of the recipe's bundle, subject to FR-015 and FR-021.
  - `collector` — adds a collector to the recipe's bundle.
  - `bundle` — after `afterMinutes`, creates a bundle in the org (or instance) where the recipe was applied, with the listed collectors plus the always-included ones, and, if `share` is true, creates a share link shown on the recipe's status card.
- **FR-037** [added]: `log_level` steps MUST only make logging more verbose than the configured level, never less. Because they change logging for the whole server, they MUST be accepted only from publishers trusted by the instance (built-in or operator-configured); a recipe signed by an org-added publisher that contains a `log_level` step MUST be refused when applied on an org page.
- **FR-038** [added]: Bundles created by recipes obey the same rules as bundles created by hand: scope and allowed collectors per FR-004 and FR-008, endpoint limits per FR-015 and FR-021, sharing only if share links are available and the person who applied the recipe may share. The rights of the person who applied the recipe are checked again when a delayed step runs.
- **FR-039** [PRD FR-21]: Anyone who can create bundles in an org can apply recipes there, subject to FR-037. The status card MUST show a countdown for each `log_level` step, the state of the bundle step, and a **Stop now** action that returns all levels immediately. Recipe runs are visible and stoppable only in the org (or instance page) where they were applied.
- **FR-040** [PRD §6.5, §6.6]: On installs with several servers, a log-level change and its end (expiry or Stop now) MUST take effect on every server within about a minute.

**Permissions, configuration and rollout**

- **FR-041** [PRD §9]: The existing reader and writer roles keep their names. The writer role additionally allows sharing. A new role allows managing trusted publishers. With `org_bundles_enabled = true` (default), these roles are granted to the Admin role in every org and to server admins; org admins hold them for their own org only. Editors and Viewers get nothing by default.
- **FR-042** [PRD §10]: The operator settings `org_bundles_enabled`, `share_links_enabled`, `share_link_ttl`, `server_log_lines`, `connectivity_max_endpoints` and `recipe_publisher_keys` MUST be available with the PRD's defaults, alongside the existing `enabled`, `server_admin_only` and `public_keys`, whose meaning does not change.
- **FR-043** [PRD §10]: Everything in this specification MUST be behind the `supportCenter` feature toggle. With the toggle off, behaviour is as it is today.
- **FR-044** [PRD Goal 5]: The feature MUST work on single-server installs with the embedded database and on HA installs, with no new external dependency. Any server of an HA install can serve any request about bundles, links, publishers and recipe runs.

**Observability**

- **FR-045** [PRD §11]: The server MUST log one informational line per bundle created, downloaded, shared or deleted and per recipe applied or stopped, with bundle identifier, org, user and, for shares, the link label. These lines MUST NOT contain share tokens or credentials.
- **FR-046** [PRD §11]: Usage statistics MUST report bundles created per scope, collectors selected, share links created, share downloads, and recipes applied per publisher type (built-in, instance, org). Operational metrics MUST report bundle build duration by scope and the total number of share downloads, without per-org or per-user labels.

### Key Entities *(include if feature involves data)*

- **Support bundle**: an archive of diagnostic files plus its record: identifier, state (pending, complete, error, timeout), scope (org or instance), owning org (none for instance-wide), creator, creation and expiry times, requested collectors, size, and the recipe that created it, if any.
- **Collector**: a named source of one or more bundle files, with a scope (org or instance), whether it is always included, and whether it is selected by default.
- **Connectivity recording**: per data source, and one for additional endpoints: the list of HTTP exchanges observed during the check, with credentials masked. Accompanied by one summary per bundle.
- **Server log excerpt**: a point-in-time copy of the most recent log lines of the server that built the bundle, filtered to the bundle's org for org-scoped bundles.
- **Share link**: belongs to one bundle; has a label, creator, creation time, expiry, revocation time, download count and last download time. The secret part is known only to whoever received it at creation.
- **Trusted publisher**: a public key with a display name and key identifier, trusted either instance-wide (built-in or operator-configured) or within one org (added by that org), with who added it and when.
- **Diagnostic recipe**: a signed document from a publisher with an identifier, title, expiry and an ordered list of steps.
- **Recipe run**: one application of a recipe in one org or on the instance: who applied it and when, the publisher it was verified against, the state of each step, overall state, and the bundle it produced.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org admin who is not a server admin can go from opening Administration → Support to holding a finished default bundle in under 1 minute, in an org with up to 20 reachable data sources.
- **SC-002**: Median time from support asking for a bundle to receiving one falls from 2.6 days to under 4 hours for tickets on versions with the feature.
- **SC-003**: The share of bundle tickets where support's next message asks for server logs falls from 61% to under 15%, and the share asking the customer to test connectivity from the Grafana host falls from 38% to under 10%.
- **SC-004**: The share of Enterprise bundle requests delayed by waiting for a server admin falls from 44% to under 10%.
- **SC-005**: In testing across at least two orgs, an admin of one org can obtain no bundle, bundle file, share link, publisher, recipe run or log line belonging to another org or to the instance: 0 successful cross-org accesses.
- **SC-006**: In a review of bundles produced from data sources using each supported authentication method, 0 usable credentials are found in any bundle file, viewer screen or copied cURL command.
- **SC-007**: 100% of share links stop working within 1 minute of being revoked or of their bundle being deleted, and no link works more than 7 days after it was created.
- **SC-008**: A support engineer with no account can open a shared bundle and find the failing request for a named data source in under 2 minutes.
- **SC-009**: Debug logging requested by support is active within 1 minute of the customer clicking Apply, with no configuration change and no restart, and 100% of temporary log-level changes are back to the configured level within 1 minute of their end time or of Stop now.
- **SC-010**: 100% of tampered, expired or unknown-publisher recipes are refused in testing, and none has any effect on the server.
- **SC-011**: Existing bundle scripts and existing download links used by server admins keep working unchanged: 0 regressions in the existing bundle test suite.
- **SC-012**: Bundles larger than 25 MB can be handed to support through a share link without attaching a file.

## Assumptions

### Decisions where this specification departs from, or adds to, the PRD

Nobody was available to confirm these. Each was decided on the safer reading, and each can be reversed by the product owner; they should be reviewed before planning.

1. **Server log excerpt in org-scoped bundles is filtered to the org (FR-009, FR-016; PRD FR-4, FR-10).** The PRD puts the full server log in every bundle. The server log is instance-wide: it contains other orgs' user logins, data source addresses, query errors and whatever debug output a recipe has switched on. Org admins cannot read it today. On a multi-org instance (the PRD's own lead design partner hosts 140 customer orgs) the PRD's wording would hand one customer's admin, and anyone they share a link with, log lines about every other customer. Org-scoped bundles therefore get only the lines attributable to their org. Instance-wide bundles get the full excerpt as the PRD describes. Cost: org-scoped bundles lack lines with no org attribution (for example start-up errors); support can ask for an instance-wide bundle when those are needed.
2. **Connectivity recordings mask credentials; Copy as cURL uses placeholders (FR-013, FR-014; PRD FR-7, §6.3).** The PRD records requests "exactly as the plugin sent it", after authentication was applied, so that cURL replays exactly. That would put live data source passwords, bearer tokens, signed requests and token-exchange responses into a file that org admins can read (data source secrets are write-only for them today) and that travels through a link needing no sign-in. The PRD's redaction rule (FR-11) works on setting key names and would not touch headers. Credentials are therefore masked, and support fills in the placeholder when replaying.
3. **Share links do not extend on download (FR-028; PRD §6.4 versus Goal 4 and FR-17).** The PRD contradicts itself: Goal 4 and FR-17 say a link stops 7 days after creation; §6.4 says each download moves expiry to 7 days from the download, which lets anyone holding a link keep it alive indefinitely. The stated goal wins. An engineer on a long case asks for a new link.
4. **Per-bundle operations check the bundle's org (FR-005; PRD §8).** The PRD keeps the download and delete checks "unchanged" — today that is only the permission, with no ownership check — while granting that permission to every org admin. Together that would let any org admin download or delete any bundle, including instance-wide ones, by identifier. Existing links keep working for people with instance-level access, which is everyone who could use them before.
5. **Scope and collectors are enforced by the server (FR-004, FR-038).** The PRD describes scope by which page was used and filters the collector picker. Enforcement is specified on the request itself, including bundles created by recipe steps, so that an org admin cannot request `users`, `settings`, `db` or other instance collectors by calling the API or through a recipe.
6. **`org` collectors are limited to the org in org-scoped bundles (FR-008).** The PRD classifies `plugins` and `folder-stats` as `org` and says collectors keep their current output. Today both report across all orgs. Their output is unchanged in instance-wide bundles and limited to the bundle's org in org-scoped ones.
7. **Instance-wide bundles belong to no org (FR-010, FR-006).** PRD §6.2 records the caller's org on every bundle; §7.1 says `0` for instance-wide. §7.1 is followed, so an instance-wide bundle never appears in an org's list.
8. **Additional endpoints have destination rules (FR-021).** The PRD lets an org admin make the server fetch any URL and returns the first 64 KB of the answer. Without limits that reads cloud metadata credentials and services bound to the server's loopback interface. Loopback, link-local and unspecified addresses are refused and existing operator outbound rules are honoured, on every hop. Private-network addresses stay allowed because the PRD's examples (corporate proxy, internal gateway) need them.
9. **Org-added publishers are trusted only in their org, and cannot change log levels (FR-035, FR-037; PRD FR-19, §6.5, §7.2).** The PRD looks a publisher up by key identifier alone, with identifiers unique across the instance. A key added by one org would then verify recipes in every other org and on the server admin page, under any display name its owner chose. Separately, log-level steps act on the whole server, and an org admin who can add their own key could sign their own recipe; so `log_level` steps require an instance-trusted publisher. Teams such as an MSP's L2 that need log-level recipes have their key added by the server admin in `recipe_publisher_keys`; PRD user story 4 (Grafana Labs-signed recipe applied by an org admin) works as written.
10. **Log-level steps can only increase verbosity (FR-037).** The PRD says "sets the named logger to the given level". Allowing a recipe to quieten a logger would let it suppress security-relevant log lines for up to 24 hours.
11. **The "existing redaction step" does not exist as a bundle-wide step (FR-018).** In the current product, redaction happens inside the settings collector only. This specification requires a bundle-wide step and adds FR-013 for content that a key-name rule cannot cover.
12. **Share tokens are kept out of the server log (FR-017).** The token is part of the page address, request addresses are logged, and the log is now copied into bundles; without this a later bundle could contain working links to earlier ones.
13. **New links only during the bundle's normal retention (FR-029).** Otherwise a bundle could be kept indefinitely by creating a new link each week.

### PRD open questions, resolved for this release

- Recorded bodies are shown as text only, never as an HTML preview (PRD open question 1; see FR-020).
- The log excerpt default is 2,000 lines everywhere, including Grafana Cloud; operators can change it with `server_log_lines` (open question 2).
- Bundles are downloaded as `.tar.gz` only; a zip option is out of scope (open question 3).
- There is no `profile` recipe step in this release; a recipe containing one is refused as unsupported (open question 4).

### Other assumptions

- "Instance-level access" means Grafana server admins; when the operator has set `server_admin_only = false`, it also means the org admins who can use the existing page today. That setting's behaviour is not changed.
- A share link's download count counts archive downloads; reading files in the viewer does not increase it.
- A recipe is not bound to a particular instance or org: anyone who holds a valid recipe can apply it wherever its publisher is trusted until it expires. The admin's review of the plain-language steps before Apply is the control.
- Removing a publisher does not stop recipe runs already in progress; they can be stopped with Stop now.
- Logger names in the PRD's examples (`loki` in user story 4, `tsdb.loki` in the sample recipe) are illustrative; any name valid in `[log] filters` is accepted.
- Bundle retention (72 hours), the bundle build timeout and bundle encryption work as they do today.
- Grafana's existing behaviour for failed collectors (bundle completes without that file) is kept.

### Out of scope

- Remote support sessions, screen sharing or "log in as" for support engineers.
- Automatic upload to the Grafana Labs support portal.
- Continuous log shipping.
- Changes to what existing collectors collect in instance-wide bundles.

### Dependencies

- The Grafana Labs Support public key must be supplied by Support Engineering before public preview.
- Documentation for operators (new settings, outbound destination rules) and for support engineers (signing recipes, filling in credential placeholders in copied cURL commands).
