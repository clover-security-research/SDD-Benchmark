# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Inbound Webhook Triggers PRD v1.3

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build once for a matching push (Priority: P1)

A payments job owner selects GitHub, subscribes to pushes and pull requests, and copies the hook URL and secret into the repository settings.

**Why this priority**: Authenticating the sender and starting the right build once are prerequisites for using a hook to release software.

**Independent Test**: Deliver a signed push twice to a Freestyle or Pipeline job and inspect its build history.

**Acceptance Scenarios**:

1. **Given** an enabled hook for main, **when** a matching signed push arrives, **then** the sender receives a delivery ID and one build identifies the hook, delivery and sender address.
2. **Given** two simultaneous copies with the same delivery ID, **when** both arrive, **then** one starts work and the other appears as a duplicate.
3. **Given** a valid delivery for a different ref, **when** it arrives, **then** the history identifies the observed ref and unmatched pattern and no build starts.

### User Story 2 - Dispatch a parameterized build across services (Priority: P1)

A monorepo team maps the pushed ref and commit to BRANCH and GIT_SHA. A teammate adds another service while the hook creator is away. An alerting team uses the same signed body with different ENV values in its route URLs.

**Why this priority**: Fan-out and route parameters replace manual dispatch jobs while preserving each job's build permissions.

**Independent Test**: Configure two targets with different parameter definitions and send a matching delivery with a query override.

**Acceptance Scenarios**:

1. **Given** an owner authorized on both jobs, **when** a teammate edits the hook and a delivery arrives, **then** each job runs once as the original owner with only its declared parameters and the query value wins.
2. **Given** a target on which the owner has lost Build permission, **when** a delivery arrives, **then** that target is skipped, eligible jobs proceed and the history explains the omission without disclosing inaccessible job details.

### User Story 3 - Diagnose and retry a delivery (Priority: P2)

A developer checks what Jenkins received and retries an authenticated delivery after fixing the Jenkinsfile.

**Why this priority**: Delivery evidence and a controlled retry let the team resolve incidents without administrator logging or another push.

**Independent Test**: Open a failed build's delivery, compare the event and parameters with the sender's record, and redeliver it.

**Acceptance Scenarios**:

1. **Given** a reader of the job, **when** they expand a row, **then** they can compare the request and mapped parameters and follow links to builds they can read.
2. **Given** an authorized retry, **when** the developer selects Redeliver, **then** a linked new delivery evaluates the original inputs against current settings and the original record remains available.
3. **Given** a rejected request, **when** a developer views its row, **then** Jenkins explains the rejection and prevents replay.

### User Story 4 - Return a deploy request's result (Priority: P2)

A portal includes its request-specific callback URL in a Generic delivery and receives the results of all builds it started.

**Why this priority**: The portal can close the correct deployment request without polling Jenkins.

**Independent Test**: Start two builds with one delivery and have the portal return a temporary server error on its first callback attempt.

**Acceptance Scenarios**:

1. **Given** one finished build and one running build, **when** the portal checks for a result, **then** none has been sent. When both finish, one logical report identifies both and their aggregate result.
2. **Given** a temporary callback failure, **when** a retry succeeds, **then** the delivery shows the final response and neither job runs again.

### User Story 5 - Convert an existing remote trigger (Priority: P3)

A job owner converts a legacy trigger and moves senders to the new URL on their own schedule.

**Why this priority**: Compatibility allows gradual adoption by teams already using tokens.

**Independent Test**: Convert a token-enabled job, authenticate a Generic request with the existing token and exercise the existing remote trigger.

**Acceptance Scenario**: **Given** a job with a remote token, **when** its configurer chooses Convert to webhook, **then** both entry points work, the converting user owns the hook and its creation appears in history.

### Edge Cases

- An unknown ID returns 404. Missing or incorrect credentials on a known hook return 403 and create a rejected record, including when the hook is disabled. A correctly authenticated disabled hook returns 202 and records disabled.
- Reject a non-POST request with 405, an oversized body with 413 and malformed supported input with 400. At the 10,000 pending-delivery limit, return 503 so the sender can retry without losing acknowledged work.
- An unmatched event or missing ref required by a filter records filtered. An absent mapping value leaves the parameter available for its job default or query override.
- A rejected attempt cannot reserve a sender's ID. Concurrent deliveries and controller restarts must preserve duplicate protection within retained history. Independent requests without sender IDs receive separate generated IDs.
- A deleted owner, disabled job or unavailable target cannot cause fallback to a more privileged identity. Record the scheduling reason even if no job starts. A delivery that starts zero builds sends no completion callback.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Every job type, including Freestyle and Pipeline, must expose Webhooks to Item/Read users. Each job supports up to 20 hooks. Reject a twenty-first without altering existing hooks.
- **FR-002** Item/Configure holders may create, edit, enable, disable, delete, rotate the secret and take ownership. Each hook has a name, random UUID and URL, provider preset, secret, selected events, optional ref glob, parameter mappings, additional jobs by full name, optional callback URL and enabled switch. Display the owner at the top of the hook page. Editing preserves ownership. Take ownership records the acting user as owner.
- **FR-003** Generate a secret on creation and rotation, present it once with a copy action and invalidate the previous value on rotation. GitLab also accepts a configurer-supplied token. Protect persisted secrets using Jenkins' existing secret handling.
- **FR-004** Accept POST at `/webhook/<hook-id>/` without a Jenkins session or crumb. Accept JSON up to 5 MB and GitHub's form-encoded JSON in the payload field. For signatures verify the exact request body before decoding. Use the following sender contracts.

| Preset | Proof of secret | Event | Delivery ID | Ref |
| --- | --- | --- | --- | --- |
| GitHub | X-Hub-Signature-256 | X-GitHub-Event | X-GitHub-Delivery | $.ref |
| GitLab | X-Gitlab-Token containing the secret | X-Gitlab-Event | X-Gitlab-Event-UUID | $.object_attributes.target_branch for merge requests, $.ref for pushes and tags |
| Bitbucket Cloud | X-Hub-Signature | X-Event-Key | X-Request-UUID | $.push.changes[0].new.name |
| Generic | X-Jenkins-Signature | $.event, default trigger | X-Jenkins-Delivery | $.ref |

- **FR-005** All three signature headers carry `sha256=<hex HMAC-SHA256>` keyed by the hook secret. Generate an ID when omitted. Once accepted, return 202 with `{"delivery":"<delivery id>"}` before filtering, scheduling or callbacks. Preserve accepted work across restart.
- **FR-006** Offer preset event multi-selects including GitHub push, pull_request, release and workflow_dispatch, GitLab Push Hook, Merge Request Hook and Tag Push Hook, and Bitbucket Cloud events such as repo:push. Generic accepts event names as free text. Both event selection and any configured ref glob must match.
- **FR-007** Offer editable parameter-name and JSONPath pairs with provider defaults for BRANCH, GIT_SHA and SENDER. Support root ($), named fields (.name), array indices ([n]) and quoted keys (['name']). Limit each mapped value to 4 KB. Overlay URL query parameters on body mappings before passing each job the parameters it defines. Reserve callback_url for callback selection and default it to $.callback_url for Generic.
- **FR-008** Start the hook job and each distinct additional target once, subject to the owner's current Build Now permissions on each. Queue and execute as that owner, including access to credentials and downstream build steps. Record skipped targets. Show “Started by webhook <name> (delivery <id>) from <source IP>” in build history and the Pipeline Graph View started-by line.
- **FR-009** Recognize repeat sender IDs per hook across both pending and retained processed deliveries. Record each duplicate attempt separately and start nothing for it.
- **FR-010** After all started builds reach a terminal result, POST one JSON report containing hook, delivery, builds and result. Each build entry contains job, number, result and URL. Choose the callback URL from the query first, then the mapping, then hook configuration. With no destination, omit the callback.
- **FR-011** Use Jenkins proxy settings, follow redirects, default to a 10-second timeout and retry connection errors or 5xx responses up to three times after the first attempt with increasing delays. Record status if available, latency, and the first 4 KB of the final response body or connection failure reason.
- **FR-012** Deliveries shows the last 500 attempts per hook by default, surviving restart. List time, source IP, event, ID, outcome, linked builds and callback outcome. Distinguish triggered, filtered, duplicate, disabled and rejected, and explain scheduling failures. Expansion shows request headers, original query and body beside effective parameters, subject to the credential protection below.
- **FR-013** Redeliver through UI, CLI or API creates a new ID of the form <original>-r<n> referencing the original. Reuse stored inputs and their prior successful authentication. Reapply current filters, mappings, enabled state and target permissions. Readers can access the action. Enforce the initiating user's Build permission as well as the owner's on each job started manually.
- **FR-014** Provide list-webhooks <job>, create-webhook <job> --preset … --name … (one-time secret), delete-webhook <job> <hook-id> and redeliver-webhook <job> <delivery-id>. Hook listings at job/<name>/webhooks/api/json exclude secrets. Delivery detail at job/<name>/webhooks/<hook-id>/deliveries/api/json?depth=1 matches the UI. Apply the same permissions across interfaces.
- **FR-015** Persist hooks in job config.xml and preserve authorized configurations through update-job, config.xml POST, Job DSL and Configuration-as-Code round trips. Apply the same ownership and secret controls to configuration imports as to interactive changes.
- **FR-016** Show Item/Read users a hook audit history for creation, edits (changed field names), rotation and ownership transfer, with actor and time. Expose deliveries per minute by outcome, acceptance latency, pending depth, delivery-to-build-start time and callback success rate.
- **FR-017** Ship enabled in core. Setting jenkins.webhooks.enabled=false hides Webhooks and disables receipt. Under Manage Jenkins → System → Webhooks, Overall/Administer may change worker count (default 4), history per hook (500) and callback timeout (10 seconds). Background work must add no queue-lock hold time beyond normal build scheduling.
- **FR-018** Show Convert to webhook on jobs using the legacy remote trigger. Create a Generic hook with its token as secret and converter as owner. Preserve the old trigger through at least the 2028 LTS. Point remote-trigger documentation and job configuration help to Webhooks.

### Key Entities *(include if feature involves data)*

- **Hook** belongs to one job. Its UUID identifies it independently of its name. It retains creation and last-edit identities and timestamps in addition to configuration and owner.
- **Delivery attempt** belongs to one hook and records the request, source, receive time, provider or generated ID, authentication outcome, processing outcome, parameters, target decisions and optional original delivery reference.
- **Started build** links a delivery to a job, build number, URL and terminal result. One delivery may have several builds and one aggregate callback outcome.
- **Callback outcome** associates the delivery with its chosen destination, final status, latency and bounded response excerpt.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At 50 deliveries per second on one controller, 99% of accepted senders receive their acknowledgement within 200 ms.
- **SC-002** Design partners measure a median of under five seconds from push to build start.
- **SC-003** In concurrent and post-restart retry trials within retained history, every eligible job starts exactly once per authenticated sender ID.
- **SC-004** In partner acceptance trials, a job reader can identify the reason for a filtered push and locate the resulting builds for a matching push without administrator logging.
- **SC-005** Monthly triggers/webhook ticket volume falls at least 50% six months after LTS relative to the pre-LTS monthly baseline. Within one year of LTS, at least 40% of jobs using legacy remote triggers at baseline have converted.

## Assumptions

- The PRD's Build Now boundary governs permission conflicts. Possession of a hook secret delegates only the configured owner's current build authority. Manual retries require the developer's own build rights on each target. A configurer may edit another owner's hook, but adding a target requires the editor's build authority there too. Transfer can select only oneself.
- One-time secret disclosure takes precedence over literal credential display in expanded requests. Mask authentication headers, cookies and credential values in diagnostic views, exports through the API and callback excerpts. Preserve other request details for comparison. Only successfully authenticated inputs qualify for redelivery.
- Query overrides are sender-controlled, including when two routes share a signed body. Callback destinations and redirect hops must satisfy controller outbound access policy, including explicitly permitted internal portals. The worst terminal Jenkins result across started builds is the aggregate result. A scheduling failure with no builds is recorded as a distinct failed outcome.
- Defaults use UTF-8 byte limits (4,096 bytes per excerpt or value, preserving whole characters) and a 5 MiB request limit. History limits count attempts. Duplicate protection ends when all authenticated records of that ID leave history and processing has finished.
- Include a Generic curl example using a placeholder secret. Defer the Send sample delivery button and NDJSON export. Document Bitbucket Data Center under Generic and defer a dedicated preset beyond the first release.
- Scope covers job-level inbound triggers. SCM polling, Multibranch and Organization Folder discovery, folder hooks, per-hook rate limits, forge-specific status and outbound notifications for unrelated builds remain separate.
- Delivery requires no new core runtime library or plugin dependency. Coordinate cause display with the Pipeline UX team. Release targets are the 23 February 2027 weekly and June 2027 LTS, following the 16 February code freeze.
