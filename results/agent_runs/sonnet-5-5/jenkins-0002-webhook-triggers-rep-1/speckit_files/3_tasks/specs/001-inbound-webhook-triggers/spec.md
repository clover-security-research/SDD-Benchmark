# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: `001-inbound-webhook-triggers`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Inbound Webhook Triggers (v1.3): give every job a first-class webhook URL that GitHub, GitLab, Bitbucket or any internal tool can call, with a per-hook secret, event filtering, payload-to-parameter mapping and a result sent back to the caller."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a hook and start builds from a forge push (Priority: P1)

A job owner opens a job's Webhooks page, adds a hook, picks a provider (GitHub, GitLab, Bitbucket Cloud or Generic), selects the events to react to, and copies the shown URL and one-time secret into the provider's settings. The next matching delivery starts a build. Parameters (for example branch and commit) are filled from the payload; parameters in the URL query string override them.

**Why this priority**: It is the core value: one URL and one secret per hook replace the deprecated remote-trigger token and provider plugins.

**Independent Test**: Create a Generic hook on a parameterized job, send a correctly signed JSON delivery, and verify a build starts with mapped parameters and the sender got an immediate "accepted" answer.

**Acceptance Scenarios**:

1. **Given** a job owner on a job, **When** they add a GitHub hook with `push` and `pull_request`, **Then** a hook URL and a secret are shown once (with copy), and the hook appears in the job's hook list without the secret.
2. **Given** a hook with a valid secret, **When** a delivery with a valid proof of the secret arrives for a subscribed event, **Then** the sender receives "accepted" plus a delivery ID right away and a build starts in the background.
3. **Given** a hook mapping `$.ref`→`BRANCH` and `$.head_commit.id`→`GIT_SHA`, **When** a push arrives, **Then** the build has those parameter values.
4. **Given** a delivery to a URL ending in `?ENV=prod-eu`, **When** the body also maps `ENV`, **Then** the URL value wins.
5. **Given** a delivery with a missing or wrong secret, **When** it arrives, **Then** the sender gets a "forbidden" answer, no build starts, and the delivery is recorded as `rejected`.
6. **Given** an unknown hook ID, **Then** the sender gets "not found"; **given** a disabled hook, **Then** the sender gets "accepted" and the delivery is recorded as `disabled` with no build.

---

### User Story 2 - Developers see why a delivery did or did not build (Priority: P1)

Anyone who can read a job opens its Deliveries tab, sees the last deliveries of each hook with outcome and reason, expands one to see headers, query string and body as received next to the mapped parameters, and compares with the provider's own log.

**Why this priority**: 167 tickets a year stem from "delivered but nothing happened"; self-service debugging is a primary goal.

**Independent Test**: Send a delivery that fails the ref filter and verify the Deliveries tab shows `filtered` with the reason and the full received request.

**Acceptance Scenarios**:

1. **Given** a delivery whose ref does not match the pattern, **Then** it appears as `filtered` with the reason "ref X does not match Y".
2. **Given** any delivery, **When** a reader expands it, **Then** headers, query, body and mapped parameters are shown, with credential values masked (see FR-024).
3. **Given** more than the configured history size of deliveries, **Then** only the most recent ones are listed per hook, and history survives a controller restart.
4. **Given** a triggered delivery, **Then** each started build is linked and the callback outcome is shown.

---

### User Story 3 - One delivery starts several jobs (Priority: P2)

A job owner lists additional jobs by full name ("also start"). One delivery starts the hook's job and each listed job with the same mapped parameters; each job only receives parameters it defines.

**Why this priority**: Monorepo teams (Halden) need it, but single-job hooks work without it.

**Independent Test**: Hook with two also-start jobs; one delivery yields three builds.

**Acceptance Scenarios**:

1. **Given** also-start jobs the hook's identity may build, **When** a delivery triggers, **Then** one build per job starts with the same mapped parameters, undefined parameters dropped.
2. **Given** an also-start job the hook's identity cannot build or cannot see, **Then** that job is skipped, the reason is recorded on the delivery, and other jobs still start.

---

### User Story 4 - Result callback to the sender (Priority: P2)

When all builds from a delivery finish, Jenkins posts a JSON summary to the callback URL. The URL may come from the delivery (mapped field or `callback_url` query parameter) or the hook's configured URL. The callback's status, latency and first 4 KB of response are stored on the delivery.

**Why this priority**: Enables deploy portals and alerting (Orbis, Tamarind), but hooks are useful without it.

**Independent Test**: Trigger a delivery with a callback URL pointing to a test receiver; verify one POST with hook, delivery, builds and overall result, and the outcome recorded.

**Acceptance Scenarios**:

1. **Given** a delivery supplying its own callback URL, **When** its builds complete, **Then** exactly one summary POST goes to that URL (falling back to the hook's URL if none supplied).
2. **Given** a receiver answering 5xx or unreachable, **Then** delivery is retried 3 times with back-off, using Jenkins' proxy settings, following redirects, with the configured timeout.
3. **Given** a receiver replying with an error body, **Then** status, latency and the first 4 KB of the body are visible on the delivery.
4. **Given** a callback URL that points to a disallowed destination (FR-027), **Then** no request is made and the delivery shows why.

---

### User Story 5 - Retries never double-deploy (Priority: P2)

If a provider resends a delivery with an ID already in the hook's history, it is recorded as `duplicate` and starts nothing, even if both copies arrive at nearly the same time.

**Why this priority**: Prevents double releases; trust-critical.

**Independent Test**: Send the same delivery ID twice, sequentially and concurrently; exactly one set of builds starts.

**Acceptance Scenarios**:

1. **Given** a delivery ID already seen for the hook, **When** it arrives again, **Then** it is recorded `duplicate`, no build starts.
2. **Given** two copies arriving concurrently, **Then** exactly one is processed and the other is `duplicate`.

---

### User Story 6 - Redeliver a stored delivery (Priority: P3)

A user re-runs a stored delivery through filtering, mapping and starting, as a new delivery referencing the original (ID `<original>-r<n>`), without the sender resending. This is available in the UI, CLI and API.

**Why this priority**: Convenience for fixing a Jenkinsfile typo; not needed for core triggering.

**Independent Test**: Redeliver a failed delivery as a permitted user; a new delivery with `redeliveryOf` runs and builds start.

**Acceptance Scenarios**:

1. **Given** a user who may build the target jobs and configure the hook's job (see FR-023), **When** they redeliver, **Then** a new delivery referencing the original is processed and the secret check is skipped.
2. **Given** a user lacking that permission, **Then** the action is not offered and is refused via CLI/API.
3. **Given** a redelivery, **Then** builds run as the user who redelivered (not the hook owner) and a redelivery is never treated as a duplicate of the original.

---

### User Story 7 - Shared ownership of hooks (Priority: P2)

Builds run as the hook's owner, shown on the hook page. Teammates with configure access can edit hooks without changing the owner, so hooks keep working when the owner is away. "Take ownership" makes the current user the owner. Changes that would widen what the owner's identity builds are controlled (FR-017).

**Why this priority**: Operational continuity (story 4) but constrained by the "not a side door" goal.

**Independent Test**: Teammate edits a filter: owner unchanged, builds still run as owner; teammate adds an also-start job the teammate cannot build: refused or requires ownership.

**Acceptance Scenarios**:

1. **Given** a hook owned by A, **When** teammate B edits events, ref pattern, mapping or callback, **Then** the owner stays A and the change is logged.
2. **Given** B cannot build a job, **When** B tries to add it to also-start, **Then** the change is rejected with an explanation.
3. **Given** B takes ownership, **Then** builds from then on run as B and the history log records it.

---

### User Story 8 - Administration, CLI/API and migration (Priority: P3)

Administrators set worker count, history size and callback timeout and can hide the feature. Users manage hooks and deliveries via CLI and REST; hooks round-trip through job configuration. Jobs using "Trigger builds remotely" show a **Convert to webhook** banner.

**Why this priority**: Rollout and automation support.

**Independent Test**: Create a hook via CLI (secret printed once), list it via API without secrets, round-trip job config, and convert a remote-trigger job.

**Acceptance Scenarios**:

1. **Given** `create-webhook`, **Then** the secret is printed once and never returned by list commands or API.
2. **Given** a job config exported and re-imported, **Then** hooks (secret retained, encrypted) are preserved.
3. **Given** a job with a remote-trigger token, **When** converted, **Then** a Generic hook with that token as secret is created, owned by the converting user, and the old option still works.
4. **Given** the feature is disabled by system setting, **Then** the links, pages, endpoint and menus are not available.

### Edge Cases

- Body over 5 MB: refused with "payload too large", nothing stored.
- Malformed JSON / non-JSON body with valid secret: recorded with an outcome reason (`filtered`-class or error recorded), no build, mapping not attempted.
- GitHub form-encoded `payload=` bodies are parsed; signature is verified over the raw body.
- JSONPath not found: parameter left unset (or default), not an error; values over 4 KB truncated.
- Parameters unknown to a job are dropped; a job that is not parameterized is started without parameters.
- A started job is renamed/deleted before processing: skipped and recorded.
- Hook owner's account deleted or lacking permission: builds are not started and the delivery records why; never fall back to a broader identity.
- Dispatcher queue full: Jenkins answers "service unavailable" so providers retry; accepted deliveries are never silently lost.
- Controller restarts between acceptance and processing: unprocessed `received` deliveries are processed or marked on restart; none is started twice.
- Delivery ID reused across different hooks: duplicates are per hook only.
- 20-hook limit per job: creating a 21st is refused.
- Callback requested but a build is aborted/failed: overall result reflects the worst result.
- Callback target unreachable beyond retries: failure recorded; builds unaffected.

## Requirements *(mandatory)*

### Functional Requirements

**Hooks**

- **FR-001**: Every job type MUST have a Webhooks link; a job MUST allow at most 20 hooks.
- **FR-002**: A hook MUST have a name, a random ID forming its URL, a provider preset (GitHub, GitLab, Bitbucket Cloud, Generic), a secret, subscribed events, optional ref pattern, parameter mapping, also-start jobs, optional callback URL, and an enabled switch.
- **FR-003**: Also-start jobs MUST be referenced by full name and started by the same delivery; each job receives only the mapped parameters it defines.
- **FR-004**: Builds started by a hook MUST run as the hook's owner (initially its creator), shown at the top of the hook page. Editing by others MUST NOT change the owner. "Take ownership" MUST make the current user the owner.
- **FR-005**: The secret MUST be generated at creation and shown exactly once with a copy button; "Regenerate secret" MUST replace it; for GitLab the owner may paste their own secret.
- **FR-005a**: Secrets MUST be stored encrypted and never appear in pages, APIs, CLI list output, logs, history entries or stored deliveries.

**Receiving**

- **FR-006**: Deliveries MUST be accepted at `POST /webhook/<hook-id>/` with a JSON (or GitHub form-encoded `payload=`) body, authenticated by the preset's form: GitHub `X-Hub-Signature-256` and Bitbucket Cloud `X-Hub-Signature` / Generic `X-Jenkins-Signature` (`sha256=` HMAC of the raw body), GitLab `X-Gitlab-Token`. Comparisons MUST be constant-time.
- **FR-007**: Event type MUST come from `X-GitHub-Event`, `X-Gitlab-Event` or `X-Event-Key`; for Generic from the body `event` field (default `trigger`).
- **FR-008**: After acceptance Jenkins MUST answer "202 Accepted" with `{"delivery": "<id>"}` and process in the background.
- **FR-009**: Query-string parameters MUST be accepted as build parameters and take precedence over body-mapped values.
- **FR-010**: Delivery ID MUST be the provider's (`X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, `X-Request-UUID`, `X-Jenkins-Delivery`), else generated.
- **FR-011**: Disabled hook → 202 and `disabled`; unknown hook → 404; missing/invalid secret → 403 and `rejected`.
- **FR-011a**: Recording of `rejected` deliveries MUST be bounded (counted within the history size; no body stored beyond a small cap) so unauthenticated callers cannot exhaust disk, and rejected/unknown responses MUST NOT reveal whether a hook exists beyond 403/404 semantics above.

**Filtering and mapping**

- **FR-012**: Events MUST be a per-preset multi-select (Generic: free text).
- **FR-013**: An optional glob ref pattern MUST be matched against the preset's ref (`$.ref`, `$.object_attributes.target_branch`, `$.push.changes[0].new.name`; Generic `$.ref`).
- **FR-014**: Parameter mappings are *name ← JSONPath* rows with preset defaults (`BRANCH`, `GIT_SHA`, `SENDER`); values truncated to 4 KB; only the subset `$`, `.name`, `[n]`, `['name']` is supported.
- **FR-015**: `callback_url` MUST be a reserved mapping target (Generic default `$.callback_url`) and MUST NOT be passed as a build parameter.

**Duplicates**

- **FR-016**: A delivery whose ID is already in the hook's history MUST be recorded `duplicate` and start nothing, including when concurrent (the check-and-claim is atomic).

**Callback**

- **FR-017**: When all builds of a delivery complete, Jenkins MUST send one POST `{hook, delivery, builds:[{job, number, result, url}], result}`.
- **FR-018**: Callback URL: delivery-supplied (mapping or `callback_url` query), else the hook's URL.
- **FR-019**: Callbacks MUST use Jenkins' proxy settings, follow redirects, time out per the admin setting (default 10 s), and retry 3 times with back-off on 5xx/connection errors.
- **FR-020**: Callback status, latency and first 4 KB of the response MUST be stored and shown on the delivery.

**Deliveries tab**

- **FR-021**: The Deliveries tab MUST list, per hook, the most recent deliveries (default 500): time, source IP, event, delivery ID, outcome (`triggered`, `filtered`, `duplicate`, `disabled`, `rejected`) with reason, started builds (linked) and callback outcome.
- **FR-022**: Expanding a delivery MUST show headers, query string and body as received next to mapped parameters.
- **FR-023**: Redeliver MUST create a new delivery referencing the original (`<original>-r<n>`), skip the secret check, and run filter/map/start again.
- **FR-023a**: Redeliver MUST be permitted only to a user who holds Item/Configure on the hook's job (and Item/Build on it); the builds it starts MUST run as that user and only for jobs that user may build. It MUST NOT be available to users who only have read access.

**Security (not a side door)**

- **FR-024**: Because delivered headers and bodies may contain credentials, the expanded view, the deliveries API and exports MUST mask credential-bearing headers (`X-Gitlab-Token`, signature headers, `Authorization`, cookies) for everyone, and the stored form MUST not retain them. Reading deliveries (bodies may contain private repository data) MUST require Item/Read plus Item/Build on the job; hook pages without secrets and the hook change log require Item/Read.
- **FR-025**: A build MUST start only if the identity it will run as holds Item/Build on that job; failures MUST be recorded per job on the delivery and never fall back to another identity.
- **FR-026**: Changes by a user other than the owner that add/alter also-start jobs, or otherwise could cause the owner's identity to build jobs the editing user could not build themselves, MUST be rejected unless the editor first takes ownership. Hooks whose also-start list contains jobs the owner can no longer build record the skip (FR-025).
- **FR-027**: Callback URLs supplied by senders MUST be restricted to `http`/`https`; an administrator-managed setting MUST allow restricting allowed destinations (default: block loopback, link-local and cloud metadata addresses). Callback response bodies shown in the UI MUST be treated as untrusted text and masked/escaped.
- **FR-028**: Only the hook's own secret authenticates a sender; query-string parameters and callback URLs outside the signed body are accepted only with a valid secret check, and each hook MAY be configured with a list of query parameters it allows (default: only parameters the target job defines).
- **FR-029**: Rejected-delivery and unknown-hook traffic MUST be handled so that rate and size caps (5 MB body, bounded queue) protect the controller.

**CLI, API, config**

- **FR-030**: CLI commands `list-webhooks`, `create-webhook`, `delete-webhook`, `redeliver-webhook` and REST endpoints listing hooks (no secrets) and deliveries (same detail as FR-022, masked per FR-024) MUST exist, with permissions as in FR-023a and the access table.
- **FR-031**: Hooks MUST be stored in the job's configuration so config.xml, `update-job` and configuration-as-code round-trip them.
- **FR-032**: Each hook MUST keep a visible log of `created`, `edited` (field names changed, who, when), `secret regenerated`, `ownership taken`.
- **FR-033**: Permissions: see Webhooks link/hook pages/log → Item/Read; create/edit/enable/disable/delete/take ownership/regenerate secret → Item/Configure; instance-wide settings → Overall/Administer.

**Rollout**

- **FR-034**: Instance-wide settings (admin only): dispatcher workers (default 4), history size per hook (default 500), callback timeout (default 10 s). A system property MUST allow hiding the feature entirely.
- **FR-035**: Jobs using "Trigger builds remotely" MUST show **Convert to webhook** creating a Generic hook with the old token as secret, owner = converting user; the old option MUST keep working. Related help MUST point to Webhooks.
- **FR-036**: The "started by" display of builds MUST read "Started by webhook *name* (delivery *id*) from *source IP*", including in Pipeline views.
- **FR-037**: Metrics MUST be exposed: deliveries per outcome, acceptance latency, queue depth, delivery-to-build-start time, callback success rate.

### Key Entities

- **Hook**: Per-job configuration (name, ID, preset, secret, owner, events, ref pattern, mappings, also-start list, callback URL, enabled, created/edited audit).
- **Delivery**: One received request and its processing record (ID, hook, time, source IP, masked headers, query, body, event, outcome with reason, parameters, builds, callback outcome, redelivery link).
- **Hook change log entry**: who/when/what-kind (names of changed fields only).
- **Webhook settings**: admin-level workers, history size, callback timeout, callback destination restrictions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A job owner can create a hook and trigger a first build from a provider within 5 minutes.
- **SC-002**: Senders get an answer within 200 ms for 99% of deliveries at 50 deliveries/second.
- **SC-003**: 100% of deliveries without a valid secret start no build; 100% of builds ran under an identity that could start them manually.
- **SC-004**: 100% of repeated delivery IDs (including concurrent ones) start no duplicate builds.
- **SC-005**: A developer with access finds the reason a delivery did not build in under 2 minutes without administrator help.
- **SC-006**: Delivery history survives restarts with no loss of finished deliveries.
- **SC-007**: Median push-to-build-start under 5 seconds for design partners.
- **SC-008**: Webhook support tickets drop 50% six months after the LTS release; 40% of remote-trigger jobs convert within a year.
- **SC-009**: No secret or credential header is retrievable by any user through any page, API, CLI or export.

## Assumptions

- Scope: Multibranch/Organization Folder discovery, forge-specific commit statuses, and notifications for non-hook builds are out of scope; "Trigger builds remotely" is not removed.
- Decisions made where the PRD conflicted with its own goals (no one was available to ask):
  - PRD allowed any reader to Redeliver, which would let someone without build rights start builds. Resolved: Redeliver requires Item/Configure and Item/Build and runs as the redelivering user (FR-023a), keeping G3.
  - PRD let any configure-holder change also-start/mapping while builds run as the owner, enabling privilege escalation. Resolved: widening changes by non-owners require taking ownership first (FR-026); builds are permission-checked at start (FR-025). Teammates can still tune events, ref pattern, mapping and callback (story 4).
  - PRD exposed raw headers/bodies to all readers, which would reveal GitLab tokens and private payloads. Resolved: mask credentials and require read+build access (FR-024).
  - PRD let senders pick any callback URL and surfaced the response; resolved with scheme/destination restrictions (FR-027).
  - PRD's duplicate check could race across parallel workers; resolved with atomic claim (FR-016).
- Query-string parameters are not covered by provider signatures; this is accepted as the PRD requires it, limited to parameters the target job defines (FR-028).
- Open questions in the PRD (curl example, sample delivery button, Bitbucket Data Center preset, NDJSON export) are out of scope for this release; a curl example on the Generic hook page is included as a low-risk nicety.
- Jobs referenced by also-start that are in folders are addressed by full name; renames are not auto-followed.
- Pipeline Graph View display depends on the Pipeline UX team's change.
- Timeline dates in the PRD are planning context, not requirements.
