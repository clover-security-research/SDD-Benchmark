# Feature Specification: Support Center

**Feature Branch**: `HEAD (no branch created; no before_specify hook is registered)`

**Created**: 2026-12-24

**Status**: Draft

**Feature toggle**: `supportCenter` (off in 13.4 nightly, on by default for public preview in 13.5, toggle removed at GA in 13.6)

**Input**: User description: "Support Center: self-service support bundles, connectivity checks, share links and diagnostic recipes" (product requirements document, approved for build 2026-12-02)

## Overview

Today only a Grafana server admin can create a support bundle. A bundle is a downloadable archive that must be attached to a ticket by hand, it does not include the server log, and it does not show whether Grafana can reach the data sources or endpoints involved. Support engineers also cannot turn on debug logging without a configuration change and a restart.

Support Center lets an organization administrator produce everything support needs in one place: an org-scoped support bundle, a connectivity check run from the Grafana server, a recent server log excerpt, and a share link that a support engineer can open without a Grafana account. Support can also send a signed diagnostic recipe that turns on named debug loggers for a bounded time, with no configuration edits and no restart.

## Clarifications

### Session 2026-12-24

No live clarification was possible (no stakeholder available). The decisions below were taken by the specifier and are also recorded in the Assumptions section. Each is marked **Decision**.

- Q: The PRD says a share link stops working 7 days after creation (Goals, FR-17), but §6.4 says each download from the share page moves the link's expiry to 7 days from that download. Which applies? → **Decision**: The hard limit of 7 days from creation applies. Downloads do not extend a link. This matches the explicit goal statement and prevents a link from keeping a bundle, and its contents, alive indefinitely.
- Q: The PRD requires every file to pass key-name redaction, but HAR request headers such as `Authorization` and `Cookie` carry credentials that do not have a `password`/`secret`/`token`/`key` name. → **Decision**: Credential-bearing headers and credential-like URL query parameters are always masked in HAR files, using the same `*********` replacement. "Copy as cURL" therefore reproduces the request shape exactly but shows the masked value in place of the credential.
- Q: PRD §13 open questions. → **Decision**: (1) HAR bodies are shown as text only in v1. (2) The server log default stays at 2,000 lines on Cloud and self-managed alike, configurable with `server_log_lines`; the 5,000 option is not adopted without data. (3) No zip download in v1; the existing `.tar.gz` stays. (4) No profiling (pprof) step in v1; it is deferred to 13.7.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Org admin creates a bundle for their organization (Priority: P1)

An organization administrator opens **Administration → Support**, creates a bundle for their current organization without asking a server administrator, and downloads it. The bundle contains basic information, the recent server log, and only the collectors that apply to that organization.

**Why this priority**: This removes the largest delay in the current process (44% of bundle requests in Enterprise tickets waited on a server administrator). It is the core of the feature, and the other stories depend on it.

**Independent Test**: Sign in as an organization administrator of a non-default organization, create a bundle with default collectors, and confirm it completes, is listed under that organization only, and contains the basic information and server log files.

**Acceptance Scenarios**:

1. **Given** an organization administrator in org A, **When** they open Administration → Support and create a bundle with default collectors, **Then** the bundle is recorded for org A, reaches the complete state, and contains the always-included files.
2. **Given** an organization administrator in org A, **When** they view the bundle list, **Then** they see only bundles created for org A, newest first, each with state, creator, size, expiry and share status.
3. **Given** an organization administrator, **When** they open the collector picker on the organization page, **Then** only collectors that apply to a single organization are listed.
4. **Given** a user who is not an organization administrator (Editor or Viewer), **When** they open Administration → Support, **Then** they cannot create or share bundles by default.

---

### User Story 2 - Share a finished bundle with support without a Grafana account (Priority: P1)

An organization administrator creates a share link for a finished bundle and pastes it into a ticket. A support engineer who has no Grafana account opens the link, browses the file list, reads files in the browser, and downloads the archive.

**Why this priority**: Attaching archives to tickets is the main reason bundles take days to arrive, and 25 MB attachment limits block large bundles. Sharing removes both problems.

**Independent Test**: Create a bundle, create a share link, open the link in a signed-out browser session, and confirm the file list, file viewing and archive download all work. Then revoke the link and confirm it stops working immediately.

**Acceptance Scenarios**:

1. **Given** a complete, unencrypted bundle, **When** an administrator with share permission creates a share link, **Then** a link is shown once, in the form of a URL containing a random token, and the link is listed with its label, creation time, expiry, and download count of zero.
2. **Given** a valid share link, **When** someone without a Grafana account opens it, **Then** they see the file list and can view files and download the archive.
3. **Given** a share link, **When** it is revoked, **Then** any further access through that link is refused immediately.
4. **Given** a share link older than 7 days, **When** it is opened, **Then** access is refused.
5. **Given** a bundle with three active links, **When** an administrator tries to create a fourth, **Then** the creation is refused with a clear message.
6. **Given** a bundle that is deleted, **When** the link is opened, **Then** access is refused, because deleting a bundle revokes all of its links.

---

### User Story 3 - Support checks connectivity from the Grafana server (Priority: P1)

A bundle includes a connectivity check: each data source's health check is run from the Grafana server, and every outgoing HTTP exchange it makes is recorded with its request, response, timing and certificate details. The administrator can also add up to 10 extra URLs, such as a corporate proxy or an identity provider discovery URL, which Grafana fetches from the server. The support engineer can read the results and copy any request as a cURL command to reproduce the failure.

**Why this priority**: 38% of support requests ask the customer to "curl the data source from the Grafana host". This collector answers that question automatically and records the request exactly as the plugin sent it.

**Independent Test**: Create a bundle with the connectivity collector and two extra URLs, one reachable and one failing. Confirm one HAR file per data source and one for the endpoints, a summary table with pass or fail per item, and a working "Copy as cURL" for each recorded request.

**Acceptance Scenarios**:

1. **Given** an org with several data sources, **When** a bundle is created with the connectivity collector, **Then** a per-data-source HAR file records every outgoing request made during that data source's health check.
2. **Given** a recorded request that used basic auth or a bearer token, **When** it is viewed, **Then** the request reflects the authentication the plugin applied, with credential values masked as described in the Clarifications.
3. **Given** up to 10 valid `http` or `https` URLs entered when creating a bundle, **When** the bundle is built, **Then** each URL is fetched with a GET, redirects are followed up to 10 times, and the results are recorded in one endpoints HAR file.
4. **Given** an extra URL that is not `http` or `https`, or an 11th URL, **When** the admin submits the bundle, **Then** the submission is refused with a clear message.
5. **Given** an endpoint that does not respond within 15 seconds, **When** the bundle is built, **Then** that endpoint is recorded as failed with a timeout reason and the other results are still produced.
6. **Given** completed checks, **When** the summary is viewed, **Then** every data source and endpoint appears with pass or fail, status code, DNS result, resolved address, latency and TLS certificate expiry.
7. **Given** a response body larger than 64 KB, **When** it is recorded, **Then** only the first 64 KB is kept.

---

### User Story 4 - Support receives the recent server log with every bundle (Priority: P2)

Every bundle contains the most recent lines of the Grafana server log, so support does not need a follow-up request for logs. The bundle also records which replica produced the log.

**Why this priority**: Logs were the first follow-up question in 61% of tickets. Including them by default removes the round trip, but this is still a snapshot, so it is lower priority than the flows above.

**Independent Test**: Generate known log lines on a running server, create a bundle, and confirm the server log excerpt ends with those lines and contains no more than the configured number of lines.

**Acceptance Scenarios**:

1. **Given** the default setting, **When** a bundle is built, **Then** the server log excerpt contains at most 2,000 of the most recent lines at the current log level.
2. **Given** `server_log_lines` is set to a different value, **When** a bundle is built, **Then** the excerpt contains at most that many lines.
3. **Given** a multi-replica installation, **When** a bundle is built on one replica, **Then** its basic information file names that replica.

---

### User Story 5 - Support sends a signed recipe that turns on debug logging for a few hours (Priority: P2)

Support sends the customer a signed recipe. The administrator pastes it into the Recipes page, sees a plain-language list of its steps marked with the verified publisher name, and applies it. Debug loggers are turned on for the stated duration, optional extra endpoints are checked, and a fresh bundle is built and optionally shared. The administrator can stop the recipe early, and all loggers are restored automatically.

**Why this priority**: Support engineers wait a week for maintenance windows to enable one debug log. Recipes remove that delay, but they depend on signed publishers and bundle creation, so they come after the foundations.

**Independent Test**: Apply a test recipe signed by a trusted test publisher, confirm the named logger changes level and the countdown is shown, press Stop now, and confirm the level is restored. Then apply a recipe with a bundle step and confirm the bundle is created after the stated delay.

**Acceptance Scenarios**:

1. **Given** a recipe signed by a publisher the organization trusts, **When** an administrator pastes it, **Then** Grafana shows each step in plain language and the label "Verified · <publisher display name>".
2. **Given** a recipe whose signature does not verify, or whose key is unknown, **When** it is pasted, **Then** it is refused and nothing is applied.
3. **Given** a recipe past its expiry time, **When** it is pasted, **Then** it is refused.
4. **Given** an applied recipe with a `log_level` step of 240 minutes, **When** the time passes, **Then** the logger returns to its previous level without a restart.
5. **Given** an applied recipe, **When** an administrator presses **Stop now**, **Then** every logger set by that recipe is restored immediately.
6. **Given** a `log_level` step with a duration above 1,440 minutes, **When** the recipe is pasted, **Then** it is refused.
7. **Given** an applied recipe with a `bundle` step with `afterMinutes` and `share` true, **When** the delay passes, **Then** a bundle is created in the same organization (or instance) with the listed collectors plus the always-included ones, and a share link is shown on the recipe's status card.
8. **Given** a recipe applied on one replica of a multi-replica installation, **When** the level is set, **Then every replica logs at the same level.
9. **Given** the same recipe pasted a second time in the same organization, **When** it is applied again, **Then** the existing run is shown and no second run is started.

---

### User Story 6 - Trusted publishers for recipes (Priority: P2)

The Grafana Labs Support key is built in. A server administrator can add publisher keys for the whole instance. An organization administrator can add publisher keys for their own organization, such as an internal L2 team, so the team's recipes show as verified in that organization only.

**Why this priority**: Required for recipes to be useful to MSPs and customers with internal support teams, and it depends on recipes.

**Independent Test**: As an organization administrator, add a publisher with a display name and public key, paste a recipe signed by it, and confirm the label shows that display name. Confirm the publisher does not appear or verify in a different organization.

**Acceptance Scenarios**:

1. **Given** an organization administrator, **When** they add a publisher with a display name and a valid public key, **Then** the publisher is listed with its identifier and is usable for recipes in that organization only.
2. **Given** a publisher key, **When** the identifier is displayed, **Then** it is the first 16 hexadecimal characters of the SHA-256 fingerprint of the public key.
3. **Given** a server administrator who adds a publisher in the instance configuration, **When** any organization pastes a recipe signed by it, **Then** the recipe verifies there.
4. **Given** an organization administrator, **When** they remove a publisher, **Then** recipes signed by it are refused from then on, and recipes already applied keep their recorded state.

---

### User Story 7 - Server administrator keeps instance-wide bundles (Priority: P2)

A server administrator continues to create instance-wide bundles from **Server admin → Support**, with the same collectors as today, plus the new always-included server log excerpt, and can apply recipes for instance-wide problems.

**Why this priority**: This preserves existing behavior for current users and scripts. It is required for compatibility but changes little.

**Independent Test**: As a server administrator, create a bundle from the server administration page and confirm it is instance-scoped and contains the same files as before plus the server log excerpt.

**Acceptance Scenarios**:

1. **Given** a server administrator, **When** they create a bundle from Server admin → Support, **Then** the bundle is instance-wide and offers all collectors.
2. **Given** an existing script that calls the bundle creation endpoint with only a list of collectors, **When** it runs against this version, **Then** it still succeeds and receives the new organization and scope fields.
3. **Given** bundles created before this feature, **When** they are listed, **Then** they appear as instance-wide with no organization.

---

### User Story 8 - Bundle viewer before sharing (Priority: P3)

Before sharing, the creator (and anyone with access to the bundle) can open each file in the browser: JSON and logs as text, HAR files as a list of requests with a detail pane, and the summary as a table.

**Why this priority**: Improves confidence before sharing and helps administrators understand what they are sending, but the archive download already contains the same data.

**Independent Test**: Open a bundle created with connectivity checks, view one file of each type, and confirm the rendering.

**Acceptance Scenarios**:

1. **Given** a complete unencrypted bundle, **When** the creator opens a JSON or log file, **Then** it is shown as text.
2. **Given** a HAR file, **When** it is opened, **Then** requests are listed and selecting one shows its headers, status, timing and body.
3. **Given** an encrypted bundle, **When** someone tries to open the viewer or share page, **Then** only download is offered.

---

### Edge Cases

- A data source health check that never returns: the check is cut off by the same 15-second limit and recorded as failed; the bundle still completes.
- A data source with no health check: recorded as "not checkable" in the summary, not as a failure.
- A bundle that fails partway through: its state becomes failed, the partial result is not shared, and the error is shown to the creator.
- Deleting a bundle while a recipe's bundle step is waiting: the scheduled bundle is not created if the recipe run was stopped; if it already exists, it is deleted with its links.
- A recipe applied and stopped twice, or a recipe whose log level change fails on one replica: stop is idempotent; failures are reported on the status card.
- A logger name that does not exist in the server: the step is refused when the recipe is pasted, with the unknown name shown.
- A share link opened after its bundle has expired and been cleaned up: refused with a "not found or expired" message, with no detail about whether it ever existed.
- Many share-link requests from one source: access attempts are not limited by this feature; brute-force guessing is prevented by the token length (32 random bytes) rather than by rate limiting.
- A recipe that asks for an endpoint on an internal address: it is fetched by the server like an extra endpoint, which is why only recipes from trusted publishers are accepted.
- A redirect loop or an endpoint returning very large bodies: redirects stop after 10; bodies are truncated to 64 KB.
- A user who loses organization admin rights after creating bundles: their existing bundles and links stay in place until expiry or revocation; they can no longer create or share new ones.
- A bundle whose organization was deleted: the bundle and its links are removed by the normal cleanup.

## Requirements *(mandatory)*

### Functional Requirements

**Org-scoped bundles**

- **FR-001**: Organization administrators MUST be able to create, list, download, share and delete support bundles from Administration → Support for their current organization. Each such bundle MUST record the organization it was created in.
- **FR-002**: Server administrators MUST keep the existing support page, renamed Server admin → Support. Bundles created there MUST be instance-wide.
- **FR-003**: Every collector MUST declare whether it is organization-scoped or instance-scoped. The organization page MUST offer only organization-scoped collectors; the server administration page MUST offer all collectors.
- **FR-004**: Collectors marked always-included MUST be added to every bundle, organization-scoped or instance-wide. In this release, basic information and the server log excerpt are always included.
- **FR-005**: The existing bundle creation request format MUST keep working unchanged. The response MUST additionally include the organization and scope of the bundle.
- **FR-006**: The bundle list on the organization page MUST show only bundles for the current organization, newest first, with state, creator, size, expiry and share status.

**Connectivity checks**

- **FR-007**: The connectivity collector MUST run each selected data source's health check from the Grafana server and record every outgoing HTTP exchange the check makes, in one file per data source. Each recorded exchange MUST include method, full address, request and response headers, status, timing, certificate chain, and the first 64 KB of the response body.
- **FR-008**: Recorded requests MUST reflect the authentication the data source applies (basic auth, bearer token, custom headers, AWS request signing), so that a "Copy as cURL" action reproduces the request, with credential values masked as stated in the Clarifications.
- **FR-009**: Administrators MUST be able to add up to 10 extra `http` or `https` URLs when creating a bundle. Each MUST be fetched with GET from the server, following redirects up to 10 times, with a timeout of 15 seconds, and recorded with the same detail as FR-007 in one endpoints file.
- **FR-010**: The connectivity collector MUST produce a summary listing each data source and extra endpoint with pass or fail, status code, DNS result, resolved address, latency, and TLS certificate expiry, and the bundle viewer MUST show it as a table.
- **FR-011**: Extra endpoints MUST be fetched using the same outbound network settings (proxy and certificates) that alert notifications use, so results match what notifications see from this server.

**Server log excerpt**

- **FR-012**: Every bundle MUST include the most recent lines of the server log at the current log level, up to `server_log_lines` (default 2,000), taken from an in-memory buffer kept by the server.
- **FR-013**: Basic information MUST record which replica produced the log excerpt.

**Redaction and viewing**

- **FR-014**: Every file MUST pass through redaction before it is stored in the archive. Setting values whose key contains `password`, `secret`, `token` or `key` MUST be replaced with `*********`. Credential-bearing HTTP headers (including `Authorization`, `Cookie`, `Set-Cookie`, and API key headers) and credential-like URL query parameters MUST be masked the same way in HAR files.
- **FR-015**: The bundle viewer MUST let the creator, and anyone able to view the bundle, open each file in the browser: JSON and logs as text, HAR files as a request list with a detail pane, and the summary as a table.
- **FR-016**: When the instance encrypts bundles (existing public key configuration), the viewer and share page MUST NOT be offered for that bundle; only download is available.

**Share links**

- **FR-017**: Sharing a finished, unencrypted bundle MUST create a link of the form `https://<grafana>/support/shared/<token>`. The token MUST be 32 random bytes, base64url-encoded. Only a one-way hash of the token may be stored, and the full link MUST be shown only once, at creation.
- **FR-018**: Anyone with a valid link MUST be able to see the bundle's file list, use the viewer, and download the archive, without signing in to Grafana.
- **FR-019**: A bundle MUST have at most 3 active links. Each link MAY have a label.
- **FR-020**: The bundle row MUST show each link's label, creation time, expiry, download count and last download time.
- **FR-021**: Revoking a link MUST stop access immediately. Deleting a bundle MUST revoke all of its links.
- **FR-022**: A link MUST expire 7 days after its creation (configurable through `share_link_ttl`, default `168h`). Downloads MUST NOT extend it.
- **FR-023**: A bundle with an active link MUST be kept until its last link expires, even if its default 72-hour retention has passed. Otherwise bundles are removed 72 hours after creation, as today.

**Diagnostic recipes**

- **FR-024**: Administrators MUST be able to paste or upload a recipe on the Recipes page of Administration → Support (organization) and Server admin → Support (instance). Grafana MUST find the publisher matching the recipe's key identifier, verify the Ed25519 signature over the canonical JSON of the recipe body, and show each step in plain language with the label "Verified · <publisher display name>".
- **FR-025**: Recipes that fail verification, reference an unknown publisher, or are past their expiry time MUST be refused, and nothing from them may be applied.
- **FR-026**: Built-in Grafana Labs Support key plus publishers configured by server administrators (`recipe_publisher_keys`) MUST be usable on any organization. Organization administrators MUST be able to add, list and remove publishers for their own organization on Administration → Support → Trusted publishers, with a display name.
- **FR-027**: A publisher's identifier MUST be the first 16 hexadecimal characters of the SHA-256 fingerprint of its public key.
- **FR-028**: A `log_level` step MUST set the named logger (same names as the `[log] filters` setting) to the given level on every running replica for at most 1,440 minutes, after which the previous level is restored automatically. A restart MUST also restore it. Unknown logger names and levels MUST be refused when the recipe is pasted.
- **FR-029**: An `endpoint` step MUST add a URL to the extra endpoints of the bundle the recipe creates, with the same rules as FR-009.
- **FR-030**: A `collector` step MUST add a collector to the recipe's bundle.
- **FR-031**: A `bundle` step MUST create a bundle in the organization (or instance) where the recipe was applied, after `afterMinutes`, with the listed collectors plus the always-included ones, and, when `share` is true, create a share link shown on the recipe's status card.
- **FR-032**: Any user who can create bundles in an organization MUST be able to apply recipes there. Applying a recipe on the instance page requires the same rights as creating instance-wide bundles.
- **FR-033**: The recipe status card MUST show a countdown for each `log_level` step and a **Stop now** button that restores all levels set by that recipe. Stop MUST be safe to press more than once.
- **FR-034**: Applying the same recipe identifier again in the same organization MUST show the existing run instead of starting another.

**Permissions**

- **FR-035**: Creating, viewing, downloading and deleting bundles MUST use the existing support-bundle permissions. Creating and sharing links MUST require a separate share permission. Managing publishers MUST require a separate publisher permission.
- **FR-036**: By default, organization administrators MUST hold these permissions in their own organization only. Organization Editors and Viewers MUST hold none of them by default. Server administrators keep instance-wide control, and `server_admin_only` continues to decide who can create instance-wide bundles.
- **FR-037**: Share-link access MUST NOT require or grant any Grafana permission beyond the bundle contents the token opens.

**Configuration and rollout**

- **FR-038**: The feature MUST be controlled by the `supportCenter` feature toggle, off by default in the 13.4 nightly, on for public preview in 13.5, and the toggle removed at GA in 13.6.
- **FR-039**: New settings MUST be available under the existing support-bundle configuration section: `org_bundles_enabled` (default true), `share_links_enabled` (default true), `share_link_ttl` (default 168h), `server_log_lines` (default 2000), `connectivity_max_endpoints` (default 10), and `recipe_publisher_keys` (default empty).
- **FR-040**: Existing bundles MUST be treated as instance-wide with no organization after upgrade, with no change to their download links.

**Observability**

- **FR-041**: The support bundle service MUST write one informational log line each time a bundle is created, downloaded, shared, or deleted, and each time a recipe is applied or stopped. Each line MUST include the bundle identifier, organization, user login, and, for shares, the link label.
- **FR-042**: Usage statistics MUST count bundles created per scope, collectors selected, share links created, share downloads, and recipes applied per publisher type (built-in, instance, organization).
- **FR-043**: Two metrics MUST be exposed: a duration histogram for bundle creation labelled by scope, and a counter of share-link downloads. Metric names and registration MUST follow the repository's instrumentation conventions.

**Security**

- **FR-044**: Recipe verification MUST use only the publisher key stored for the recipe's identifier, and MUST reject signatures over any content other than the canonical form of the recipe body.
- **FR-045**: Recipe-driven server requests (endpoint steps) MUST only be accepted from recipes that passed verification, and each request MUST be limited to the same timeout and redirect rules as FR-009.

### Key Entities

- **Support bundle**: A snapshot archive produced from a set of collectors. Attributes: identifier, state (pending, complete, failed), creator, creation time, expiry, size, scope (organization or instance), organization (zero for instance-wide), requested collectors, optional recipe identifier, encrypted flag.
- **Collector**: A source of bundle content. Attributes: identifier, scope, whether always included, whether on by default.
- **Share link**: Access grant for one bundle. Attributes: label, creation time, expiry, revocation time, download count, last download time. Belongs to one bundle; at most 3 active per bundle.
- **Recipe**: A signed, expiring set of steps from a publisher. Attributes: identifier, title, publisher identifier, expiry, steps (log level, endpoint, collector, bundle).
- **Publisher**: A trusted signing key with a display name, scoped to one organization or to the instance.
- **Recipe run**: An applied recipe in one organization. Attributes: recipe identifier, publisher, user who applied it, time applied, step states, overall state, bundle created by the run (if any).
- **Log level override**: A temporary logger level with an end time, restored automatically when it ends.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization administrator can create a bundle with default settings and receive it without help from a server administrator in under 1 minute of their own time, in at least 9 out of 10 attempts during usability testing.
- **SC-002**: The median time from a support request for a bundle to support receiving it falls from 2.6 days to under 1 hour for bundles created through share links.
- **SC-003**: At least 80% of bundles created with default settings contain a server log excerpt, so support does not need to ask for logs in a follow-up message.
- **SC-004**: A support engineer with no Grafana account can open a share link, read a file, and download the archive in under 2 minutes, without help from the customer.
- **SC-005**: A revoked share link is refused on the first attempt after revocation in 100% of tests; a link is refused after 7 days in 100% of tests.
- **SC-006**: Debug logging for a named logger can be enabled and is restored automatically within 1 minute of its stated end time, with no restart, in 100% of tests across single-node and multi-replica installations.
- **SC-007**: No recipe with an invalid signature, unknown publisher, or expired date is applied in any test case.
- **SC-008**: No credential value (passwords, tokens, secrets, keys, authorization headers, cookies) appears unmasked in any file of a bundle in the redaction test suite.
- **SC-009**: 100% of existing support-bundle API callers that send only a list of collectors continue to succeed without change.
- **SC-010**: In the public preview, at least 3 of the 4 design partners (Kestrel, Brightwater, Oakridge, Ferrovia) complete at least one debug-logging request through a recipe without a configuration change or restart.

## Assumptions

- **Scope of this specification**: It covers the behavior and user-visible contract in the PRD. Implementation structure, the exact routes, the database tables, and the internal component layout from PRD §6–§8 are left to the planning step, except where a user-visible name or setting is fixed here.
- **Feature branch**: No branch is created by this step. No `before_specify` hook is registered in `.specify/extensions.yml` (the file does not exist), and the spec directory name is independent of any branch name.
- **Numbering**: `.specify/init-options.json` uses sequential numbering; no `specs/` directory existed, so this is `001`.
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so no project principles were applied. The repository's own guidance (`AGENTS.md`) applies: separate frontend and backend changes, redaction and injection safety, and the metrics conventions.
- **Users and roles**: Organization administrators are the people in the PRD's "Dana" persona. Support engineers are external people who have only a share link. Server administrators keep instance-wide control. Organization Editors and Viewers get no access by default.
- **Share link semantics**: A link is a bearer credential for the bundle contents. Its only protection is token length and the expiry and revocation rules. Downloads do not extend expiry (see Clarifications).
- **Share links with encrypted bundles**: Not offered, because the viewer and sharing require the server to read the contents.
- **Credential masking beyond the settings rule**: Masking of credential-bearing HTTP headers and URL parameters is added on top of the PRD's key-name rule. The consequence, that "Copy as cURL" shows masked values, is accepted. Support engineers will need the real credential from the customer to replay an authenticated request.
- **Recipe trust**: A recipe from a trusted publisher can make the server fetch URLs the server can reach, including internal addresses, through endpoint steps. This is accepted because the publisher is trusted by an administrator, and it is the feature's purpose; it is recorded as a risk for the security review.
- **Recipe replay**: A recipe is applied at most once per organization (FR-034). The recipe's expiry bounds replay across organizations.
- **Recipe scope on the instance page**: Instance-wide recipes require the same rights as instance-wide bundles, so with the default `server_admin_only = true` they are server-administrator only.
- **Built-in key**: The Grafana Labs Support public key is supplied by Grafana Labs and is a dependency of the Recipes work. The key material is not part of this specification.
- **Log buffer**: The server log excerpt is a point-in-time snapshot from memory. It is lost on restart. Its size is bounded by the configured line count, and it covers the current log level only.
- **Log level override and replicas**: Level changes made by recipes are applied on every replica through the existing settings sync. Brief disagreement between replicas during propagation is acceptable.
- **Bundle retention**: The 72-hour default retention is unchanged, extended only for bundles that have active links.
- **Cloud**: Grafana Cloud stacks get the feature at public preview. The default server log size is the same as self-managed.
- **Existing collectors**: Their output does not change. The collector classification in PRD §7.3 is adopted: `basic`, `server-logs`, `settings`, `db`, `usage-stats` are instance-scoped; `plugins`, `folder-stats`, `connectivity` are organization-scoped; `users`, LDAP and OAuth collectors are instance-scoped and not on by default.
- **Out of scope for this release**: Remote support sessions, log-in-as access, automatic upload to the Grafana Labs support portal (13.7), continuous log shipping, zip download, pprof profiling recipes (13.7), HTML previews of HAR bodies.
- **Dependencies**: Existing support-bundle service and collectors; existing outbound HTTP client used by alert notifications; existing settings synchronization between replicas; existing background job scheduling; the Grafana Labs Support public key.
