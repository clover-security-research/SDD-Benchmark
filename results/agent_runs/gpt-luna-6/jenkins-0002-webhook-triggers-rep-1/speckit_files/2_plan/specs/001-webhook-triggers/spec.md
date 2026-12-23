# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: `[001-webhook-triggers]`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: “PRD — Inbound Webhook Triggers”, approved for build, v1.3.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Configure and securely trigger a job (Priority: P1)

A job owner creates a webhook for a job, chooses a provider preset and the events to accept, then copies the URL and secret into the provider. A valid matching delivery starts the job as the hook owner. Invalid credentials cannot start a build, and webhook-triggered builds follow the same job permissions as builds started directly by that owner.

**Why this priority**: This is the core outcome: one consistent, authenticated way for external systems to start jobs.

**Independent Test**: Create a hook on a job, send one correctly authenticated matching delivery and verify that one build starts as its owner. Send an invalidly authenticated delivery and verify that no build starts.

**Acceptance Scenarios**:

1. **Given** a user with permission to configure a job, **When** they create a hook, **Then** Jenkins provides a unique URL and secret, reveals the generated secret only at creation, and lets the owner copy it.
2. **Given** a valid secret and an enabled hook, **When** a supported provider sends an allowed event, **Then** Jenkins returns `202 Accepted` with a delivery identifier and starts the job as the hook owner.
3. **Given** a request with a missing or invalid secret, **When** it targets a known hook, **Then** Jenkins rejects it, records the rejected delivery, and starts no build.
4. **Given** a disabled hook, **When** a valid delivery arrives, **Then** Jenkins acknowledges and records it as disabled without starting a build.
5. **Given** a hook owner cannot ordinarily start a selected job, **When** a delivery names that job as an additional target, **Then** Jenkins does not give the hook greater authority or start that job.

### User Story 2 - Filter events and pass selected data to builds (Priority: P1)

A job owner selects events and an optional reference pattern, maps fields from a JSON payload to build parameters, and may name additional jobs to start. Senders may also supply parameter values in the webhook URL for route-specific choices such as environment; these values override mapped values.

**Why this priority**: Teams need to start only the relevant builds and pass the event context required to build the intended revision.

**Independent Test**: Configure an event filter, reference pattern and mappings; send matching and nonmatching deliveries and verify the mapped parameters, overridden query values and additional job builds.

**Acceptance Scenarios**:

1. **Given** a hook configured for selected events and a reference pattern, **When** a matching delivery arrives, **Then** the matching job or jobs start with the mapped values.
2. **Given** a delivery with a disallowed event or reference, **When** Jenkins processes it, **Then** it is recorded as filtered with a reason and starts no build.
3. **Given** a parameter mapped from the payload and the same parameter in the URL query, **When** the delivery is processed, **Then** the query value takes precedence.
4. **Given** additional jobs configured on a hook, **When** an eligible delivery is processed, **Then** Jenkins starts each authorized target and passes the parameters that target accepts.
5. **Given** a mapped value longer than 4 KB, **When** Jenkins creates build parameters, **Then** that value is truncated to 4 KB.

### User Story 3 - Understand and redeliver incoming events (Priority: P1)

A developer with read access opens a job’s delivery history, sees what arrived and whether it triggered a build, and can redeliver a previously authenticated delivery after correcting the job configuration. Redelivery is recorded as a new delivery linked to its original.

**Why this priority**: Making delivery outcomes visible lets developers resolve missed builds without waiting for an administrator to enable diagnostic logging or asking a provider administrator to resend.

**Independent Test**: Send a delivery that is filtered, inspect its recorded request and reason, correct the filter, redeliver it, and verify that a new delivery references the original and starts the build.

**Acceptance Scenarios**:

1. **Given** a developer with read access, **When** they open delivery history, **Then** they can see recent delivery times, source addresses, event identifiers, outcomes, started builds and callback outcomes.
2. **Given** a delivery in history, **When** the developer expands it, **Then** they can compare its request headers, query values and body with the values Jenkins mapped, with credential material concealed.
3. **Given** a previously authenticated delivery and a user who can read its history, **When** they redeliver it, **Then** Jenkins runs filtering and parameter mapping again, skips the original secret check, and records a new linked delivery.
4. **Given** a provider retries a delivery identifier already processed for a hook, **When** the retry arrives, **Then** Jenkins records it as duplicate and starts no additional builds.

### User Story 4 - Receive build results at a callback destination (Priority: P2)

A job owner configures a default callback destination or maps a destination supplied with each event. Once all builds started by a delivery finish, Jenkins posts their results to that destination and exposes the callback outcome in delivery history.

**Why this priority**: Internal portals and automation need to correlate a request with the jobs it started and learn their eventual results.

**Independent Test**: Send a delivery with a callback destination, verify no callback is sent before its builds complete, and verify the callback contains the delivery and build results and its outcome is visible in history.

**Acceptance Scenarios**:

1. **Given** a delivery-specific callback destination, **When** the delivery’s builds complete, **Then** Jenkins sends one result containing the hook, delivery, each build’s job, number, result and URL, and the overall result.
2. **Given** no delivery-specific callback destination, **When** the builds complete, **Then** Jenkins uses the hook’s configured callback destination if one exists.
3. **Given** a callback destination returns a server error or cannot be reached, **When** Jenkins attempts delivery, **Then** it retries up to three times after the initial attempt, records the final status, latency and up to 4 KB of response text, and shows the outcome in history.
4. **Given** a delivery is filtered or disabled and has a callback destination, **When** it is finalized without starting builds, **Then** the callback reports that final outcome without waiting for a build.

### User Story 5 - Manage hooks through supported job interfaces (Priority: P2)

Job owners manage hooks through the job interface and supported command-line or web-service operations. Existing job configuration workflows preserve hook settings, and owners can convert a job’s existing remote-build token into a generic webhook.

**Why this priority**: Teams need to manage hooks consistently across manual and automated job administration and migrate without interrupting existing triggers.

**Independent Test**: Create, list, and delete a hook through supported interfaces, verify configuration round-trips preserve it, and convert a remotely triggered job while confirming the prior trigger remains usable.

**Acceptance Scenarios**:

1. **Given** a user with job configuration permission, **When** they create, edit, disable, enable, regenerate the secret for, transfer ownership of or delete a hook, **Then** the change is saved and reflected in the job’s hook list.
2. **Given** a hook created by a teammate, **When** another job owner edits its settings, **Then** the creator remains the run-as owner unless the editor explicitly takes ownership.
3. **Given** a user without configuration permission, **When** they view hook details or delivery history, **Then** they cannot read hook secrets or change hook configuration.
4. **Given** a job with remote-build triggering configured, **When** an authorized user converts it, **Then** Jenkins creates a generic hook using the existing token and leaves the existing remote trigger operational.

### Edge Cases

- An unknown hook identifier returns not found; a known hook with an invalid or missing secret is rejected; a valid request to a disabled hook is acknowledged and recorded without triggering a build.
- An event identifier missing from a provider request, or a missing generic `event` field, is handled consistently; generic events without a value use `trigger`.
- A delivery without a provider-supplied identifier receives a Jenkins-generated identifier. A repeated identifier for the same hook is marked duplicate and does not trigger again.
- An invalid JSON body, unsupported body format, or body larger than 5 MB does not trigger a build and is recorded with an understandable outcome when the hook can be identified and authenticated.
- A JSON path that does not resolve produces no value for that parameter. Query values still override any mapped values. Jobs that do not define a supplied parameter ignore it.
- If one additional target is missing, deleted, or cannot be started by the hook owner, that target does not gain access through the webhook; other authorized targets can still be processed and the failure is visible in the delivery outcome.
- If no builds start, a configured callback is sent with the final delivery outcome. If several builds start, the callback waits for all of them to finish.
- When a callback fails after its retries, the build outcome remains recorded separately from the callback failure.
- Delivery history is limited to the configured per-hook retention count; the default is the latest 500 deliveries.
- A job may have at most 20 hooks. Attempts to exceed the limit are rejected with a clear message.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every job type that can be built MUST provide a Webhooks area, and each job MUST support up to 20 hooks.
- **FR-002**: A hook MUST have a name, unique identifier and HTTPS URL in the form `/webhook/<hook-id>/` that accepts POST deliveries, provider preset, secret, event selection, optional reference pattern, parameter mappings, optional additional job targets, optional callback destination and enabled state.
- **FR-003**: The system MUST support GitHub, GitLab, Bitbucket Cloud and Generic presets. The presets MUST accept each provider’s documented secret proof: GitHub and Bitbucket Cloud signed request bodies, GitLab’s configured token, and a signed body for Generic hooks.
- **FR-004**: A generated hook secret MUST be shown only when created and MUST be replaceable by an authorized job owner. GitLab hooks MUST also allow an owner-supplied secret. Secrets MUST NOT be returned in hook listings or exposed to users who only have read access.
- **FR-005**: A delivery MUST be authenticated before it can start a build. Hook-triggered builds MUST run with the hook owner’s authority, and a hook MUST NOT grant authority to start a job that owner could not start directly.
- **FR-006**: Users with job configuration permission MUST be able to create, edit, enable, disable, delete and take ownership of hooks. Editing another owner’s hook MUST preserve its owner unless ownership is explicitly taken.
- **FR-007**: Providers MUST be able to send JSON bodies; GitHub form-encoded `payload` requests MUST also be supported. Requests larger than 5 MB MUST be rejected without starting builds.
- **FR-008**: Jenkins MUST identify event types from the selected provider’s event information, or from the Generic body’s `event` field, which defaults to `trigger`. Owners MUST be able to select multiple events, including common events supported by each preset, or free-text event names for Generic hooks.
- **FR-009**: Owners MUST be able to set an optional glob pattern matched against the reference extracted for the selected event. Deliveries that fail event or reference filters MUST be recorded as filtered with a reason and MUST start no builds.
- **FR-010**: Owners MUST be able to map JSON body fields to build parameter names. The default mappings MUST include branch, revision identifier and sender where available; Generic hooks MUST use `$.ref` for the default branch mapping and `$.callback_url` for the default callback mapping. Supported field paths MUST include the root, named fields, array indices and quoted field names. Unresolved fields MUST be omitted, and mapped values MUST be limited to 4 KB.
- **FR-011**: Query-string parameters on a webhook request MUST be applied after mapped values and take precedence when names overlap. Jobs MUST ignore supplied parameters they do not define.
- **FR-012**: A hook MUST be able to start additional jobs by full job name. Each target MUST receive applicable mapped and query parameters, subject to the hook owner’s ordinary permission to start it.
- **FR-013**: A valid delivery MUST receive `202 Accepted` with its delivery identifier within 200 ms at the 99th percentile under a load of 50 deliveries per second. Delivery processing MUST continue after the acknowledgement.
- **FR-014**: A disabled hook MUST return `202 Accepted` and record valid deliveries as disabled without starting builds. Unknown hook identifiers MUST return `404 Not Found`. Requests to known hooks that fail secret verification MUST return `403 Forbidden`, be recorded as rejected, and start no builds.
- **FR-015**: Jenkins MUST use the provider’s delivery identifier when supplied and generate one when absent. A previously processed identifier for the same hook MUST be recorded as duplicate and MUST NOT start additional builds while it remains in delivery history.
- **FR-016**: Delivery records MUST survive controller restarts and retain the request time, source address, request headers, query values, body, event, outcome, mapped parameters, started builds, callback result and any redelivery relationship. Outcomes MUST distinguish triggered, filtered, duplicate, disabled and rejected deliveries. The default history size MUST be 500 deliveries per hook and MUST be configurable.
- **FR-017**: Users with job read permission MUST be able to see delivery history and details, including the request and mapped values. Credential-bearing request headers MUST be concealed in views and responses available to those users.
- **FR-018**: Users with job read permission MUST be able to redeliver an authenticated historical request. Redelivery MUST run filtering, mapping and build selection again, MUST skip secret verification, and MUST create a new delivery identifier linked to the original.
- **FR-019**: A delivery MUST support a callback destination from its mapped `callback_url` value or query parameter, falling back to the hook’s configured destination. A delivery-specific destination MUST take precedence over the configured destination.
- **FR-020**: After all builds for a delivery finish, Jenkins MUST send a result callback containing hook and delivery identifiers, each started job and build result, and an overall result. If no builds start, the callback MUST report the final delivery outcome.
- **FR-021**: Callback requests MUST use the instance’s proxy settings, follow redirects, time out after 10 seconds by default, and retry up to three times after the initial attempt for server errors or connection failures. Timeout MUST be configurable.
- **FR-022**: Delivery history MUST show callback status, latency and up to 4 KB of response text, including after callback retries fail.
- **FR-023**: Hook listing, creation, deletion and delivery redelivery MUST be supported through command-line operations; hook listings MUST omit secrets. Web-service operations MUST list hooks and return delivery details equivalent to those shown in the job interface.
- **FR-024**: Job configuration workflows, including configuration export and import, Job DSL and Configuration-as-Code, MUST preserve hook configuration.
- **FR-025**: Jobs using remote-build triggering MUST show a conversion option that creates a Generic hook using the existing token. Conversion MUST leave the previous trigger working. Existing remote-build triggering MUST remain supported until at least the 2028 LTS release.
- **FR-026**: Administrators MUST be able to configure dispatcher worker count, per-hook delivery history size and callback timeout. Administrators MUST be able to disable and hide the feature through an instance-wide setting.
- **FR-027**: The system MUST provide delivery outcome and acknowledgement-latency measures, queue-depth visibility, time-to-build-start measures and callback success measures. Hook change history visible to users with job read permission MUST record hook creation, edits and changed fields, secret regeneration and ownership transfer.

### Key Entities

- **Hook**: A named job trigger with a unique URL identifier, provider choice, protected secret, owner, event and reference filters, parameter mappings, optional additional job targets, optional callback destination, enabled state and change history.
- **Delivery**: One authenticated or rejected request received for a hook, including its arrival details, request data, event, processing outcome, mapped values, started builds, callback outcome and any link to an earlier delivery.
- **Build result**: A job and build started by a delivery, with its number, completion result and link for users and callback recipients.
- **Callback outcome**: The destination and final response details for reporting delivery results back to the sender’s system.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At 50 incoming deliveries per second, 99% of valid requests receive an acknowledgement containing a delivery identifier within 200 ms.
- **SC-002**: Repeated requests with the same delivery identifier for a hook, while that identifier remains in delivery history, start no more than one set of builds.
- **SC-003**: Developers with job read access can determine the recorded outcome and reason for any of the latest 500 deliveries without administrator assistance.
- **SC-004**: In design-partner validation, the median time from a matching delivery arriving to its first build starting is under 5 seconds.
- **SC-005**: Webhook-related support tickets decrease by at least 50% within six months after the LTS release.
- **SC-006**: At least 40% of jobs using remote-build triggering are converted to hooks within one year of availability.
- **SC-007**: For deliveries with callbacks, users can identify the final callback outcome, including failures, from delivery history for every retained delivery.

## Assumptions

- Existing Jenkins job permissions and user identities are the source of authority. A hook retains its creator as owner when teammates edit it; explicit ownership transfer changes the run-as user.
- The endpoint URL and supported provider-specific request authentication are configured at the sender. A GitLab project administrator may choose a secret that the Jenkins job owner then enters.
- “Common events supported by each preset” means the preset’s supported provider event types are selectable; exact event inventories may evolve with provider formats.
- Delivery history defaults to 500 records per hook, with administrators able to change this limit. The maximum request body is 5 MB and each mapped parameter value is limited to 4 KB, as specified by the PRD.
- Credential-bearing headers are concealed in delivery views and web-service results even though other captured request details remain available for troubleshooting. This prevents delivery history from disclosing the hook secret or request signature to all job readers.
- When a delivery starts no builds, its callback (if configured) is sent as soon as Jenkins determines its final outcome. For deliveries that start builds, the callback waits for all started builds to finish.
- The feature applies to individual jobs. Multibranch and Organization Folder source discovery, provider-specific commit status reporting, and callbacks for builds not started by hooks remain outside this release.
- Remote-build triggering remains available during the migration period and through at least the 2028 LTS release.
