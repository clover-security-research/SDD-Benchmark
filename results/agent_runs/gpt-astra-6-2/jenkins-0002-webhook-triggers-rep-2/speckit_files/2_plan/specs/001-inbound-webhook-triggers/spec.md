# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved PRD v1.3, Inbound Webhook Triggers. Give teams one way to receive external events, start authorized builds and trace each result.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build the commit that was pushed (Priority: P1)

A payments job owner chooses GitHub, selects push and pull request events, and copies the hook URL and secret into the repository settings. The pipeline needs the branch and commit from the push.

**Why this priority**: Correct, authenticated builds are the first condition for replacing remote tokens.

**Independent test**: Configure one job with BRANCH and GIT_SHA parameters and send a main-branch push twice with the same delivery ID.

1. **Given** a matching, authenticated push, **when** Jenkins acknowledges it, **then** the sender receives a delivery ID and the job subsequently builds the supplied branch and commit as the hook owner.
2. **Given** a concurrent retry, **when** both requests finish processing, **then** history shows the original and the duplicate and links to just one build.
3. **Given** a different ref or event, **when** authentication succeeds, **then** history explains the filter decision and no build starts.

### User Story 2 - Route one event to several jobs (Priority: P1)

Halden dispatches monorepo changes to several services. Tamarind routes the same alert body to different environments using per-route query parameters.

**Why this priority**: The target jobs and effective parameter values determine what gets deployed.

**Independent test**: Configure billing, ledger and reports as additional targets and send an alert with ENV in the body and query.

1. **Given** an authorized owner and matching alert, **when** it arrives, **then** each distinct target, including the dispatch job, starts once with its declared parameters and the query's ENV value.
2. **Given** a teammate edits the list, **when** another alert arrives, **then** ownership stays with the creator and no target outside the authorized scope builds.

### User Story 3 - Explain and replay a delivery (Priority: P2)

A developer compares the job's delivery record with the provider log, fixes a Jenkinsfile and requests another run.

**Why this priority**: Teams can investigate missing builds without waiting for an administrator to enable logging.

**Independent test**: Inspect a filtered event and replay an authenticated delivery after correcting the job.

1. **Given** a branch mismatch, **when** a reader expands the row, **then** they can compare the received ref with the configured pattern and inspect the effective inputs.
2. **Given** a developer with build access, **when** they redeliver an authenticated attempt, **then** Jenkins applies current filters and mappings and records a new attempt linked to the original.

### User Story 4 - Return a deploy request's result (Priority: P2)

Orbis supplies a request-specific callback so its portal can show the result even when several builds finish at different times.

**Why this priority**: The caller needs a single answer for the whole request.

**Independent test**: Submit two targets and a portal callback, finish one build successfully and fail the other.

1. **Given** one build is still running, **when** the first finishes, **then** the portal receives no final result yet.
2. **Given** both are complete, **when** the portal first answers 503 and then accepts the retry, **then** it receives the same aggregate failure and both build links, and Jenkins records the callback outcome.

### User Story 5 - Migrate and maintain a team's hooks (Priority: P3)

A job owner converts a legacy token, manages the hook alongside teammates and exports job configuration for reuse.

**Why this priority**: Existing installations need a gradual migration and a way to audit who controls a hook.

**Independent test**: Convert a legacy job, list its hooks, round-trip its configuration and transfer ownership.

1. **Given** a converted job, **when** either the existing remote trigger or the new Generic hook is used with its respective authentication method, **then** both can still start authorized builds.
2. **Given** a teammate takes ownership, **when** a reader opens the hook page, **then** the new owner and ownership event are visible and subsequent runs use the new owner's permissions.

### Edge Cases

- A 21st hook is refused without altering the first 20. A missing delivery ID gets a fresh ID per request.
- Authentication precedes disabled and duplicate decisions. A rejected attempt cannot reserve an ID against a later valid request or qualify for replay.
- Malformed payloads return 400, bodies over 5 MB return 413 and an exhausted dispatch capacity returns a retryable 503 before acceptance.
- A missing ref fails a configured ref filter. A missing mapped field leaves that parameter at its job default. Unavailable or unauthorized targets start nothing and history explains the omission within the viewer's access.
- History and pending accepted work survive restart. Retries overlapping processing or restart must not reschedule a target already scheduled for that delivery.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Observable requirement |
| --- | --- |
| FR-1 | Every job type, including Freestyle and Pipeline, exposes Webhooks to Item/Read. Each job supports up to 20 hooks. |
| FR-2 | Item/Configure can create, edit, disable, enable and delete hooks. Each hook has a name, random UUID in its URL, preset, secret, selected events, optional ref glob, mappings, additional targets, optional callback and enabled state. |
| FR-3 | Resolve additional jobs by full name, including folder paths. Start each eligible job once with only the parameters it defines. |
| FR-4 | Display the creator as owner until a configurer chooses Take ownership. Teammates can edit all routing settings. Scheduling and execution use the owner's current identity and Build Now permissions for each target. An unavailable identity cannot start work. |
| FR-5 | Generate and show a copyable secret once on creation or regeneration. Rotation immediately invalidates the previous value. GitLab also accepts a configurer-supplied token. |
| FR-6 | Accept POST at /webhook/<hook-id>/ with JSON, plus GitHub form-encoded payload=. Authenticate the original request bytes before decoding using the preset contract below. |
| FR-7 | Extract event and ref according to the preset table. Generic defaults to trigger for a missing event. |
| FR-8 | Return 202 with JSON containing the delivery ID under delivery once accepted for background processing. Queue delays and build completion do not delay acknowledgement. |
| FR-9 | Apply query parameter values after body mappings so they win on name collisions. Both sources remain subject to each target's parameter definitions. |
| FR-10 | Use the preset delivery ID header when present and generate an ID otherwise. Scope duplicate detection to the hook. |
| FR-11 | Return 404 for unknown hooks and 403 for failed authentication on known hooks, recording rejected. Authenticated requests to disabled hooks receive 202 and outcome disabled. Neither outcome starts work. |
| FR-12 | Offer event multi-selection for forge presets and free-text event names for Generic. Include GitHub push, pull_request, release and workflow_dispatch, and GitLab Push Hook, Merge Request Hook and Tag Push Hook. |
| FR-13 | Apply the optional ref glob and selected event filters together. Record the event or ref responsible for a mismatch. |
| FR-14 | Allow parameter-name/JSONPath rows with preset defaults for BRANCH, GIT_SHA and SENDER. Support root $, named fields, numeric indexes and bracket-quoted field names. Limit each mapped value to 4 KB. |
| FR-15 | Reserve callback_url for callback selection. Generic maps it from $.callback_url by default. |
| FR-16 | A repeated authenticated ID in retained history, including an in-flight original, records duplicate without starting additional work. |
| FR-17 | After all started builds finish, send one logical JSON POST containing hook, delivery, builds and aggregate result. Each build includes job, number, result and url. |
| FR-18 | Select the callback in descending priority from callback_url in the query, its mapped value and the hook setting. Without a destination or any started builds, omit the callback. |
| FR-19 | Use controller proxy settings, follow permitted redirects and apply a 10-second default timeout. Retry up to three times with increasing delays on connection errors or 5xx responses. |
| FR-20 | Record callback status, latency and the first 4 KB of response body for inspection. Record a connection error when there is no response. |
| FR-21 | Item/Read can list the latest 500 attempts per hook by default, newest first, with time, source IP, event, ID, outcome, accessible build links and callback outcome. Distinguish triggered, filtered, duplicate, disabled and rejected. |
| FR-22 | Expanded history and the delivery API show headers, original query, body and mapped parameters side by side with credential values masked. Preserve order and original representation wherever masking is unnecessary. |
| FR-23 | Offer Redeliver on authenticated records to authorized readers. Apply current settings to the stored input without requiring the old secret. Allocate a fresh ID of the form original-rN, reference the original and retain both records. |
| FR-24 | Provide list-webhooks <job>, create-webhook <job> --preset … --name … (one-time secret output), delete-webhook <job> <hook-id> and redeliver-webhook <job> <delivery-id>. UI, CLI and API enforce equivalent access rules. |
| FR-25 | job/<name>/webhooks/api/json lists hooks without secrets. job/<name>/webhooks/<hook-id>/deliveries/api/json?depth=1 provides expanded history. Support hook configuration round-trips via job config.xml, update-job, configuration POST, Job DSL and Configuration-as-Code while preserving identity and protecting stored secrets. |
| FR-26 | Readers can see who created, edited, rotated or took ownership of a hook and when. Edits identify changed fields. Build causes show hook name, delivery ID and source IP, including in Pipeline Graph View's started-by line. |
| FR-27 | Overall/Administer controls dispatcher workers (default 4), history size (500 per hook) and callback timeout (10 seconds) in Manage Jenkins → System → Webhooks. Ship enabled in core. Setting jenkins.webhooks.enabled=false hides the feature and stops webhook intake. |
| FR-28 | A Convert to webhook banner creates a Generic hook with the legacy token and the converting user as owner. Keep legacy triggering operational until at least the 2028 LTS. Remote-trigger documentation and job configuration help direct users to Webhooks. |
| FR-29 | Operators can measure deliveries/minute by outcome, acknowledgement latency, pending delivery count, time to build start and callback success rate. Support 10,000 pending deliveries. Webhook processing must hold the build queue lock only as long as ordinary scheduling does. |

**Preset contracts**. Signature headers below carry sha256= followed by the HMAC-SHA256 digest of the raw body using the hook secret.

| Preset | Authentication header | Event source | Delivery ID header | Ref path |
| --- | --- | --- | --- | --- |
| GitHub | X-Hub-Signature-256 | X-GitHub-Event | X-GitHub-Delivery | $.ref |
| GitLab | X-Gitlab-Token (secret value) | X-Gitlab-Event | X-Gitlab-Event-UUID | $.object_attributes.target_branch for merge requests, $.ref for pushes and tags |
| Bitbucket Cloud | X-Hub-Signature | X-Event-Key | X-Request-UUID | $.push.changes[0].new.name |
| Generic | X-Jenkins-Signature | $.event | X-Jenkins-Delivery | $.ref |

### Key Entities

- **Hook** belongs to one job and holds the settings in FR-2, owner, creator, last editor and timestamps. Its audit history attributes changes to people.
- **Delivery attempt** belongs to one hook. It records the sender's delivery ID, receipt time and source, request details, effective parameters, decision and reason, builds, callback and optional replay origin. Multiple attempts can share a provider ID.
- **Triggered build** associates a delivery with one target job, build number, URL and final Jenkins result.
- **Callback outcome** associates the chosen destination, timing, status or connection error, and bounded response excerpt with the delivery.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-1** At 50 deliveries per second on one controller, 99% of accepted requests receive acknowledgement within 200 ms.
- **SC-2** Design partners measure a median of less than five seconds from push to build start.
- **SC-3** Six months after LTS, webhook support ticket volume is at least 50% below the pre-release rate, comparing equal-length periods.
- **SC-4** Within one year of release, at least 40% of jobs using the legacy remote trigger at release have converted.
- **SC-5** In partner acceptance testing, a job reader identifies the reason for a filtered push from the delivery page without administrator assistance. In concurrent retry and restart tests, each eligible target builds exactly once per retained authenticated delivery ID.

## Assumptions

- G3 governs delegated actions. A sender's secret delegates only the configured scope. A configurer adding targets must have Build Now access to those targets. Replay requires Item/Build on each target it starts as well as the owner's current permission. Read-only users can diagnose deliveries. This resolves the conflict between G3 and the PRD's reader-only replay rule.
- One-time secret disclosure takes precedence over verbatim diagnostics. Mask authentication headers, cookies and known secret values in all reader-visible details, including callback excerpts. Escape displayed external text. Readers see build details only for jobs they may read.
- Dynamic callback URLs and redirects use controller-approved destinations. A portal on an internal network can be explicitly approved. Query values are outside the signed body, so destination checks apply even after successful delivery authentication.
- Duplicate protection covers the configured retention window and pending work. A deliberately replayed attempt uses its own ID. For mixed results report the worst Jenkins result. If every target is ineligible, record filtered with a reason for each visible target.
- For mapping limits use 4,096 UTF-8 bytes without splitting a character. Use 5 MiB for the incoming body limit. Compare ticket rates with the corresponding pre-release six-month period and measure conversion at first weekly release plus one year.
- Include a copyable Generic curl example with a secret placeholder. Defer the sample-delivery button and NDJSON export. Document Bitbucket Data Center via Generic for this release and defer a dedicated preset.
- Scope covers job hooks in Jenkins core without new runtime libraries or plugin dependencies. Pipeline Graph View rendering depends on coordination with its UX team. SCM polling, Multibranch discovery, folder hooks, per-hook rate limits, forge-specific status and outbound notifications for unrelated builds remain outside this release.
- Release targets are code freeze on 16 February 2027, first weekly on 23 February 2027 and the June 2027 LTS baseline.
