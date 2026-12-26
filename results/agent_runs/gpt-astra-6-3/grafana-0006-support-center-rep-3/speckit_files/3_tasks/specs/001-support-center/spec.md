# Feature Specification: Support Center

**Feature Branch**: Detached checkout, feature directory `001-support-center`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Support Center PRD, reviewed 2026-12-02

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Gather evidence for one organization (Priority: P1)

Dana opens Administration → Support, chooses New bundle, adds a corporate proxy and identity discovery address, and keeps the defaults. She reviews recent errors and sees which connections failed from Grafana.

**Why this priority**: Waiting for infrastructure staff delays 44% of Enterprise bundle requests.

**Independent Test**: Use two organizations with distinct data sources and log entries. Build, inspect, download and delete a bundle as an administrator of only one.

**Acceptance Scenarios**:

1. **Given** one healthy and one failing source, **When** Dana creates the bundle, **Then** its row progresses from pending to complete and the summary distinguishes both sources and both extra addresses.
2. **Given** a completed bundle, **When** Dana inspects a failed exchange, **Then** she can read the error as text and copy the request as cURL with sensitive values masked.
3. **Given** another organization's bundle identifier, **When** Dana tries to read, share or delete it, **Then** access is denied without disclosing its contents or changing it.

### User Story 2 - Keep instance support available (Priority: P1)

Sam uses Server admin → Support for an instance-wide incident and follows an existing ticket download link.

**Why this priority**: Existing incident workflows must survive the rollout.

**Independent Test**: Start with a pre-upgrade bundle and run an existing collector-only creation script as Sam.

**Acceptance Scenarios**:

1. **Given** the default access settings, **When** Sam opens the server page, **Then** all bundles and collector choices are available and the old download still works.
2. **Given** the same settings, **When** Dana requests an instance-only optional collector directly, **Then** Grafana refuses the request before collection.

### User Story 3 - Share evidence without an account (Priority: P2)

Dana sends a labelled link to Ola, who reviews the failing request and downloads a large archive without a ticket attachment.

**Why this priority**: The portal's 25 MB limit excludes large bundles.

**Independent Test**: Share a completed unencrypted bundle with two signed-out browsers using separate links.

**Acceptance Scenarios**:

1. **Given** a valid link, **When** Ola previews files then downloads once, **Then** only that link records one download and its time.
2. **Given** two links, **When** Dana revokes one, **Then** its page, files and download immediately become inaccessible while the other works until expiry or deletion.

### User Story 4 - Collect temporary debug evidence (Priority: P2)

Dana reviews a signed recipe from Ola, enables two named debug loggers for four hours and receives a fresh bundle link.

**Why this priority**: Customers can capture intermittent faults without a maintenance window.

**Independent Test**: Apply a short signed recipe with two loggers, an endpoint and a delayed bundle. Repeat with early stop.

**Acceptance Scenarios**:

1. **Given** a valid Labs signature, **When** Dana previews the recipe, **Then** she sees “Verified · Grafana Labs Support” and all effects before any change occurs.
2. **Given** an applied recipe, **When** the delay ends, **Then** one bundle in the original scope includes the requested evidence and its link appears on the status card after completion.
3. **Given** active countdowns, **When** Dana chooses Stop now, **Then** both previous levels return across running replicas and the card reflects the change.

### User Story 5 - Trust an internal support team (Priority: P3)

Dana registers Ravi's public key as Kestrel L2 for her organization.

**Why this priority**: Internal teams can offer the same assistance independently of Labs.

**Independent Test**: Preview Ravi's signed document in two organizations before and after registering and removing his key in one.

**Acceptance Scenarios**:

1. **Given** local trust in only one organization, **When** both preview the recipe, **Then** only that organization sees “Verified · Kestrel L2”.
2. **Given** a successful preview, **When** the key is removed, the document changes or its validity ends before application, **Then** application fails without starting any step.

### Edge Cases

- With no sources, report an empty source list and still check supplied endpoints. Distinguish unavailable measurements from zero and unsupported checks from successful ones.
- A failed check, timeout or redirect limit produces a per-target result. Archive creation failure produces a failed row with a reason and no downloadable partial archive.
- Concurrent share requests must never exceed three active links. Invalid, revoked, expired and deleted links reveal no bundle details.
- If a replica stops after scheduling, another can finish the scheduled work once. A restarted process resumes configured logging. A short log history includes only available lines.
- Reject invalid durations, conflicting active overrides for the same logger, unsupported steps and disallowed collectors before any recipe effects.

## Requirements *(mandatory)*

### Functional Requirements

#### Scope and access

- **FR-01** — Organization administrators must be able to create, list, inspect, download, share and delete current-organization bundles under Administration → Support. List newest first with state, creator, requested collectors, size, expiry and share status. Enforce scope on every action, including direct requests and scheduled work.
- **FR-02** — Server admin → Support must list all bundles and create instance bundles. Preserve the existing server-admin-only control, enabled by default. Classify legacy and new instance bundles with organization ID zero. Preserve existing download links and collector-only submissions. Accept optional connectivity choices and return scope and organization ID on creation.
- **FR-03** — Retain existing bundle reader and writer roles, add sharing to writer and provide a separate publisher writer role. With organization bundles enabled, grant all three to organization admins in their organization and Grafana admins. Editors and Viewers receive none by default. Enterprise teams granted reader access may inspect and download within scope without modifying anything.
- **FR-04** — Offer only organization choices on the organization page and all choices on the server page. Apply the following rules equally to manual and recipe bundles. Keep existing collector output except for adding the building replica identity to basic information.

| Collectors | Scope | Selection |
| --- | --- | --- |
| Basic information, server log excerpt | Instance | Required in both scopes |
| Settings, database, usage statistics | Instance | Selected by default on server page |
| Users, LDAP authentication, OAuth providers | Instance | Optional on server page |
| Plugins, folder statistics, connectivity | Organization | Selected by default on both pages |

#### Evidence and review

- **FR-05** — Run normal health checks from Grafana for all in-scope data sources by default or just the selected sources. Record every outgoing exchange during each check in `connectivity/<datasource-uid>.har`.
- **FR-06** — Accept up to ten configurable additional HTTP or HTTPS addresses per bundle by default. Use the server's normal proxy and permitted destinations for each GET and each redirect, following at most ten redirects within 15 seconds per address. Record exchanges in `connectivity/endpoints.har`. Apply identical limits to recipes.
- **FR-07** — Capture the method, full address, request content, sent and received headers, response status, timing, certificate chain and first 64 KB of each response. Preserve the sent request for Copy as cURL on every exchange subject to FR-10. Identify omissions and truncation.
- **FR-08** — Show `connectivity/summary.json` as a table with one result per target, pass or failure, status code, name lookup result, resolved address, latency, certificate expiry and any failure reason.
- **FR-09** — Always include a point-in-time excerpt of the building replica's latest 2,000 formatted server log lines by default, configurable at the current logging level. Identify that replica in `basic.json`.
- **FR-10** — Before archiving any file, replace values of settings whose names contain password, secret, token or key, ignoring case, with `*********`. Mask credentials, cookies and reusable access links throughout logs, exchanges and copied commands. Exclude unrelated organizations' private information from organization evidence, including mandatory excerpts.
- **FR-11** — Let authorized readers browse the file list, read logs and JSON as text, and inspect exchange lists with a detail pane and summary table. Render captured bodies as inert text. When encryption keys are configured, encrypt the archive for those keys and permit authorized download only, disabling preview and sharing.

#### Sharing and retention

- **FR-12** — When sharing is enabled, allow up to three active optionally labelled links per completed unencrypted bundle. Reveal each unique link once, using 32 random bytes encoded in URL-safe base64. Retain only its SHA-256 digest. Possession permits signed-out viewing and archive download for that bundle alone.
- **FR-13** — Show each link's label, creation, expiry, download count and last download on the row. Count successful archive downloads only. Revocation ends access immediately across replicas. Deletion ends all associated access.
- **FR-14** — Expire links at creation plus the configured lifetime (168 hours by default), regardless of downloads. Retain bundles for 72 hours from creation or until the final active link ends, whichever is later, unless explicitly deleted. Once ordinary retention has passed, remove the bundle when no active links remain.

#### Recipes and trust

- **FR-15** — Offer Recipes in both Support areas to users allowed to create there. Accept pasted or uploaded signed JSON. Show title, publisher, expiry, scope and all steps in plain language, including server-wide logging effects and planned sharing. Require explicit Apply after preview.
- **FR-16** — Verify the Ed25519 signature over the RFC 8785 canonical recipe object against a trusted key identified by the first 16 hexadecimal characters of its SHA-256 public-key fingerprint. Show “Verified · <publisher display name>” only after verification. Check trust, signature, permissions, step validity and expiry again at application. Reject unknown, ambiguous, malformed, altered or expired submissions with a reason.
- **FR-17** — Trust Grafana Labs Support by default and allow server-configured publishers instance-wide. Under Administration → Support → Trusted publishers, allow local publisher writers to list, add by display name and public key, and remove local trust only. Local keys cannot replace global keys or authorize instance recipes.
- **FR-18** — A log_level step changes a named logger to the specified supported level without restart on all running replicas for 1–1,440 minutes. Show individual countdowns. Restore previous levels on expiry or Stop now and configured levels on restart.
- **FR-19** — Combine endpoint and collector steps with the bundle step's selections and required collectors. Create the bundle once after the specified nonnegative delay in minutes under the original actor and scope. If sharing was requested, create a link on success and present it once on the status card. Show run state, failures and resulting bundle. Reject unavailable sharing before application and respect subsequent disabling.
- **FR-20** — Keep bundle, link, publisher and run status consistent across replicas. Support single-node SQLite and high-availability installations without additional external services.

#### Rollout and reporting

- **FR-21** — Preserve existing behavior with `supportCenter` off in 13.4 nightly. Enable by default in 13.5 preview on 2027-02-23 including all Cloud stacks, retiring the toggle at 13.6 GA on 2027-04-20. Honor the master bundle switch and separate organization and sharing switches, all enabled by default. Disabling organization access preserves server administration. Disabling sharing blocks new and existing public access.
- **FR-22** — Report creations by scope, collector selections, link creations, shared downloads and recipe applications by built-in, instance or organization publisher. Measure creation duration by scope and total shared downloads without user labels. Record one informational event per creation, download, share, deletion and recipe application with applicable bundle identifier, organization, actor and link label. Identify anonymous downloads without recording link secrets.

### Key Entities *(include if feature involves data)*

- **Bundle** — A dated archive with unique identity, creator identity, organization, scope, selected collectors, optional originating recipe, lifecycle state and retention deadline.
- **Collector and evidence** — A named diagnostic source with scope, default and mandatory selection rules. Each connectivity target has a result and zero or more exchanges.
- **Share link** — A revocable grant for one archive with creator, label, validity window and download history.
- **Publisher** — A named signing identity with a public key, fingerprint identifier, trust scope, registration actor and date.
- **Recipe and run** — A signed, expiring set of instructions and a distinct application recording publisher, applying user, time, scope, steps, countdowns, state and resulting bundle.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** — In at least 19 of 20 trials with two responsive data sources and two responsive extra addresses, an organization admin obtains a default bundle in under one minute without server-admin help.
- **SC-02** — In at least 9 of 10 representative incident exercises, support can identify the environment, review recent errors and determine target reachability from the first bundle without requesting additional evidence.
- **SC-03** — A signed-out engineer can inspect and download a bundle larger than 25 MB in every valid-link trial. Across both deployment modes, zero attempts succeed after expiry, revocation or deletion.
- **SC-04** — In all timed, stopped and restarted logging exercises, affected loggers return to their expected levels. A four-hour exercise produces exactly one scheduled bundle without a maintenance window.
- **SC-05** — Across all two-organization acceptance cases, no unauthorized bundle, publisher trust or private evidence crosses organization boundaries.
- **SC-06** — During the first 90 days after GA, reduce median time from support request to bundle receipt from 2.6 days to under one day for participating customers.

## Assumptions

- The explicit seven-day promise and FR-17 of the PRD take precedence over the conflicting download-extension description. Downloads never renew access.
- Use text-only previews, 2,000 lines on Cloud as elsewhere, and the existing tar.gz format only. Defer profiling beyond GA. Remote sessions, impersonation, automatic portal upload, continuous shipping and changes to existing diagnostic content beyond replica identification are outside scope.
- Organization confidentiality and secret masking take precedence over exact authenticated replay and complete raw logs. Support supplies its own credentials for replay. Omit lines that cannot safely be attributed or shared. Internal addresses are eligible only where existing server network policy permits them.
- Instance collection covers all organizations for organization collectors, keeping identically named evidence distinguishable by organization. Existing authorized server scripts retain instance scope. Organization actions use the selected organization at submission even if the user later switches.
- A recipe may change logging alone or schedule one bundle. Endpoint and collector additions require that bundle. Stop now restores logging only. Recipe expiry limits application, not completion of an accepted run. Recheck authorization before delayed collection and sharing.
- Delivery depends on existing role management, plugin health checks, logging, archive encryption, server connectivity policies and provision of the Labs verification key. Success thresholds beyond the PRD's one-minute goal are proposed evaluation targets. Responsive test targets answer within two seconds each.
