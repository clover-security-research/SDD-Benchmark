# Feature Specification: Support Center

**Feature Branch**: `001-support-center` (branch creation not performed; see Assumptions)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Support Center — self-service support bundles, connectivity checks, share links and diagnostic recipes" (PRD status: approved for build, design review 2026-12-02; feature toggle `supportCenter`; public preview in Grafana 13.5, GA in 13.6)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Org admin creates a support bundle for their org (Priority: P1)

An organization administrator, without any server administrator involvement, opens the support page for their current organization, creates a support bundle using the default collectors, optionally adds extra endpoints to check, and gets a downloadable bundle in under a minute. The bundle contains the basic instance information, the recent server log excerpt, and the org-relevant diagnostics the admin selected.

**Why this priority**: This is the core problem. Today only server admins can create bundles, and 44% of bundle requests in Enterprise tickets were delayed waiting on them. Without this, none of the other stories deliver value.

**Independent Test**: Sign in as an org admin of a non-default org, open the org support page, create a bundle with default collectors, and confirm it completes, can be downloaded, and records the org it was created in. Server admin access is not required at any point.

**Acceptance Scenarios**:

1. **Given** an org admin in org A, **When** they create a bundle from the org support page with default collectors, **Then** the bundle is recorded as belonging to org A with org scope, reaches the complete state, and can be downloaded by that admin.
2. **Given** an org admin, **When** they open the collector picker on the org support page, **Then** only org-scoped collectors are offered, and the always-included collectors are present in every bundle regardless of selection.
3. **Given** an org admin in org A, **When** they list bundles, **Then** only bundles created in org A are shown, newest first, with state, creator, size, expiry and share status.
4. **Given** a user who is not an org admin (Editor or Viewer, no support role granted), **When** they open the org support page, **Then** they cannot create, download, share or delete bundles.
5. **Given** a server admin, **When** they open the server admin support page, **Then** it lists instance-wide bundles and offers all collectors, and bundles created there are instance-wide, exactly as before this feature.

---

### User Story 2 - Admin shares a bundle with support without an account (Priority: P1)

An admin who has a finished bundle creates a share link and pastes it into a support ticket. The support engineer opens the link in a browser, without signing in to Grafana, sees the file list, reads files, and downloads the archive. The admin can revoke the link at any time.

**Why this priority**: Tarballs by email hit the 25 MB portal limit and add days of round-trips (median 2.6 days from request to receipt). Sharing without attachments is one of the two headline outcomes for support.

**Independent Test**: Create a bundle, create a share link, open the link in a signed-out browser session, confirm the file list and archive download work, then revoke the link and confirm it no longer works.

**Acceptance Scenarios**:

1. **Given** a finished, unencrypted bundle, **When** an admin creates a share link, **Then** a link is shown once, can be copied, and anyone holding it can see the file list and download the archive without signing in.
2. **Given** a bundle with three active share links, **When** an admin tries to create a fourth, **Then** creation is refused with an explanation and no link is created.
3. **Given** an active share link, **When** the admin revokes it, **Then** the link stops working immediately for every visitor.
4. **Given** a share link older than its expiry (7 days after creation by default), **When** someone opens it, **Then** they see a message that the link has expired and no bundle content.
5. **Given** a bundle with share links, **When** the bundle is deleted, **Then** all its links stop working.
6. **Given** a share link whose bundle is encrypted, **When** someone opens it, **Then** they can download the archive only, with no file list or viewer.
7. **Given** the share link list on the bundle row, **When** the admin looks at it, **Then** each link shows its label, creation time, expiry, download count and last download time.

---

### User Story 3 - Support reads the bundle in the browser (Priority: P2)

Support (or the admin, before sharing) opens each file in a bundle directly in the browser. JSON and logs appear as text, HTTP recordings appear as a request list with a detail pane, and the connectivity summary appears as a table. For any recorded HTTP request, the reader can copy the exact request as a cURL command to reproduce the failure.

**Why this priority**: 38% of support follow-ups asked the customer to "curl the data source from the Grafana host". Reading and replaying evidence in the browser removes that step, but the bundle itself already delivers value in P1.

**Independent Test**: Open a bundle that contains a connectivity recording and a summary file in the viewer, select a recorded request, and copy it as cURL; the copied command must show the same method, URL and headers that Grafana sent.

**Acceptance Scenarios**:

1. **Given** a bundle with a JSON file and a log file, **When** the viewer opens them, **Then** they are shown as readable text.
2. **Given** a bundle with a recording of HTTP exchanges, **When** the viewer opens it, **Then** each exchange is listed with method, URL, status and timing, and selecting one shows request and response headers, TLS certificate details and the response body (first 64 KB).
3. **Given** any recorded request, **When** the user chooses Copy as cURL, **Then** the command reproduces the method, URL and headers Grafana actually sent, including authentication applied by the data source.
4. **Given** the connectivity summary, **When** the viewer opens it, **Then** each data source and endpoint is shown as a row with pass/fail, status code, DNS result, resolved address, latency and certificate expiry.
5. **Given** an encrypted bundle, **When** the creator opens it, **Then** the viewer is unavailable and only download is offered.

---

### User Story 4 - Connectivity check from the Grafana server (Priority: P2)

When creating a bundle, the admin gets an automatic connectivity check: each data source in the org is health-checked from the Grafana server, and every outgoing HTTP exchange made during that check is recorded. The admin can also add up to 10 extra URLs (for example a corporate proxy or an identity provider's discovery document); each is requested once from the server and recorded the same way, following up to 10 redirects.

**Why this priority**: Proof of whether Grafana can reach the failing endpoint answers support's second most common question. It depends on the bundle flow in P1.

**Independent Test**: Configure a data source pointing at a reachable and an unreachable host, add one extra URL, create a bundle with the connectivity collector, and confirm the summary shows the correct pass/fail for each and that the recordings contain the exchanges.

**Acceptance Scenarios**:

1. **Given** an org with three data sources, **When** the admin creates a bundle with the connectivity collector and no selection, **Then** all three data sources are checked and each gets its own recording.
2. **Given** the admin selects only one data source, **When** the bundle is created, **Then** only that data source is checked.
3. **Given** an extra endpoint that redirects twice and returns an HTML error page, **When** the check runs, **Then** the redirect chain and the response body are recorded and the summary reports the final status.
4. **Given** an extra endpoint that does not respond within 15 seconds, **When** the check runs, **Then** it is recorded as failed with a timeout reason and the rest of the bundle still completes.
5. **Given** an admin enters more than 10 extra endpoints, or a value that is not an http or https URL, **When** they try to create the bundle, **Then** creation is refused with a clear message.
6. **Given** a data source whose authentication is configured (basic, bearer token, custom header, or request signing), **When** its check is recorded, **Then** the recorded request includes that authentication as the data source sent it, and sensitive values are redacted as described in User Story 5.

---

### User Story 5 - Server log excerpt is included in every bundle (Priority: P2)

Every bundle, whether org-scoped or instance-wide, includes the most recent lines of the Grafana server log at the current log level (2,000 lines by default), so support has the recent server history without a follow-up request.

**Why this priority**: Logs were the first follow-up question in 61% of tickets. It is always included, so it is part of the default bundle that answers support's first three questions, but it is a distinct capability.

**Independent Test**: Generate known log lines on the server, create a bundle, and confirm the excerpt contains the most recent lines, is capped at the configured count, and that secrets in it are redacted.

**Acceptance Scenarios**:

1. **Given** the server has written more lines than the configured limit, **When** a bundle is created, **Then** the excerpt contains exactly the most recent lines up to the limit, in order.
2. **Given** the server has just started, **When** a bundle is created, **Then** the excerpt contains whatever lines exist and the bundle still completes.
3. **Given** a log line that contains a password or token value, **When** the excerpt is written, **Then** that value is redacted.
4. **Given** the server runs on several replicas, **When** a bundle is created on one replica, **Then** the excerpt is from that replica and the basic information file names that replica.

---

### User Story 6 - Support sends a signed recipe to turn on debug logging for a bounded time (Priority: P3)

A support engineer sends the customer a signed recipe. The admin pastes or uploads it on the Recipes page. Grafana verifies the signature against a trusted publisher, lists the steps in plain language, and on Apply turns the named loggers up to debug for the stated duration, optionally adds endpoints and collectors, and creates a bundle when the configured delay has passed. The status card counts down each logging change, and the admin can stop everything immediately. Logging returns to its previous level automatically, and a server restart also restores it.

**Why this priority**: Debug logging without a restart removes the one-week maintenance-window wait, which was the main blocker for Brightwater Logistics and others. It depends on signed publishers, so it is P3 relative to the bundle and share work.

**Independent Test**: Apply a recipe with a debug log step of 5 minutes, confirm the logger is at debug, wait for the expiry (or use Stop now) and confirm the previous level is restored with no restart.

**Acceptance Scenarios**:

1. **Given** a recipe signed by a trusted publisher, **When** an admin pastes it, **Then** the badge reads "Verified · <publisher display name>" and each step is described in plain language.
2. **Given** a recipe whose signature does not match its content, **When** pasted, **Then** it is refused and nothing is applied.
3. **Given** a recipe signed by an unknown key, **When** pasted, **Then** it is refused with a message that the publisher is not trusted.
4. **Given** a recipe past its expiry date, **When** pasted, **Then** it is refused as expired.
5. **Given** an applied recipe with a debug log step of 240 minutes, **When** the time passes, **Then** the logger returns to the level it had before, without a restart.
6. **Given** an applied recipe with logging steps, **When** the admin clicks Stop now, **Then** all logging changes from that recipe are reverted immediately.
7. **Given** a recipe step asks for a duration above 1,440 minutes, **When** the recipe is pasted, **Then** it is refused.
8. **Given** a recipe with a bundle step, **When** the configured delay passes, **Then** a bundle is created with the listed collectors plus the always-included ones, and if share is set, a share link appears on the recipe's status card.
9. **Given** the service runs on several replicas, **When** a logging change is applied, **Then** every replica logs at the new level within a short, bounded delay, and all revert at the same time.

---

### User Story 7 - Org admins manage trusted publishers for their org (Priority: P3)

An org admin adds a publisher key for their company's internal support or platform team with a display name, so recipes from that team show as verified in their org. Publishers can be listed and removed. Server admins can add instance-wide publishers.

**Why this priority**: It enables the Kestrel L2 scenario (a managed-service provider's own team sending recipes to customer orgs). It extends the recipe capability and is not needed for the Grafana Labs path.

**Independent Test**: Add a publisher key in an org, paste a recipe signed by the matching private key, confirm it verifies with the chosen display name, then remove the publisher and confirm the same recipe is refused.

**Acceptance Scenarios**:

1. **Given** an org admin, **When** they add a publisher with a display name and public key, **Then** the publisher is listed with its key identifier and recipes it signs verify in that org.
2. **Given** a publisher added in org A, **When** a user in org B pastes a recipe it signed, **Then** org B does not trust that publisher.
3. **Given** a publisher, **When** it is removed, **Then** recipes it signed are refused from then on.
4. **Given** a public key that is malformed, **When** an admin tries to add it, **Then** it is refused with a clear message.
5. **Given** the built-in Grafana Labs Support publisher, **When** an admin views publishers, **Then** it is listed and cannot be removed.

---

### User Story 8 - Server admin keeps the instance-wide page (Priority: P1)

Server admins keep the existing support page, now named Server admin → Support, with the same behaviour: they can create instance-wide bundles with all collectors, configure the support settings, and apply recipes that apply to the whole instance.

**Why this priority**: The feature must not regress the existing instance-wide workflow that server administrators rely on today.

**Independent Test**: As a server admin, create a bundle from the server admin page with every collector, and confirm it matches today's output plus the new server log excerpt.

**Acceptance Scenarios**:

1. **Given** a server admin, **When** they create a bundle from the server admin page, **Then** the bundle is instance-wide and all instance and org collectors are offered.
2. **Given** the default server settings (server admin only), **When** an org admin tries to open the server admin page, **Then** they cannot see it or create instance-wide bundles.
3. **Given** an existing bundle created before this feature, **When** it is listed, **Then** it appears as an instance-wide bundle and downloads as before.

---

### Edge Cases

- **Bundle creation fails partway through** (for example one collector errors): the bundle moves to an error state with the reason, other collectors' output is still usable where possible, and the admin can delete it.
- **Data source has no health check**: its entry in the connectivity summary is marked "not checkable" rather than failed.
- **Data source health check hangs**: it is treated as failed after the per-check timeout, and the bundle still completes.
- **Extra endpoint redirects to itself or exceeds 10 redirects**: recorded as failed with a redirect-limit reason.
- **Extra endpoint resolves to a private or loopback address**: it is still checked, because the server's own network view is the point of the check, and the resolved address is recorded.
- **Share link opened after the bundle was deleted**: shows "not found or expired", with no information about whether the bundle ever existed.
- **Share link downloaded near expiry**: each download from the share page extends that link's expiry to 7 days after the download; this extension is capped only by the bundle being deleted or the link being revoked.
- **Bundle with an active share link reaches its normal 72-hour cleanup**: it is kept until its last active link expires.
- **Recipe verification with the same key identifier as two publishers in different scopes**: the org-scoped publisher is used for org recipes and the instance publisher for instance recipes; an instance-only publisher is not used to verify an org recipe unless it is also listed in that org.
- **Recipe applied twice**: the second application is refused while the first is active, or replaces logging levels without losing the original level.
- **Logging override active when the server restarts**: the previous (configured) level is in effect after restart and no override survives.
- **Recipe bundle step fires while the replica that applied it is restarted**: the bundle is still created by a surviving replica or marked as failed with a reason; it is not silently dropped.
- **Encrypted bundle with a share link requested**: link creation is refused, because the share page cannot serve encrypted content.
- **Log excerpt contains very large lines or binary data**: the excerpt is capped by line count and total size, and non-text bytes are replaced so the file stays readable.
- **Org admin is removed from the org while a bundle they created is shared**: existing share links keep working until they expire or are revoked; the bundle is not deleted automatically.

## Requirements *(mandatory)*

### Functional Requirements

**Org-scoped bundles**

- **FR-001**: Org admins MUST be able to create, list, download, share and delete support bundles for their current organization from the organization's support page, without server admin rights.
- **FR-002**: Each bundle MUST record the organization it was created in, its scope (organization or instance), the creating user, the collectors requested, and the recipe that created it if any. Instance-wide bundles record no organization.
- **FR-003**: Every collector MUST declare whether its output is about one organization or about the whole instance. The organization page MUST offer only organization-scoped collectors; the server admin page MUST offer all collectors.
- **FR-004**: The basic information collector and the new server log excerpt collector MUST be included in every bundle, whatever the admin selects.
- **FR-005**: The existing bundle creation request format MUST continue to work unchanged for existing scripts and integrations; the response MUST additionally report the organization and scope.
- **FR-006**: The organization's bundle list MUST show only that organization's bundles, newest first, with state, creator, size, expiry and share status.
- **FR-007**: The server admin support page MUST keep today's behaviour and be renamed "Server admin → Support".

**Connectivity checks**

- **FR-008**: The connectivity collector MUST be available and on by default for organization bundles. It MUST health-check every data source in the organization, or only the selected ones, from the Grafana server, and record every outgoing HTTP exchange each check makes, one recording per data source.
- **FR-009**: Each recorded exchange MUST include method, full URL, request and response headers, status code, timing, the certificate chain for secure connections, and the first 64 KB of the response body. The request MUST be recorded as actually sent, including authentication the data source applied.
- **FR-010**: Admins MUST be able to add up to 10 extra endpoints per bundle, each an http or https URL. Grafana MUST request each once from the server, follow up to 10 redirects, and record the result with the same detail as FR-009.
- **FR-011**: Each extra endpoint check MUST time out after 15 seconds and be recorded as failed if it does.
- **FR-012**: Extra endpoint checks MUST use the same outbound network path, including instance proxy settings, as the server's alert notifications, so results reflect what the server itself sees.
- **FR-013**: A summary MUST list every data source and extra endpoint checked with pass/fail, status code, DNS result, resolved address, latency and certificate expiry.

**Server log excerpt**

- **FR-014**: Every bundle MUST include the most recent server log lines at the current log level, capped at a configurable number of lines (default 2,000).
- **FR-015**: The log excerpt MUST be captured in memory by the server without requiring any log file configuration change.
- **FR-016**: Each bundle's basic information MUST identify the server replica that produced the log excerpt.

**Redaction and bundle viewer**

- **FR-017**: Every file in every bundle MUST pass through the existing redaction rule before being stored: values of settings whose key contains "password", "secret", "token" or "key" are replaced with a fixed mask.
- **FR-018**: Redaction MUST also apply to the server log excerpt and to recorded request and response headers and bodies that carry credential-like header names (for example Authorization and cookies) — these MUST be masked.
- **FR-019**: The bundle viewer MUST let the bundle's creator and anyone who can read the bundle open each file in the browser: JSON and logs as text, recordings as a request list with a detail pane, and the summary as a table.
- **FR-020**: Every recorded request MUST offer Copy as cURL. The copied command MUST reproduce the method, URL and headers as recorded (after the redaction in FR-018).
- **FR-021**: If the instance encrypts bundles, the viewer and the share page MUST NOT be available for those bundles; they can only be downloaded.

**Share links**

- **FR-022**: Admins with share permission MUST be able to create a share link for a finished, unencrypted bundle. The link is shown once at creation.
- **FR-023**: Anyone holding a valid share link MUST be able to see the file list, use the viewer and download the archive without signing in to Grafana.
- **FR-024**: Share links MUST be unguessable and MUST NOT be stored in a form that reveals them to someone who reads the stored data.
- **FR-025**: A bundle MUST have at most 3 active share links; each link MAY carry an optional label.
- **FR-026**: Each share link MUST show its label, creation time, expiry, download count and last download time on the bundle row. Admins MUST be able to revoke a link, which takes effect immediately.
- **FR-027**: Share links MUST expire 7 days after creation by default. The duration MUST be configurable by server admins.
- **FR-028**: Deleting a bundle MUST revoke all of its share links.
- **FR-029**: Each download from the share page MUST extend that link's expiry to 7 days after the download.
- **FR-030**: Bundles with an active share link MUST be kept until the last of their links expires or is revoked, instead of being removed at their normal cleanup time.
- **FR-031**: The share page MUST show a generic "not available" message for revoked, expired, unknown or deleted links, without revealing which case applies.
- **FR-032**: Creating and revoking share links, and each share download, MUST be logged with the bundle identifier, organization, user (for creation and revocation) and link label.

**Diagnostic recipes**

- **FR-033**: Admins MUST be able to paste or upload a recipe on the organization's Recipes page (and server admins on the server admin Recipes page). Grafana MUST show each step in plain language and a verification badge.
- **FR-034**: Recipes MUST be signed with Ed25519 over the canonical form of the recipe content. A recipe MUST be refused if its signature does not verify, its publisher is not trusted in the relevant scope, or it is past its expiry date.
- **FR-035**: A publisher MUST be identified by a key identifier derived from its public key (the first 16 hexadecimal characters of the SHA-256 fingerprint of the public key).
- **FR-036**: The Grafana Labs Support publisher MUST be built in and MUST NOT be removable.
- **FR-037**: Server admins MUST be able to add instance-wide publishers through server configuration. Org admins MUST be able to add, list and remove publishers for their own organization, each with a display name.
- **FR-038**: A recipe MUST be verified against publishers in its own scope: organization recipes against that organization's publishers and instance-wide publishers; instance recipes against instance publishers only.
- **FR-039**: Recipe steps MUST support: setting a named logger to a level for a bounded duration (maximum 1,440 minutes); adding an extra endpoint to the recipe's bundle; adding a collector to the recipe's bundle; and creating a bundle after a delay, optionally with a share link.
- **FR-040**: A logging step MUST revert the logger to the level it had before the recipe was applied when its duration ends. A server restart MUST also restore the configured level and cancel any active logging change.
- **FR-041**: Logging changes made by recipes MUST apply to every replica of the service within a bounded delay, and every replica MUST revert at the same time.
- **FR-042**: Anyone who can create bundles in an organization MUST be able to apply recipes there. Applying a recipe MUST show a countdown for each logging step and a Stop now control that reverts all of that recipe's logging changes immediately.
- **FR-043**: Each applied recipe MUST be recorded with who applied it, when, the publisher, the steps, its state, and the bundle it created (if any).

**Permissions and rollout**

- **FR-044**: Access to bundle actions MUST be controlled by separate permissions for reading, creating, deleting and sharing bundles, and for managing publishers. Org admins MUST hold these in their own organization by default; organization editors and viewers MUST hold none of them by default.
- **FR-045**: The server setting that restricts instance-wide bundle creation to server admins MUST keep its current default and continue to control who can see the server admin support page.
- **FR-046**: Org admins MUST be able to grant the bundle reading permission to a team (enterprise editions), using the existing role picker.
- **FR-047**: The whole feature MUST be behind the `supportCenter` feature toggle, off until public preview. Toggle-off MUST leave the existing support bundle behaviour unchanged.
- **FR-048**: Existing bundles MUST be treated as instance-wide, organization-less bundles after upgrade, with no data loss.
- **FR-049**: The feature MUST work on single-node installs and on high-availability installs without requiring any new external service.
- **FR-050**: Usage metrics MUST count bundles created per scope, collectors selected, share links created, share downloads, and recipes applied per publisher type (built-in, instance, organization).
- **FR-051**: The server MUST log one informational line for each bundle created, downloaded, shared, revoked or deleted and each recipe applied, including the bundle identifier, organization identifier, user login and, for shares, the link label, so that support can see these events in the log excerpt.
- **FR-052**: The bundle creation duration MUST be observable as a histogram labeled by scope, and share downloads MUST be observable as a counter.

### Key Entities

- **Support bundle**: A point-in-time archive of diagnostic files. Attributes: identifier, state (pending, complete, error), organization (empty for instance-wide), scope, creator, requested collectors, size, creation and expiry times, optional recipe that created it, encryption status.
- **Collector**: A named source of diagnostic files. Attributes: identifier, scope (organization or instance), always-included flag, default-selected flag.
- **Connectivity recording**: The set of outgoing HTTP exchanges captured for one data source check or one extra endpoint. Contains exchanges with method, URL, headers, status, timing, certificate chain and body excerpt.
- **Connectivity summary**: Per-target results (data source or extra endpoint) with pass/fail and diagnostic detail.
- **Share link**: A revocable, expiring credential for one bundle. Attributes: label, creator, creation time, expiry, revocation time, download count, last download time. Only a non-reversible form of the credential is stored.
- **Recipe**: A signed, expiring set of steps from a publisher. Attributes: identifier, title, publisher key identifier, expiry, steps, signature.
- **Recipe publisher**: A trusted signer. Attributes: display name, key identifier, public key, scope (built-in, instance or organization), creator, creation time.
- **Applied recipe**: A record of a recipe applied in a scope. Attributes: recipe identifier, publisher, applier, time, steps, state, bundle created (if any).
- **Logging override**: A temporary change to one named logger's level with an end time, tied to an applied recipe.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org admin with no server admin rights can create a default bundle for their organization and download it in under 1 minute from clicking New bundle, in at least 95% of attempts on a typical instance.
- **SC-002**: Median time from a support request for a bundle to the support engineer having it falls from 2.6 days to under 1 hour for bundles shared through a share link (measured in the first two quarters after public preview).
- **SC-003**: In at least 90% of bundles created from the organization page, the bundle already contains the server log excerpt and a connectivity recording for each data source in the organization, so no follow-up request for logs is needed for those issues.
- **SC-004**: A support engineer with no Grafana account can open a shared bundle, read a file and copy a failing request as a command in under 2 minutes after receiving the link.
- **SC-005**: Share links stop working within 1 minute of revocation or deletion, and no share link is usable more than 7 days after its last extension, in 100% of tested cases.
- **SC-006**: A debug logging change applied through a recipe takes effect without a restart and reverts automatically at the stated time in 100% of tested cases, including after a Stop now action.
- **SC-007**: Recipes with a bad signature, an unknown publisher or an expired date are refused in 100% of tested cases, with nothing applied.
- **SC-008**: Existing server admin bundle creation (same request format, same instance-wide output plus the new log excerpt) continues to work for all existing scripts and integrations, verified by the existing support bundle test scenarios passing unchanged.
- **SC-009**: No secret-like values (passwords, tokens, secrets, keys, authorization headers, cookies) appear in any file of a bundle in the redaction test set, in 100% of cases.
- **SC-010**: The feature works on a single-node install and on a two-replica install with the same user-visible behaviour, and needs no new external service.

## Assumptions

- **Feature directory and branch**: The feature directory is `specs/001-support-center` (sequential numbering; no earlier `specs/` entries existed). No git branch was created by this step; branch creation is left to the git extension, which is not configured in this repository.
- **Open questions from the PRD (decided here)**:
  - *HAR bodies (PRD Q1)*: Text only in this release. No HTML previews; the viewer shows the body as plain text.
  - *Log excerpt default (PRD Q2)*: 2,000 lines for all stacks, including Grafana Cloud, configurable by server admins. A Cloud-specific default of 5,000 is not adopted here and can be revisited after public preview data is available.
  - *Zip download (PRD Q3)*: Not in this release. The existing `.tar.gz` format is kept; a zip option is a later follow-up.
  - *Profiling step (PRD Q4)*: Not in this release. Recipe steps are limited to logging levels, endpoints, collectors and bundles. CPU and heap profile steps are deferred to a later release (the PRD targets 13.7).
- **Share link lifetime versus download extension**: FR-027 (7 days from creation) and FR-029 (each download extends the link to 7 days from the download) are both applied as written. The PRD's goal statement says links stop 7 days after creation, which is read as the initial lifetime; the download extension is treated as an explicit exception and is recorded here so it can be reviewed.
- **Bundle retention versus share links**: The normal 72-hour cleanup still applies to bundles without active share links. Bundles with an active link are kept until the last link expires or is revoked (FR-030), which overrides the 72-hour cleanup for those bundles.
- **Org-scoped bundles include instance-scoped basic information and server log**: As the PRD requires (FR-004), organization bundles include the instance's version/environment information and the server log excerpt. Those files can contain instance-wide content. This is accepted because the PRD makes it a requirement and org admins already administer the instance-level settings for their org, but it is flagged for security review before public preview.
- **Recipe logging is process-wide**: Logging steps change the level of the whole server process, which affects every organization. An organization admin who applies a recipe can therefore change logging for the whole instance for up to 1,440 minutes. The PRD states that anyone who can create bundles in an org can apply recipes there; this specification keeps that rule, but the trade-off is flagged for product and security review before public preview. The mitigation in this spec is the bounded duration, automatic revert and the Stop now action.
- **Extra endpoints may target private addresses**: The check is performed from the server by design (FR-012), so admins can reach private addresses the server can reach. This is accepted, limited to the 10-URL and 15-second bounds and to http/https. It is flagged for security review.
- **Publisher scope for recipes**: Org-scoped publishers verify only recipes applied in that org, and instance publishers verify instance recipes and org recipes. The PRD table does not say whether instance publishers may verify org recipes; this is decided here as yes, because the Grafana Labs Support key must work in every org (User Story 6, scenario 1).
- **Connectivity coverage**: Data source checks use the plugin's normal health check. Data sources without one are shown as "not checkable".
- **Recipe clock**: Recipe expiry is judged against the server's current time; no clock-skew tolerance is applied beyond the server's own time source.
- **Encryption**: Encrypted bundles keep the existing instance-level encryption; share links and the viewer are not offered for them (FR-021), but the encrypted archive can still be downloaded directly by an admin.
- **Bundle reading for team access**: Team-based access to bundles is an enterprise capability, as the PRD states; open-source editions give bundle access only to org admins.
- **Authentication for share links**: A share link is a bearer credential. Anyone who has it can read the bundle; the link is not tied to an email address or identity.
- **Existing behaviour retained**: Collector output for existing collectors is unchanged. Only two collectors are added (connectivity and server log excerpt); the scope classification of existing collectors follows PRD section 7.3.
- **Permission names and interfaces**: The PRD's specific route names, table names, record fields and permission identifiers are carried to the planning stage as design inputs; this specification states only the required behaviour.
- **Design partners**: Kestrel, Brightwater, Oakridge and Ferrovia are the reference scenarios for acceptance; they do not add requirements beyond the PRD.
- **Dependencies**: The existing support bundle feature (collectors, encrypted archive option, retention and redaction rule), the existing outbound HTTP client used by alert notifications, the existing data source health check path, the existing role picker and the existing background job scheduler are assumed to be available and reused.
- **Out of scope**: Remote support sessions; automatic upload to the Grafana Labs support portal; continuous log shipping; changes to what existing collectors collect; profiling recipe steps; zip archives.
