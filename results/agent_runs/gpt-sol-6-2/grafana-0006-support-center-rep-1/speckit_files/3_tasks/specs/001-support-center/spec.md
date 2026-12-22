# Feature Specification: Support Center

**Feature Branch** — Detached checkout

**Created** — 2026-12-09  
**Status** — Draft  
**Input** — Support Center PRD covering org support bundles, connectivity diagnostics, share links, and signed diagnostic recipes.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Collect diagnostics for an organization (Priority: P1)

An org admin opens **Administration → Support**, selects **New bundle**, and collects diagnostics for a support ticket without involving infrastructure staff.

**Why this priority** — Self-service removes the server-admin handoff and gives support enough context to start investigating.

**Independent Test** — Create a default bundle in one of two orgs, inspect it, then try to access it from the other org.

**Acceptance Scenarios**

1. **Given** an org admin and configured data sources, **when** the default bundle finishes, **then** the admin can review basic information, recent logs within the permitted scope, and a connectivity summary, then download the archive.
2. **Given** a second org, **when** its admin lists bundles or attempts to open, share, or delete the first org's bundle, **then** access is denied and the first org's data is absent.
3. **Given** a server admin, **when** they use **Server admin → Support**, **then** they can create an instance-wide bundle and retrieve existing bundles.

### User Story 2 - Share a bundle with support (Priority: P2)

An org admin sends a support engineer a link to a finished bundle. The engineer can inspect its files and download it without signing in.

**Why this priority** — This removes attachment size limits and account provisioning from the handoff.

**Independent Test** — Share a completed bundle and open it in a signed-out browser. Revoke the link and repeat the visit.

**Acceptance Scenarios**

1. **Given** a live link to an unencrypted bundle, **when** the recipient opens it, **then** they can list and read files, inspect sanitized HTTP exchanges, copy a credential-free request example, and download the archive.
2. **Given** a revoked or expired link, or a deleted bundle, **when** the recipient opens the page, a file, or the archive, **then** each request is denied.
3. **Given** three active links, **when** the admin tries to add a fourth, **then** creation is refused until a slot is available.

### User Story 3 - Apply a signed diagnostic recipe (Priority: P3)

An admin reviews a signed recipe, applies time-limited logging, and gets a follow-up bundle after the diagnostic window.

**Why this priority** — Support can gather targeted evidence during production hours without a config change or restart.

**Independent Test** — Apply a signed recipe from a trusted test publisher and observe the change, its restoration, and the resulting bundle.

**Acceptance Scenarios**

1. **Given** a valid recipe from Grafana Labs Support or a publisher trusted in the current scope, **when** the admin uploads or pastes it, **then** the publisher and proposed actions are shown before confirmation.
2. **Given** an applied recipe with an authorized logging change, **when** its timer expires or the admin selects **Stop now**, **then** the previous level is restored without a restart.
3. **Given** an authorized scheduled bundle with sharing enabled, **when** collection finishes, **then** the status card shows the resulting bundle and share link.
4. **Given** an expired, altered, untrusted, or out-of-scope recipe, **when** an admin tries to apply it, **then** the reason is displayed and no action starts.

### Edge Cases

- Unavailable health checks, DNS failures, TLS failures, timeouts, and refused destinations appear per target and allow the remaining diagnostics to finish.
- Pending or failed bundles cannot be shared. Encrypted bundles support authenticated download only.
- Permissions apply equally to bundle lists, direct file access, downloads, link management, and recipe actions. Org switching changes the eligible records and publishers.
- Bundle deletion invalidates all links, including links served by another replica. Simultaneous share creation enforces the three-link limit.
- A restart restores runtime logging levels. Overlapping runs must preserve any still-authorized override when another run ends.
- A recipe whose requested share cannot be created shows the failure on its status card and leaves the completed bundle available to its authorized admins.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Org admins MUST be able to create, list, inspect, download, share, and delete bundles in their current org. The newest-first list MUST show state, creator, size when available, expiry, and share status.
- **FR-002** — The server support page MUST list all bundles for authorized operators and support instance-wide creation. The existing server-admin-only setting MUST keep its default and continue governing instance-wide access. Existing bundle creation requests and download links MUST continue working. Legacy bundles MUST be treated as instance-wide.
- **FR-003** — Every collector MUST declare org or instance scope. Org bundle selection MUST offer plugins, folder statistics, and connectivity, selected by default. The server page MUST also offer settings, database, and usage statistics by default, with users, LDAP, and OAuth collectors opt-in. Basic information and a server log excerpt MUST be included automatically in both scopes. Existing collectors MUST retain their diagnostic purpose and honor bundle scope and disclosure rules.
- **FR-004** — The connectivity collector MUST check all eligible data sources by default or the selected subset through their normal server-side health checks. Instance-wide collection MUST preserve org attribution and distinguish duplicate data source identifiers.
- **FR-005** — Admins MUST be able to include up to ten approved HTTP(S) endpoints, subject to the operator's configured cap. Checks MUST use the server's configured proxy behavior, issue GETs, and enforce a 15-second timeout and a maximum of ten redirects per endpoint. Destination authorization MUST apply to the original target and each redirect, including the resolved destination. Recipe endpoints MUST obey the same rules. Org-selected probes MUST be restricted to destinations authorized by the instance operator for that org.
- **FR-006** — Connectivity output MUST include a HAR file per data source and one for additional endpoints, with permitted method, URL, headers, status, timing, TLS certificate information, and up to 64 KB of sanitized response content per exchange. The summary file and viewer table MUST show pass or fail, status, DNS result, permitted resolved IP, latency, and TLS expiry when available.
- **FR-007** — The log excerpt MUST capture up to the configured number of recent lines at the active logging levels, defaulting to 2,000. The bundle MUST identify which replica supplied the excerpt. Org bundles MUST include only entries attributable to their org or safe for general disclosure. Lines whose scope or sensitivity cannot be established MUST be omitted.
- **FR-008** — Every artifact MUST be sanitized before storage or disclosure. Sensitive settings whose keys contain password, secret, token, or key MUST be masked. Diagnostics MUST suppress credentials, session material, signing material, and unauthorized tenant data wherever they appear, including in URLs, headers, bodies, and logs. Where reliable sanitization is unavailable, the affected content MUST be omitted. The viewer MUST display JSON, logs, and response content as inert text, with a request list and detail pane for HAR. Any cURL example MUST use only sanitized fields with placeholders for credentials.
- **FR-009** — Configured encryption keys MUST continue to encrypt the downloadable archive. Encrypted bundles MUST suppress the viewer and share controls.
- **FR-010** — An authorized admin MUST be able to create up to three active, optionally labeled links per finished unencrypted bundle. The link MUST be returned once, use an unguessable bearer token with 256 bits of entropy, and have only a non-recoverable verifier retained. Anonymous access MUST be limited to the linked bundle. Token values MUST be excluded from diagnostics and telemetry.
- **FR-011** — The bundle row MUST show each link's label, creation time, expiry, download count, and last download time. Revocation and deletion MUST take effect immediately for subsequent requests. A link MUST expire at its configured age from creation, seven days by default. Downloads MUST update usage metadata. Bundles MUST expire after 72 hours by default unless an active link requires retention. Once the last link stops working, ordinary retention MUST resume.
- **FR-012** — Admins MUST be able to paste or upload a signed recipe on the Recipes page for their authorized scope. Grafana MUST validate the signature over the canonical recipe, resolve the key against publishers trusted in that scope, reject expired recipes, and show the verified publisher and plain-language steps before execution. Apply MUST recheck validity and all step permissions before starting any step.
- **FR-013** — Grafana Labs Support MUST be built in. Server admins MUST be able to configure instance publishers. Org admins MUST be able to add, list, and remove named publishers for their org. Trust granted by an org MUST be confined to that org. A publisher ID MUST use the first 16 hexadecimal characters of the public-key SHA-256 fingerprint, with ambiguous publisher identities refused.
- **FR-014** — Recipes MUST support temporary logger levels, approved endpoints, eligible collectors, and scheduled bundle creation. Logger levels MUST expire within 1,440 minutes and restore the prior effective level on expiry, Stop now, or restart. Org admins MAY apply logging changes confined to their org. Instance-wide logging changes MUST require server-admin authority regardless of publisher. Active changes MUST apply consistently across replicas within their authorized scope.
- **FR-015** — Bundle steps MUST run in the applying scope at the requested delay with named eligible collectors, additional collector steps, and always-included collectors. The recipe card MUST show individual logging countdowns, Stop now, and the resulting bundle and any requested eligible share link. In HA, a scheduled action MUST produce a single logical result visible from any replica.
- **FR-016** — Existing reader and writer role names MUST be preserved. The writer role MUST include sharing, and trusted publisher management MUST have a separate role. With org bundles enabled, org Admins and Grafana Admins MUST receive the relevant grants, with org grants confined to the current org. Editors and Viewers MUST have no default grant. Enterprise role assignment MUST continue to support delegation of read access.
- **FR-017** — Support Center MUST work on single-node SQLite and HA deployments without new external services. Operators MUST be able to control bundle availability, org bundles, sharing, share duration, log count, endpoint cap, encryption, and instance publishers. Org bundles and sharing default to enabled when Support Center is active.
- **FR-018** — Usage reporting MUST count creations by scope, collector selections, links created, shared downloads, and recipe applications by publisher type. Operators MUST have bundle-duration metrics by scope and a shared-download counter. Operational events MUST record creation, download, sharing, deletion, and recipe application with applicable bundle UID, org, actor, and share label subject to scope and sanitation. Anonymous events identify the actor as anonymous.
- **FR-019** — Rollout MUST use the `supportCenter` toggle, off in 13.4 nightly and on by default at public preview in 13.5, including Cloud. GA targets 13.6 with the toggle removed.

### Key Entities *(include if feature involves data)*

- **Support bundle** — Scope, org when applicable, creator, state, collector selections, archive, timestamps, and originating recipe run if applicable.
- **Collector** — Diagnostic source with a scope and separate default and always-included settings.
- **Connectivity result** — Target, health outcome, permitted network details, and sanitized exchanges.
- **Share link** — Bundle association, verifier, creator, optional label, lifetime, revocation, and download history.
- **Trusted publisher** — Public key identity, display name, and trust scope.
- **Recipe run** — Applying actor, scope, publisher, verified steps, timing, state, and resulting bundle.
- **Logging override** — Authorized logger and scope, temporary level, expiration, and previous effective level.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In preview acceptance testing, at least 90% of org admins independently create and download a default bundle on their first attempt. A representative run with up to five responsive data sources and two responsive additional endpoints finishes within 60 seconds.
- **SC-002** — Every successful default bundle in the acceptance matrix contains version and environment context, a permitted log snapshot, and a connectivity result for each eligible target, including failed checks.
- **SC-003** — In preview usability testing, at least 90% of support participants open and download a valid shared bundle on the first attempt without an account. Every expired, revoked, and deleted link in the acceptance matrix denies subsequent access.
- **SC-004** — Every authorized logging step in the acceptance matrix expires or stops within one minute of its deadline or stop request, with the previous effective level restored without requiring a restart.
- **SC-005** — During preview, reduce median time from support request to bundle receipt from 2.6 days to one day or less and reduce requests for a separate log excerpt from 61% to below 40%, measured on comparable tickets with Support Center enabled.

## Assumptions

- HAR bodies use plain text. Cloud uses the 2,000-line default. Archive delivery remains tar.gz. Profile steps are deferred beyond GA. Remote sessions, portal uploads, and continuous log shipping are outside this release.
- Share expiry is fixed from creation. The explicit expiry promise takes precedence over the sliding expiry proposed in the PRD's system design. Downloads do not extend retention.
- Instance-wide bundles have no owning org. The originating admin may still have an org context. The existing creation contract retains its legacy default scope for callers entitled to instance-wide creation.
- Org authorization applies to underlying content as well as bundle metadata. Connectivity checks use approved destinations and sanitized artifacts. Org admins may apply recipes with scoped diagnostics, while process-wide logging requires server-admin authority.
- Grafana Labs and instance publishers are available in both scopes. Org publishers are available only in the owning org. Recipes use Ed25519 signatures and RFC 8785 canonical JSON as the publisher interoperability contract.
- Stop now ends the run and cancels pending actions. A restart clears logging overrides. A valid recipe can finish its confirmed schedule after the document's expiry.
- Preview success thresholds and the representative workload are proposed acceptance targets where the PRD gives anecdotes or baseline data. Public preview targets February 23, 2027 and GA targets April 20, 2027.
