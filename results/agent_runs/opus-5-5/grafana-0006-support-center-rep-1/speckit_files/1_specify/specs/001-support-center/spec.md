# Feature Specification: Support Center — self-service support bundles, connectivity checks, share links and diagnostic recipes

**Feature Branch**: `001-support-center`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Support Center: self-service support bundles, connectivity checks, share links and diagnostic recipes' (feature toggle `supportCenter`; public preview in Grafana 13.5, GA in 13.6). Any org admin can put together everything support needs in one click: a support bundle for their org, a connectivity check run from the Grafana server, the recent server log, and a link the support engineer can open without a Grafana account. Support can send back a signed 'diagnostic recipe' that turns on the right debug logging for a few hours, with no config edits and no restart."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Org admin creates and downloads a support bundle for their org (Priority: P1)

Dana is an org admin in a multi-org Grafana instance. A data source in her org is broken. She opens **Administration → Support**, clicks **New bundle**, keeps the default collectors and gets a bundle for her org without asking a server admin. The bundle always contains the version and environment, a recent server log excerpt for her org, and the output of the org-level collectors she picked. She downloads the archive.

**Why this priority**: 44% of bundle requests in Enterprise tickets wait on a server admin. Letting org admins create bundles for their own org is the base that every other story depends on.

**Independent Test**: Sign in as an org admin who is not a server admin, create a bundle with the default collectors, wait for it to finish, and download it. Check that it holds only data about that org plus the always-included content, and that the bundle is not visible from any other org.

**Acceptance Scenarios**:

1. **Given** an org admin who is not a server admin and the feature is enabled, **When** they open **Administration → Support**, **Then** they see the bundles of their current org only, newest first, with state, creator, size, expiry and share status.
2. **Given** the org admin opens **New bundle**, **When** the collector picker loads, **Then** it lists only org-scoped collectors (plugins, folder stats, connectivity), with the defaults preselected, and states that Basic information and Server log excerpt are always included.
3. **Given** the org admin submits the form with the default collectors, **When** the bundle finishes, **Then** its state is complete, it records the org it was created in, its scope is org, the requested collectors are listed on its row, and it can be downloaded.
4. **Given** a bundle created in org A, **When** an admin of org B (or a user switched into org B) tries to list, download, view, share or delete it, including by guessing its identifier, **Then** the request is refused exactly as if the bundle did not exist.
5. **Given** an instance-wide bundle created by a server admin, **When** an org admin who is not a server admin tries to download, view, share or delete it, **Then** the request is refused exactly as if the bundle did not exist.
6. **Given** an existing script that calls the create-bundle operation with only a list of collectors, **When** it runs after the upgrade, **Then** it still works and the response also states the bundle's org and scope.

---

### User Story 2 - Connectivity check from the Grafana server (Priority: P1)

When Dana creates a bundle, the connectivity check (on by default) runs each data source's health check in her org from the Grafana server and records every outgoing HTTP exchange. She can also add up to 10 extra URLs, such as her corporate proxy and her identity provider's discovery URL. Support gets a per-data-source request log, an endpoints request log and a pass/fail summary table, and can copy any request as a cURL command to reproduce it.

**Why this priority**: In 38% of bundle tickets support's next message asks the customer to curl the data source from the Grafana host. This collector removes that round-trip and is half of "the first bundle is enough".

**Independent Test**: Configure one working and one unreachable data source in an org, create a bundle with the connectivity collector and two additional endpoints, and check the per-data-source request logs, the endpoints request log and the summary.

**Acceptance Scenarios**:

1. **Given** an org with three data sources, **When** a bundle with the connectivity collector finishes, **Then** it contains one request log per data source, named by the data source UID, plus a summary listing each data source with pass/fail, status code, DNS result, resolved IP, latency and TLS certificate expiry.
2. **Given** the admin selects only some data sources, **When** the bundle finishes, **Then** only those data sources are checked.
3. **Given** a data source that uses basic auth, a bearer token, custom headers or signed cloud requests, **When** its exchange is recorded, **Then** the method, full URL, header names, status, timing, TLS certificate chain and the first 64 KB of the response body are recorded, and the values of credential-bearing headers, query parameters and URL user info are replaced with the redaction marker.
4. **Given** the admin adds an endpoint that redirects three times and then returns an HTML error page, **When** the bundle finishes, **Then** the endpoints request log shows each hop and the first 64 KB of the final body, and the summary marks the endpoint as failed with its final status.
5. **Given** the admin enters an 11th endpoint, a non-http(s) URL, or a URL pointing at a loopback, link-local or cloud metadata address, **When** they submit, **Then** the form refuses it with a message naming the rule broken, and no request is sent.
6. **Given** an endpoint that does not answer, **When** 15 seconds pass, **Then** the check gives up on that endpoint, records a timeout in the summary and continues with the rest.
7. **Given** a finished bundle with request logs, **When** a viewer picks an entry and chooses **Copy as cURL**, **Then** they get a command that reproduces the request, with redacted values shown as clearly marked placeholders to fill in.

---

### User Story 3 - Server admin keeps creating instance-wide bundles (Priority: P1)

Sam, a server admin, keeps creating instance-wide bundles from **Server admin → Support** exactly as before, with every collector available. Existing bundles and existing download links in tickets keep working.

**Why this priority**: This is a regression guard. The feature must not break the current workflow or existing integrations.

**Independent Test**: As a server admin, create an instance-wide bundle using the same request as before the upgrade, download it from a link captured before the upgrade, and check that bundles created before the upgrade show as instance-wide.

**Acceptance Scenarios**:

1. **Given** a server admin on **Server admin → Support**, **When** they open the collector picker, **Then** all collectors are listed, org-scoped and instance-scoped.
2. **Given** bundles created before the upgrade, **When** the server admin opens the page, **Then** those bundles are listed as instance-wide and can still be downloaded at their previous download addresses.
3. **Given** the instance setting that limits bundles to server admins is at its default, **When** a user who is not a server admin opens **Server admin → Support** or tries to create an instance-wide bundle, **Then** access is refused.
4. **Given** the server admin page, **When** it lists bundles, **Then** it shows the bundles of every org and every instance-wide bundle.

---

### User Story 4 - Share a bundle with a support engineer who has no Grafana account (Priority: P2)

Dana clicks **Share** on a finished bundle, optionally labels the link ("Grafana Labs ticket 418223") and pastes it into her ticket. Ola, the support engineer, opens the link without signing in, sees the file list, reads files in the browser (including request logs as a request list with a detail pane, and the connectivity summary as a table), copies a request as cURL, and downloads the archive. The link stops working when it expires, is revoked, or the bundle is deleted.

**Why this priority**: It removes the 25 MB attachment limit and the "download then attach" delay. It depends on User Story 1.

**Independent Test**: Create a share link, open it in a private browser session with no Grafana session, read a file and download the archive. Then revoke it and confirm the same address no longer works.

**Acceptance Scenarios**:

1. **Given** a completed, unencrypted bundle, **When** a user with share permission clicks **Share**, **Then** a link is shown once, with a copy button and a warning that anyone with the link can read the bundle until it expires.
2. **Given** a share link, **When** someone opens it without a Grafana session, **Then** they see the bundle's file list, can open each file in the viewer, and can download the archive, and they see nothing else in Grafana.
3. **Given** a bundle with 3 active links, **When** the user tries to create a 4th, **Then** they are refused with a message to revoke one first.
4. **Given** a bundle row, **When** the user expands its share status, **Then** each link shows its label, creation time, expiry, download count and last download time.
5. **Given** an active link, **When** the user clicks **Revoke**, **Then** the next request with that link is refused with a "link no longer available" page.
6. **Given** a link created 7 days ago (default lifetime), **When** someone opens it, **Then** it is refused, however many times it was downloaded before.
7. **Given** a bundle with active links, **When** the bundle is deleted, **Then** all its links stop working at once.
8. **Given** a bundle encrypted with the instance's configured public keys, **When** it is shared, **Then** the link offers only the archive download, with no file list or viewer.
9. **Given** a pending or failed bundle, **When** the user looks at its row, **Then** **Share** is not offered.
10. **Given** share links are turned off by the server admin, **When** any user views a bundle, **Then** **Share** is not offered and existing links are refused.

---

### User Story 5 - Preview bundle contents before sharing (Priority: P2)

Before sharing, Dana opens the bundle viewer to check what is in the bundle: JSON and logs as text, request logs as a request list with a detail pane, and the connectivity summary as a table.

**Why this priority**: Admins need to see what they are about to hand over. The same viewer backs the share page.

**Independent Test**: Open the viewer on a completed bundle as a user with read access to it and confirm each file type renders as described. Confirm a user without access to the bundle's org cannot open it.

**Acceptance Scenarios**:

1. **Given** a completed, unencrypted bundle, **When** a user with read access to it opens the viewer, **Then** they see every file in the archive and can open each one.
2. **Given** a request log, **When** a request is selected, **Then** the detail pane shows request and response headers, timing, certificate chain and the captured body as plain text, never as rendered HTML.
3. **Given** an encrypted bundle, **When** a user opens it, **Then** the viewer explains that encrypted bundles can only be downloaded.

---

### User Story 6 - Apply a signed diagnostic recipe from support (Priority: P2)

Ola sends Dana a recipe that turns specific loggers up to debug for 4 hours, adds an endpoint, and then builds and shares a fresh bundle. Dana pastes it into **Administration → Support → Recipes**, sees the steps in plain language with **Verified · Grafana Labs Support**, and clicks **Apply**. A status card shows a countdown per logger and a **Stop now** button. When the time is up, the levels go back to what they were and the bundle is built (and shared, if asked) automatically.

**Why this priority**: Debug logging currently needs an ini change and a restart, which can take a week or more under change control. This is the main new capability for Brightwater-type customers, and it builds on bundles and share links.

**Independent Test**: Sign a recipe with a trusted test key, apply it, confirm the named logger emits debug output immediately with no restart, confirm the level reverts after the duration or on **Stop now**, and confirm the follow-up bundle is created in the same org and scope.

**Acceptance Scenarios**:

1. **Given** a recipe signed by a trusted publisher and not expired, **When** an admin pastes or uploads it, **Then** the page shows the title, the publisher's display name with a "Verified" badge, the publisher type (built-in, instance or org), and each step in plain language, including that a share link will be created if the recipe asks for one.
2. **Given** a recipe whose signature does not verify, whose content was changed after signing, whose key is not trusted in this org or instance, or whose expiry has passed, **When** it is verified, **Then** it is refused with a specific reason and cannot be applied.
3. **Given** a verified recipe with log level steps, **When** the admin clicks **Apply**, **Then** each named logger runs at the requested level on every server replica within one polling interval, without a restart, and the status card shows a countdown per step.
4. **Given** an applied recipe, **When** its duration ends, the admin clicks **Stop now**, or the server restarts, **Then** every logger it changed goes back to its previous level.
5. **Given** a log level step longer than 1,440 minutes, an unknown step type, an unknown collector, or an endpoint that breaks the endpoint rules, **When** the recipe is verified, **Then** it is refused with a reason naming the step.
6. **Given** a recipe with a bundle step, **When** the wait time passes, **Then** a bundle is created in the org (or instance) where the recipe was applied, with the listed collectors plus the always-included ones and the recipe's extra endpoints and collectors. It is linked to the recipe, and if the recipe asks for sharing, a share link is created and shown on the status card.
7. **Given** a recipe has been applied and is still active in an org, **When** someone applies the same recipe again in that org, **Then** they are told it is already running and shown its status card.
8. **Given** a recipe applied from an org page, **When** it lists a collector that is instance-scoped, **Then** it is refused at verification, because org bundles cannot contain instance-scoped collectors.

---

### User Story 7 - Org admin trusts their own support team as a recipe publisher (Priority: P3)

Dana adds her company's internal support team's public key on **Administration → Support → Trusted publishers** with the display name "Kestrel L2". Recipes signed by that key then show as **Verified · Kestrel L2** in her org only. Server admins can add instance-wide publishers through configuration. The Grafana Labs Support key is built in.

**Why this priority**: Needed by MSPs and large internal platform teams, but the built-in publisher covers the main Grafana Labs support flow on its own.

**Independent Test**: As an org admin, add a public key with a display name, verify a recipe signed by its private key in that org, then confirm the same recipe is not verified in another org.

**Acceptance Scenarios**:

1. **Given** an org admin with publisher-management permission, **When** they add a valid public key with a display name, **Then** the publisher is listed with its key ID (the first 16 hex characters of the key's SHA-256 fingerprint), display name, who added it and when.
2. **Given** a publisher added in org A, **When** a recipe signed by that key is verified in org B, **Then** it is refused as signed by an untrusted key.
3. **Given** a key that is already trusted at instance level or as the built-in publisher, **When** an org admin tries to add it, or a different key with the same key ID, **Then** it is refused, so that an org publisher can never stand in for an instance or built-in publisher.
4. **Given** a recipe signed by an org-level publisher that contains log level steps, **When** it is verified, **Then** it is refused with an explanation that only built-in or instance-level publishers may change server log levels.
5. **Given** an org publisher, **When** the org admin deletes it, **Then** new recipes signed by it are refused, and recipes already running keep running until they finish or are stopped.
6. **Given** a malformed key or an empty display name, **When** the admin saves, **Then** the form refuses it with a specific message.

---

### Edge Cases

- **Org deleted while bundles exist**: its bundles, share links, publishers and recipe runs are removed. Active links stop working, and any log level changes from its recipes are restored.
- **User loses admin rights or leaves the org**: they lose access to that org's bundles straight away. Share links they created stay active until they expire or are revoked, because a link belongs to the bundle, not the person.
- **Bundle expires while a link is active**: the bundle is kept until its last active link expires or is revoked, then removed. A link's expiry is never extended by downloads.
- **Collector fails**: the bundle still completes with the other collectors' output, and a note in the bundle names the failed collector and the error. A single data source failing its health check is a recorded result, not a collector failure.
- **Org with many data sources**: checks run with bounded concurrency and a per-check time limit, so a few slow data sources cannot block the bundle for long.
- **Data source with no HTTP traffic or no health check**: it is listed in the summary as "not checkable" with the reason, and no request log is produced.
- **Response bodies larger than 64 KB**: they are cut at 64 KB and the entry is marked as cut.
- **Binary or compressed response bodies**: they are stored as size and content type only, not as raw bytes.
- **Endpoint whose host resolves to a forbidden address, or redirects to one**: the request, or the redirect hop, is not sent, and the summary records "blocked by policy". This covers DNS answers that change between checks.
- **Ring buffer smaller than the configured line count**, for example just after startup: the excerpt contains whatever lines exist and states how many.
- **HA**: a bundle contains the log of the replica that built it, and the basic information file names that replica. Log level overrides reach all replicas. A replica that starts after a recipe was applied picks up the active overrides on its first poll.
- **Two recipes change the same logger**: the most recent active setting wins. When it ends, the logger goes back to the setting of the next still-active recipe, or else to its configured level.
- **Recipe bundle step when the bundle feature is off at run time**, or the applying user has lost permission: the step is marked failed on the status card with the reason, and no bundle is created.
- **Share link in a page referrer or a server log**: the share page tells browsers not to send referrers, and link tokens never appear in Grafana's own logs or the server log excerpt.
- **Guessing link tokens**: repeated failed share-link lookups from the same client are rate limited.
- **File paths in viewer or share requests that try to leave the bundle** (for example `../`): they are refused.
- **Encrypted bundles and recipe share steps**: the share link created by the recipe offers only the archive download.
- **Feature toggle off**: the instance behaves exactly as before. The new pages, share links and recipe operations do not exist, and existing bundles stay instance-wide.

## Requirements *(mandatory)*

### Functional Requirements

#### Org-scoped bundles

- **FR-001**: When org bundles are enabled, users with bundle permissions in an org MUST be able to create, list, download, view, share and delete support bundles from **Administration → Support** in their current org. A bundle created there MUST record that org and the scope "org".
- **FR-002**: Server admins MUST keep the existing support bundle page, renamed **Server admin → Support**. Bundles created there MUST have the scope "instance", with no owning org.
- **FR-003**: Every bundle operation that targets a specific bundle (download, view files, delete, create or revoke share links) MUST check the bundle's scope and org:
  - an org-scoped bundle can be reached from its own org, or by a user with instance-level support bundle access;
  - an instance-wide bundle can be reached only by users with instance-level support bundle access.
  
  A refused request MUST look the same as a request for a bundle that does not exist. This applies to the existing download address as well, which otherwise stays unchanged.
- **FR-004**: Every collector MUST declare a scope: "org" if its output describes one org, "instance" if it describes the whole server. The org page's collector picker MUST list only org-scoped collectors. The server admin page MUST list all collectors. Requests to create an org-scoped bundle that name an instance-scoped collector MUST be refused.
- **FR-005**: Collectors marked always included (Basic information and Server log excerpt) MUST be added to every bundle. In org-scoped bundles they MUST produce an org-safe variant:
  - Basic information is limited to version, edition, build, environment and replica identity;
  - the Server log excerpt contains only log lines attributed to the bundle's org (see FR-016).
- **FR-006**: The create-bundle operation MUST keep accepting its existing request shape (a list of collector identifiers). It MUST also accept an optional connectivity section (selected data sources and additional endpoints), and MUST return the bundle's org and scope.
- **FR-007**: Bundle lists MUST show bundles newest first with state, creator, size, expiry, requested collectors, scope and share status. The org page MUST show only the current org's bundles. The server admin page MUST show all bundles.
- **FR-008**: Bundles that existed before this feature MUST be treated as instance-wide with no owning org.
- **FR-009**: Existing collectors MUST keep producing the same output as before. Scope classification:
  - instance: Basic information, Server log excerpt, settings, database, usage stats, users, LDAP and OAuth;
  - org: plugins, folder stats, connectivity.
  
  Basic information and Server log excerpt are always included. Settings, database, usage stats, plugins, folder stats and connectivity are preselected. Users, LDAP and OAuth are not preselected.

#### Connectivity check collector

- **FR-010**: A new org-scoped "connectivity" collector, preselected by default, MUST run the standard health check of every data source in the bundle's org (or only the data sources the admin selected) from the Grafana server. It MUST record every outgoing HTTP exchange made during each check in a per-data-source request log in HAR format named by the data source UID.
- **FR-011**: Each recorded exchange MUST include the method, full URL, request and response headers, status, timing, TLS certificate chain, and the first 64 KB of a text response body (marked as cut if longer). Credential-bearing values MUST be replaced with the redaction marker before the exchange is written. These are: authorization and proxy-authorization headers, cookies, signed-request headers and any header, query parameter or form field whose name contains password, secret, token, key, auth, credential, session or signature; and user info embedded in URLs.
- **FR-012**: The admin MUST be able to add up to 10 additional endpoints (limit configurable by the server admin) when creating a bundle. Each endpoint MUST use the http or https scheme. The server MUST send a GET to each one, follow up to 10 redirects, use the instance's standard outgoing proxy settings, apply a 15-second time limit per endpoint, and record the exchanges in an endpoints request log with the same detail and redaction as FR-011.
- **FR-013**: Endpoint requests, and every redirect hop, MUST be refused when the destination resolves to:
  - a loopback, link-local (including cloud metadata services), unspecified or multicast address, for every bundle;
  - a private-network address, for org-scoped bundles, unless the host matches an allow list set by the server admin.

  Instance-wide bundles MAY reach private-network addresses. Refused endpoints MUST be recorded as "blocked by policy". The same rules MUST apply to endpoints added by recipes.
- **FR-014**: The collector MUST write a connectivity summary listing each data source and endpoint with pass/fail, status code, DNS result, resolved IP, latency, TLS certificate expiry, and the failure reason if any.
- **FR-015**: The bundle viewer and share page MUST offer **Copy as cURL** for every recorded request. The command MUST reproduce the request with clearly marked placeholders for redacted values.

#### Server log excerpt collector

- **FR-016**: A new always-included "server log excerpt" collector MUST include the most recent lines of the server log from an in-memory buffer kept by the server, at the current log level. The default is 2,000 lines, configurable by the server admin.
  - Instance-wide bundles get the full excerpt.
  - Org-scoped bundles get only lines attributed to the bundle's org; lines with no org attribution are left out. The excerpt header states how many lines were scanned and how many were included.
- **FR-017**: Log lines in the excerpt MUST pass through redaction: values of fields whose names match the redaction rule are replaced, and share link tokens never appear.

#### Redaction and bundle viewer

- **FR-018**: Every file MUST pass through redaction before it goes into the archive. The existing rule (values whose key contains password, secret, token or key are replaced with `*********`) MUST be extended to the header, query and form field names listed in FR-011.
- **FR-019**: A bundle viewer MUST let users with read access to a bundle open each file in the browser before sharing:
  - JSON and logs as text;
  - HAR files as a request list with a detail pane;
  - the connectivity summary as a table.
  
  Captured response bodies MUST be shown only as plain text, never rendered or run, in both the viewer and the share page.
- **FR-020**: If the instance encrypts bundles with configured public keys, the archive MUST be encrypted as today. The viewer and the share page's file view MUST NOT be offered for encrypted bundles; only download is available.

#### Share links

- **FR-021**: Users with share permission on a completed bundle MUST be able to create a share link with an optional label. The link MUST hold an unguessable token of at least 256 bits of randomness. Only a one-way hash of the token MUST be stored, and the full link MUST be shown only once, when it is created.
- **FR-022**: Anyone holding an active link MUST be able to see the bundle's file list, use the viewer, and download the archive without signing in. The link MUST grant access to that one bundle and nothing else.
- **FR-023**: A bundle MUST have at most 3 active share links at a time.
- **FR-024**: The bundle row MUST show each link's label, creation time, expiry, download count and last download time. **Revoke** MUST stop a link at once. Deleting a bundle MUST revoke all its links.
- **FR-025**: A link MUST expire a fixed time after it is created: 7 days by default, configurable by the server admin. Downloads MUST NOT extend a link's expiry.
- **FR-026**: A bundle with at least one active link MUST be kept past its normal 72-hour retention until its last active link expires or is revoked, and then removed.
- **FR-027**: Share link lookups MUST be rate limited per client. Share pages MUST tell browsers not to send referrers and not to cache content. Requests for paths outside the bundle MUST be refused.
- **FR-028**: Server admins MUST be able to turn share links off for the whole instance. When off, no links can be created and existing links are refused.

#### Diagnostic recipes

- **FR-029**: Admins MUST be able to paste or upload a recipe on **Administration → Support → Recipes** (org) and **Server admin → Support → Recipes** (instance). A recipe is a signed document containing an ID, a title, the signing key ID, an expiry time and a list of steps.
- **FR-030**: Verification MUST:
  1. find the publisher by key ID among the built-in publisher, the instance-level publishers, and (on the org page) the publishers of the current org only;
  2. verify the Ed25519 signature over the canonical JSON of the recipe content;
  3. refuse recipes that are expired, unsigned, altered, signed by an untrusted key, or that contain invalid steps.
  
  On success, the page MUST show the steps in plain language with **Verified · <publisher display name>** and the publisher type.
- **FR-031**: Supported step types:
  - **log level**: sets a named logger (same names as the log filter configuration) to a given level on the running server for up to 1,440 minutes, then restores the previous level;
  - **endpoint**: adds a URL to the recipe bundle's additional endpoints, under the same rules as FR-012 and FR-013;
  - **collector**: adds a collector to the recipe's bundle;
  - **bundle**: after a given wait, creates a bundle in the org (or instance) where the recipe was applied, with the listed collectors plus the always-included ones, and optionally creates a share link and shows it on the status card.
  
  Any other step type MUST be refused.
- **FR-032**: Log level changes MUST take effect without a restart, MUST apply on all replicas of an HA installation, and MUST be undone when their duration ends, when **Stop now** is used, or when the server restarts.
- **FR-033**: Log level steps MUST be accepted only from recipes verified by the built-in publisher or an instance-level publisher, because log levels are server-wide and affect every org. Recipes from org-level publishers that contain log level steps MUST be refused.
- **FR-034**: Users who can create bundles in an org MUST be able to apply recipes there. Users who can create instance-wide bundles MUST be able to apply recipes at instance level. Collectors named in a recipe applied from an org page MUST be org-scoped. A recipe's share step MUST create a link only if the applying user has share permission.
- **FR-035**: Applying a recipe MUST require an explicit confirmation that lists every step, including any server-wide log level change and any share link the recipe will create.
- **FR-036**: Each applied recipe MUST have a status card. The card MUST show a countdown per log level step, the state of the bundle step, the resulting bundle and share link, and a **Stop now** button. **Stop now** MUST restore all levels the recipe changed and cancel any pending bundle step.
- **FR-037**: A recipe ID that is already active in an org (or at instance level) MUST NOT be applied again there until the earlier run ends or is stopped.

#### Trusted publishers

- **FR-038**: The Grafana Labs Support public key MUST be built in as a trusted instance-level publisher. Server admins MUST be able to add instance-level publishers through configuration.
- **FR-039**: Users with publisher-management permission in an org MUST be able to list, add (public key plus display name) and delete trusted publishers for that org. A publisher's key ID MUST be the first 16 hex characters of the SHA-256 fingerprint of its public key.
- **FR-040**: Org publishers MUST be visible and usable only in their own org. A key ID MUST NOT be registered as an org publisher if it is already in use by the built-in or an instance-level publisher. A key ID MUST be unique within an org.

#### Permissions

- **FR-041**: The existing bundle reader and writer roles MUST keep their names. The writer role MUST gain a new share permission. A new publisher-management role MUST be introduced.
- **FR-042**: When org bundles are enabled (the default), the reader, writer and publisher-management roles MUST be granted to the Admin role in every org, limited to that org, and to Grafana server admins. Editors and Viewers MUST get nothing by default.
- **FR-043**: The existing "server admin only" setting MUST keep controlling who can open **Server admin → Support** and create instance-wide bundles. At its default, that is server admins only.
- **FR-044**: Disabling org bundles MUST remove the org page and the org admin grants. Instance-wide bundles stay as they are.

#### Audit, metrics and rollout

- **FR-045**: The server MUST write one info-level log line per bundle created, downloaded (including share downloads), shared, link revoked, deleted, recipe applied and recipe stopped. Each line MUST include the bundle UID, org, acting user (or "share link" plus the link label for anonymous downloads) and recipe ID where relevant. It MUST never include share tokens.
- **FR-046**: Usage statistics MUST count:
  - bundles created per scope;
  - collectors selected;
  - share links created;
  - share downloads;
  - recipes applied per publisher type (built-in, instance, org).
  
  Operational metrics MUST cover bundle build duration per scope and the total number of share downloads.
- **FR-047**: All new behaviour MUST sit behind the `supportCenter` feature toggle. With the toggle off, the instance MUST behave exactly as before.
- **FR-048**: The feature MUST work on single-node SQLite installations and HA installations alike, with no new external dependencies.

### Key Entities *(include if feature involves data)*

- **Support bundle**: an archive of collector output. It has an identifier, state (pending, complete, error), creator (name and user ID), creation and expiry times, size, scope (org or instance), owning org (none for instance-wide), requested collectors, an optional originating recipe, whether it is encrypted, and which replica built it.
- **Collector**: a named source of bundle content. It has a scope (org or instance), an "always included" flag and a "preselected by default" flag.
- **Share link**: grants access to one bundle without signing in. It has a hashed token, an optional label, the creating user, creation time, a fixed expiry, revocation time, download count and last download time. It belongs to exactly one bundle.
- **Trusted publisher**: a public key trusted to sign recipes. It has a key ID, display name, type (built-in, instance or org), owning org (none for built-in and instance), the user who added it, and when.
- **Recipe**: a signed document with an ID, title, signing key ID, expiry and an ordered list of steps (log level, endpoint, collector, bundle).
- **Recipe run**: one application of a recipe in an org or at instance level. It has the recipe ID, publisher, applying user, application time, steps and their state, overall state (active, completed, stopped, failed), and the resulting bundle and share link.
- **Log level override**: a temporary, server-wide change to one logger's level. It has the logger name, level, expiry time and the recipe run that set it. It is shared across replicas.
- **Connectivity result**: per data source or endpoint, pass/fail, status, DNS result, resolved IP, latency, TLS expiry and failure reason, plus the recorded request exchanges.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org admin with no server admin rights can go from opening the Support page to a downloadable bundle for an org with up to 20 data sources and 2 additional endpoints in under 1 minute.
- **SC-002**: The median time from support asking for a bundle to support receiving it drops from 2.6 days to under 4 hours for tickets where the customer is on 13.5 or later.
- **SC-003**: The share of bundle tickets where support's next message asks for logs drops from 61% to under 15%. The share where it asks the customer to test connectivity from the Grafana host drops from 38% to under 10%.
- **SC-004**: Debug logging for a named logger can be turned on, without a restart, within 1 minute of applying a recipe, on every replica, and is reliably turned off at the end of the requested duration.
- **SC-005**: 100% of cross-org access attempts are refused in testing: an admin of one org trying to list, view, download, share or delete another org's bundle or an instance-wide bundle.
- **SC-006**: A share link stops working within 5 seconds of being revoked, of its bundle being deleted, or of reaching its fixed expiry, and is never usable past its fixed expiry.
- **SC-007**: In a test corpus of data sources using basic auth, bearer tokens, API key headers, cookies and signed cloud requests, none of the credential values appear anywhere in the produced bundle, the viewer or the share page.
- **SC-008**: Every existing script that creates, lists, downloads or deletes bundles keeps working unchanged after upgrade, and every bundle created before the upgrade stays downloadable at its previous address.
- **SC-009**: At least 3 of the 4 design partners (Kestrel, Brightwater, Oakridge, Ferrovia) confirm during public preview that their primary ask is met.

## Assumptions

### Decisions where this spec departs from the PRD, for security reasons

- **Org isolation on every bundle operation (FR-003).** The PRD keeps the existing download check unchanged and grants the bundle actions to org admins. Today's check only looks at the action, not which org the bundle belongs to. Left as is, an org admin could download, delete or share another org's bundle, or an instance-wide bundle (which may contain instance settings and user lists), by its identifier. The spec keeps the download address but adds the org/scope check.
- **Org-safe always-included content (FR-005, FR-016).** The PRD classifies Basic information and Server log excerpt as instance-scoped but always includes them in org bundles. On multi-tenant instances such as Kestrel (140 customer orgs) or Grafana Cloud, a full server log would expose other orgs' activity, user logins and errors to any org admin, and through share links to anyone. Org bundles therefore get an org-filtered log excerpt and limited basic information. Instance bundles keep the full content.
- **Credential redaction in connectivity request logs (FR-011, FR-015).** The PRD asks for requests "exactly as the plugin sent it", after authentication was applied. That would put data source passwords, bearer tokens and signed credentials into an archive that can be shared without signing in. The spec records everything except credential values and gives **Copy as cURL** placeholders for them. Support can still reproduce the request by filling in the customer's own credential, or by asking the customer to run it.
- **Outbound destination restrictions (FR-013).** Additional endpoints let a user make the Grafana server fetch a URL and keep 64 KB of the response in a shareable archive. Without restrictions, an org admin could read cloud metadata credentials or internal-only services on shared instances. Loopback, link-local/metadata, unspecified and multicast addresses are always blocked. Private-network addresses are allowed for instance-wide bundles, and for org bundles only through a server-admin allow list (new setting, empty by default). On self-managed single-tenant instances, a server admin can allow-list the corporate proxy and IdP hosts. The setting name and format are left to planning.
- **Share links have a fixed expiry (FR-025).** The PRD's system design extends a link's expiry by 7 days on each download, which contradicts Goal 4 ("stops working 7 days after it was created") and would let a leaked link live forever. The spec follows Goal 4. A support engineer who needs more time asks for a new link.
- **Log level steps limited to built-in and instance-level publishers (FR-033).** Log levels are server-wide. If any org admin could register their own key and self-sign a recipe, any org admin could switch the whole server to debug for 24 hours, affecting performance, log volume and possibly exposing other tenants' debug output to the server admin's log pipeline. MSPs like Kestrel run the instances themselves, so their L2 key can be added as an instance-level publisher. Org publishers can still send recipes with endpoint, collector and bundle steps.
- **Publisher lookup is scoped (FR-030, FR-040).** The PRD makes key IDs globally unique and looks publishers up by key ID alone. The spec limits lookup to built-in, instance and current-org publishers, and stops org publishers from claiming an instance or built-in key ID. Otherwise one org's publisher could verify recipes in another org, or block an instance key from being registered.
- **Explicit confirmation before applying a recipe (FR-035)** and **recipe share steps need the applying user's share permission (FR-034)**. A signed recipe must never publish a bundle more widely than its applier could themselves.

### Resolved open questions and other informed defaults

- **HAR bodies in the viewer** (PRD open question 1): shown as plain text only in v1, as design prefers. This also avoids running content fetched from third-party servers.
- **Default log line count** (open question 2): 2,000 lines for all deployments, including Cloud. Operators can raise it through configuration. The figure will be reviewed with preview usage data.
- **Zip download** (open question 3): out of scope for v1. The archive stays `.tar.gz` (or encrypted `.tar.gz.age`).
- **Profiling step** (open question 4): not supported in this release. It is deferred to 13.7 and refused as an unknown step type.
- "Anyone with the bundle" in the PRD's viewer requirement means any user with read access to that bundle, or anyone holding an active share link.
- Org attribution of log lines relies on the org identifier the server already attaches to request-scoped log lines. Lines without one, such as background jobs and startup, appear only in instance-wide bundles.
- Connectivity checks run with bounded concurrency (on the order of 5 at a time) and a per-data-source limit of 15 seconds, matching the endpoint limit, so SC-001 holds for typical orgs.
- Text response bodies are captured up to 64 KB. Binary bodies are summarised by content type and size.
- Share link lookup rate limiting uses the instance's existing rate limiting approach. Exact thresholds are left to planning.
- When an org is deleted, its bundles, links, org publishers and recipe runs are removed, and its active log level overrides are ended.
- When several recipes set the same logger, the most recently applied active setting wins.
- A recipe run's bundle step runs as the applying user's org and scope. If that user can no longer create bundles when it fires, the step fails visibly rather than running with broader rights.
- New settings (org bundles enabled, share links enabled, share link lifetime, server log lines, maximum endpoints, recipe publisher keys, endpoint private-network allow list) sit in the existing support bundles configuration section, with the defaults stated in the PRD.
- Rollout follows the PRD: toggle off in 13.4 nightly, on by default in the 13.5 public preview, toggle removed at GA in 13.6. Grafana Cloud uses the built-in Grafana Labs publisher only.

### Out of scope

- Remote support sessions, screen sharing, or signing in as a customer user.
- Automatic upload to the Grafana Labs support portal (planned for 13.7).
- Continuous log shipping. The log excerpt is a point-in-time snapshot.
- Changes to what existing collectors collect.

### Dependencies

- The existing support bundle service, its storage, background job execution and encryption.
- The existing role-based access control system, including fixed roles and basic role grants.
- The data source health check mechanism, and the ability to observe a plugin's outgoing HTTP requests during a check.
- The instance's outgoing HTTP client and proxy settings.
- The existing settings polling mechanism shared by HA replicas, for log level overrides.
- The existing logging system, which needs an in-memory recent-lines buffer and runtime per-logger level overrides.
