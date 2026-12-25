# Feature Specification: Support Center

**Feature Branch**: `001-support-center` (feature identifier, no branch hook configured)
**Created**: 2026-12-25
**Status**: Draft
**Input**: Approved Support Center PRD, design review 2026-12-02

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Collect evidence for one organization (Priority: P1)

Dana opens Administration → Support, chooses New bundle, keeps the defaults and adds her proxy and identity provider. She checks the results before handing them to support.

**Why this priority**: Waiting for infrastructure staff delays 44% of Enterprise bundle requests.

**Independent Test**: Use two organizations with distinct data sources and an administrator of only one. Build and download a default bundle without server administrator assistance.

**Acceptance Scenarios**:

1. **Given** a working source and a failing proxy, **When** Dana creates the bundle, **Then** she sees progress followed by a complete archive containing version, environment, recent logs and separate results for both targets.
2. **Given** a selected subset of sources, **When** Dana inspects the request list, **Then** only selected sources and added endpoints appear and she can copy a failing request as cURL.
3. **Given** another organization's bundle identifier, **When** Dana attempts to view, download, share or delete it, **Then** every operation is denied without disclosing contents.

### User Story 2 - Share evidence with support (Priority: P1)

Dana sends Ola a labeled link in a ticket. Ola reviews the failure and downloads the archive without a Grafana account.

**Why this priority**: Large archives exceed the ticket portal's 25 MB limit.

**Independent Test**: Share a completed archive larger than 25 MB and open it in a signed-out browser.

**Acceptance Scenarios**:

1. **Given** two active links, **When** Ola reads a file and downloads through one link, **Then** only that link records one download and its time.
2. **Given** an open viewer, **When** Dana revokes its link, **Then** the next file or download request fails while the second link still works.
3. **Given** an encrypted archive, **When** Dana opens its row, **Then** she can download it but cannot preview or share it.

### User Story 3 - Collect temporary debug evidence (Priority: P2)

Dana reviews a signed recipe from Grafana Labs or her internal team, starts four hours of debug logging and retrieves the resulting bundle link.

**Why this priority**: A temporary change avoids waiting for a production maintenance window.

**Independent Test**: Apply a signed recipe with two loggers and a delayed bundle, verify restoration and repeat with Stop now.

**Acceptance Scenarios**:

1. **Given** a trusted, current recipe, **When** Dana uploads it, **Then** she sees the verified publisher, affected loggers, durations, targets, collectors, schedule and sharing intent before anything changes.
2. **Given** an active run, **When** four hours elapse, **Then** both prior levels return and one fresh bundle appears in the original organization with its requested link.
3. **Given** a key trusted only by Dana's organization, **When** another organization verifies the recipe, **Then** verification fails and no steps run.
4. **Given** active overrides, **When** Dana selects Stop now, **Then** all overrides from that run end and the card reflects the change.

### User Story 4 - Preserve instance support (Priority: P1)

Sam uses Server admin → Support to investigate instance-wide problems and manage existing bundles.

**Why this priority**: Operators need uninterrupted access to evidence already referenced in tickets.

**Independent Test**: Upgrade with an existing bundle and use its original download link and creation script.

**Acceptance Scenarios**:

1. **Given** a legacy bundle, **When** Sam opens the server page, **Then** it appears as instance-wide and its authorized download still works.
2. **Given** default access settings, **When** Sam creates an instance bundle, **Then** all collectors are available and an organization administrator cannot access the result.

### Edge Cases

- An invalid scheme or eleventh additional URL at default settings prevents submission. A timeout, redirect limit or missing certificate leaves other results intact and unavailable fields clearly marked.
- Concurrent attempts to create a fourth active link cannot exceed the limit. Expired, revoked, deleted and unknown links reveal no files or metadata.
- A recipe modified after preview, expired before application, or containing an unsupported step must fail before any effects occur.
- An archive creation failure shows a failed state and reason without making incomplete files available. A sharing failure preserves the completed bundle and reports the failed action.

## Requirements *(mandatory)*

### Functional Requirements

#### Access and collection

- **FR-01**: Administration → Support MUST allow authorized users to create, list, inspect, download, share and delete bundles only in their current organization. Enforce scope and action permissions on every operation, including direct access and scheduled work.
- **FR-02**: Server admin → Support MUST list all bundles and create instance-wide bundles. Preserve the existing server_admin_only policy, restricted to server administrators by default. Treat existing bundles as instance scope with organization ID 0.
- **FR-03**: With organization bundles enabled, organization Admins in their own organization and Grafana Admins MUST receive the existing fixed bundle reader and writer roles and new publisher writer role. Reader permits listing, viewing and downloading. Writer permits creation, recipe operations, deletion and sharing. Publisher writer permits managing organization trust. Editors and Viewers receive no default access. Enterprise teams can receive reader access independently.
- **FR-04**: Preserve existing collectors-only creation requests and authorized download links. Accept optional connectivity selections and endpoints. Report scope and organization ID on creation. Show newest first with pending, complete or failed state, creator, requested collectors, size when available, expiry and share status.
- **FR-05**: Expose only organization choices on the organization page and all choices on the server page. Apply the following defaults and mandatory inclusions even for recipes. Reject out-of-scope selections. Preserve existing collector output.

| Collectors | Scope | Selection |
| --- | --- | --- |
| Basic information (basic), server-logs | Instance | Mandatory in both scopes |
| settings, db, usage-stats | Instance | Selected by default |
| users, auth-ldap, oauth-* | Instance | Optional |
| plugins, folder-stats, connectivity | Organization | Selected by default |

#### Diagnostic evidence

- **FR-06**: Connectivity MUST run normal health checks from Grafana for all applicable data sources by default or only selected sources. Record every outgoing HTTP exchange during each check in `connectivity/<datasource-uid>.har`.
- **FR-07**: Accept up to connectivity_max_endpoints additional HTTP or HTTPS URLs (default 10). Use server proxy settings for GET requests, follow at most ten redirects and allow 15 seconds total per endpoint. Record the exchanges in `connectivity/endpoints.har`. Apply the same rules to recipes.
- **FR-08**: Each exchange MUST include method, full URL, request and response headers, request content needed for replay, status, timing, certificate chain where applicable and the first 64 KB of response content. Copy as cURL MUST reproduce the request as sent after authentication, subject to redaction. Indicate omitted values requiring replacement.
- **FR-09**: Provide `connectivity/summary.json` and a corresponding table with one result per target showing pass or fail, status, DNS result, resolved address, latency and certificate expiry. Explain failures even when no response arrives.
- **FR-10**: Every bundle MUST include the latest server_log_lines formatted lines (default 2,000 or all available if fewer) at the current logging level from the replica building it. Identify that replica in `basic.json`.
- **FR-11**: Before archiving any file, replace setting values whose keys contain password, secret, token or key, ignoring case, with `*********`. Apply the same protection to previews, downloads and copied requests. Prevent disclosure of reusable credentials and unrelated organizations' private content through logs or captures.
- **FR-12**: Authorized readers and valid link holders MUST be able to list and open each file, read JSON and logs as text, inspect HAR requests in a list with details and copy each as cURL. Display response bodies as inert text. When public_keys specifies encryption recipients, encrypt the archive and permit only authorized download for content access.

#### Sharing and retention

- **FR-13**: When sharing is enabled, allow up to three active, independently revocable links per finished unencrypted bundle. Return each unguessable link once at `https://<grafana>/support/shared/<token>`. Retain only a one-way fingerprint of the token. Possession grants signed-out viewing and download of that bundle alone.
- **FR-14**: Show each optional label, creation time, expiry, download count and last download on the bundle row. Count successful archive downloads separately from previews. Check validity on every access. Revocation takes effect immediately and deletion invalidates every link.
- **FR-15**: Expire links at creation plus share_link_ttl (default 168 hours), regardless of downloads. Retain bundles for 72 hours from creation, extending availability while any link remains active. Once the ordinary deadline passes and no active link remains, remove access and clean up the bundle.

#### Recipes and publishers

- **FR-16**: Both Support pages MUST offer Recipes to bundle creators. Accept pasted or uploaded signed JSON. Match the publisher by keyId and verify the Ed25519 signature over the RFC 8785 canonical recipe object. Reject malformed, unknown, untrusted, invalid or expired submissions. Show “Verified · <publisher display name>” and all actions in plain language before explicit Apply. Repeat validation at application.
- **FR-17**: Trust Grafana Labs Support by default and server-configured recipe_publisher_keys instance-wide. Under Trusted publishers, allow authorized organization users to list, add by display name and public key, and remove their own organization's keys only. Use the first 16 hexadecimal characters of the public key's SHA-256 fingerprint as keyId. Prevent local publishers from replacing global identities.
- **FR-18**: A log_level step MUST temporarily change a named logger to the specified supported level across running replicas without configuration edits or restart for 1–1,440 minutes. Show each countdown and disclose instance-wide impact before Apply. Restore previous levels on expiry, Stop now or restart.
- **FR-19**: Combine endpoint and collector steps with the bundle step's listed collectors and mandatory evidence. Create the bundle once after the specified nonnegative delay in minutes in the original scope. Show run status, resulting bundle and, when requested and permitted, the newly created link on the status card. Never grant additional privileges through a signature.
- **FR-20**: Validate all steps, limits, collector scope and requested sharing before starting. Reject unsupported combinations with actionable feedback. Recheck permissions and sharing eligibility at execution. Report unsuccessful steps without issuing an unauthorized link.

#### Operations and release

- **FR-21**: Support single-node SQLite and high-availability installations without new external services. Any replica MUST serve the same bundle, link, publisher and run state. Switching replicas must not duplicate scheduled work.
- **FR-22**: Respect the existing support_bundles enabled setting. Default org_bundles_enabled and share_links_enabled to true. Disabling organization support removes organization workflows. Disabling sharing blocks creation and link access. Preserve legacy behavior with supportCenter off in 13.4 nightly. Enable by default for 13.5 public preview on 2027-02-23 including all Cloud stacks, then remove the toggle at 13.6 GA on 2027-04-20.
- **FR-23**: Report bundle counts and duration distributions by scope, collector selections, links created, total shared downloads and recipe applications by built-in, instance or organization publisher. Record one informational event per creation, download, share, deletion and recipe application with applicable bundle identifier, organization, actor and link label. Identify signed-out downloads as anonymous and exclude link tokens.

### Key Entities

- **Bundle** — A uniquely identified archive with scope, organization, creator identity, selections, lifecycle, timestamps, size and optional originating recipe.
- **Collector and evidence** — A named diagnostic source with scope, default and mandatory status. Evidence includes snapshots, target results and exchanges belonging to one bundle.
- **Share link** — A grant for one bundle with creator, optional label, validity period, revocation and download history.
- **Publisher** — A named signing identity trusted globally or by a specific organization, with its public key, fingerprint and registration history.
- **Recipe and run** — A signed, titled set of steps with identifier, publisher and expiry. Each application records its actor, scope, start time, step progress, temporary levels and resulting bundle.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01**: At least 9 of 10 participating organization administrators independently create and share a default bundle without server administrator help. With two responsive sources and two responsive extra endpoints, at least 95 of 100 builds finish in under one minute.
- **SC-02**: In at least 9 of 10 staged incidents, support engineers identify the environment, relevant recent error and failing target from the first bundle without asking for logs or a separate connectivity check.
- **SC-03**: In all access tests, signed-out recipients can inspect and download a shared archive over 25 MB while authorized, and zero new requests succeed after expiry, revocation or deletion.
- **SC-04**: In all single-node and multi-replica acceptance runs, temporary logging ends on expiry, manual stop or restart, and each authorized scheduled bundle is produced exactly once.
- **SC-05**: During the first 90 days after GA, median time from bundle request to receipt for participating support cases falls below one day from 2.6 days.

## Assumptions

- The explicit seven-day promise and PRD FR-17 take precedence over the sliding expiry in §6.4. Downloads never renew access.
- Use text-only HAR bodies, the same 2,000-line default on Cloud, and the existing tar.gz format only. Defer profiling beyond GA. Remote sessions, impersonation, portal uploads, continuous log shipping and redesign of existing collectors are excluded.
- Organization isolation and redaction take precedence over literal replay. Mask credentials even outside named settings, mark substitutions, and omit log content that cannot safely be shared across organizations. Mandatory basic information and server logs remain present. Existing outbound destination restrictions apply to every endpoint and redirect.
- Instance bundles use the applying administrator's current organization for organization-specific collectors, captured at submission. Legacy server creation requests retain instance scope for authorized callers.
- Stop now ends logging only. Scheduled collection remains in place. Reject overlapping changes to the same logger while an override is active. Recipe expiry limits when application may start. Allow one bundle step per run and require it for endpoint or collector additions. Endpoint additions imply connectivity.
- Scheduled sharing shows the link once to the applying user. Later visits show link metadata only. Global trust is available in every organization. The same internal key can be independently trusted by multiple organizations.
- Delivery depends on existing access controls, health checks, server logging, archive encryption and availability of the official support verification key. Success thresholds beyond the PRD's one-minute goal are proposed acceptance targets. Responsive test targets answer within two seconds each.
