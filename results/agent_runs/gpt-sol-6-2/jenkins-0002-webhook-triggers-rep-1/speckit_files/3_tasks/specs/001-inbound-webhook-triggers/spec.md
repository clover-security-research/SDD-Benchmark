# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: `detached HEAD`  
**Created**: 2026-12-08  
**Status**: Draft  
**Input**: Approved Inbound Webhook Triggers PRD v1.3

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start builds from a provider event (Priority: P1)

A job owner configures one webhook URL and secret in GitHub, GitLab, Bitbucket Cloud, or an internal sender. Matching deliveries start the job.

**Why this priority**: Teams need a common entry point for external build triggers.

**Independent Test**: Set up one job for each preset and submit a matching event, an unmatched event, an invalid credential, and a provider retry.

**Acceptance Scenarios**:

1. **Given** an enabled hook with a matching event and ref, **When** the provider sends a valid delivery, **Then** Jenkins returns a delivery ID promptly and starts the job as the hook owner.
2. **Given** a delivery with a ref outside the configured glob, **When** it arrives with valid credentials, **Then** history explains the mismatch and no build starts.
3. **Given** repeated concurrent submissions of the same provider ID, **When** Jenkins accepts them, **Then** only one submission can schedule builds and subsequent attempts appear as duplicates.
4. **Given** a known hook and a missing or invalid credential, **When** the sender submits a delivery, **Then** Jenkins returns HTTP 403, records rejection, and starts nothing.

### User Story 2 - Dispatch a parameterized build across jobs (Priority: P1)

A job owner maps branch and commit fields to build parameters and dispatches one delivery to the pipelines that need them.

**Why this priority**: Monorepo and deploy workflows need one event to drive multiple jobs with consistent inputs.

**Independent Test**: Configure a primary job and two targets with different parameter definitions. Submit a matching delivery with a query override.

**Acceptance Scenarios**:

1. **Given** the body maps a branch and commit and the URL supplies an environment override, **When** the delivery runs, **Then** each authorized job receives only its defined parameters and the query value takes precedence.
2. **Given** the owner loses build access to one target, **When** the next delivery runs, **Then** that target is skipped with a reason and eligible targets still build.
3. **Given** a teammate edits filters and mappings, **When** the next delivery runs, **Then** the existing owner remains the build identity until an authorized user takes ownership.

### User Story 3 - Diagnose and redeliver from the job (Priority: P2)

A developer uses delivery history to diagnose a missing or failed build and explicitly starts a fresh attempt after addressing the problem.

**Why this priority**: Developers can resolve webhook problems without controller log access or a synthetic commit.

**Independent Test**: Submit a filtered event and an event that starts a failing build. Restart Jenkins, inspect both records, then redeliver the latter as an authorized developer.

**Acceptance Scenarios**:

1. **Given** job read access, **When** a developer views the delivery history after restart, **Then** they can inspect the filter reason, sanitized request detail, mapped parameters, and build links for records that are still retained.
2. **Given** a previously authenticated delivery and a developer authorized to build every affected job, **When** the developer selects Redeliver, **Then** Jenkins creates a distinct linked record and reapplies the current configuration.
3. **Given** a read-only user or a rejected original, **When** redelivery is requested through any supported interface, **Then** Jenkins denies the request and starts nothing.

### User Story 4 - Receive the result of a deployment request (Priority: P2)

An internal portal supplies an approved callback destination for each deploy request and receives the combined result when all associated builds finish.

**Why this priority**: The sender can close out its own request without polling each job.

**Independent Test**: Send a delivery with two authorized targets and an approved callback destination that returns a server error on the first attempt.

**Acceptance Scenarios**:

1. **Given** two builds from one delivery, **When** the first completes, **Then** Jenkins waits for the second and sends one combined result notification subject to retry.
2. **Given** a transient callback failure, **When** Jenkins retries and receives a success response, **Then** delivery history shows the final status, latency, and permitted response excerpt.
3. **Given** an unapproved destination or redirect, **When** Jenkins evaluates the callback, **Then** it records the block and does not contact that destination.

### User Story 5 - Manage and migrate hooks (Priority: P3)

A job owner manages hooks in Jenkins or its automation interfaces and can convert an existing remote-build job. An administrator sets controller-wide limits.

**Why this priority**: Teams need to adopt webhooks across jobs while preserving legacy integrations during rollout.

**Independent Test**: Convert a legacy job, list hooks in the UI and CLI, round-trip the job configuration, and use an administrator account to adjust retention.

**Acceptance Scenarios**:

1. **Given** a job with a legacy remote-build token, **When** a configurer converts it, **Then** a Generic hook is created and owned by the converter, and the legacy trigger still works.
2. **Given** a job with 20 hooks, **When** a configurer attempts to add another via any configuration interface, **Then** Jenkins rejects the addition and preserves the existing hooks.
3. **Given** an administrator and a regular job configurer, **When** each tries to change controller-wide settings, **Then** only the administrator succeeds.

### Edge Cases

- Unknown hooks return HTTP 404. Disabled hooks return HTTP 202 for authenticated submissions, record `disabled`, and start no builds. Failed authentication takes precedence over disabled status.
- Bodies over 5 MB return HTTP 413. Malformed authenticated JSON and unsupported body formats return HTTP 400 and HTTP 415 respectively. At the 10,000 pending-delivery limit, new work returns HTTP 503 and remains eligible for retry.
- A missing provider ID receives a Jenkins-generated ID. Duplicate protection is per hook across pending and retained authenticated records. Rejected attempts cannot claim an ID and duplicate records cannot replace the original.
- A configured ref filter fails if the ref is missing. Unknown fields leave the corresponding job defaults in effect. Explicit values that fail normal parameter validation prevent that target from scheduling and appear in history.
- If the owner is unavailable or no longer has permission to build the primary job, all scheduling fails closed. Disabled, missing, or unauthorized secondary targets are skipped. A delivery with no scheduled builds sends no callback.
- A queued build cancelled before execution counts as a terminal aborted outcome for callback completion. A delivery accepted before restart remains eligible for processing without scheduling the same target twice.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every Jenkins job type, including Freestyle and Pipeline, MUST expose a Webhooks link to users with Item/Read. Each job MUST support up to 20 named hooks with random unique IDs, provider presets, secrets, event selections, optional ref globs, mappings, additional jobs, optional callback destinations, and enabled switches. Jobs that cannot currently build MUST show why scheduling was skipped.
- **FR-002**: Item/Configure MUST govern creating, editing, deleting, enabling, disabling, taking ownership, and regenerating secrets. The creator MUST become the displayed owner. Editing MUST preserve ownership. Taking ownership MUST assign it to the acting user.
- **FR-003**: Jenkins MUST generate a secret and disclose it once on creation or regeneration. Configurers MAY supply their own GitLab token. Regeneration MUST invalidate the previous secret for subsequent requests. Ordinary pages, listings, history, and logs MUST exclude reusable credentials. Authorized job configuration round-trips MUST preserve the secret in protected form.
- **FR-004**: Jenkins MUST accept POST deliveries at `/webhook/<hook-id>/` with a JSON body or, for GitHub, a form-encoded `payload` field. GitHub, Bitbucket Cloud, and Generic MUST authenticate the original body with the preset's HMAC-SHA256 signature convention. GitLab MUST authenticate its token header. Jenkins MUST authenticate before accepting any scheduling work.
- **FR-005**: Jenkins MUST acknowledge accepted deliveries with HTTP 202 and a JSON `delivery` ID before scheduling. It MUST use the preset's provider ID when present and generate one otherwise. Concurrent duplicates MUST be recorded and schedule no work within the deduplication window. Dispositions MUST include received, triggered, filtered, duplicate, disabled, rejected, and skipped when no target can be scheduled. Input errors and capacity limits MUST follow the edge-case outcomes.
- **FR-006**: Owners MUST be able to select multiple preset events or enter Generic event names. Jenkins MUST match the event and optional ref glob using the preset-specific sources below. Generic uses `trigger` when the event field is absent.

| Preset | Credential header | Event source | Delivery ID header | Ref field |
| --- | --- | --- | --- | --- |
| GitHub | `X-Hub-Signature-256` | `X-GitHub-Event` | `X-GitHub-Delivery` | `$.ref` |
| GitLab | `X-Gitlab-Token` | `X-Gitlab-Event` | `X-Gitlab-Event-UUID` | `$.object_attributes.target_branch` |
| Bitbucket Cloud | `X-Hub-Signature` | `X-Event-Key` | `X-Request-UUID` | `$.push.changes[0].new.name` |
| Generic | `X-Jenkins-Signature` | `$.event` | `X-Jenkins-Delivery` | `$.ref` |

- **FR-007**: Each mapping MUST select a payload field using JSONPath root, named properties, array indexes, or quoted property names. Presets MUST offer applicable defaults for `BRANCH`, `GIT_SHA`, and `SENDER`. Jenkins MUST truncate each mapped value to 4 KB and apply integrity-protected query values over mapped values. Requests with unsigned or tampered overrides MUST be rejected before scheduling. Each job MUST receive only parameters it declares and accepts.
- **FR-008**: Jenkins MUST resolve extra targets by full job name, schedule each eligible target at most once per delivery, and use the hook owner's current access and build identity throughout. Each target MUST require Item/Read and Item/Build for the owner. Builds MUST show the hook name, delivery ID, and source IP in their cause, including in Pipeline Graph View.
- **FR-009**: For deliveries with scheduled builds and an approved callback, Jenkins MUST POST a JSON result containing `hook`, `delivery`, `builds` (job, number, result, URL), and aggregate `result` once all builds reach a terminal outcome. Callback precedence MUST be query value, mapped `callback_url`, then hook setting. Generic MUST map `$.callback_url` by default. This reserved value MUST be consumed as callback configuration.
- **FR-010**: Callbacks MUST honor the Jenkins proxy, use administrator-approved HTTPS destinations, and follow only redirects whose destinations meet the same checks. Jenkins MUST apply a 10-second default timeout per attempt and retry up to three times after the first attempt on server errors, connection failures, or timeouts, with increasing delays. History MUST show the final outcome, status code when available, latency, and up to 4 KB of permitted response text.
- **FR-011**: Users with Item/Read MUST see the last 500 attempts per hook by default, including time, source IP, event, delivery ID, disposition and reason, accessible build links, and callback outcome. History MUST survive restarts. Expanded details MUST show sanitized headers, query, body, and parameter values. Jenkins MUST redact authentication headers and configured sensitive fields before display, expose only summary metadata for rejected requests, suppress callback response excerpts unless approved for disclosure, and omit details for targets the viewer cannot read.
- **FR-012**: The Redeliver action MUST require Item/Read on the source and current Item/Read and Item/Build on all configured targets for the acting user, including the primary job. Only previously authenticated original requests qualify. Jenkins MUST create a new unique delivery linked to the original, use the stored authenticated input and current configuration, and enforce the owner's current access. The same rules MUST apply across UI, CLI and API.
- **FR-013**: Jenkins MUST support `list-webhooks <job>`, `create-webhook <job> --preset … --name …`, `delete-webhook <job> <hook-id>`, and `redeliver-webhook <job> <delivery-id>`. CLI creation MUST display the secret once. Jenkins MUST provide a secret-free JSON hook listing at `job/<name>/webhooks/api/json` and a delivery listing with expanded details at `job/<name>/webhooks/<hook-id>/deliveries/api/json?depth=1`, with equivalent UI permissions and redaction. Hook configuration MUST round-trip through job configuration XML, CLI updates, Job DSL, and Configuration-as-Code.
- **FR-014**: Jenkins MUST ship webhooks enabled by default, with `jenkins.webhooks.enabled=false` disabling the entry points and hiding the UI. Users with Overall/Administer MUST be able to set processing concurrency (default 4), per-hook history retention (default 500), and callback timeout (default 10 seconds) in Manage Jenkins → System → Webhooks.
- **FR-015**: Jobs using remote build tokens MUST offer a **Convert to webhook** banner that creates a Generic hook using the old token and assigning ownership to the converter. Legacy triggers MUST remain available through at least the 2028 LTS. Remote-trigger documentation and job configuration help MUST link to webhooks.
- **FR-016**: Job readers MUST see audit entries for creation, edits with changed field names, secret regeneration, and ownership transfer. Controller metrics MUST expose deliveries per minute by outcome, acceptance latency, pending-delivery depth, time to build start, and callback success rate.
- **FR-017**: Background processing MUST keep build-queue lock hold times within the normal scheduling operation. All core capabilities MUST ship without new runtime library or plugin dependencies.
- **FR-018**: The Generic hook page MUST include a ready-made example with a placeholder secret that a configurer can adapt to send a signed request.

### Key Entities

- **Hook** — Job association, ID, name, preset, protected secret, owner, filter, mappings, target jobs, callback destination, enabled state, and change history with actors and timestamps.
- **Delivery attempt** — Hook, provider or generated ID, unique attempt identity, receive time, source, request, event, disposition, applied parameters, target outcomes, callback outcome, and original reference for a manual redelivery.
- **Build outcome** — Target job, build number and URL when assigned, and terminal result. Multiple builds can belong to a single delivery.
- **Callback outcome** — Approved destination, final attempt status, latency, and permitted response excerpt.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At 50 valid deliveries per second per controller, the 99th-percentile acknowledgment time is at most 200 ms with available acceptance capacity.
- **SC-002**: Concurrent retries of the same authenticated ID schedule each eligible target at most once within the retention window, including when a restart interrupts processing.
- **SC-003**: In design-partner trials, median time from push to build start is under five seconds and at least 90% of participating developers can identify the cause of a filtered delivery from its job page without administrator assistance.
- **SC-004**: In end-to-end acceptance tests, every delivery with scheduled builds and an available approved callback destination produces one combined result after the last target reaches a terminal state, with any retries referring to the same delivery.
- **SC-005**: Webhook-trigger support tickets fall 50% within six months after LTS relative to the pre-release monthly baseline. Within one year of LTS, 40% of jobs using legacy remote triggering at baseline have converted.

## Assumptions

- The PRD's Build Now authorization goal takes precedence over read-only redelivery. Delivery details retain their diagnostic value through redaction. The original authenticated inputs needed for redelivery are protected from ordinary job readers.
- Administrator-approved callback destinations may include internal services. Approval covers scheme, host, port, and allowed path scope. Destination checks apply at connection time and on every redirect. Callback errors never change build results.
- The hook URL query is part of the trigger's security contract. Query overrides, including callback selection, require separate integrity protection bound to the delivery. Callers that cannot provide it use payload mappings or hook settings. Migration preserves the legacy trigger and requires senders to adopt the Generic authentication contract.
- The first authenticated attempt claims the provider ID while pending and for its retained lifetime. History is bounded by the administrator's per-hook retention setting. An identifier generated for a request without a provider ID cannot correlate independent provider retries.
- An empty event selection accepts all events. Ref globs are case-sensitive. Duplicate query values for a parameter use the last value. Blank callback overrides fall through to the next source. Overall callback result is the least successful terminal build result using Jenkins result ordering.
- The first release includes the Generic request example. The sample-delivery button, a dedicated Bitbucket Data Center preset, and NDJSON export are deferred. Bitbucket Data Center senders can use Generic if they meet its delivery contract.
- SCM polling, Multibranch and Organization Folder discovery, provider-specific status reporting, callbacks for non-webhook builds, folder-level hooks, and per-hook rate limits are outside this release. Pipeline Graph View cause rendering depends on the Pipeline UX team. Rollout targets the February 2027 weekly and June 2027 LTS baseline.
