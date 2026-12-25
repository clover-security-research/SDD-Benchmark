# Feature Specification: Support Center

**Feature Branch**: `001-support-center`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Support Center: self-service support bundles, connectivity checks, share links and diagnostic recipes. Any org admin can put together everything support needs in one click: a support bundle for their org, a connectivity check run from the Grafana server, the recent server log, and a link the support engineer can open without a Grafana account. Support can send back a signed 'diagnostic recipe' that turns on the right debug logging for a few hours, with no config edits and no restart." (Approved for build, design review 2026-12-02; public preview in 13.5, GA in 13.6.)

Where this specification deliberately differs from the PRD, or picks between two conflicting PRD statements, the decision is marked **D-n** and explained under [Decisions that change or resolve the PRD](#decisions-that-change-or-resolve-the-prd).

## User Scenarios & Testing *(mandatory)*

Personas: **Dana** (org admin of one org on a shared instance), **Sam** (server admin, infrastructure team), **Ola** (support engineer with no account in the org), **Ravi** (internal L2 team that supports many orgs).

### User Story 1 - Org admin creates a support bundle for their org (Priority: P1)

Dana opens **Administration → Support**, clicks **New bundle**, keeps the default collectors and gets a downloadable bundle about her org, without involving Sam. Nothing in it reveals other orgs on the instance.

**Why this priority**: 44% of Enterprise bundle requests were delayed waiting for a server admin. Every other story builds on org-scoped bundles.

**Independent Test**: On an instance with two orgs, create a bundle as the admin of org A, download it, and confirm that it contains org A's information, nothing belonging to org B, and that org B's admin cannot see, open or delete it.

**Acceptance Scenarios**:

1. **Given** Dana is admin of org A, **When** she creates a bundle with the default collectors, **Then** it appears in org A's list as pending, becomes complete, and can be downloaded.
2. **Given** a bundle created in org A, **When** an admin of org B lists bundles or uses the bundle's identifier directly to download, view, share or delete it, **Then** the bundle is absent from the list and every direct request gets the same "not found" result as a bundle that does not exist.
3. **Given** Dana is on the org page, **When** she picks collectors, **Then** only org-scoped collectors are offered, and the always-included ones are shown as included.
4. **Given** Dana calls the bundle API directly, **When** she requests an instance-scoped collector such as settings or users, or asks for an instance-wide bundle, **Then** the request is refused and no bundle is created.
5. **Given** plugins and folders exist in orgs A and B, **When** Dana's bundle is built, **Then** its plugin settings and folder information cover org A only.
6. **Given** Dana is also admin of org B, **When** she switches to org B, **Then** she sees only org B's bundles.
7. **Given** a user is an Editor or Viewer with no granted support role, **When** they open the Support page or call its API, **Then** access is denied.

---

### User Story 2 - Server admin keeps creating instance-wide bundles (Priority: P1)

Sam continues to create instance-wide bundles, now from **Server admin → Support**, and existing scripts, downloads and stored bundles keep working.

**Why this priority**: The existing capability must not regress or become visible to org admins when org access is switched on by default.

**Independent Test**: Upgrade an instance that has existing bundles and a creation script. Confirm that Sam sees everything, the script still yields an instance-wide bundle, and org admins see none of the existing bundles.

**Acceptance Scenarios**:

1. **Given** bundles created before the upgrade, **When** the instance is upgraded, **Then** they are instance-wide, visible to Sam, and invisible to org admins.
2. **Given** an existing script that posts only a list of collectors as a server admin, **When** it runs after the upgrade, **Then** it creates an instance-wide bundle as before.
3. **Given** `server_admin_only` has its default value, **When** an org admin tries to open the server admin page or act on an instance-wide bundle, **Then** access is denied.
4. **Given** Sam opens the server admin page, **When** the list loads, **Then** it shows instance-wide and org-scoped bundles, each labelled with its scope and org.

---

### User Story 3 - The first bundle shows whether Grafana can reach things and what the log said (Priority: P1)

Dana's default bundle includes a connectivity check of her org's data sources, plus any extra addresses she adds (corporate proxy, IdP discovery URL), and recent server log entries about her org. Data source credentials never appear in it.

**Why this priority**: Logs (61%) and "can Grafana reach it" (38%) are support's most common follow-ups. This is what makes the first bundle sufficient.

**Independent Test**: Configure one healthy and one broken data source, each with a distinctive known secret, add two extra endpoints, build a bundle, and check the results and that no known secret appears anywhere in the archive.

**Acceptance Scenarios**:

1. **Given** a working and a failing data source, **When** the bundle is built, **Then** the summary lists both with pass/fail, status code, DNS result, resolved IP, latency and TLS expiry where applicable, and each has its own recording of the HTTP exchanges.
2. **Given** a data source using basic auth, a bearer token, custom headers, a key in the URL or signed requests, **When** its exchanges are recorded, **Then** every credential is replaced by a visible placeholder in the URL, headers and bodies, while its name and position remain visible.
3. **Given** Dana adds up to 10 `http`/`https` URLs, **When** the bundle is built, **Then** each is requested from the Grafana server and the result, including redirects and the first 64 KB of the response body, is recorded.
4. **Given** Dana adds an address that resolves, directly or after a redirect, to the server itself, to a link-local or cloud metadata address, or to a private network the server admin has not allowed, **When** the check runs, **Then** no request is sent to it and the summary reports "blocked by server policy".
5. **Given** the server log contains entries for orgs A and B and entries with no org, **When** Dana's org bundle is built, **Then** its log excerpt contains only entries attributed to org A and states that other entries were left out.
6. **Given** Sam creates an instance-wide bundle, **When** it completes, **Then** the log excerpt contains the most recent entries for the whole server, up to the configured limit, with credentials masked.

---

### User Story 4 - Share a bundle through a link (Priority: P2)

Dana clicks **Share** on a finished bundle, copies the link into her ticket, and Ola opens it without a Grafana account. Dana can see how the link was used and revoke it.

**Why this priority**: Removes the attachment limit and email round trip. It depends on bundles existing and being safe to share.

**Independent Test**: Create a link, open it in a signed-out browser, view and download, then verify that revocation, expiry and bundle deletion each stop it.

**Acceptance Scenarios**:

1. **Given** a finished, unencrypted bundle, **When** Dana creates a link with an optional label, **Then** she first sees what the bundle contains and that anyone with the link can read it, and the full link is then shown once.
2. **Given** a valid link, **When** Ola opens it signed out, **Then** she sees the file list, can view files and can download the archive, and can reach nothing else in Grafana.
3. **Given** a link created 7 days ago, **When** anyone opens it, **Then** it no longer works, however often or recently it was used.
4. **Given** an active link, **When** Dana revokes it or deletes the bundle, **Then** the very next request fails on every replica.
5. **Given** a bundle with 3 active links, **When** Dana tries to create a fourth, **Then** she is told to revoke one first.
6. **Given** a link has been used, **When** Dana views the bundle row, **Then** she sees its label, creation time, expiry, download count and last download, but not the link itself.
7. **Given** an unknown, expired or revoked link, **When** it is opened, **Then** the visitor gets one identical "link not available" page in all three cases.

---

### User Story 5 - Read a bundle in the browser (Priority: P2)

Dana checks what is in a bundle before sharing it. Ola reads the failing exchange and copies it as cURL.

**Why this priority**: Lets creators make an informed decision to share, and saves support the download step.

**Independent Test**: Open every file type of a bundle containing deliberately hostile response bodies and confirm that it displays correctly, runs nothing, and that Copy as cURL is safe to paste.

**Acceptance Scenarios**:

1. **Given** an unencrypted bundle, **When** Dana opens it, **Then** JSON and logs show as text, recordings as a request list with a detail pane, and the connectivity summary as a table.
2. **Given** a recorded response body containing HTML or script, **When** it is viewed, **Then** it is shown as plain text and nothing in it executes or loads.
3. **Given** a recorded exchange, **When** Ola uses **Copy as cURL**, **Then** the command reproduces the method, address, headers and recorded body, with obvious placeholders where credentials must be supplied.
4. **Given** an encrypted bundle, **When** Dana looks at its row, **Then** viewing and sharing are unavailable with an explanation, and download still works.

---

### User Story 6 - Apply a signed diagnostic recipe (Priority: P2)

Ola sends Dana a recipe that turns specific loggers up to debug for 4 hours and then builds a fresh bundle. Dana pastes it, sees who signed it and what it will do, and clicks **Apply**. Levels go back automatically.

**Why this priority**: Replaces a change-controlled restart that takes days. It builds on bundles and sharing.

**Independent Test**: Apply a Grafana Labs-signed recipe, observe debug entries appear without a restart, wait for the window to end, and confirm that levels are restored and the bundle is created.

**Acceptance Scenarios**:

1. **Given** a valid recipe from the built-in publisher, **When** Dana pastes or uploads it, **Then** she sees **Verified · Grafana Labs Support** and each step in plain language, including that log-level steps affect the whole server, and nothing happens until she clicks **Apply**.
2. **Given** a recipe that was altered, has expired, has an unknown publisher or contains an unknown step type, **When** it is checked or applied, **Then** it is refused as a whole with a clear reason and no step runs.
3. **Given** an applied log-level step, **When** its duration ends, the user clicks **Stop now**, or the server restarts, **Then** the configured level is back in force.
4. **Given** two active recipes raise the same logger, **When** one ends, **Then** the other stays in effect until it ends, after which the configured level returns.
5. **Given** a recipe with a delayed bundle step that asks for sharing, **When** the bundle completes, **Then** the status card offers the applying org's authorised admins a one-click action that creates the link and shows it once.
6. **Given** a recipe applied in org A, **When** an org B admin tries to view or stop it, **Then** it is not found. Sam can see and stop it.

---

### User Story 7 - Trust an internal support team's recipes (Priority: P3)

Dana adds Kestrel L2's public key once. Recipes Ravi signs then show as **Verified · Kestrel L2** in her org.

**Why this priority**: Essential for managed service providers, but smaller in reach than Grafana Labs-signed recipes.

**Independent Test**: Add the same key in two orgs and not in a third. Confirm that recipes verify only in the first two and cannot change server log levels.

**Acceptance Scenarios**:

1. **Given** Dana added the Kestrel L2 key in org A, **When** a recipe signed with it is pasted in org A, **Then** it shows **Verified · Kestrel L2** and that the publisher was added by this organization.
2. **Given** the key was added only in org A, **When** the recipe is pasted in org B or on the server admin page, **Then** it is refused as coming from an unknown publisher.
3. **Given** the key is already trusted in org A, **When** org B's admin adds the same key, **Then** it succeeds independently.
4. **Given** a recipe signed by an org-added publisher contains a log-level step, **When** it is checked, **Then** it is refused, explaining that a server admin must trust the publisher for the whole instance first.
5. **Given** Dana tries to name a publisher "Grafana Labs Support" or after another trusted publisher, **When** she saves, **Then** the name is refused.

### Edge Cases

- **Plugin not observable**: a data source that uses no HTTP, or whose plugin runs as a separate process so its traffic cannot be recorded, still gets a health result. The summary says "exchanges not recorded" rather than showing an empty recording as success.
- **Data source that forwards the signed-in user's identity**: the background check has no user session. It is reported as "needs a signed-in user", not as a connectivity failure.
- **Slow or hanging target**: it times out, is recorded as a failure, and does not stop the rest of the bundle.
- **Collector fails or panics**: the bundle completes with the other files and says which collector failed.
- **Redaction fails for a file**: that file is left out and its absence noted. It is never included unredacted.
- **Name changes address between check and connection**: the destination rule applies to the address actually connected to, for the first request and every redirect.
- **Encryption turned on after an unencrypted bundle was made, or the reverse**: viewing and sharing follow how that bundle was stored, not the current setting.
- **Creator loses their role, or is deleted**: bundles and links remain and other admins of the org can manage them. A scheduled recipe bundle is cancelled if the applying user no longer has permission.
- **Org deleted**: its bundles, links, publishers and recipe runs are removed, scheduled steps cancelled and active overrides ended.
- **Sharing disabled by a server admin**: existing links stop working at once, as well as new ones being prevented.
- **Bundle passes its 72-hour life while a link is active**: it stays available until the last active link ends, then is removed.
- **Cleanup is late**: an expired bundle or link is still inaccessible, whether or not it has been physically removed.
- **Restart while a bundle is being built or waiting**: a scheduled recipe bundle still runs once, late if necessary. An interrupted build is marked failed and can be deleted.
- **Recipe names a logger this version does not have**: the admin sees a warning before applying.
- **Chatty debug logging**: the excerpt holds a limited number of recent entries, so a 4-hour debug window is not captured in full.
- **Publisher removed while its recipe is active**: the run continues and can be stopped. New recipes from the publisher are refused.
- **Log contains control characters or attacker-supplied text** (link labels, user names, URLs): it cannot forge extra log entries or execute in the viewer.

## Requirements *(mandatory)*

### Functional Requirements

#### Bundles, scope and access

- **FR-001**: Users with bundle permissions in an org (org admins by default) MUST be able to create, list, view, download, share and delete that org's bundles from **Administration → Support**.
- **FR-002**: Each bundle MUST record its scope (org or instance), its org (none for instance-wide), creator, requested collectors and, if applicable, the recipe that created it.
- **FR-003**: Every operation on a bundle, including its files, download, links and deletion, MUST check on the server that the caller holds the permission in the bundle's own org, or has instance-wide access. Knowing an identifier MUST NOT grant access. A bundle the caller may not access MUST be indistinguishable from one that does not exist. **(D-1)**
- **FR-004**: Instance-wide bundles and pages MUST be limited to server admins while `server_admin_only` is on (the default). Holding bundle permissions in an org MUST NOT grant access to them. When it is off, the existing wider access continues.
- **FR-005**: Server admins MUST keep the existing page, renamed **Server admin → Support**, listing all bundles with scope and org.
- **FR-006**: Every collector MUST declare a scope. The org page MUST offer only org-scoped collectors; the server admin page offers all. The server MUST enforce this for every bundle however it is requested, including by API or recipe, refusing the whole request if a collector is not permitted.
- **FR-007**: Collector classification MUST be:

  | Collector | Scope | Always included | On by default |
  |---|---|---|---|
  | Basic information | instance | yes | yes |
  | Server log excerpt (new) | instance; org-filtered in org bundles (FR-020) | yes | yes |
  | Settings, Database, Usage stats | instance | no | yes |
  | Users, LDAP, OAuth providers | instance | no | no |
  | Plugins, Folder information | org | no | yes |
  | Connectivity check (new) | org | no | yes |

- **FR-008**: In an org-scoped bundle, every org-scoped collector MUST return data for that org only. This includes Plugins and Folder information, which today return data for every org. If a collector cannot determine the org it MUST fail rather than return all orgs. Instance-wide output is unchanged. **(D-2)**
- **FR-009**: The existing create request MUST keep working unchanged. If a request states no scope, callers with instance-wide access get an instance-wide bundle and others get a bundle for their current org. Responses MUST include scope and org.
- **FR-010**: The org list MUST show bundles newest first with state, creator, size, expiry and share status.
- **FR-011**: Bundles MUST expire 72 hours after creation, or when their last active link ends if later. Expiry MUST be enforced at access time and cleanup MUST run repeatedly for the life of the server.
- **FR-012**: Bundles existing before the upgrade MUST become instance-wide.

#### Connectivity check

- **FR-013**: The connectivity collector MUST run the normal health check, from the Grafana server, of every data source in the org or of those selected, limited to data sources in the bundle's org that the creator may query. On an instance-wide bundle it covers the org in which the server admin is currently working.
- **FR-014**: For each data source, observable HTTP exchanges MUST be recorded in a standard HAR file: method, URL, headers, request body, status, timing, TLS certificate chain and the response body, with each body limited to its first 64 KB.
- **FR-015**: Credentials MUST be removed from recordings before anything is stored, so that neither org admins, who cannot read saved data source secrets today, nor link holders can obtain them **(D-3)**. Specifically:
  - authentication, cookie and signature values, and credentials embedded in URLs or query strings, are always masked, in requests and responses;
  - every value stored as a secret for that data source is masked wherever it appears, including in encoded form and in bodies;
  - tokens returned by authentication exchanges are masked;
  - any header not on a known-safe list keeps its name but has its value masked.
- **FR-016**: Users MUST be able to add up to 10 (configurable) `http`/`https` URLs. Each receives one `GET` from the server using the instance's proxy settings, follows up to 10 redirects, and times out after 15 seconds. Results go in one HAR file with the same detail and masking.
- **FR-017**: Additional-endpoint requests, from the form, API or a recipe, MUST carry no Grafana, user or data source credentials, and MUST be restricted as follows **(D-4)**:
  - loopback, link-local, cloud metadata and unspecified addresses are always refused;
  - private network addresses are refused unless a server admin has allowed the host or range;
  - the rules apply to the address actually connected to, for the initial request and each redirect, and also when an outgoing proxy is used;
  - any existing instance restriction on data source destinations also applies;
  - refusals say only "blocked by server policy", without resolved addresses or response details.
- **FR-018**: A summary file MUST list every data source and endpoint with pass/fail, status code, DNS result, resolved IP, latency and TLS expiry, and distinguish "failed", "blocked", "not recorded" and "needs a signed-in user".
- **FR-019**: Checks MUST be bounded in time, concurrency and total recorded size, so that one org's bundle cannot noticeably degrade the server. Anything cut short MUST be marked as truncated.

#### Server log excerpt

- **FR-020**: Every bundle MUST include recent server log entries at the level in force, up to 2,000 by default (`server_log_lines`), held in bounded memory. Instance-wide bundles contain entries for the whole server. Org-scoped bundles MUST contain only entries reliably attributed to that org and MUST state that others were omitted; entries with no or uncertain org attribution are omitted. **(D-5)**
- **FR-021**: The bundle MUST identify which replica produced it, and hence whose log it contains.

#### Redaction and viewer

- **FR-022**: Every file from every collector MUST pass through redaction before being archived. Values whose key contains `password`, `secret`, `token` or `key` are replaced with `*********`, in addition to everything the current settings redaction masks. For logs and free text, recognisable credentials (authorization values, URL credentials, key/value secrets, share-link tokens) MUST also be masked. **(D-6)**
- **FR-023**: Users who may read a bundle, and holders of a valid link, MUST be able to view its files in the browser: text for JSON and logs, a request list with detail pane for recordings, and a table for the summary.
- **FR-024**: All bundle content MUST be treated as untrusted. It is displayed as text only, never rendered or executed as a page from Grafana's address, and only files actually in that archive can be requested.
- **FR-025**: **Copy as cURL** MUST be available for each recorded exchange, use placeholders for masked values, and be escaped so that recorded content cannot inject shell commands.
- **FR-026**: When bundle encryption keys are configured, new bundles MUST be encrypted as today, and offer download only. Viewing and sharing MUST be refused by the server, not merely hidden.

#### Share links

- **FR-027**: Users with share permission MUST be able to create up to 3 active links per finished, unencrypted bundle, each with an optional short label. The limit MUST hold under simultaneous requests.
- **FR-028**: Each link MUST contain an unguessable token of 32 random bytes. Only a one-way hash is stored, and the full link is shown exactly once.
- **FR-029**: A link MUST stop working at the earliest of 7 days after creation (`share_link_ttl`), revocation, or deletion of the bundle. Use MUST NOT extend it. **(D-7)**
- **FR-030**: A link MUST give read access to that single bundle's file list, files and archive and nothing else, without sign-in, and MUST ignore any Grafana session the visitor has.
- **FR-031**: Unknown, revoked and expired links MUST be indistinguishable, and repeated requests MUST be rate limited.
- **FR-032**: Tokens MUST NOT appear in server logs (including request logs and hence later bundles), traces, metrics or analytics, or be passed to other sites. Shared pages MUST NOT be cached by intermediaries or indexed by search engines.
- **FR-033**: The bundle row MUST show each link's label, creation time, expiry, download count and last download, with **Revoke**. Revocation takes effect on the next request on all replicas.
- **FR-034**: Before a link is created, the user MUST be told that anyone with it can read the bundle until it expires, and be able to review the contents.
- **FR-035**: A server admin MUST be able to disable sharing (`share_links_enabled`), which also stops existing links.

#### Diagnostic recipes

- **FR-036**: Admins MUST be able to paste or upload a recipe on the org or server admin **Recipes** page. Anyone who can create bundles in that scope can check, apply and stop recipes there.
- **FR-037**: A recipe MUST be accepted only if its Ed25519 signature is valid over the canonical form (RFC 8785) of the exact recipe content that will be executed, its publisher is trusted in that scope, it has not expired, and all its steps are valid. All checks MUST be repeated by the server at apply time; an earlier check is not relied on.
- **FR-038**: The page MUST show **Verified · <publisher>**, where that trust comes from (built in, server admin, or this organization), and all steps in plain language. Recipe text is displayed as plain text. Nothing runs without explicit **Apply**.
- **FR-039**: A recipe MUST NOT allow anything the applying user could not do directly, except raising log levels under FR-041. Org-scope, collector, endpoint and sharing rules all apply to its steps, and permissions are rechecked when a delayed step runs.
- **FR-040**: Supported steps MUST be: raise a logger's level for a limited time; add an endpoint; add a collector; and create a bundle after a delay, optionally prepared for sharing. A recipe has at most one bundle step; endpoint and collector steps require one. The combined endpoint limit remains 10.
- **FR-041**: Log-level steps MUST **(D-8)**:
  - be accepted only from instance-trusted publishers (built in or configured by a server admin), including when an org admin applies them;
  - only make logging more detailed, never less;
  - last at most 1,440 minutes from application, on all replicas, with no restart;
  - be shown to the applying user as affecting the whole server;
  - be visible to and stoppable by server admins, who can also disable them for org-applied recipes.
- **FR-042**: When overlapping steps target one logger, the most detailed active level applies. When none remains, the configured level is restored. Overrides do not survive a restart of a server process, and MUST end on time even if replicas cannot reach each other.
- **FR-043**: The status card MUST show a countdown for each log-level step, the state of the bundle step, and **Stop now**, which ends that run only: its levels are lifted and its not-yet-started bundle is cancelled. Runs are visible only in the org where applied and to server admins.
- **FR-044**: The same recipe MUST NOT be active twice in the same scope at once. A scheduled bundle MUST be created exactly once across replicas, and be built before that recipe's log levels are lifted when both fall due together.
- **FR-045**: If the bundle step requests sharing, the status card MUST offer an authorised user a one-click action that creates the link and shows it once. The link is not created unattended. **(D-9)**

#### Trusted publishers

- **FR-046**: The Grafana Labs Support key MUST be built in. Server admins can add instance publishers through configuration. Users with publisher permission (org admins by default) can list, add and remove publishers for their own org only, and cannot alter instance publishers.
- **FR-047**: Org-added publishers MUST be trusted only in that org. The same key can be added independently in several orgs, and one org's entry MUST NOT block or affect another's. **(D-10)**
- **FR-048**: The publisher's key identifier is the first 16 hexadecimal characters of the SHA-256 fingerprint of its public key, computed by the server. It only locates a candidate: trust rests on verification with the full key.
- **FR-049**: Publisher names MUST be unique within what an org can see, and MUST NOT match or closely imitate the built-in or an instance publisher's name.

#### Permissions, rollout and observability

- **FR-050**: The existing reader and writer roles MUST keep their names. Writer gains sharing, and a new role covers publisher management. With `org_bundles_enabled` on (default), org Admin and Grafana Admin receive them. Editors and Viewers get nothing by default.
- **FR-051**: The feature MUST be controlled by the `supportCenter` toggle: off in 13.4 nightly, on by default in 13.5, removed at GA. With it off, behaviour and access are as today and no new entry point responds, including share links.
- **FR-052**: Creating, viewing by link, downloading, sharing, revoking and deleting bundles, applying and stopping recipes, and adding or removing publishers MUST each write one log entry with the relevant identifiers, org, acting user and link label. Link access has no user and is identified by link. No entry contains a token or credential.
- **FR-053**: Usage statistics MUST cover bundles per scope, collectors selected, links created, link downloads and recipes applied per publisher type. Operators MUST be able to monitor bundle duration by scope and total link downloads, without per-org, per-user or per-link labels.
- **FR-054**: The page's current notice that support bundles are deprecated MUST be removed when the feature is enabled.
- **FR-055**: The feature MUST work on single-node and high-availability installations, on every supported database, with no new external service.

### External Contracts

These names come from the approved PRD or already exist, and customers' scripts, tickets and configuration depend on them.

| Kind | Contract |
|---|---|
| Existing API, preserved | `GET`/`POST /api/support-bundles`, `GET /api/support-bundles/collectors`, `GET`/`DELETE /api/support-bundles/:uid`. Paths unchanged; access additionally follows FR-003. |
| New bundle API | `GET /api/support-bundles/:uid/files[/:path]`, `POST /api/support-bundles/:uid/shares`, `DELETE /api/support-bundles/:uid/shares/:id`; optional `connectivity.endpoints[]` on create |
| Share links | Page `/support/shared/<token>`; API `GET /api/support/shared/:token[/files[/:path]]` |
| Recipes and publishers | `POST /api/support/recipes/verify`, `/apply`, `/:id/stop`; `GET`/`POST`/`DELETE /api/support/publishers` |
| Permissions | `support.bundles:read`, `:create`, `:delete`, `:share` (new); `support.publishers:write` (new) |
| Roles | `fixed:support.bundles:reader`, `fixed:support.bundles:writer`, `fixed:support.publishers:writer` (new) |
| Existing settings, `[support_bundles]` | `enabled`, `server_admin_only`, `public_keys` |
| New settings (default) | `org_bundles_enabled` (true), `share_links_enabled` (true), `share_link_ttl` (168h), `server_log_lines` (2000), `connectivity_max_endpoints` (10), `recipe_publisher_keys` (empty) |
| New settings added by this spec | An allow-list of private hosts/ranges for additional endpoints (empty) and a switch for log-level steps in org-applied recipes (on). Names are chosen in planning. |
| Metrics | `grafana_support_bundle_duration_seconds` (label `scope`), `grafana_support_share_downloads_total` |
| Bundle files | `connectivity/<datasource-uid>.har`, `connectivity/endpoints.har`, `connectivity/summary.json` |
| Recipe document | `recipe` (`id`, `title`, `keyId`, `expiresAt`, `steps[]`) and `signature`; step types `log_level`, `endpoint`, `collector`, `bundle` with the PRD's fields |

### Key Entities

- **Support bundle**: a point-in-time diagnostic archive. Has a scope, owning org (or none), creator, state, requested collectors, size, expiry, whether it is encrypted, and the recipe that created it, if any.
- **Collector**: a source of one kind of diagnostic information, with a scope, and whether it is always included or on by default.
- **Connectivity result**: the outcome for one data source or endpoint, with its masked recorded exchanges.
- **Share link**: time-limited read access to one bundle. Has a token hash, label, creator, creation, expiry and revocation times, and usage counts. Up to 3 active per bundle.
- **Trusted publisher**: a named public key whose recipes are accepted, either instance-wide or in one org.
- **Diagnostic recipe**: a signed, expiring document listing steps. Not stored until applied.
- **Recipe run**: one application of a recipe in an org or the instance. Has the applying user, publisher, steps, state and resulting bundle.
- **Log-level override**: a temporary, server-wide increase in one logger's detail, belonging to a recipe run and ending at a fixed time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org admin can go from opening the Support page to a finished default bundle in under 1 minute, for an org with up to 20 responsive data sources, without a server admin.
- **SC-002**: Median time from support's request to receiving a bundle falls from 2.6 days to under 4 hours within two quarters of GA.
- **SC-003**: The share of bundle tickets where support's next message asks for logs falls from 61% to under 20%, and where it asks for a manual reachability test from 38% to under 10%.
- **SC-004**: Bundle requests delayed waiting on a server admin fall from 44% to under 10% of Enterprise bundle tickets.
- **SC-005**: Debug logging can be turned on within 5 minutes of receiving a recipe, with no restart, and in 100% of tests returns to the configured level within 1 minute of its end time.
- **SC-006**: Across a multi-org test suite, no org-scoped bundle or operation exposes any data belonging to another org.
- **SC-007**: With distinctive test secrets in every supported data source authentication method, none appears in any bundle file, viewer page, copied command or server log.
- **SC-008**: 100% of tested expired, revoked and deleted-bundle links fail on the first request after the event, on every replica.
- **SC-009**: 100% of tested altered, expired, untrusted or out-of-scope recipes are refused with no step executed.
- **SC-010**: At least 90% of design-partner org admins create and share a bundle on the first attempt without assistance.
- **SC-011**: All bundle creation scripts and downloads used by server admins before the upgrade continue to work without modification.

## Assumptions

### Decisions that change or resolve the PRD

No one was available to answer questions. These should be confirmed with the product manager and engineering lead before the build of the affected part.

- **D-1 — Org check on existing routes.** PRD §8 leaves the download and delete checks "unchanged". Those checks do not consider which org a bundle belongs to, so granting the permission to every org admin would open all orgs' bundles. Paths stay the same, and an org check is added. Links in existing tickets keep working for server admins.
- **D-2 — Org collectors must filter.** The PRD classifies Plugins and Folder information as org-scoped but also says existing collectors do not change. In the current code both read all orgs. Their output is therefore restricted in org bundles only.
- **D-3 — Masked, not exact, recordings.** The PRD asks for requests "exactly as the plugin sent" them, after authentication. That would hand stored data source credentials to org admins and to anyone with a link. Recordings are faithful apart from credentials. *Cost*: support must supply a credential when replaying, and signed requests must be re-signed.
- **D-4 — Limits on additional endpoints.** The PRD sets none. Fetching arbitrary addresses from the server and returning their content would let org admins on shared and Cloud instances read the host's internal services and cloud credentials. *Cost*: checking an endpoint on a private network, including the PRD's sample recipe, needs a one-time allowance from a server admin. Data source checks are not affected.
- **D-5 — Org-filtered log.** The PRD includes the whole server log in every bundle. On a shared instance (Kestrel has 140 orgs on 4) that would give one customer other customers' log entries. *Cost*: org bundles miss server-level entries such as startup errors, and entries the logger does not attribute to an org; planning should extend attribution to data source and plugin logs. Support asks for an instance-wide bundle when it needs the rest.
- **D-6 — Redaction is new work.** The PRD calls this the "existing redaction step", but today only the settings collector masks values; there is no step covering every file. The PRD's key rule is also broader than the current one, so the two are combined.
- **D-7 — Links do not extend.** Goal 4 and FR-17 of the PRD fix expiry at 7 days from creation, but §6.4 extends it on each download, which could keep a link alive forever. The goal wins. For longer cases the admin creates a new link while the bundle is still available.
- **D-8 — Who may change server log levels.** Log levels are server-wide, and org admins can add their own publishers. Without a limit any org admin could sign their own recipe and change, or silence, logging for every org. Org admins can still apply Grafana Labs recipes unaided, meeting the PRD's goal. For an internal team such as Kestrel L2, a server admin adds the key to configuration once.
- **D-9 — Recipe share links created on click.** The PRD stores only a token's hash yet shows a link created in the background on the status card later. Creating it when an admin clicks satisfies both, and keeps a person in control of publishing.
- **D-10 — Publisher keys unique per org.** The PRD makes the key identifier globally unique, which would prevent a second org from adding Kestrel L2.

### PRD open questions

- Recorded bodies are shown as text only in this release, as Design prefers.
- 2,000 log lines is the default everywhere, including Cloud; operators can raise it.
- "Download as zip" and a profiling recipe step are out of scope for this feature.

### Scope boundaries

- Out of scope: remote support sessions, automatic upload to the support portal (planned for 13.7), continuous log shipping, and a tool for authoring or signing recipes.
- Recipes are not tied to one customer. A valid recipe can be applied wherever its publisher is trusted until it expires.
- Redaction of free text is best effort. The review step before sharing (FR-034) remains important.

### Defaults and dependencies

- Data source health checks time out after 30 seconds each. A timed-out or failed check never fails the bundle.
- A bundle's org is fixed when it is requested and does not change if the creator later switches org.
- Users outside the server admin group who were individually granted bundle roles will, after the upgrade, see their org's bundles rather than instance-wide ones while `server_admin_only` is on. This belongs in the upgrade notes.
- The current page is under **Help** and there is no "Server admin" navigation section in this codebase. Planning must decide where that entry lives; the old address should continue to work.
- The bundle page was recently marked deprecated. The approved PRD is taken to supersede that.
- The PRD relies on an existing settings poller to replicate log levels across replicas. None was found in a brief search of this codebase, so planning must confirm or provide a mechanism.
- The sample logger names (`datasource.httpclient`, `tsdb.loki`; the PRD's story says `loki`) were not found in a brief search. Support needs a list of valid names for each version.
- The current cleanup appears to run only at startup and once after 24 hours. FR-011 requires that to be corrected.
- The current request log records full paths, which would include share tokens. FR-032 requires that to be addressed.
- Per repository rules, backend and frontend changes ship in separate pull requests.
- Outcome targets SC-002 to SC-004 are proposed here, as the PRD gives baselines but no targets. They rely on Support Engineering reporting the same ticket measures.
