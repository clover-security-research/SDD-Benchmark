# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: `001-inbound-webhook-triggers`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create a first-class inbound webhook for Jenkins jobs, with per-hook authentication, provider event filtering, payload-to-parameter mapping, delivery history and redelivery, optional build fan-out, result callbacks, and migration from remote-trigger tokens."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Configure a secure job hook (Priority: P1)

A job owner creates an enabled webhook for a job, chooses a supported provider preset, selects events, and copies the hook URL and secret into the provider's configuration. An authenticated matching delivery starts the job under the hook owner's permissions. A delivery without valid proof of the secret cannot start a build.

**Why this priority**: Securely starting an intended build is the core value of the feature and replaces fragile shared remote-trigger tokens.

**Independent Test**: Create a hook on a job, send a valid matching delivery, and confirm the job starts as the hook owner. Repeat with a missing or incorrect secret and confirm no build starts.

**Acceptance Scenarios**:

1. **Given** a job owner has configured an enabled hook, **When** the selected provider sends a delivery with a valid secret and a selected event, **Then** Jenkins acknowledges it and starts the job with the configured parameters.
2. **Given** a delivery has a missing or invalid secret, **When** it reaches the hook, **Then** Jenkins rejects it, records the rejection, and starts no builds.
3. **Given** a hook is disabled, **When** a valid delivery reaches it, **Then** Jenkins acknowledges and records it as disabled without starting builds.
4. **Given** a hook owner created a hook and another user with job configuration rights edits it, **When** a delivery triggers the hook, **Then** the build still runs with the original owner's authority until ownership is explicitly transferred.

---

### User Story 2 - Filter and direct builds from a delivery (Priority: P1)

A job owner selects events and an optional ref pattern, maps values from a JSON body to build parameters, and may add other jobs to start. Query-string parameters can vary a route's values without requiring another hook. Developers can tell whether a delivery matched and which builds it started.

**Why this priority**: Filtering and parameter mapping let a single hook serve real provider events and internal tools without custom glue.

**Independent Test**: Configure a hook for one event and ref, map two fields, and add another job. Send matching and non-matching deliveries and check the resulting build parameters, fan-out, and recorded outcomes.

**Acceptance Scenarios**:

1. **Given** a hook accepts `push` events for `main`, **When** a matching event arrives, **Then** mapped values and query-string overrides are passed to the hook's job and configured additional jobs.
2. **Given** an event type or ref does not match the hook, **When** the delivery is processed, **Then** it is recorded as filtered with a reason and no build starts.
3. **Given** a mapped value is longer than 4 KB, **When** it is used as a parameter, **Then** the value is limited to 4 KB.
4. **Given** an additional job does not define one of the mapped parameters, **When** that job is started, **Then** the unsupported parameter is dropped for that job.

---

### User Story 3 - Diagnose deliveries and safely retry them (Priority: P2)

A developer with read access to a job opens its Deliveries view, examines what arrived, why it matched or did not match, and the builds and callback outcome. After fixing a job configuration issue, the developer can redeliver a stored accepted delivery without asking a provider administrator to resend it.

**Why this priority**: Visible delivery history addresses the support problem of providers reporting success while Jenkins appears to do nothing.

**Independent Test**: Send accepted, filtered, duplicate, and disabled deliveries. Inspect their records, then redeliver a stored delivery and confirm it is processed again with a new linked delivery identifier.

**Acceptance Scenarios**:

1. **Given** a user has read access to a job, **When** they open Deliveries, **Then** they can review recent deliveries, filtering decisions, mapped parameters, started builds, and callback results.
2. **Given** a delivery has been accepted and stored, **When** a user with read access redelivers it, **Then** Jenkins reprocesses it without requiring the original secret and records it as a new delivery linked to the original.
3. **Given** a provider retries a delivery identifier already present in the hook's retained history, **When** the retry is processed, **Then** it is recorded as duplicate and starts no builds.
4. **Given** the history limit is reached, **When** additional deliveries arrive, **Then** the job's configured history limit is retained for each hook.

---

### User Story 4 - Receive the result of started builds (Priority: P2)

A job owner configures a default callback or lets an internal sender provide a callback for each request. Once all builds started by a delivery finish, Jenkins posts the overall and per-build results to the selected callback address.

**Why this priority**: Internal portals and automation need a generic way to learn whether work they requested succeeded, failed, or was aborted.

**Independent Test**: Configure a callback, trigger one or more builds, and verify one result is sent after all have completed and its outcome is visible in delivery history.

**Acceptance Scenarios**:

1. **Given** a delivery supplies a callback address, **When** all builds from that delivery complete, **Then** Jenkins posts one result containing the hook, delivery, each build's job, number, result and URL, and an overall result.
2. **Given** a delivery supplies no callback address, **When** all its builds complete, **Then** Jenkins uses the hook's configured callback if present.
3. **Given** a callback attempt fails due to a connection problem or server error, **When** retries are available, **Then** Jenkins retries with back-off and records the final status, latency, and up to 4 KB of response text.

---

### User Story 5 - Manage hooks using existing job workflows (Priority: P3)

Job owners manage hooks in the job interface and through supported command-line, API, and job-configuration workflows. A job still using remote-trigger authentication can be converted to a generic hook while its existing remote-trigger behavior remains available.

**Why this priority**: These workflows make hooks practical to manage across teams and automate adoption without disrupting existing jobs.

**Independent Test**: Create, list, and remove a hook through supported management interfaces; round-trip job configuration; and convert a remote-trigger job while confirming its prior trigger still works.

**Acceptance Scenarios**:

1. **Given** a user has job configuration rights, **When** they manage a hook in the UI, command-line interface, or supported API, **Then** the same hook settings are reflected in each interface without exposing its secret in listings.
2. **Given** a job configuration is exported and restored, **When** it is loaded again, **Then** its hooks and settings are retained.
3. **Given** a job uses the legacy remote-trigger option, **When** an authorized user converts it, **Then** a generic hook is created using the legacy token as its secret and existing remote triggering continues to work.

### Edge Cases

- An unknown hook identifier returns not found and does not reveal other hooks.
- A request with malformed JSON, an unsupported body format, or a body larger than 5 MB is rejected and does not start a build.
- If a request has no provider delivery identifier, Jenkins assigns one; if the same identifier appears more than once in retained history for that hook, only its first completed processing may start builds.
- A provider's event header is absent or empty: provider-specific handling follows the preset's documented default; Generic uses `trigger` when the body has no `event` field.
- A query parameter overrides a mapped body parameter with the same name. The callback address follows the same precedence: query parameter, mapped body value, then the hook's configured callback.
- A mapped path is missing, unsupported, or resolves to a non-scalar value: Jenkins omits that parameter and records a useful processing reason rather than failing unrelated mappings.
- A target job is deleted, inaccessible to the hook owner, or cannot be scheduled: Jenkins records the affected build as failed and continues processing other target jobs.
- The hook owner is no longer a valid user or lacks permission to build the target: Jenkins does not escalate authority and records the build failure.
- Callback delivery is unavailable after all attempts: build results remain recorded and callback failure is visible in the delivery record.
- A redelivery is a distinct delivery and can start builds again even when its original delivery already started builds.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every supported Jenkins job type MUST expose a Webhooks area, and a job MUST support up to 20 hooks.
- **FR-002**: Each hook MUST have a name, unique unguessable identifier, provider preset, secret, one or more selected events, optional ref pattern, parameter mappings, optional additional jobs, optional callback address, enabled state, owner, and creation and edit history.
- **FR-003**: Supported presets MUST include GitHub, GitLab, Bitbucket Cloud, and Generic. Generic event names MUST be configurable as free text.
- **FR-004**: Jenkins MUST generate a new hook secret and reveal it once at creation; an authorized job owner MUST be able to replace it. GitLab hook configuration MUST also allow an owner to enter a secret chosen in GitLab.
- **FR-005**: Only users with job configuration rights MUST be able to create, edit, enable, disable, delete, regenerate the secret for, or take ownership of a hook. Editing another user's hook MUST NOT transfer ownership unless the editor explicitly takes ownership.
- **FR-006**: Each build started by a hook MUST run under the hook owner's authority, subject to the owner's current ability to build the target job. A hook MUST NOT grant authority the owner does not have.
- **FR-007**: Jenkins MUST accept JSON deliveries at a hook URL and GitHub's form-encoded `payload=` format. A delivery MUST prove possession of the configured secret using the selected preset's convention: GitHub `X-Hub-Signature-256` HMAC-SHA256; GitLab `X-Gitlab-Token`; Bitbucket Cloud `X-Hub-Signature` HMAC-SHA256; Generic `X-Jenkins-Signature` HMAC-SHA256.
- **FR-008**: Jenkins MUST determine the event from the provider's event header or, for Generic, the body's `event` field (defaulting to `trigger`). Ref patterns MUST match the provider's extracted ref: `$.ref` for GitHub and Generic, `$.object_attributes.target_branch` for GitLab, and `$.push.changes[0].new.name` for Bitbucket Cloud. Jenkins MUST apply the hook's event selection and optional glob ref pattern before starting builds.
- **FR-009**: A valid, enabled delivery MUST receive an HTTP 202 response containing its delivery identifier within 200 ms at the 99th percentile under 50 deliveries per second. Processing MUST continue after acknowledgment.
- **FR-010**: A disabled hook MUST respond 202 and record the delivery as disabled. An unknown hook identifier MUST respond 404. A missing or invalid secret MUST respond 403 and record the delivery as rejected. Invalid or oversized request bodies MUST be rejected without starting builds.
- **FR-011**: Jenkins MUST use the provider's delivery identifier when present (GitHub `X-GitHub-Delivery`, GitLab `X-Gitlab-Event-UUID`, Bitbucket `X-Request-UUID`, Generic `X-Jenkins-Delivery`); otherwise Jenkins MUST generate one.
- **FR-012**: A delivery identifier accepted and retained for that hook MUST be processed at most once, including when matching requests arrive concurrently. A repeated identifier MUST be recorded as duplicate and MUST NOT start builds again. A redelivery MUST use a new identifier and reference the original delivery.
- **FR-013**: Job owners MUST be able to map values from a JSON body to named build parameters using paths that support the root, named properties, array indexes, and quoted property names. Presets MUST offer default mappings for branch, revision, and sender where those values are available. Each mapped value MUST be limited to 4 KB.
- **FR-014**: Query-string parameters MUST be added to mapped parameters and take precedence where names overlap. Parameters not defined by a target job MUST be omitted for that job.
- **FR-015**: A hook MUST be able to start its own job and a list of additional jobs identified by full job name, using the applicable mapped parameters for each job.
- **FR-016**: When a delivery starts one or more builds and every such build has completed, Jenkins MUST send one JSON callback containing the hook, delivery, each started build's job, number, result and URL, and an overall result. The callback address MUST be selected in this order: request query parameter, mapped body value, hook configuration. Deliveries that start no builds MUST NOT send a build-result callback.
- **FR-017**: Callback requests MUST use the configured network proxy when present, follow redirects, time out after 10 seconds by default, and make up to three retries with back-off after server errors or connection failures. Callback status, latency, and the first 4 KB of response text MUST be retained and visible to job readers.
- **FR-018**: Users with job read rights MUST be able to view the Deliveries area, including the most recent 500 deliveries per hook by default, with configurable history size. Records MUST show time, source address, event, delivery identifier, outcome, build links and callback outcome.
- **FR-019**: Delivery details MUST show the received headers, query string, body, mapped parameters, and filtering or processing reason. Secret-bearing authentication header values MUST be masked from viewers while other header values remain available for diagnosis.
- **FR-020**: Users with job read rights MUST be able to redeliver a retained delivery. Redelivery MUST skip the original secret check, repeat filtering, mapping and build start processing, and be recorded as a new delivery linked to its source.
- **FR-021**: Jenkins MUST persist delivery history across controller restarts and retain per-hook history according to the configured limit, defaulting to 500 records.
- **FR-022**: Authorized users MUST be able to list, create, delete, and redeliver hooks through the command-line interface and supported JSON APIs. Hook listings MUST NOT include secrets; hook creation MUST reveal its generated secret once.
- **FR-023**: Hook settings MUST be preserved through job configuration export and import and supported job-configuration automation workflows.
- **FR-024**: An administrator MUST be able to disable webhook functionality instance-wide and configure dispatcher worker count, per-hook history size, and callback timeout. Webhooks MUST be enabled by default.
- **FR-025**: Jobs using the legacy remote-trigger token MUST show a conversion action that creates a Generic hook using that token and the converting user as owner, while retaining the legacy option and behavior through at least the 2028 LTS release.
- **FR-026**: Hook audit history MUST record creation, changed fields, secret regeneration, and ownership transfer, and be visible to users who can read the job.
- **FR-027**: Delivery outcomes MUST distinguish triggered, filtered, duplicate, disabled, rejected, and processing or scheduling failure cases.

### Key Entities *(include if feature involves data)*

- **Hook**: A job-owned inbound trigger definition with a unique URL identifier, secret, owner, provider behavior, filters, parameter mappings, optional target jobs, callback configuration, enabled state, and audit history.
- **Delivery**: A single received or redelivered request with its source, received content, event, outcome, mapped parameters, any builds started, callback result, and optional reference to an earlier delivery.
- **Started build**: A job run associated with a delivery, including its target job, build number, result, and link.
- **Callback result**: The outcome of notifying the sender or configured endpoint about the builds started by a delivery.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 99% of valid webhook requests receive an acknowledgment within 200 ms at 50 deliveries per second per controller.
- **SC-002**: Design-partner controllers achieve a median time below 5 seconds from accepted delivery to build start under ordinary operating load.
- **SC-003**: At least nine out of ten job owners in usability trials can configure a provider hook and verify a first successful build without administrator assistance.
- **SC-004**: Developers with job read access can identify whether a delivery was triggered, filtered, duplicated, disabled, rejected, or failed and see its reason without administrator log access.
- **SC-005**: Duplicate provider deliveries present in retained history start zero additional builds.
- **SC-006**: Six months after the LTS release, support tickets tagged `triggers/webhook` decrease by at least 50% from the preceding comparable six-month period.
- **SC-007**: Within one year of release, at least 40% of jobs using the legacy remote-trigger option are converted to webhooks.

## Assumptions

- The first release supports the four listed presets only; Bitbucket Data Center is handled as a Generic integration, and forge-specific commit status reporting is outside this feature.
- Generic hook documentation includes a ready-to-use `curl` example. A send-sample-delivery action and history export are not part of this release.
- Delivery deduplication is guaranteed while the original identifier remains in the hook's retained history; history eviction also ends that deduplication guarantee.
- Secret-bearing authentication headers are redacted in delivery details to prevent users with read-only job access from retrieving a reusable GitLab token. The other received headers remain inspectable.
- Malformed JSON and request bodies over 5 MB are rejected without scheduling builds; the body-size limit applies to both JSON and form-encoded payloads.
- A disabled hook still requires a valid secret; valid deliveries are acknowledged and recorded as disabled, while invalid-secret requests remain rejected.
- Callback addresses may be supplied per delivery, and the query-string value takes precedence over a mapped body value and the configured default. The address must use HTTP or HTTPS.
- If an owner loses the ability to build a target job, webhook-triggered builds for that target fail rather than using another user's authority.
- Any user with job read access can redeliver a retained delivery, as required for developer self-service; redelivery can start another build even if the original delivery already did.
- The legacy remote-trigger option remains available until at least the 2028 LTS release.
