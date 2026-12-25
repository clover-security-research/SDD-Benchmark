# Feature Specification: Support Center

**Feature Branch** — Existing checkout at detached HEAD  
**Created** — 2026-12-24  
**Status** — Draft  
**Input** — Approved Support Center PRD, design review 2026-12-02.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Collect evidence for one organization (Priority: P1)

Dana opens **Administration → Support**, selects **New bundle**, adds her proxy and identity provider, and keeps the defaults. Support can now see which connection failed and what Grafana logged around the failure.

**Why this priority** — Waiting for an infrastructure admin delays 44% of Enterprise bundle requests.  
**Independent test** — Create a default bundle in one of two organizations and inspect its contents and list entry.

**Acceptance scenarios**

1. Given two organizations with different data sources, when Dana collects for her current organization, then the summary identifies only its selected sources and her extra endpoints, and the bundle appears first in its list.
2. Given a failing connection alongside a healthy one, when Dana opens the completed bundle, then she can distinguish both results, inspect the captured exchange and copy its shareable request details as cURL.
3. Given a bundle belonging to the other organization, when Dana requests it directly, then she cannot read, change, share or delete it.

### User Story 2 - Keep instance-wide support working (Priority: P1)

Sam uses **Server admin → Support** or his existing automation to collect instance diagnostics.

**Why this priority** — Existing scripts and ticket links are part of the support workflow.  
**Independent test** — Use a pre-upgrade bundle and an unchanged collector-only creation request.

**Acceptance scenarios**

1. Given an existing bundle, when Sam follows its download link after upgrade, then the archive downloads and its record shows instance scope.
2. Given the default server-admin restriction, when Sam opens the instance page, then all collectors and bundles are available. Dana's organization role alone grants access only in her organization.

### User Story 3 - Hand a case to support (Priority: P2)

Dana previews a finished bundle and sends a labeled link to Ola, who has no Grafana account.

**Why this priority** — A direct handoff avoids the support portal's 25 MB attachment limit.  
**Independent test** — Open a link to a prepared archive in a signed-out browser, download it, then revoke the link.

**Acceptance scenarios**

1. Given a valid link, when Ola opens a HAR file, then she sees requests and their details. When she downloads the archive, Dana sees the updated count and last download time.
2. Given two links, when Dana revokes one, then the other still works. When she deletes the bundle, both deny access to every file and the archive.

### User Story 4 - Run a signed diagnostic recipe (Priority: P2)

Dana reviews support's four-hour logging recipe, applies it and retrieves the follow-up bundle. Her internal L2 team can publish recipes under its own name.

**Why this priority** — Temporary logging lets support collect evidence during an incident without waiting for a restart.  
**Independent test** — Register an organization publisher, preview a signed recipe, apply it, and observe expiry and delayed collection. Repeat with Stop now.

**Acceptance scenarios**

1. Given a valid recipe from Kestrel L2, when Dana uploads it, then she sees “Verified · Kestrel L2”, the affected scope, duration, endpoints, collectors and sharing choice before any action takes effect.
2. Given an applied recipe, when four hours elapse, then the override ends and one follow-up bundle appears with its requested link. Stopping an override early restores the previous effective level across affected replicas.
3. Given an expired, altered or untrusted recipe, when Dana attempts to apply it, then Grafana explains the refusal and performs zero steps. A key trusted only in another organization cannot authorize a run here.

### Edge Cases

- Empty source lists, non-HTTP checks and failures before an HTTP response still yield summary entries for each attempted target. Unavailable fields are marked unavailable. Other targets continue.
- Reject invalid endpoint lists and out-of-scope collector selections before collection. A timeout, prohibited redirect or eleventh redirect ends that check with a recorded failure.
- Concurrent share creation must respect the three-active-link limit. Revoked, expired and unknown tokens disclose no bundle content, including through previously copied file URLs.
- A restart clears temporary logging. Ending one overlapping override preserves any other active override and ultimately restores the configured level. A replica change cannot duplicate a scheduled bundle or its link.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-01 | Organization admins can create, list, download, share and delete bundles in their current organization. Check scope and action on every operation, including direct file access and scheduled work. |
| FR-02 | Server admins retain the instance page, all-bundle list and instance-wide creation under the existing server_admin_only policy. Existing records migrate to instance scope with orgId 0. |
| FR-03 | Offer only organization collectors on the organization picker and all collectors on the instance picker. Apply the classification below to manual and recipe collection. Existing collectors retain their output. |
| FR-04 | Every archive includes basic information and a recent server-log excerpt even when neither was selected. Identify the building replica in basic.json. |
| FR-05 | Existing collector-only creation requests and download links continue to work. Creation accepts optional connectivity selections and endpoints and reports orgId and scope. Organization scope records the current organization. |
| FR-06 | List bundles newest first with state, creator, size, expiry and share status. A pending job becomes complete when the archive is ready or visibly failed if assembly fails. |
| FR-07 | Run the normal health check from Grafana for every in-scope data source by default or only selected ones. For every HTTP exchange record method, URL, request and response headers, status, timing, TLS certificate chain and the first 64 KiB of response body in connectivity/<datasource-uid>.har, subject to FR-11. Offer Copy as cURL per entry. |
| FR-08 | Accept up to connectivity_max_endpoints additional HTTP(S) URLs (default 10). Use server-side GET with instance proxy and outbound access policies, including on each redirect, at most 10 redirects and a 15-second timeout per endpoint. Capture the same details in connectivity/endpoints.har. |
| FR-09 | Show connectivity/summary.json as a table with one result per source or endpoint, pass/fail, status code, DNS result, resolved IP, latency and TLS expiry where available. |
| FR-10 | Snapshot up to the latest server_log_lines formatted lines at the current effective log levels on the building replica (default 2,000). Apply the disclosure rules below before including the excerpt. |
| FR-11 | Apply redaction to every file before archiving. Replace setting values whose key contains password, secret, token or key, case-insensitively, with nine asterisks. Credentials and unrelated tenant data must also be excluded from shared evidence, including logs, URLs, headers, bodies and copied commands. |
| FR-12 | Authorized readers can preview the archive's file list, JSON and logs as text, connectivity summary as a table, and HAR requests in a list with a detail pane. Render captured bodies as inert text. |
| FR-13 | Where public_keys is configured, encrypt archives for those recipients and allow authorized download only. Disable viewing and public sharing for these archives. |
| FR-14 | Share on a complete, unencrypted bundle returns /support/shared/<token> once. Possession permits signed-out listing, viewing and archive download for that bundle alone. Use 32 random bytes encoded as base64url and retain only the SHA-256 digest of the token. |
| FR-15 | Permit up to three active links per bundle, each with an optional label. Display label, creation, expiry, download count and last download on the bundle row. |
| FR-16 | Revocation immediately disables that link across replicas. Deletion disables every link immediately. Viewing files does not count as downloading the archive. |
| FR-17 | Expire links at creation plus share_link_ttl (default 168 hours). Retain a bundle for its normal 72 hours or until its last active link expires, whichever is later. Downloads do not extend access. |
| FR-18 | Accept pasted or uploaded signed JSON on both Recipes pages. Verify the Ed25519 signature over the RFC 8785 canonical recipe, publisher trust in the applying scope, permitted steps and expiresAt before showing verified status and again before application. Preview all effects in plain language. |
| FR-19 | Trust Grafana Labs Support by default and server-configured recipe_publisher_keys across the instance. Organization publisher managers can list, add and remove named keys in their organization. Identify keys by the first 16 hex characters of the SHA-256 public-key fingerprint. Reject ambiguous identities. |
| FR-20 | Support log_level (named logger, specified level, positive duration up to 1,440 minutes), endpoint (same constraints as FR-08), collector (eligible addition), and bundle (create after afterMinutes in applying scope with requested, added and mandatory collectors). If share is true, create a link and show it on the run card. Reject incompatible sharing requests before application. |
| FR-21 | Bundle creators may apply trusted recipes in their authorized scope. Show a countdown per active override and Stop now to restore levels. Expiry and restart restore logging without a configuration edit. |
| FR-22 | Retain fixed reader and writer roles, adding support.bundles:share to writer. Add fixed:support.publishers:writer for support.publishers:write. With org_bundles_enabled enabled, grant organization access to Admin and Grafana Admin. Editors and Viewers receive none by default. Enterprise admins can delegate reader access to teams. |
| FR-23 | Support single-node SQLite and HA without new external dependencies. Any replica can serve bundle, publisher, link and recipe state. Apply authorized logging changes consistently across replicas. |
| FR-24 | Honor the existing support bundle enablement and encryption settings. Default org_bundles_enabled and share_links_enabled to true, server_admin_only to true and recipe_publisher_keys to empty. Disabling links prevents creation and access while disabled. |
| FR-25 | Count creation by scope, collector choices, link creation, downloads and recipe applications by publisher type (built-in, instance, organization). Report grafana_support_bundle_duration_seconds by scope and grafana_support_share_downloads_total without labels. The supportbundle.service log records creation, download, sharing, deletion and recipe application at info level with applicable bundle UID, organization, actor and share label. Identify signed-out downloads as anonymous. |
| FR-26 | Gate the feature with supportCenter, off in 13.4 nightly, on by default for 13.5 preview (2027-02-23) including all Cloud stacks, removed at 13.6 GA (2027-04-20). Grafana Labs Support is the only built-in Cloud publisher. |

| Collector | Scope | Selection |
| --- | --- | --- |
| basic, server-logs | Instance | Mandatory in both scopes |
| settings, db, usage-stats | Instance | Selected by default on instance page |
| users, auth-ldap, oauth-* | Instance | Optional on instance page |
| plugins, folder-stats, connectivity | Organization | Selected by default in both scopes |

### Key Entities *(include if feature involves data)*

- **Bundle** — Identified archive with scope, organization, creator identity, requested collectors, creation and expiry times, state, size, and originating recipe ID when applicable.
- **Connectivity result** — A target's health outcome, summary measurements and associated recorded exchanges.
- **Share link** — A revocable grant for one bundle with a label, creator, lifetime and download history.
- **Trusted publisher** — A display name and public key trusted at instance or organization scope.
- **Recipe and run** — A publisher-signed, expiring set of steps and a record of its application, including applying user, time, scope, status, active overrides and resulting bundle.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** — In a preview exercise with two healthy organization data sources and two responsive additional endpoints, an organization admin obtains a default bundle within 60 seconds of submission without infrastructure-team assistance.
- **SC-02** — For each seeded connectivity failure, a support engineer using the first bundle can identify the version, environment, failing target, observed failure and available recent log context without requesting a second artifact.
- **SC-03** — A signed-out engineer can inspect and download a bundle larger than 25 MB. Across expiry, revocation and deletion tests, zero subsequent requests return its contents through the invalid link.
- **SC-04** — In both single-node and HA exercises, a four-hour recipe produces exactly one follow-up bundle and restores all affected logging levels. The admin completes the workflow without editing configuration or restarting Grafana.
- **SC-05** — In a two-organization acceptance exercise, neither administrator can obtain the other organization's diagnostic data, use its publisher trust or alter its logging.

## Assumptions

- The seven-day promise in the goals and FR-17 governs the conflicting sliding retention proposal. Expiry is measured from creation even while a case remains open.
- HAR bodies use text only. Cloud and self-managed deployments both start at 2,000 log lines. The archive format remains .tar.gz. Profiling steps are deferred beyond GA. Remote sessions, impersonation, portal uploads and continuous log shipping are outside this release.
- Organization evidence includes only attributable tenant records and safe instance context. Omit lines or payloads that cannot safely be attributed or sanitized. Copy as cURL preserves shareable request details and indicates where the engineer must supply credentials. This qualifies the PRD's exact-replay wording.
- Organization logging steps must be enforceable for that organization. Reserve process-wide overrides for authorized instance administrators. Reject a recipe before any step runs if its scope cannot be enforced. This resolves the tension between organization authority and process-wide logging.
- Stop now ends logging overrides. A separately scheduled bundle remains due at its displayed time. Recipe expiry is the deadline to apply it. Once accepted, its displayed schedule governs execution.
- Existing bundle collection, data-source health checks, outbound networking policy, role delegation, encryption and retention are dependencies. Legacy server-admin automation retains instance scope. Instance-wide connectivity covers sources across organizations, with distinct attribution if source UIDs coincide.
