# Feature Specification: Support Center

**Feature Branch**: Detached checkout (feature directory `001-support-center`)

**Created**: 2026-12-24

**Status**: Draft

**Input**: Approved Support Center PRD, design review 2026-12-02. Give administrators a self-service way to collect evidence, share it with support and temporarily increase logging without a restart.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Collect evidence for one organization (Priority: P1)

Dana opens Administration → Support, chooses New bundle, keeps the defaults and adds her proxy and identity provider. She reviews the results before sending anything.

**Why this priority**: Waiting for infrastructure staff delayed 44% of Enterprise bundle requests.

**Independent Test**: Use two organizations with distinct data sources and log events. Create, inspect, download and delete a bundle as admin of one.

**Acceptance Scenarios**:

1. **Given** default permissions, **When** Dana starts collection, **Then** her newest row progresses from pending to complete and contains version, environment, recent permitted logs, plugins, folder statistics and checks for her organization.
2. **Given** one failed check and one successful check, **When** Dana opens the summary, **Then** both results appear and she can inspect the failed exchange and copy a sanitized reproduction command.
3. **Given** another organization's bundle identifier, **When** Dana requests its contents or attempts to manage it directly, **Then** she receives no evidence or management access.

---

### User Story 2 - Preserve instance support (Priority: P1)

Sam uses Server admin → Support for an instance-wide incident.

**Why this priority**: Existing tickets and automation depend on continued access.

**Independent Test**: Use a pre-upgrade bundle and an existing collector-only creation script.

**Acceptance Scenarios**:

1. **Given** a retained legacy bundle, **When** Sam follows its original download path, **Then** it downloads and appears as instance-wide in the all-bundles list.
2. **Given** configured encryption keys, **When** Sam builds with all collector choices available, **Then** he can download the encrypted archive and cannot preview or share it.

---

### User Story 3 - Hand off a large bundle (Priority: P2)

Dana sends Ola a labeled link in a ticket. Ola has no Grafana account.

**Why this priority**: The portal limits attachments to 25 MB.

**Independent Test**: Open two links to a completed archive over 25 MB in signed-out sessions.

**Acceptance Scenarios**:

1. **Given** an active link, **When** Ola opens a request, copies it and downloads the archive, **Then** no login is required and only that link records one download.
2. **Given** two active links, **When** Dana revokes one, **Then** its next file and archive requests fail while the other works until expiry or bundle deletion.

---

### User Story 4 - Gather temporary debug evidence (Priority: P2)

Dana reviews a signed recipe for a Loki timeout and approves four hours of detailed logging followed by a fresh bundle.

**Why this priority**: Support can investigate during business hours without waiting for a maintenance window.

**Independent Test**: Apply a known valid recipe on a test instance, observe expiry and repeat with early stop.

**Acceptance Scenarios**:

1. **Given** a valid Grafana Labs Support recipe, **When** Dana previews it, **Then** she sees the verified publisher, affected loggers, server-wide impact, duration, destinations, collection and sharing choices before any changes occur.
2. **Given** approval, **When** four hours elapse, **Then** both loggers return to prior levels and one scheduled bundle appears in the original scope with its requested link on the status card.
3. **Given** active overrides, **When** Dana chooses Stop now, **Then** the run's changes end and the countdowns show they stopped.

---

### User Story 5 - Trust an internal support team (Priority: P3)

Dana registers Kestrel L2 so Ravi can send signed diagnostics without an account.

**Why this priority**: Internal publishers extend the built-in support workflow to managed installations.

**Independent Test**: Verify the same signed document in two organizations before and after registering and removing the key in one.

**Acceptance Scenarios**:

1. **Given** trust only in Dana's organization, **When** both admins verify Ravi's recipe, **Then** only Dana sees Verified · Kestrel L2.
2. **Given** a previously verified document, **When** its contents change, trust is withdrawn or its deadline passes before Apply, **Then** application fails without side effects.

### Edge Cases

- With no data sources or fewer log lines than requested, include the available evidence and explain empty results.
- A failed lookup, timeout, redirect limit, unavailable health check or missing certificate leaves a per-target explanation. Unavailable fields display as unavailable. Other checks continue.
- Reject invalid destinations, excess endpoints and unauthorized collectors before starting collection. A failed archive shows a reason and cannot be shared.
- Simultaneous share requests cannot exceed the cap. Invalid, expired, revoked and deleted links reveal no bundle details, including through saved file addresses.
- Concurrent overrides of one logger use the latest active change. Ending it reveals the remaining active level or the original setting. A restarted server discards temporary changes.
- If scheduled work loses authorization or sharing becomes unavailable, show the affected action as failed. Preserve any completed archive within its original permissions.

## Requirements *(mandatory)*

### Functional Requirements

#### Access and collection

- **FR-001**: With Support Center and organization bundles enabled, organization admins MUST be able to create, list, inspect, download, share and delete their current organization's bundles. Every operation MUST enforce scope and permission, including direct requests and scheduled actions.
- **FR-002**: Server admin → Support MUST list all bundles and allow instance creation under existing server administrator policy, restricted to server admins by default. Existing bundles MUST retain download addresses and become instance scope with organization ID zero. Existing collector-only submissions MUST remain valid. New submissions MAY include connectivity options and MUST report scope and organization ID.
- **FR-003**: Preserve fixed bundle reader and writer roles. Readers MUST have list, preview and download access. Writers MUST retain creation and deletion and gain sharing. Creation authorizes recipe verification, application and stopping in that scope. A separate publisher writer role MUST authorize trust management. Grant all three to Grafana admins and, with organization access enabled, organization admins within their organization. Editors and Viewers receive none by default. Enterprise team reader grants MUST remain possible.
- **FR-004**: Lists MUST show newest first, state, creator, selected collectors, size, expiry and share status. Collection MUST continue after leaving the page and report pending, complete or failed. Only complete bundles may be downloaded.
- **FR-005**: The organization picker MUST offer only organization collectors. The instance picker MUST offer both scopes. Mandatory evidence MUST accompany every selection, including recipes. Preserve existing collector output subject to disclosure rules.

| Collectors | Scope | Selection |
|---|---|---|
| Basic information, server log excerpt | Instance | Mandatory in both scopes |
| Settings, database, usage statistics | Instance | Default |
| Users, LDAP, all OAuth collectors | Instance | Optional |
| Plugins, folder statistics, connectivity | Organization | Default |

#### Evidence and review

- **FR-006**: Connectivity MUST run normal health checks from Grafana for all in-scope data sources by default or a selected subset. Record every outgoing exchange in a separate HTTP archive (HAR) per source at `connectivity/<datasource-uid>.har`.
- **FR-007**: Accept up to 10 additional HTTP or HTTPS addresses by default, configurable per instance. Grafana MUST retrieve each with GET using its usual proxy settings, at most ten redirects and a 15-second total timeout per address. Apply instance destination restrictions at every hop, including recipe targets. Record exchanges in `connectivity/endpoints.har`.
- **FR-008**: Each exchange MUST preserve the sent method, full address, request and response headers, request content needed for replay, status, timing, certificate chain and first 64 KB of response content where available, subject to FR-011. Both viewers MUST offer Copy as cURL for each exchange and identify values requiring replacement.
- **FR-009**: `connectivity/summary.json` MUST report each target's pass or failure, status, name lookup result, resolved address, latency and certificate expiry. Use the health check verdict for sources and final successful 2xx response for additional addresses.
- **FR-010**: Every bundle MUST snapshot the building server's latest 2,000 log lines by default at current levels, configurable by the operator. Identify that server in `basic.json`. Organization excerpts MUST exclude unrelated tenant activity and unsafe unattributed entries.
- **FR-011**: Before archiving any file, mask setting values whose names contain password, secret, token or key, ignoring case, with `*********`. Exclude usable credentials, cookies, private keys and share tokens from all evidence, logs and copied commands. Omit content that cannot be safely disclosed.
- **FR-012**: Authorized readers and active link holders MUST see the same file list, text logs and JSON, summary table and HAR request list with details. Display captured bodies as inert text. Configured public keys MUST produce encrypted download-only archives with no viewer or share access.

#### Sharing

- **FR-013**: When sharing is enabled, authorized users MUST be able to create up to three active, optionally labeled links per completed unencrypted bundle. Reveal each unpredictable link once at creation. Possession grants signed-out read and download access only to that bundle. Stored records MUST not permit recovery of the original link.
- **FR-014**: Each row MUST show link label, creation, expiry, successful archive download count and last download time. Revocation MUST block subsequent access immediately across servers. Deletion MUST invalidate every associated link.
- **FR-015**: Links MUST expire 168 hours after creation by default, configurable by the operator. Downloads MUST leave expiry unchanged. Retain bundles for 72 hours from creation or until the last active link ends, whichever is later, unless explicitly deleted.

#### Recipes and publishers

- **FR-016**: Recipes on both Support pages MUST accept pasted or uploaded signed JSON. Verify the publisher's signature over the complete canonical recipe and require an unexpired deadline at preview and application. Show Verified · followed by the trusted name and explain each step. Require explicit Apply. Reject malformed, unknown, unauthorized or unsupported steps as a whole before any action.
- **FR-017**: Trust Grafana Labs Support as the sole built-in publisher. Server admins MUST be able to configure additional instance keys. Under Administration → Support → Trusted publishers, authorized users MUST list, add by name and public key, and remove local publishers only. Match keys by the first 16 hexadecimal characters of their SHA-256 public key fingerprint. Reject conflicting identities and prevent local impersonation of global publishers.
- **FR-018**: A log_level step MUST temporarily change a named Grafana logger across running replicas for 1 to 1,440 whole minutes without configuration edits or restart. Show per-step countdowns and Stop now. Restore prior levels on expiry, stop or restart.
- **FR-019**: Endpoint and collector steps MUST augment the scheduled bundle under the same scope, limits and defaults for mandatory evidence as manual collection. A bundle step MUST execute once after its specified nonnegative delay in minutes, using the applying user's original scope, listed collectors and additions. If sharing is requested, create the link upon completion and reveal it once on the authorized run card. Show progress, failure and resulting bundle.
- **FR-020**: Any replica MUST serve the same authorized bundle, link, publisher and run information. Single-node SQLite and high-availability deployments MUST require no additional external service.

#### Rollout and accountability

- **FR-021**: Preserve the existing support bundle master switch and legacy workflow when Support Center is off. Default organization access and sharing to enabled within the feature. Disabling sharing MUST block creation and public access. Target `supportCenter` off in 13.4 nightly, on for 13.5 preview including all Cloud stacks on 2027-02-23, and removed at 13.6 general availability on 2027-04-20.
- **FR-022**: Operators MUST be able to measure creation counts and duration by scope, collector selections, links created, shared downloads and recipe applications by built-in, instance or organization publisher. Record one informational event per creation, download, share, deletion and recipe application with applicable bundle identifier, organization, actor and link label. Identify signed-out recipients as anonymous.

### Key Entities

- **Bundle** — Evidence archive with unique identity, scope, organization, creator, collection choices, state, size, creation and expiry times and optional originating recipe.
- **Connectivity result** — One source or address, its verdict, measurements and ordered exchanges within a bundle.
- **Share link** — A grant for one bundle with creator, optional label, validity period, revocation and download history.
- **Publisher** — A trusted name and public key with fingerprint and trust scope.
- **Recipe and run** — A signed, titled instruction set with identifier, publisher and deadline. Each approval records actor, scope, start time, steps, countdowns, state and resulting bundle.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In at least 19 of 20 preview trials with five responsive sources and two additional addresses responding within two seconds each, an organization admin gets a downloadable default bundle in under one minute from submission without server admin help.
- **SC-002**: In at least 9 of 10 representative incidents, support can identify the environment, review recent relevant log evidence and determine connectivity from the first bundle without another request.
- **SC-003**: In 10 signed-out handoff trials with archives over 25 MB, all recipients can inspect and download the intended evidence. No access succeeds after revocation, expiry or deletion.
- **SC-004**: In single-server and multi-server trials, every four-hour logging exercise produces one scheduled bundle without restart. Every expiry, early stop and restart test restores the expected logging level.
- **SC-005**: In a pilot with ten organization admins, at least nine complete the handoff unaided and correctly explain who can open the link and when access ends.
- **SC-006**: In the first 90 days after general availability, median request-to-receipt time for participating support cases falls from 2.6 days to under one day.

## Assumptions

- The seven-day promise in the goals and FR-17 takes precedence over the conflicting download extension in PRD §6.4. Revoking the last link after normal retention makes the bundle immediately eligible for cleanup.
- Mandatory instance evidence is limited to information safe for the recipient's scope. Redaction takes precedence over byte-for-byte replay. Support supplies its own authorized credentials when needed. Approved internal destinations remain usable under operator network policy.
- Instance collection covers all organizations permitted by the instance role, distinguishing sources with duplicate identifiers by organization. Legacy unscoped server submissions keep instance scope. Organization trust never authorizes instance recipes. Organization-approved logging affects the whole server as specified, so preview discloses that impact.
- Stop now ends logging only. Scheduled collection remains visible and proceeds subject to authorization. Recipe expiry limits new approvals. A recipe may have one bundle step, required for endpoint or collector additions. Adding endpoints includes connectivity. Link display occurs on first authorized retrieval after creation.
- Use text-only previews, 2,000 lines also on Cloud and the existing `.tar.gz` format. Defer ZIP and profiling beyond GA. Remote sessions, impersonation, portal uploads, continuous log shipping and changes to existing collector subject matter are excluded.
- Delivery depends on existing Grafana permissions, health checks, network settings, logging, archive encryption and publisher key provision. Pilot thresholds and the one-day target are proposed acceptance measures derived from the PRD baseline.
