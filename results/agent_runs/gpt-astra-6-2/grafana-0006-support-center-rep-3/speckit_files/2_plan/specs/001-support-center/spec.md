# Feature Specification: Support Center

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Support Center PRD, design review 2026-12-02.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Collect evidence for one organization (Priority: P1)

Dana opens Administration → Support, selects New bundle, keeps the defaults and adds her proxy and identity provider. She can tell support which connection failed and what Grafana logged at the time.

**Why this priority**: Waiting for a server admin delayed 44% of Enterprise bundle requests in the PRD.
**Independent Test**: Give Dana an org with a healthy data source and an unreachable endpoint. Have her create and inspect a bundle without server-admin assistance.

**Acceptance Scenarios**

1. **Given** two orgs, **when** Dana creates a bundle in one, **then** she sees its pending and finished states in that org and can download and delete it there. An admin of the other org cannot find or open it by UID.
2. **Given** a failed connection, **when** Dana opens the summary, **then** she can distinguish it from successful checks, inspect available request details and read the recent eligible log lines.
3. **Given** Dana deselects every optional collector, **when** collection finishes, **then** basic information and the server log excerpt are still present.

### User Story 2 - Send a support engineer the evidence (Priority: P1)

Dana reviews a finished bundle and shares a labeled link. Ola opens it without a Grafana account.

**Why this priority**: The link removes the ticket attachment size limit from the handoff.
**Independent Test**: Use a finished bundle and an anonymous browser to inspect, download and then try the same link after revocation.

**Acceptance Scenarios**

1. **Given** a valid link, **when** Ola opens it, **then** she can inspect the file list, read a trace, copy its sanitized request as cURL and download the archive.
2. **Given** two links, **when** Dana revokes one, **then** only the other still works. Deleting the bundle closes both, including direct file and download access.

### User Story 3 - Gather timed diagnostics (Priority: P2)

Ola sends Dana a signed recipe. Dana reviews its publisher, requested logging changes and scheduled collection before applying it. She can also register Ravi's internal support team for her org.

**Why this priority**: Timed diagnostics let support capture an intermittent failure during business hours.
**Independent Test**: Apply a short trusted recipe, inspect its countdown and resulting bundle, then repeat and stop early.

**Acceptance Scenarios**

1. **Given** a trusted, unexpired recipe, **when** Dana uploads or pastes it, **then** she sees the verified publisher and plain-language steps. Only Apply starts the run.
2. **Given** a four-hour recipe with sharing enabled, **when** four hours elapse, **then** the override ends and the status card identifies the resulting bundle and share link.
3. **Given** Ravi's key is trusted only by Dana's org, **when** another org verifies his recipe, **then** verification fails there. Changing a signed step also causes rejection in Dana's org.

### User Story 4 - Diagnose the instance (Priority: P1)

Sam continues to use Server admin → Support and existing ticket download links.

**Why this priority**: Existing instance investigations must continue through upgrade.
**Independent Test**: Upgrade with an existing archive, retrieve it as Sam and create another with an existing collector-selection script.

**Acceptance Scenarios**

1. **Given** a pre-upgrade archive, **when** Sam opens its existing download path, **then** he can retrieve it and it appears as instance-wide.
2. **Given** default permissions, **when** Sam opens the server page, **then** he sees all bundles and collectors. Dana's org role alone grants no instance-wide access.

### Edge Cases

- A failed health check, timeout, missing certificate or non-HTTP plugin result still gets a summary row. Show unavailable fields explicitly and finish the other checks.
- Reject an invalid endpoint or over-limit selection before running checks. Concurrent share requests must respect the three-link limit.
- On a replica with fewer eligible lines than requested, include the available lines and identify the producing replica. An empty excerpt is valid.
- Reject an entire recipe before applying any step if verification fails, it has expired, a step is unknown or unauthorized, or its limits are exceeded. Multiple replicas handling a due run must produce one scheduled bundle.
- File inspection and copy actions expose only files and content included in the finished archive. Render log and response text as inert text.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Org admins can create, list, inspect, download, share and delete current-org bundles under Administration → Support. Enforce scope on every operation, including direct file and archive requests.
- **FR-002** — Server admin → Support lists all bundles and creates instance-wide bundles with org ID 0. Preserve existing creation requests with a collectors list and existing download links. Creation accepts optional connectivity selections and reports scope and org ID. Classify legacy records as instance-wide.
- **FR-003** — Apply the collector matrix below to the picker, direct requests and recipes. The org picker offers only org collectors. Always include the two mandatory outputs in both scopes. Retain existing optional collectors' output contracts.

| Collectors | Scope | Selection |
| --- | --- | --- |
| basic, server-logs | Instance | Always included |
| settings, db, usage-stats | Instance | Default on server page |
| users, auth-ldap, oauth-* | Instance | Optional |
| plugins, folder-stats, connectivity | Org | Default on both pages |

- **FR-004** — Show org bundles newest first with state, creator, size, expiry and share status. A failed build shows a failure state and cannot be shared.
- **FR-005** — Connectivity runs normal data source health checks from Grafana for all eligible sources or a selected subset. Record each outgoing HTTP exchange in connectivity/<datasource-uid>.har with method, URL, request and response headers, status, timing, TLS certificate chain and up to the first 64 KB of response content, subject to disclosure controls below. Offer Copy as cURL on every entry.
- **FR-006** — Accept HTTP or HTTPS additional endpoints, up to connectivity_max_endpoints (default 10). Send GET from Grafana with instance proxy settings, a 15-second timeout per endpoint and at most ten redirects. Apply the instance's permitted destination policy to each destination including redirect hops. Record exchanges in connectivity/endpoints.har.
- **FR-007** — Present connectivity/summary.json as a table with one result per selected source or endpoint, pass/fail, status, DNS result, resolved IP, latency and certificate expiry where available.
- **FR-008** — Include the latest server_log_lines formatted lines (default 2,000) available at the effective logging level on the collecting replica. Identify that replica in basic.json. Org bundles include org-attributable lines and shareable instance diagnostics only.
- **FR-009** — Redact every file before archiving. Replace setting values whose keys contain password, secret, token or key with nine asterisks. Remove reusable credentials from traces, URLs, bodies, logs and copied commands. Preserve diagnostic values such as method, status and timing. The viewer displays JSON and logs as text and HAR as a request list with a detail pane.
- **FR-010** — Honor configured public_keys encryption. Encrypted archives support authorized download only. Disable viewer and public sharing for these archives.
- **FR-011** — For a finished shareable bundle, issue up to three independently revocable links with optional labels at /support/shared/<token>. Reveal each random 32-byte base64url token once and persist only its SHA-256 hash. Possession grants anonymous read and archive download for that bundle alone.
- **FR-012** — Display each link's label, creation, expiry, download count and last download. Count successful archive downloads only. Expire access at creation plus share_link_ttl (default 168h), revocation or bundle deletion, whichever occurs first. Keep a bundle past normal 72-hour retention while any link remains active.
- **FR-013** — On both Support → Recipes pages, verify the Ed25519 signature over the RFC 8785 canonical JSON recipe using a trusted publisher matching keyId. Reject at or after expiresAt. Show “Verified · <publisher display name>” and each proposed step before explicit application. Recheck validity and authority when applying.
- **FR-014** — Trust Grafana Labs Support by default. Server admins configure instance publishers via recipe_publisher_keys. Authorized org admins can list, add, name and remove publishers under Trusted publishers for their org. Identify keys by the first 16 hexadecimal characters of their SHA-256 public-key fingerprint. Org trust cannot change instance trust or another org's trust.
- **FR-015** — A log_level step accepts a named logger and supported level for 1–1,440 minutes. Show a countdown per step. Restore levels on expiry, Stop now or restart without configuration edits. Instance overrides apply across replicas. Org runs may change logging only where the effect can be confined to their org.
- **FR-016** — An endpoint step contributes a URL under FR-006. A collector step contributes an eligible collector. A bundle step collects their union with its listed and mandatory collectors after afterMinutes in the applying scope. If share is true, create a link and show it on the run card. Enforce the same limits and permissions as manual creation.
- **FR-017** — Retain fixed:support.bundles:reader and fixed:support.bundles:writer. Add support.bundles:share to writer and support.publishers:write to fixed:support.publishers:writer. Grant all three roles to org Admin within its org and Grafana Admin by default when org_bundles_enabled is true. Preserve Enterprise reader delegation. Editors and Viewers receive no default rights. Recipe application and stopping require bundle creation authority in scope.
- **FR-018** — Honor the support bundle master switch, server_admin_only (default true), org_bundles_enabled and share_links_enabled (both default true). Disabling sharing blocks anonymous access as well as issuance. Deliver on SQLite single-node and HA installations with existing operational dependencies. Any replica can serve authorized artifacts and run status.
- **FR-019** — Report bundle creations and durations by scope, collector selections, links created, downloads via links, and recipes applied by publisher type (built-in, instance, org). Provide the duration histogram grafana_support_bundle_duration_seconds labeled by scope and unlabeled counter grafana_support_share_downloads_total. Record one supportbundle.service info event for each creation, download, share, deletion and recipe application with applicable bundle UID, org, login and link label. Identify anonymous downloads as such.
- **FR-020** — Gate rollout with supportCenter, off in 13.4 nightly, on by default for 13.5 public preview (2027-02-23) including all Cloud stacks, and removed at 13.6 GA (2027-04-20). With the feature off, preserve legacy bundle access.

### Key Entities

- **Bundle** — Identified archive with scope, org, creator identity, timestamps, selected collectors, state, size and optional originating recipe ID.
- **Collector and check result** — Each collector has scope and selection defaults. Connectivity results associate a target with a summary and available exchanges.
- **Share link** — A single bundle grant with creator, optional label, creation, expiry, revocation and download history.
- **Publisher** — Named signing identity trusted globally or within a specified org.
- **Recipe and run** — A signed proposal with ID, title, publisher key ID, expiry and steps. A run records the applying user, scope, publisher, time, status, active steps and resulting bundle.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In a preview acceptance run with one responsive data source, a responsive proxy and an identity provider, an org admin obtains the default bundle within one minute of submission without server-admin help.
- **SC-002** — From that bundle alone, a support engineer can identify Grafana's version and environment, read recent eligible errors and identify the failing target in a run containing one deliberately unavailable dependency.
- **SC-003** — An engineer without an account can inspect and download a shared bundle larger than 25 MB. Every tested expired, revoked or deleted link denies both operations.
- **SC-004** — An admin completes a four-hour diagnostic run without editing configuration or restarting Grafana. Support receives one resulting bundle, and expiry and early-stop trials both restore prior logging.
- **SC-005** — Across two orgs and two replicas, all tested cross-org bundle and publisher operations are denied and authorized downloads succeed on either replica.

## Assumptions

- Fixed expiry in the product goal and FR-17 governs the conflicting retention description in PRD §6.4. Downloads update activity only. Cleanup resumes once normal retention has elapsed and the final active link ends.
- HAR bodies use text only. Cloud uses the same configurable 2,000-line default. The archive format remains .tar.gz with optional configured encryption. ZIP export and CPU/heap profile steps are deferred beyond GA.
- Tenant isolation and redaction govern the PRD's requests for exact replay, global logs and process-wide logger changes. Support supplies its own credentials for replay. Omit unattributable sensitive lines and reject org logging steps that require instance authority. Server admins can apply those steps at instance scope.
- Instance connectivity includes sources from the selected instance scope with distinct source identities. Preserve each source's org attribution when UIDs coincide.
- Stop now cancels pending collection and restores this run's overrides. For overlapping runs, the most recently applied active override wins; ending it reveals the previous active level. A restarted replica starts at configured levels.
- Reject a recipe that requests sharing when sharing is unavailable. Share URLs appear once upon issuance to the authorized applying user, including delayed issuance through the status card.
- Dependencies are the existing bundle facility, role grants, plugin health checks, server logs, configured publishers and outgoing network policy. Remote support sessions, portal uploads, continuous log shipping and redesign of existing collectors are outside scope.
