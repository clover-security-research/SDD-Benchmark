# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: Detached checkout, feature directory `001-inbound-webhook-triggers`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved PRD v1.3 — Give each Jenkins job authenticated webhook URLs so teams can route events, diagnose missed builds and report results without installing provider plugins.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build once for a matching event (Priority: P1)

A release lead connects a repository to payments-api and wants each qualifying push to build the exact revision once.

**Why this priority**: Authentication and retry handling protect release jobs from unintended runs.

**Independent Test**: Create a GitHub hook for push and pull_request on main, then send matching, nonmatching, repeated and incorrectly signed requests.

**Acceptance Scenarios**:

1. **Given** a newly created hook, **When** the lead copies its URL and one-time secret and sends a signed main push, **Then** Jenkins acknowledges the delivery before build completion and starts one build with the pushed branch and commit.
2. **Given** a matching release, **When** copies with the same ID arrive concurrently and after restart within retention, **Then** only the first can schedule builds and each retry has its own duplicate record.
3. **Given** a regenerated secret, **When** the sender uses the old secret, **Then** Jenkins rejects the delivery and starts nothing.

### User Story 2 - Route one request to several jobs (Priority: P1)

A team maintains a monorepo hook together. An alerting service also needs to select environments by URL.

**Why this priority**: Sharing a hook must preserve each job's build permissions.

**Independent Test**: Configure a dispatcher and three service jobs with different parameter definitions, then change one target's permissions.

**Acceptance Scenarios**:

1. **Given** a teammate adds billing, ledger and reports, **When** a matching delivery arrives, **Then** the original owner remains visible and each authorized job runs once as that owner with only its declared parameters.
2. **Given** a mapped ENV of staging, **When** two distinct signed deliveries specify prod-eu and prod-us in their URLs, **Then** each build uses its requested environment.
3. **Given** the owner loses Build on ledger, **When** the next delivery arrives, **Then** ledger is skipped with a recorded reason and authorized jobs still run.

### User Story 3 - Diagnose and retry a delivery (Priority: P2)

A developer investigates a missed push and retries a failed build after fixing the Jenkinsfile.

**Why this priority**: Developers can resolve common support tickets without controller logs.

**Independent Test**: Inspect a filtered push and redeliver a previously authenticated push using accounts with different job permissions.

**Acceptance Scenarios**:

1. **Given** a feature branch filtered by a main-only rule, **When** a reader expands it, **Then** they see the actual ref, expected pattern, request details and mapping outcome.
2. **Given** a failed build, **When** an authorized developer selects Redeliver, **Then** current rules apply to a new linked attempt and the original remains unchanged.
3. **Given** a reader without Build, **When** they request redelivery, **Then** no build starts and Jenkins explains the permission requirement.

### User Story 4 - Receive a combined result (Priority: P2)

A deploy portal supplies a request-specific destination and needs one result covering all started jobs.

**Why this priority**: The portal can close requests without polling Jenkins.

**Independent Test**: Start two builds with different finish times and results, and have the portal temporarily return a server error.

**Acceptance Scenarios**:

1. **Given** one successful and one unfinished build, **When** the first completes, **Then** no callback is sent until the second finishes.
2. **Given** the second fails, **When** the portal returns 503 then succeeds, **Then** it receives the same failure summary on retry and history shows the final response.

### User Story 5 - Migrate and operate hooks (Priority: P3)

A maintainer converts a legacy job and manages hooks through automation while an administrator tunes controller settings.

**Why this priority**: Existing integrations need a gradual migration path.

**Independent Test**: Convert a token-enabled job, round-trip its configuration and compare command-line and browser history after restart.

**Acceptance Scenarios**:

1. **Given** a legacy token, **When** a configurator converts it, **Then** the new Generic hook accepts requests signed with that token and the existing remote trigger still works.
2. **Given** a reduced history limit, **When** deliveries exceed it and Jenkins restarts, **Then** each hook shows its newest records up to that limit across supported views.

### Edge Cases

- An invalid credential on a disabled hook still yields 403. A rejected attempt cannot reserve a legitimate sender's delivery ID.
- Two hooks may receive the same ID independently. An ambiguous redelivery selection must fail with guidance to select the hook and attempt.
- A missing ref fails an active ref filter. A missing mapping leaves the job default intact. Invalid required parameters prevent that target from starting.
- A removed owner or inaccessible primary job stops dispatch. A missing secondary job does not cancel other targets. Never substitute elevated privileges.
- If no build starts, record why and send no callback. A canceled queued build must not leave the remaining results waiting indefinitely.

## Requirements *(mandatory)*

### Functional Requirements

#### Hook management and authority

- **FR-01** Every job type, including Freestyle and Pipeline, MUST expose Webhooks to Item/Read users. Enforce at most 20 hooks per job including disabled hooks.
- **FR-02** Item/Configure MUST govern creation, editing, enabling, disabling, deletion, secret replacement and Take ownership across all interfaces. Show the owner at the top. Creation assigns the creator, edits preserve ownership and takeover assigns the acting user.
- **FR-03** Each hook MUST have a unique random UUID URL, name, preset, protected secret, event selection, optional ref glob, mappings, additional full job names, optional callback and enabled state. Generate a secret with one-time copy on creation or regeneration. Replacement invalidates the previous value immediately. GitLab also accepts a supplied token.
- **FR-04** Readers MUST see creation, edits with changed field names, regeneration and takeover with actor and time. Never disclose stored credentials in audit entries, listings or delivery views.
- **FR-05** Resolve and schedule the primary and distinct additional jobs using the current owner's identity. Require the same access and eligibility as Build Now on each target. Run builds as that owner, including credential and downstream access. Recheck authority before execution. Ordinary builds retain their existing identity rules.
- **FR-06** Changes to targets or build inputs MUST stay within the editor's own build authority on affected jobs. Configuration imports must not silently assign another identity or bypass these checks. Show hook name, delivery ID and source IP as the build cause, including Pipeline Graph View.

#### Delivery contract

- **FR-07** Accept POST at `/webhook/<hook-id>/` without a Jenkins login or form crumb, solely for inbound deliveries. Require JSON up to 5 MB, also accepting GitHub form-encoded `payload=`. Verify the original request bytes before decoding. Apply this preset contract.

| Preset | Proof header | Event source | Delivery ID header | Ref source |
|---|---|---|---|---|
| GitHub | X-Hub-Signature-256 | X-GitHub-Event | X-GitHub-Delivery | `$.ref` |
| GitLab | X-Gitlab-Token | X-Gitlab-Event | X-Gitlab-Event-UUID | `$.object_attributes.target_branch` for merge requests, otherwise `$.ref` |
| Bitbucket Cloud | X-Hub-Signature | X-Event-Key | X-Request-UUID | `$.push.changes[0].new.name` |
| Generic | X-Jenkins-Signature | `$.event`, default `trigger` | X-Jenkins-Delivery | `$.ref` |

- **FR-08** GitLab MUST match the secret directly. Other presets require `sha256=<hex HMAC-SHA256>` using the hook secret and raw body. Unknown IDs return 404. Missing or invalid proof returns 403 and records rejected for known hooks. Neither starts work.
- **FR-09** Generate an ID if absent. Persist receipt before returning 202 with `{"delivery":"<delivery id>"}` independently of scheduling. Authenticated disabled hooks return the same acknowledgment and record disabled without dispatch.
- **FR-10** Accept up to 10,000 pending deliveries for parallel background processing in arrival order per worker. Return retryable 503 if capacity or durable receipt is unavailable. Filtering, storage and callbacks MUST add no time holding the build queue lock beyond normal scheduling.
- **FR-11** Within each hook, only the first authenticated receipt of an ID may dispatch while retained or in progress, including across concurrent requests and restarts. Record subsequent attempts as duplicate without further builds or callbacks. Preserve individual attempts and the original result.

#### Selection and inputs

- **FR-12** Offer preset multi-selects including GitHub push, pull_request, release and workflow_dispatch, GitLab Push Hook, Merge Request Hook and Tag Push Hook, and Bitbucket Cloud push and pull request events. Generic accepts free-text event names. Require a selected event match and, if configured, a full ref glob match. Record filtered with actual and expected values on mismatch.
- **FR-13** Map named parameters from JSONPath using only root `$`, member `.name`, array index `[n]` and quoted member `['name']`. Reject unsupported expressions on save. Offer preset defaults for BRANCH, GIT_SHA and SENDER. Truncate each mapped value to 4 KB without breaking characters.
- **FR-14** Apply query values over body mappings, including false values. For each target independently, drop undeclared parameters and apply normal build parameter validation and defaults. Reserve callback_url for notification only. Generic maps it from `$.callback_url` by default.

#### Results and history

- **FR-15** Select callback_url from query, then mapping, then hook setting. With a destination and at least one started build, send one logical JSON POST after all scheduled work reaches a terminal state. Include hook ID, delivery ID, builds with job, number, result and URL, and the worst started build result.
- **FR-16** Use Jenkins proxy settings, follow permitted redirects and enforce a default 10-second timeout per attempt. Retry connection failures, timeouts and 5xx up to three additional times with increasing delays. Treat 2xx as success. Record final status or error, latency and first 4 KB of response text. Callback failure never reruns builds.
- **FR-17** Item/Read MUST grant Deliveries access to the latest 500 attempts per hook by default, surviving restart. Show time, source IP, event, ID, outcome, reasons, visible build links and callback outcome. Distinguish received, triggered, filtered, duplicate, disabled, rejected and processing failure. Show partial scheduling failures alongside triggered results.
- **FR-18** Expanded history MUST preserve received header names and values, query and body alongside effective parameters and callback detail, subject to credential masking. Display untrusted content as inert text. Respect target job visibility.
- **FR-19** Offer Redeliver on each row with an explanation when unavailable. Require an authenticated original and current build authority. Reprocess stored inputs without repeating sender authentication, under current hook rules and permissions, with a fresh unique `<original>-r<n>` ID, original reference and acting user. Enforce identical rules in UI, CLI and remote actions.

#### Automation and rollout

- **FR-20** Support `list-webhooks <job>`, `create-webhook <job> --preset … --name …` (print secret once), `delete-webhook <job> <hook-id>` and `redeliver-webhook <job> <delivery-id>`. Expose secret-free lists at `job/<name>/webhooks/api/json` and equivalent expanded history at `job/<name>/webhooks/<hook-id>/deliveries/api/json?depth=1`.
- **FR-21** Preserve hook configuration, protected secrets, ownership and creation/edit attribution through job config.xml, update-job, configuration POST, Job DSL and Configuration-as-Code round trips.
- **FR-22** Ship enabled in core without new runtime libraries or required plugins. Setting `jenkins.webhooks.enabled=false` MUST hide and suspend webhook functionality without deleting configuration. Only Overall/Administer may adjust workers (4), per-hook history (500) and callback timeout (10 seconds) under Manage Jenkins → System → Webhooks.
- **FR-23** Report deliveries per minute by outcome, acknowledgment latency, pending count, receipt-to-build time and callback success rate.
- **FR-24** Show Convert to webhook for legacy remote-trigger jobs. Create a Generic hook owned by the converter using the existing token without revealing it. Keep legacy triggering operational through at least the 2028 LTS. Update remote-trigger documentation and job help with migration and signing instructions.

### Key Entities

- **Hook** belongs to one job and ties a stable address and sender credential to an owner, routing rules, enabled state and change history.
- **Delivery attempt** belongs to one hook and captures receipt, sender ID, authenticated status, inputs, decision, optional original attempt and per-job outcomes. Multiple attempts can share a sender ID.
- **Build result** identifies the target, run number, link and result associated with an attempt.
- **Callback** belongs to one delivery and tracks its selected destination, attempts and final response.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At 50 deliveries per second per controller, 99% of accepted requests are acknowledged within 200 ms.
- **SC-02** Design partners observe a median time below five seconds from push to build start.
- **SC-03** Across all four presets, acceptance trials produce zero unauthorized builds and zero extra builds from concurrent or sequential retries within retention.
- **SC-04** In partner acceptance testing, a developer at each partner can identify a filtered ref and explain the mismatch without administrator assistance. An authorized developer can retry without another push.
- **SC-05** In mixed-result trials the portal receives an accurate combined result for every delivery with a reachable callback, including recovery after one temporary error.
- **SC-06** Six months after LTS, monthly webhook support tickets are down at least 50% against the preceding pre-launch annual monthly average (167 tickets over 12 months).
- **SC-07** Within one year of LTS, at least 40% of jobs using legacy remote triggers at launch have converted to webhooks.

## Assumptions

- **Authority**. G3 takes precedence over unrestricted reader replay in FR-23 of the PRD. The secret delegates only the configured operation under the owner's current rights. Manual replay additionally requires the actor's Build permission on the primary and each target they start. Skip unauthorized secondary targets. A teammate may edit filters without taking ownership. A departed owner whose account no longer works requires explicit takeover.
- **Confidentiality**. One-time secret disclosure takes precedence over exact reproduction in FR-22. Mask authentication headers, cookies, known secrets and sensitive parameters in every view and export. Keep replay inputs protected. Rejected attempts retain diagnostic metadata only and cannot be replayed.
- **Destinations**. Body signatures do not cover query overrides. Treat query inputs as untrusted. Restrict callbacks and each redirect to administrator-approved HTTPS destinations, including explicitly trusted internal portals. Block disallowed destinations and record why without falling back to another URL.
- **Input and retention**. Unsupported methods, media, oversized bodies and malformed authenticated payloads return 405, 415, 413 and 400 respectively. Use binary size units. Match event names exactly and globs case-sensitively. Ignore absent or null mapped fields. Distinct requests without IDs cannot be deduplicated. After history eviction an ID may be reused unless still active. Recover unfinished work after restart without repeating scheduled builds.
- **Product choices**. Include a Generic curl example with a placeholder secret. Defer sample sending, NDJSON export and a dedicated Bitbucket Data Center preset. Document Generic for compatible Data Center senders. Pipeline cause display depends on coordination with Pipeline UX.
- **Scope**. Exclude folder hooks, per-hook rate limits, SCM polling changes, multibranch discovery, forge-specific status and unrelated build notifications. Target the February 2027 weekly and June 2027 LTS. Partner usability checks and the LTS measurement baseline are assumed for acceptance.
