# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: Not created (no branch-creation hook is configured)

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "PRD — Inbound Webhook Triggers (v1.3)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Configure an authenticated webhook (Priority: P1)

A job owner creates a webhook for a job, selects a provider preset and relevant events, and configures a secret. They copy the webhook address and secret to the provider. Valid matching deliveries start the job under the hook owner's authority, without allowing the sender to gain permissions the owner does not have.

**Why this priority**: Authenticated, permission-safe triggering is the core feature and replaces unsafe remote build tokens and fragmented provider-specific setup.

**Independent Test**: Create a hook on a job, send a matching signed delivery, and confirm one build starts. Repeat with a missing or invalid secret and confirm no build starts.

**Acceptance Scenarios**:

1. **Given** a job owner with configuration permission, **When** they create a hook and select a provider preset and events, **Then** Jenkins provides a hook address and a newly generated secret that is shown only at creation time.
2. **Given** an enabled hook and a valid delivery with a matching event, **When** the delivery is received, **Then** Jenkins acknowledges it promptly and starts the job as the hook owner.
3. **Given** a hook and a delivery without valid proof of its secret, **When** the delivery is received, **Then** Jenkins rejects it and starts no builds.
4. **Given** a hook owner lacks permission to build a target job, **When** a delivery asks the hook to start that job, **Then** Jenkins does not grant the webhook sender or hook owner additional authority and the target job is not started.
5. **Given** a hook has been created by one team member, **When** another user with job configuration permission edits its filters or mappings, **Then** the hook owner remains unchanged unless that user explicitly takes ownership.

---

### User Story 2 - Filter deliveries and map build inputs (Priority: P1)

A job owner chooses the events and optional ref pattern that should trigger a build, maps values from the delivery body to build parameters, and may override mapped values using query parameters. A hook can also start configured jobs with the applicable mapped parameters.

**Why this priority**: Teams need to target the right changes and supply build inputs from different providers through one consistent configuration.

**Independent Test**: Configure an event and ref filter plus mappings, send matching and non-matching deliveries, and verify that only matching deliveries start the intended builds with the expected parameters.

**Acceptance Scenarios**:

1. **Given** a hook limited to a selected event and ref pattern, **When** a delivery matches both, **Then** Jenkins proceeds to parameter mapping and build scheduling.
2. **Given** a delivery whose event or ref does not match the hook, **When** Jenkins processes it, **Then** no build starts and the delivery history explains which filter excluded it.
3. **Given** a configured mapping and a query parameter with the same name, **When** Jenkins prepares build parameters, **Then** the query parameter value takes precedence and mapped values are limited to 4 KB each.
4. **Given** an enabled hook configured to start additional jobs, **When** a delivery passes its filters, **Then** Jenkins attempts to start the hook's job and each configured additional job, passing applicable mapped parameters and omitting parameters a target job does not define.
5. **Given** a delivery uses a provider's supported request format, **When** Jenkins determines its event and ref, **Then** it uses the provider-specific event and ref fields, or the Generic preset's event field (defaulting to `trigger`) and ref field.

---

### User Story 3 - Inspect and redeliver a delivery (Priority: P2)

A developer with read access to a job reviews its recent webhook deliveries, sees whether each triggered, was filtered, was duplicated, was disabled, or was rejected, and examines the received request and mapped parameters. After fixing a job configuration problem, the developer can redeliver an accepted delivery without asking the provider to resend it.

**Why this priority**: Visible delivery outcomes address the main support problem: developers need to diagnose why a provider event did not start a build.

**Independent Test**: Send a valid delivery that is filtered, inspect its details and reason as a read-only user, then change the filter and redeliver it; verify it is processed again as a new delivery linked to the original.

**Acceptance Scenarios**:

1. **Given** a job with recent webhook activity, **When** a user with job read permission opens Deliveries, **Then** they can see up to the configured history limit (500 by default) for each hook, including time, source address, event, delivery identifier, outcome, started builds, and callback status.
2. **Given** a user expands a delivery, **When** its details are displayed, **Then** they can compare received headers, query values, body, mapped parameters, and any filter reason; secret-bearing header values are masked.
3. **Given** a delivery passed its original secret check, **When** a user with job read permission selects Redeliver, **Then** Jenkins processes the stored request again without requiring the original sender to sign it again, assigns a new delivery identifier, and records a reference to the original.
4. **Given** a provider retries a delivery identifier already recorded for that hook, **When** Jenkins processes the retry, **Then** it records a duplicate outcome and starts no builds a second time.
5. **Given** an unknown hook identifier, a disabled hook, or a rejected secret, **When** a request reaches Jenkins, **Then** Jenkins returns the specified not-found, accepted-disabled, or forbidden response and records the applicable outcome when the hook can be identified.

---

### User Story 4 - Receive build results at a callback (Priority: P2)

A job owner configures a default callback or maps a callback address supplied with each delivery. Once all builds started by a delivery finish, Jenkins sends one result containing each build's outcome to the selected callback address and records the callback response for inspection.

**Why this priority**: Deploy portals and internal tools need to correlate a request with the results of all builds that it started.

**Independent Test**: Send a delivery with a callback address that starts a build, wait for completion, and verify that the callback contains the delivery and build results and that its response details appear in delivery history.

**Acceptance Scenarios**:

1. **Given** a delivery with a supplied callback address, **When** all builds started by that delivery complete, **Then** Jenkins sends one result containing the hook, delivery, each build's job, number, result and address, and an overall result.
2. **Given** no callback address is supplied with a delivery, **When** its builds complete, **Then** Jenkins uses the hook's configured callback address if present.
3. **Given** a callback request fails due to a server error or connection problem, **When** retryable attempts are exhausted, **Then** the delivery records the final callback outcome, response status, latency, and up to 4 KB of response content.

---

### User Story 5 - Manage hooks through supported interfaces (Priority: P3)

A job owner or administrator uses Jenkins' supported command-line, programmatic, job configuration, or configuration-as-code workflows to list, create, delete, and maintain hooks. Users can migrate existing remote-trigger configurations to a Generic hook while the existing mechanism continues to work.

**Why this priority**: Automation and migration make the feature practical for teams managing many jobs while preserving existing workflows during adoption.

**Independent Test**: Create and list a hook through a supported interface, round-trip its configuration, and convert an eligible remote-trigger configuration while verifying its old trigger remains functional.

**Acceptance Scenarios**:

1. **Given** a user with the required job permissions, **When** they list hooks or deliveries through supported command-line or programmatic interfaces, **Then** they receive the same non-secret hook and delivery details available in the UI.
2. **Given** a job configuration containing hooks, **When** it is exported and restored through supported job configuration workflows, **Then** its hook settings are retained without exposing secrets in ordinary hook listings.
3. **Given** a job using the legacy remote-trigger option, **When** an authorized user converts it, **Then** Jenkins creates a Generic hook using the existing token and the legacy option continues to work.

### Edge Cases

- The request body exceeds 5 MB, is not valid JSON in a JSON-body format, or a form-encoded GitHub request lacks a usable `payload` value.
- A delivery uses an unsupported event, lacks an expected provider ref, or contains a mapped value longer than the allowed limit.
- Two requests with the same provider delivery identifier arrive close together, including while the first is still being processed.
- A valid request arrives when the hook is disabled, when the dispatcher is full, or while Jenkins is restarting.
- An additional job no longer exists, rejects the supplied parameters, or cannot be built by the hook owner.
- The callback address is absent, invalid, redirects, times out, or returns an error; callback failure must not undo builds that already started.
- A hook owner has left the organization, or a user edits a hook without taking ownership.
- The configured hook history limit is reached; older entries are removed according to the configured limit without deleting current hook settings.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every job type that can be built MUST expose a Webhooks area where users with job configuration permission can create and manage up to 20 hooks per job.
- **FR-002**: Each hook MUST have a name, unique identifier, provider preset, secret, event selection, optional ref pattern, parameter mappings, optional additional job targets, optional callback address, enabled state, owner, and creation and edit history. Its page MUST identify its owner and show entries for creation, changed fields, secret regeneration, and ownership changes.
- **FR-003**: Jenkins MUST support GitHub, GitLab, Bitbucket Cloud, and Generic presets, with provider-appropriate event selection and payload fields. The Generic preset MUST accept a free-text event name and default a missing event to `trigger`.
- **FR-004**: Jenkins MUST generate a hook secret and display it once when created, allow regeneration, and allow a job owner to enter a chosen secret for GitLab setup.
- **FR-005**: A job owner MUST be able to edit any hook on the job without changing its owner, and MUST be able to explicitly take ownership. Builds MUST execute with the hook owner's authority; a hook MUST NOT grant the sender or owner permissions they do not otherwise have.
- **FR-006**: Jenkins MUST accept JSON webhook request bodies and GitHub's form-encoded `payload` body at each hook's unique address. It MUST authenticate each delivery using the selected preset's credential contract: GitHub uses `X-Hub-Signature-256` with a SHA-256 body signature, Bitbucket Cloud uses `X-Hub-Signature` with a SHA-256 body signature, GitLab uses `X-Gitlab-Token`, and Generic uses `X-Jenkins-Signature` with a SHA-256 body signature.
- **FR-007**: Jenkins MUST acknowledge accepted deliveries within 200 ms at the 99th percentile for 50 deliveries per second per controller, then process them asynchronously. A successful acceptance response MUST include the delivery identifier.
- **FR-008**: Requests to unknown hook identifiers MUST receive a not-found response; requests with an invalid or missing secret MUST receive a forbidden response and be recorded as rejected when attributable to a hook; requests to disabled hooks MUST be acknowledged and recorded as disabled without starting builds.
- **FR-009**: Jenkins MUST persist delivery details across controller restarts and retain up to 500 deliveries per hook by default, adjustable by an administrator.
- **FR-010**: Jenkins MUST use `X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, `X-Request-UUID`, or `X-Jenkins-Delivery` as the delivery identifier for GitHub, GitLab, Bitbucket Cloud, or Generic respectively, and generate an identifier when none is supplied. A repeated identifier for the same hook MUST be recorded as duplicate and MUST NOT start builds again, including when the earlier delivery is still processing.
- **FR-011**: Jenkins MUST determine the event from `X-GitHub-Event`, `X-Gitlab-Event`, or `X-Event-Key` for GitHub, GitLab, or Bitbucket Cloud, respectively, and from the Generic payload's `event` field (default `trigger`). Jenkins MUST filter by the configured event and optional glob-style ref pattern, using `$.ref` for GitHub, `$.object_attributes.target_branch` for GitLab, `$.push.changes[0].new.name` for Bitbucket Cloud, and `$.ref` for Generic, and record an understandable reason when a delivery is filtered out.
- **FR-012**: Job owners MUST be able to map payload values to named build parameters using field selectors that support the payload root, named properties, array indexes, and quoted property names. Provider presets MUST offer defaults for `BRANCH`, `GIT_SHA`, and `SENDER` where applicable. Each mapped value MUST be limited to 4 KB.
- **FR-013**: Query-string parameters on a delivery MUST be applied after body mappings and take precedence for parameters with matching names.
- **FR-014**: A hook MUST be able to start its own job and configured additional jobs by full job name; each target MUST receive applicable mapped parameters, and unavailable or unauthorized targets MUST not bypass normal build permissions.
- **FR-015**: Jenkins MUST select a delivery-specific callback address when supplied through the supported callback mapping or query parameter; otherwise it MUST use the hook's configured callback address.
- **FR-016**: After every build started by a delivery has completed, Jenkins MUST send one generic JSON result to the selected callback address, including the hook and delivery identifiers, each started build's job, number, result and address, and an overall result.
- **FR-017**: Callback requests MUST use Jenkins' configured proxy, follow redirects, use a 10-second timeout by default, and retry up to three times with backoff on server or connection failures. Callback outcomes MUST be stored with response status, latency, and no more than 4 KB of response content.
- **FR-018**: Users with job read permission MUST be able to see hook and delivery pages and list the last 500 deliveries per hook by default, including source address, event, identifier, outcome, builds, and callback outcome. Hook secrets MUST NOT appear in ordinary hook listings.
- **FR-019**: Delivery details MUST show received headers, query values, body, mapped parameters, and filtering outcome. Values that contain the hook credential or its signature MUST be masked in user-facing delivery views and programmatic responses.
- **FR-020**: Any user who can view a delivery MUST be able to redeliver it. Redelivery MUST skip the original secret check, apply filters and mappings again, start builds as appropriate, receive a new identifier, and refer to the original delivery.
- **FR-021**: Jenkins MUST provide supported command-line and programmatic operations to list, create, delete, and redeliver hooks or deliveries, and retrieve delivery details, according to the same access rules as the UI. Secret values MUST be omitted from list operations; create operations MAY display a newly generated secret once.
- **FR-022**: Hook settings MUST round-trip through job configuration, job-definition automation, and Configuration as Code workflows.
- **FR-023**: Jobs using the legacy remote-trigger token MUST offer an authorized conversion to a Generic hook that reuses the token, while leaving the legacy trigger functional for this release.
- **FR-024**: Administrators MUST be able to disable the feature instance-wide, configure webhook processing capacity, set per-hook history size, and set callback timeout. The feature MUST be enabled by default.
- **FR-025**: Jenkins MUST provide a ready-to-use Generic hook request example and point legacy remote-trigger guidance to the new webhook feature.

### Key Entities *(include if feature involves data)*

- **Hook**: A job-owned inbound trigger configuration containing its provider, secret, filters, parameter mappings, additional job targets, callback default, enabled state, owner, and audit timestamps.
- **Delivery**: One incoming or redelivered request associated with a hook, including its received content, identity, source, processing outcome, mapped values, started builds, callback outcome, and any original delivery reference.
- **Build target**: The hook's own job or an additional configured job that may be started with parameters the job accepts.
- **Callback result**: The final report for all builds started by one delivery and the recorded response from its destination.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At 50 deliveries per second per controller, at least 99% of accepted deliveries receive an acknowledgment within 200 ms.
- **SC-002**: In a representative setup exercise, a job owner can create a provider hook, configure its secret and event, and verify a successful build in under 10 minutes without installing a provider-specific trigger plugin.
- **SC-003**: Developers with job read permission can identify whether a delivery triggered, was filtered, was duplicated, was disabled, or was rejected and see the reason without administrator assistance.
- **SC-004**: Replaying the same provider delivery identifier does not cause any additional builds for that hook.
- **SC-005**: For a delivery that starts builds, the configured callback receives a result after all started builds finish, and the sender can inspect the callback outcome in delivery history.
- **SC-006**: Webhook-related support tickets decrease by at least 50% within six months after the LTS release, and 40% of jobs using legacy remote-trigger tokens convert within one year.
- **SC-007**: Design-partner measurements show a median time from delivery receipt to build start below 5 seconds under normal controller load.

## Assumptions

- The v1 supported presets are GitHub, GitLab, Bitbucket Cloud, and Generic. Bitbucket Data Center uses Generic until a later release defines a separate preset.
- The hook page includes a ready-to-use Generic request example. A “Send sample delivery” action is excluded from v1 because it is not required to test a real provider integration.
- Delivery history export as NDJSON is excluded from v1; history remains available through the UI and documented programmatic interface.
- The PRD's 500-delivery history default is applied per hook, with the administrator setting controlling retention. An entry beyond that limit is pruned according to the configured limit.
- Delivery views and programmatic responses mask signature and token values, even though other received headers are available for diagnosis. Raw request data remains available to the delivery processor; display access does not reveal reusable credentials.
- Malformed payloads and requests above the 5 MB body limit are recorded as rejected when a hook can be identified and do not start builds.
- When an additional target is missing or cannot be built under the hook owner's normal permissions, Jenkins records the target failure and continues processing other configured targets.
- Callback failure does not change the result of builds already started and does not cause those builds to run again.
- The legacy remote-trigger setting remains supported through at least the 2028 LTS line, as stated in the PRD.
- Webhooks do not replace SCM polling or multibranch branch discovery, provide forge-specific commit or pipeline status, or send notifications for builds that were not started by a webhook. Folder-level shared hooks, per-hook rate limits, and forge-specific status reporting are future work.
