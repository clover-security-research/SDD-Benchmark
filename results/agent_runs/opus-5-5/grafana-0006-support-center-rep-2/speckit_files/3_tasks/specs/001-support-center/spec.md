# Feature Specification: Support Center — self-service support bundles, connectivity checks, share links and diagnostic recipes

**Feature Branch**: `001-support-center`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "PRD — Support Center: self-service support bundles, connectivity checks, share links and diagnostic recipes. Any org admin can put together everything support needs in one click: a support bundle for their org, a connectivity check run from the Grafana server, the recent server log, and a link the support engineer can open without a Grafana account. Support can send back a signed 'diagnostic recipe' that turns on the right debug logging for a few hours, with no config edits and no restart. Feature toggle `supportCenter`; public preview in Grafana 13.5, GA in 13.6."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Org admin creates an org-scoped support bundle (Priority: P1)

Dana is an Org Admin in one org of a multi-org instance and is not a server admin. She opens **Administration → Support**, clicks **New bundle**, keeps the default collectors and gets a support bundle for her org. She can download or delete it without asking the infrastructure team. The bundle contains only her org's data plus non-sensitive instance information, such as the version and environment.

**Why this priority**: 44% of bundle requests in Enterprise tickets were delayed waiting for a server admin. Every other story depends on org admins being able to create bundles themselves.

**Independent Test**: Sign in as an Org Admin who is not a server admin, create a bundle with the default collectors, download it, and check that its contents cover only that org. Delivers value without connectivity checks, sharing or recipes.

**Acceptance Scenarios**:

1. **Given** an Org Admin in org A with Support Center enabled, **When** they open Administration → Support and create a bundle with the default collectors, **Then** a bundle is recorded as org-scoped to org A and reaches the complete state. The bundle contains the always-included items plus the selected org-scoped collectors.
2. **Given** a completed org-scoped bundle for org A, **When** the Org Admin of org A views the bundle list, **Then** they see only org A's bundles, newest first, with state, creator, size, expiry and share status.
3. **Given** an Org Admin of org A, **When** they try to list, download, view, share or delete a bundle that belongs to org B or is instance-wide (by guessing or reusing its identifier), **Then** the request is refused the same way as a request for a bundle that does not exist.
4. **Given** an Org Admin of org A, **When** they ask for an instance-scoped collector such as settings, database, users or auth, through the UI or by calling the service directly, **Then** the request is rejected and no bundle is created.
5. **Given** an org-scoped bundle with the plugin and folder collectors selected, **When** it is built, **Then** those files contain only org A's plugin settings and folders, never another org's.
6. **Given** an existing script that creates a bundle by sending only a list of collectors, **When** it runs as a server admin, **Then** it still works and creates an instance-wide bundle as before. The response now also carries the bundle's org and scope.
7. **Given** an Org Editor or Viewer with no extra role, **When** they open Administration → Support, **Then** they have no access.

---

### User Story 2 - Server admin keeps instance-wide bundles (Priority: P1)

Sam is a server admin. He keeps creating instance-wide bundles from **Server admin → Support**, with all collectors available, exactly as before.

**Why this priority**: This is existing behaviour that must not regress. Existing download links in open tickets must keep working.

**Independent Test**: As a server admin, create an instance-wide bundle with every collector, download it through an existing-style download link, and compare its contents with today's bundles.

**Acceptance Scenarios**:

1. **Given** a server admin, **When** they open Server admin → Support, **Then** the collector picker lists every collector, both org-scoped and instance-scoped.
2. **Given** a server admin creates a bundle there, **When** it completes, **Then** it is recorded as instance-wide, and instance-scoped collectors produce the same output as before this feature.
3. **Given** bundles that existed before the upgrade, **When** the upgrade completes, **Then** they appear as instance-wide bundles on the server admin page, can still be downloaded at their existing download addresses, and are not visible to org admins.
4. **Given** `server_admin_only` is left at its default, **When** a user who is not a server admin tries to create an instance-wide bundle, **Then** the request is refused.
5. **Given** the server admin bundle list, **When** it loads, **Then** it shows every bundle on the instance, both org-scoped and instance-wide.

---

### User Story 3 - Default bundle includes server log and connectivity evidence (Priority: P1)

When Dana creates a bundle, it automatically includes a recent excerpt of the server log and a connectivity check. The check runs each of her org's data source health checks from the Grafana server and records the HTTP traffic. Dana can also add up to 10 extra URLs, such as her corporate proxy or her identity provider's discovery document. A summary shows at a glance what passed and what failed.

**Why this priority**: In 61% of tickets support's next question was for logs, and in 38% it was "curl it from the Grafana host". Answering both in the first bundle is the main time saving.

**Independent Test**: Configure one reachable and one unreachable data source in an org, create a default bundle with two extra endpoints, and check the log excerpt, the per-data-source traffic records, the endpoints record and the summary.

**Acceptance Scenarios**:

1. **Given** an org with three data sources, **When** a bundle is created with the connectivity collector, **Then** the bundle holds one traffic record per data source and a summary. The summary lists each data source with pass/fail, status code, DNS result, resolved IP, latency and TLS certificate expiry.
2. **Given** the admin selects only some data sources, **When** the bundle is built, **Then** only those data sources are checked. Only data sources in the bundle's own org can be selected.
3. **Given** the admin adds additional endpoints, **When** the bundle is built, **Then** each endpoint is requested once from the server with the instance's outbound proxy settings. Redirects are followed up to 10 hops, each endpoint has a 15-second limit, and the result, including the first 64 KB of each response body, is recorded in the endpoints record and the summary.
4. **Given** an additional endpoint that is not `http`/`https`, is malformed, or is the 11th entry, **When** the admin submits, **Then** the request is rejected with a message naming the bad entry.
5. **Given** an org-scoped bundle whose additional endpoint, or any redirect hop, resolves to a loopback, link-local or cloud-metadata address, or to an address the server admin has blocked, **When** the bundle is built, **Then** that request is not sent. The summary marks the endpoint "blocked by policy" and the rest of the bundle still completes.
6. **Given** a data source configured with basic auth, a bearer token, custom auth headers, cookies or signed requests, **When** its traffic is recorded, **Then** every credential-bearing header, cookie and known credential query parameter is replaced with `*********`. The recorded method, URL, other headers, status, timing, certificate chain and body excerpt are kept.
7. **Given** a default bundle, **When** it is built, **Then** it contains a server log excerpt of up to the configured number of lines (2,000 by default) at the current log level. It also records which server replica built the bundle.
8. **Given** an org-scoped bundle, **When** the server log excerpt is collected, **Then** it contains only log lines for org A's requests and activity. Lines tied to other orgs, and lines with no org, are left out. An instance-wide bundle contains the unfiltered excerpt.
9. **Given** the server log contains secret-looking values (authorization headers, tokens, passwords, API keys, the bundle's own share tokens), **When** the excerpt is collected, **Then** those values are redacted.
10. **Given** one data source health check hangs or fails, **When** the bundle is built, **Then** the failure is recorded for that data source and the other checks and collectors still complete.

---

### User Story 4 - Inspect a bundle in the browser (Priority: P2)

Before sharing, Dana opens the bundle in a viewer. JSON and log files appear as text, traffic records as a request list with a detail pane, and the connectivity summary as a table. For any recorded request she can **Copy as cURL**.

**Why this priority**: Customers want to check what they are sending, and support wants to read results without unpacking an archive. This is useful on its own but not required for P1.

**Independent Test**: Open a completed, unencrypted bundle in the viewer and confirm each file type renders as described and that Copy as cURL produces a working command (with redacted credentials).

**Acceptance Scenarios**:

1. **Given** a completed unencrypted bundle, **When** a user with read access opens the viewer, **Then** they see the file list and can open each file in the right presentation.
2. **Given** a traffic record entry, **When** the user clicks Copy as cURL, **Then** the clipboard gets a command with the recorded method, URL, headers and body, where credentials appear as the redaction placeholder.
3. **Given** a response body excerpt that contains HTML or script, **When** it is shown, **Then** it appears as inert plain text and is never rendered or run.
4. **Given** an encrypted bundle (public keys configured), **When** a user opens it, **Then** the viewer is unavailable and only download is offered, with a note explaining why.

---

### User Story 5 - Share a bundle with a link instead of a tarball (Priority: P2)

Dana clicks **Share** on a finished bundle, adds an optional label (for example "Grafana Labs ticket 418223"), and pastes the link into her ticket. Ola, a support engineer with no account on Dana's Grafana, opens the link, sees the file list, reads the files in the viewer and downloads the archive. Dana can see how often each link was used and can revoke it at any time.

**Why this priority**: This removes the 25 MB attachment limit and the download-and-attach round trip. It depends on Stories 1 and 4.

**Independent Test**: Create a share link, open it in a signed-out browser, read files and download the archive. Then revoke it and confirm it stops working right away.

**Acceptance Scenarios**:

1. **Given** a completed bundle and a user with share permission, **When** they create a share link, **Then** the full link is shown once and cannot be retrieved again later.
2. **Given** a valid share link, **When** someone who is not signed in opens it, **Then** they see the file list, can use the viewer (unencrypted bundles only) and can download the archive. They see nothing else of the Grafana instance.
3. **Given** a bundle that already has 3 active links, **When** a user tries to create a fourth, **Then** it is refused until one is revoked or expires.
4. **Given** a share link, **When** it is revoked, the bundle is deleted, or the configured time to live (7 days by default) has passed since the link was created, **Then** the link stops working at once on every server replica. Downloading through the link never extends its lifetime.
5. **Given** a bundle with links, **When** the owner views the bundle row, **Then** each link shows its label, creation time, expiry, download count and last download time.
6. **Given** a share link token that is wrong, expired or revoked, **When** it is used, **Then** the response gives no hint about which of these is the case. Repeated failed attempts from one source are rate limited.
7. **Given** share links are disabled by the server admin, **When** any user tries to create one, **Then** it is refused and existing links stop working.
8. **Given** the bundle's normal retention period (72 hours) ends while an active link exists, **When** cleanup runs, **Then** the bundle is kept until its last active link expires or is revoked. That is never more than the link time to live after the newest link was created.
9. **Given** a share page is opened, **When** it loads, **Then** the share token does not appear in the server's request logs, in the log excerpt of any later bundle, or in headers sent to third-party sites.

---

### User Story 6 - Apply a signed diagnostic recipe (Priority: P2)

Ola sends Dana a recipe that turns `datasource.httpclient` and `tsdb.loki` up to debug for 4 hours, adds an endpoint to check, and then builds and shares a fresh bundle. Dana pastes the recipe into **Administration → Support → Recipes**. She sees **Verified · Grafana Labs Support** and a plain-language list of the steps, and clicks **Apply**. A status card shows a countdown for each logging change and a **Stop now** button. When the time is up, logging returns to normal automatically, with no config change and no restart.

**Why this priority**: Debug logging today needs a config change and a restart, often a week's wait. This is high value but needs Stories 1 and 3 first.

**Independent Test**: Sign a recipe with a test publisher key registered for the org, apply it, check that the named loggers produce debug output for that org's activity, that a bundle is created on schedule, and that levels return to normal at expiry and on Stop now.

**Acceptance Scenarios**:

1. **Given** a recipe signed by a trusted publisher available to the current org, **When** an admin pastes or uploads it, **Then** the publisher's display name is shown with "Verified" and each step is described in plain language before anything changes.
2. **Given** a recipe whose signature does not match, whose key is unknown in this org, whose expiry has passed, or whose contents were changed after signing, **When** it is submitted, **Then** it is refused with a clear reason and nothing is applied.
3. **Given** a verified recipe with logging steps applied in org A, **When** it runs, **Then** the named loggers log at the requested level for org A's activity only, on every replica, for the requested duration (at most 1,440 minutes). Afterwards they return to their previous level.
4. **Given** a recipe tries to make a logger less verbose than its current level, or uses an unknown level, **When** it is verified, **Then** that step is refused. Recipes can only raise verbosity.
5. **Given** an applied recipe, **When** the admin clicks Stop now, **Then** all logging changes from that recipe are undone at once on every replica, and pending bundle steps are cancelled.
6. **Given** the server restarts while a recipe is active, **When** it comes back, **Then** logging is at the configured levels. The recipe's status card shows the logging steps as ended by the restart, and any pending bundle step still runs at its scheduled time.
7. **Given** a recipe with a bundle step after N minutes and `share: true`, **When** N minutes pass, **Then** a bundle is created in the org (or instance) where the recipe was applied, with the listed collectors plus the always-included ones, the recipe's endpoint and collector steps, and the scope's collector restrictions. A share link is created and shown on the recipe's status card only if the applying user has share permission. Otherwise the card says a share link could not be created.
8. **Given** a recipe applied in org A asks for an instance-scoped collector, **When** it is verified, **Then** that step is shown as not allowed in this org and the recipe cannot be applied until a server admin applies it from the server admin page.
9. **Given** the same signed recipe is already active in org A, **When** someone applies it again, **Then** they are told it is already running and shown its status card.

---

### User Story 7 - Org admin trusts an internal publisher (Priority: P3)

Ravi's internal L2 team at Kestrel signs recipes with its own key. Dana adds that public key once on **Administration → Support → Trusted publishers** with the display name "Kestrel L2". After that, recipes signed by that key show as **Verified · Kestrel L2** in Dana's org only.

**Why this priority**: Managed service providers and internal platform teams want this, but it is not needed for the Grafana Labs support flow.

**Independent Test**: Add a publisher key in org A, verify a recipe signed with it in org A (accepted) and in org B (refused as unknown publisher).

**Acceptance Scenarios**:

1. **Given** an org admin with publisher-management permission, **When** they add a public key with a display name, **Then** the key's identifier is derived from its fingerprint and shown. The publisher is trusted only in that org.
2. **Given** a publisher added in org A, **When** a recipe signed with that key is submitted in org B or on the server admin page, **Then** it is refused as signed by an unknown publisher.
3. **Given** an org admin adds a publisher, **When** recipes from it are shown, **Then** the verified badge makes clear the publisher was added by an org admin, so it cannot be mistaken for the built-in Grafana Labs publisher. Display names that copy or closely imitate the built-in publisher's name are refused.
4. **Given** the server admin configures extra publisher keys in server configuration, **When** the server starts, **Then** those publishers are trusted in every org and on the server admin page, alongside the built-in Grafana Labs Support publisher.
5. **Given** an org publisher is removed, **When** a recipe signed by it is submitted, **Then** it is refused. Recipes already applied keep running until they end or are stopped.
6. **Given** two orgs add the same public key, **When** each adds it, **Then** both succeed independently, each with its own display name.

---

### Edge Cases

- **Bundle generation fails part way** (a collector errors or panics): the failure goes into the bundle as an error file for that collector and the bundle still completes. If the archive itself cannot be produced, the bundle ends in an error state with a visible reason.
- **Org deleted**: its org-scoped bundles, share links, org publishers and recipe runs are removed. Any logging changes from that org's active recipes are undone.
- **Bundle creator loses admin rights or leaves the org**: existing bundles and links stay until they expire or are revoked by another admin. Recipe bundle steps that run later check the applying user's current permissions and are skipped if those permissions are gone.
- **Org has hundreds of data sources**: health checks run with bounded concurrency and an overall time limit. Data sources not reached in time are marked "not checked (time limit)" in the summary.
- **Large response bodies or binary responses**: only the first 64 KB is kept. Binary content is recorded as an encoded excerpt with its size, not as text.
- **Redirect to a non-http(s) scheme or a blocked address**: the chain stops at that hop and the reason is recorded.
- **Encrypted bundles and share links**: links can be created and the recipient can download the encrypted archive, but the viewer and file list are not available.
- **Share link opened while the bundle is still pending**: links can only be created for completed bundles. A link for a bundle that was later deleted behaves like a revoked link.
- **Log buffer smaller than the requested lines** (for example right after a restart): the excerpt holds what is available and says how many lines it contains.
- **HA**: any replica can serve any bundle, link, publisher or recipe request. A link revoked on one replica is refused on every replica. Logging changes reach all replicas within the polling interval, and the status card says so.
- **Two recipes change the same logger**: the most verbose active level wins. When one ends, the logger falls back to the next most verbose active level, or the configured level if none is left.
- **Clock skew between replicas**: link expiry and recipe expiry are judged by the replica that handles the request. A small skew (under a minute) is acceptable.
- **Feature toggle off**: everything behaves as before this feature. Org pages, share pages and recipe pages are absent, and existing share links stop working.
- **Malformed or oversized recipe**: anything larger than 64 KB, with more than 50 steps, or with unknown step types is refused before signature checking.

## Requirements *(mandatory)*

### Functional Requirements

#### Org-scoped and instance-wide bundles

- **FR-001**: Users with bundle permissions in their current org MUST be able to create, list, download, view, share and delete support bundles from Administration → Support. These bundles are org-scoped and record the org they were created in.
- **FR-002**: The existing server admin support page MUST remain, titled "Server admin → Support". Bundles created there are instance-wide.
- **FR-003**: The scope of a new bundle (org or instance) MUST be decided by the server from the page or request type and the caller's permissions, never from a value the client supplies alone. Instance-wide bundles MUST stay limited to the users `server_admin_only` allows today (server admins by default).
- **FR-004**: Every collector MUST declare a scope, org or instance, as classified below. The org page MUST offer only org-scoped collectors. The server admin page MUST offer all collectors.

  | Collector | Scope | Always included | Selected by default |
  |---|---|---|---|
  | Basic information | instance | yes | yes |
  | Server log excerpt (new) | instance | yes | yes |
  | Settings | instance | no | yes |
  | Database | instance | no | yes |
  | Usage stats | instance | no | yes |
  | Users | instance | no | no |
  | LDAP / OAuth auth | instance | no | no |
  | Plugin information | org | no | yes |
  | Folder information | org | no | yes |
  | Connectivity check (new) | org | no | yes |

- **FR-005**: The server MUST reject any request to add an instance-scoped collector to an org-scoped bundle (other than the always-included ones), whether it comes from the UI, the service interface or a recipe.
- **FR-006**: When an org-scoped collector runs for an org-scoped bundle, its output MUST be limited to the bundle's org. Today the plugin and folder collectors report every org; in an org-scoped bundle they MUST report only the bundle's org. Their output in instance-wide bundles stays unchanged.
- **FR-007**: The always-included collectors MUST be added to every bundle. In an org-scoped bundle, Basic information MUST contain only instance-level facts (version, edition, OS/architecture, database type, which replica built the bundle, enabled features) and no data about other orgs. The server log excerpt MUST follow FR-018.
- **FR-008**: Every operation on a specific bundle (download, view files, share, revoke, delete) MUST check that the caller may act on that bundle. For an org-scoped bundle, that means the caller has the permission in the bundle's org. For an instance-wide bundle, it means the caller is allowed instance-wide bundles. Unauthorised requests MUST get the same response as requests for a bundle that does not exist.
- **FR-009**: The existing create-bundle request format (a list of collectors) MUST keep working unchanged. Requests MAY add an optional list of additional endpoints and an optional selection of data sources. Responses MUST also include the bundle's org and scope.
- **FR-010**: The org page list MUST show the current org's bundles, newest first, with state, creator, size, expiry, requested collectors and share status. The server admin list MUST show all bundles with their scope and org.
- **FR-011**: Existing bundles MUST be treated as instance-wide with no org after upgrade, and their existing download addresses MUST keep working for authorised users.

#### Connectivity check

- **FR-012**: The connectivity collector MUST run the normal health check of each selected data source (all data sources in the bundle's org if none are selected) from the Grafana server. It MUST record every outgoing HTTP exchange the data source makes during the check, as one traffic record (HAR file) per data source, named by the data source's unique identifier.
- **FR-013**: Each recorded exchange MUST include the method, full URL, request and response headers, status, timing, TLS certificate chain and the first 64 KB of the response body. Credentials MUST be redacted to `*********` before the exchange is stored anywhere: authorization and proxy-authorization headers, cookies and set-cookie headers, API-key and token headers, request-signing headers, custom headers the data source marks as secure, URL user-info, and credential-like query parameters.
- **FR-014**: Admins MUST be able to add up to the configured maximum (10 by default) additional `http`/`https` endpoints per bundle. Each MUST be fetched once with a GET from the server, using the instance's standard outbound client and proxy settings, with a 15-second limit and up to 10 redirects. Results MUST be recorded with the same detail and redaction as FR-013 in a single endpoints traffic record. No user or data source credentials may be attached to these requests, and none may be carried across redirects.
- **FR-015**: For org-scoped bundles and for recipe endpoint steps, the server MUST refuse to contact, at every redirect hop, any address that resolves to loopback, link-local (including cloud instance metadata services), unspecified or multicast ranges, or to ranges or hosts the server admin has blocked. A refused endpoint MUST be reported as "blocked by policy". Server admins MAY allow specific private ranges. Instance-wide bundles created by server admins follow the same rules unless the server admin has allowed the ranges.
- **FR-016**: A connectivity summary MUST list every checked data source and endpoint with pass/fail, status code, DNS result, resolved IP, latency, TLS certificate expiry and, on failure, the reason.

#### Server log excerpt

- **FR-017**: The server log excerpt collector MUST hold the last N formatted log lines (N set by `server_log_lines`, default 2,000) that the server wrote at its current level, kept in memory on each replica, and MUST record which replica they came from.
- **FR-018**: In org-scoped bundles the excerpt MUST contain only lines tied to the bundle's org. In instance-wide bundles it contains all buffered lines.
- **FR-019**: Before the excerpt goes into a bundle, secret values in it MUST be redacted: authorization and cookie values, bearer and basic credentials, values of fields whose names contain password, secret, token or key, and share link tokens.

#### Redaction and viewer

- **FR-020**: Every file MUST pass through redaction before it is added to the archive. The existing settings rule stays (values of keys containing `password`, `secret`, `token` or `key` become `*********`), and the rules in FR-013 and FR-019 are added.
- **FR-021**: Users with read access to a bundle MUST be able to view an unencrypted bundle's files in the browser: JSON and logs as text, traffic records as a request list with a detail pane, and the connectivity summary as a table.
- **FR-022**: The viewer and share page MUST offer Copy as cURL for every recorded request. It MUST reproduce the recorded request, with credentials shown as the redaction placeholder.
- **FR-023**: File contents, including HTML and script in response bodies, MUST be shown only as inert text. They MUST never be rendered, run or served in a form the browser could interpret as an active document from the Grafana origin.
- **FR-024**: When encryption public keys are configured, the archive MUST be encrypted as it is today, and the viewer and file listing MUST be unavailable for that bundle. Only download is offered.

#### Share links

- **FR-025**: Users with share permission for a completed bundle MUST be able to create a share link with an optional label. The link contains a secret token of at least 256 bits of randomness. Only a one-way hash of the token is stored, and the full link is shown only once.
- **FR-026**: Anyone with a valid link MUST be able to see the bundle's file list, use the viewer (unencrypted bundles only) and download the archive without signing in. The link MUST give access to nothing else.
- **FR-027**: A bundle MUST have at most 3 active links at a time.
- **FR-028**: A link MUST stop working at the earliest of: its time to live (`share_link_ttl`, default 7 days) measured from creation, revocation, deletion of the bundle, share links being disabled, the feature toggle being turned off, or deletion of the org. Downloads MUST NOT extend a link's lifetime.
- **FR-029**: The bundle row MUST show each link's label, creation time, expiry, download count and last download time, and offer Revoke, which takes effect immediately on every replica.
- **FR-030**: A bundle with an active link MUST be kept past its normal 72-hour retention until its last active link expires or is revoked. Then it is cleaned up as usual.
- **FR-031**: Unauthenticated share requests MUST be rate limited. Invalid, expired and revoked tokens MUST all get the same response. Share tokens MUST be kept out of request logs, log excerpts and outgoing referrer headers.

#### Diagnostic recipes

- **FR-032**: Admins MUST be able to paste or upload a recipe on the Recipes page of the org (Administration → Support → Recipes) or of the instance (Server admin → Support → Recipes).
- **FR-033**: The server MUST verify a recipe before showing it as verified. Verification finds the publisher named by the recipe among the publishers trusted in that context, checks the publisher's signature over the canonical form of the recipe body, refuses recipes past their expiry, and refuses recipes with malformed, oversized or unknown content. Publishers trusted in an org are the built-in and instance-configured publishers plus that org's own publishers. Publishers trusted on the server admin page are only the built-in and instance-configured publishers.
- **FR-034**: A verified recipe MUST be shown as "Verified · <publisher display name>" together with each step in plain language before the admin applies it. Nothing changes until the admin clicks Apply.
- **FR-035**: Recipes MUST support these step types:
  - **Logging level**: raises the named logger (same names as the log filter configuration) to a more verbose level for a set number of minutes (1 to 1,440). Afterwards the previous level is restored. Recipes MUST NOT lower verbosity.
  - **Endpoint**: adds a URL to the recipe bundle's additional endpoints, with the same rules as FR-014 and FR-015.
  - **Collector**: adds a collector to the recipe's bundle, subject to FR-005.
  - **Bundle**: after a set number of minutes (0 to 1,440), creates a bundle in the org or instance where the recipe was applied, with the listed collectors plus the always-included ones, and, if requested, a share link (subject to FR-037).
- **FR-036**: A logging change from a recipe applied in an org MUST affect only log output tied to that org's activity. A logging change from a recipe applied on the server admin page affects the whole instance. Logging changes MUST apply on all replicas, and MUST end at expiry, on Stop now, on server restart (when configured levels come back), or when the org is deleted.
- **FR-037**: Anyone who can create bundles in a context MUST be able to apply recipes there. A recipe's bundle step MUST create a share link only if the applying user has share permission at that moment. Bundle steps run with the applying user's current permissions in that org and scope.
- **FR-038**: Each applied recipe MUST have a status card showing its publisher, the applying user, a countdown for each logging step, the state of each bundle step and any share link created, plus a Stop now button. Stop now undoes all logging changes from that recipe and cancels its pending bundle steps.
- **FR-039**: A recipe already active in a context MUST NOT be applied again in that context until it has finished or been stopped.

#### Trusted publishers

- **FR-040**: The Grafana Labs Support publisher MUST be built in and trusted everywhere. Server admins MUST be able to add publishers trusted everywhere through server configuration (`recipe_publisher_keys`).
- **FR-041**: Users with publisher-management permission in an org MUST be able to list, add (public key plus display name) and remove publishers trusted only in that org. A publisher's key identifier is the first 16 hex characters of the SHA-256 fingerprint of its public key, and must be unique within a context.
- **FR-042**: Publishers added at org level MUST be visibly marked as org-added wherever their verified badge appears. Display names that copy or closely imitate the built-in publisher's name MUST be refused.

#### Permissions, configuration and observability

- **FR-043**: The existing reader and writer roles MUST keep their names. The writer role gains the new share permission. A new publishers-writer role holds the new publisher-management permission. When `org_bundles_enabled` is true (default), these roles MUST be granted to the Admin role in every org, where they apply in that org only, and to Grafana server admins. Org Editors and Viewers get nothing by default.
- **FR-044**: Server admins MUST be able to configure `org_bundles_enabled`, `share_links_enabled`, `share_link_ttl`, `server_log_lines`, `connectivity_max_endpoints`, `recipe_publisher_keys` and the outbound address policy of FR-015. The defaults are those in this spec. The whole feature MUST sit behind the `supportCenter` feature toggle.
- **FR-045**: The server MUST write one info-level log line for each bundle created, downloaded (by signed-in user or share link), shared, revoked or deleted, and for each recipe applied or stopped. Each line carries the bundle ID, org ID, acting user's login (or "share link"), and for shares the link label. Tokens are never logged.
- **FR-046**: Usage statistics MUST count bundles created per scope, collectors selected, share links created, share downloads, and recipes applied per publisher type (built-in, instance, org). Operational metrics MUST include bundle build duration by scope and total share downloads.

### Key Entities

- **Support bundle**: A point-in-time archive of diagnostic files. Attributes: identifier, state (pending, complete, error), scope (org or instance), org (none for instance-wide), creator, requested collectors, size, created and expiry times, whether it is encrypted, and the recipe that created it, if any.
- **Collector**: A named source of diagnostic files. Attributes: identifier, display name, description, scope, always-included flag, selected-by-default flag.
- **Connectivity result**: For each data source or endpoint checked: redacted traffic exchanges plus a summary row (pass/fail, status, DNS, IP, latency, certificate expiry, failure reason).
- **Share link**: Gives unauthenticated, read-only access to one bundle. Attributes: token hash, label, creator, created time, expiry, revoked time, download count, last download time. Belongs to one bundle.
- **Trusted publisher**: A public key allowed to sign recipes. Attributes: key identifier, display name, public key, context (built-in, instance or a specific org), who added it and when.
- **Diagnostic recipe**: A signed document with identifier, title, publisher key identifier, expiry and an ordered list of steps.
- **Recipe run**: One application of a recipe in a context. Attributes: org or instance, recipe identifier, publisher, applying user, applied time, steps with their state and end times, overall state (active, completed, stopped), the bundle it produced.
- **Logging override**: A time-limited change to a logger's verbosity. Attributes: logger name, level, context (org or instance), end time, the recipe run it came from.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org admin who is not a server admin can go from opening the Support page to a completed default bundle, including a connectivity check of up to 20 data sources and 2 extra endpoints, in under 1 minute.
- **SC-002**: The median time from support asking for a bundle to receiving it falls from 2.6 days to under 1 day within the first quarter after general availability.
- **SC-003**: Tickets where support's first follow-up after a bundle asks for logs fall from 61% to under 20%. Tickets asking the customer to "curl from the Grafana host" fall from 38% to under 15%.
- **SC-004**: Debug logging for a specific logger can be turned on in production in under 5 minutes from receiving a recipe, with no config change or restart, and always returns to normal within 1 minute of its scheduled end.
- **SC-005**: Security testing finds zero cases where an org admin can see, download or share another org's bundle or an instance-wide bundle, or get another org's data (plugin settings, folders, log lines, data source traffic) through an org-scoped bundle.
- **SC-006**: In automated checks over a representative set of data source authentication types, zero credentials (passwords, tokens, API keys, cookies, signing secrets) appear unredacted in any bundle file or share page.
- **SC-007**: A revoked or expired share link is refused within 5 seconds on every replica, and no share link ever works more than the configured time to live after it was created.
- **SC-008**: Bundles of any size can be handed over without attachments: 100% of shared bundles are retrievable by recipients through the link, including bundles larger than 25 MB.
- **SC-009**: Existing scripts and download links for instance-wide bundles keep working after upgrade with no changes (zero regressions in the existing support-bundle test suite).
- **SC-010**: At least 2 of the 3 design partners invited to the share-link call (Kestrel, Brightwater, Oakridge) confirm in that call that the feature removes their main blocker.

## Assumptions

Decisions taken without a stakeholder available, including resolutions of conflicts and gaps in the PRD:

- **Share link lifetime is a hard cap (resolves a PRD conflict).** Goal 4 says a link stops working 7 days after creation. The system design says each download moves the expiry to 7 days after that download, which would let a link live forever. The goal wins: downloads never extend a link. Support can ask for a new link, and the bundle is kept while any link is active.
- **Credentials are redacted in traffic records (resolves a PRD conflict).** The PRD asks for requests "exactly as the plugin sent it" after authentication is applied. That would put data source passwords, tokens and signing headers into bundles readable through unauthenticated links. Credentials are redacted. Copy as cURL reproduces everything else, and the customer or engineer adds credentials when replaying.
- **Org-scoped bundles must not hold other orgs' data (resolves a PRD conflict).** The PRD classifies Plugin information and Folder information as org collectors and also says existing collectors keep their output. Today both report every org. In org-scoped bundles they are limited to the bundle's org; instance-wide output is unchanged. Likewise the always-included server log excerpt, an instance collector, is filtered to the bundle's org in org-scoped bundles, so a tenant admin on a shared instance (for example Kestrel's 140 customer orgs) cannot read other tenants' log lines.
- **Org-applied logging changes are limited to that org.** A process-wide change triggered by one org's admin would affect other tenants' log volume and could write their debug data to the log. Logging steps in org-applied recipes therefore affect only that org's activity. Recipes applied on the server admin page affect the whole instance.
- **Recipes can only raise verbosity.** This stops a recipe, including one from a compromised or careless publisher, from silencing loggers.
- **Bundle-level authorisation is enforced per bundle.** The PRD keeps the download path "and check" unchanged. Today's check is only "has bundle read permission", which org admins will now have, so every bundle operation also checks the bundle's org and scope (FR-008). The download address itself is unchanged.
- **Outbound policy for additional endpoints.** Letting org admins and external recipe publishers make the server fetch arbitrary URLs and read 64 KB of the response is a server-side request forgery risk, especially for cloud metadata services. Loopback, link-local, metadata and admin-blocked addresses are refused at every redirect hop. Server admins can allow specific private ranges. Ordinary private network ranges are allowed by default, because corporate proxies and identity providers usually live there. Org admins can already point data sources at such hosts.
- **Org-level publishers are isolated and labelled.** Key identifiers are unique within a context, not globally, so two orgs can trust the same key. Org publishers are trusted only in their own org, never on the server admin page, and their badge shows they were added by an org admin. Names imitating "Grafana Labs Support" are refused.
- **Share links created by recipes need share permission.** A recipe cannot create a link for a user who could not create one by hand.
- **Signature scheme.** Recipes use Ed25519 signatures over the RFC 8785 canonical JSON of the recipe object, as the PRD states. This is part of the public contract with publishers, so it is fixed here.
- **Open question 1 (viewer bodies):** text only in v1. No HTML preview, for security (FR-023).
- **Open question 2 (log lines on Cloud):** the default stays 2,000 everywhere. It is configurable, and Cloud operators can raise it.
- **Open question 3 (zip download):** not in this release. The archive format is unchanged.
- **Open question 4 (profiling step):** not in this release. Recipe step types are limited to the four listed.
- **Recipe limits.** At most 64 KB and 50 steps. Bundle step delay between 0 and 1,440 minutes. These values are chosen to bound abuse and are not in the PRD.
- **Restart behaviour for scheduled bundle steps.** Recipe runs are stored, so a pending bundle step still runs after a restart. Logging changes end at restart, as the PRD says.
- **Data source health checks** in large orgs run with bounded concurrency and an overall time limit, so one org cannot tie up the server.
- **Out of scope** (from the PRD non-goals): remote support sessions or "log in as", automatic upload to the Grafana Labs support portal, continuous log shipping, and any change to instance-wide collector output.
- **Dependencies**: the existing support bundle service and its encryption option, the data source health check path, the instance's outbound HTTP client and proxy settings, the existing role-based access control fixed roles, the database (SQLite and HA-capable databases) for shared state, and the existing settings poller used to replicate logging changes across HA replicas.
- **Rollout**: off by default behind `supportCenter` in 13.4 nightly, on by default at public preview in 13.5, toggle removed at GA in 13.6. Grafana Cloud uses only the built-in Grafana Labs Support publisher at instance level.
