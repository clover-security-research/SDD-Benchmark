# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Inbound Webhook Triggers PRD v1.3

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start a job from a trusted event (Priority: P1)

A payments lead adds a GitHub webhook, copies its URL and secret, and selects pushes and pull requests. The team can tell which delivery started a build.

**Why this priority**: Every workflow depends on authenticated, authorized builds without accidental repeats.

**Independent Test**: Configure one job and submit a signed push twice, then submit one with an incorrect secret.

**Acceptance Scenarios**:

1. **Given** an enabled hook, **When** a matching signed push arrives, **Then** the sender receives a tracking ID before scheduling finishes and the build identifies the hook, delivery and source.
2. **Given** concurrent copies of that push, **When** processing finishes, **Then** only one build starts and later copies appear as duplicates.
3. **Given** an invalid secret or an owner who lost build access, **When** a delivery arrives, **Then** no build starts and history explains the refusal.

### User Story 2 - Route one event to several jobs (Priority: P1)

A monorepo team maps the branch and revision once for several services. An operations team uses different environment values on two alert URLs.

**Why this priority**: Teams need the intended revision and environment on every authorized job.

**Independent Test**: Send two distinct deliveries with identical bodies and different environment overrides to a hook with two additional targets.

**Acceptance Scenarios**:

1. **Given** a main-branch filter, **When** a feature branch arrives, **Then** no job starts and history shows the actual ref and expected pattern.
2. **Given** a matching event, **When** the URL overrides the mapped environment, **Then** each eligible job receives the override and only parameters it defines.
3. **Given** a teammate edits the target list, **When** an event arrives, **Then** ownership stays unchanged and a target inaccessible to the editor cannot be added using the owner's rights.

### User Story 3 - Diagnose and retry a delivery (Priority: P2)

A developer compares the provider's submission with Jenkins' decisions and retries after fixing the job.

**Why this priority**: Self-service diagnosis reduces support delays.

**Independent Test**: Inspect a failed build's delivery after restart using a reader account and a builder account.

**Acceptance Scenarios**:

1. **Given** job read access, **When** the developer expands a row, **Then** they can compare safe request details, mapped values, outcome and permitted build links without seeing credentials.
2. **Given** a previously authenticated delivery, **When** an authorized builder selects Redeliver, **Then** a linked delivery uses current rules and leaves the original unchanged.
3. **Given** read-only access or a rejected authentication attempt, **When** replay is requested through any interface, **Then** Jenkins refuses it.

### User Story 4 - Receive a deployment result (Priority: P2)

A portal supplies a result address specific to each deployment.

**Why this priority**: The portal needs one final answer across all participating jobs.

**Independent Test**: Finish two builds in reverse order and have the portal return a temporary error on its first attempt.

**Acceptance Scenarios**:

1. **Given** one build still running, **When** another fails, **Then** the portal receives nothing until both finish, then receives both results and the overall failure.
2. **Given** a temporary server error, **When** the retry succeeds, **Then** history shows the attempts and no build repeats.

### User Story 5 - Adopt and operate hooks (Priority: P3)

An administrator controls capacity while job owners convert legacy triggers and manage hooks through automation.

**Why this priority**: Existing integrations need a gradual migration path.

**Independent Test**: Convert a legacy job, reload its configuration and exercise both trigger paths.

**Acceptance Scenarios**:

1. **Given** a legacy token, **When** a configurator converts it, **Then** the Generic hook accepts requests signed with that token and the legacy trigger still works.
2. **Given** an administrator changes retention, **When** deliveries exceed the limit, **Then** each hook independently displays its newest records.

### Edge Cases

- Reject malformed authenticated payloads with 400, unsupported media with 415, bodies over 5 MB with 413 and non-POST submissions with 405. None starts work.
- At 10,000 waiting deliveries or when acceptance cannot be persisted, return 503 so a retry can succeed. Preserve accepted work across restarts without repeating scheduled builds.
- Missing required refs fail the filter. Missing mapped fields leave job defaults intact. Reject invalid paths and repeated mapping targets on save.
- Record missing, disabled, unauthorized or unschedulable targets individually. Continue eligible targets, hide inaccessible job details and explain when none starts. Never substitute a privileged identity.
- A cancelled queue entry counts as terminal for tracking. If nothing ran, skip the callback. Preserve outstanding work when visible history expires.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** Every job type, including Freestyle and Pipeline, must expose Webhooks to Item/Read users. Enforce 20 hooks per job including disabled hooks across all entry points.
- **FR-02** Item/Configure must allow creation, editing, enabling, disabling, deletion, secret regeneration and Take ownership. Show the owner prominently. Maintain a stable random unique hook ID and URL, name, preset, enabled state, events, optional ref glob, mappings, additional full job names and optional callback.
- **FR-03** Generate a distinct secret and offer one-time copy on creation or rotation. Invalidate the previous secret immediately. Allow a supplied GitLab token. Protect stored secrets and never return them in listings, audit entries or delivery details.
- **FR-04** The creator owns the hook until a configurator explicitly takes ownership. Edits preserve identity. Record creator, last editor, times and a reader-visible history of creation, changed field names, rotations and transfers.
- **FR-05** Treat the secret as delegated authority for the configured operation only. Resolve and schedule each distinct target, including the source job, under the current owner's identity. Require current Build Now rights on each at scheduling and execution. Enforce the same limits on credentials and downstream actions. Reject forged ownership or identity changes through imports. Require editors to have build rights for targets whose execution they add or change.
- **FR-06** Accept external POSTs at `https://<jenkins>/webhook/<hook-id>/` without a Jenkins login or form token. Limit this exception to delivery submission. Accept JSON up to 5 MB and GitHub form submissions containing JSON in `payload`. Verify proof against the original body before decoding. Use these preset rules.

| Preset | Proof header | Event source | Delivery ID header | Ref source |
| --- | --- | --- | --- | --- |
| GitHub | X-Hub-Signature-256 | X-GitHub-Event | X-GitHub-Delivery | $.ref |
| GitLab | X-Gitlab-Token | X-Gitlab-Event | X-Gitlab-Event-UUID | $.object_attributes.target_branch for merge requests, otherwise $.ref |
| Bitbucket Cloud | X-Hub-Signature | X-Event-Key | X-Request-UUID | $.push.changes[0].new.name |
| Generic | X-Jenkins-Signature | $.event, default trigger | X-Jenkins-Delivery | $.ref |

- **FR-07** GitLab requires the matching token. Other presets require `sha256=` followed by the hexadecimal HMAC-SHA256 of the raw body using the hook secret. Unknown IDs return 404. Missing or incorrect proof returns 403 and records rejected even if disabled.
- **FR-08** Persist authenticated submissions and promptly return 202 with `{"delivery":"<id>"}`, generating an ID when absent. Process asynchronously. Authenticated disabled hooks record disabled and start nothing. Recheck enabled state before dispatch.
- **FR-09** Within each hook's retained history and outstanding work, only the first authenticated submission per ID may trigger builds, including concurrent retries and restarts. Record duplicates separately without builds or callbacks. Rejected attempts cannot reserve IDs.
- **FR-10** Offer provider event multi-select including GitHub push, pull_request, release and workflow_dispatch, GitLab Push Hook, Merge Request Hook and Tag Push Hook, and Bitbucket Cloud repo:push and pullrequest:created. Allow Generic free-text events. Require an exact selected event and, if configured, a case-sensitive whole-ref glob match. Explain mismatches.
- **FR-11** Offer editable BRANCH, GIT_SHA and SENDER defaults per preset. Support parameter rows using JSONPath root `$`, field `.name`, index `[n]` and quoted field `['name']` only. Map scalar values, truncate to 4 KB without splitting characters and report truncation. Query values override body mappings. Apply each job's normal parameter validation and defaults, dropping undeclared names. Reserve callback_url exclusively for results.
- **FR-12** Display “Started by webhook *name* (delivery *id*) from *source IP*” on builds including Pipeline Graph View. Track each target through completion.
- **FR-13** Choose callback_url from query, then mapping (Generic defaults to `$.callback_url`), then configured address. Skip absent destinations. Require administrator-approved HTTPS destinations including explicitly trusted internal portals, checking each redirect and blocking unapproved destinations without fallback.
- **FR-14** After all started builds finish, send one logical JSON POST containing hook ID, delivery ID, builds (job, number, result, url) and overall result under keys `hook`, `delivery`, `builds` and `result`. Use Jenkins proxy settings, follow approved redirects, time out after 10 seconds by default and retry connection failures or 5xx up to three times with increasing delays. Record destination, status or error, latency and first 4 KB of safe response text per attempt.
- **FR-15** Deliveries must retain the latest 500 submissions per hook by default across restarts. Show receive time, source IP, event, ID, pending state or outcome (triggered, filtered, duplicate, disabled, rejected), reason, visible build links and callback outcome. Expand to compare headers, query and body in original order with mapped parameters. Mask credentials, signatures and sensitive values throughout. Render submitted content as inert text.
- **FR-16** Offer Redeliver from history, command line and automation for authenticated records only. Require Item/Read and current Build Now rights for the requester on every intended target in addition to owner checks. Assign a unique `<original>-r<n>` ID, link the original and record the requester. Reuse verified inputs without requiring the old secret, repeating current enablement, filtering, mapping, authorization and callback rules.
- **FR-17** Support `list-webhooks <job>`, `create-webhook <job> --preset … --name …` (secret once), `delete-webhook <job> <hook-id>` and `redeliver-webhook <job> <delivery-id>`. Refuse ambiguous IDs. Provide secret-free listings at `job/<name>/webhooks/api/json` and equivalent expanded history at `job/<name>/webhooks/<hook-id>/deliveries/api/json?depth=1`. Apply identical permissions across interfaces.
- **FR-18** Preserve hooks through job configuration round trips including config.xml POST, update-job, Job DSL and Configuration-as-Code. Prevent copied jobs from inheriting active URLs or delegated credentials.
- **FR-19** Ship enabled by default. `jenkins.webhooks.enabled=false` must hide and suspend webhook functionality without deleting configuration. Restrict Manage Jenkins → System → Webhooks to Overall/Administer for worker count (4), history per hook (500), callback timeout (10 seconds) and destination approvals.
- **FR-20** Report deliveries per minute by outcome, acceptance latency, waiting count, time to build start and callback success rate. Background processing must hold the build queue lock no longer than ordinary scheduling.
- **FR-21** Offer Convert to webhook on legacy jobs to configurators, using the converter as owner and existing token as Generic secret. Preserve legacy behavior through at least the 2028 LTS. Update remote-trigger help and documentation with signing guidance and include a Generic curl example using a secret placeholder.

### Key Entities

- **Hook** belongs to one job and connects a provider, delegated owner, secret, rules, destinations and change history.
- **Delivery** records one arrival or manual replay, its external ID, original request, decision, parameters, requester where applicable and related builds. Separate arrivals may share an external ID.
- **Build outcome** links a delivery to a target, scheduling decision and eventual run result.
- **Callback** groups attempts to report a single delivery's combined result.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At 50 deliveries per second per controller, 99% of accepted submissions receive acknowledgement within 200 ms.
- **SC-02** Design partners observe a median push-to-build-start time under five seconds.
- **SC-03** Across all four presets, concurrent and post-restart retries within retention produce zero extra builds per target. Invalid proof and denied permissions produce zero unauthorized builds.
- **SC-04** In partner walkthroughs, a developer at each of the four partners can identify a filtered delivery and explain its cause without administrator help or extra logging.
- **SC-05** Six months after LTS, webhook support ticket volume falls at least 50% against the preceding comparable six-month baseline. Within one year of LTS, 40% of jobs using legacy remote triggers at launch have converted.
- **SC-06** In controlled multi-job trials, every reachable approved portal receives all completed build results together, including after temporary failures within the retry allowance.

## Assumptions

- G2 and G3 take precedence over unrestricted reader replay and verbatim disclosure in PRD FR-22/23. Readers retain diagnostics with redactions. Possession of a secret delegates only the owner's authorized scope. Query overrides are outside body signatures, so senders must use HTTPS and jobs must validate allowable values.
- Destination approval applies to configured and sender-selected addresses alike. This adds an administrative safeguard to the PRD. Overall result uses the worst Jenkins result among runs. Skipped targets are explained separately. A delivery with no eligible target is rejected.
- A missing ID cannot correlate retries. Deduplication ends after eviction and completion. Authenticated disabled and filtered IDs count. Manual replay is intentional new work. Glob `*` spans slashes and `?` matches one character. Empty event selections are invalid.
- Include the Generic example now. Defer sample sending, dedicated Bitbucket Data Center support (document Generic where compatible), NDJSON export, folder hooks and per-hook rate limits. Exclude SCM discovery, polling changes, forge status reporting and notifications for unrelated builds.
- Delivery requires no new runtime library or plugin. Pipeline Graph View attribution depends on coordination with Pipeline UX. Target first weekly is 23 February 2027 and LTS baseline is June 2027.
