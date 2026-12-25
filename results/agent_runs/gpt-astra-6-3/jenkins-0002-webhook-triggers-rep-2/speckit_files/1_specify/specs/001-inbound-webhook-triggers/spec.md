# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: Detached checkout, no branch hook configured  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Inbound Webhook Triggers PRD v1.3 for Jenkins core

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start a build once (Priority: P1)

A job owner connects a repository to payments-api and selects push and pull_request. The sender needs a prompt receipt even when builds wait.

**Why this priority**: A missed or repeated release can disrupt deployments.

**Independent Test**: Connect one job, send a signed push twice concurrently and compare receipts with build history.

**Acceptance Scenarios**:

1. **Given** a new GitHub hook, **When** the owner copies its URL and secret and sends a matching push, **Then** Jenkins acknowledges the delivery before waiting for capacity and starts one build as the creator.
2. **Given** two authenticated arrivals with the same ID, **When** processing overlaps or Jenkins restarts between arrivals, **Then** only the first can start work and the other shows duplicate.
3. **Given** a rotated secret, **When** the sender uses the old value, **Then** Jenkins rejects the request and starts nothing.

### User Story 2 - Route work across services (Priority: P1)

A team maintains a shared monorepo hook while its creator is away. Operations also uses distinct alert URLs to select deployment environments.

**Why this priority**: Correct routing determines which code reaches each service.

**Independent Test**: Configure a dispatcher job and three service jobs with different parameter definitions and send a main-branch event.

**Acceptance Scenarios**:

1. **Given** a teammate adds billing, ledger and reports, **When** main matches, **Then** all four authorized jobs run under the unchanged owner with only their declared branch and revision values.
2. **Given** two distinct deliveries with identical bodies, **When** their URLs override ENV with prod-eu and prod-us, **Then** each build receives its respective override.
3. **Given** a main-only filter, **When** a feature branch arrives, **Then** no job starts and history identifies the actual ref and expected pattern.

### User Story 3 - Diagnose and retry (Priority: P2)

A developer compares provider records with Jenkins and retries a failed build after fixing the Jenkinsfile.

**Why this priority**: Self-service diagnosis avoids waiting for administrator logs.

**Independent Test**: Inspect a failed delivery as a reader and retry it as a permitted builder.

**Acceptance Scenarios**:

1. **Given** a retained delivery, **When** a reader expands it after restart, **Then** the reader can compare safe request details, mapped values, decisions and accessible build links.
2. **Given** an authenticated original and a permitted developer, **When** the developer selects Redeliver, **Then** a linked attempt uses current rules without requiring the sender's secret again.
3. **Given** a rejected original or insufficient build rights, **When** retry is requested through any interface, **Then** Jenkins explains the denial and schedules nothing.

### User Story 4 - Receive the final result (Priority: P2)

A deploy portal supplies a different result address for each request.

**Why this priority**: The portal needs a definitive outcome across services.

**Independent Test**: Send a request with a callback and finish two builds at different times.

**Acceptance Scenarios**:

1. **Given** one success and one outstanding build, **When** the latter fails, **Then** the portal receives one combined failure report only after both finish.
2. **Given** a temporary server error, **When** a retry succeeds, **Then** history shows the final response and no build repeats.

### User Story 5 - Migrate and operate hooks (Priority: P3)

An administrator sets controller defaults and a maintainer converts a legacy job without interrupting existing callers.

**Why this priority**: Gradual adoption protects existing integrations.

**Independent Test**: Convert a token-enabled job and exercise both entry points.

**Acceptance Scenarios**:

1. **Given** a legacy token, **When** a maintainer converts it, **Then** a Generic hook accepts requests signed with that token and the old trigger still works.
2. **Given** a reduced history limit, **When** new records exceed it, **Then** each hook independently shows its newest records up to the limit.

### Edge Cases

- A 21st hook or invalid mapping fails validation without changing saved settings.
- An absent ref fails an active ref filter. Missing mapped fields leave job defaults intact.
- A missing, disabled or unauthorized target receives no build. Other eligible targets proceed and history explains omissions without revealing inaccessible jobs.
- If the owner loses access, Jenkins never substitutes a more privileged identity. Taking ownership restores eligibility subject to fresh checks.
- A full backlog returns a retryable refusal without consuming the delivery ID. Evicting history cannot interrupt active work or pending callbacks.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** Every job type, including Freestyle and Pipeline, must show Webhooks to Item/Read users and support up to 20 hooks including disabled ones.
- **FR-02** Item/Configure holders may create, edit, enable, disable, delete, rotate secrets and take ownership. Each hook has a name, random unique UUID, stable URL, preset, secret, owner, event selection, optional ref glob, mappings, additional job names, optional callback and enabled state.
- **FR-03** Generate a secret and show it once with Copy on creation or regeneration. Rotation immediately invalidates the previous value. GitLab permits a supplied token. Protect stored secrets and never disclose them in subsequent views, logs or listings.
- **FR-04** The creator owns the hook until Take ownership assigns the acting configurator. Edits preserve ownership. Readers see the owner at the top and dated creation, edit (changed field names), rotation and ownership entries with actors.
- **FR-05** Accept HTTPS POST at `/webhook/<hook-id>/` without a Jenkins login using JSON up to 5 MB or GitHub form data containing `payload`. Authenticate the exact received body before decoding signed content. Require the selected preset's proof only. Signatures use `sha256=` followed by the hexadecimal HMAC-SHA256 with the hook secret.

| Preset | Proof header | Event | Delivery ID header | Ref path |
|---|---|---|---|---|
| GitHub | X-Hub-Signature-256 | X-GitHub-Event | X-GitHub-Delivery | $.ref |
| GitLab | X-Gitlab-Token (secret directly) | X-Gitlab-Event | X-Gitlab-Event-UUID | $.object_attributes.target_branch or $.ref for pushes and tags |
| Bitbucket Cloud | X-Hub-Signature | X-Event-Key | X-Request-UUID | $.push.changes[0].new.name |
| Generic | X-Jenkins-Signature | $.event, default trigger | X-Jenkins-Delivery | $.ref |

- **FR-06** Record receipt before returning 202 with JSON `{"delivery":"<id>"}`. Generate an ID if absent. Process independently of build scheduling. Unknown hooks return 404. Missing or invalid proof returns 403 and records rejected for known hooks. Authenticated disabled hooks return 202 and record disabled without work.
- **FR-07** Within each hook, reserve each authenticated ID on first receipt through processing and retained history. Record later arrivals as duplicate even during simultaneous retries. Rejections cannot reserve IDs. Different hooks may use identical IDs independently.
- **FR-08** Offer preset event multi-selection including GitHub push, pull_request, release and workflow_dispatch, GitLab Push Hook, Merge Request Hook and Tag Push Hook, and Bitbucket repo:push and pullrequest:created. Generic accepts free-text event names. Require an exact selected event and, if configured, a whole-ref glob match. Record the reason for filtering.
- **FR-09** Offer editable BRANCH, GIT_SHA and SENDER defaults for each preset. Map parameter names from JSONPath using only root `$`, field `.name`, index `[n]` and quoted field `['name']`. Truncate each mapped value to 4 KB without splitting characters. Query values override body mappings for every preset. Reserve callback_url for notification, mapped by default from $.callback_url for Generic.
- **FR-10** Schedule the source and each distinct Also start full job name once. Apply each job's normal parameter validation and defaults, dropping undeclared names. Require current owner Build Now rights for each job and run as that owner throughout. Require the configurator to have build rights on targets they authorize. Show hook name, delivery ID and source IP as the cause, including in Pipeline Graph View.
- **FR-11** Once all started builds finish, send one logical JSON POST to callback_url from query, then mapping, then configured fallback in descending precedence. Include hook ID, delivery ID, builds with job, number, result and url, and overall result. Send nothing without a destination or started builds.
- **FR-12** Use controller proxy settings, follow permitted redirects, time out after 10 seconds by default and retry connection failures or 5xx up to three times with increasing delays. Record status, latency, failure reason when applicable and first 4 KB of response for readers.
- **FR-13** Deliveries must survive restart and show the latest 500 arrivals per hook by default with time, source IP, event, ID, received or final state, build links and callback outcome. Final states include triggered, filtered, duplicate, disabled and rejected. Expansion shows all headers, query, original body and mapped parameters side by side subject to the confidentiality assumption below.
- **FR-14** Show Redeliver on each row with eligibility explained. Reprocess authenticated records using current settings and permissions, skipping only the original secret check. Assign a fresh unique `<original>-r<n>` ID, link the original and record the actor. Preserve original history.
- **FR-15** Support `list-webhooks <job>`, `create-webhook <job> --preset … --name …` (print secret once), `delete-webhook <job> <hook-id>` and `redeliver-webhook <job> <delivery-id>`. Provide secret-free listings at `job/<name>/webhooks/api/json` and equivalent expanded history at `job/<name>/webhooks/<hook-id>/deliveries/api/json?depth=1`. Apply identical access rules to UI, CLI and remote operations including redelivery.
- **FR-16** Preserve hook settings and protected secrets through job config.xml round trips, update-job, configuration POST, Job DSL and Configuration as Code. Enforce ownership and configuration rules on import.
- **FR-17** Ship enabled in core. Setting `jenkins.webhooks.enabled=false` hides Webhooks and stops new webhook work. Only Overall/Administer may change workers (4), history per hook (500) and callback timeout (10 seconds) under Manage Jenkins → System → Webhooks.
- **FR-18** Offer Convert to webhook on legacy remote-trigger jobs to configurators. Reuse the token as a Generic secret with the converter as owner. Preserve legacy operation through at least the 2028 LTS. Update remote-trigger help and documentation with migration and signing instructions and a Generic curl example using a placeholder secret.
- **FR-19** Report deliveries per minute by outcome, acceptance latency, pending depth, receipt-to-build-start delay and callback success rate. Support 10,000 pending deliveries without extending exclusive queue access beyond ordinary scheduling.

### Key Entities

- **Hook** belongs to one job and binds sender authentication, routing, ownership and change history.
- **Delivery** represents one arrival or manual retry with request evidence, decision, mapped inputs, linked builds and optional callback outcome. Multiple arrivals can share a provider ID.
- **Build result** identifies one target run and its final disposition. The combined report belongs to the delivery.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At 50 deliveries per second per controller, 99% of accepted senders receive acknowledgement within 200 ms.
- **SC-02** Design partners see median push-to-build-start time below five seconds.
- **SC-03** In acceptance trials across all four presets, zero unauthenticated or unauthorized builds start and repeated retained IDs produce zero extra builds per target.
- **SC-04** A developer at each design partner can identify a filtered event and explain the mismatch without administrator logs during beta.
- **SC-05** Monthly webhook support tickets fall at least 50% six months after LTS against the preceding 12-month monthly average. At least 40% of legacy-trigger jobs at LTS adopt hooks within one year.

## Assumptions

- Build Now parity takes precedence over unrestricted reader retries in PRD FR-23. Readers can inspect attempts. Manual retries require Item/Build on the source and each retried target for the actor as well as the owner's rights. A secret delegates only the configured hook scope. Invalid or missing owners stop execution.
- One-time secret disclosure takes precedence over literal reproduction in FR-22. Mask authentication headers, cookies, secrets and sensitive parameters in all diagnostics, including callback excerpts. Render sender content as inert text. Restrict all callback destinations and redirects to controller-approved HTTPS destinations, including explicitly trusted internal portals.
- Malformed content returns 400, oversized content 413 and saturation 503. No starts due to target errors appear as rejected with an explanation. Missing provider IDs cannot guarantee deduplication across requests. After history eviction a completed ID may be reused. Ambiguous CLI retry IDs require selection from hook history.
- Glob matching is case-sensitive with * matching any sequence and ? one character. Missing or null values are omitted. Use the worst Jenkins result for aggregation and count cancelled queued builds as aborted. Treat 2xx as callback success.
- Include the Generic example now. Defer sample sending, separate Bitbucket Data Center support (use Generic where compatible) and NDJSON export. Folder hooks, per-hook rate limits, forge status reporting, unrelated outbound notifications and changes to SCM polling or multibranch discovery are outside scope.
- No new runtime library or plugin is required. Pipeline Graph View presentation depends on coordination with Pipeline UX. Release targets are the 23 February 2027 weekly and June 2027 LTS.
