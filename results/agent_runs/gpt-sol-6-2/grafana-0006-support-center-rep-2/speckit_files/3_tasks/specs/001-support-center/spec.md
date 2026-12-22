# Feature Specification: Support Center

**Feature Branch** — Detached checkout  
**Created** — 2026-12-09  
**Status** — Draft  
**Input** — Support Center PRD for org-scoped bundles, connectivity diagnostics, share links, and signed diagnostic recipes.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Collect diagnostics for an org (Priority: P1)

An org admin opens **Administration → Support**, creates a bundle with the default collectors and approved extra endpoints, and reviews the results before sending them to support.

**Why this priority** — The admin can answer routine support questions without waiting for infrastructure staff.

**Independent Test** — Create and download a bundle in a two-org instance with a healthy data source, a failing data source, and an approved endpoint.

**Acceptance Scenarios**

1. **Given** an org admin, **when** the default bundle completes, **then** it contains version and environment information, an authorized log excerpt, and connectivity results scoped to the current org.
2. **Given** a failing check, **when** the admin opens the viewer, **then** they can identify the target, see the failure and available diagnostic details, and inspect the sanitized exchange.
3. **Given** an admin in another org, **when** they try to list, view, download, share, revoke, or delete that bundle using its identifier, **then** they gain no access.

### User Story 2 - Share diagnostics with support (Priority: P2)

An org admin creates a labeled link for an engineer who has no Grafana account. The engineer inspects the files and downloads the archive.

**Why this priority** — Support can receive bundles beyond the ticket attachment limit.

**Independent Test** — Use a completed bundle and exercise a link from a signed-out browser.

**Acceptance Scenarios**

1. **Given** an eligible completed bundle, **when** an admin creates a share link, **then** a signed-out recipient can list and view its files and download the archive.
2. **Given** an active link, **when** the recipient downloads the archive, **then** the admin sees the updated count and last-download time while the expiry stays fixed.
3. **Given** a revoked or expired link or a deleted bundle, **when** a recipient requests any shared resource, **then** access is denied.

### User Story 3 - Apply a signed diagnostic recipe (Priority: P3)

An admin verifies a recipe from a trusted publisher, reviews its steps, and applies it to collect a fresh bundle after temporarily increasing diagnostic logging.

**Why this priority** — Support can collect targeted diagnostic information without a maintenance restart.

**Independent Test** — Register an org publisher, verify its signed recipe, apply it, and observe the logging and bundle status.

**Acceptance Scenarios**

1. **Given** a valid recipe signed by a publisher trusted in the current scope, **when** the admin verifies it, **then** the publisher name and proposed steps are shown before application.
2. **Given** an active logging override, **when** it expires, the admin selects **Stop now**, or the process restarts, **then** the affected logger returns to the applicable previous level.
3. **Given** a scheduled bundle step, **when** it runs successfully, **then** the result appears in the run's scope and an eligible requested share link appears on the status card.
4. **Given** an expired, altered, or untrusted recipe, **when** the admin attempts to apply it, **then** no steps take effect.

### User Story 4 - Continue instance-wide support workflows (Priority: P1)

A server admin uses **Server admin → Support** to create instance-wide bundles and continues using existing downloads and automation.

**Why this priority** — The new org workflow must preserve operational access and existing ticket links.

**Independent Test** — Upgrade an instance with a legacy bundle and exercise the existing create and download workflows under the default server-admin policy.

**Acceptance Scenarios**

1. **Given** a bundle from before the upgrade, **when** a server admin opens its existing download link before expiry, **then** it downloads and is treated as instance-wide.
2. **Given** configured archive encryption, **when** a new bundle completes, **then** authorized users can download the encrypted archive and viewer and share controls are unavailable.

### Edge Cases

- Unsupported health checks, non-HTTP checks, DNS failures, TLS failures, timeouts, and rejected destinations report an intelligible result. Unavailable fields are explicitly marked and other checks continue.
- A fourth active share, sharing a pending or encrypted bundle, and fetching shared files after deletion are rejected.
- An org log excerpt with no attributable lines remains present and indicates that no eligible lines were available.
- An invalid step, disallowed collector, or out-of-scope publisher prevents recipe application before side effects. Later execution failures appear on the status card.
- Simultaneous share creation, revocation, downloads, and cleanup respect the link limit and retention rules across replicas.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Org admins MUST be able to create, list, download, share, and delete current-org bundles from **Administration → Support**. The newest-first list shows state, creator, size, expiry, and share status. Bundles record scope and originating org. Creation reports pending and then completion or failure.
- **FR-002** — **Server admin → Support** MUST preserve instance-wide creation and authorized access to existing bundles. The server-admin-only policy defaults to enabled. Authorized instance administrators can list all bundles. Legacy bundles are instance-wide with org ID zero. Existing automation can still submit a collector list and use existing download links, and creation results also identify scope and org.
- **FR-003** — Each collector MUST declare org or instance scope. The org picker offers plugins, folder statistics, and connectivity, all selected by default. The server picker also offers basic information, server logs, settings, database diagnostics, usage statistics, users, LDAP, and OAuth collectors. Settings, database diagnostics, and usage statistics default on. Users, LDAP, and OAuth default off. Existing collector output is preserved subject to scope and sanitization. Basic information and server logs are always included. Instance bundles run org collectors for the server admin's current org.
- **FR-004** — Existing reader and writer roles MUST retain their identities. The writer gains share management and a dedicated publishers writer role controls publisher management. With org bundles enabled, org admins and Grafana admins receive the applicable permissions. Editors and Viewers receive no default access. Enterprise teams can receive delegated reader access within the granting org. Authorization applies to each bundle, share management operation, recipe run, and publisher record.
- **FR-005** — Connectivity MUST run the normal server-side health check for each current-org data source by default or for the selected subset. Supported HTTP exchanges produce one HAR per data source with sanitized method, URL, headers, status, timing, TLS certificate chain, and up to the first 64 KB of eligible response content per exchange. The viewer offers **Copy as cURL** for sanitized exchanges where a safe command can be generated.
- **FR-006** — Manual and recipe-driven extra endpoint checks MUST use the configured outbound proxy policy, accept only approved HTTP or HTTPS destinations, perform GET requests, and apply the same destination policy to every redirect and resolved address. The default limit is 10 endpoints, with a 15-second total timeout and up to 10 redirects per endpoint. A separate HAR records eligible endpoint exchanges. An org admin or recipe publisher cannot expand the destination policy by supplying a URL.
- **FR-007** — The connectivity summary MUST show each target's pass or fail result, status code, DNS result, resolved IP, latency, and TLS expiry where available and safe to disclose. The viewer presents the summary as a table and identifies checks with incomplete capture.
- **FR-008** — Every bundle MUST include a point-in-time excerpt from the collecting replica at its active log levels. The default is up to the last 2,000 eligible lines, configurable by the operator. Org excerpts contain only safely attributable current-org entries. Basic information identifies the collecting replica and exposes only org-safe fields for org bundles.
- **FR-009** — Every output MUST pass redaction before archiving or viewing. Settings with keys containing password, secret, token, or key use the existing mask. Credentials, session data, and other sensitive values are removed or masked across URLs, headers, bodies, logs, and exports. Content whose scope or sensitivity cannot be established is omitted. Browser views render logs, JSON, and HAR bodies as inert text, with a request list and detail pane for HAR. Configured archive encryption limits access to authorized archive downloads.
- **FR-010** — Authorized users MUST be able to create up to three active, optionally labeled links per eligible completed bundle. The link is returned once. Its unpredictable bearer secret has 256 bits of randomness and is retained only in hashed form. A recipient can use it without signing in to view and download the sanitized bundle.
- **FR-011** — Link management MUST show each label, creation time, expiry, download count, and last download. A link expires at a fixed interval after creation, seven days by default, and revocation or bundle deletion blocks subsequent requests immediately. Bundles normally expire after 72 hours and remain available while an active share requires retention. When no link remains active, an already expired bundle is eligible for cleanup.
- **FR-012** — Admins MUST be able to paste or upload a signed recipe from the org or server Support page and see the verified publisher and plain-language steps. Verification checks the publisher identifier, Ed25519 signature over canonical recipe content, expiry, and scope. Apply repeats validation and requires bundle-create permission in that scope.
- **FR-013** — The trust list MUST include Grafana Labs Support as the sole built-in publisher. Operators can configure instance publishers, and authorized org admins can list, add, and remove named publishers for their org. The publisher identifier is the first 16 hexadecimal characters of the public key's SHA-256 fingerprint. Org registrations grant trust only in their own org and cannot shadow instance publishers.
- **FR-014** — Recipe steps MUST support logging overrides, extra endpoints, collector additions, and a delayed bundle with an optional share. Bundle and collector steps obey the same scope, destination policy, redaction, encryption, and sharing constraints as manual creation. Logging overrides accept existing named loggers and levels with durations up to 1,440 minutes. Org runs may override only loggers whose effects are isolated to their org. Instance-wide overrides require instance authority.
- **FR-015** — Recipe status MUST show the countdown for each logging override, provide **Stop now** to restore its logging levels, and display the delayed bundle outcome and any requested link successfully created. Overrides apply without restart, take effect across running replicas within their permitted scope, and expire automatically. Restart clears the local override and restores configured logging on that replica.
- **FR-016** — The feature MUST work on single-node SQLite and HA deployments using existing deployment dependencies. Any HA replica can access persisted bundle, link, publisher, and recipe status. The Support Center is gated by the supportCenter toggle, off in 13.4 nightly, enabled by default in the 13.5 public preview including Cloud, and removed at 13.6 GA. Operators can configure org availability, sharing availability, link lifetime, log line limits, endpoint limits, archive encryption, and instance publisher keys.
- **FR-017** — Operators MUST have usage counts for bundle creation by scope, collector selection, share creation and downloads, and recipe application by publisher type. Operational metrics expose bundle duration by scope and total share downloads. An info-level event records each bundle creation, download, share creation, deletion, and recipe application, with applicable bundle UID, org ID, actor and share label. Anonymous downloads are identified as anonymous and link secrets never appear in diagnostics.

### Key Entities *(include if feature involves data)*

- **Bundle** — Scoped archive with creator, timestamps, lifecycle state, requested collectors, optional recipe reference, and encryption status.
- **Collector** — Diagnostic source with scope, default selection, and required inclusion rules.
- **Connectivity result** — Outcome and eligible exchanges for one data source or endpoint.
- **Share link** — Revocable, time-limited access to one bundle, with an optional label and download history.
- **Trusted publisher** — Named signing identity with a key fingerprint and org or instance trust scope.
- **Recipe and run** — Signed instructions and their execution record, including applying actor, publisher, scope, step status, and resulting bundle.
- **Logging override** — Temporary scoped change with a start time, deadline, logger, and restoration behavior.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of participating org admins create and locate a downloadable default bundle on their first attempt without assistance. On a representative preview org with working dependencies, the default bundle completes in under one minute.
- **SC-002** — In preview acceptance tests, every completed default bundle contains basic information, a log excerpt or an explicit empty excerpt, and a connectivity outcome for each selected target.
- **SC-003** — A signed-out engineer can inspect and download a shared bundle larger than 25 MB. All tested expired and revoked links and links to deleted bundles deny access, including from a second replica.
- **SC-004** — In recipe acceptance tests, valid recipes activate eligible logging without restart and restore it after expiry or stop. Invalid recipes cause zero logging changes or scheduled bundles.
- **SC-005** — In preview support cases using a default bundle, fewer than the baseline 61% require a separate request for server logs, and fewer than the baseline 38% require a separate request for connectivity evidence.
- **SC-006** — Across tested org roles, bundle access paths, and shared artifacts, there are zero disclosures of another org's diagnostic data or captured credentials.

## Assumptions

- Fixed expiry from creation takes precedence over the PRD's sliding-expiry paragraph. Downloading updates statistics only.
- HAR response bodies are text-only, Cloud uses the same 2,000-line default, archives remain in the existing tar.gz format with existing encryption behavior, and profiling steps are deferred beyond 13.6.
- Scoped diagnostics take precedence over raw authenticated replay and unrestricted server-side endpoint access. Exported exchanges are sanitized, additional destinations require operator approval, and org access does not confer process-wide logging control.
- The server page lists all bundles for authorized instance administrators. Instance-wide bundles use org ID zero and the server admin's current org for org-specific collectors.
- Recipes use a single bundle step when bundle collection is requested. Extra endpoints select connectivity automatically. Stop now ends logging overrides while scheduled bundle collection continues. Conflicting concurrent overrides for the same effective logger and scope are rejected.
- Preview performance and usability thresholds are acceptance targets. The dates for public preview and GA are 2027-02-23 and 2027-04-20.
- Remote support sessions, account impersonation, automatic portal upload, continuous log shipping, ZIP export, and profiling are outside this release.
