# Feature Specification: Support Center

**Feature Branch**: `001-support-center`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Build Support Center for org and server administrators to create, inspect, and share support bundles with connectivity results and recent logs, and to apply trusted diagnostic recipes without configuration edits or restarts."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create an organization support bundle (Priority: P1)

An organization administrator creates a bundle for the current organization, chooses the available organization collectors, optionally adds endpoints to check, and can inspect the completed files before downloading or sharing. The bundle includes basic environment information and a recent server log excerpt automatically.

**Why this priority**: This is the core self-service task and gives support the context it commonly has to request in follow-up messages.

**Independent Test**: As an organization administrator, create a bundle with default selections and confirm that it is associated with the current organization, includes the required default information, shows connectivity outcomes, and can be inspected and downloaded.

**Acceptance Scenarios**:

1. **Given** an organization administrator in an organization with data sources, **When** they create a bundle using the default selections, **Then** it is listed for that organization and includes basic information, a server log excerpt, the default organization collectors, and connectivity results.
2. **Given** a bundle is being created, **When** the administrator adds valid HTTP or HTTPS endpoints within the allowed limit, **Then** Grafana checks them from the server and includes their outcomes in the bundle.
3. **Given** a bundle has completed, **When** its creator opens it, **Then** they can inspect text files, view connectivity results and request details, and download the archive.
4. **Given** a bundle contains sensitive values, **When** its files are prepared for inspection or distribution, **Then** sensitive values are redacted consistently throughout the bundle.

---

### User Story 2 - Share a bundle with support (Priority: P1)

An administrator creates a time-limited share link for a completed, unencrypted bundle and gives it to a support engineer. The engineer can view the file list, inspect supported files, and download the archive without having a Grafana account.

**Why this priority**: Sharing removes attachment limits and avoids waiting for support staff to receive a file through a separate channel.

**Independent Test**: Create a share link, open it in a signed-out browser, inspect and download the bundle, then revoke the link and confirm it no longer grants access.

**Acceptance Scenarios**:

1. **Given** a completed bundle that can be shared, **When** an authorized administrator creates a link, **Then** the link is shown once and its label, creation time, expiry, download count, and last download are visible to authorized users.
2. **Given** a valid share link, **When** a person opens it without a Grafana account, **Then** they can view the bundle and download it.
3. **Given** a link has been revoked, expired, or its bundle has been deleted, **When** anyone opens it, **Then** access is denied.
4. **Given** a bundle already has three active links, **When** an administrator tries to create another, **Then** the request is refused until an active link is revoked or expires.
5. **Given** an encrypted bundle, **When** an administrator attempts to inspect or share it through the viewer, **Then** those actions are unavailable and authorized users can download the archive only.

---

### User Story 3 - Apply a trusted diagnostic recipe (Priority: P2)

An administrator receives a diagnostic recipe from Grafana Support or a trusted internal support team, reviews its verified publisher and plain-language steps, and applies it. The recipe can temporarily increase selected log detail, check specified endpoints, and create a follow-up bundle, then automatically restore temporary logging changes.

**Why this priority**: Recipes let support gather focused evidence without waiting for a configuration change or maintenance window.

**Independent Test**: Apply a valid, unexpired recipe from a trusted publisher; confirm its steps and publisher are shown, temporary logging changes are visible and can be stopped, and a scheduled bundle is created as specified.

**Acceptance Scenarios**:

1. **Given** a valid recipe signed by a trusted publisher, **When** an administrator submits it, **Then** Grafana verifies it and shows its publisher and steps before the administrator applies it.
2. **Given** a recipe is expired, has an invalid signature, or comes from an untrusted publisher, **When** an administrator submits it, **Then** Grafana refuses to apply it and explains why.
3. **Given** an applied recipe temporarily raises log levels, **When** the requested duration ends or the administrator chooses **Stop now**, **Then** the prior levels are restored without a restart.
4. **Given** an applied recipe schedules a bundle, **When** its requested delay elapses, **Then** a bundle is created in the organization or instance where the recipe was applied, with the requested collectors and always-included information; a share link is created when requested.
5. **Given** a recipe refers to an unknown step, an unsupported log level, or a duration longer than 24 hours, **When** it is submitted, **Then** it is refused before any changes are made.

---

### User Story 4 - Manage trusted recipe publishers (Priority: P2)

An organization administrator adds or removes a trusted publisher key for their organization and gives it a display name. Recipes signed by that publisher can then be recognized as verified for that organization.

**Why this priority**: Customer support teams need to distribute recipes safely across the organizations they support without relying on a single global publisher.

**Independent Test**: Add a publisher key in one organization, verify that its valid recipe is accepted there, and confirm that the key does not become trusted in another organization.

**Acceptance Scenarios**:

1. **Given** an organization administrator with publisher-management access, **When** they add a publisher key and display name, **Then** recipes from that publisher are identified by that name in the current organization.
2. **Given** a publisher is removed, **When** a new recipe from that publisher is submitted, **Then** it is no longer trusted in that organization.
3. **Given** a server administrator configures an instance publisher, **When** an administrator applies a recipe in the supported scope, **Then** the recipe is identified using the configured publisher name.

---

### User Story 5 - Create an instance-wide support bundle (Priority: P2)

A server administrator continues to create and manage instance-wide bundles using the existing server administration support area. The instance-wide collector list includes both organization and instance information.

**Why this priority**: Existing server administrator workflows and scripts must remain useful while organization administrators gain scoped access.

**Independent Test**: As a server administrator, create an instance-wide bundle and confirm it is identified as instance-wide, includes the always-included information, and remains downloadable through the existing workflow.

**Acceptance Scenarios**:

1. **Given** server-admin-only access is enabled, **When** a server administrator opens Support administration, **Then** they can create and manage instance-wide bundles and see all available collectors.
2. **Given** an organization administrator opens Support administration, **When** they list or download bundles, **Then** they can access only bundles associated with their current organization.
3. **Given** an existing bundle-creation script sends its existing collector selection, **When** it is used, **Then** it continues to create a bundle without requiring new request fields.

### Edge Cases

- If a data source has no health check or its health check fails, the bundle still completes and reports that check's outcome rather than failing the entire bundle.
- If an endpoint cannot resolve, connect, complete within the time limit, or validate its TLS connection, its failure details appear in the summary and other checks continue.
- If an endpoint redirects too many times, uses an unsupported protocol, or exceeds the configured endpoint limit, it is rejected or recorded as failed without preventing other bundle contents from being created.
- If a bundle is still pending or failed, it cannot be shared or presented as a completed bundle; its state is visible in the list.
- If a user lacks permission for the requested scope, bundle, or publisher action, the action is denied and no other organization's data is revealed.
- If a bundle expires with active share links, it remains available only for as long as necessary to honor those links; it is removed after its links expire or are revoked.
- If an administrator restarts Grafana while temporary logging changes are active, the original logging levels are restored.
- If a recipe schedules a bundle but the applying user's organization context is no longer available, no bundle is created in another organization; the recipe run reports failure.
- If an archive is encrypted, file inspection and unauthenticated share access are unavailable.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Organization administrators MUST be able to create, list, download, share, and delete bundles for their current organization. Organization administrators MUST see only bundles for that organization.
- **FR-002**: Server administrators MUST retain the ability to create and manage instance-wide bundles. Instance-wide bundles MUST remain distinct from organization bundles.
- **FR-003**: Each available collector MUST be identified as organization-scoped or instance-scoped. Basic information, server logs, settings, database information, usage statistics, user information, LDAP settings, and OAuth settings MUST be instance-scoped. Plugins, folder statistics, and connectivity checks MUST be organization-scoped. Organization bundle creation MUST offer organization-scoped collectors; instance-wide creation MUST offer all collectors. Basic information and server logs MUST always be included. Settings, database information, usage statistics, plugins, folder statistics, and connectivity checks MUST be selected by default. User information, LDAP settings, and OAuth settings MUST be excluded by default.
- **FR-004**: Every bundle MUST include basic environment information and a recent server log excerpt. The default excerpt MUST contain 2,000 lines and its length MUST be configurable.
- **FR-005**: Existing bundle-creation requests MUST continue to work without changes to their collector-selection data. Bundle listings MUST show scope and organization, state, creator, size, expiry, and sharing status, newest first.
- **FR-006**: The connectivity check MUST run from the Grafana server for all data sources by default and allow an administrator to select a subset. It MUST report each check independently so one failure does not prevent other results from being collected.
- **FR-007**: For each data source check, the bundle MUST include a HAR file recording the outgoing HTTP exchanges made during the health check, including request method and URL, headers, response status and headers, timing, TLS certificate information, and up to 64 KB of response body per exchange. The bundle viewer MUST present request details and a Copy as cURL action.
- **FR-008**: An administrator MUST be able to add up to 10 additional HTTP or HTTPS endpoint URLs to a bundle. Each endpoint check MUST make a GET request from the Grafana server, follow at most 10 redirects, use a 15-second timeout, and record its exchange and up to 64 KB of response body.
- **FR-009**: Connectivity summaries MUST show each data source and endpoint with pass or fail status, response status code where available, DNS result, resolved address, latency, and TLS expiry where applicable.
- **FR-010**: Bundle files MUST be redacted before they are made available for inspection, download, or sharing. At minimum, values identified by keys containing password, secret, token, or key, authentication credentials in request headers or cookies, URL credentials, and sensitive URL parameters MUST be masked. Copy as cURL MUST NOT expose masked credentials.
- **FR-011**: Bundle creators and valid share-link holders MUST be able to inspect bundle files in the browser. Text and logs MUST be shown as text; connectivity results MUST be shown in a table; recorded HTTP exchanges MUST be shown as a request list with a detail view. Response bodies MUST NOT be rendered as active HTML.
- **FR-012**: When archive encryption is enabled, encrypted bundles MUST remain downloadable by authorized users, while browser inspection and unauthenticated share access MUST be unavailable.
- **FR-013**: Authorized administrators MUST be able to create up to three active share links for a bundle, each with an optional label. A link MUST grant access without a Grafana account and MUST allow file inspection and archive download while valid.
- **FR-014**: Share links MUST use unguessable tokens, and the system MUST retain only a one-way verifier for each token. The owner MUST be able to view each link's label, creation time, expiry, download count, and last download, and revoke it immediately.
- **FR-015**: Share links MUST expire after seven days without a download. A successful download MUST extend the link's expiry to seven days after that download. Deleting a bundle MUST revoke all of its links immediately.
- **FR-016**: Bundles MUST be retained for at least their normal 72-hour period and, when an active share link would otherwise become unusable, until that link expires or is revoked.
- **FR-017**: Administrators MUST be able to submit a diagnostic recipe as pasted or uploaded content. Before application, Grafana MUST verify its publisher signature, confirm that its publisher is trusted in the applicable scope, reject expired or invalid recipes, and present the publisher and steps in plain language for review.
- **FR-018**: Grafana Labs Support MUST be a built-in trusted recipe publisher. Server administrators MUST be able to configure instance-wide trusted publishers. Organization administrators with publisher-management access MUST be able to add and remove trusted publishers for their own organization, with a display name.
- **FR-019**: A recipe MUST support temporary log-level changes, endpoint checks, collector selection, and delayed bundle creation. Endpoint steps MUST add their URLs to the recipe's bundle checks. Temporary log-level changes MUST be limited to 24 hours, restore the previous level automatically when their duration ends, and restore it on a server restart.
- **FR-020**: An administrator who can create bundles in a scope MUST be able to apply a valid recipe in that scope and stop its temporary logging changes early. The recipe status MUST show a countdown for each temporary log-level change. Recipe-created bundles MUST use the applying scope, include required always-included information, and create a share link when the recipe requests one.
- **FR-021**: Organization bundle and publisher access MUST be limited by the user's organization and assigned permissions. By default, organization administrators and Grafana administrators receive the permissions needed to manage organization bundles and publishers; other organization roles receive no new access by default.
- **FR-022**: The feature MUST work on single-server and high-availability installations without requiring an additional external service.
- **FR-023**: The feature MUST be controlled by the `supportCenter` rollout toggle for preview, with organization bundles and sharing enabled by default when the feature is available.
- **FR-024**: An operator MUST be able to disable share links for the instance. When disabled, users MUST NOT be able to create or use unauthenticated share links.

### Key Entities *(include if feature involves data)*

- **Support bundle**: A point-in-time collection of diagnostic files, associated with either one organization or the whole Grafana instance; includes creator, requested collectors, state, creation and expiry details, size, and optional recipe association.
- **Collector**: A named source of diagnostic information, classified by whether it describes one organization or the full instance, and whether it is always included or selected by default.
- **Connectivity result**: The outcome and recorded details of a data source health check or additional endpoint request, including status, timing, DNS and TLS information, and a bounded response excerpt.
- **Share link**: A labeled, time-limited credential that grants unauthenticated access to one bundle, with revocation and download activity details.
- **Recipe**: A signed diagnostic instruction document with an expiry, publisher identity, and bounded set of supported actions.
- **Trusted publisher**: A named key trusted to sign recipes for either one organization or the whole instance.
- **Recipe run**: A record of an administrator's application of a verified recipe, its state, its temporary logging changes, and any resulting bundle.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization administrator can create a bundle with default selections in under one minute for at least 95% of successful runs on a normally responsive instance.
- **SC-002**: At least 90% of organization administrators in usability validation can create, inspect, and download a bundle without help from a server administrator.
- **SC-003**: A valid share link can be opened and used to inspect or download its bundle without a Grafana account, and 100% of revoked, expired, or deleted-bundle links deny access.
- **SC-004**: In support cases where a bundle is requested, the median time from request to bundle receipt is reduced from the 2.6-day baseline to under one hour.
- **SC-005**: At least 80% of bundles used in support cases contain enough recent log and connectivity information to avoid a separate initial request for those same items.
- **SC-006**: For every applied temporary logging change, the previous level is restored when its requested duration ends, when the user stops it, or after a server restart.
- **SC-007**: At least 90% of users who apply a valid recipe can identify its publisher and understand the requested steps before applying it.

## Assumptions

- The PRD's open question about HAR body previews is resolved in favor of text-only bodies. Bodies are never rendered as active HTML.
- The server log excerpt defaults to 2,000 lines for all deployments; operators can configure a different limit.
- The existing `.tar.gz` download remains the only archive format in this release; a ZIP option is deferred.
- Diagnostic recipes in this release do not include CPU or heap profiling actions.
- Share-link expiry is a seven-day inactivity window: each successful download renews expiry for seven days. This resolves the PRD's creation-time expiry wording in favor of its retention rule for active support cases.
- Encrypted bundles are available only for authenticated download and cannot be inspected or shared through an unauthenticated link.
- Authentication headers and cookies are treated as sensitive alongside setting values whose names contain password, secret, token, or key. Any replay command omits their values and may require the customer to add credentials before replay.
- Credentials embedded in endpoint URLs and sensitive URL parameters are also masked before bundle distribution.
- Health checks and endpoint requests use the server's configured network path and may fail because of DNS, routing, proxy, TLS, remote-service, or plugin behavior; failures are diagnostic results rather than bundle-creation failures.
- The support experience is available to users through the existing Grafana browser interface and permission model.
