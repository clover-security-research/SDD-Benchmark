# Feature Specification: Inbound Webhook Triggers

**Feature Branch** — Detached checkout  
**Created** — 2026-12-08  
**Status** — Draft  
**Input** — Inbound Webhook Triggers PRD v1.3

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Trigger a job from a trusted sender (Priority: P1)

A job owner creates a GitHub hook, selects push and pull request events, and copies its URL and secret into the repository settings. The next matching push starts a build.

**Why this priority** — Teams need a common way to connect external events to Jenkins jobs.

**Independent Test** — Configure a hook and submit a matching event, an invalidly authenticated request, and concurrent retries.

1. **Given** an enabled hook and an owner with build access, **when** a matching authenticated push arrives, **then** the sender receives a delivery ID promptly and the job runs under the owner's identity.
2. **Given** the same authenticated delivery ID arrives twice, **when** both requests are processed, **then** the second is recorded as duplicate and only one build is scheduled.
3. **Given** a known hook and an invalid secret, **when** the sender posts an event, **then** Jenkins rejects it and starts no build.

### User Story 2 - Map and route a delivery (Priority: P1)

A job owner maps the branch and commit from a monorepo push and configures the hook to start participating service jobs. Teammates can maintain the hook while its owner is away.

**Why this priority** — A single event can drive several jobs with the right inputs and permissions.

**Independent Test** — Configure a ref glob, mappings and two additional jobs with different definitions and permissions, then edit the hook as a teammate and send an event.

1. **Given** a matching event and both body and query values for a parameter, **when** the delivery is processed, **then** each authorized target gets the query value if it defines that parameter.
2. **Given** a ref mismatch, **when** the delivery is processed, **then** no builds start and the history explains the filter decision.
3. **Given** a teammate edits the hook and the owner lacks build permission on one target, **when** an eligible delivery arrives, **then** permitted targets run as the original owner and the denied target is skipped with a recorded reason.

### User Story 3 - Diagnose and redeliver an event (Priority: P1)

A developer compares a delivery with the provider's log and redelivers the event after fixing a build or filter.

**Why this priority** — Job teams can resolve failed or missing builds without controller-wide debug logging.

**Independent Test** — View a stored delivery after restart, exercise replay with read-only and build-capable accounts, and inspect the linked event.

1. **Given** a developer has Item/Read, **when** they expand a delivery, **then** they see the reason, sanitized request details, effective parameters and build links subject to job access.
2. **Given** an authenticated delivery and a developer with permission to build its targets, **when** the developer redelivers it, **then** Jenkins evaluates the current hook configuration and records a new linked delivery.
3. **Given** a rejected delivery or a reader without build permission, **when** the reader attempts replay, **then** the replay cannot start builds.

### User Story 4 - Receive a result in a deploy portal (Priority: P2)

A deploy portal submits parameters and an approved result URL for an individual request, then receives a summary after all its builds finish.

**Why this priority** — Callers can reconcile build outcomes with the originating request.

**Independent Test** — Send a delivery that starts multiple builds and use a test callback receiver that returns a transient error followed by success.

1. **Given** two builds and an approved per-delivery callback URL, **when** both builds finish, **then** the receiver gets one logical summary with both results and the overall result.
2. **Given** a transient callback failure, **when** a subsequent attempt succeeds, **then** the history shows the final status, latency and bounded response excerpt.

### User Story 5 - Adopt and administer hooks (Priority: P3)

A job owner converts a remote build token to a Generic webhook and manages the hook through Jenkins automation. An administrator controls availability and capacity.

**Why this priority** — Teams can migrate existing integrations and use consistent settings across controllers.

**Independent Test** — Convert a job, exercise CLI and job configuration round-trip, then adjust the history limit and disable webhooks globally.

1. **Given** a job with a legacy token, **when** an authorized job owner converts it, **then** the Generic hook authenticates using the old token in the new protocol and the legacy trigger continues to work.
2. **Given** administrator changes to webhook settings, **when** later requests arrive, **then** the new settings govern availability and processing.

### Edge Cases

- Unknown hook IDs return 404. Invalid authentication on a known hook returns 403 even when the hook is disabled. Authenticated deliveries to a disabled hook return 202 and are recorded as disabled.
- Validly authenticated malformed payloads, missing required event metadata and bodies over 5 MB are refused with a client error. A full intake queue returns a retryable error before acceptance.
- A missing ref fails a configured ref filter. A missing mapping value leaves the target's default in effect unless supplied by query. An invalid value skips the affected target and records the reason.
- Missing owners, revoked permissions, missing jobs and non-buildable targets cannot schedule builds. Targets with valid permissions and inputs can still run. Canceled queued builds count as terminal for callback completion.
- An explicit redelivery gets a new identity. Provider retries use the original identity. Rejected requests cannot reserve a provider delivery ID against a later authenticated request.
- A callback URL outside the approved destinations is refused, including on redirects. The delivery records the callback failure without blocking its builds.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Every Jenkins Job type MUST expose Webhooks to Item/Read users and support up to 20 hooks. Each hook has a name, random URL ID, preset, protected secret, owner, enabled state, events, optional ref glob, parameter mappings, additional job names and optional callback URL.
- **FR-002** — Item/Configure MUST allow creation, editing, enablement, disabling, deletion, secret regeneration and ownership transfer to the current user. Creation sets the creator as owner and ordinary edits preserve ownership. The hook page MUST show the owner and an Item/Read audit history of creation, changed field names, secret regeneration and ownership changes.
- **FR-003** — Jenkins MUST generate a secret at creation and regeneration and display the new value once, with a copy control in the UI. A GitLab hook may use a supplied secret. Regeneration MUST invalidate the previous secret for subsequent deliveries.
- **FR-004** — The ingress contract MUST accept POST requests at `/webhook/<hook-id>/` with JSON or GitHub's form-encoded `payload` field. GitHub, Bitbucket Cloud and Generic MUST verify the preset's SHA-256 HMAC against the original request body. GitLab MUST verify the token header. Each request MUST pass authentication before it can schedule work.
- **FR-005** — Jenkins MUST acknowledge eligible deliveries with HTTP 202 and JSON containing the delivery ID, before filtering and scheduling. Use the provider delivery ID when present and generate an ID otherwise. Authenticate known disabled hooks before acknowledging them.
- **FR-006** — Jenkins MUST filter on preset event names and an optional ref glob. Presets MUST offer their native event choices and Generic MUST support free-text event names, with `trigger` as the default incoming event.
- **FR-007** — Owners MUST be able to map JSON fields to build parameters using root, field and array-index selectors, including quoted field names. Presets MUST provide applicable BRANCH, GIT_SHA and SENDER defaults. Mapped values MUST be capped at 4 KB. Query values take precedence over mapped values.
- **FR-008** — Each delivery that passes filters MUST attempt the hook's job and each distinct additional job by full name. Each target receives only the parameters it defines. Jenkins MUST enforce the owner's current job visibility and build permissions and run webhook builds under that owner's identity. The build cause MUST identify the hook, delivery ID and source IP in build views, including Pipeline Graph View.
- **FR-009** — Jenkins MUST recognize the same authenticated provider delivery ID within a hook's retained history, including deliveries still processing, and record duplicate attempts without scheduling additional builds. History and retained duplicate protection MUST survive restart.
- **FR-010** — Jenkins MUST resolve the callback destination in order of query `callback_url`, mapped `callback_url`, then hook configuration. Generic defaults to mapping `$.callback_url`. The destination selector is reserved for callback handling. Administrators MUST control approved callback destinations, and the policy MUST apply to the initial destination and each redirect.
- **FR-011** — For a delivery that started builds and has an approved callback, Jenkins MUST send one logical result by POST after every build reaches a terminal state. The JSON includes `hook`, `delivery`, `builds` (job, number, result and URL) and overall `result`. Callbacks MUST respect Jenkins proxy settings, use the configured timeout (10 seconds by default) and retry up to three times after the first attempt with backoff for server errors or connection failures.
- **FR-012** — Item/Read users MUST see the latest 500 deliveries per hook by default, including arrival time, source IP, event, ID, outcome, readable reason, builds and callback outcome. Outcomes include triggered, filtered, duplicate, disabled and rejected. Callback details include status, latency and up to 4 KB of response text. Delivery history MUST survive restart.
- **FR-013** — UI and delivery API detail MUST expose the same request headers, query, body and effective parameter details with authentication material and configured sensitive fields redacted. Secrets MUST be omitted from hook listings, diagnostic data and replay records. Rejected requests retain diagnostic metadata only. Build details require read access to the target.
- **FR-014** — Redelivery through UI, CLI or API MUST accept only previously authenticated records with replayable content. It MUST require read and build access on the source job and enforce current build permissions for both the caller and owner on each target. It MUST assign a new ID of the form `<original>-r<n>`, link the original, and reevaluate the current hook rules without rechecking the historical signature.
- **FR-015** — CLI MUST support `list-webhooks <job>`, `create-webhook <job> --preset … --name …`, `delete-webhook <job> <hook-id>` and `redeliver-webhook <job> <delivery-id>`. Create prints the new secret once. REST MUST expose hook metadata at `job/<name>/webhooks/api/json` and delivery detail at `job/<name>/webhooks/<hook-id>/deliveries/api/json?depth=1`. All interfaces MUST enforce the same permissions. Job configuration export and import MUST preserve hook settings and protect secret values, including through existing job configuration automation.
- **FR-016** — An Overall/Administer user MUST be able to configure dispatcher concurrency (default four), per-hook history size (default 500), and callback timeout (default 10 seconds) under Manage Jenkins → System → Webhooks. Intake MUST bound pending deliveries to 10,000 by default. Parallel webhook processing MUST avoid extending the queue lock beyond ordinary build scheduling.
- **FR-017** — Webhooks MUST be enabled by default. Setting `jenkins.webhooks.enabled=false` MUST hide the feature and stop webhook ingress and replay. Jobs using the legacy remote trigger MUST offer Convert to webhook, creating a Generic hook with the old token and the converter as owner. The legacy trigger remains available through at least the 2028 LTS. Remote-trigger documentation and job help MUST point to Webhooks.
- **FR-018** — Operators MUST be able to observe delivery rates by outcome, acknowledgement latency, dispatcher backlog, delivery-to-build-start time and callback success rate. Jenkins core MUST deliver the feature without a new runtime dependency.

| Preset | Credential header | Event header or field | Delivery ID header | Ref in payload |
| --- | --- | --- | --- | --- |
| GitHub | X-Hub-Signature-256 | X-GitHub-Event | X-GitHub-Delivery | `$.ref` |
| GitLab | X-Gitlab-Token | X-Gitlab-Event | X-Gitlab-Event-UUID | `$.object_attributes.target_branch` |
| Bitbucket Cloud | X-Hub-Signature | X-Event-Key | X-Request-UUID | `$.push.changes[0].new.name` |
| Generic | X-Jenkins-Signature | `event` | X-Jenkins-Delivery | `$.ref` |

HMAC header values use the `sha256=` prefix.

### Key Entities *(include if feature involves data)*

- **Hook** — Job-owned configuration with a stable public ID, protected credential, owner, routing rules and audit history.
- **Delivery** — An incoming event or replay with receipt metadata, provider ID, sanitized request details, effective inputs, decision and related build and callback outcomes.
- **Build outcome** — Target job, build identity and terminal result associated with a delivery.
- **Callback outcome** — Destination, attempt status, response time and bounded response excerpt associated with a delivery.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At 50 valid deliveries per second per controller, 99% receive acceptance within 200 ms, including when build scheduling is slow.
- **SC-002** — For each supported preset, concurrent retries of one accepted ID produce at most one build per eligible job while the original ID is retained, including across a controller restart.
- **SC-003** — In a design-partner walkthrough, developers identify the cause of a filtered delivery and redeliver an eligible event in under five minutes without administrator help.
- **SC-004** — For a delivery that starts multiple jobs and has an approved callback, the receiving system gets a summary with every terminal result once all jobs finish, with retries of the same summary on transient failure.
- **SC-005** — Design partners achieve a median push-to-build-start time under five seconds.
- **SC-006** — Webhook support tickets fall by 50% within six months of LTS adoption, and 40% of jobs using the legacy remote trigger convert within a year of LTS availability.

The [validation guide](quickstart.md#external-validation-tracking) tracks evidence for the design-partner walkthrough, Pipeline Graph View compatibility, and post-LTS adoption.

## Assumptions

- Include a Generic curl example using a secret placeholder. Defer sample delivery, a dedicated Bitbucket Data Center preset and NDJSON export. Bitbucket Data Center users can use Generic where they can provide its required request format.
- Preserve the PRD's Build Now access goal by requiring build access for replay in addition to history visibility. Current owner permissions determine inbound eligibility. For replay, the initiating user's permissions also apply.
- Present diagnostic details with credential redaction instead of verbatim secret disclosure. Retain replayable inputs in protected storage for the history lifetime and require a fresh sender delivery if those inputs are unavailable. Redact sensitive callback response content as well.
- Allow per-delivery callback URL selection within administrator-approved destinations, including explicitly approved internal portal destinations. An explicitly provided invalid callback fails delivery reporting without falling back to a different destination.
- An empty event selection matches any event. Use one value per query key, taking the last occurrence. Path misses leave defaults intact. Overall build result reflects the least successful terminal outcome. When no builds start, record the reason and omit the result callback.
- Duplicate protection covers in-flight and retained authenticated deliveries per hook. Requests that omit an ID are distinct. At retention expiry the provider can no longer rely on deduplication of that ID.
- A non-buildable Job type can expose hooks and trigger eligible additional jobs. Existing Multibranch and Organization Folder discovery remains outside scope. Forge-specific commit status, callbacks for non-webhook builds, folder hooks and per-hook rate limits are outside this release.
- Jenkins core has no new plugin dependency. Display of the webhook cause in Pipeline Graph View depends on coordination with the Pipeline UX team. The rollout targets the February 2027 weekly and June 2027 LTS baseline.
