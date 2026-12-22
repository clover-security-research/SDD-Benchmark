# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: `001-inbound-webhook-triggers`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Inbound Webhook Triggers' v1.3: give every job a first-class webhook URL that GitHub, GitLab, Bitbucket or any internal tool can call, with a per-hook secret, event filtering, payload-to-parameter mapping and a result sent back to the caller, so teams stop wiring the deprecated 'Trigger builds remotely' token and several provider plugins into their pipelines."

## Overview

Most Jenkins builds are started by something outside Jenkins: a push, a merge request, a tag, a deploy request from an internal portal, an alert. Today that path runs through the deprecated "Trigger builds remotely" token (a shared secret that sits in URLs and logs and leaves no record), through a different plugin per forge, or through a third-party generic plugin with no delivery history. When a webhook "does nothing", developers cannot see why, and administrators have to raise log levels and wait for the next event (167 support tickets in 12 months, median 3.1 days to resolve).

This feature gives every job one consistent webhook model: a per-hook URL and secret, filtering by event and ref, mapping of payload fields to build parameters, optional fan-out to other jobs, a result callback to the caller, duplicate suppression, and a delivery history that developers can read without help from an administrator.

The PRD's goals are carried over as the guiding constraints of this specification:

- **G1** One URL and one secret per hook, for any provider.
- **G2** Only a delivery that proves it knows the hook's secret can start a build.
- **G3** A webhook never lets anyone start a build they could not start themselves with **Build Now**, and never lets anyone borrow another user's identity.
- **G4** Developers can see what arrived and why it did or did not build.
- **G5** The sender can learn the result of the builds it started.
- **G6** A provider retrying a delivery never starts the same builds twice.

Where a PRD requirement, read literally, conflicted with G2 or G3, this specification resolves the conflict in favour of the goal and records the decision under **Assumptions → Decisions that refine the PRD**.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a forge repository to a job (Priority: P1)

A job owner opens **Webhooks → Add webhook** on the `payments-api` job, chooses the **GitHub** preset, ticks `push` and `pull_request`, and copies the URL and the generated secret (shown once) into the repository's webhook settings. The next push starts a build of `payments-api`, and the build's "started by" line names the webhook and delivery.

**Why this priority**: This is the core value (G1, G2). Without it nothing else in the feature matters, and it alone replaces the deprecated token and provider-specific endpoints for the most common case.

**Independent Test**: Create a GitHub-preset hook on a test job, send a correctly signed `push` delivery, and confirm a build starts and Jenkins answered `202` with the delivery ID. Send the same body with a wrong signature and confirm `403` and no build.

**Acceptance Scenarios**:

1. **Given** a job with no hooks and a user with Item/Configure on it, **When** the user adds a GitHub hook with events `push` and `pull_request`, **Then** the hook is saved with a random hook ID, the hook URL and a newly generated secret are displayed with a copy action, and the secret is never displayed again afterwards.
2. **Given** that hook, **When** GitHub sends a `push` delivery signed with the secret, **Then** Jenkins answers `202 Accepted` with the delivery ID and a build of the job starts shortly afterwards with a cause naming the hook, the delivery ID and the source address.
3. **Given** that hook, **When** a delivery arrives with a missing or wrong signature, **Then** Jenkins answers `403`, records the attempt as `rejected`, and starts nothing.
4. **Given** that hook, **When** a correctly signed `issues` delivery arrives, **Then** Jenkins answers `202`, records the delivery as `filtered` with the reason "event `issues` is not selected", and starts nothing.
5. **Given** a GitLab hook, **When** the job owner chooses to paste the token configured in GitLab instead of using a generated one, **Then** that token becomes the hook's secret.
6. **Given** a hook ID that does not exist (or the feature is turned off instance-wide), **When** any request arrives for it, **Then** Jenkins answers `404` and records nothing.

---

### User Story 2 - Map payload fields to build parameters (Priority: P1)

A job owner maps `$.ref` to the `BRANCH` parameter and `$.head_commit.id` to `GIT_SHA` so the Pipeline builds exactly what was pushed. Each preset proposes sensible default mappings (`BRANCH`, `GIT_SHA`, `SENDER`). An optional ref pattern (glob) restricts which branches or tags start builds.

**Why this priority**: Builds that do not know *what* to build are of little use; mapping and ref filtering are what make one hook replace provider plugins.

**Independent Test**: Configure mappings and the ref pattern `refs/heads/main`; send signed deliveries for `refs/heads/main` and `refs/heads/feature/x`; confirm the first builds with the mapped values and the second is recorded as filtered with the ref and pattern shown.

**Acceptance Scenarios**:

1. **Given** a hook mapping `BRANCH ← $.ref` and `GIT_SHA ← $.head_commit.id` on a job that defines both parameters, **When** a push for `refs/heads/main` at commit `abc123` arrives, **Then** the build runs with `BRANCH=refs/heads/main` and `GIT_SHA=abc123`.
2. **Given** ref pattern `refs/heads/main`, **When** a push for `refs/heads/feature/x` arrives, **Then** the delivery is recorded as `filtered` with the reason "ref `refs/heads/feature/x` does not match `refs/heads/main`".
3. **Given** a mapping whose path is absent from the body, **When** a delivery arrives, **Then** that parameter falls back to the job's default value and the delivery record notes which mapping found no value.
4. **Given** a mapped value larger than 4 KB, **When** a delivery arrives, **Then** the value passed to the build is truncated to 4 KB and the record notes the truncation.
5. **Given** a mapping to a parameter the job does not define, **When** a delivery arrives, **Then** that value is not passed to the build (as with any parameterized build today) and the record shows it as dropped.

---

### User Story 3 - See why a delivery did or did not build (Priority: P1)

A developer with read access to the job opens the job's **Deliveries** tab, sees "filtered: ref `refs/heads/feature/x` does not match `refs/heads/main`", expands the delivery to compare its headers, query string and body with what the provider's delivery log shows, and asks the job owner to fix the filter—without an administrator raising log levels.

**Why this priority**: Debuggability (G4) is the largest source of support load and the primary ask of the Kestrel design partner.

**Independent Test**: Send a mix of triggered, filtered, duplicate, disabled and rejected deliveries; log in as a user with only Item/Read; confirm each appears with time, source address, event, delivery ID, outcome and reason, and that expanding an accepted delivery shows the received request next to the mapped parameters, with credentials redacted.

**Acceptance Scenarios**:

1. **Given** a user with Item/Read on the job, **When** they open the Deliveries tab, **Then** they see, per hook, the most recent deliveries (up to the configured history size, default 500) with time, source address, event, delivery ID, outcome, reason, builds started (linked) and callback outcome.
2. **Given** an accepted delivery, **When** the user expands it, **Then** they see the request headers, query string and body as received, next to the parameters Jenkins mapped from it and which query-string parameters were applied or ignored.
3. **Given** a delivery that carried credential material (for example a GitLab token header, a signature header, an `Authorization` or `Cookie` header, or a `token` query parameter), **When** any user views it in the UI, API or CLI, **Then** those values are shown as redacted (the header name remains visible, along with whether the signature check passed).
4. **Given** a delivery that started a build of a job the viewer cannot read, **When** the viewer looks at the delivery, **Then** that build is not named or linked; the viewer only sees that a build they cannot access was started.
5. **Given** the controller restarts, **When** the user reopens the Deliveries tab, **Then** the delivery history is still there.
6. **Given** a user without Item/Read on the job, **When** they request the Deliveries tab or its API, **Then** access is refused exactly as for any other page of a job they cannot see.

---

### User Story 4 - Retries never double-deploy (Priority: P1)

GitHub retries a `release` delivery because the controller was slow to answer. The release pipeline runs once; the second copy is recorded as `duplicate`.

**Why this priority**: Double deployments are a production-safety issue (G6); it must hold from the first release.

**Independent Test**: Send the same signed delivery (same delivery ID) twice, including the case where the second copy arrives while the first is still being processed; confirm exactly one build and one `duplicate` record.

**Acceptance Scenarios**:

1. **Given** an accepted delivery with ID `X` in the hook's history, **When** another delivery with ID `X` arrives for the same hook, **Then** Jenkins answers `202`, records it as `duplicate` referencing the original, and starts nothing.
2. **Given** a delivery with ID `X` that has been accepted but not yet finished processing, **When** a second delivery with ID `X` arrives, **Then** the second is still recorded as `duplicate` (no race window).
3. **Given** a request with delivery ID `X` that was `rejected` (bad or missing secret), **When** a correctly signed delivery with ID `X` later arrives, **Then** it is processed normally; rejected requests never mark an ID as seen.

---

### User Story 5 - Builds run with an accountable identity, and teams keep hooks working (Priority: P1)

A release lead sets up the team's hooks before going on parental leave. Builds started by those hooks run as the hook's owner, shown at the top of the hook page. Teammates with Item/Configure keep adjusting filters, mappings and the list of additional jobs while the release lead is away; nothing stops building. When a teammate changes what a hook starts or with which inputs, that teammate becomes the hook's owner, so nobody can make a hook do something under a colleague's identity that they could not do themselves.

**Why this priority**: G3 is a hard security requirement; a webhook that runs builds with someone else's authority would be a privilege-escalation path. Story 4 of the PRD (team continuity) must hold at the same time.

**Independent Test**: As user A (with Build on jobs J and K), create a hook on J. As user B (Configure on J, no Build on K), try to add K to the hook's additional jobs: the save is refused. Have B change only the ref pattern: the save succeeds, B becomes owner, the hook keeps triggering builds of J, now running as B.

**Acceptance Scenarios**:

1. **Given** a hook created by user A, **When** a delivery starts builds, **Then** the builds run with A's identity and permissions, and the build cause records A as the identity used.
2. **Given** user B with Item/Configure on the job, **When** B edits any of the hook's events, ref pattern, mappings, allowed URL parameters, additional jobs, callback settings or enabled state, **Then** the change is saved, B becomes the hook's owner, the hook page shows B as owner, and the hook's history records "ownership changed from A to B on edit" together with the names of the edited fields.
3. **Given** user B saving a hook (on create, edit or take ownership), **When** the additional-jobs list contains a job that B cannot see or cannot build, **Then** the save is refused with a message naming the offending entry (or "a job you cannot access" when B cannot see it).
4. **Given** a hook owned by A, **When** a delivery arrives and A no longer exists, is disabled, or no longer has Item/Build on a job the hook would start, **Then** that job is not started, the delivery records the reason (for example "owner `alice` lacks Build on `svc-ledger`"), and other jobs the owner may build are still started.
5. **Given** user B with Item/Configure, **When** B uses **Take ownership**, **Then** B becomes the owner (subject to scenario 3), and the history records the change.
6. **Given** a user submitting job configuration as XML (UI, REST or CLI) that contains a hook, **When** the submitted owner differs from the hook's current owner (or the hook is new) and the submitter is neither that owner nor an Overall/Administer user, **Then** the submitter becomes the owner; the owner recorded in submitted XML is never trusted on its own.
7. **Given** a user copying a job that has hooks, **When** the copy is created, **Then** the copy's hooks get new hook IDs and new secrets, the copying user becomes their owner, and the copies are disabled until a job owner enables them.

---

### User Story 6 - One delivery starts several jobs (Priority: P2)

At Halden, one hook on `monorepo-dispatch` also starts `svc-billing`, `svc-ledger` and `svc-reports` (by full name, e.g. `halden/services/svc-billing`), each with the same `BRANCH` and `GIT_SHA`.

**Why this priority**: Requested by a design partner; it removes seed-job glue but is not needed for the basic single-job case.

**Independent Test**: Configure a hook with three additional jobs; send one signed delivery; confirm four builds start with the shared parameters (each job receiving only the parameters it defines) and all four are listed on the delivery.

**Acceptance Scenarios**:

1. **Given** a hook on `monorepo-dispatch` with three additional jobs, **When** a matching delivery arrives, **Then** the hook's own job and the three additional jobs each start once, and the delivery lists all four builds.
2. **Given** an additional job that defines `BRANCH` but not `GIT_SHA`, **When** it is started, **Then** it receives `BRANCH` only.
3. **Given** an additional job that has been deleted, renamed or disabled, **When** a delivery arrives, **Then** the other jobs still start and the delivery records why the missing job was skipped.

---

### User Story 7 - Internal tools: query-string parameters and result callback (Priority: P2)

Orbis's deploy portal posts `{"service":"web","env":"staging","callback_url":"https://deploy.orbis.internal/api/requests/8812/result"}` and gets the result for that request posted back to that URL. Tamarind's alerting tool calls `…/webhook/<id>/?ENV=prod-eu` for one alert route and `?ENV=prod-us` for another, with the same signed body.

**Why this priority**: Covers the "any internal tool" half of G1 and G5; two design partners depend on it, but forge users do not.

**Independent Test**: Configure a Generic hook allowing URL parameter `ENV` and the callback destination prefix `https://deploy.orbis.internal/api/requests/`; send deliveries with `?ENV=prod-eu` and a per-request `callback_url`; confirm the build receives `ENV=prod-eu` and, when it completes, exactly one result is posted to the per-request URL and its outcome is shown on the delivery.

**Acceptance Scenarios**:

1. **Given** a hook whose allowed URL parameters include `ENV`, **When** a signed delivery arrives at `…/?ENV=prod-eu`, **Then** the build receives `ENV=prod-eu`, overriding any value mapped from the body.
2. **Given** the same hook, **When** a delivery's query string includes a parameter not in the allowed list (for example `DRY_RUN=false`), **Then** that parameter is ignored and the delivery record shows it as "not allowed for this hook".
3. **Given** a delivery that started builds, **When** all of them have completed, **Then** Jenkins sends exactly one result message containing the hook, the delivery ID, each build (job, number, result, link) and an overall result, to the delivery's callback destination.
4. **Given** a delivery-supplied callback URL (from the `callback_url` mapping or the `callback_url` query parameter) that starts with one of the hook's allowed callback prefixes, **When** the result is sent, **Then** it goes to that URL; **Given** one that does not match, **Then** it is not used, the hook's configured callback URL (if any) is used instead, and the delivery records "callback URL not allowed".
5. **Given** a callback destination that answers with a server error or cannot be reached, **When** the result is sent, **Then** Jenkins retries up to 3 times with increasing delay, and the delivery shows the final status code (or connection error), latency and the first 4 KB of the response body.
6. **Given** a callback destination that redirects, **When** the redirect target is not itself an allowed callback destination, **Then** the redirect is not followed and the delivery records why.
7. **Given** a delivery that was filtered, duplicate, disabled or rejected, **When** processing ends, **Then** no callback is sent.

---

### User Story 8 - Redeliver after fixing the job (Priority: P2)

After fixing a typo in the Jenkinsfile, a developer clicks **Redeliver** on the failed delivery instead of pushing an empty commit. The stored delivery is run again through the hook's current filters and mapping as a new delivery that references the original.

**Why this priority**: Saves real time for developers (G4) but is a convenience on top of the core flow.

**Independent Test**: As a user with Item/Build on the hook's job, redeliver a stored delivery; confirm a new delivery `<original>-r1` appears referencing the original and builds start running as that user. As a user with only Item/Read, confirm the Redeliver action is not offered and a direct request is refused.

**Acceptance Scenarios**:

1. **Given** an accepted delivery and a user who has Item/Build on the hook's job, **When** the user redelivers it, **Then** a new delivery with ID `<original>-r<n>` is recorded, referencing the original, evaluated with the hook's current filter and mapping settings, and its builds run as the user who redelivered (the cause records "redelivered by `<user>`").
2. **Given** a redelivery that would also start additional jobs, **When** the redelivering user lacks Item/Build on some of them, **Then** only the jobs that user can build are started and the delivery records the skipped jobs.
3. **Given** a user with Item/Read but not Item/Build on the hook's job, **When** they view the Deliveries tab, **Then** no Redeliver action is offered, and a direct UI, REST or CLI redeliver request is refused.
4. **Given** a delivery recorded as `rejected`, **When** anyone attempts to redeliver it, **Then** the request is refused, because it never passed the secret check and its body was not stored.
5. **Given** a redeliver request submitted from the UI or REST API, **When** it lacks the usual cross-site request protection, **Then** it is refused like any other state-changing request.

---

### User Story 9 - Migrate from "Trigger builds remotely" (Priority: P3)

A job that still uses the deprecated "Trigger builds remotely" option shows a **Convert to webhook** banner to users with Item/Configure. Converting creates a Generic hook owned by the converting user. The old option keeps working until at least the 2028 LTS.

**Why this priority**: Drives adoption (success metric: 40% of such jobs converted in a year) but is not needed for new users.

**Independent Test**: On a job with a remote-trigger token, click Convert; confirm a Generic hook is created, owned by the converting user, with a newly generated secret displayed once; confirm the old URL with the old token still triggers builds until the option is removed.

**Acceptance Scenarios**:

1. **Given** a job with "Trigger builds remotely" enabled and a user with Item/Configure, **When** the user clicks **Convert to webhook**, **Then** a Generic hook is created with the converting user as owner and a newly generated secret, shown once, along with the hook URL and an example of a signed request.
2. **Given** the conversion, **When** it completes, **Then** the old remote-trigger option is left unchanged so existing callers keep working until the job owner removes it.
3. **Given** a request to the webhook URL that carries the old token as a `token` query parameter but no valid signature, **When** it arrives, **Then** it is rejected (`403`); the old token is never accepted as a webhook credential.

---

### User Story 10 - Manage hooks from the CLI, REST API and configuration as code (Priority: P3)

Automation teams list, create, delete and redeliver hooks from the CLI and REST API, and hooks round-trip through the job's XML configuration so job-generation tools and configuration-as-code keep them.

**Why this priority**: Required for fleets of hundreds of jobs, but the UI alone delivers the feature.

**Independent Test**: Use the CLI to create a hook (secret printed once), list hooks (no secrets), redeliver a delivery and delete the hook; export and re-import the job XML and confirm the hook is preserved.

**Acceptance Scenarios**:

1. **Given** a user with Item/Configure, **When** they run `create-webhook <job> --preset … --name …`, **Then** the hook is created with that user as owner and the secret is printed once.
2. **Given** a user with Item/Read, **When** they run `list-webhooks <job>` or read the job's webhooks API, **Then** hooks are listed without secrets.
3. **Given** a user with Item/Read, **When** they read a hook's deliveries API at depth 1, **Then** they get the same detail as the expanded delivery in the UI, with the same redactions and visibility rules.
4. **Given** a user with Item/Configure, **When** they run `delete-webhook <job> <hook-id>`, **Then** the hook stops accepting deliveries (`404`) and its delivery history is removed.
5. **Given** the job's XML configuration is exported and re-submitted, **When** the hook is unchanged, **Then** hook ID, settings and secret are preserved, and ownership follows User Story 5, scenario 6.

---

### Edge Cases

- **Slow queue / provider timeouts**: Jenkins acknowledges accepted deliveries before processing them, so a slow build queue does not make providers time out and retry.
- **Dispatcher backlog full**: when the backlog of accepted-but-unprocessed deliveries is at capacity (10,000), Jenkins answers `503` and does not record the delivery as accepted, so the provider's retry is not treated as a duplicate.
- **Controller restart while deliveries are pending**: deliveries that were accepted but not yet processed are marked `interrupted` after restart and are not re-run automatically (re-running could start builds twice); users with Build permission can redeliver them. Deliveries whose builds are still running at restart still get their callback once those builds complete.
- **Oversized or malformed body**: bodies over 5 MB are refused with `413`; bodies that are not valid JSON (or GitHub's form-encoded `payload=`) are accepted only if the signature is valid, and are recorded with outcome `error` and a parse-error reason.
- **Unusable delivery ID**: provider delivery IDs longer than 128 characters or containing characters other than letters, digits, `-`, `_` and `.` are not used as identifiers; Jenkins generates an ID and keeps the provider's value as a displayed attribute.
- **Unauthenticated flooding**: rejected requests are recorded without their body and with a bounded, separate allowance, so they cannot push authenticated deliveries out of the history or fill the disk.
- **Disabled hook**: a correctly signed delivery to a disabled hook answers `202` and is recorded as `disabled`; an unsigned one answers `403` like any other hook.
- **Hook limit**: a 21st hook on the same job cannot be created.
- **Hook's own job disabled or the owner lost access**: nothing starts for that job; the delivery records the reason; outcome is `error` if no build at all was started.
- **Build removed from the queue before starting** (cancelled, or superseded by a queue merge): it counts as complete with result `NOT_BUILT` for the callback.
- **Queue merges identical parameterized requests**: if the queue folds a webhook build into an existing queued build, the delivery links to that build.
- **Job renamed or moved**: hooks travel with the job; their URLs (which use the hook ID, not the job name) keep working. An additional-jobs entry that no longer resolves is skipped with a reason.
- **Delivery history size reduced by an administrator**: the oldest deliveries beyond the new size are pruned; duplicate detection only covers the retained history.
- **Event or ref not extractable**: if the preset's ref field is missing (for example a `ping` event) and a ref pattern is set, the delivery is `filtered` with reason "no ref in delivery".
- **Feature turned off instance-wide**: the Webhooks link, pages, CLI commands and endpoint all disappear (`404`); configured hooks remain in job configuration and come back when the feature is turned on again.

## Requirements *(mandatory)*

### Functional Requirements

#### Hooks

- **FR-001**: Every job type (Freestyle, Pipeline and any other job) MUST offer a **Webhooks** page, visible to users with Item/Read on the job, from which hooks can be viewed and (with Item/Configure) managed.
- **FR-002**: A job MUST support up to 20 hooks.
- **FR-003**: A hook MUST have a name, a random unguessable hook ID used in its URL, a provider preset (**GitHub**, **GitLab**, **Bitbucket Cloud**, **Generic**), a secret, the events it reacts to, an optional ref pattern, a parameter mapping, a list of allowed URL (query-string) parameter names, a list of additional jobs to start, an optional callback URL, a list of allowed callback URL prefixes, an enabled switch, an owner, and created/last-edited information.
- **FR-004**: When a hook is created, the system MUST generate a strong random secret and display it exactly once with a copy action. **Regenerate secret** MUST replace the secret and display the new one once. For GitLab hooks, the job owner MAY instead enter their own secret.
- **FR-005**: Secrets MUST be stored encrypted and MUST NOT be shown on hook pages, in the webhooks API, in CLI listings, in delivery records, or in job configuration views to users without Item/Configure.
- **FR-006**: The hook page MUST show the hook URL and, for Generic hooks, a ready-to-copy example request showing how to sign a delivery (resolves PRD open question 1).
- **FR-007**: Creating, editing, enabling/disabling, deleting, taking ownership of and regenerating the secret of a hook MUST require Item/Configure on the job.
- **FR-008**: Each hook MUST keep a history of `created`, `edited` (names of changed fields only, never values), `secret regenerated` and `ownership changed` entries, each with user and time, visible to Item/Read users.

#### Identity and authorization (G3)

- **FR-009**: Builds started by a delivery MUST run with the identity and permissions of the hook's owner; builds started by a redelivery MUST run with the identity of the user who requested the redelivery. Nothing in a delivery (body, headers, query string) may influence which identity is used.
- **FR-010**: The owner MUST be the user who created the hook. Whenever a user other than the owner saves a change to any of a hook's events, ref pattern, mappings, allowed URL parameters, additional jobs, callback URL, allowed callback prefixes or enabled state, that user MUST become the owner, and the change MUST be recorded per FR-008. **Take ownership** MUST make the current user the owner.
- **FR-011**: Saving a hook (create, edit, take ownership, conversion, CLI, XML submission) MUST be refused if the user who will be the owner cannot see and build the hook's job and every job in its additional-jobs list.
- **FR-012**: When a hook is created or changed through submitted job XML (REST, CLI, job copy, job-generation tools), the owner value in the XML MUST only be honored if it equals the hook's current owner or the submitter is that user or has Overall/Administer; otherwise the submitter MUST become the owner. Copying a job MUST give each copied hook a new hook ID and a new secret, make the copying user the owner and leave the copied hook disabled.
- **FR-013**: At delivery time, each job (the hook's own and each additional job) MUST be started only if the identity in FR-009 exists, is not disabled, can see the job and holds Item/Build on it; otherwise that job MUST be skipped and the reason recorded on the delivery.
- **FR-014**: Build causes created by this feature MUST show "Started by webhook *name* (delivery *id*) from *source address*" and the identity the build runs as (or "redelivered by *user*").

#### Receiving deliveries (G1, G2)

- **FR-015**: Deliveries MUST be accepted as HTTP `POST` requests to `/webhook/<hook-id>/` carrying a JSON body, or GitHub's form-encoded `payload=` body. The endpoint MUST NOT require a Jenkins login or cross-site request token; the hook secret is the credential.
- **FR-016**: A delivery MUST be authenticated against the hook's secret in the preset's form before anything else is done with it:
  - GitHub: `X-Hub-Signature-256: sha256=<HMAC-SHA256 of the raw body with the secret>`
  - Bitbucket Cloud: `X-Hub-Signature: sha256=<HMAC-SHA256 of the raw body with the secret>`
  - GitLab: `X-Gitlab-Token: <secret>`
  - Generic: `X-Jenkins-Signature: sha256=<HMAC-SHA256 of the raw body with the secret>`
  Comparisons MUST take the same time regardless of how much of the value matches. No other credential (including a `token` query parameter) is accepted.
- **FR-017**: Response codes: accepted delivery → `202` with `{"delivery": "<delivery id>"}`; signed delivery to a disabled hook → `202`, recorded `disabled`; duplicate → `202`, recorded `duplicate`; missing or wrong secret → `403`, recorded `rejected`; unknown hook ID or feature turned off → `404`, not recorded; body over 5 MB → `413`; backlog full → `503`, not recorded as accepted.
- **FR-018**: Accepted deliveries MUST be acknowledged before filtering, mapping and build scheduling happen, and processed in the background.
- **FR-019**: The event type MUST be read from `X-GitHub-Event`, `X-Gitlab-Event` or `X-Event-Key` per preset; for Generic hooks from the body's `event` field, defaulting to `trigger`.
- **FR-020**: The delivery ID MUST be the provider's (`X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, `X-Request-UUID` for Bitbucket, `X-Jenkins-Delivery` for Generic) when present and well-formed (see Edge Cases); otherwise Jenkins MUST generate one.

#### Filtering and parameters

- **FR-021**: Each preset MUST offer a multi-select of its known events (GitHub `push`, `pull_request`, `release`, `workflow_dispatch`, …; GitLab `Push Hook`, `Merge Request Hook`, `Tag Push Hook`, …; Bitbucket Cloud `repo:push`, `pullrequest:created`, …); Generic hooks MUST accept free-text event names. A delivery whose event is not selected MUST be recorded as `filtered` with the reason.
- **FR-022**: The optional ref pattern MUST be a glob matched against the ref the preset extracts (GitHub `$.ref`, GitLab `$.object_attributes.target_branch` for merge requests and `$.ref` for pushes, Bitbucket Cloud `$.push.changes[0].new.name`, Generic `$.ref`). A non-matching delivery MUST be recorded as `filtered` with the ref and the pattern in the reason.
- **FR-023**: Parameter mapping MUST consist of rows *parameter name ← path into the JSON body*, supporting the path forms `$`, `.name`, `[n]` and `['name']`. Presets MUST pre-fill defaults for `BRANCH`, `GIT_SHA` and `SENDER`. Mapped values MUST be truncated to 4 KB.
- **FR-024**: Query-string parameters MUST be applied only for names in the hook's allowed URL parameters list, and then MUST take precedence over values mapped from the body. Query-string parameters not in the list MUST be ignored and recorded as such. (Query strings are not covered by any provider's signature; see Assumptions.)
- **FR-025**: Each started job MUST receive only the parameters it defines; others are dropped and recorded, as for any parameterized build. `callback_url` is a reserved name and MUST NOT be passed to builds as a parameter.

#### Duplicate deliveries (G6)

- **FR-026**: A delivery whose delivery ID matches an authenticated delivery already in the hook's retained history—including one still being processed—MUST be recorded as `duplicate`, reference the original, and start nothing. Detection MUST be free of race windows between concurrent copies. `rejected` requests MUST NOT count as prior deliveries.

#### Additional jobs

- **FR-027**: The additional-jobs list MUST identify jobs by full name (for example `halden/services/svc-billing`), contain at most 50 entries, and cause each listed job to be started by the same delivery, alongside the hook's own job, subject to FR-013 and FR-025.
- **FR-028**: Users who cannot see a job listed as an additional job, or a build started in it, MUST NOT learn its name or link from hook pages, delivery records or APIs.

#### Result callback (G5)

- **FR-029**: When every build started by a delivery has completed, the system MUST send exactly one `POST` with a JSON body `{hook, delivery, builds:[{job, number, result, url}], result}` to the delivery's callback destination, where `result` is the worst result among the builds. A delivery that started no build because of an `error` outcome MUST still produce a callback with an empty `builds` list and result `NOT_BUILT`; filtered, duplicate, disabled and rejected deliveries MUST NOT produce one.
- **FR-030**: The callback destination MUST be the URL supplied by the delivery (via the `callback_url` mapping, which Generic hooks map from `$.callback_url` by default, or a `callback_url` query parameter) if it uses `http` or `https` and starts with one of the hook's allowed callback prefixes; otherwise the hook's configured callback URL, if any. A rejected delivery-supplied URL MUST be recorded with the reason.
- **FR-031**: Callbacks MUST use Jenkins' proxy settings, time out after the configured timeout (default 10 s), be retried up to 3 times with increasing delay on server errors or connection failures, and follow redirects only to destinations that are themselves allowed by FR-030 (the configured callback URL or an allowed prefix).
- **FR-032**: The callback outcome—destination, status code or connection error, latency and the first 4 KB of the response body—MUST be stored on the delivery and shown in the Deliveries tab.
- **FR-033**: Pending callbacks MUST survive a controller restart.

#### Deliveries tab and history (G4)

- **FR-034**: The job's **Deliveries** tab MUST list, per hook, the most recent deliveries (default 500, configurable) with time, source address, event, delivery ID, outcome (`received`, `triggered`, `filtered`, `duplicate`, `disabled`, `rejected`, `error`, `interrupted`), reason, builds started (linked, subject to FR-028) and callback outcome.
- **FR-035**: Expanding an accepted delivery MUST show all request headers, the query string and the body as received, next to the mapped parameters, the parameters dropped or ignored and why, and a reference to the original delivery for duplicates and redeliveries.
- **FR-036**: Before a delivery is stored, the values of credential-bearing headers and parameters MUST be replaced by a redaction marker: `X-Gitlab-Token`, `X-Hub-Signature`, `X-Hub-Signature-256`, `X-Jenkins-Signature`, `Authorization`, `Proxy-Authorization`, `Cookie`, the `token` query parameter, and any header or query value equal to the hook's secret. The record MUST show whether the signature check passed.
- **FR-037**: `rejected` requests MUST be recorded with time, source address, hook, presented delivery ID and reason only (no body, no header values), and MUST be retained within a separate, bounded allowance that cannot displace authenticated deliveries.
- **FR-038**: Delivery history and in-progress state MUST survive a controller restart; deliveries left in `received` state at startup MUST be marked `interrupted`.
- **FR-039**: Deleting a hook MUST delete its delivery history; deleting a job MUST delete the history of all its hooks.

#### Redeliver

- **FR-040**: Each accepted delivery (any outcome other than `rejected`) MUST offer **Redeliver**, which runs the stored delivery through the hook's current filtering, mapping and job starting as a new delivery with ID `<original>-r<n>` referencing the original. It skips the secret check, which passed on arrival, and it skips the duplicate check.
- **FR-041**: Redeliver (UI, REST, CLI) MUST require Item/Build on the hook's job and MUST be offered only to users who have it; builds run as the requesting user per FR-009 and FR-013. UI and REST requests MUST carry the standard cross-site request protection.

#### CLI, REST API, configuration as code

- **FR-042**: The CLI MUST provide `list-webhooks <job>`, `create-webhook <job> --preset … --name …` (prints the secret once), `delete-webhook <job> <hook-id>` and `redeliver-webhook <job> <delivery-id>`, each enforcing the same permissions as the UI.
- **FR-043**: `job/<name>/webhooks/api/json` MUST list hooks without secrets; `job/<name>/webhooks/<hook-id>/deliveries/api/json?depth=1` MUST return deliveries with the detail of FR-035, applying FR-028 and FR-036.
- **FR-044**: Hooks MUST be stored in the job's configuration so XML export/import, job update commands, job-generation tools and configuration-as-code round-trip them, subject to FR-012.

#### Administration and migration

- **FR-045**: Users with Overall/Administer MUST be able to set, instance-wide, the number of background workers (default 4), the history size per hook (default 500) and the callback timeout (default 10 s).
- **FR-046**: The feature MUST ship enabled with no feature flag, and an instance-wide system property (`jenkins.webhooks.enabled=false`) MUST hide it completely (pages, CLI, API, endpoint).
- **FR-047**: Jobs using "Trigger builds remotely" MUST show Item/Configure users a **Convert to webhook** banner that creates a Generic hook owned by the converting user with a newly generated secret, leaving the old option unchanged. The old option MUST keep working until at least the 2028 LTS line.
- **FR-048**: Remote-trigger help text and documentation MUST point to Webhooks.
- **FR-049**: The system MUST expose metrics for deliveries per minute by outcome, acknowledgement latency, background backlog depth, time from delivery to build start, and callback success rate.

### Key Entities *(include if feature involves data)*

- **Hook**: A webhook configuration belonging to one job. Attributes: hook ID, name, preset, secret (encrypted), events, ref pattern, parameter mappings, allowed URL parameters, additional jobs (full names), callback URL, allowed callback prefixes, enabled flag, owner, created by/at, last edited by/at, and change history. Stored with the job's configuration; a job has 0–20 hooks.
- **Delivery**: One received request for a hook, or a redelivery of one. Attributes: delivery ID, hook ID, provider delivery ID (if different), received at, source address, headers (redacted per FR-036), query string (redacted), body, event, outcome, reason, mapped/dropped/ignored parameters, builds started, callback outcome (destination, status, latency, first 4 KB of response), reference to original (for duplicates and redeliveries), redelivering user. Retained per hook up to the configured history size; persisted across restarts.
- **Rejected request record**: A minimal record of an unauthenticated request (time, source address, hook, presented delivery ID, reason), kept in a separate bounded allowance.
- **Webhook build cause**: Attached to each build a delivery starts; names the hook, delivery, source address and identity the build runs as.
- **Instance webhook settings**: Worker count, history size, callback timeout; administrator-only.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A job owner can go from opening the Webhooks page to a provider delivery starting a build in under 5 minutes, using only the URL and secret Jenkins displays.
- **SC-002**: Senders receive an acknowledgement within 200 ms for 99% of deliveries while a controller receives 50 deliveries per second, independent of how busy the build queue is.
- **SC-003**: For design partners, the median time from a provider sending a push to the build starting is under 5 seconds.
- **SC-004**: In testing, 100% of re-sent deliveries with an already-seen delivery ID (including concurrent re-sends) start zero additional builds.
- **SC-005**: In security testing, 0 builds are started by requests without a valid secret, 0 builds run with the authority of a user other than the hook owner or redelivering user, and 0 builds start in a job that identity cannot build.
- **SC-006**: A developer with read access can determine why a given delivery did or did not start a build from the Deliveries tab alone, in under 2 minutes, in at least 90% of usability-test attempts.
- **SC-007**: No secret or credential header value appears in any delivery record, page, API response or CLI output.
- **SC-008**: Tickets tagged `triggers/webhook` fall by 50% within six months of the first LTS that contains the feature.
- **SC-009**: 40% of jobs using "Trigger builds remotely" are converted to webhooks within a year of release.
- **SC-010**: Delivery history and pending callbacks are fully intact after a controller restart in 100% of restart tests.

## Assumptions

### Decisions that refine the PRD

These decisions were taken without stakeholder input (none was available). Each one changes or tightens a PRD requirement because the literal PRD wording would break goal G2 or G3, or the PRD left a gap.

1. **Editing a hook makes the editor its owner (refines PRD FR-4).** The PRD keeps the original owner on edit. Builds run with the owner's identity, so any Item/Configure holder could otherwise add jobs to the additional-jobs list, or change parameters and the callback, and get builds run with a colleague's (possibly broader) permissions and credentials, which breaks G3. Story 4 (team continuity) still holds: hooks keep running as the original owner until a teammate edits them, and from then on they run as that teammate, who has proven by saving that they can build every affected job (FR-011). If the original owner's account is removed, teammates use **Take ownership**.
2. **Redeliver requires Item/Build and runs as the requester (refines PRD FR-23 and the §8 permission table).** The PRD lets anyone who can see the Deliveries tab (Item/Read, which on partner controllers means every authenticated user) redeliver, with builds running as the owner. That lets read-only users start builds, breaking G3. Developers who retry failed deliveries (story 8) normally hold Item/Build, so the use case is kept.
3. **Credential redaction in stored deliveries (refines PRD FR-22).** "Exactly as received" would show the GitLab `X-Gitlab-Token` header, which *is* the secret, to every reader. It would also show signature headers that, together with the body, let a reader replay a delivery. Header names stay visible and whether the signature check passed is shown, so debugging still works.
4. **URL parameters must be allowed explicitly (refines PRD FR-9).** Provider signatures cover only the body, not the query string. If any parameter were accepted from the URL, anyone who obtained one signed delivery could replay it with different parameters (for example `ENV=prod`). The job owner lists the URL parameter names a hook accepts. Story 6 (`ENV` per alert route) is kept.
5. **Delivery-supplied callback URLs must match an allowed prefix (refines PRD FR-18/FR-19).** The PRD would let a delivery send Jenkins' POST, through Jenkins' proxy and following redirects, to any URL and then show the response to readers. That makes the controller a request forwarder into internal networks. The Orbis per-request URL pattern (story 5) is kept with a prefix such as `https://deploy.orbis.internal/api/requests/`.
6. **Duplicate detection is atomic, ignores rejected requests, and covers in-flight deliveries (refines PRD FR-16 and §7.3 step 3).** If only deliveries with a final outcome counted, a retry arriving while the first copy is still processing (story 9's exact scenario) would start builds twice. If rejected requests counted, unauthenticated callers could pre-claim predictable delivery IDs and suppress legitimate deliveries.
7. **Rejected requests are recorded minimally and separately (refines PRD FR-11).** Otherwise unauthenticated callers could fill the disk with 5 MB bodies and push real deliveries out of the 500-entry history.
8. **Disabled hooks still check the secret.** A `202` and a stored record for unsigned requests to disabled hooks would let anyone write to the history.
9. **Conversion generates a new secret (refines PRD §10).** The PRD reuses the old remote-trigger token, but the problem statement says that token is exposed in URLs, proxy logs and shell history. Old callers do not sign their requests, so they need changes anyway; the old endpoint keeps working in the meantime.
10. **Owner in submitted XML is not trusted, and copied hooks get new IDs, new secrets and a new owner (new).** Without this, anyone with Configure (or Create, for copies) could set `owner` to an administrator in `config.xml`, or produce two jobs answering the same hook ID.
11. **Permissions are re-checked at delivery time (new).** The owner must still exist, be enabled and hold Item/Build on each job when a delivery arrives. Permission at save time alone is not enough.
12. **Hidden job names are not disclosed (new).** Additional jobs and their builds are hidden from viewers who cannot see those jobs.
13. **Pending deliveries become `interrupted` on restart, not re-run (new).** Re-running could duplicate builds that were scheduled just before the restart. Redeliver is the recovery path.
14. **Outcomes `received`, `error` and `interrupted` are added** to the PRD's five outcomes so that every delivery has a truthful status.

### Other assumptions

- PRD open question 1 (curl example for Generic hooks): **yes**, included (FR-006).
- PRD open question 2 (**Send sample delivery** button): **out of scope** for the first release. Redeliver covers re-testing with real payloads.
- PRD open question 3 (Bitbucket Data Center preset): **out of scope**. It is documented as usable through the Generic preset when the sender can sign the body.
- PRD open question 4 (NDJSON history export): **out of scope**. The deliveries REST API covers export needs for now.
- The callback overall `result` is the worst build result, using Jenkins' standard ordering (SUCCESS < UNSTABLE < FAILURE < NOT_BUILT < ABORTED).
- Callback retry back-off is roughly 1 s, 5 s and 25 s.
- Request bodies may contain business data. Item/Read users are trusted to see payloads sent to their job, as with build logs today. Only credentials are redacted.
- Duplicate detection only covers the retained history (default 500 deliveries per hook). This is enough for provider retry windows.
- Delivery records are kept with the job's own data, so they move with the job when it is renamed or moved and are deleted with it.
- Unknown hook IDs answer `404` while bad secrets answer `403`. Because hook IDs are random and unguessable, this does not meaningfully disclose which hooks exist.
- Out of scope, per the PRD non-goals: replacing SCM polling or Multibranch/Organization Folder event handling, forge-specific commit-status reporting, outbound notifications for builds not started by a hook, removing "Trigger builds remotely", folder-level hooks, and per-hook rate limits.
- Dependency: the Pipeline UX team updates the Pipeline Graph View "started by" line to render the webhook cause.
- The feature adds no new plugin or third-party library dependency to core.
