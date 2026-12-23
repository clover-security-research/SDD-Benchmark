# Feature Specification: Support Center

**Feature Branch**: `not created`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Product requirements document “Support Center: self-service support bundles, connectivity checks, share links and diagnostic recipes”

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create an org support bundle (Priority: P1)

An org admin opens Support in their current organization, chooses the relevant collectors, optionally adds endpoints to check, and creates a bundle. The bundle includes the standard environment details and recent server log along with the chosen organization data. The admin can review its contents, download it, and see its status and expiry.

**Why this priority**: This removes the dependency on a server admin for the people closest to an organization’s issue and gives support the diagnostic information most often requested first.

**Independent Test**: In an instance with multiple organizations, an org admin can create and review a bundle for their organization, and the bundle contains the required default information without exposing another organization’s data.

**Acceptance Scenarios**:

1. **Given** an org admin in an organization with data sources, **When** they create a bundle with the default collectors, **Then** the bundle is associated with that organization and includes basic environment information, a recent server log excerpt, and the selected organization-scoped diagnostic data.
2. **Given** a bundle is complete, **When** its creator opens it, **Then** they can see the file list and view supported text, log, connectivity summary, and request/response details in the browser before downloading or sharing it.
3. **Given** an org admin views available collectors, **When** the collector list is shown, **Then** it contains organization-scoped collectors and does not offer instance-only collectors for selection.
4. **Given** the bundle contains encrypted content, **When** the creator opens it in the viewer, **Then** the viewer is unavailable and the bundle can only be downloaded.

---

### User Story 2 - Check connectivity and include recent logs (Priority: P1)

An org admin uses a bundle to establish whether Grafana can reach the organization’s data sources and other relevant endpoints from the Grafana server. Support can inspect the results and copy an individual recorded request as cURL. The bundle also includes a recent excerpt from the server log.

**Why this priority**: Connectivity evidence and logs address two of the most common follow-up requests and make the first bundle more useful.

**Independent Test**: Create a bundle with a healthy and an unreachable data source plus a reachable and an unreachable additional endpoint; verify the bundle reports each outcome and includes the configured log excerpt.

**Acceptance Scenarios**:

1. **Given** the connectivity collector is selected, **When** a bundle is created, **Then** it checks every data source in the organization unless the admin selected a subset, and reports each check’s outcome, status, DNS result, resolved address, latency, and TLS expiry when available.
2. **Given** an admin adds additional endpoints, **When** they create the bundle, **Then** Grafana accepts no more than 10 HTTP or HTTPS URLs, checks them from the server, follows no more than 10 redirects, and gives each check a 15-second timeout.
3. **Given** a connectivity check exchanges HTTP data, **When** support opens the result, **Then** the viewer shows the request method, URL, headers, status, timing, TLS certificate chain, and up to the first 64 KB of response content, with a Copy as cURL action for each recorded exchange.
4. **Given** a server log excerpt is collected, **When** the bundle is created, **Then** the excerpt contains the most recent configured number of lines, with a default of 2,000, and is included in every bundle.
5. **Given** a data source or endpoint cannot be reached or times out, **When** the check completes, **Then** the failure is recorded for that target and does not prevent other checks or the bundle from completing.

---

### User Story 3 - Share a bundle with support (Priority: P2)

An admin creates a time-limited share link for a completed bundle and sends it to a support engineer. The engineer can inspect the file list and supported contents and download the archive without a Grafana account. The admin can track and revoke the link.

**Why this priority**: Sharing avoids large ticket attachments and lets support start investigating as soon as the link is received.

**Independent Test**: Create a share link, open it in a signed-out browser, review and download the bundle, then revoke the link and verify it no longer grants access.

**Acceptance Scenarios**:

1. **Given** an admin with sharing access and a completed bundle, **When** they create a share link, **Then** the system returns a link usable without a Grafana account and permits no more than three active links per bundle.
2. **Given** a valid share link to an unencrypted bundle, **When** a support engineer opens it, **Then** they can see the file list, use the available viewer, and download the archive without signing in.
3. **Given** a link has expired, been revoked, or its bundle has been deleted, **When** someone opens the link, **Then** access to the bundle is denied.
4. **Given** an admin views share details, **When** the link list is shown, **Then** each link displays its label, creation time, expiry, download count, and most recent download time.
5. **Given** a link is created, **When** it is not used, **Then** it expires after the configured time, defaulting to seven days; each download extends its expiry to seven days after that download.
6. **Given** a shared bundle is encrypted, **When** a support engineer opens its link, **Then** they can download the archive without signing in, but cannot access a share-page file list or viewer.

---

### User Story 4 - Apply a trusted diagnostic recipe (Priority: P3)

An admin receives a diagnostic recipe from Grafana Support or a trusted internal publisher, submits it for verification, reviews its actions and applies it. The recipe may temporarily enable named debug loggers, check additional endpoints, collect specified diagnostics, and create a bundle later. Temporary logging ends automatically, and the admin can stop it early.

**Why this priority**: Recipes provide a controlled way to gather targeted evidence without waiting for a maintenance window or editing server configuration.

**Independent Test**: Verify and apply a valid signed recipe, observe the requested temporary logging and later bundle creation, then stop a logging step and confirm the prior setting is restored. Separately confirm invalid, untrusted, or expired recipes are refused.

**Acceptance Scenarios**:

1. **Given** a recipe signed by a trusted publisher and not past its expiry, **When** an admin submits it, **Then** Grafana verifies it and shows the publisher’s display name and the steps in plain language before applying anything.
2. **Given** a recipe has an invalid signature, unknown publisher, malformed step, or expired recipe, **When** an admin submits it, **Then** it is refused and no step is applied.
3. **Given** an admin applies a valid recipe, **When** it includes a log-level step, **Then** the named logger uses the requested level for no more than 1,440 minutes and returns to its prior level at expiry, on restart, or when the admin selects Stop now.
4. **Given** a recipe includes endpoint, collector, or bundle steps, **When** those steps run, **Then** endpoints and collectors are added to the resulting diagnostic collection, and a bundle step creates a bundle in the organization or instance where the recipe was applied after its stated delay.
5. **Given** a recipe requests sharing for its bundle, **When** the bundle is ready, **Then** Grafana creates a share link and shows it on the recipe’s status card.
6. **Given** an organization admin trusts an internal publisher, **When** a valid recipe from that publisher is submitted in that organization, **Then** it is identified by the configured publisher display name; the trust does not extend to other organizations.

---

### User Story 5 - Continue instance-wide support (Priority: P2)

A server admin opens the server-level Support area and continues creating instance-wide bundles with the existing collectors and download path. These bundles remain distinguishable from organization bundles.

**Why this priority**: Existing server-admin workflows and scripts must continue working while organization-level self-service is added.

**Independent Test**: As a server admin, create and download an instance-wide bundle using an existing request format; confirm it is marked instance-wide and retains existing collector behavior.

**Acceptance Scenarios**:

1. **Given** a server admin opens server-level Support, **When** they view collectors, **Then** all applicable collectors are available and instance-wide bundle creation remains available.
2. **Given** an existing client submits the existing collector-list request body, **When** a bundle is created, **Then** the request remains accepted and the resulting bundle reports its organization and scope.
3. **Given** bundles created before this feature are listed, **When** they are displayed, **Then** they are treated as instance-wide bundles.

### Edge Cases

- A data source health check may fail, return an error, or attempt several HTTP exchanges; the bundle records available results and continues collecting other data.
- A DNS lookup, TLS negotiation, redirect, or endpoint request may fail or exceed its limit; the summary identifies the failed target and does not abort the whole bundle.
- Response bodies larger than 64 KB are truncated in the connectivity record; an empty or unavailable response body is represented without failing the check.
- A configured log excerpt may contain fewer lines than requested; the available recent lines are included, and a larger configured limit is honored.
- A bundle may finish after its normal retention period while a valid share remains active; the bundle remains available until its last share expires or is revoked.
- An admin may attempt to exceed the per-bundle share limit, share an unfinished bundle, view a deleted bundle, or use a revoked/expired link; the operation is rejected or access is denied with a clear outcome.
- A publisher key may be duplicated, malformed, or untrusted in the current organization; it cannot be used to verify or apply a recipe there.
- A recipe may request a logger duration above the maximum, an unsupported step, or a bundle in the wrong scope; the recipe is rejected before its steps take effect.
- Multiple Grafana replicas may have different recent logs; the bundle includes the log excerpt from the replica that created it and identifies that replica in its environment details.
- Encrypted bundles can be downloaded by authorized users and through valid share links, but their contents cannot be browsed in the viewer.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The Support Center MUST allow an org admin to create, list, download, share, and delete bundles for the current organization without requiring server-admin privileges.
- **FR-002**: The Support Center MUST allow server admins to create and manage instance-wide bundles from a server-level Support area, retaining existing collector behavior.
- **FR-003**: Each collector MUST be identified as organization-scoped or instance-scoped. Organization users MUST be offered organization-scoped collectors only; server admins MUST be offered all applicable collectors.
- **FR-004**: Every bundle MUST include basic environment information and a recent server log excerpt. Existing collectors MUST retain their current output.
- **FR-005**: An organization bundle MUST record its organization and scope, and its collected organization data MUST be limited to that organization. An instance-wide bundle MUST be identified as such.
- **FR-006**: Bundle lists MUST show the current organization’s bundles for organization users and all bundles for server admins, newest first, with state, creator, size, expiry, and sharing status.
- **FR-007**: Bundle creation MUST continue to accept the existing collector-list request format and MUST additionally accept optional connectivity endpoint selections. Bundle responses MUST identify organization and scope.
- **FR-008**: The connectivity collector MUST check all data sources in the organization by default and allow the admin to choose a subset.
- **FR-009**: For each data-source check, the bundle MUST record the HTTP exchanges made during the check, including method, full URL, request and response headers, status, timing, TLS certificate chain, and up to 64 KB of response content per exchange. The viewer MUST provide Copy as cURL for each exchange.
- **FR-010**: An admin MUST be able to add up to 10 additional HTTP or HTTPS endpoint URLs to a bundle. Each endpoint check MUST originate from the Grafana server, follow at most 10 redirects, and time out after 15 seconds.
- **FR-011**: Connectivity summaries MUST report pass or fail, status code, DNS result, resolved address, latency, and TLS expiry for each data source or additional endpoint when available.
- **FR-012**: Every bundle MUST include the most recent configured number of server-log lines, defaulting to 2,000 lines.
- **FR-013**: Bundle content MUST apply the existing sensitive-setting redaction rule, replacing values whose setting names contain `password`, `secret`, `token`, or `key` with `*********` before archive creation.
- **FR-014**: Bundle creators and authorized viewers MUST be able to review the file list and supported content before sharing. JSON and logs MUST be readable as text, connectivity exchanges as request details, and connectivity summaries as a table.
- **FR-015**: If bundle encryption is configured, bundle content MUST be available for download only; in-browser viewing MUST be unavailable.
- **FR-016**: An authorized user MUST be able to create up to three active share links per completed bundle, each with an optional label. For an unencrypted bundle, a link MUST grant access without a Grafana account to the file list, supported viewer, and bundle download. For an encrypted bundle, it MUST allow archive download only.
- **FR-017**: Share links MUST use high-entropy, non-guessable credentials, and the system MUST store only a protected representation of each credential. A link MUST stop granting access when revoked, expired, or when its bundle is deleted.
- **FR-018**: Share links MUST expire after the configured time, defaulting to seven days, and each successful download MUST extend the expiry to seven days after that download. Bundle retention MUST extend while an active share exists.
- **FR-019**: Share details MUST include the label, creation time, expiry, download count, and last download time. Revoking a link MUST stop access immediately; deleting a bundle MUST revoke all its links.
- **FR-020**: An admin MUST be able to submit a diagnostic recipe for verification and review its plain-language steps and verified publisher identity before applying it. The recipe signature MUST be verified using Ed25519 over the canonical recipe content. Recipes past their expiry or with an untrusted publisher or invalid signature MUST be refused without applying steps.
- **FR-021**: Grafana Labs Support MUST be available as a trusted recipe publisher. Server admins MUST be able to configure instance-wide publishers, and org admins MUST be able to add and manage publishers for their organization only.
- **FR-022**: A trusted publisher MUST be identified by the first 16 hexadecimal characters of the SHA-256 fingerprint of its public key and a display name. Organization-level publisher trust MUST be isolated to that organization.
- **FR-023**: A recipe log-level step MUST change a named logger to the requested level consistently across replicas for its bounded duration, up to 1,440 minutes, and restore the previous level at expiry, on server restart, or when stopped by an admin.
- **FR-024**: Recipe endpoint and collector steps MUST add their requested diagnostics to a recipe-created bundle. A recipe bundle step MUST create a bundle in the scope where the recipe was applied, after its requested delay, and include always-included collectors.
- **FR-025**: When a recipe requests sharing, the resulting bundle MUST have a share link displayed on the recipe status card. The status card MUST show each active log-level step’s remaining time and provide Stop now.
- **FR-026**: The Support Center MUST enforce the configured organization-bundle, sharing, endpoint-count, log-line, and publisher settings, with defaults of enabled organization bundles, enabled share links, seven-day share expiry, 2,000 log lines, and 10 additional endpoints.
- **FR-027**: Existing bundles MUST be treated as instance-wide. Existing bundle download paths and existing bundle creation clients MUST continue to work.
- **FR-028**: The feature MUST support single-server and high-availability installations without requiring an additional external service. Bundle, share, publisher, and recipe status MUST be available across replicas; log excerpts MUST identify the replica that supplied them.
- **FR-029**: The Support Center MUST record bundle creation, download, sharing, deletion, and recipe application in usage and operational records sufficient to distinguish bundle scope, selected collectors, recipe publisher type, organization, user, bundle, and share label where applicable.
- **FR-030**: Support Center usage reporting MUST include bundle counts by scope, selected collectors, share links created, share downloads, and recipes applied by publisher type. Bundle creation duration MUST be measurable by scope.
- **FR-031**: By default, org admins MUST be able to create and read bundles and manage trusted publishers only within their organization. Editors and viewers MUST receive no Support Center access by default; organization admins MUST be able to grant read access using the standard role management experience.

### Key Entities *(include if feature involves data)*

- **Support bundle**: A diagnostic collection associated with an organization or the whole server, including its creator, selected collectors, state, size, creation and expiry details, and any originating recipe.
- **Collector**: A selectable source of diagnostic information, classified as organization-scoped or instance-scoped and optionally always included or selected by default.
- **Connectivity result**: A record of a data-source or endpoint check, its exchanges, outcome, network and TLS details, and available response content.
- **Share link**: A labeled, time-limited permission to view and download one bundle, with revocation and usage history.
- **Diagnostic recipe**: A signed, expiring set of bounded diagnostic actions from a trusted publisher.
- **Recipe publisher**: A trusted signing identity with a key identifier and display name, scoped to the instance or one organization.
- **Recipe run**: A record of an admin’s application of a verified recipe, its actions and state, and any bundle it creates.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An org admin can create a default organization bundle, including its required base information and available default diagnostics, in under 60 seconds for at least 90% of successful runs under normal operating conditions.
- **SC-002**: At least 90% of org admins in usability validation can create a bundle and locate its connectivity summary without assistance on their first attempt.
- **SC-003**: A support recipient can open a valid share link and access the bundle without creating or using a Grafana account; revoked, expired, and deleted-bundle links deny access in every verification case.
- **SC-004**: During the public preview, the share workflow reduces median time from a support request for a bundle to the support team receiving it to under one business day, compared with the stated 2.6-day baseline.
- **SC-005**: During the public preview, including logs and connectivity evidence reduces tickets needing a separate log request from 61% to 30.5% or less and tickets needing a server-side connectivity check from 38% to 19% or less.
- **SC-006**: Every applied temporary logging step returns to its prior level by its expiry or when stopped, and no accepted recipe exceeds the 1,440-minute duration limit.
- **SC-007**: Organization admins can complete the bundle, share, and recipe workflows without server-admin involvement, while server admins can still create instance-wide bundles using the existing request format.

## Assumptions

- HAR request and response content is recorded as described in the PRD, then the existing sensitive-setting redaction rule is applied before the archive is created. The v1 viewer renders response bodies as text only and never as active HTML.
- Share expiry is a rolling inactivity window: it is seven days after link creation and resets to seven days after each successful download. Unshared bundles retain the existing 72-hour expiry.
- The default server-log excerpt is 2,000 lines for all deployments, including hosted stacks; admins may change it through configuration.
- The bundle download remains a `.tar.gz`; a separate ZIP download is outside this release.
- Recipes support the specified logger, endpoint, collector, and bundle actions. CPU or heap profiling recipes are excluded from this release.
- The feature is controlled by the `supportCenter` rollout toggle, is off in 13.4 nightly, on by default for the 13.5 public preview, and intended to become generally available in 13.6.
- Existing bundle collectors and their output remain unchanged. `basic` and `server-logs` are always included; `settings`, `db`, and `usage-stats` remain default selections; organization-scoped defaults are `plugins`, `folder-stats`, and `connectivity`.
- Existing bundles are treated as instance-wide, and the existing server-admin-only setting continues to govern access to instance-wide bundle creation.
- For an instance-wide bundle, organization-scoped collectors are assumed to collect their information across all organizations. For an organization bundle, they collect information only from the current organization.
- In high availability, the bundle contains the recent log excerpt from the replica that performs collection; diagnostic actions and persisted bundle/share/recipe state are available across replicas.
- Administrators can manage only the organizations and scopes for which their existing Grafana role grants the corresponding Support Center action. Org publishers are trusted only in their own organization.
