# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: `001-inbound-webhook-triggers`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Inbound Webhook Triggers (v1.3): give every job a first-class webhook URL that GitHub, GitLab, Bitbucket or any internal tool can call, with a per-hook secret, event filtering, payload-to-parameter mapping, delivery history, duplicate protection and a result callback to the caller."

## Overview

Every job can have up to 20 *hooks*. A hook has its own URL and secret. A sender (a forge or an internal tool) posts a signed delivery to that URL. Jenkins authenticates it, filters it, maps the payload to build parameters, starts the hook's job and any "also start" jobs, records everything in a per-hook delivery history that people who work on the job can read, and optionally posts the combined result back to the sender.

Security principle for the whole feature (goal G3): **a webhook must never let anyone cause a build that they could not cause themselves with Build Now.** Where the product description left a gap that would break this principle, this spec closes it; those decisions are listed under *Assumptions & Decisions* and marked **[Security decision]**.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a hook and get builds from pushes (Priority: P1)

A job owner opens **Webhooks → Add webhook** on a job, picks a provider preset (GitHub, GitLab, Bitbucket Cloud, Generic), selects events, and receives a URL and a one-time secret. After pasting both into the provider, the next matching delivery starts a build.

**Why this priority**: This is the core value: one URL, one secret, builds start.

**Independent Test**: Create a GitHub hook for `push`, send a correctly signed `push` delivery; a build starts and the sender receives `202` with a delivery ID.

**Acceptance Scenarios**:

1. **Given** a job owner on a job, **When** they create a hook, **Then** the hook has a random ID in its URL, the secret is shown exactly once with a copy button, and later views of the hook never show it.
2. **Given** an enabled GitHub hook for `push`, **When** a delivery arrives with a valid signature over the raw body, **Then** the response is `202` with `{"delivery": "<id>"}` and the delivery is processed in the background.
3. **Given** a delivery with a missing or wrong secret, **When** it arrives, **Then** the response is `403`, no build starts, and the attempt is recorded as `rejected`.
4. **Given** an unknown hook ID, **When** a delivery arrives, **Then** the response is `404`.
5. **Given** a disabled hook, **When** a delivery arrives with a valid secret, **Then** the response is `202` and the delivery is recorded as `disabled` and starts nothing.
6. **Given** a GitLab hook, **When** the job owner creates it, **Then** they may paste their own secret instead of a generated one; for all presets they may regenerate the secret, which immediately invalidates the old one.

---

### User Story 2 - Filter events and map the payload to parameters (Priority: P1)

A job owner restricts a hook to chosen events and an optional ref pattern, and maps payload fields (by JSONPath) to build parameters, for example the pushed branch to `BRANCH` and the commit to `GIT_SHA`. Callers may also pass parameters in the URL query string, which take precedence over mapped values.

**Why this priority**: Without filtering and mapping, builds start for the wrong events or with the wrong inputs.

**Independent Test**: Send a `push` for `refs/heads/feature/x` to a hook limited to `refs/heads/main`; nothing builds and the reason is recorded. Send one for `main`; a build starts with `BRANCH` and `GIT_SHA` filled in.

**Acceptance Scenarios**:

1. **Given** a hook that reacts only to `push`, **When** a `pull_request` delivery arrives, **Then** it is recorded as `filtered` with the reason.
2. **Given** a ref pattern `refs/heads/main`, **When** a delivery for `refs/heads/feature/x` arrives, **Then** it is recorded as `filtered` with the reason "ref `refs/heads/feature/x` does not match `refs/heads/main`".
3. **Given** a mapping `BRANCH ← $.ref`, **When** a delivery starts a build, **Then** the build receives the value from the body; a mapped value longer than 4 KB is truncated to 4 KB.
4. **Given** the URL `/webhook/<id>/?ENV=prod-eu` and a mapping that also yields `ENV`, **When** the delivery is processed, **Then** the query-string value wins.
5. **Given** a Generic hook, **When** the body has no `event` field, **Then** the event is treated as `trigger`.
6. **Given** a mapping whose path matches nothing, **When** the delivery is processed, **Then** the parameter is left unset (job default applies) and the delivery record shows that it was unresolved.

---

### User Story 3 - Developers debug and redeliver (Priority: P1)

Anyone with read access to a job opens its **Deliveries** tab and sees, per hook, the last deliveries with time, source IP, event, delivery ID, outcome, builds started and callback outcome. Expanding one shows the request as received next to the parameters Jenkins mapped. A developer who is allowed to build the job can **Redeliver** it after fixing the pipeline.

**Why this priority**: Opaque failures ("GitHub says delivered, Jenkins did nothing") drive the support load this feature exists to remove (G4).

**Independent Test**: Send a filtered delivery; a read-only user sees the reason and the raw request without an administrator's help; a user with build permission redelivers it as a new delivery.

**Acceptance Scenarios**:

1. **Given** deliveries of every outcome, **When** a user with Read on the job opens Deliveries, **Then** they see outcomes `triggered`, `filtered`, `duplicate`, `disabled`, `rejected`, and for filtered ones the human-readable reason.
2. **Given** an expanded delivery, **Then** it shows the query string, the body and the request headers as received, side by side with the mapped parameters. **[Security decision]** Headers that carry the hook's credential (`X-Gitlab-Token`) or a signature (`X-Hub-Signature-256`, `X-Hub-Signature`, `X-Jenkins-Signature`) are shown as `[redacted]` and are not returned by the UI, CLI or API, because Read-level users could otherwise replay or forge deliveries.
3. **Given** a user with Read but without Build on the job, **When** they view a delivery, **Then** there is no Redeliver action, and a redeliver request through the UI, CLI or API is refused. **[Security decision]** (the product description let any viewer redeliver, which would let a read-only user start builds as the hook owner).
4. **Given** a user with Build on the hook's job, **When** they redeliver, **Then** the stored delivery is re-run through filtering, mapping and starting as a new delivery whose ID is `<original>-r<n>` and which references the original; the secret check is not repeated. The builds run as the hook owner, and the redelivering user is recorded on the new delivery.
5. **Given** a hook with more deliveries than the history size (default 500), **Then** only the most recent are listed and older ones are removed.
6. **Given** a controller restart, **Then** the delivery history is still present.

---

### User Story 4 - One delivery starts several jobs (Priority: P2)

A job owner lists other jobs by full name under **Also start**. One delivery starts the hook's own job and each listed job, each with the mapped parameters it defines (others are dropped).

**Why this priority**: Monorepo users (Halden) need this; it is separable from the basic flow.

**Independent Test**: A hook with three also-start jobs receives one delivery; four builds start with the same `BRANCH` and `GIT_SHA`.

**Acceptance Scenarios**:

1. **Given** a hook with also-start jobs, **When** a delivery is triggered, **Then** every job whose start is permitted gets a build and the delivery lists all started builds with links.
2. **Given** an also-start job that does not exist, is not visible to the owner, or that the owner may not build, **When** the delivery runs, **Then** that job is skipped, the other jobs still start, and the delivery record names the skipped job with a generic "not found or not permitted" reason (existence is not revealed beyond what the viewer may see).
3. **Given** a person editing the hook, **When** they add a job to the also-start list that they themselves may not build, **Then** the edit is refused. **[Security decision]**

---

### User Story 5 - Team-owned hooks run as a stable owner (Priority: P2)

Builds started by a hook run with the identity and permissions of the hook's **owner** (its creator). Any user with Configure on the job can edit events, ref pattern, mapping, also-start list and callback without changing the owner, so hooks keep working when the creator is away. **Take ownership** makes the current user the owner.

**Why this priority**: Required for continuity (story 4 in the product description) and defines the security boundary.

**Independent Test**: User A creates a hook; user B edits its filter; a delivery still builds as A. B clicks Take ownership; subsequent builds run as B.

**Acceptance Scenarios**:

1. **Given** a hook owned by A, **When** B (Configure) edits the filter, **Then** the owner stays A and the change is logged on the hook page.
2. **Given** a delivery, **When** builds start, **Then** they run with the owner's permissions and show a cause "Started by webhook *name* (delivery *id*) from *source IP*".
3. **Given** the owner no longer holds Build permission on a job (or the user no longer exists or is disabled), **When** a delivery runs, **Then** no build starts for that job and the delivery records the reason; it never falls back to a different identity. **[Security decision]** Permission is checked at delivery time, not only at hook creation.
4. **Given** a user who lacks Build permission on the hook's job, **When** they try to Take ownership, **Then** it is refused. **[Security decision]**
5. **Given** any save of a hook (UI, CLI, `config.xml` POST, Job DSL, Configuration-as-Code), **When** the saved owner differs from the current stored owner and is not the saving user taking ownership, **Then** the save is rejected or the owner is left unchanged. No one can designate a different user as owner. **[Security decision]**
6. **Given** a change that could widen what runs as the owner (adding an also-start job, changing the callback URL or the mapping), **When** a non-owner makes it, **Then** the change is recorded in the hook's activity log with who made it and which fields changed.

---

### User Story 6 - Result callback to the sender (Priority: P2)

When all builds started by a delivery are complete, Jenkins posts one JSON result `{hook, delivery, builds:[{job, number, result, url}], result}` to the delivery's callback URL: the one supplied by the delivery (mapped `callback_url` or `callback_url` query parameter), otherwise the hook's configured URL. The outcome (status, latency, first 4 KB of the response body) is stored on the delivery and shown in the Deliveries tab.

**Why this priority**: Lets deploy portals and alerting tools learn the result (G5).

**Independent Test**: Post a Generic delivery containing a `callback_url`; after the build finishes, a test receiver gets exactly one result `POST`, and its response is visible on the delivery.

**Acceptance Scenarios**:

1. **Given** a delivery that started two builds, **When** both complete, **Then** exactly one callback is sent, listing both.
2. **Given** a callback target answering `503` or unreachable, **When** sending, **Then** it is retried 3 times with back-off; each 5xx/connection failure is retried, a 4xx is not; the final outcome is stored.
3. **Given** callback requests, **Then** they use the controller's configured proxy settings, follow redirects, and time out after 10 seconds (administrator-configurable).
4. **Given** no callback URL anywhere, **Then** no callback is sent and none is recorded.
5. **[Security decision]** **Given** a delivery-supplied callback URL, **When** it is not `http`/`https`, or its scheme, host and port differ from the hook's configured callback URL (or the hook has none configured), **Then** it is not used: the callback falls back to the hook's configured URL (or is skipped) and the delivery records why. The same origin rule applies to every redirect hop. This keeps a sender (or anyone replaying a captured body with a changed query string) from using Jenkins to probe internal services and reading the answers in the Deliveries tab.
6. **Given** no build was started (filtered, duplicate, disabled, rejected), **Then** no callback is sent.

---

### User Story 7 - Retries never double-deploy (Priority: P2)

A provider retries a delivery it already sent. The repeat is recorded as `duplicate` and starts nothing.

**Why this priority**: Prevents repeated deploys (G6).

**Independent Test**: Send the same signed delivery with the same delivery ID twice, including twice concurrently; one run of builds occurs.

**Acceptance Scenarios**:

1. **Given** an accepted delivery with ID X, **When** another delivery with ID X arrives for the same hook, **Then** it is recorded as `duplicate`, starts nothing, and the sender still receives `202`.
2. **Given** two deliveries with the same ID processed at the same moment by different background workers, **Then** exactly one starts builds. **[Security decision]** (the duplicate check must be atomic).
3. **Given** a `rejected` (bad-secret) attempt carrying ID X, **When** the genuine delivery X arrives later, **Then** it is not treated as a duplicate: only accepted deliveries count. **[Security decision]**
4. **Given** a delivery with no provider ID, **Then** Jenkins generates one, so the delivery cannot be matched as a duplicate.
5. **Given** a delivery ID that has been pushed out of history by newer ones, **Then** it is no longer recognised as a duplicate (documented limit of the history size).

---

### User Story 8 - Migrate from "Trigger builds remotely" (Priority: P3)

A job that uses the old token trigger shows a banner **Convert to webhook** that creates a Generic hook using the old token as its secret and the converting user as owner. The old option remains and keeps working.

**Why this priority**: Adoption path; not needed for the core flow.

**Independent Test**: Convert a job with a token; the new hook accepts deliveries signed with the old token; the old URL still works.

**Acceptance Scenarios**:

1. **Given** a job with a remote-trigger token and a user with Configure and Build on it, **When** they convert, **Then** a Generic hook exists with owner = that user and the token as its secret, and the old trigger is untouched.
2. **Given** a conversion, **Then** the user is told the token may have been exposed in URLs and logs and offered **Regenerate secret** immediately.
3. **Given** a user without Configure, **Then** they do not see the banner.

---

### User Story 9 - Automate via CLI, REST API, and configuration as code (Priority: P3)

CLI commands `list-webhooks`, `create-webhook`, `delete-webhook`, `redeliver-webhook`; JSON endpoints listing hooks (without secrets) and listing deliveries with the same detail as the expanded UI view; hooks round-trip through job configuration import/export.

**Why this priority**: Needed for fleet management, but not for first use.

**Independent Test**: Create a hook by CLI, see the secret once, list it, fetch deliveries as JSON, delete it.

**Acceptance Scenarios**:

1. **Given** `create-webhook <job> --preset … --name …`, **Then** the secret is printed once and never again by any command or endpoint; the caller becomes owner.
2. **Given** a user with only Read, **When** they list hooks or fetch deliveries over the API, **Then** they succeed; hooks never include secrets, and delivery data applies the header redaction of Story 3.
3. **Given** a job configuration export and re-import, **Then** hooks (including the secret, stored encrypted) are preserved and the owner rule of Story 5 applies.
4. **Given** a user without Configure, **When** they call create/delete, **Then** it is refused; **When** without Build they call redeliver, **Then** it is refused.

---

### User Story 10 - Administrators tune and can disable the feature (Priority: P3)

An administrator sets the number of background workers (default 4), history size per hook (default 500) and callback timeout (default 10 s) under **Manage Jenkins → System → Webhooks**, and can switch the whole feature off at startup.

**Why this priority**: Operational control.

**Independent Test**: Start with the feature switched off: no Webhooks links, and the endpoint answers `404`.

**Acceptance Scenarios**:

1. **Given** the feature switched off at startup, **Then** the UI entry points, CLI commands, API and receiving endpoint are absent (`404`) and stored hooks are retained.
2. **Given** a non-administrator, **Then** they cannot read or change the instance-wide settings.
3. **Given** a value outside the allowed range, **Then** it is rejected with a message.

---

### Edge Cases

- **Body size**: a body over 5 MB is refused with `413` and nothing is stored beyond a `rejected` note.
- **Invalid JSON** from an authenticated sender: recorded with an explanatory outcome (`filtered`, reason "body is not valid JSON") and `202` is still returned; the raw body is retained for debugging.
- **GitHub form-encoded body** (`payload=`): the signature is verified over the exact raw body; the JSON is taken from the `payload` field.
- **Signature comparison** must not reveal how much of a secret matched (constant-time comparison); wrong-format signature headers are `403`, not an error.
- **Flooding**: **[Security decision]** `rejected` and unknown-hook attempts come from unauthenticated callers, so they must not push real deliveries out of history; rejected records are kept in a small separate bounded set per hook (default 50), and body content of rejected requests is not stored.
- **Queue full**: when the background queue (10,000 deliveries) is full, the sender receives `503` with a retry hint, the delivery is not counted as accepted (so a retry is not a duplicate), and the attempt is visible to administrators in metrics.
- **Deleted or renamed job / hook**: deliveries to a deleted hook give `404`; in-flight deliveries for it are dropped and logged; a renamed job keeps its hooks and history.
- **Hook edited while a delivery is queued**: the delivery is processed with the hook's settings at processing time; owner is re-resolved at that time.
- **Hook limit**: a 21st hook on a job is refused.
- **Restart during processing**: deliveries stored as `received` but not finished are completed or marked as interrupted after restart, never silently lost and never started twice.
- **Callback for builds that never finish** (aborted, controller restarted): aborted builds count as completed with result `ABORTED`; the callback is still sent once.
- **Parameters not defined by a target job** are dropped; parameters supplied in the query string cannot reach jobs that do not define them.
- **Sensitive payloads**: bodies are visible to every user with Read on the job; this is documented on the hook page so owners know not to send secrets in payloads.
- **Query string is not covered by the signature** in any preset; this is documented, and its consequences are limited by the callback-origin rule and by redaction of signatures.

## Requirements *(mandatory)*

### Functional Requirements

**Hooks**

- **FR-001**: Every job type MUST offer a **Webhooks** page, with up to 20 hooks per job.
- **FR-002**: A hook MUST have a name, a random unguessable ID forming part of its URL, a preset (GitHub, GitLab, Bitbucket Cloud, Generic), a secret, selected events, an optional ref pattern, a parameter mapping, an also-start list, an optional callback URL, and an enabled switch.
- **FR-003**: The secret MUST be generated at creation and shown exactly once; Regenerate secret MUST replace it and invalidate the old one at once. GitLab hooks MUST also allow a user-supplied secret. Secrets MUST be stored encrypted and MUST NOT appear in any view, log, API or export other than the one-time display (and the encrypted configuration).
- **FR-004**: The hook page MUST show the owner at the top. Builds MUST run as the owner (see FR-040–FR-043).
- **FR-005**: Also-start jobs MUST be referenced by full name and started by the same delivery; each receives only the mapped parameters it defines.
- **FR-006**: The system MUST keep an activity log per hook: created, edited (with the names of fields changed and who), secret regenerated, ownership taken. It MUST be visible to users with Read on the job.

**Receiving**

- **FR-010**: The system MUST accept deliveries by `POST` to the hook URL with a JSON or GitHub form-encoded body, up to 5 MB.
- **FR-011**: A delivery MUST be accepted only if it carries the hook's secret in the preset's form: GitHub `X-Hub-Signature-256` (`sha256=` HMAC of raw body), Bitbucket Cloud `X-Hub-Signature` (same), GitLab `X-Gitlab-Token` (the secret), Generic `X-Jenkins-Signature` (same HMAC). Comparison MUST be constant-time.
- **FR-012**: The event type MUST come from `X-GitHub-Event`, `X-Gitlab-Event` or `X-Event-Key`; for Generic from the body's `event` field (default `trigger`).
- **FR-013**: The system MUST answer `202` with `{"delivery": "<id>"}` once a delivery is accepted and process it in the background. `404` for unknown hook, `403` for bad secret, `413` for oversize, `503` when the queue is full. A disabled hook answers `202`.
- **FR-014**: Build parameters MUST also be accepted from the query string and take precedence over mapped values.
- **FR-015**: The delivery ID MUST be the provider's own (`X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, `X-Request-UUID`, `X-Jenkins-Delivery`), else generated.
- **FR-016**: The receiving endpoint MUST work without a login session or CSRF token (the secret is the credential) and MUST NOT disclose anything about jobs or users to unauthenticated callers beyond the status codes above.
- **FR-017**: The receiver MUST answer within 200 ms at the 99th percentile at 50 deliveries per second per controller.

**Filtering and mapping**

- **FR-020**: Events MUST be selectable per preset (Generic: free text); a delivery whose event is not selected is `filtered`.
- **FR-021**: A glob ref pattern MUST be matched against the ref the preset extracts (`$.ref`; GitLab merge request `$.object_attributes.target_branch`; Bitbucket `$.push.changes[0].new.name`; Generic `$.ref`).
- **FR-022**: Mapping rows *parameter ← JSONPath* MUST support the subset `$`, `.name`, `[n]`, `['name']`; presets provide defaults (`BRANCH`, `GIT_SHA`, `SENDER`); values are truncated to 4 KB. An unsupported path expression MUST be rejected when the hook is saved.
- **FR-023**: `callback_url` is a reserved mapping target (default `$.callback_url` for Generic), subject to FR-034.
- **FR-024**: Every `filtered` outcome MUST record a specific reason.

**Duplicates**

- **FR-025**: A delivery whose ID matches an earlier *accepted* delivery in the hook's history MUST be recorded as `duplicate` and start nothing; the check MUST be atomic across parallel workers.

**Callbacks**

- **FR-030**: Once every build started by a delivery has completed, exactly one callback MUST be sent with `{hook, delivery, builds:[{job, number, result, url}], result}`.
- **FR-031**: The URL MUST be chosen per the callback rules of Story 6 (delivery-supplied, else configured).
- **FR-032**: Callbacks MUST use the controller proxy settings, follow redirects, time out at 10 s by default, and retry 3 times with back-off on 5xx or connection errors.
- **FR-033**: The status code, latency and first 4 KB of response body MUST be stored on the delivery and shown in the Deliveries tab.
- **FR-034**: Delivery-supplied callback URLs MUST be `http(s)` and same-origin with the hook's configured callback URL; redirects MUST obey the same rule; otherwise the configured URL is used or no callback is sent, with the reason recorded.

**Deliveries tab, redelivery**

- **FR-035**: The Deliveries tab MUST list, per hook, the last N (default 500) deliveries: time, source IP, event, delivery ID, outcome, builds (linked), callback outcome.
- **FR-036**: Expanding a delivery MUST show headers, query string and body as received (with credential/signature headers redacted per Story 3) beside the mapped parameters.
- **FR-037**: Redeliver MUST require Build permission on the hook's job, run through filtering, mapping and starting as a new delivery `<original>-r<n>` that references the original and records who requested it, and MUST NOT repeat the secret check. Redelivery MUST be subject to the same owner checks as any delivery. Redelivery of a `rejected` delivery MUST NOT be offered.
- **FR-038**: Delivery history MUST survive restarts; per-hook history size and rejected-record cap MUST be enforced.

**Identity and permissions**

- **FR-040**: Receiving runs unauthenticated; all later processing MUST resolve jobs and start builds as the hook owner, and builds MUST run with the owner's authentication.
- **FR-041**: For each target job, the owner MUST hold Item/Build (and be able to see the job) at delivery time; otherwise that job is skipped and the reason recorded.
- **FR-042**: Editing by another Configure user MUST NOT change the owner. Take ownership MUST require Build on the hook's job. No input path (UI, CLI, REST, config import, DSL, CasC) may set the owner to anyone but the acting user.
- **FR-043**: Adding to the also-start list MUST require that the editing user can build the added job.
- **FR-044**: Permission matrix: Read — see Webhooks, hook pages (no secret), activity log, Deliveries, deliveries API. Configure — create, edit, enable/disable, delete, regenerate secret, take ownership (also Build). Build — Redeliver. Administer — instance-wide settings. Any caller with the secret — send a delivery.

**CLI, API, configuration**

- **FR-050**: Provide `list-webhooks`, `create-webhook` (prints secret once), `delete-webhook`, `redeliver-webhook`, honouring FR-044.
- **FR-051**: Provide JSON listings of hooks (without secrets) and of deliveries (same detail as FR-036, with redaction).
- **FR-052**: Hooks MUST be part of the job configuration so import/export and configuration-as-code round-trip them (subject to FR-042).

**Administration, rollout, observability**

- **FR-060**: Administrators MUST be able to set worker count, history size per hook and callback timeout, with range validation. The background queue is bounded at 10,000.
- **FR-061**: A startup switch MUST hide and disable the whole feature.
- **FR-062**: Jobs using the remote-trigger token MUST show a **Convert to webhook** banner per Story 8; the old trigger MUST keep working. Help text for the old trigger MUST point to Webhooks.
- **FR-063**: Background processing MUST NOT hold the build queue lock longer than scheduling an ordinary build does.
- **FR-064**: The system MUST expose metrics: deliveries per minute by outcome, receiver latency, background queue depth, delivery-to-build-start time, callback success rate.
- **FR-065**: The build's "started by" cause MUST read "Started by webhook *name* (delivery *id*) from *source IP*" and render in the build and pipeline views.
- **FR-066**: No new third-party dependency is introduced.

### Key Entities

- **Hook**: id, name, preset, secret (encrypted), owner, events, ref pattern, mappings, also-start list, callback URL, enabled, created/edited by and when, activity log.
- **Delivery**: id, hook, received time, source IP, headers (credential headers redacted on read), query, body, event, outcome with reason, mapped parameters, started builds (and skipped jobs with reasons), callback result (URL, status, latency, response excerpt), redelivery reference and requester.
- **Webhook cause**: marks a build as started by a webhook and carries the owner identity under which it runs.
- **Instance settings**: workers, history size, callback timeout.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A job owner can create a hook and get a first build from a correctly configured sender in under 5 minutes.
- **SC-002**: 100% of deliveries without a valid secret start zero builds.
- **SC-003**: In a permission test matrix (Read-only, Build, Configure-without-Build, Administer, removed/disabled owner) no actor causes a build that they could not start with Build Now; every attempt that would is refused or skipped and recorded.
- **SC-004**: A developer with only Read access can determine why a delivery did not build from the Deliveries tab alone in under 2 minutes, with no administrator action.
- **SC-005**: Resending the same delivery ID any number of times, including concurrently, starts builds exactly once.
- **SC-006**: The sender receives its response within 200 ms for 99% of deliveries at 50 deliveries per second.
- **SC-007**: Delivery to build start has a median under 5 seconds for design partners.
- **SC-008**: 100% of callbacks for started builds are delivered once on the first success or reported with their failure within the retry limits; none are sent for deliveries that started no builds.
- **SC-009**: No secret or signature value appears in any screen, API response, log, or export available to a user other than the one-time secret display.
- **SC-010**: Six months after the LTS baseline, tickets tagged `triggers/webhook` are down 50%; within a year 40% of jobs using remote-trigger tokens are converted.

## Assumptions & Decisions

- **Scope**: Multibranch and Organization Folder branch discovery, forge-specific status APIs, outbound notifications for non-webhook builds, and removal of the old remote-trigger option are out of scope. Folder-level hooks, per-hook rate limits and forge status reporting are future work.
- **Open questions from the product description, resolved**: (1) a ready-made `curl` example on Generic hook pages is **included** as a help text only; (2) **Send sample delivery** is **not** in this release; (3) Bitbucket Data Center is documented as Generic in this release; (4) NDJSON history export is **not** in this release.
- **[Security decision] Redeliver needs Build**, not Read, because redelivery runs builds as the owner.
- **[Security decision] Owner cannot be set to another person** through any path; Take ownership requires Build.
- **[Security decision] Owner permission is re-checked per delivery and per target job**; failure skips the job, never substitutes another identity.
- **[Security decision] Credential and signature headers are redacted** in stored-view output for Read users; the raw signature is kept internally only as long as needed for redelivery bookkeeping (redelivery skips the secret check, so it need not be retained at all and is not).
- **[Security decision] Callback URL origin rule** (FR-034) prevents delivery-controlled requests to arbitrary hosts. A hook that wants per-request callback paths configures the portal's base URL once. Administrators may later add network restrictions; none are required here.
- **[Security decision] Duplicate detection counts only accepted deliveries** and is atomic; rejected and unknown-hook traffic cannot poison IDs or evict history.
- **Imported/converted secrets**: tokens converted from "Trigger builds remotely" are accepted as secrets for seamless migration; because they may already be exposed, regeneration is prompted.
- **Ordering**: deliveries may be processed in parallel with no ordering guarantee across deliveries.
- **History retention**: the history cap is count-based; no age-based expiry.
- **Concurrency of builds**: this feature uses ordinary job concurrency rules; a delivery does not cancel or queue-collapse beyond what the job already does.
- **Failure notices to sender**: because processing is asynchronous, the sender learns the outcome only through the callback; the `202` means "accepted", not "built".
- **Dependencies**: the pipeline build view must show the webhook cause in its "started by" line; this is delivered by the Pipeline UX team and does not block this feature.
- **Timeline** (informational): feature-complete by 1 Feb 2027, code freeze 16 Feb 2027, first weekly 23 Feb 2027, LTS baseline June 2027.
