# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: `001-inbound-webhook-triggers`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Inbound Webhook Triggers' v1.3: give every job a first-class webhook URL that GitHub, GitLab, Bitbucket Cloud or any internal tool can call, with a per-hook secret, event filtering, payload-to-parameter mapping, triggering of additional jobs, a delivery history developers can inspect and redeliver from, and a result callback to the caller, replacing the deprecated 'Trigger builds remotely' token and provider-specific webhook plugins."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a repository to a job with one URL and one secret (Priority: P1)

A job owner opens **Webhooks → Add webhook** on the job `payments-api`, picks the **GitHub** preset, selects the `push` and `pull_request` events, and copies the hook URL and the generated secret into the repository's webhook settings. The next push starts a build of `payments-api`. The same works for GitLab, Bitbucket Cloud and a **Generic** preset for internal tools.

**Why this priority**: This is the core value (goals G1 and G2). Without an authenticated endpoint that starts builds, nothing else in the feature matters.

**Independent Test**: Create a hook with each preset on a test job, send a correctly authenticated delivery of a selected event and confirm a build starts; send the same delivery with a wrong or missing secret and confirm no build starts.

**Acceptance Scenarios**:

1. **Given** a job with a GitHub hook selecting `push`, **When** GitHub sends a `push` delivery signed with the hook's secret, **Then** the sender immediately receives an "accepted" answer containing a delivery ID, and a build of the job starts shortly afterwards.
2. **Given** the same hook, **When** a delivery arrives with a missing or wrong signature, **Then** the sender receives a "forbidden" answer, no build starts, and the attempt is visible as `rejected` in the job's delivery history.
3. **Given** a hook URL with an ID that does not exist (or the feature is turned off), **When** anything is posted to it, **Then** the caller receives a "not found" answer and nothing is recorded against any job.
4. **Given** a disabled hook, **When** a correctly authenticated delivery arrives, **Then** the sender receives "accepted", no build starts, and the delivery is recorded as `disabled`.
5. **Given** a GitLab hook, **When** the job owner creates it, **Then** they can either use the generated secret or paste the token they chose in GitLab's UI.
6. **Given** a newly created hook, **When** the creation completes, **Then** the secret is shown exactly once with a copy button and is never shown again on any page, API response or CLI output; **Regenerate secret** produces and shows (once) a new secret and the old one stops working immediately.

---

### User Story 2 - Webhooks never let anyone do more than they could already do (Priority: P1)

A Jenkins administrator needs confidence that adding webhooks to the controller does not create a way around Jenkins permissions: no one — not the sender, not a developer who can read the job, not a teammate who can configure the job — can use a hook to start a build, use an identity, or reach a network destination they could not use themselves.

**Why this priority**: Goal G3 is a release-blocking requirement. The endpoint accepts unauthenticated network traffic and starts builds on behalf of a named user; any gap is a privilege-escalation vulnerability in core.

**Independent Test**: With a matrix of users holding different permissions, attempt each privileged action (edit a hook that someone else owns to start a job the editor cannot build, import a hook with a forged owner via job configuration XML, copy a job that has hooks, redeliver without Build permission, read secrets from the delivery history, point a callback at an unapproved host) and confirm each is refused or neutralised as specified.

**Acceptance Scenarios**:

1. **Given** user A owns a hook on job `monorepo-dispatch`, and user B holds Configure on `monorepo-dispatch` but not Build on `svc-ledger`, **When** B adds `svc-ledger` to the hook's **also start** list, **Then** the save is refused with a message naming `svc-ledger` and the missing permission.
2. **Given** user B holds Configure on the job and changes any field of A's hook that affects what the hook starts, with which values, or where results are sent, **When** B saves, **Then** B becomes the hook's owner, the change and the ownership change are recorded in the hook's history, and from then on builds are started on B's behalf.
3. **Given** a user submits job configuration (UI, configuration XML upload, CLI, or configuration-as-code) that sets a hook's owner to someone other than themselves or the existing owner, **When** it is saved, **Then** the owner is set to the submitting user (or kept unchanged if no execution-affecting field changed), never to the named third party; only Overall/Administer may assign an arbitrary owner.
4. **Given** a job with hooks, **When** a user copies the job, **Then** the copy's hooks receive new hook IDs and new secrets, are owned by the copying user, and are disabled until a job owner enables them.
5. **Given** a hook whose owner no longer exists, is disabled, or no longer holds Build on a target job, **When** a delivery arrives, **Then** no build of that job starts, and the delivery shows the specific reason (e.g. "owner `alice` lacks Build on `svc-billing`").
6. **Given** a developer with only Read on the job, **When** they view the delivery history, **Then** they can inspect every delivery but cannot redeliver it.
7. **Given** any delivery stored in history, **When** any user views it, **Then** headers that carry the secret or a credential (GitLab token header, `Authorization`, `Cookie`, signature headers, and any query parameter named `token`) are shown masked, with an indication of whether verification succeeded.

---

### User Story 3 - Map payload fields to build parameters (Priority: P1)

A job owner maps `$.ref` to the `BRANCH` parameter and `$.head_commit.id` to `GIT_SHA` so the Pipeline builds exactly what was pushed. Presets pre-fill sensible defaults (`BRANCH`, `GIT_SHA`, `SENDER`).

**Why this priority**: Without parameters, most real pipelines cannot use the hook; it is what users adopt the Generic Webhook Trigger plugin for today.

**Independent Test**: Configure a mapping on a parameterized job, send a delivery, and confirm the started build's parameters equal the values at the mapped paths.

**Acceptance Scenarios**:

1. **Given** a mapping `BRANCH ← $.ref` and `GIT_SHA ← $.head_commit.id`, **When** a push delivery with `ref = refs/heads/main` arrives, **Then** the build is started with `BRANCH=refs/heads/main` and the pushed commit ID.
2. **Given** a mapping whose path does not exist in the payload, **When** a delivery arrives, **Then** the parameter takes the job's default value and the delivery record notes that the path was not found.
3. **Given** a mapped value longer than 4 KB, **When** it is mapped, **Then** it is truncated to 4 KB and the delivery record notes the truncation.
4. **Given** a mapped parameter the job does not define, **When** the build starts, **Then** that parameter is dropped, as with any parameterized build today.

---

### User Story 4 - Filter by event and ref (Priority: P2)

A job owner restricts a hook to selected event types and an optional ref glob (e.g. `refs/heads/main`) so that only relevant deliveries start builds.

**Why this priority**: Without filtering, every push to every branch builds; this is needed for production use but a hook is still useful without it.

**Independent Test**: Send deliveries with matching and non-matching events/refs and confirm only matching ones start builds while others are recorded as `filtered` with a reason.

**Acceptance Scenarios**:

1. **Given** a hook with ref pattern `refs/heads/main`, **When** a push to `refs/heads/feature/x` arrives, **Then** no build starts and the delivery is `filtered` with the reason "ref `refs/heads/feature/x` does not match `refs/heads/main`".
2. **Given** a GitHub hook selecting only `push`, **When** an `issues` delivery arrives, **Then** it is `filtered` with the reason "event `issues` not selected".
3. **Given** a Generic hook selecting `deploy`, **When** a body without an `event` field arrives, **Then** the event is treated as `trigger` and the delivery is `filtered`.

---

### User Story 5 - Debug deliveries without an administrator (Priority: P2)

A developer opens the job's **Deliveries** tab, sees "filtered: ref `refs/heads/feature/x` does not match `refs/heads/main`", expands the delivery to compare headers and body with what the provider shows, and asks the job owner to fix the filter.

**Why this priority**: Goal G4 and the main driver of today's support tickets (median 3.1 days to resolve).

**Independent Test**: Send triggered, filtered, duplicate, disabled and rejected deliveries; confirm a Read-only user sees each with its outcome, reason, builds and callback outcome, and can expand accepted deliveries to see headers (with secrets masked), query string, body and mapped parameters.

**Acceptance Scenarios**:

1. **Given** a job with hooks, **When** a user with Read on the job opens the Deliveries tab, **Then** they see per hook the most recent deliveries (up to the configured history size, default 500) with time, source IP, event, delivery ID, outcome, reason, builds started (linked) and callback outcome.
2. **Given** an accepted delivery, **When** the user expands it, **Then** they see the request headers as received (credential-bearing values masked), the query string and the body, next to the parameters that were mapped from it.
3. **Given** a rejected delivery, **When** the user expands it, **Then** they see time, source IP, the header names, the reason for rejection, and body size — but not the body content.
4. **Given** the controller restarts, **When** the user reopens the Deliveries tab, **Then** the history is unchanged.
5. **Given** the same information, **When** retrieved through the REST API with Read permission, **Then** it matches what the UI shows, including masking.

---

### User Story 6 - Redeliver after a fix (Priority: P2)

After fixing a typo in the Jenkinsfile, a developer with Build permission clicks **Redeliver** on the delivery that produced a failed build instead of pushing an empty commit.

**Why this priority**: Saves round-trips to the provider's admin and empty commits; secondary to receiving and debugging.

**Independent Test**: Redeliver a stored delivery as a user with Build on the job and confirm a new delivery referencing the original is processed against the hook's current configuration; confirm a Read-only user cannot redeliver.

**Acceptance Scenarios**:

1. **Given** a stored accepted delivery `abc`, **When** a user holding Build on the job clicks **Redeliver**, **Then** a new delivery `abc-r1` that references `abc` is filtered, mapped and starts builds using the hook's current configuration, and is attributed to the redelivering user.
2. **Given** a hook with **also start** jobs, **When** a user redelivers, **Then** only the jobs the redelivering user can build are started; others are listed as skipped with the reason.
3. **Given** a `rejected` delivery, **When** anyone views it, **Then** no Redeliver action is offered (it never passed authentication).
4. **Given** the CLI command or REST endpoint for redelivery, **When** used, **Then** the same permission rules apply.

---

### User Story 7 - Retries never double-deploy (Priority: P2)

GitHub retries a `release` delivery because the controller was slow to answer; the release pipeline runs once.

**Why this priority**: Goal G6; a double deploy is costly, but the fast "accepted" answer already makes retries rare.

**Independent Test**: Send the same authenticated delivery (same delivery ID) twice, including concurrently, and confirm exactly one set of builds starts and the other copy is recorded as `duplicate`.

**Acceptance Scenarios**:

1. **Given** delivery `D` already accepted for a hook, **When** a delivery with the same ID arrives — whether `D` is still being processed or already finished — **Then** it is recorded as `duplicate` and starts nothing.
2. **Given** two copies of `D` arriving at the same moment, **When** both are processed, **Then** exactly one is processed normally and the other is `duplicate`.
3. **Given** `D` was accepted 3 days ago and more than 500 deliveries arrived since, **When** a copy of `D` arrives, **Then** it is still recognised as `duplicate`.

---

### User Story 8 - Start several jobs from one delivery (Priority: P3)

At Halden, one hook on `monorepo-dispatch` also starts `halden/services/svc-billing`, `svc-ledger` and `svc-reports`, each with the same `BRANCH` and `GIT_SHA`.

**Why this priority**: Important for monorepo users, but each job can also have its own hook as a fallback.

**Independent Test**: Configure an **also start** list and confirm one delivery starts the hook's job and each listed job, each with the mapped parameters it defines.

**Acceptance Scenarios**:

1. **Given** a hook with three **also start** jobs, **When** a matching delivery arrives, **Then** four builds start and all four are linked from the delivery.
2. **Given** one listed job was renamed or deleted, **When** a delivery arrives, **Then** the other builds start and the delivery shows that job as skipped with "job not found".

---

### User Story 9 - Tell the caller the result (Priority: P3)

Orbis' deploy portal posts `{"service":"web","env":"staging","callback_url":"https://deploy.orbis.internal/api/requests/8812/result"}` and receives the result of that request at that URL when all builds finish.

**Why this priority**: Goal G5; valuable for internal tools but not needed for forge integrations.

**Independent Test**: Configure a hook with an allowed callback destination, send a delivery with a per-request callback URL, let the builds finish, and confirm exactly one result is posted and its outcome is shown on the delivery.

**Acceptance Scenarios**:

1. **Given** a delivery that started two builds, **When** both complete, **Then** exactly one result message is sent to the callback URL listing hook, delivery, each build (job, number, result, URL) and an overall result (the worst of the build results).
2. **Given** a delivery-supplied callback URL on a host the hook does not allow, **When** the builds complete, **Then** no request is sent and the delivery shows "callback destination not allowed".
3. **Given** the callback target answers with a server error or is unreachable, **When** the result is sent, **Then** it is retried up to 3 times with increasing delay, and the final status code, latency and first 4 KB of the response are shown on the delivery.
4. **Given** the callback target answers with a redirect to a different host, **When** the result is sent, **Then** the redirect is not followed and the delivery shows the redirect status.
5. **Given** a delivery that started no builds (filtered, duplicate, disabled), **When** processing completes, **Then** no callback is sent.

---

### User Story 10 - Per-route parameters from the URL (Priority: P3)

Tamarind's alerting tool calls the same Generic hook with `?ENV=prod-eu` for one alert route and `?ENV=prod-us` for another.

**Why this priority**: Serves alert-driven runbooks and migration of `buildWithParameters` scripts; a smaller audience.

**Independent Test**: Send authenticated Generic deliveries with different query strings and confirm the builds receive the query-string values, overriding body-mapped values; confirm a tampered query string fails authentication.

**Acceptance Scenarios**:

1. **Given** a Generic hook and a delivery to `…/?ENV=prod-eu` whose signature covers the query string and body, **When** it is processed, **Then** the build receives `ENV=prod-eu`, overriding any value mapped from the body for `ENV`.
2. **Given** a captured delivery whose query string is changed from `ENV=staging` to `ENV=prod-eu` without re-signing, **When** it is sent, **Then** it is `rejected`.
3. **Given** a GitHub, GitLab or Bitbucket Cloud hook, **When** a delivery arrives with a query string, **Then** query-string values are not used as parameters (those providers do not sign the URL), and the delivery record notes the ignored parameters.

---

### User Story 11 - Migrate from "Trigger builds remotely" (Priority: P3)

A job owner of a job using "Trigger builds remotely" sees a **Convert to webhook** banner, converts, and updates their script to the new URL and signing.

**Why this priority**: Drives adoption (success metric), but the old option keeps working.

**Independent Test**: Convert a job and confirm a Generic hook exists, owned by the converting user, with the old token as its secret, and the old option is unchanged.

**Acceptance Scenarios**:

1. **Given** a job with an authentication token, **When** a user with Configure clicks **Convert to webhook**, **Then** a Generic hook is created with the old token as its secret and the converting user as owner, the old option keeps working, and the page recommends regenerating the secret because the old token may have been exposed in URLs and logs.
2. **Given** the converted hook, **When** the user views it, **Then** it shows an example request (including how to sign it) for the Generic preset.

---

### User Story 12 - Manage hooks by CLI, API and configuration-as-code (Priority: P3)

Teams manage hooks with `list-webhooks`, `create-webhook`, `delete-webhook` and `redeliver-webhook`, read hooks and deliveries over the REST API, and round-trip hooks through job configuration (configuration XML, Job DSL, Configuration as Code).

**Why this priority**: Needed by large installations; the UI covers everyone else.

**Independent Test**: Run each command and API call as users with and without the needed permission and confirm results and refusals; export and re-import a job's configuration and confirm hooks are preserved (secret stays encrypted).

**Acceptance Scenarios**:

1. **Given** a user with Configure, **When** they run `create-webhook`, **Then** the hook is created and its secret printed exactly once.
2. **Given** a user with Read, **When** they list hooks via CLI or API, **Then** no secret, in any form, is included.
3. **Given** a job configuration exported and re-imported, **When** imported, **Then** hooks are identical, subject to the owner rules in User Story 2.

---

### Edge Cases

- **Flood of unauthenticated requests to a known hook URL**: rejected attempts are stored as summaries only (no body), kept in a separate bounded list per hook that does not evict accepted deliveries, and recorded at a bounded rate (excess attempts are counted, not individually stored).
- **Body larger than 5 MB**: answered "payload too large", not stored beyond a summary, no build.
- **Malformed JSON or form body with a valid signature**: delivery is recorded as `failed` with "body is not valid JSON"; no build.
- **Receive buffer full** (more than 10,000 deliveries waiting): the sender receives "service unavailable" so that it retries later; nothing is silently dropped.
- **Controller restarts while deliveries are waiting**: deliveries accepted but not processed are processed after restart, exactly once.
- **Hook's job renamed or moved**: the hook keeps its ID and URL and its history follows the job.
- **Hook deleted**: its URL answers "not found"; its delivery history is deleted with it.
- **Job deleted**: all its hooks and histories are removed.
- **More than 20 hooks on a job**: creating the 21st is refused with a clear message.
- **Callback URL and also-start jobs where builds are aborted or never leave the queue** (cancelled): the build counts as `ABORTED`/`NOT_BUILT` and the callback is still sent once all started builds are finished or cancelled.
- **Duplicate check after history trimming**: delivery IDs are remembered for duplicate detection for at least 7 days even if the delivery itself has been trimmed from the visible history.
- **Sender-supplied delivery ID reused across different hooks**: duplicates are detected per hook only.
- **A sender replays a captured signed body with a new delivery ID**: accepted (the provider signature schemes cannot prevent it); mitigated by masking signatures/tokens in history and documented as a residual risk. For Generic hooks an optional signed timestamp (rejecting deliveries older than 5 minutes) is supported.
- **Mapped values containing shell metacharacters**: passed through unchanged as parameter values; documentation warns that parameter values from webhooks are untrusted input.
- **Feature disabled by the system property**: the endpoint answers "not found", Webhooks/Deliveries pages are hidden, and stored hooks are preserved for when it is re-enabled.

## Requirements *(mandatory)*

### Functional Requirements

**Hooks**

- **FR-001**: Every job type MUST offer a **Webhooks** page, visible to users with Read on the job, listing its hooks (without secrets).
- **FR-002**: A job MUST support up to 20 hooks.
- **FR-003**: A hook MUST have: name, randomly generated unguessable hook ID (part of its URL), provider preset (GitHub, GitLab, Bitbucket Cloud, Generic), secret, selected events, optional ref pattern, parameter mappings, **also start** job list, optional callback URL, allowed callback destinations, enabled switch, owner, and created/last-edited by/at.
- **FR-004**: Users with Configure on the job MUST be able to create, edit, enable/disable, delete, take ownership of, and regenerate the secret of any hook of that job.
- **FR-005**: On creation the system MUST generate a high-entropy secret and display it once with a copy button; it MUST never be shown again in UI, API, CLI or logs. For GitLab hooks the user MAY supply their own secret instead.
- **FR-006**: **Regenerate secret** MUST replace the secret, show the new one once, and invalidate the old one immediately.
- **FR-007**: Each hook MUST keep a history of `created`, `edited` (names of changed fields), `secret regenerated` and `ownership changed` entries with user and time, visible to users with Read.

**Ownership and authorization (G3)**

- **FR-008**: A hook's owner is the user on whose behalf it starts builds. On creation the owner MUST be the creating user. **Take ownership** MUST make the acting user the owner.
- **FR-009**: When a user other than the owner saves a change to any execution-affecting field (events, ref pattern, mappings, **also start**, callback URL, allowed callback destinations, enabled), the editing user MUST become the owner, and the change MUST be recorded in the hook history. Changing only the name does not change the owner.
- **FR-010**: Saving a hook MUST be refused if the resulting owner lacks Build on the hook's job or on any job in the **also start** list, naming the job and missing permission.
- **FR-011**: The owner field MUST NOT be settable to a third party through any configuration channel (UI, configuration XML, CLI, REST, configuration-as-code) except by a user with Overall/Administer; otherwise it MUST resolve to the submitting user (or remain unchanged if no execution-affecting field changed).
- **FR-012**: Copying a job MUST give each copied hook a new ID and new secret, make the copying user its owner, and leave it disabled.
- **FR-013**: At processing time, for the hook's job and each **also start** job, the system MUST verify that the owner (or, for a redelivery, the redelivering user) exists, is active, and holds Build on that job; jobs failing the check MUST be skipped with the reason recorded on the delivery.
- **FR-014**: Builds started by a hook MUST record the acting user (owner or redelivering user) as the user who triggered them, and MUST receive the same run-time identity Jenkins would give a build that user started with **Build Now** under the controller's configured build-authorization settings. The feature MUST NOT override the administrator's build-authorization configuration.
- **FR-015**: Build causes MUST display "Started by webhook *name* (delivery *id*) on behalf of *user* from *source IP*".

**Receiving deliveries**

- **FR-016**: The system MUST accept deliveries at `POST <jenkins>/webhook/<hook-id>/` without a Jenkins login or CSRF token; the hook secret is the only credential.
- **FR-017**: A delivery MUST be authenticated per preset before any further processing (including the disabled check): GitHub `X-Hub-Signature-256`, Bitbucket Cloud `X-Hub-Signature` (both `sha256=` HMAC-SHA256 of the raw body), GitLab `X-Gitlab-Token` equal to the secret, Generic `X-Jenkins-Signature` (`sha256=` HMAC-SHA256 over the request's query string and raw body). Comparisons MUST be constant-time. Generic hooks MAY require a signed timestamp header (`X-Jenkins-Timestamp`, included in the signed content); when required, deliveries more than 5 minutes old or in the future MUST be rejected.
- **FR-018**: Bodies MUST be JSON, or GitHub's form-encoded `payload=` form; bodies over 5 MB MUST be refused.
- **FR-019**: Answers: authenticated and enabled or disabled → `202 Accepted` with `{"delivery": "<id>"}`; unknown hook ID or feature off → `404`; failed authentication → `403` and recorded as `rejected` per the edge-case limits; receive buffer full → `503`.
- **FR-020**: The "accepted" answer MUST be returned before filtering, mapping or scheduling builds take place.
- **FR-021**: Event type MUST come from `X-GitHub-Event`, `X-Gitlab-Event` or `X-Event-Key`; for Generic from the body's `event` field, defaulting to `trigger`.
- **FR-022**: Delivery ID MUST come from `X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, `X-Request-UUID` (Bitbucket) or `X-Jenkins-Delivery` (Generic); if absent, the system MUST generate one.
- **FR-023**: Query-string parameters MUST be applied as build parameters, overriding body-mapped values, only for Generic hooks (where the signature covers the query string). For other presets they MUST be ignored and the ignored names recorded on the delivery.
- **FR-024**: Deliveries accepted but not yet processed MUST survive a controller restart and be processed exactly once.

**Duplicates (G6)**

- **FR-025**: A delivery whose ID was already accepted for the same hook — whether that earlier delivery is finished or still in progress — MUST be recorded as `duplicate` and start nothing; the check MUST be atomic so concurrent copies cannot both proceed.
- **FR-026**: Delivery IDs MUST be remembered for duplicate detection for at least 7 days, independent of the visible history size.

**Filtering and mapping**

- **FR-027**: Event selection MUST be a multi-select of the preset's known events (GitHub `push`, `pull_request`, `release`, `workflow_dispatch`, …; GitLab `Push Hook`, `Merge Request Hook`, `Tag Push Hook`, …; Bitbucket Cloud `repo:push`, `pullrequest:created`, …) or free text for Generic.
- **FR-028**: An optional ref glob MUST be matched against the preset's ref (GitHub/Generic `$.ref`; GitLab `$.ref` for push/tag events and `$.object_attributes.target_branch` for merge requests; Bitbucket Cloud `$.push.changes[0].new.name`). A delivery with no extractable ref MUST be `filtered` when a ref pattern is set.
- **FR-029**: Filtered deliveries MUST record a human-readable reason naming the actual and expected values.
- **FR-030**: Mappings MUST be rows of *parameter name ← path*, supporting `$`, `.name`, `[n]` and `['name']`; presets MUST pre-fill defaults for `BRANCH`, `GIT_SHA` and `SENDER`. Mapped values MUST be truncated to 4 KB; non-string values MUST be rendered as compact JSON.
- **FR-031**: Each started job MUST receive only the mapped parameters it defines; others are dropped.
- **FR-032**: The reserved mapping target `callback_url` MUST be supported (default `$.callback_url` for Generic hooks) and MUST NOT be passed as a build parameter.

**Also start**

- **FR-033**: A hook MUST be able to list other jobs by full name that the same delivery also starts; each is subject to FR-013 and FR-031, and unresolved names are recorded as skipped.

**Result callback (G5)**

- **FR-034**: When every build started by a delivery has finished (including aborted or cancelled), the system MUST send exactly one `POST` with JSON `{hook, delivery, builds:[{job, number, result, url}], result}` to the delivery's callback URL; deliveries that started no builds send nothing.
- **FR-035**: The callback URL MUST be the delivery-supplied one (via `callback_url` mapping, or `callback_url` query parameter for Generic hooks) if present, otherwise the hook's configured callback URL.
- **FR-036**: A callback MUST only be sent to an `http`/`https` URL whose scheme, host and port match the hook's configured callback URL or one of its allowed callback destinations (set by a job owner); other URLs MUST be refused and the refusal recorded. Administrators MUST be able to restrict callback destinations instance-wide (allow-list of hosts) and by default callbacks to link-local addresses MUST be refused.
- **FR-037**: Callbacks MUST use Jenkins' proxy settings, follow redirects only to destinations allowed by FR-036, time out after the configured timeout (default 10 s), and retry up to 3 times with increasing back-off on 5xx or connection errors.
- **FR-038**: The callback's final status code, latency and first 4 KB of the response body MUST be stored on the delivery and shown in history.
- **FR-039**: Pending callbacks MUST survive a controller restart.

**Delivery history (G4)**

- **FR-040**: The job's **Deliveries** tab MUST list, per hook, the most recent accepted deliveries up to the configured history size (default 500) with time, source IP, event, delivery ID, outcome (`triggered`, `filtered`, `duplicate`, `disabled`, `rejected`, `failed`), reason, builds started (linked), skipped jobs with reasons, and callback outcome; rejected attempts are listed separately (edge cases).
- **FR-041**: Expanding an accepted delivery MUST show all request headers as received, query string and body next to the mapped parameters, with credential-bearing values masked (GitLab token header, `Authorization`, `Cookie`, `Proxy-Authorization`, signature headers, query parameter `token`, and any header containing the hook secret) and shown as "verified"/"not verified".
- **FR-042**: History MUST survive controller restarts, follow the job on rename/move, and be removed with the hook or job.
- **FR-043**: Viewing the Webhooks page, hook pages, Deliveries tab and their APIs MUST require Read on the job.

**Redeliver**

- **FR-044**: Each accepted delivery MUST offer **Redeliver** to users holding Build on the job; it creates a new delivery `<original>-r<n>` referencing the original, processed with the hook's current configuration from the filtering step onward, without re-checking the secret and bypassing the duplicate check.
- **FR-045**: Builds started by a redelivery MUST be started on behalf of the redelivering user (FR-013, FR-014), not the hook owner, and the redelivery MUST be attributed to that user in history.
- **FR-046**: Redeliver MUST require a POST with Jenkins' normal CSRF protection in the UI, and the same permission via CLI and REST.

**CLI, API and configuration**

- **FR-047**: CLI commands `list-webhooks <job>`, `create-webhook <job> --preset … --name …` (prints the secret once), `delete-webhook <job> <hook-id>` and `redeliver-webhook <job> <delivery-id>` MUST exist with the permissions above.
- **FR-048**: `job/<name>/webhooks/api/json` MUST list hooks without secrets; `job/<name>/webhooks/<hook-id>/deliveries/api/json?depth=1` MUST return deliveries with the FR-041 detail and masking.
- **FR-049**: Hooks MUST be stored in the job's configuration, with the secret encrypted at rest, and round-trip through configuration XML, `update-job`, Job DSL and Configuration as Code, subject to FR-011.

**Administration and rollout**

- **FR-050**: Administrators MUST be able to set processing worker count (default 4), history size per hook (default 500), callback timeout (default 10 s) and callback destination allow-list under **Manage Jenkins → System**.
- **FR-051**: Setting the system property `jenkins.webhooks.enabled=false` MUST hide all webhook UI and make the endpoint answer `404`, preserving stored configuration.
- **FR-052**: Jobs using "Trigger builds remotely" MUST show a **Convert to webhook** banner to users with Configure that creates a Generic hook with the old token as secret and the converting user as owner, and recommends regenerating the secret; the old option MUST keep working.
- **FR-053**: Generic hook pages MUST show a ready-made example request including how to compute the signature.
- **FR-054**: The system MUST expose metrics for deliveries per minute by outcome, accept-answer latency, waiting deliveries, time from delivery to build start, and callback success rate.

### Key Entities

- **Hook**: A per-job webhook endpoint. Attributes: ID, name, preset, secret (encrypted, write-only), owner, events, ref pattern, mappings, also-start jobs, callback URL, allowed callback destinations, enabled, created/last-edited by/at, change history. Belongs to one job; has many deliveries.
- **Delivery**: One request received for a hook. Attributes: ID, hook, received time, source IP, headers (masked on display), query string, body, event, outcome and reason, mapped parameters, ignored query parameters, builds started, skipped jobs with reasons, acting user, callback {URL, status, latency, first 4 KB of response}, redelivery-of reference.
- **Rejected attempt**: Summary of a failed-authentication request: time, source IP, header names, body size, reason. Kept separately and bounded.
- **Delivery ID register**: Per-hook record of accepted delivery IDs and their acceptance times, retained ≥ 7 days for duplicate detection.
- **Webhook settings**: Instance-wide worker count, history size, callback timeout, callback destination allow-list.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A job owner can create a hook and get a first build from a provider push in under 5 minutes, without administrator help, in usability testing with design partners.
- **SC-002**: Senders receive the "accepted" answer within 200 ms for 99% of deliveries at a sustained 50 deliveries per second per controller.
- **SC-003**: Median time from a provider sending a delivery to the build starting is under 5 seconds for design partners.
- **SC-004**: In a retry test (same delivery sent 2–5 times, including concurrently), 100% of retried deliveries start builds exactly once.
- **SC-005**: In a permission test matrix covering every action in User Story 2, 0 actions allow a user, sender or redeliverer to start a build, act as an identity, read a secret, or reach a callback destination beyond their own permissions.
- **SC-006**: 100% of accepted deliveries (triggered or not) show an outcome and human-readable reason visible to Read users; no delivery is lost across a controller restart.
- **SC-007**: Support tickets tagged `triggers/webhook` drop 50% within six months of the LTS release.
- **SC-008**: 40% of jobs using "Trigger builds remotely" are converted to webhooks within one year.

## Assumptions

Decisions made where the PRD was silent, ambiguous or in conflict with its own goals (no stakeholder was available to clarify):

- **Ownership follows execution-affecting edits (PRD FR-4 vs G3).** The PRD lets any job configurer edit another user's hook without changing the owner, while builds run as the owner. That lets a configurer start jobs, or use credentials, of a more privileged colleague — violating G3. Resolution: edits to execution-affecting fields make the editor the owner (FR-009), and saves are refused unless the resulting owner can build every target (FR-010). Story 4 still holds: teammates keep editing and builds keep running, now on their behalf.
- **Run-time identity follows the controller's build-authorization configuration (PRD §7.2).** In Jenkins, a **Build Now** by a user does not by itself make the build run as that user; the run-time identity is decided by the administrator's build-authorization settings. The PRD's built-in authenticator that ranks ahead of the administrator's configuration would contradict its own stated aim ("exactly as when the owner presses Build Now") and bypass administrator policy. Resolution: FR-014.
- **Owner cannot be forged through configuration channels.** Because hooks round-trip through job configuration, a submitted owner value is not trusted (FR-011); job copies get fresh IDs/secrets and are disabled (FR-012) so copying a job does not copy another user's identity or a shared secret.
- **Redeliver requires Build, not Read (PRD FR-23 vs G3).** Read-only users could otherwise start builds. Redeliveries run on behalf of the redelivering user (FR-044, FR-045).
- **Query-string parameters only where signed (PRD FR-9 vs G2).** Provider signatures cover only the body, so anyone holding a captured delivery could otherwise change `ENV=staging` to `ENV=prod` or set `callback_url`. Resolution: the Generic signature covers query string + body and query parameters are only honoured for Generic hooks (FR-017, FR-023). Story 6 is served by the Generic preset; "migrate by changing only the path" is not possible since the old token-in-URL scheme is exactly what is being retired — senders must sign.
- **Callback destinations are restricted (PRD FR-18–FR-20).** A sender-controlled URL that Jenkins posts to from inside the network, following redirects and storing the response for all Read users, would be a server-side request forgery channel. Resolution: FR-036, FR-037.
- **Credential headers are masked in history (PRD FR-22 vs G2).** Showing GitLab's `X-Gitlab-Token` "exactly as received" to all Read users would disclose the hook secret. Signatures are also masked to make replay harder (FR-041).
- **Authenticate before anything else.** Disabled hooks still verify the secret first (FR-017), so unauthenticated callers cannot create stored records beyond bounded rejected-attempt summaries, and cannot evict real history.
- **Duplicate detection includes in-flight deliveries and lasts ≥ 7 days (PRD §7.3).** The PRD only checked deliveries "with a final outcome" in the last 500, which misses exactly the slow-controller retry case of story 9 and high-volume hooks.
- **New outcome `failed`** covers authenticated deliveries that could not be processed (invalid body, all targets skipped).
- **Overall result** in the callback is the worst result among the started builds.
- **PRD open questions resolved:** (1) Generic hooks show a ready-made example request (FR-053). (2) **Send sample delivery** is out of scope for this release. (3) Bitbucket Data Center is documented as Generic for now. (4) NDJSON history export is out of scope; the REST API covers it.
- **Out of scope** (from PRD non-goals): replacing SCM polling or Multibranch/Organization Folder event handling; forge-specific commit status; notifications for builds not started by a hook; removing "Trigger builds remotely"; folder-level hooks; per-hook rate limits.
- **Dependencies**: no new runtime libraries; Pipeline Graph View must render the new build cause (owned by the Pipeline UX team). Existing Jenkins proxy configuration, permission model, CSRF protection, secret encryption and build-authorization configuration are reused.
- **Residual risk accepted**: a captured, signed provider body can be replayed with a new delivery ID; this is inherent to the providers' signing schemes and is mitigated by masking and, for Generic hooks, an optional signed timestamp.
- Mapped parameter values are untrusted input; existing guidance on handling parameter values in build steps applies.
