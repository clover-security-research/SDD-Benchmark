# Feature Specification — Inbound Webhook Triggers

**Feature Branch** — Current detached checkout  
**Created** — 2026-12-08  
**Status** — Draft  
**Input** — Approved Inbound Webhook Triggers PRD v1.3

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Start a build from a provider event (P1)

A job owner creates a webhook and configures its URL and secret in their provider so matching events start the job.

**Why this priority** — A single authenticated entry point replaces separate trigger setups.

**Independent test** — Create a hook on a Freestyle or Pipeline job and send a matching event using each preset's authentication contract.

1. **Given** an enabled hook and an authorized owner, **when** a sender submits a valid matching delivery, **then** Jenkins returns its delivery ID promptly and schedules the job as the owner.
2. **Given** a known hook, **when** the sender presents invalid authentication, **then** Jenkins returns 403, records a rejected attempt and schedules nothing.
3. **Given** an existing hook, **when** another configurator edits its filters, **then** the original owner still governs execution until an explicit ownership transfer.
4. **Given** retry requests with the same authenticated delivery ID, **when** they arrive together or after a restart within retention, **then** each eligible job is scheduled at most once.

### User Story 2 — Route an event to the right builds (P1)

A release owner filters events and refs, maps payload values to job parameters and starts several service jobs from one delivery.

**Why this priority** — One event can drive a monorepo build while each job receives its own declared inputs.

**Independent test** — Configure two target jobs with different parameter declarations and deliver matching and nonmatching events.

1. **Given** a nonmatching event or ref, **when** a valid delivery arrives, **then** the history explains the failed filter and no jobs start.
2. **Given** a matching event with both a mapped value and a query override, **when** the owner may build both jobs, **then** each receives only the values for parameters it declares, using the override where applicable.
3. **Given** an additional job that the hook owner cannot build, **when** a matching delivery arrives, **then** the eligible jobs can start and the inaccessible target is skipped.

### User Story 3 — Diagnose and rerun a delivery (P1)

A developer checks the job's delivery history and, with build permission, reruns a previously authenticated delivery after fixing the job.

**Why this priority** — Job teams can resolve delivery problems without controller logs or provider administration.

**Independent test** — Inspect a filtered delivery as a reader and replay an authenticated delivery using an account with build access.

1. **Given** job read access, **when** a developer opens a delivery in the UI or API, **then** they see the filter or scheduling outcome, redacted request details, and mapped parameters.
2. **Given** a retained, authenticated delivery, **when** an authorized developer redelivers it, **then** it is evaluated against current hook settings and has a new ID linked to the original.
3. **Given** a rejected original or a caller lacking build permission on the primary job, **when** replay is requested, **then** Jenkins refuses it across the UI, CLI and API.

### User Story 4 — Receive an aggregate result (P2)

An internal portal provides a destination for a request and receives a result after the delivery's builds finish.

**Why this priority** — Callers can track one request across multiple jobs.

**Independent test** — Configure an allowed callback destination and complete two builds at different times.

1. **Given** two builds started for one delivery, **when** the last finishes, **then** Jenkins posts one aggregate result, including both build results, to the resolved allowed destination.
2. **Given** a callback server that temporarily returns 503, **when** Jenkins posts the aggregate result, **then** Jenkins retries with back-off and records the final response and latency.

### User Story 5 — Adopt and administer hooks (P2)

A release lead converts a legacy remote trigger, manages hooks through automation and uses controller settings to tune operation.

**Why this priority** — Existing jobs can migrate incrementally and new hooks fit existing administration workflows.

**Independent test** — Convert a legacy job, verify both entry points, round-trip configuration and inspect hook metadata using a job reader.

1. **Given** a legacy token, **when** a configurator selects **Convert to webhook**, **then** the job gets a Generic hook owned by that configurator using the legacy secret, and the legacy endpoint still works.
2. **Given** an administrator adjusts webhook settings, **when** new deliveries arrive, **then** the controller applies the configured worker, history and callback limits.
3. **Given** a hook created through the CLI, **when** a reader lists it through the CLI or REST API, **then** hook metadata is visible and the secret is withheld.

### Edge Cases

- Requests with unknown IDs, bad credentials, malformed payloads, bodies over 5 MB or a full intake queue produce the responses in FR-008 and FR-011 and schedule no work.
- A duplicate cannot overwrite the original attempt or suppress the first authenticated delivery by reusing the ID in an unauthenticated request.
- Removal of the hook, owner or target job, permission revocation, unschedulable jobs and cancelled queued builds are shown in delivery history. Only builds actually started appear in the callback.
- Missing paths, absent refs, duplicate target names, repeated query values and callbacks with unsafe destinations follow the rules below.

## Requirements *(mandatory)*

### Functional Requirements

PRD IDs FR-1 through FR-23 correspond to FR-001 through FR-023 below.

- **FR-001** — Every Jenkins Job type, including Freestyle and Pipeline, MUST offer a Webhooks link to Item/Read users. Each job supports up to 20 hooks.
- **FR-002** — Each hook MUST have a name, random UUID and URL, GitHub, GitLab, Bitbucket Cloud or Generic preset, secret, event selection, optional ref glob, mapping rows, additional jobs, optional callback URL and enabled switch.
- **FR-003** — A matching delivery MUST attempt the primary job and each unique additional full job name once. Only target-defined, valid parameters reach each job. History records scheduled, skipped and unschedulable targets with reasons visible within the viewer's job permissions.
- **FR-004** — Item/Configure MUST govern creation, editing, deletion, enabling, ownership transfer and secret changes. Show the creator as initial owner and preserve that owner on ordinary edits. **Take ownership** assigns the current user. Resolve and authorize each target and run each build as the recorded owner, with the access the owner would have through Build Now. Missing or disabled owners fail closed. Recheck current access before build execution.
- **FR-005** — Generate a secret on creation and show it once with a copy action. GitLab permits an owner-supplied secret. Regeneration immediately replaces the credential for new requests. Store secrets protected at rest and omit them from hook pages after issuance, list responses and audit entries.
- **FR-006** — Accept POST at /webhook/<hook-id>/ using JSON or GitHub's form-encoded payload field. Validate GitHub X-Hub-Signature-256, Bitbucket Cloud X-Hub-Signature and Generic X-Jenkins-Signature as sha256-prefixed HMAC-SHA256 of the raw body. GitLab uses X-Gitlab-Token. The endpoint requires proof of the hook secret and supports callers without a Jenkins login.
- **FR-007** — Extract the event from X-GitHub-Event, X-Gitlab-Event or X-Event-Key for the respective forge. Generic uses the JSON event field with a default of trigger.
- **FR-008** — Return 202 with a JSON delivery ID after durable acceptance and before background filtering and scheduling. Allow up to 10,000 pending deliveries and return retryable 503 when intake is full. Preserve accepted work through restart without rescheduling a target already scheduled for that delivery.
- **FR-009** — Accept URL query parameters as overrides of mapped values and consider only declared build parameters and the reserved callback field. Apply ordinary job parameter validation and defaults.
- **FR-010** — Use X-GitHub-Delivery, X-Gitlab-Event-UUID, X-Request-UUID or X-Jenkins-Delivery for the matching preset. Generate an ID if absent.
- **FR-011** — Return 404 for an unknown hook, 403 for invalid credentials on a known hook, 413 for an authenticated body over 5 MB, and 400 for a malformed authenticated payload within that limit. Record invalid credentials as rejected using minimal request metadata. A valid delivery to a disabled hook returns 202 and is recorded as disabled.
- **FR-012** — Provide multi-select preset events, including GitHub push, pull_request, release and workflow_dispatch, GitLab Push Hook, Merge Request Hook and Tag Push Hook, and Bitbucket Cloud repository push and pull request events. Generic accepts free-text event names.
- **FR-013** — Match an optional glob against the provider ref, using $.ref for Generic and GitHub, $.object_attributes.target_branch for GitLab merge requests, $.ref for GitLab push and tag events, and $.push.changes[0].new.name for Bitbucket pushes. Use the source branch for Bitbucket pull requests.
- **FR-014** — Support name-to-JSONPath mappings using root, property, quoted-property and numeric array-index selectors. Presets suggest BRANCH, GIT_SHA and SENDER defaults where the payload provides the data. Truncate each mapped value to 4 KB.
- **FR-015** — Reserve callback_url for callback selection. Generic maps $.callback_url by default. Never pass the reserved field as a build parameter.
- **FR-016** — Deduplicate authenticated IDs per hook across pending and retained finalized deliveries. Record each repeat as duplicate and start no builds. Claim IDs atomically for concurrent requests. Keep the original deduplication record for the configured retention window, including when duplicates are logged.
- **FR-017** — After all builds started for a delivery complete and any other scheduled targets are cancelled or otherwise resolved, send one logical JSON result via POST if at least one build started. Include hook, delivery, builds with job, number, result and URL, and an aggregate result.
- **FR-018** — Resolve the callback from the query override, mapped field or hook default in that order. Accept only destinations approved by the controller administrator and validate each redirect destination against the same policy. Apply outbound restrictions when resolving and connecting through the controller's configured network path.
- **FR-019** — Use Jenkins proxy settings for callback requests, follow approved redirects, apply a 10-second default timeout, and retry up to three times after the initial attempt with back-off for 5xx or connection failures.
- **FR-020** — Show callback outcome, status code if available, latency and up to 4 KB of the final response body after redaction. Show a reason when a callback destination is blocked or all attempts fail.
- **FR-021** — Readers can view the most recent 500 attempts per hook by default. Show time, source IP, event, delivery ID, outcome, build references within the viewer's read permissions and callback outcome. Supported outcomes include received, triggered, filtered, duplicate, disabled and rejected. Preserve history through restart.
- **FR-022** — Show request headers, query and body alongside mapped parameters in expanded delivery details and REST. Preserve diagnostic formatting where feasible and mask credentials and sensitive fields across both surfaces. Restrict stored replay data to webhook processing and exclude it from reader exports.
- **FR-023** — Offer Redeliver for retained authenticated originals to users with Item/Read and Item/Build on the primary job. Require the replay requester and hook owner to have current build access on each target. Use current filters, settings and mappings, skip repeat secret verification and assign a unique ID of the form <original>-r<n> linked to the original. A disabled hook cannot start builds via replay.
- **FR-024** — Provide list-webhooks <job>, create-webhook <job> --preset … --name …, delete-webhook <job> <hook-id> and redeliver-webhook <job> <delivery-id> under the same authorization as their UI equivalents. Creation prints the secret once. When a delivery ID is ambiguous within a job, require hook qualification.
- **FR-025** — Provide job/<name>/webhooks/api/json for hook lists and job/<name>/webhooks/<hook-id>/deliveries/api/json?depth=1 for expanded delivery details with the same visibility as the UI. Apply replay authorization to API replay. Round-trip hook settings through config.xml, update-job, Job DSL and Configuration-as-Code with protected secret representation.
- **FR-026** — Show webhook name, delivery ID and source IP as the build's start cause. Pipeline Graph View displays webhook attribution.
- **FR-027** — Enable the feature by default. The jenkins.webhooks.enabled=false system property disables the inbound endpoint, hides feature UI and disables webhook operations. Overall/Administer controls background workers (default four), retention count per hook (default 500), callback timeout (default 10 seconds) and allowed callback destinations.
- **FR-028** — Show **Convert to webhook** on jobs with legacy remote-trigger tokens. Conversion creates a Generic hook owned by the converting user with the old token as its secret, within the normal hook limit. Preserve legacy behavior through at least the 2028 LTS and link to Webhooks from remote-trigger docs and help.
- **FR-029** — Expose delivery counts per minute by outcome, acceptance latency, pending queue depth, delivery-to-build-start time and callback success rate. Show creation, edited field names, secret rotation and ownership transfer events with actor and time to job readers.
- **FR-030** — Meet acceptance latency in SC-001 without extending build scheduling's queue-lock hold time for webhook processing. Add no new core runtime library or plugin dependencies.

### Key Entities *(include if feature involves data)*

- **Hook** — Job-owned trigger with public ID, preset, protected secret, execution owner, selection and mapping settings, target jobs, callback default, enabled state and creation/edit attribution.
- **Delivery attempt** — Receipt tied to a hook, with sender ID, received time, source IP, request data, event, parameters, outcome, target results and optional original delivery link. Multiple attempts may share an external delivery ID.
- **Build reference** — Target job, build number, URL and terminal result associated with a delivery.
- **Callback outcome** — Resolved destination, final status, latency, response excerpt and outcome for the delivery's logical notification.
- **Hook audit event** — Configuration action, actor, time and changed field names.
- **Controller settings** — Feature availability and administrative limits for background intake, delivery history and outbound callbacks.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At 50 valid deliveries per second on one controller, the 99th percentile time to acknowledge accepted requests is at most 200 ms.
- **SC-002** — Repeating a retained delivery concurrently or after restart results in at most one scheduling action per eligible job. An authorized explicit replay creates a separate delivery.
- **SC-003** — In review, at least four out of five representative developers can identify why a delivery was filtered or skipped from history without administrator help.
- **SC-004** — For a delivery that starts at least one build and has a reachable approved callback, the receiver gets an aggregate result after the final build completes with a result entry for each started build.
- **SC-005** — Median push-to-build-start time is under five seconds for design partners.
- **SC-006** — Reduce triggers/webhook support tickets by 50% within six months of the target LTS, compared with the preceding six-month period.
- **SC-007** — Within a year of the target LTS, 40% of jobs previously using the legacy feature have converted to webhook triggers.

## Assumptions

- G3 governs replay and fan-out. Item/Read confers diagnostic access. Replay also requires build access for the requesting developer and hook owner as specified above. A valid external request uses the hook owner's current permissions.
- Credential masking takes precedence over exact request display. Mask authentication and signature headers, cookies, tokens, secrets and configured sensitive fields in request details, mapped values and callback excerpts. Restrict callback destinations by default to administrator-approved destinations, including explicitly approved private portal endpoints.
- Body signatures cover the body, so senders using query overrides rely on HTTPS and trusted request routing for the URL's integrity. Repeated query keys use the last value. Missing paths leave the parameter unset and missing refs fail configured ref filters. Empty event selection allows all events. Serialize structured mapped values as compact JSON and truncate without splitting a UTF-8 character.
- Retention sets the retry protection horizon for completed deliveries. Pending deliveries retain their claims until resolved. Replays use their own IDs even when the original has several recorded retry attempts. Authenticate before disabled-state handling and give duplicate classification precedence on repeat authenticated IDs.
- Aggregate result uses the worst actual build result in Jenkins result order. No callback is sent when no build starts, including filtered, rejected, duplicate and disabled attempts. A receiver may see repeated POSTs for the same logical notification after a retry.
- Include a Generic curl example using a placeholder secret. Defer sample sending, a dedicated Bitbucket Data Center preset and NDJSON export. Document Bitbucket Data Center under Generic where compatible.
- Scope excludes folder-wide hooks, per-hook rate limits, SCM polling or branch discovery changes, forge-specific status publishing and callbacks for builds started outside webhook deliveries.
- Pipeline Graph View attribution depends on coordination with the Pipeline UX team. Release targets are the February 2027 weekly and June 2027 LTS baseline from the PRD.
