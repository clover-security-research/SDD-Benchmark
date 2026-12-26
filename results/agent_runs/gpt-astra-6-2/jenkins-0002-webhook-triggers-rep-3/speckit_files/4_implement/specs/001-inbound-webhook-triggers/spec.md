# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: Detached checkout

**Created**: 2026-12-25

**Status**: Draft

**Input**: Approved Inbound Webhook Triggers PRD v1.3

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build the revision a provider delivered (Priority: P1)

A payments job owner selects GitHub push and pull-request events, maps the branch and revision, and copies the hook URL and secret into the repository settings.

**Why this priority**: A single authenticated event must reliably start the intended build before teams can replace existing triggers.

**Independent Test**: Deliver a matching push twice and inspect the build parameters and delivery history.

**Acceptance Scenarios**:

1. **Given** a matching push, **when** the provider sends it, **then** the sender receives a delivery ID and one build receives the specified revision.
2. **Given** two simultaneous copies with the same provider ID, **when** both arrive, **then** only one can schedule work and the other appears as duplicate.
3. **Given** two alert routes with distinct ENV query values, **when** each sends the same signed body with a distinct ID, **then** each build uses its route's environment.

### User Story 2 - Maintain a team's multi-job hook (Priority: P1)

A release lead configures one monorepo delivery to build the dispatch job and three service jobs. A teammate maintains the hook during the lead's absence.

**Why this priority**: Fan-out replaces a seed job and must respect each service's build permissions.

**Independent Test**: Edit a hook as a teammate, deliver one event and inspect the identity and parameters for each target.

**Acceptance Scenarios**:

1. **Given** four permitted jobs, **when** a matching delivery arrives, **then** each starts once with only the mapped parameters it defines.
2. **Given** a teammate edits a filter, **when** the next event matches, **then** builds retain the original owner's identity. After explicit ownership transfer, subsequent builds use the new owner.

### User Story 3 - Diagnose and repeat a delivery (Priority: P2)

A developer inspects a missed push and, after a Jenkinsfile fix, repeats a previously authenticated delivery.

**Why this priority**: Delivery evidence lets developers resolve incidents without controller logs or provider administrators.

**Independent Test**: Inspect a filtered push and replay a previously triggered push after fixing the job.

**Acceptance Scenarios**:

1. **Given** a main-only filter, **when** a feature branch arrives, **then** a reader sees the received ref, expected pattern and filtered outcome.
2. **Given** an authorized developer, **when** they redeliver after a fix, **then** a new record links to the original and reports the new build. The original retains its outcome.

### User Story 4 - Receive a deploy request's result (Priority: P2)

A portal supplies a different result address for each request and tracks the builds as one deployment.

**Why this priority**: The portal needs completion of the entire deployment before showing a final result.

**Independent Test**: Send a request that starts two jobs and capture the notification after the slower job finishes.

**Acceptance Scenarios**:

1. **Given** one successful and one failed build, **when** both finish, **then** the request's callback receives both results and an overall failure.
2. **Given** a portal that returns a server error then succeeds, **when** Jenkins retries, **then** the delivery shows the final response and latency.

### Edge Cases

- A failed credential check takes precedence over disabled status. A rejected attempt neither reserves the provider ID nor qualifies for redelivery.
- Unknown hooks return 404. Authenticated malformed payloads return 400, bodies over 5 MB return 413, and a full 10,000-delivery backlog returns retryable 503 before acceptance.
- Missing refs fail an active ref filter. Missing mapping paths omit that value. Repeated target names, including the primary job, schedule each job at most once.
- Missing or unauthorized secondary jobs are skipped with a reason visible subject to job visibility. Loss of primary build authority or owner identity prevents the entire dispatch. A zero-build delivery sends no callback.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | Every Job type, including Freestyle and Pipeline, exposes Webhooks to Item/Read. Enforce 20 hooks per job across all configuration interfaces. |
| FR-002 | Each hook has a name, random UUID and stable URL, provider preset, protected secret, events, optional ref glob, parameter mappings, additional job full names, optional callback and enabled switch. |
| FR-003 | Start the primary job and each permitted additional job once. Apply only parameters defined by that target, using its ordinary parameter validation and defaults. |
| FR-004 | Item/Configure permits creation, editing any team hook, enabling, disabling, deletion, secret regeneration and Take ownership. Display the creator as initial owner. Edits retain ownership. Check current Build Now authority for each target and run queued builds as the owner. Restrict changes and replays as described in Assumptions. |
| FR-005 | Generate a secret and display it once with a copy action. Rotation immediately invalidates the old value. GitLab owners may supply a token. Protect stored secrets and omit them from listings and subsequent hook views. |
| FR-006 | Accept POST /webhook/<hook-id>/ without a Jenkins login or crumb. Accept JSON and GitHub form-encoded payload=. Authenticate according to the table below, using original body bytes before form decoding. |
| FR-007 | Extract the event using the preset table. Generic defaults to trigger when event is absent. |
| FR-008 | After authentication and durable acceptance, return 202 with JSON containing the delivery ID under delivery. Filtering, build scheduling and callbacks proceed asynchronously. |
| FR-009 | Query parameters override same-name body mappings. Apply the same target parameter validation to either source. |
| FR-010 | Use the preset's provider ID when present, otherwise generate a fresh ID. Scope retry detection to the hook. |
| FR-011 | Record authenticated deliveries to a disabled hook as disabled and return 202. Unknown hook IDs return 404. Known hooks with absent or incorrect credentials return 403 and record rejected. Neither condition schedules work. |
| FR-012 | Offer provider-specific event multi-selects (including GitHub push, pull_request, release and workflow_dispatch, and GitLab Push Hook, Merge Request Hook and Tag Push Hook). Generic accepts user-defined event names. Record a reason when an event or ref is filtered. |
| FR-013 | Match an optional glob against the preset ref in the table. Omission of the glob allows every ref. |
| FR-014 | Map parameter names from paths supporting root ($), named fields (.name or ['name']) and array indices ([n]). Offer BRANCH, GIT_SHA and SENDER preset mappings. Limit each extracted value to 4 KB. |
| FR-015 | Reserve callback_url as a delivery setting. Generic defaults this mapping to $.callback_url. |
| FR-016 | Retain a separate duplicate record for each retry. An already accepted ID within the retained history, including one still processing or recovered after restart, cannot schedule another set of builds. |
| FR-017 | After all started builds terminate, send one logical JSON POST with hook, delivery, builds and result. Each build supplies job, number, result and url. Use the worst Jenkins result across the builds. |
| FR-018 | Select callback_url from query first, then mapped payload, then hook configuration. If all are absent, omit notification. Apply destination policy at every hop. |
| FR-019 | Use Jenkins proxy settings, follow permitted redirects, and time out after 10 seconds by default. Retry connection errors and 5xx responses up to three times after the initial attempt with increasing delays. Other final responses end the attempt sequence. |
| FR-020 | Store and display callback status code (or connection error), latency and the first 4 KB of response body, subject to the disclosure rules below. |
| FR-021 | Deliveries lists the newest 500 attempts per hook by default, surviving restart. Show receive time, source IP, event, provider or generated ID, outcome, visible build links and callback outcome. Distinguish triggered, filtered, duplicate, disabled and rejected. Explain scheduling failures and partial fan-out. |
| FR-022 | With Item/Read, expand a delivery to compare received headers, query and body with effective parameters. Preserve original ordering and representation where available and visibly mark protected values. Apply identical disclosure rules in UI and REST. |
| FR-023 | Redeliver from UI, CLI or API creates a new linked attempt named <original>-r<n>, re-evaluating current filters, mappings, permissions and enabled state without requiring the sender's secret again. Restrict replay to originally authenticated attempts. |
| FR-024 | Support list-webhooks <job>, create-webhook <job> --preset … --name … (one-time secret output), delete-webhook <job> <hook-id> and redeliver-webhook <job> <delivery-id>. Expose job/<name>/webhooks/api/json and job/<name>/webhooks/<hook-id>/deliveries/api/json?depth=1 under the same permissions as their UI views. Preserve hook configuration through config.xml, update-job, Job DSL and Configuration-as-Code round trips. |
| FR-025 | Item/Read can view creation, edits (changed field names), rotation and ownership changes with actor and time. Attribute each build to the hook name, delivery ID and source IP, including the Pipeline Graph View started-by line. |
| FR-026 | Report delivery rate per minute by outcome, acceptance latency, backlog depth, time to build start and callback success rate. Background work may hold the Jenkins queue lock only for ordinary build scheduling. |
| FR-027 | Ship enabled in core without new runtime library or plugin dependencies. jenkins.webhooks.enabled=false hides the feature and disables receipt. Overall/Administer controls worker count (default 4), per-hook history limit (500) and callback timeout (10 seconds) under Manage Jenkins → System → Webhooks. |
| FR-028 | For remote-token jobs, offer Convert to webhook to a configurer. It creates a Generic hook owned by the converter using the existing token as its secret. Keep the old trigger functional through at least the 2028 LTS. Update configuration help and remote-trigger documentation with migration and signed-request instructions. |

**Preset delivery contract**

| Preset | Authentication header | Event source | Delivery ID header | Ref source |
| --- | --- | --- | --- | --- |
| GitHub | X-Hub-Signature-256 | X-GitHub-Event | X-GitHub-Delivery | $.ref |
| GitLab | X-Gitlab-Token | X-Gitlab-Event | X-Gitlab-Event-UUID | $.object_attributes.target_branch for merge requests, $.ref for pushes and tags |
| Bitbucket Cloud | X-Hub-Signature | X-Event-Key | X-Request-UUID | $.push.changes[0].new.name |
| Generic | X-Jenkins-Signature | $.event | X-Jenkins-Delivery | $.ref |

GitLab sends the configured secret as its token. The other three send sha256= followed by the hexadecimal HMAC-SHA256 of the raw request body keyed with the secret.

### Key Entities

- **Hook** belongs to one job. Its configuration includes the fields in FR-002, owner, creator, creation time, last editor and last edit time.
- **Delivery attempt** belongs to one hook. It records incoming request evidence, event, receipt time, identity, filtering decision, effective parameters, build references, callback outcome and optional original attempt.
- **Build reference** connects an attempt to a target job, build number, URL and terminal result. A single attempt can have multiple references.
- **Hook audit entry** records the lifecycle action, actor, timestamp and changed fields.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At 50 deliveries per second per controller, senders receive acceptance within 200 ms at the 99th percentile even while builds await execution.
- **SC-002** Design partners see median push-to-build-start time below five seconds.
- **SC-003** Six months after LTS, webhook support ticket volume is at least 50% below the comparable pre-release period.
- **SC-004** Within one year of availability, 40% of jobs using the legacy remote trigger at baseline have converted.
- **SC-005** In partner acceptance testing, a developer identifies the reason for a filtered push from delivery history without administrator assistance. Concurrent retry and restart tests produce exactly one build per eligible target for the accepted ID.

## Assumptions

- G2/G3 and one-time secret disclosure govern conflicts with literal raw-history and reader-replay language. Readers see credential-redacted request and callback evidence. Secret tokens, signatures, authorization headers, cookies and designated sensitive parameters must never be returned in delivery detail. Treat recorded content as inert text.
- A hook secret delegates the owner's configured build scope. Editors may maintain teammates' hooks but may only authorize targets they themselves can build. Redelivery requires Item/Read plus the invoking user's current build authority on affected targets as well as the owner's. A reader lacking build authority can diagnose a delivery. Apply the same rules to configuration imports and CLI operations.
- Query overrides are separate from signed body contents. Owners approve eligible job parameter names and callback destinations when configuring a hook. Restrict dynamic callback URLs and redirects to approved HTTP(S) destinations and paths, including explicitly configured internal portals. Prevent a recipient from receiving results for jobs outside its authorized scope.
- Deduplication lasts for the retained history. Without a stable sender ID, separate provider requests are independent. Redelivery deliberately creates a fresh ID. An ambiguous CLI ID across hooks requires selection of a hook-qualified attempt.
- Use failed for a scheduling failure with zero builds, and triggered with per-target reasons for partial fan-out. A missing path leaves the target's normal default in effect. Size limits use 1,024 bytes per KB and preserve complete text characters when truncating.
- Include a copyable Generic curl example using a secret placeholder. Defer Send sample delivery, native Bitbucket Data Center support and NDJSON export. Document Generic for compatible Data Center senders.
- Scope covers builds initiated by job hooks. SCM polling, multibranch discovery, folder-wide hooks, per-hook rate limits, forge-specific status and unrelated outbound notifications remain separate work. Pipeline Graph View attribution depends on coordination with the Pipeline UX team.
- Release targets are the 23 February 2027 weekly after 16 February code freeze, followed by the June 2027 LTS baseline.
