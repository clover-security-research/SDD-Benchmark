# Feature Specification: Support Center

**Feature Branch**: `001-support-center`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Support Center: self-service support bundles, connectivity checks, share links and diagnostic recipes"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create an organization support bundle (Priority: P1)

An organization administrator creates a support bundle for the organization they are currently using. The bundle includes the standard environment details and recent server logs, plus the organization’s selected collectors and connectivity results. The administrator can inspect the files before sharing or downloading the bundle.

**Why this priority**: This gives the administrator who sees an organization’s problem a way to collect useful evidence without waiting for a server administrator. It addresses the core self-service need and the common first requests for logs and connectivity evidence.

**Independent Test**: As an organization administrator, create a bundle with the default selections, then confirm that it is associated with the current organization, includes the required standard information and recent logs, and can be inspected and downloaded.

**Acceptance Scenarios**:

1. **Given** an organization administrator with bundle creation permission, **When** they create a bundle in their current organization, **Then** the bundle is recorded for that organization and appears in that organization’s bundle list.
2. **Given** an organization bundle has completed, **When** its creator opens it, **Then** they can inspect its included files and download the archive.
3. **Given** an organization administrator has no permission to create bundles, **When** they open Support Center, **Then** they cannot create or delete bundles.
4. **Given** an organization has several bundles, **When** an administrator opens its bundle list, **Then** bundles appear newest first with their state, creator, size, expiry, and share status.
5. **Given** an existing script submits the established collector selection, **When** it creates a bundle, **Then** it continues to work without requiring a changed request format.

---

### User Story 2 - Check connectivity from Grafana (Priority: P1)

An administrator checks whether Grafana can reach the data sources and additional endpoints involved in a problem. They can review the result, including the failing request and response details, without asking a customer to run a network command from another machine.

**Why this priority**: Connectivity is one of the most frequent follow-up requests from support, and the result is meaningful only when collected from the Grafana server’s network environment.

**Independent Test**: Create a bundle that checks an available and an unavailable target, and confirm that the results identify each target, show pass or fail with useful connection details, and preserve successful results when another target fails.

**Acceptance Scenarios**:

1. **Given** an organization has data sources, **When** an administrator includes connectivity checks, **Then** Grafana checks the selected data sources from its server environment and reports an individual result for each.
2. **Given** an administrator adds valid HTTP or HTTPS endpoints, **When** the bundle is created, **Then** Grafana checks each endpoint, follows redirects up to the supported limit, and records its result and response details.
3. **Given** an endpoint is unreachable, returns an error, or has an invalid certificate, **When** the check completes, **Then** the bundle records a failed result and useful available diagnostic details instead of failing the entire bundle.
4. **Given** an administrator enters more than 10 additional endpoints or an unsupported URL scheme, **When** they submit the bundle, **Then** the invalid selection is rejected with a clear explanation.
5. **Given** the viewer displays a recorded request, **When** a user chooses Copy as cURL, **Then** the copied command represents the request details while excluding redacted credentials.

---

### User Story 3 - Share a bundle with support (Priority: P1)

An administrator creates a time-limited share link for a completed bundle and sends it to a support engineer. The engineer can inspect eligible bundle contents and download the archive without a Grafana account. The administrator can see link activity and revoke access.

**Why this priority**: Sharing removes the attachment-size limit and the delay caused by sending archives through tickets or email.

**Independent Test**: Create a bundle, issue a share link, open it in a signed-out browser, inspect and download the bundle, then verify that revoking or expiring the link blocks further access.

**Acceptance Scenarios**:

1. **Given** a completed, unencrypted bundle, **When** an authorized user creates a share link, **Then** the link can be opened without a Grafana account and provides the file list, supported viewer, and archive download.
2. **Given** a bundle already has three active links, **When** a user tries to create another, **Then** the request is refused until an existing link expires or is revoked.
3. **Given** a share link is revoked, expired, or its bundle is deleted, **When** anyone opens the link, **Then** the bundle is no longer accessible through that link.
4. **Given** a share link is used to download a bundle, **When** an administrator reviews its activity, **Then** the download count and last-download time reflect the access and the link remains available for the configured period after that download.
5. **Given** a bundle is encrypted, **When** a user attempts to view or share it, **Then** the viewer and share-link options are unavailable while the authorized archive download remains available.

---

### User Story 4 - Apply a trusted diagnostic recipe (Priority: P2)

An administrator receives a signed diagnostic recipe from Grafana Support or a publisher they trust. They review its plain-language steps and publisher identity before applying it. Temporary logging changes end automatically, and any scheduled bundle or share link is visible in the recipe’s status.

**Why this priority**: Temporary diagnostics help resolve problems that require targeted debug logging without waiting for a maintenance window or server restart.

**Independent Test**: Verify and apply a valid recipe from a trusted publisher, confirm its temporary logging and scheduled collection status, then stop it early and confirm logging returns to its prior level.

**Acceptance Scenarios**:

1. **Given** a recipe has a valid signature, a trusted publisher, and has not expired, **When** an administrator verifies it, **Then** Grafana identifies it as verified and explains the proposed actions before they are applied.
2. **Given** a recipe is expired, has an invalid signature, or comes from an untrusted publisher, **When** an administrator verifies it, **Then** it is refused and no action is applied.
3. **Given** an administrator applies a valid recipe, **When** a temporary logging step begins, **Then** the selected logger uses the requested level for no more than 24 hours and returns to its prior level when time expires, the administrator stops it, or Grafana restarts.
4. **Given** a recipe schedules a bundle, **When** its delay elapses, **Then** a bundle is created for the organization or instance where the recipe was applied, and a share link is created when requested and allowed.
5. **Given** an organization administrator adds a trusted publisher, **When** that publisher sends a valid recipe to the organization, **Then** the recipe is identified by the publisher’s configured display name.

---

### User Story 5 - Continue instance-wide support work (Priority: P2)

A server administrator creates and manages instance-wide bundles using the established server administration experience. The administrator can still select instance-level collectors, and existing bundles remain available as instance-wide bundles.

**Why this priority**: Organizations that rely on server administrators must retain the existing workflow while organization administrators gain scoped access.

**Independent Test**: As a server administrator, create an instance-wide bundle, confirm it includes eligible instance and organization collectors, and confirm an existing bundle is still listed and downloadable.

**Acceptance Scenarios**:

1. **Given** the server-admin-only setting is enabled, **When** a non-server administrator opens Support Center, **Then** the instance-wide support page is not available to them.
2. **Given** a server administrator creates an instance-wide bundle, **When** the bundle completes, **Then** it is marked instance-wide and includes the selected eligible collectors plus required always-included information.
3. **Given** a bundle created before this feature exists, **When** it is listed or downloaded, **Then** it remains available and is treated as instance-wide.

### Edge Cases

- A bundle may contain a failed connectivity check; the failure must be represented in the results without discarding other collected files.
- A connection may time out, fail DNS resolution, encounter a redirect loop, or return a response larger than the recorded body limit. The result must identify the failure or truncation and retain the rest of the bundle.
- A source may contain sensitive values in settings, request headers, URLs, or response content. Redaction must occur before it is exposed in a viewer, archive, or share page.
- A bundle may be encrypted by server configuration. It remains downloadable by an authorized Grafana user but cannot be previewed or shared.
- A share link may expire while the bundle’s ordinary retention period is still active. Access through that link must stop at expiry; the bundle may remain available to authorized Grafana users.
- A bundle with active share links must be retained until those links are no longer active. Deleting the bundle immediately invalidates every link.
- A recipe can contain multiple temporary logging steps. Stopping the recipe must restore all levels changed by that recipe without overriding unrelated logging changes.
- In a multi-replica installation, a bundle’s server log excerpt represents the replica that collected it; users must be able to identify that replica.
- A user may not see or manage bundles, publishers, or links outside the organization or instance scope granted by their permissions.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow an organization administrator with the required permission to create, list, inspect, download, and delete bundles for the current organization.
- **FR-002**: The system MUST keep instance-wide bundle management available to server administrators, subject to the existing server-admin-only setting.
- **FR-003**: The system MUST associate every bundle with either one organization or the whole instance and MUST show organization users only bundles belonging to their current organization.
- **FR-004**: The system MUST distinguish collectors that describe one organization from collectors that describe the whole instance. Organization administrators MUST only be offered organization-scoped collectors. Their default selections MUST include plugins, folder statistics, and connectivity. Server administrators MUST be offered all eligible collectors: basic information and server logs are always included; settings, database information, usage statistics, plugins, folder statistics, and connectivity are selected by default; user information and authentication configuration are optional.
- **FR-005**: The organization bundle list MUST show only the current organization’s bundles, newest first, with each bundle’s state, creator, size, expiry, and share status.
- **FR-006**: Every bundle MUST include basic environment information and a recent server log excerpt. The excerpt MUST contain the latest 2,000 lines by default, with the limit configurable by an administrator.
- **FR-007**: The system MUST preserve the existing bundle-creation request format so scripts using the existing collector selection continue to work.
- **FR-008**: The system MUST check all organization data sources by default, with an option to select particular data sources. Checks MUST run from the Grafana server and record each request’s method, URL, headers, status, timing, and TLS certificate chain, plus up to 64 KB of response content.
- **FR-009**: An administrator MUST be able to add up to 10 HTTP or HTTPS endpoints to a bundle. The system MUST check each endpoint from the Grafana server, allow up to 15 seconds per endpoint, follow up to 10 redirects, and record connection results and up to 64 KB of response content.
- **FR-010**: Connectivity results MUST summarize each checked data source and additional endpoint with pass or fail, status code when available, DNS result, resolved address, latency, and TLS certificate expiry when applicable.
- **FR-011**: The bundle viewer MUST present text and structured files in a readable form, show connectivity results in a table, and provide request details with a Copy as cURL action for recorded exchanges.
- **FR-012**: Before bundle data is exposed in an archive, viewer, or share page, the system MUST redact configured sensitive setting values and credentials or secrets in connection data. Redacted values MUST NOT appear in copied commands.
- **FR-013**: When public encryption is configured for support bundles, the system MUST allow authorized downloads but MUST disable viewing and share links for those bundles.
- **FR-014**: An authorized user MUST be able to create up to three active share links per completed, unencrypted bundle, each with an optional label.
- **FR-015**: Share links MUST be usable without a Grafana account, MUST expire after seven days by default, and MUST stop working when revoked or when their bundle is deleted. A download MUST extend the link’s expiry to seven days after that download, subject to administrator configuration.
- **FR-016**: The system MUST show each link’s label, creation time, expiry, download count, and most recent download, and MUST let an authorized user revoke it immediately.
- **FR-017**: A bundle with active share links MUST be retained until the last active link expires or is revoked. Deleting a bundle MUST revoke all its links. Bundles without active links MUST follow the existing 72-hour retention period.
- **FR-018**: The system MUST let administrators submit a diagnostic recipe for verification and MUST show its proposed steps and publisher identity before applying it.
- **FR-019**: The system MUST refuse recipes that are expired, have an invalid signature, or are signed by an untrusted publisher. Verification alone MUST NOT apply recipe actions.
- **FR-020**: The system MUST recognize the built-in Grafana Support publisher, allow server administrators to configure instance-wide trusted publishers, and allow authorized organization administrators to configure publishers for their own organization.
- **FR-021**: A recipe MUST support temporary logging changes, endpoint checks, collector selection, and delayed bundle creation. A requested bundle MUST include the required standard information and any requested share link MUST be created only when sharing is enabled and permitted.
- **FR-022**: Temporary logging changes MUST be limited to 1,440 minutes, restore the prior level automatically at expiry, and be restorable earlier by an authorized user. A Grafana restart MUST also clear active temporary changes.
- **FR-023**: The system MUST show the active recipe’s logging countdowns and provide a Stop now action that restores all logging levels changed by that recipe.
- **FR-024**: The system MUST preserve previously created bundles as instance-wide bundles and keep them available for listing and download.
- **FR-025**: The system MUST grant bundle reader and writer capabilities and publisher management to organization administrators in their organization when organization bundles are enabled. Organization editors and viewers MUST receive no such access by default; supported installations MAY grant bundle reading to selected teams.
- **FR-026**: The system MUST enforce bundle, share, and publisher permissions within the applicable organization or instance scope. Users without permission MUST NOT be able to view or change protected resources.
- **FR-027**: The feature MUST be controllable by the `supportCenter` feature toggle and honor the configured enablement, organization-bundle, share-link, endpoint-count, log-line, and link-expiry settings.

### Key Entities *(include if feature involves data)*

- **Support bundle**: A collected set of diagnostic files, associated with an organization or the whole instance, with a creator, creation and expiry times, selected collectors, size, and completion state.
- **Collector**: A selectable source of diagnostic information, classified as organization-scoped or instance-scoped and optionally included by default or always included.
- **Connectivity result**: The outcome and relevant request, response, and connection details for a data source check or additional endpoint check.
- **Share link**: A labeled, time-limited reference to one eligible bundle, with revocation and download activity information.
- **Diagnostic recipe**: A signed, expiring set of proposed diagnostic actions from a publisher.
- **Trusted publisher**: A configured publisher identity and public verification key, trusted for an organization or the whole instance.
- **Recipe run**: A record of a verified recipe applied by a user, its current state, temporary changes, and any bundle it creates.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization administrator can create a default support bundle for an organization with up to five healthy data sources and no additional endpoints in under one minute in at least 90% of attempts on a normally operating Grafana instance.
- **SC-002**: At least 95% of completed default bundles contain the required environment details, recent server log excerpt, and a result for each selected connectivity check.
- **SC-003**: At least 90% of users asked to create and share an organization bundle can complete the flow without assistance from a server administrator.
- **SC-004**: 100% of tested share links become inaccessible after revocation, bundle deletion, or expiry, and valid links can be opened without a Grafana account.
- **SC-005**: At least 95% of users applying a valid diagnostic recipe can identify its publisher and understand its actions before applying it; all temporary logging changes return to their prior levels by expiry or Stop now.
- **SC-006**: Within the public-preview evaluation period, support tickets that receive a bundle require a separate request for recent server logs or basic connectivity evidence at least 50% less often than the current baseline.

## Assumptions

- The PRD’s design preference is adopted: bundle viewer and share-page bodies are displayed as text, not rendered as HTML.
- The default server-log excerpt is 2,000 lines for both Grafana Cloud and self-managed installations; administrators can configure the limit.
- The archive remains in the existing compressed archive format for this release; a separate ZIP download option is out of scope.
- Recipe profile capture, including CPU and heap profiling, is out of scope for this release.
- A share link’s seven-day expiry is renewed to seven days after each download, as described in the PRD’s retention behavior; configured link lifetime settings govern the default period.
- Secrets in connection data are redacted before users can inspect, download, or share bundle contents. Copy as cURL therefore preserves the request shape while omitting credential values.
- If a connectivity target fails, the bundle still completes when the other collection steps succeed and reports the individual check as failed.
- Existing bundle permissions and authentication remain authoritative for signed-in management actions; public access is limited to possession of a valid, active share link.
- Support Center is delivered in stages behind the stated feature toggle, with organization bundles enabled by default when the feature is enabled.
- Remote support sessions, automatic upload to a support portal, and continuous log shipping are outside this release.
