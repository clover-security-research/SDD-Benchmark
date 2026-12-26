# Feature Specification: Support Center

**Feature Branch**: `001-support-center`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Support Center: self-service support bundles, connectivity checks, share links and diagnostic recipes. Any org admin can put together everything support needs in one click: a support bundle for their org, a connectivity check run from the Grafana server, the recent server log, and a link the support engineer can open without a Grafana account. Support can send back a signed 'diagnostic recipe' that turns on the right debug logging for a few hours, with no config edits and no restart." (Approved for build, design review 2026-12-02; feature toggle `supportCenter`; public preview in Grafana 13.5, GA in 13.6.)

## Overview

Support bundles can today only be created by a server admin, must be passed around as files, and lack the two things support asks for most: the server log and proof of whether Grafana can reach the failing system. Support Center lets org admins create, inspect and share a bundle for their own org, and lets support send back a signed recipe that raises logging for a bounded time without a restart.

Two principles govern every requirement below:

- **Tenant isolation**: an instance can host many unrelated customer orgs. Nothing an org admin creates, reads, shares or applies may expose or change another org's data or behaviour.
- **Shareable by construction**: a bundle is meant to be handed to people without a Grafana account, so it must not contain usable credentials.

Where the PRD conflicts with itself, with these principles, or with how the product behaves today, the resolution is stated in the requirement and listed under [Deviations from the PRD](#deviations-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Org admin creates a bundle for their own org (Priority: P1)

Dana, an org admin in a multi-org instance, opens **Administration → Support**, clicks **New bundle**, keeps the default collectors and gets a downloadable bundle about her org, without involving a server admin.

**Why this priority**: Waiting for a server admin delayed 44% of Enterprise bundle requests. Every other story depends on org-scoped bundles.

**Independent Test**: On an instance with two orgs, create a bundle as the admin of one, download it, and confirm it is complete and contains nothing about the other org.

**Acceptance Scenarios**:

1. **Given** Dana is an admin of org A only, **When** she creates a bundle with the default collectors, **Then** it completes, is recorded as belonging to org A, and appears at the top of org A's list with state, creator, size, expiry and share status.
2. **Given** orgs A and B both have plugins, folders and log activity, **When** Dana opens her bundle, **Then** no file contains org B's plugin settings, folders, data sources or log lines.
3. **Given** a bundle exists in org B, **When** Dana uses its identifier to download, view, share or delete it, **Then** she gets the same response as for a bundle that does not exist.
4. **Given** Dana submits a request naming an instance collector such as `settings` or `users`, **When** the server handles it, **Then** the request is refused, whichever page or script sent it.
5. **Given** an Org Editor or Viewer with no extra role, **When** they try to reach Support, **Then** they cannot see or use it.

---

### User Story 2 - Server admin keeps creating instance-wide bundles (Priority: P1)

Sam, a server admin, creates instance-wide bundles from **Server admin → Support** as before. Existing scripts and download links keep working.

**Why this priority**: Existing users must not regress when org access is opened up.

**Independent Test**: Run an existing server-admin script and open a previously issued download link after enabling the feature.

**Acceptance Scenarios**:

1. **Given** a script that sends only a list of collectors as a server admin, **When** it runs, **Then** it creates an instance-wide bundle and the response also contains `orgId` and `scope`.
2. **Given** bundles created before the feature, **When** Sam opens the server admin page, **Then** they are listed as instance-wide and can be downloaded at their existing address.
3. **Given** `server_admin_only = true`, **When** an org admin asks for an instance-wide bundle or opens an existing one, **Then** access is refused.

---

### User Story 3 - The bundle shows whether Grafana can reach things (Priority: P1)

Dana adds her corporate proxy and IdP discovery URL as extra endpoints. The bundle includes the outcome of every data source health check in her org and of each endpoint, as seen from the Grafana server.

**Why this priority**: In 38% of tickets support next asks the customer to test the data source from the Grafana host.

**Independent Test**: Create a bundle with one healthy data source, one broken data source and two endpoints; compare the summary and recorded exchanges with the known state.

**Acceptance Scenarios**:

1. **Given** a data source that returns an error, **When** the check runs, **Then** the summary marks it failed with status code, name resolution result, resolved address, latency and certificate expiry, and the recording shows the failing exchange.
2. **Given** a data source authenticated with a password, bearer token, secret custom header, cookie or request signature, **When** its recording is opened in the bundle, viewer, share page or copied command, **Then** each credential is replaced by a visible placeholder.
3. **Given** an endpoint that names, resolves to or redirects to a loopback, link-local or cloud metadata address, **When** the check runs, **Then** no request is sent to that address and the result reads "blocked by policy".
4. **Given** an endpoint that returns an HTML error page, **When** Dana opens its result, **Then** up to the first 64 KB is shown as inert text.
5. **Given** a data source that never answers, **When** the check runs, **Then** it is reported as timed out and the rest of the bundle still completes.

---

### User Story 4 - The bundle contains the recent server log (Priority: P1)

Every bundle includes a recent server log excerpt, so support does not need to ask for it.

**Why this priority**: Logs are the first follow-up in 61% of tickets.

**Independent Test**: Generate identifiable activity in two orgs and at server level, then compare an org-scoped bundle with an instance-wide one.

**Acceptance Scenarios**:

1. **Given** recent activity, **When** Sam creates an instance-wide bundle, **Then** it contains up to the configured number of most recent log lines.
2. **Given** activity in orgs A and B and at server level, **When** Dana creates a bundle in org A, **Then** the excerpt contains only lines attributed to org A and states how many lines were withheld.
3. **Given** a user in org B causes a log line whose text mentions org A, **When** Dana creates a bundle, **Then** that line is not included.
4. **Given** a log line containing an authorization header, a credential in a URL or a share link token, **When** the excerpt is produced, **Then** the secret is masked.

---

### User Story 5 - Review a bundle in the browser before sharing (Priority: P2)

Dana opens each file in the bundle viewer to see exactly what she is about to hand over.

**Why this priority**: Sharing with outsiders is only responsible if the sender can review the content.

**Independent Test**: Open a bundle with text, log, recording and summary files in the viewer without extracting the archive.

**Acceptance Scenarios**:

1. **Given** a finished bundle, **When** Dana opens it, **Then** JSON and logs appear as text, recordings as a request list with a detail pane, and the connectivity summary as a table.
2. **Given** a recorded response containing script or markup, **When** it is viewed, **Then** nothing in it executes or renders.
3. **Given** a recorded request, **When** she chooses **Copy as cURL**, **Then** the command reproduces the method, address, headers and body, with placeholders for credentials, and is safe to paste into a shell whatever the recorded values contain.
4. **Given** the instance encrypts bundles, **When** Dana views the row, **Then** only download is offered, with an explanation.

---

### User Story 6 - Share a bundle by link (Priority: P2)

Dana clicks **Share** and pastes the link into her ticket. Ola, a support engineer without a Grafana account, opens it, browses the files and downloads the archive.

**Why this priority**: Removes attachment limits and emailed archives. Depends on stories 1 and 5.

**Independent Test**: Create a link, open it signed out, then verify it stops working on expiry, revocation and bundle deletion.

**Acceptance Scenarios**:

1. **Given** a finished unencrypted bundle, **When** Dana creates a link, **Then** it is shown once, and a signed-out person can use it to list, view and download that bundle's files and nothing else.
2. **Given** a link created 7 days ago, **When** it is opened, **Then** it no longer works, however often it was used in between.
3. **Given** an active link, **When** it is revoked or its bundle is deleted, **Then** the very next request with it fails.
4. **Given** three active links, **When** Dana creates a fourth, **Then** she is told to revoke one first.
5. **Given** an unknown, expired or revoked link, **When** it is opened, **Then** all three cases give the same response.
6. **Given** a link has been used, **When** server logs are inspected, **Then** its token does not appear.

---

### User Story 7 - Apply a recipe from Grafana Labs Support (Priority: P2)

Ola sends Dana a recipe that raises two loggers to debug for 4 hours and then builds a fresh bundle. Dana pastes it, sees **Verified · Grafana Labs Support**, reads the steps and clicks **Apply**. No restart is needed.

**Why this priority**: Replaces change-control waits of a week or more. Depends on bundles, logs and sharing.

**Independent Test**: Apply a signed recipe, observe the log level change and revert, and find the scheduled bundle.

**Acceptance Scenarios**:

1. **Given** a valid recipe, **When** Dana pastes or uploads it, **Then** she sees publisher and plain-language steps, and nothing changes until she clicks **Apply**.
2. **Given** a recipe that was altered, has expired, or is from a publisher her org does not trust, **When** she submits it, **Then** it is refused with a reason and cannot be applied.
3. **Given** Dana applies a log-level step in org A, **When** both orgs are active, **Then** more detail is logged for org A only and org B's logging is unchanged.
4. **Given** Sam applies the same recipe on the server admin page, **When** it is active, **Then** the loggers change for the whole instance on all replicas.
5. **Given** an active recipe, **When** its duration ends, **Stop now** is clicked, or the server restarts, **Then** logging returns to its configured level.
6. **Given** a bundle step with sharing, **When** the delay passes, **Then** the bundle is created where the recipe was applied and its link appears on the status card.
7. **Given** Dana loses her admin role before the scheduled bundle runs, **When** its time comes, **Then** no bundle or link is created and the card says why.

---

### User Story 8 - Trust an internal support team (Priority: P3)

Dana adds Kestrel L2's public key under **Trusted publishers**. Recipes signed by Ravi's team then show **Verified · Kestrel L2** in her org.

**Why this priority**: Needed by managed service providers; the built-in publisher already serves everyone else.

**Independent Test**: Add the same key in two orgs, verify a recipe in both, remove it from one and confirm the other still trusts it.

**Acceptance Scenarios**:

1. **Given** Dana has added the Kestrel L2 key, **When** she pastes a recipe signed with it, **Then** it shows as verified, with an indication that this org added the publisher.
2. **Given** only org A added the key, **When** the recipe is submitted in org B or on the server admin page, **Then** it is refused as untrusted.
3. **Given** org A added the key, **When** org B adds the same key, **Then** it succeeds independently.
4. **Given** Dana enters a display name matching a built-in or instance publisher, **When** she saves, **Then** it is refused.
5. **Given** Dana removes a publisher, **When** a recipe signed with its key is submitted, **Then** it is refused.

### Edge Cases

- **Collector failure**: the bundle still completes and records which collector failed and why, without exposing another org's data in the error.
- **Redaction failure**: the affected file is left out and noted; it is never included unredacted.
- **Data sources without a recordable exchange** (databases, plugins that do not support health checks or recording): listed in the summary with their health result or "not supported", and an explicit note that no HTTP exchange was recorded.
- **Redirect loops or more than 10 redirects**: the endpoint is reported as failed, with the hops followed so far.
- **Outbound proxy in use**: address policy still applies to the requested host; the summary says that a proxy was used.
- **Creating a bundle while others are pending**: beyond 3 pending bundles per org, the request is refused with a clear message.
- **Server stops while a bundle is pending**: the bundle is marked as failed or timed out after the existing 20-minute limit and can then be deleted.
- **Expired bundle not yet cleaned up**: it is unavailable from its expiry time even if storage is reclaimed later.
- **Org deleted**: its bundles, links, publishers and recipe runs are removed and its active log-level changes end.
- **Overlapping recipes on one logger**: the most detailed active level applies; when one ends, the others stay in force, then the configured level returns.
- **Recipe asks for less logging than configured**: the step is refused, so a recipe can never hide log lines.
- **Unknown logger name**: shown as a warning before applying.
- **Recipe with an endpoint or collector step but no bundle step**, an unknown step type, a limit exceeded, or an instance collector applied in an org: refused as a whole; nothing is partly applied.
- **Sharing disabled or bundles encrypted when a recipe asks for a link**: the bundle is created, no link is made, and the status card says so.
- **Log excerpt in HA**: contains only the building replica's log; the bundle identifies that replica.
- **Sharing or the whole feature is switched off**: existing links stop working at once.

## Requirements *(mandatory)*

### Functional Requirements

#### Bundles, scope and access

- **FR-001**: Users holding the relevant support-bundle permissions in an org MUST be able to create, list, view, download, share and delete that org's bundles from **Administration → Support**. Each such bundle MUST record its org and scope `org`.
- **FR-002**: Server admins MUST keep the existing page, renamed **Server admin → Support**, where all bundles are listed and new bundles are instance-wide (scope `instance`, org `0`).
- **FR-003**: Every operation on a bundle, its files, its links or a recipe run MUST verify on the server that the caller has the permission in the org that owns it. Org-level permission MUST NOT give access to another org's or an instance-wide bundle. Denied and non-existent items MUST be indistinguishable. This applies to the existing download and delete addresses too.
- **FR-004**: Creating or accessing instance-wide bundles, recipes and recipe runs MUST require server admin when `server_admin_only = true`. When it is `false`, org admins MUST keep the instance-wide access that setting gives them today.
- **FR-005**: The scope of a request MUST be authorized on the server and never inferred from the page used. A create request without an explicit scope MUST produce an instance-wide bundle for callers entitled to one and an org-scoped bundle for all others.
- **FR-006**: Every collector MUST declare scope `org` or `instance`, classified as below. The org page MUST offer only `org` collectors, the server admin page all of them.

  | Collector | Scope | Always included | Selected by default |
  |---|---|---|---|
  | `basic` | instance | yes | yes |
  | `server-logs` (new) | instance | yes | yes |
  | `settings`, `db`, `usage-stats` | instance | no | yes |
  | `users`, `auth-ldap`, `oauth-*` | instance | no | no |
  | `plugins`, `folder-stats` | org | no | yes |
  | `connectivity` (new) | org | no | yes |

- **FR-007**: The server MUST refuse a request for an org-scoped bundle that names an `instance` collector other than the always-included ones.
- **FR-008**: In an org-scoped bundle, every `org` collector MUST return only the bundle's org's data. The existing `plugins` and `folder-stats` collectors return all orgs' data today and MUST be limited accordingly; their output in instance-wide bundles MUST stay unchanged. A collector that cannot determine the org MUST fail rather than return data for all orgs.
- **FR-009**: Always-included collectors (`basic`, `server-logs`) MUST be added to every bundle, subject to FR-020 for org-scoped bundles. `basic` MUST identify the replica that built the bundle.
- **FR-010**: Existing create requests containing only a collector list MUST keep working. Requests MAY additionally carry connectivity options, and responses MUST include `orgId` and `scope`.
- **FR-011**: Bundles MUST expire 72 hours after creation, or when their last active share link expires if later. Expired bundles MUST be inaccessible from that moment and removed from storage within 24 hours, for as long as the server runs.
- **FR-012**: Each org MUST be limited to 3 pending bundles at a time.

#### Connectivity checks

- **FR-013**: The connectivity collector MUST run the health check of each data source in the bundle's org, or of those the user selected, from the Grafana server. It MUST include only data sources of that org that the requesting user is allowed to query. In an instance-wide bundle it MUST cover the requesting server admin's current org and say so in the summary.
- **FR-014**: For each data source whose plugin supports it, the bundle MUST contain a HAR recording at `connectivity/<datasource-uid>.har` with every HTTP exchange made during the check: method, address, request and response headers, request body, status, timing, certificate chain and the first 64 KB of the response body, all redacted per FR-022. Recording MUST be limited to that check and MUST NOT capture concurrent traffic.
- **FR-015**: Users MUST be able to add up to 10 (`connectivity_max_endpoints`) `http`/`https` addresses. Each MUST get a `GET` from the Grafana server, following up to 10 redirects, with a 15-second total limit, recorded in `connectivity/endpoints.har` in the same detail. Addresses with embedded credentials MUST be refused, and no Grafana, user or data source credentials may be sent.
- **FR-016**: Before every connection, including each redirect hop, the system MUST check the address actually being connected to. Loopback, unspecified, link-local and cloud metadata addresses MUST always be blocked for additional endpoints. Private network addresses are allowed by default because internal services are a primary use case; server admins MUST be able to deny or restrict destinations, and existing instance restrictions on data source destinations MUST also apply. The same rules MUST apply to recipe endpoints.
- **FR-017**: `connectivity/summary.json` MUST list each data source and endpoint with pass/fail, status code, name resolution result, resolved address, latency and certificate expiry, plus a reason for failed, blocked, timed-out or unsupported checks.
- **FR-018**: Each data source check MUST be time-limited, and one slow or failing target MUST NOT prevent the others or the bundle from completing.

#### Server log excerpt

- **FR-019**: The system MUST retain the most recent server log lines in bounded memory and include up to 2,000 (`server_log_lines`) in each bundle, at the level in force when they were logged.
- **FR-020**: In an org-scoped bundle, the excerpt MUST contain only lines the server itself attributed to that org when they were logged. Attribution MUST NOT rely on message text or other user-controlled content. Lines from other orgs and lines with no org MUST be withheld, and the excerpt MUST state how many were withheld without revealing their content. Instance-wide bundles MUST contain the unfiltered excerpt.
- **FR-021**: Share tokens and recipe content MUST NOT be written to the server log, including by request logging.

#### Redaction and viewing

- **FR-022**: Every file MUST be redacted before it is stored, so the archive, viewer, share page and copied commands all show the same redacted content. Redaction MUST cover:
  - values whose key contains `password`, `secret`, `token` or `key`, in addition to everything the settings redaction masks today;
  - in recordings: authentication and proxy-authentication headers, cookies in both directions, request signatures, credentials in addresses and query parameters, any configured data source secret wherever it appears (including encoded forms and custom headers), and credentials in request and response bodies such as issued access tokens;
  - in logs: authorization values, credentials in addresses, and key/value pairs matching the rules above.
- **FR-023**: Redacted values MUST be replaced by `*********`, leaving names and structure intact so support can see that a credential was sent. A file that cannot be redacted MUST be omitted and the omission noted in the bundle.
- **FR-024**: The viewer MUST show JSON and logs as text, recordings as a request list with detail pane, and the summary as a table. All bundle content MUST be treated as untrusted: never rendered as HTML or executed, including when a file is opened directly.
- **FR-025**: The viewer and share page MUST offer **Copy as cURL** for every recorded request, with placeholders for redacted values and all recorded values safely quoted.
- **FR-026**: When `public_keys` is set, archives MUST be encrypted as today. The viewer and share links MUST be unavailable for encrypted bundles; no unencrypted copy may be kept.

#### Share links

- **FR-027**: Users with `support.bundles:share` in the owning org MUST be able to create up to 3 active links per finished, unencrypted bundle, each with an optional label of up to 100 characters. The limit MUST hold under simultaneous requests.
- **FR-028**: A link MUST have the form `/support/shared/<token>`, with a token of 32 cryptographically random bytes, base64url-encoded. The full link MUST be shown only once, and only the token's SHA-256 hash stored. For links created by a recipe, FR-044 applies.
- **FR-029**: Anyone with a valid link MUST be able, without signing in, to list, view and download that one bundle's files. The link MUST give no other access and MUST NOT reveal org, user or link details beyond the bundle's content.
- **FR-030**: A link MUST stop working at the earliest of: its fixed expiry, revocation, or bundle deletion. Expiry MUST be set at creation (`share_link_ttl`, default and maximum 168 hours) and MUST NOT be extended by use. Validity MUST be checked on every request.
- **FR-031**: Shared pages and files MUST NOT be cached by intermediaries, indexed by search engines, or leak their address to other sites. Requests MUST be rate-limited, and unknown, expired and revoked links MUST give identical responses.
- **FR-032**: The bundle row MUST show each link's label, creation time, expiry, download count and last download, and offer **Revoke**. Deleting a bundle MUST revoke its links.
- **FR-033**: Setting `share_links_enabled = false` MUST prevent new links and stop existing ones.

#### Diagnostic recipes

- **FR-034**: Users MUST be able to paste or upload a recipe on the org or server admin **Recipes** page. The system MUST verify the Ed25519 signature over the canonical JSON (RFC 8785) of the `recipe` object and show publisher and all steps in plain language before anything can be applied. Verification MUST be repeated on the server at apply time.
- **FR-035**: Recipes MUST be refused if they are expired, lack an expiry, are malformed or ambiguous (for example duplicate fields), have an invalid signature, or contain an unknown step type.
- **FR-036**: A recipe applied in an org MUST be signed by the built-in publisher, an instance publisher or a publisher added by that same org. A recipe applied to the instance MUST be signed by the built-in or an instance publisher.
- **FR-037**: A valid signature MUST NOT grant permissions. Applying requires `support.bundles:create` in the target org, or instance-wide access for the instance, plus `support.bundles:share` if a step creates a link. Permissions MUST be checked again when a delayed step runs.
- **FR-038**: A `log_level` step MUST change the named logger to `info` or `debug`, without restart, for `durationMinutes` (1 to 1,440), and then restore the previous level. It MUST only ever increase detail.
- **FR-039**: A `log_level` step applied in an org MUST affect only activity the server attributes to that org. Applied to the instance, it MUST affect the whole server. Before applying, the user MUST be told which applies, and that activity not tied to an org, such as sign-in, needs an instance recipe.
- **FR-040**: Log-level changes MUST take effect on all running replicas within 1 minute, and end on all of them at the same deadline even if replicas cannot communicate. A restart MUST return that replica to its configured levels, and it MUST NOT resume the change.
- **FR-041**: `endpoint` and `collector` steps MUST add to the recipe's bundle, under the same limits and rules as a bundle created by hand (FR-007, FR-015, FR-016).
- **FR-042**: A `bundle` step MUST create one bundle, after `afterMinutes` (0 to 1,440), in the org or instance where the recipe was applied, with the listed and always-included collectors. A recipe MUST contain at most one `bundle` step. A scheduled bundle MUST survive a restart and be created only once in HA.
- **FR-043**: Each applied recipe MUST have a status card with state, publisher, who applied it, a countdown per `log_level` step and **Stop now**, which restores all levels that recipe changed on every replica within 1 minute. Scheduled bundles are unaffected by **Stop now**.
- **FR-044**: If a `bundle` step has `share: true`, a link MUST be created under the rules of FR-027 to FR-033. The status card MUST let a user with share permission reveal the full link once; the token MUST NOT be stored in readable form, so the link is generated when it is revealed.

#### Trusted publishers

- **FR-045**: The Grafana Labs Support key MUST be built in. Server admins MUST be able to add instance publishers through `recipe_publisher_keys`; removing one from configuration MUST end trust after restart.
- **FR-046**: Users with `support.publishers:write` in an org MUST be able to list, add and remove that org's publishers. Such publishers MUST be trusted in that org only, and the same key MUST be usable independently in many orgs. Built-in and instance publishers MUST be visible but not removable there.
- **FR-047**: A publisher's `keyId` MUST be derived by the server as the first 16 hex characters of the SHA-256 fingerprint of its public key. A key or display name that conflicts with a built-in, instance or same-org publisher MUST be refused. Verified recipes MUST show whether the publisher is built-in, instance-wide or added by this org.

#### Roles, configuration and rollout

- **FR-048**: `fixed:support.bundles:reader` and `fixed:support.bundles:writer` MUST keep their names; writer gains `support.bundles:share`; `fixed:support.publishers:writer` is new and holds `support.publishers:write`. With `org_bundles_enabled = true` these MUST be granted to the Admin basic role in each org and to Grafana Admin. With `false`, org-scoped features MUST be unavailable and grants revert to today's.
- **FR-049**: Editors and Viewers MUST receive no Support Center permissions by default.
- **FR-050**: The `[support_bundles]` settings MUST be `enabled` (true), `server_admin_only` (true), `public_keys` (empty), `org_bundles_enabled` (true), `share_links_enabled` (true), `share_link_ttl` (168h), `server_log_lines` (2000), `connectivity_max_endpoints` (10) and `recipe_publisher_keys` (empty), plus the destination restriction from FR-016. Invalid values MUST be reported at startup.
- **FR-051**: The feature MUST be controlled by the `supportCenter` toggle: off in 13.4 nightly, on by default in 13.5, removed at GA. With it off, today's behaviour MUST be unchanged and share links, recipes and level changes inactive.
- **FR-052**: Bundles that predate the feature MUST be treated as instance-wide.
- **FR-053**: The "Deprecated feature" notice on the current support bundles page MUST NOT be shown when Support Center is on.

#### Auditing and measurement

- **FR-054**: One info log line MUST be written per bundle created, downloaded, shared or deleted, link revoked, recipe applied or stopped, and publisher added or removed, with the relevant identifier, org, user login and link label. Anonymous share downloads MUST be recorded against the link, not a user.
- **FR-055**: Usage statistics MUST count bundles per scope, collectors selected, links created, share downloads, and recipes applied per publisher type (built-in, instance, org). Operational metrics MUST be `grafana_support_bundle_duration_seconds` (by scope) and `grafana_support_share_downloads_total` (no labels). Neither may contain org, user, address or token values.
- **FR-056**: The feature MUST work on single-node and HA installations with every supported database and without new external dependencies.

### Key Entities

- **Support bundle**: a point-in-time diagnostic archive. Has identifier, state, creator (login and user), owning org (`0` for instance-wide), scope, requested collectors, creation and expiry times, size, content, and the recipe that created it, if any.
- **Collector**: a named source of bundle content with scope, always-included and selected-by-default properties.
- **Connectivity result**: outcome for one data source or endpoint, with zero or more recorded exchanges.
- **Share link**: belongs to one bundle. Has token hash, label, creator, creation, expiry and revocation times, download count and last download. At most 3 active per bundle.
- **Recipe**: signed document with identifier, title, publisher key identifier, expiry and ordered steps.
- **Trusted publisher**: public key, derived key identifier and display name; built-in, instance-wide or owned by one org. Unique within its owner, not across orgs.
- **Recipe run**: one application of a recipe in an org or the instance, with publisher, who applied it and when, steps, state and resulting bundle.
- **Log-level change**: a time-limited increase in detail for one logger, tied to a recipe run and to one org or the whole instance.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org admin can go from opening Support to a finished default bundle in under 1 minute, for an org with up to 20 responsive data sources, with no server admin involved.
- **SC-002**: The median time from support's request to receiving a bundle falls from 2.6 days to under 4 hours within two quarters of GA.
- **SC-003**: Follow-up requests for logs fall from 61% to under 20% of bundle tickets, and requests to test connectivity by hand from 38% to under 10%.
- **SC-004**: Customers can enable and automatically end targeted debug logging in under 5 minutes, with no restart or configuration edit.
- **SC-005**: In multi-org testing, no org-scoped bundle contains any data from another org, and every cross-org access attempt on bundles, links, publishers and recipe runs is refused.
- **SC-006**: In a test with distinct known secrets in every supported data source authentication method, server settings and log lines, none can be found in any bundle file, viewer page, share page or copied command.
- **SC-007**: 100% of links stop working within 7 days of creation, and at the next request after revocation or bundle deletion.
- **SC-008**: 100% of recipe log-level changes end within 1 minute of their deadline or of **Stop now**, on every replica.
- **SC-009**: A support engineer without an account can open a shared bundle and find a failing request in under 2 minutes, regardless of bundle size.
- **SC-010**: Existing server-admin bundle scripts and unexpired download links work without modification.

## Assumptions

### Deviations from the PRD

These should be confirmed by the product manager and engineering lead before or during planning.

| PRD statement | Resolution | Reason |
|---|---|---|
| Requests recorded "exactly as the plugin sent it", with credentials, so cURL reproduces the failure (FR-7, §6.3) | Credentials are replaced by placeholders (FR-022, FR-025) | Bundles go to people without accounts, and org admins themselves cannot normally read back stored data source secrets. The key-name rule in PRD FR-11 would not catch headers, addresses or bodies. Support substitutes its own credentials to replay. |
| Full server log in every bundle, including org-scoped (FR-4, FR-10) | Org-scoped bundles contain only that org's lines (FR-020) | The log is shared by all orgs, 140 on Kestrel's instances. Instance-wide problems still need a server admin's bundle. |
| `log_level` steps change the whole running server for any org's recipe (FR-20, FR-21) | Org recipes affect only that org's activity (FR-039) | One org must not alter logging, load or data exposure for others. An org admin can add their own publisher key, so the signature is no safeguard here. Brightwater's `oauth.generic_oauth` case is served by an instance recipe. |
| Each download moves link expiry to 7 days later (§6.4) | Fixed expiry, never extended (FR-030) | Contradicts Goal 4 and PRD FR-17. For longer cases, a new link can be created while the bundle exists. |
| Download path "and check unchanged" (§8) | Address unchanged; owning-org check added (FR-003) | Permission alone would let any org admin open any org's bundle by identifier. |
| Publisher looked up by `keyId`, unique across the instance (§6.5, §7.2) | Trust and uniqueness are per org (FR-036, FR-046) | Otherwise one org's key would be trusted by all, and Kestrel's key could be added in only one of its 140 orgs. |
| Existing collectors unchanged, `plugins` and `folder-stats` are `org` scope (§2, §7.3) | Limited to one org in org-scoped bundles only (FR-008) | Both return every org's data today. |
| Any `http`/`https` endpoint, following redirects (FR-8) | Local and metadata addresses blocked on every hop; admins can restrict further (FR-016) | The server would otherwise return responses from internal services that the user cannot reach. |
| Recipe-created link is shown on the status card; only the hash is stored (FR-14, FR-20) | The link is generated when first revealed (FR-044) | A link created in the background cannot be shown later if only its hash is kept. |
| All replicas log at the same level; a restart restores the level (§6.5, FR-20) | A restarted replica does not resume the change (FR-040) | The requirement that a restart restores levels takes precedence. |

### Decisions on open questions

- HAR bodies are shown as text only, matching the design preference and avoiding execution of untrusted content.
- 2,000 log lines is the default everywhere, including Cloud; operators can change it.
- "Download as zip" and a `profile` recipe step are out of scope for this release.

### Other assumptions

- Out of scope, per the PRD: remote sessions, automatic portal upload, continuous log shipping, and changes to what existing collectors gather for instance-wide bundles.
- Private network endpoints stay allowed by default because the main use cases (corporate proxy, internal gateway) need them. Hosted and multi-tenant operators, including Grafana Cloud, are expected to configure restrictions.
- `share_link_ttl` can shorten but not exceed 7 days, since Goal 4 is unconditional. Changing it does not affect existing links.
- With `server_admin_only = true`, people who are not server admins but were given support bundle roles individually now get access to their org's bundles only. This change belongs in the upgrade notes.
- Log lines with no org are withheld from org-scoped bundles even on single-org instances, because org admins are not necessarily trusted with server-level information.
- Limits not in the PRD (3 pending bundles per org, 100-character labels, 1,440-minute maximum delay, one bundle step per recipe) are initial defaults chosen to bound resource use.
- A recipe is not tied to one customer and can be applied more than once until it expires, by anyone who trusts its publisher.
- SC-002 and SC-003 targets are proposed here; the PRD gives only the baselines. They are measured from support ticket data.

### Dependencies and findings for planning

- Grafana Labs must supply the production Support public key and safeguard the private key before public preview.
- The current support bundles page announces that the feature is deprecated and will be removed. This PRD is taken to supersede that; product should confirm.
- The repository already records data source HTTP traffic for on-demand diagnostics, but deliberately without redaction and for queries rather than health checks. It is a possible starting point only if FR-022 is met.
- Today's redaction covers settings only, and its key list is narrower than PRD FR-11 describes; there is no redaction step applied to all bundle files.
- Request logging records the requested path today, which would include share tokens unless changed (FR-021).
- Periodic bundle cleanup currently runs only at startup and once more a day later, and does not remove bundles stuck in progress. FR-011 needs both corrected.
- Server log lines are not consistently labelled with an org. The usefulness of org-scoped excerpts and org-limited debug logging depends on that coverage, which should be assessed early, starting with data source activity.
- The PRD relies on an existing shared settings poller and background scheduler for HA. Planning should confirm that these exist and meet FR-040 and FR-042.
- Repository policy requires backend and frontend changes to be delivered in separate pull requests. User documentation is needed for the new pages, settings, roles and recipe format.
