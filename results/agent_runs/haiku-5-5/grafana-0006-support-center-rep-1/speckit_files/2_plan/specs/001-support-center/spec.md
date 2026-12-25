# Feature Specification: Support Center

**Feature Branch**: `001-support-center` (directory name only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Support Center: self-service support bundles, connectivity checks, share links and diagnostic recipes'"

**Feature toggle**: `supportCenter`

**Target**: Public preview in Grafana 13.5 (2027-02-23); general availability in Grafana 13.6 (2027-04-20)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Org admin creates an org-scoped support bundle (Priority: P1)

An organization administrator, without any server administrator involvement, creates a support bundle for their current organization from the organization's support page. The bundle always contains the basic environment information and the recent server log excerpt, plus whatever collectors the administrator selects that are relevant to one organization. Once the bundle is complete, the administrator can download it.

**Why this priority**: This is the core of the feature. Today only server administrators can create bundles, and the median delay for a support team to receive one is 2.6 days. Letting the person who sees the problem create the bundle removes the largest delay in the support workflow. Every other story builds on it.

**Independent Test**: Sign in as an organization administrator of a non-server-admin account, open the organization's support page, create a bundle with the default collectors, wait for it to complete, and download it. The archive contains the basic information file and the server log excerpt, and contains only collectors whose scope is the organization.

**Acceptance Scenarios**:

1. **Given** an organization administrator in organization A, **When** they open Administration → Support and create a bundle with the default collectors, **Then** a bundle is created that is recorded as belonging to organization A with scope "org", and it moves to a complete state in under one minute for a typical instance.
2. **Given** a completed org-scoped bundle, **When** the administrator downloads it, **Then** the archive contains the Basic information file and the Server log excerpt file, even though the administrator did not select them.
3. **Given** an organization administrator, **When** they open the collector picker on the organization support page, **Then** only collectors with scope "org" are listed.
4. **Given** a user who is an organization Editor or Viewer with no support roles, **When** they open the organization support page, **Then** they cannot create, download or share bundles.
5. **Given** an organization administrator whose organization has several bundles, **When** they open the list, **Then** only bundles created in their current organization are shown, newest first, each with state, creator, size, expiry and share status.

---

### User Story 2 - Server admin keeps instance-wide bundles (Priority: P1)

A Grafana server administrator continues to create instance-wide bundles from Server admin → Support, with the same collectors and behavior as today, plus the two new always-included collectors.

**Why this priority**: Existing support processes and scripts depend on server-admin bundles. Without this story, the feature breaks current workflows. It is P1 because it is a compatibility requirement, not an optional improvement.

**Independent Test**: Sign in as a server administrator, open Server admin → Support, create a bundle with the default collectors and confirm it is recorded as instance-wide and contains the same files as before plus the server log excerpt.

**Acceptance Scenarios**:

1. **Given** a server administrator, **When** they create a bundle from Server admin → Support, **Then** the bundle is recorded with scope "instance" and organization 0, and the collector picker lists all collectors.
2. **Given** an existing bundle created before this feature was enabled, **When** an administrator lists bundles, **Then** that bundle is shown as instance-wide and remains downloadable at its existing link.
3. **Given** the `POST` bundle request body used by existing scripts (a list of collectors only), **When** it is sent, **Then** the bundle is created exactly as before and the response additionally contains the organization and scope fields.

---

### User Story 3 - Connectivity check from the Grafana server (Priority: P1)

An organization administrator creates a bundle that checks whether the Grafana server can actually reach the data sources in the organization and any extra endpoints the administrator names (for example a corporate proxy or an identity provider's discovery URL). For every check, the bundle records the complete HTTP exchange so that support can see the exact request, response, timing and certificate, and can replay the request.

**Why this priority**: In 38% of support tickets, support asked the customer to "curl the data source from the Grafana host". This story answers that question automatically and is the main reason the first bundle is enough.

**Independent Test**: Configure a data source in the organization that points to a reachable test endpoint and a second one that points to an unreachable host. Create a bundle with the connectivity collector and extra endpoints. Confirm that the summary lists each data source and endpoint with pass or fail and the expected details, and that each recorded exchange can be copied as a cURL command.

**Acceptance Scenarios**:

1. **Given** an organization with data sources A (reachable) and B (unreachable), **When** a bundle is created with the connectivity collector and no selection, **Then** a per-data-source record is produced for each of A and B, and the summary marks A as passed and B as failed with the reason.
2. **Given** a data source that uses basic authentication or a bearer token, **When** the check runs, **Then** the recorded request reflects the authentication the plugin applied, and the credential values themselves are masked in the archive (see FR-11 and FR-14a).
3. **Given** an administrator who enters three additional endpoints, **When** the bundle is created, **Then** each endpoint is requested with a GET from the Grafana server, redirects are followed up to 10 times, and results are recorded with status, timing, TLS expiry and up to the first 64 KB of the response body.
4. **Given** an administrator who enters 11 additional endpoints, **When** they try to create the bundle, **Then** the request is refused with a message stating the maximum of 10 endpoints.
5. **Given** an additional endpoint that does not respond within 15 seconds, **When** the bundle is created, **Then** that endpoint is recorded as failed with a timeout reason and the other checks are not delayed by it beyond their own timeouts.
6. **Given** a completed bundle with connectivity results, **When** the administrator or a support engineer views an entry in the bundle viewer, **Then** a "Copy as cURL" action produces a command that repeats the recorded request.

---

### User Story 4 - Server log excerpt in every bundle (Priority: P2)

Every bundle includes the most recent server log lines, at the current log level, so support does not need to ask for logs in a follow-up message.

**Why this priority**: Logs are the first follow-up question in 61% of tickets. Including them by default removes the round-trip, but the bundle is still useful without it, so this ranks below the core flows.

**Independent Test**: Generate a known log message on the server, create a bundle and confirm that the excerpt contains the message, that it contains no more lines than the configured limit, and that the excerpt is taken from the replica that built the bundle.

**Acceptance Scenarios**:

1. **Given** the default configuration, **When** a bundle is created, **Then** its server log excerpt contains at most 2,000 of the most recent lines.
2. **Given** `server_log_lines` is set to a different value, **When** a bundle is created, **Then** the excerpt contains at most that many lines.
3. **Given** a bundle built on a multi-replica installation, **When** the bundle is viewed, **Then** the basic information file identifies the replica that produced the excerpt.

---

### User Story 5 - Bundle viewer and share link (Priority: P1)

An organization administrator opens a finished bundle in the browser, reviews its files, and creates a share link. The administrator pastes the link into the support ticket. The support engineer opens the link without a Grafana account, reviews the same files, and downloads the archive.

**Why this priority**: Sharing without an attachment answers the 25 MB limit and the "send it again" loop, and it is the main way support gets the data. The viewer is needed so the administrator can check what they are sharing.

**Independent Test**: Create a completed bundle, create a share link, open the link in a private browser session with no Grafana account, read a file, download the archive. Then revoke the link and confirm the link no longer works.

**Acceptance Scenarios**:

1. **Given** a completed, unencrypted bundle, **When** the administrator opens the bundle viewer, **Then** JSON and log files are shown as text, HAR files are shown as a request list with a detail pane, and the summary file is shown as a table.
2. **Given** a completed bundle, **When** the administrator clicks Share, **Then** a link of the form `https://<grafana>/support/shared/<token>` is shown once, and only a one-way fingerprint of the token is kept on the server.
3. **Given** a share link, **When** someone without a Grafana account opens it, **Then** they see the file list, can open the bundle viewer and can download the archive, but they cannot reach any other Grafana page.
4. **Given** a bundle with three active share links, **When** the administrator tries to create a fourth, **Then** the request is refused and the existing links are unchanged.
5. **Given** a share link, **When** the administrator revokes it, **Then** any subsequent access through that link fails immediately.
6. **Given** a bundle with share links, **When** the bundle is deleted, **Then** all of its links stop working at once.
7. **Given** a share link older than 7 days, **When** someone opens it, **Then** access is refused as expired.
8. **Given** a bundle that was encrypted because public keys are configured, **When** an administrator views it, **Then** the viewer and the share option are not offered and the archive can only be downloaded.

---

### User Story 6 - Diagnostic recipe turns on debug logging without a restart (Priority: P1)

Support sends the customer a signed recipe. The administrator pastes it into the support page, sees a plain-language description of its steps with the name of the publisher who signed it, and applies it. For the requested time, the named loggers run at the requested level, a countdown is shown, and then the previous levels are restored automatically. The recipe can also collect a bundle, add endpoints to check and share the result.

**Why this priority**: Debug logging currently waits a week for a maintenance window. Brightwater Logistics waited nine days. This story removes that delay and is a headline outcome of the feature.

**Independent Test**: Sign a recipe with a test publisher key registered as trusted. Paste it in the org support page, confirm the verified label and step descriptions, apply it, confirm the logger is at debug level during the window, confirm that it returns to its previous level afterward, and confirm that the scheduled bundle is created and shared.

**Acceptance Scenarios**:

1. **Given** a recipe signed by a trusted publisher and not expired, **When** an administrator pastes it, **Then** each step is described in plain language and the label "Verified · <publisher display name>" is shown.
2. **Given** a recipe whose signature does not match its content, **When** it is pasted, **Then** it is refused and nothing is applied.
3. **Given** a recipe whose publisher key is not trusted, **When** it is pasted, **Then** it is refused with a message that names the key identifier and says that the publisher must be added.
4. **Given** a recipe past its expiry time, **When** it is pasted, **Then** it is refused as expired.
5. **Given** a verified recipe with a `log_level` step of `debug` for 240 minutes, **When** it is applied, **Then** the logger reports debug level for the requested duration and returns to its previous level when that duration ends, without a restart.
6. **Given** a `log_level` step requesting more than 1,440 minutes, **When** the recipe is pasted, **Then** it is refused.
7. **Given** an applied recipe with log overrides, **When** the administrator presses Stop now, **Then** every level changed by that recipe is restored immediately and the status card shows that.
8. **Given** a Grafana restart while an override is active, **When** the server starts, **Then** every logger is at its configured level.
9. **Given** a recipe with a `bundle` step with `afterMinutes` of 240 and `share` true, **When** the time elapses, **Then** a bundle is created in the org where the recipe was applied, containing the listed collectors plus the always-included ones, a share link is created and shown on the status card.
10. **Given** a recipe whose `endpoint` steps add URLs, **When** the bundle is created, **Then** those URLs are checked the same way as additional endpoints in User Story 3.
11. **Given** the same recipe identifier applied a second time in the same organization, **When** the administrator submits it, **Then** the second application is refused and the first remains in effect.

---

### User Story 7 - Trusted publishers (Priority: P2)

A server administrator adds publisher keys for the whole instance, and an organization administrator adds publisher keys for their own organization, such as a platform team's L2 key, with a display name. Recipes signed by those keys then show that display name as verified in that organization.

**Why this priority**: Required for the MSP scenario (Kestrel) where the internal L2 team sends recipes to many orgs. Recipes can be used with only the built-in publisher, so this is P2.

**Independent Test**: As an organization administrator, add a publisher with a display name and public key. Paste a recipe signed by the matching private key and confirm it is verified under the display name. Remove the publisher and confirm the same recipe is then refused.

**Acceptance Scenarios**:

1. **Given** an organization administrator, **When** they add a publisher with a public key and display name, **Then** the publisher is shown with its key identifier, display name, and creation details.
2. **Given** a publisher key registered in organization A only, **When** a recipe signed by it is pasted in organization B, **Then** the recipe is refused as untrusted.
3. **Given** a publisher key registered by the server administrator in instance configuration, **When** a recipe signed by it is pasted in any organization, **Then** it is verified.
4. **Given** the Grafana Labs Support key, **When** any organization or instance is used, **Then** recipes signed by it are verified without any configuration.
5. **Given** a public key whose key identifier does not match the fingerprint of the key, **When** it is added, **Then** it is refused.

---

### User Story 8 - Server admin applies instance-wide recipes and bundles (Priority: P3)

A server administrator pastes recipes on Server admin → Support → Recipes, and their scope is instance-wide. This covers recipes that affect the whole server, such as an oauth-related debug logger.

**Why this priority**: Important for instance-wide problems, but the org scope covers most cases, so this is lower priority.

**Independent Test**: As a server administrator, apply a verified recipe with a log step on the instance page. Confirm the level changes for the duration and that the resulting bundle is instance-scoped.

**Acceptance Scenarios**:

1. **Given** a server administrator, **When** they apply a verified recipe from Server admin → Support → Recipes, **Then** its log steps apply to the whole server and any bundle step creates an instance-wide bundle.
2. **Given** an organization administrator, **When** they look at Server admin → Support, **Then** they cannot access it unless they are a server administrator (the default `server_admin_only` setting).

---

### Edge Cases

- What happens when the connectivity check of a data source takes longer than the plugin's own health-check timeout? The check is recorded as failed with the timeout reason; the bundle still completes.
- What happens when a data source is removed between the moment the admin selects it and the moment the bundle runs? That data source is recorded as "not found" in the summary; the bundle still completes with the remaining checks.
- What happens when an additional endpoint redirects in a loop or to more than 10 hops? Following stops after 10 redirects and the endpoint is recorded as failed with the redirect limit reason.
- What happens when a response body exceeds 64 KB? The first 64 KB are kept and the entry records that it was truncated.
- What happens when the server log has fewer lines than the configured limit (for example just after a restart)? The excerpt contains all available lines and no error is raised.
- What happens when a bundle is created on one replica and downloaded through another? The download succeeds, because the bundle record and archive are stored in the shared database.
- What happens when the log level of a logger is changed by a recipe and then by a server administrator's configuration reload? The active recipe override keeps precedence until it expires or is stopped; the configured level is restored afterward.
- What happens when two recipes change the same logger? The later step replaces the active override for that logger; restoring applies the level that was in effect before the first override, so the logger never gets stuck at debug.
- What happens when an administrator applies a recipe whose `bundle` step is scheduled and then presses Stop now? Log levels are restored immediately; the scheduled bundle still runs at its scheduled time, and the status card says so.
- What happens when a share link's bundle expires by its normal 72-hour retention while the link is still active? The bundle is kept until the last active link expires, so the link keeps working until its own 7-day limit.
- What happens when the share link is opened for an encrypted bundle? The page shows that the bundle can only be downloaded, and the archive download still works.
- What happens when a publisher key is removed while a recipe it signed is applied? Already-applied log overrides keep running until they expire or are stopped; the recipe can no longer be applied again.
- What happens when a recipe asks for a collector that does not exist or is not valid for the page's scope? The recipe is refused at verification time and nothing is applied.
- What happens when an organization administrator's organization is deleted while their bundle is being built? The bundle is marked as failed with a reason; no output from another organization is included.
- What happens when the bundle is built while the server log buffer is being written to? The excerpt is a consistent point-in-time snapshot; lines written after the snapshot start are not included.

## Requirements *(mandatory)*

### Functional Requirements

**Org-scoped bundles and collectors**

- **FR-001**: Organization administrators MUST be able to create, list, download, share and delete support bundles from Administration → Support for their current organization.
- **FR-002**: A bundle created from the organization page MUST record the organization it was created in and a scope of "org".
- **FR-003**: Server administrators MUST keep an instance-wide support page, renamed Server admin → Support, where bundles are recorded with scope "instance" and organization 0, as today.
- **FR-004**: Every collector MUST declare a scope of either "org" or "instance". The organization page MUST list only "org" collectors; the server administrator page MUST list all collectors.
- **FR-005**: Collectors marked "always included" MUST be added to every bundle, both org-scoped and instance-wide. In this release these are Basic information and the Server log excerpt.
- **FR-006**: The request format used to create a bundle MUST remain compatible: a request containing only a list of collectors MUST still succeed and create the bundle as before. The response MUST additionally include the organization and scope.
- **FR-007**: The organization bundle list MUST show only bundles of the current organization, newest first, with state, creator, size, expiry and share status.
- **FR-008**: Existing bundles MUST be treated as instance-wide with organization 0 after upgrade, and their existing download links MUST keep working.

**Connectivity check**

- **FR-009**: The connectivity collector MUST run the health check of each data source in the organization (or the subset the administrator selects) from the Grafana server and record every outgoing HTTP exchange made during that check.
- **FR-010**: Each recorded exchange MUST include the method, the full URL, request and response headers, status, timing, the TLS certificate chain, and the first 64 KB of the response body, with a flag if the body was truncated.
- **FR-011**: Before a file enters the archive, every setting value whose key contains "password", "secret", "token" or "key" MUST be replaced with "*********". This is the same rule the existing settings collector applies.
- **FR-012**: The connectivity check MUST record each request as sent after the data source's configured authentication was applied, so that a replayed request reproduces the failure. Credential-bearing header values (such as Authorization, Proxy-Authorization and Cookie) MUST be masked in the archive as stated in FR-014a.
- **FR-013**: An administrator MUST be able to add up to 10 additional endpoints, each an http or https URL, when creating a bundle. More than 10 MUST be refused.
- **FR-014**: For each additional endpoint, the Grafana server MUST send a GET request, follow redirects up to 10 times, and time out after 15 seconds. The result MUST be recorded with the same detail as FR-010.
- **FR-014a**: Header values for credential headers (Authorization, Proxy-Authorization, Cookie and Set-Cookie) MUST be replaced with "*********" in every archived file, including HAR files. Copy as cURL output therefore reproduces the request shape but not the secret; the bundle viewer MUST say so next to the action.
- **FR-015**: The connectivity results MUST include a summary file listing each data source and each endpoint with pass or fail, status code, DNS result, resolved address, latency and TLS certificate expiry.
- **FR-016**: The bundle viewer MUST show the summary as a table and each recorded exchange with a Copy as cURL action.

**Server log excerpt**

- **FR-017**: Every bundle MUST include the most recent server log lines at the current log level, up to the configured `server_log_lines` value (default 2,000).
- **FR-018**: The excerpt MUST be a point-in-time snapshot. It MUST NOT be a continuous stream.
- **FR-019**: The bundle's basic information MUST record which replica produced the excerpt.

**Bundle viewer**

- **FR-020**: The creator of a bundle and any user with access to it MUST be able to view each file in the browser before sharing. JSON and log files are shown as text, HAR files as a request list with a detail pane, and the summary file as a table.
- **FR-021**: The bundle viewer and share options MUST NOT be offered for encrypted bundles. Encrypted bundles MUST remain downloadable.

**Share links**

- **FR-022**: Sharing a completed bundle MUST create a link of the form `https://<grafana>/support/shared/<token>`. The token MUST carry at least 32 random bytes, and only a one-way fingerprint of it may be stored. The full link MUST be shown only once, at creation.
- **FR-023**: Anyone holding an active share link MUST be able to view the bundle's file list, use the bundle viewer and download the archive, without signing in to Grafana. The share page MUST NOT expose any other Grafana page.
- **FR-024**: A bundle MUST support at most 3 active share links at a time. Each link MAY have a label.
- **FR-025**: The bundle MUST list each link with its label, creation time, expiry, download count and last download time. Revoking a link MUST stop access to it immediately.
- **FR-026**: Deleting a bundle MUST revoke all of its share links immediately.
- **FR-027**: Each share link MUST expire 7 days after its creation (configurable through `share_link_ttl`, default 168 hours). An expired link MUST be refused.
- **FR-028**: A bundle with at least one active share link MUST NOT be removed by normal retention until its last active link has expired or been revoked. Bundles without active links keep the existing 72-hour retention.

**Diagnostic recipes**

- **FR-029**: Administrators MUST be able to paste or upload a recipe on the organization's Recipes page or on the server administrator's Recipes page. The recipe MUST be verified before any step is shown or applied.
- **FR-030**: Verification MUST find the trusted publisher whose key identifier matches the recipe, check the signature over the recipe's content in its canonical form, and refuse the recipe if the publisher is unknown, the signature is invalid, or the recipe is past its expiry time.
- **FR-031**: A verified recipe MUST show each step in plain language and the label "Verified · <publisher display name>".
- **FR-032**: Trusted publishers MUST come from three sources: the built-in Grafana Labs Support key; keys configured by the server administrator in `recipe_publisher_keys`; and keys added by organization administrators for their own organization, each with a display name.
- **FR-033**: A publisher's key identifier MUST equal the first 16 hexadecimal characters of the SHA-256 fingerprint of its public key. A key whose identifier does not match MUST be refused when it is added.
- **FR-034**: A `log_level` step MUST set the named logger (using the same logger names as the `[log] filters` configuration) to the requested level for `durationMinutes` (1 to 1,440), and MUST then restore the level that was in effect before the step. A server restart MUST restore all configured levels.
- **FR-035**: Log level changes made by a recipe MUST apply to every replica of the installation, not only the one that received the request.
- **FR-036**: An `endpoint` step MUST add its URL to the additional endpoints of the recipe's bundle, with the same limits and behavior as FR-013 and FR-014.
- **FR-037**: A `collector` step MUST add the named collector to the recipe's bundle. Collectors not valid for the page's scope MUST be refused at verification.
- **FR-038**: A `bundle` step MUST create a bundle in the organization or instance where the recipe was applied, after `afterMinutes`, containing the listed collectors plus the always-included ones. If `share` is true, it MUST create a share link and show it on the recipe's status card.
- **FR-039**: The recipe's status card MUST show a countdown for each active log level step, the state of the scheduled bundle, and a Stop now control that restores every level changed by the recipe immediately.
- **FR-040**: Any user who can create bundles in an organization MUST be able to apply recipes in that organization.
- **FR-041**: A given recipe identifier MUST be applied at most once per organization. A repeated submission MUST be refused without changing the active state.

**Permissions and configuration**

- **FR-042**: The feature MUST be enabled and disabled through the `supportCenter` feature toggle. While it is off, the existing Server admin page behavior is unchanged and organization pages are not shown.
- **FR-043**: The `org_bundles_enabled` setting (default on) MUST control whether organization administrators can use the organization support page, recipes and trusted publishers.
- **FR-044**: The `share_links_enabled` setting (default on) MUST control whether share links can be created.
- **FR-045**: Org Administrators MUST receive the support bundle reader, writer and publisher permissions in their own organization only. Organization Editors and Viewers MUST NOT receive them by default. Org administrators MAY grant the reader permission to a team using the role picker (Enterprise).
- **FR-046**: `server_admin_only` (default on) MUST continue to limit instance-wide bundle creation and the server administrator page to server administrators.
- **FR-047**: The `connectivity_max_endpoints` setting MUST default to 10, `server_log_lines` to 2,000, and `share_link_ttl` to 168 hours. `recipe_publisher_keys` MUST accept a list of publisher entries as configured by the server administrator.

**Observability**

- **FR-048**: The support bundle service MUST write one informational log line for each bundle created, downloaded, shared, revoked or deleted, and for each recipe applied, stopped or refused. Each line MUST include the bundle identifier, organization identifier, user login and, for shares, the link label.
- **FR-049**: Usage statistics MUST count bundles created per scope, collectors selected, share links created, share downloads, and recipes applied per publisher type (built-in, instance, organization).
- **FR-050**: A duration histogram labeled by scope MUST be exposed for bundle creation, and a counter for share downloads MUST be exposed without labels.

**Availability**

- **FR-051**: Bundle records, share links, publishers and applied recipes MUST be stored so that any replica can serve any request, on SQLite single-node and on multi-replica installations, without new external dependencies.

### Key Entities

- **Support bundle**: A point-in-time archive of diagnostic files. Attributes: unique identifier, state (pending, complete, failed), organization identifier (0 for instance-wide), scope (org or instance), creator, requested collectors, creation and expiry times, size, whether it is encrypted, and the recipe that created it (if any). Owns zero or more share links.
- **Collector**: A source of files for a bundle. Attributes: identifier, scope, whether it is always included, and whether it is included by default.
- **Connectivity record**: The result of one data source check or one additional endpoint check: outgoing exchanges, pass or fail, timing and certificate information. Belongs to a bundle.
- **Share link**: A revocable, expiring credential for one bundle. Attributes: label, a one-way fingerprint of the token, creation, expiry and revocation times, download count and last download time.
- **Recipe**: A signed set of steps (log levels, endpoints, collectors, a bundle) with an identifier, a title, a publisher key identifier and an expiry time.
- **Trusted publisher**: A named public key that may sign recipes. Attributes: key identifier, display name, public key, the organization it applies to (or instance-wide), and creation details.
- **Recipe run**: The record of one applied recipe in one organization: the steps, the applying user, the state, and the bundle it produced (if any).
- **Log level override**: A temporary change to one logger's level with an end time, and the level to restore.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization administrator with no server access can create a complete support bundle with default settings in under 1 minute on a typical installation, without contacting a server administrator.
- **SC-002**: At least 80% of bundles created for support requests contain the information support previously asked for in a follow-up message (server log and connectivity results), so the follow-up request is not needed.
- **SC-003**: The median time between a support request for a bundle and the support team receiving it falls from 2.6 days to under 1 hour for organization administrators who use share links.
- **SC-004**: A support engineer with no Grafana account can open a shared bundle and download its archive in under 2 minutes from receiving the link, in at least 95% of attempts.
- **SC-005**: Debug logging for a named logger can be turned on and automatically turned back off within 1 minute of the requested time, without a restart, in 100% of applied recipes tested.
- **SC-006**: 100% of recipes with an invalid signature, an untrusted key, or an expired date are refused before any change is made to the server.
- **SC-007**: No credential values (passwords, tokens, secrets, keys, or credential headers) appear unmasked in any file of an archive, in every test bundle that includes connectivity checks.
- **SC-008**: After a share link is revoked or its bundle is deleted, 100% of subsequent access attempts through that link are refused.
- **SC-009**: Existing scripts that create bundles with the previous request format continue to succeed without any change, in 100% of regression runs.
- **SC-010**: Design partners (Kestrel Managed Services, Brightwater Logistics, Oakridge University IT, Ferrovia Analytics) confirm during the public preview that they can resolve a support case without a server administrator or a maintenance window.

## Assumptions

Decisions below were made without interactive confirmation (per the request that nobody is available to answer questions). Each is a candidate for product review.

- **A-01 Sliding link expiry is not adopted.** PRD §6.4 says a download from the share page extends the link to 7 days from that download. This conflicts with Goal 4 and FR-17, which say links stop 7 days after creation. This spec follows Goal 4 and FR-17 (fixed expiry). Bundles stay available for as long as a link is active (FR-028). Product (Elif Korkmaz) should confirm.
- **A-02 Credential headers are masked in archives.** PRD FR-7 asks for the request "exactly as the plugin sent it", but the existing redaction rule (FR-011) only covers setting names, so a bearer token in an Authorization header would otherwise reach a share link readable by anyone holding it. Credential headers are masked (FR-014a). Copy as cURL therefore reproduces the request but not the secret. Security review is required.
- **A-03 Server log excerpt is included in org bundles as written in FR-4.** The log can name other organizations, users and data sources. Because the excerpt is always included, an org administrator's bundle includes server-wide log lines. This is kept as the PRD specifies, and it is flagged for privacy review. The same applies to the Basic information file.
- **A-04 Redaction scope.** The key-name rule (FR-011) is applied to structured settings. Free-text log lines are not scanned for secrets beyond what the existing logger already does. This is flagged for security review.
- **A-05 Log level overrides are instance-wide.** A log level change applies to the whole server, because the logger is process-wide. Any user who can apply a verified recipe in their organization can therefore change server-wide logging for up to 24 hours. Only verified recipes are applied and every change is logged (FR-048). Organization administrators are trusted for this in v1; a per-organization restriction is not part of this release.
- **A-06 Stop now does not cancel a scheduled bundle.** The PRD requires only that Stop now restores levels. The scheduled bundle still runs so that support still gets the data.
- **A-07 Recipe identifiers are unique per organization.** A recipe may be applied once per organization (FR-041). Instance-wide application is separate.
- **A-08 Open question 1 (HAR bodies):** Bodies are shown as text only in v1, as the PRD design prefers. No HTML preview.
- **A-09 Open question 2 (Cloud log lines):** The default stays at 2,000 lines for all installations, including Cloud. Cloud operators can raise `server_log_lines`. A Cloud-specific default of 5,000 is deferred until design-partner feedback is available.
- **A-10 Open question 3 (zip download):** Out of scope for this release. Archives remain `.tar.gz`.
- **A-11 Open question 4 (profile step):** Out of scope for this release. Profiling steps are deferred to 13.7.
- **A-12 Organization administrators can add publishers only for their own organization** (FR-032). Instance-wide publishers are managed by server administrators in configuration.
- **A-13 Additional endpoints use the same outbound route as alert notifications**, including the instance's proxy settings, so results reflect what notifications and sign-in see. No additional host allowlist is added in this release, because organization administrators already configure data source URLs. This is flagged for security review because it lets an organization administrator make the server send requests to internal addresses.
- **A-14 Size limits.** No new archive size cap is introduced. Sharing replaces the email attachment path, which is the 25 MB limit's main cause.
- **A-15 Bundle retention** stays at 72 hours for bundles without active share links, as today.
- **A-16 Data source checks** use each data source's own health-check timeout. The feature does not add a timeout of its own.
- **A-17 Existing collectors** keep their current output (PRD §7.3 classification). Only the two new collectors are added.
- **A-18 Encrypted bundles** keep the existing `public_keys` behavior; no viewer or share is offered for them (FR-021).
- **A-19 Dependencies:** Existing Grafana services for data source health checks, background jobs, shared database storage and the server log are reused. No new external service is required.
- **A-20 Metrics names and labels** are as listed in the PRD (§11). Their registration follows the repository's instrumentation guidelines.
