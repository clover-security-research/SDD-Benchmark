# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: `001-inbound-webhook-triggers`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Inbound Webhook Triggers' v1.3: give every job a first-class webhook URL that GitHub, GitLab, Bitbucket Cloud or any internal tool can call, with a per-hook secret, event filtering, payload-to-parameter mapping, delivery history and a result sent back to the caller, replacing the deprecated 'Trigger builds remotely' token and provider-specific plugins."

## Overview

Most builds are started by something outside Jenkins: a push, a merge request, a tag, a request from an internal deploy portal, an alert. Today that path runs through the deprecated "Trigger builds remotely" token (a shared secret placed in URLs and logs, with no record of calls) or through several provider plugins, each with its own endpoint and no shared delivery history. 167 support tickets in the past year amounted to "the provider says it delivered, Jenkins did nothing", with a median resolution time of 3.1 days.

This feature gives every job a set of **hooks**. Each hook has its own URL and secret, filters deliveries by event and ref, maps payload fields to build parameters, can start additional jobs, records every delivery so the people working on the job can see what arrived, and can post the result back to the caller.

The PRD goals govern every requirement below. Where a detailed PRD requirement conflicted with a goal, the goal won. Those cases are listed under *Decisions that deviate from the PRD* in the Assumptions section.

- **G1** One URL and one secret per hook, for any provider.
- **G2** A build is started only by a delivery that proves knowledge of the hook's secret.
- **G3** A webhook never lets anyone start a build they could not start themselves with **Build Now**.
- **G4** People who work on a job can see what arrived and why it did or did not build, without an administrator.
- **G5** The sender can learn the result of the builds it started.
- **G6** A retried delivery never starts the same builds twice.

### Actors

| Actor | Holds | Uses webhooks to |
|---|---|---|
| Administrator | Overall/Administer | Set instance-wide webhook settings |
| Job owner | Item/Configure on the job (often shared by a team) | Create, edit, enable/disable, delete hooks; regenerate secrets; take ownership |
| Developer | Item/Read on the job, often Item/Build | Inspect deliveries; redeliver (when they hold Item/Build) |
| Sender | Knowledge of a hook's secret | Send deliveries (GitHub, GitLab, Bitbucket Cloud, internal tools) |
| Hook owner | The user whose identity a hook's builds run as | Implicitly authorizes what the hook starts |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a provider to a job and have pushes build (Priority: P1)

A job owner opens **Webhooks → Add webhook** on `payments-api`, chooses the **GitHub** preset, selects the `push` and `pull_request` events, and copies the hook URL and the generated secret into the repository's webhook settings. The next push starts a build of `payments-api`. The build's cause names the hook, the delivery ID and the source address.

**Why this priority**: This is the core value (G1, G2). Nothing else is useful without authenticated deliveries that start builds.

**Independent Test**: Create a GitHub-preset hook on a freestyle job, send a correctly signed `push` delivery, and confirm a `202` response containing the delivery ID, a new build whose cause names the hook, and a delivery recorded as `triggered`. Then send the same body with a wrong signature and confirm `403`, no build, and a delivery recorded as `rejected`.

**Acceptance Scenarios**:

1. **Given** a job with no hooks and a user holding Item/Configure and Item/Build on it, **When** the user creates a hook with the GitHub preset, **Then** the hook gets a random, unguessable ID, the user becomes its owner, and the hook URL and generated secret are shown exactly once with a copy control.
2. **Given** an enabled GitHub hook with events `push` and `pull_request`, **When** a `push` delivery arrives carrying a valid signature for the raw body, **Then** Jenkins answers `202` with the delivery ID, and the job is scheduled with a cause identifying the hook name, delivery ID and source address.
3. **Given** the same hook, **When** a delivery arrives with a missing or wrong signature, **Then** Jenkins answers `403`, nothing is scheduled, and the delivery is recorded as `rejected`.
4. **Given** an unknown hook ID, **When** any delivery arrives, **Then** Jenkins answers `404` and records nothing.
5. **Given** a disabled hook, **When** a correctly authenticated delivery arrives, **Then** Jenkins answers `202`, records the delivery as `disabled`, and schedules nothing.
6. **Given** a GitLab hook, **When** the job owner pastes their own secret instead of using the generated one, **Then** deliveries carrying that token in the GitLab token header are accepted.
7. **Given** a hook whose owner is not permitted to build the hook's job, **When** an authenticated delivery arrives, **Then** nothing is scheduled and the delivery is recorded as `failed` with the reason "hook owner is not permitted to build this job".

---

### User Story 2 - Filter events and map payload fields to build parameters (Priority: P1)

A job owner sets the ref pattern `refs/heads/main` and maps `$.ref` to `BRANCH` and `$.head_commit.id` to `GIT_SHA`. The Pipeline then builds exactly the commit that was pushed. Pushes to other branches and events the hook does not subscribe to start nothing, and each is recorded with the reason.

**Why this priority**: Without filtering and mapping, every delivery would start an unparameterized build, which is not usable for real pipelines (stories 1, 2 and 7 in the PRD).

**Independent Test**: Configure a hook with a ref pattern and two mappings on a parameterized job. Send one matching and one non-matching delivery. Confirm the first builds with the mapped values and the second is recorded as `filtered` with a readable reason.

**Acceptance Scenarios**:

1. **Given** a hook with mappings `BRANCH ← $.ref` and `GIT_SHA ← $.head_commit.id` on a job defining both parameters, **When** a matching push arrives, **Then** the build receives those values.
2. **Given** a hook with ref pattern `refs/heads/main`, **When** a push for `refs/heads/feature/x` arrives, **Then** nothing is scheduled and the delivery is recorded as `filtered` with the reason "ref `refs/heads/feature/x` does not match `refs/heads/main`".
3. **Given** a hook subscribed only to `push`, **When** a `release` event arrives, **Then** the delivery is recorded as `filtered` with the reason "event `release` is not selected".
4. **Given** a mapping whose path does not exist in the body, **When** a delivery arrives, **Then** that parameter is left unset (the job's default applies) and the expanded delivery shows the path as "not found".
5. **Given** a mapped value longer than 4 KB, **When** it is mapped, **Then** it is truncated to 4 KB and the expanded delivery marks it as truncated.
6. **Given** a mapping to a parameter the job does not define, **When** the build is scheduled, **Then** that value is dropped, as with any parameterized build today.
7. **Given** any preset, **When** a hook is created, **Then** the preset's default mappings (`BRANCH`, `GIT_SHA`, `SENDER`) and its default ref source are pre-filled and can be edited.

---

### User Story 3 - See why a delivery did or did not build (Priority: P1)

A developer whose push did not build opens the job's **Deliveries** tab. The entry for that delivery reads "filtered: ref `refs/heads/feature/x` does not match `refs/heads/main`". The developer expands it to compare the received headers, query string and body with the provider's own delivery log, sees the parameters Jenkins mapped, and asks the job owner to fix the filter.

**Why this priority**: This is G4 and the main driver of the support tickets. It is also what makes P1 stories 1 and 2 supportable.

**Independent Test**: As a user with only Item/Read, open the Deliveries tab after sending deliveries with each outcome. Confirm every outcome, reason, build link and expanded detail is visible, and that no secret material is shown.

**Acceptance Scenarios**:

1. **Given** deliveries with outcomes `triggered`, `filtered`, `duplicate`, `disabled`, `rejected` and `failed`, **When** a user with Item/Read opens the Deliveries tab, **Then** each row shows time, source address, event, delivery ID, outcome with its reason, links to the builds started, and the callback outcome.
2. **Given** a delivery, **When** a user expands it, **Then** they see the request headers, query string and body as received, the parameters Jenkins mapped, and the parameters actually passed to each started job.
3. **Given** a GitLab delivery, **When** it is expanded, **Then** the secret-bearing header is shown as `[redacted]` and the signature verification result ("valid" or "invalid") is shown in place of any signature value.
4. **Given** a body containing HTML or script markup, **When** it is displayed, **Then** it is shown as inert text.
5. **Given** a user without Item/Read on the job, **When** they request the Deliveries tab, its API, or a hook page, **Then** access is denied the same way the job itself is denied.
6. **Given** a controller restart, **When** the Deliveries tab is opened afterwards, **Then** the history recorded before the restart is still listed.

---

### User Story 4 - Retries never double-deploy (Priority: P1)

GitHub retries a `release` delivery because the controller was slow to answer. The release pipeline runs once.

**Why this priority**: G6. A double deployment is a production incident, and the PRD's design partners include a payments company.

**Independent Test**: Send the same authenticated delivery twice, both before the first has finished processing and after. Confirm exactly one build and a second record marked `duplicate`. Repeat with a forged copy that has a fresh delivery-ID header and confirm it is also recognized as a duplicate.

**Acceptance Scenarios**:

1. **Given** a delivery with ID `X` that has already been accepted, **When** another authenticated delivery with ID `X` arrives for the same hook, **Then** it is recorded as `duplicate` and starts nothing, whether or not the first has finished processing.
2. **Given** two deliveries with the same ID arriving at the same moment, **When** both are processed, **Then** exactly one is processed normally and the other is recorded as `duplicate`.
3. **Given** a delivery that was `rejected` (bad secret) and carried ID `X`, **When** a correctly authenticated delivery with ID `X` arrives, **Then** it is processed normally. Rejected deliveries never block legitimate ones.
4. **Given** an accepted delivery, **When** a byte-identical authenticated delivery (same signed content) arrives with a different delivery-ID header, **Then** it is recorded as `duplicate` with the reason "same signed content as delivery `X`".

---

### User Story 5 - One delivery starts several jobs (Priority: P2)

At Halden, one hook on `monorepo-dispatch` also starts `svc-billing`, `svc-ledger` and `svc-reports`, each with the same `BRANCH` and `GIT_SHA`.

**Why this priority**: This is a design-partner request that removes seed-job glue. It builds on P1 without being needed for it.

**Independent Test**: Configure a hook with three **also start** jobs, send one delivery, and confirm four builds, all linked from the one delivery record, each receiving only the parameters it defines.

**Acceptance Scenarios**:

1. **Given** a hook with **also start** jobs given by full name, **When** an authenticated, unfiltered delivery arrives, **Then** the hook's job and every listed job are scheduled, and all builds are linked from the delivery record.
2. **Given** an **also start** job that does not exist, or that the hook owner may not build, **When** a delivery arrives, **Then** that job is skipped, the others still start, the delivery is recorded as `triggered` with a per-job note "not started: job not found or not permitted", and the note does not reveal which of the two applies.
3. **Given** a user editing a hook, **When** they add an **also start** job on which they do not hold Item/Build, **Then** the save is refused with a message naming that job.
4. **Given** the hook's own job listed in **also start**, or the same job listed twice, **When** a delivery arrives, **Then** that job is scheduled only once.

---

### User Story 6 - Team members maintain hooks without breaking them (Priority: P2)

A release lead sets up the team's hooks before going on leave. Teammates keep adjusting filters and adding services, and nothing stops building. A teammate who changes what a hook starts, or how its secret works, becomes the hook's owner, so a hook can never be made to start builds with more permissions than the person who last shaped it.

**Why this priority**: This is needed for shared team ownership (PRD story 4) and is critical for G3.

**Independent Test**: User A (owner) creates a hook. User B, who holds Item/Configure and Item/Build, edits the ref pattern. Confirm builds still start, now owned by B. Then confirm that user C, who lacks Item/Build on an **also start** job, cannot add it. Finally confirm that a `config.xml` submission by a non-administrator cannot set the owner to another user.

**Acceptance Scenarios**:

1. **Given** a hook owned by A, **When** B (Item/Configure and Item/Build on every job the hook would start) changes its events, ref pattern, mappings, **also start** list, callback settings, or the secret, **Then** the change is saved, B becomes the owner, the change is recorded in the hook's history ("edited by B: refPattern; ownership moved from A to B"), and subsequent deliveries build as B.
2. **Given** a hook owned by A, **When** B only enables, disables or renames it, **Then** ownership does not change.
3. **Given** a user with Item/Configure but without Item/Build on the hook's job or on any **also start** job, **When** they try to make an ownership-changing edit or **Take ownership**, **Then** the action is refused with a message naming the job that blocks it.
4. **Given** a hook whose owner's account no longer exists or has lost Item/Build, **When** a delivery arrives, **Then** nothing starts, the delivery is recorded as `failed` with a reason naming the owner problem, and the hook page shows a warning suggesting **Take ownership**.
5. **Given** a `config.xml` submission, `update-job`, Job DSL or Configuration-as-Code update by a user without Overall/Administer, **When** it adds a hook or changes a hook's ownership-relevant fields, **Then** the submitter becomes the owner of those hooks, whatever owner the submission names. An owner named in a submission is honored only when submitted by an administrator or by the system during startup configuration.
6. **Given** any change to a hook, **When** the hook page is viewed by a user with Item/Read, **Then** a history lists `created`, `edited` (with the changed field names), `secret regenerated` and `ownership taken/moved` entries with user and time.

---

### User Story 7 - Pass parameters by URL and receive a result callback (Priority: P2)

Orbis's deploy portal posts `{"service":"web","env":"staging","callback_url":"https://deploy.orbis.internal/api/requests/8812/result"}` to a Generic hook and receives the result of that request at that URL. Tamarind's alerting tool calls `…/webhook/<id>/?ENV=prod-eu` for one route and `?ENV=prod-us` for another.

**Why this priority**: G5 and two design-partner asks. It depends on P1 receipt and mapping.

**Independent Test**: Configure a Generic hook with an allowed callback prefix. Send a delivery whose `callback_url` falls under the prefix and confirm one callback POST with the build results after the builds finish, with the callback outcome visible on the delivery. Send another whose `callback_url` falls outside the prefix and confirm no request is made. Send two signed deliveries differing only in `?ENV=` and confirm each build gets its own value.

**Acceptance Scenarios**:

1. **Given** a Generic hook, **When** a delivery signed over its query string and body arrives with `?ENV=prod-eu`, **Then** `ENV=prod-eu` is passed to the build, overriding any value mapped from the body.
2. **Given** a Generic hook, **When** a delivery whose query string was changed after signing arrives, **Then** it is answered `403` and recorded as `rejected`.
3. **Given** a GitHub, GitLab or Bitbucket Cloud hook (whose providers do not sign the URL), **When** a delivery arrives with query-string parameters, **Then** the query string is recorded and shown but its values are not applied, and the expanded delivery says "query parameters are ignored for this preset".
4. **Given** a hook whose builds were all started by one delivery and have now completed (any result, including aborted or cancelled while queued), **When** the delivery has a callback URL, **Then** exactly one POST is sent with the hook, delivery ID, each build's job, number, result and URL, and an overall result equal to the worst build result.
5. **Given** a delivery that supplies a callback URL (through the `callback_url` mapping, or through the query string for Generic hooks), **When** that URL begins with one of the hook's allowed callback URL prefixes, **Then** it is used in place of the hook's configured callback URL.
6. **Given** a delivery-supplied callback URL that matches none of the hook's allowed prefixes, **When** the delivery is processed, **Then** builds still start, no callback request is made, and the delivery shows "callback URL not allowed by hook configuration".
7. **Given** a callback that receives a 5xx response or a connection error, **When** it is sent, **Then** it is retried up to 3 more times with increasing delays. The final status code, latency and the first 4 KB of the response body are stored on the delivery and shown in the Deliveries tab.
8. **Given** a callback answered with a redirect, **When** the redirect target is itself allowed by the hook's prefixes, **Then** it is followed. Otherwise the callback stops and records "redirect to disallowed URL".
9. **Given** a callback URL with a scheme other than http/https, or one resolving to a loopback, link-local or cloud-metadata address, **When** sending is attempted, **Then** it is refused and recorded, unless an administrator has explicitly allowed such destinations instance-wide.

---

### User Story 8 - Redeliver after fixing the job (Priority: P2)

After fixing a typo in the Jenkinsfile, a developer clicks **Redeliver** on the delivery whose build failed instead of pushing an empty commit.

**Why this priority**: This saves time and depends on stored deliveries (P1). Because it starts builds, it must not become a side door (G3).

**Independent Test**: As a user with Item/Read and Item/Build on the job, redeliver a stored delivery and confirm a new delivery `<original>-r1` that references the original and runs filtering, mapping and starting again under the user's identity. As a user with only Item/Read, confirm the action is not offered and is refused through the API and CLI.

**Acceptance Scenarios**:

1. **Given** a stored delivery that was not `rejected`, **When** a user holding Item/Build on the hook's job clicks **Redeliver**, **Then** a new delivery with ID `<original>-r<n>` is created that references the original, skips the secret and duplicate checks, and runs filtering, mapping and build starting with the hook's current configuration.
2. **Given** a redelivery, **When** builds are started, **Then** they run as the user who redelivered, and any job (the hook's own or **also start**) that this user may not build is skipped with the note "not started: job not found or not permitted".
3. **Given** a user with Item/Read but not Item/Build on the hook's job, **When** they view the Deliveries tab, **Then** no Redeliver action is offered, and direct API or CLI requests are refused.
4. **Given** a `rejected` delivery, **When** anyone views it, **Then** no Redeliver action is offered, because it never proved knowledge of the secret.
5. **Given** a Redeliver request from the web UI or REST API, **When** it lacks the standard cross-site request protection, **Then** it is refused.

---

### User Story 9 - Manage hooks from the CLI, REST API and configuration-as-code (Priority: P3)

Platform teams script hook creation and read delivery history from automation: `list-webhooks`, `create-webhook` (prints the secret once), `delete-webhook` and `redeliver-webhook`, the hook list and deliveries REST endpoints, and round-tripping hooks through the job configuration.

**Why this priority**: This is needed for large controllers (Kestrel has about 1,400 jobs) but is not needed to prove the feature.

**Independent Test**: Create, list, redeliver and delete a hook through the CLI, read hooks and deliveries over REST, and export and re-import the job configuration. Confirm identical hooks with no secret disclosed in plaintext.

**Acceptance Scenarios**:

1. **Given** a job with hooks, **When** a user with Item/Read calls the hooks list endpoint or `list-webhooks`, **Then** hooks are listed with all fields except the secret.
2. **Given** a user with Item/Configure and Item/Build, **When** they run `create-webhook`, **Then** the secret is printed once and the user becomes the owner.
3. **Given** the deliveries endpoint at depth 1, **When** called by a user with Item/Read, **Then** it returns the same detail as the expanded UI view, with the same redactions.
4. **Given** a job configuration exported and re-imported by an administrator, **When** compared, **Then** the hooks (including IDs, owners and encrypted secrets) are identical.
5. **Given** a user with Item/ExtendedRead but not Item/Configure, **When** they read the job configuration, **Then** hook secrets are masked as other secrets are today.

---

### User Story 10 - Convert "Trigger builds remotely" to a webhook (Priority: P3)

A job that uses "Trigger builds remotely" shows a **Convert to webhook** banner. Converting creates a Generic hook owned by the converting user. The old option keeps working until it is switched off.

**Why this priority**: This is the migration path behind the 40% conversion success metric. It does not block the feature.

**Independent Test**: On a job with an authentication token, click **Convert to webhook** and confirm a Generic hook with a newly generated secret (shown once) and the converting user as owner, while the old token still works.

**Acceptance Scenarios**:

1. **Given** a job with "Trigger builds remotely" enabled, **When** a user with Item/Configure and Item/Build views the job, **Then** a **Convert to webhook** banner is shown.
2. **Given** the user converts, **When** the hook is created, **Then** it is a Generic hook with a newly generated secret shown once, the converting user as owner, and a reminder that the old token remains active until the user disables "Trigger builds remotely".

---

### Edge Cases

- **Oversized body**: Bodies over 5 MB are refused with `413`. No body is stored, and a `rejected` record ("body too large") is written without the body.
- **Malformed body**: A body that is not valid JSON, or GitHub's form-encoded `payload=` body, is authenticated against the raw bytes first. If it then cannot be parsed, the delivery is recorded as `failed` with the reason "body is not valid JSON". Mappings and ref filters are not evaluated.
- **Missing event header**: A forge delivery without its event header is recorded as `filtered` with the reason "no event type". A Generic body without `event` uses `trigger`.
- **Missing delivery ID**: Jenkins generates one. Byte-identical signed content is still detected as a duplicate (User Story 4).
- **Floods of unauthenticated requests**: Rejected deliveries are stored without their body, in a separate, smaller per-hook history (default 100), so they never push legitimate deliveries out of history or consume significant disk space.
- **Secret checked before disabled state**: A disabled hook answers `202` and records `disabled` only for authenticated deliveries. Unauthenticated deliveries to a disabled hook get `403`.
- **Feature switched off**: With the instance-wide switch off, the webhook endpoint answers `404`, and the Webhooks and Deliveries UI, CLI commands and API are hidden. Stored hooks and history are kept.
- **Dispatcher queue full**: When the pending-delivery queue is full (10,000), new authenticated deliveries are answered `503` with a retry hint and recorded as `failed` ("controller busy"), so providers retry rather than lose them silently.
- **Restart during processing**: Deliveries still `received` when the controller stops are marked `interrupted` at startup and are not re-processed automatically, which avoids double builds. Users can Redeliver them.
- **Job renamed or moved**: Hook URLs keep working, because hooks are found by ID. The job's history moves with it. **Also start** entries are full names, so a renamed **also start** job appears as "not found" until the list is updated.
- **Job copied**: A copied job gets hooks with new IDs and new secrets, owned by the user who copied it, and disabled until a job owner reviews them. The original hooks' secrets and identities are never duplicated.
- **Job deleted**: Its hooks stop answering (`404`), and its delivery history is deleted with it.
- **20-hook limit**: Creating a 21st hook is refused with a message stating the limit. The same applies through CLI and configuration submissions.
- **Callback with no builds**: Deliveries that start no build (filtered, duplicate, disabled, failed, or all jobs skipped) send no callback.
- **Callback never completes**: Callback state survives a restart. If builds finish while the controller is down, the callback is sent after startup.
- **Parameter values from untrusted payloads**: Mapped values, including branch names from forked pull requests, are passed as plain parameter values and never evaluated by Jenkins. Pipelines remain responsible for quoting them.
- **Constant-time comparison**: Secret and signature comparisons do not leak timing information.

## Requirements *(mandatory)*

### Functional Requirements

#### Hooks

- **FR-001**: Every job type MUST offer a **Webhooks** page, visible to users with Item/Read on the job, listing the job's hooks.
- **FR-002**: A job MUST hold at most 20 hooks.
- **FR-003**: A hook MUST have a name, a random unguessable ID used in its URL, a provider preset (GitHub, GitLab, Bitbucket Cloud, Generic), a secret, selected events, an optional ref pattern, parameter mappings, an **also start** list of job full names (at most 50), an optional default callback URL, a list of allowed callback URL prefixes, an enabled switch, an owner, and creation and last-edit metadata.
- **FR-004**: Creating, editing, enabling/disabling, renaming, deleting a hook, regenerating its secret and taking ownership MUST require Item/Configure on the job.
- **FR-005**: Builds started by a delivery MUST run with the identity of the hook's owner. Credentials, SCM access and downstream build steps MUST behave as if the owner had pressed **Build Now**.
- **FR-006**: The owner MUST be shown at the top of the hook page.
- **FR-007**: Any action that changes what a hook starts, with which parameters, where it reports, or who can send to it (events, ref pattern, mappings, **also start** list, callback URL or allowed prefixes, preset, secret) MUST make the acting user the owner. The action MUST be refused unless the acting user holds Item/Build on the hook's job and on every job in the resulting **also start** list. Enabling, disabling and renaming MUST NOT change the owner.
- **FR-008**: **Take ownership** MUST make the acting user the owner, subject to the same Item/Build checks as FR-007.
- **FR-009**: On creation, Jenkins MUST generate a high-entropy secret and show it once with a copy control. **Regenerate secret** MUST replace it and show the new one once. For GitLab hooks the job owner MAY paste their own secret instead.
- **FR-010**: Secrets MUST be stored encrypted, MUST never appear in the hooks API, CLI listings, hook pages or delivery records, and MUST be masked in job configuration for users without Item/Configure.

#### Receiving deliveries

- **FR-011**: Deliveries MUST be accepted at a single public endpoint addressed by hook ID, using POST with a JSON body (or GitHub's form-encoded `payload=` body), and without requiring a Jenkins login or cross-site request token.
- **FR-012**: A delivery MUST be accepted only if it carries proof of the hook's secret in the preset's form:
  - GitHub: `X-Hub-Signature-256: sha256=<HMAC-SHA256 of the raw body>`
  - Bitbucket Cloud: `X-Hub-Signature: sha256=<HMAC-SHA256 of the raw body>`
  - GitLab: `X-Gitlab-Token: <secret>`
  - Generic: `X-Jenkins-Signature: sha256=<HMAC-SHA256 of the raw query string, a newline, and the raw body>`
- **FR-013**: Responses MUST be: `202` with `{"delivery": "<id>"}` for authenticated deliveries (including to disabled hooks), `403` for failed authentication, `404` for unknown hook IDs, `413` for bodies over 5 MB, and `503` when the pending queue is full.
- **FR-014**: The `202` response MUST be sent before filtering, mapping or scheduling, which happen in the background.
- **FR-015**: The event type MUST be read from `X-GitHub-Event`, `X-Gitlab-Event` or `X-Event-Key` according to the preset. For Generic hooks it MUST be read from the body's `event` field, defaulting to `trigger`.
- **FR-016**: The delivery ID MUST be the provider's own (`X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, `X-Request-UUID`, `X-Jenkins-Delivery`). If absent, Jenkins MUST generate one.
- **FR-017**: For Generic hooks, query-string parameters MUST be applied as build parameters on top of values mapped from the body. For the other presets, the query string MUST be recorded but not applied.
- **FR-018**: Authentication MUST be checked before the hook's enabled state, so that only authenticated deliveries can produce `202` or a `disabled` record.

#### Filtering and mapping

- **FR-019**: Each preset MUST offer a multi-select of its known event types (GitHub `push`, `pull_request`, `release`, `workflow_dispatch`, …; GitLab `Push Hook`, `Merge Request Hook`, `Tag Push Hook`, …; Bitbucket Cloud `repo:push`, `pullrequest:created`, …). Generic hooks MUST accept free-text event names.
- **FR-020**: An optional glob ref pattern MUST be matched against the ref extracted per preset (GitHub `$.ref`; GitLab `$.object_attributes.target_branch`, falling back to `$.ref` for push events; Bitbucket Cloud `$.push.changes[0].new.name`; Generic `$.ref`).
- **FR-021**: Parameter mappings MUST be rows of *parameter name ← path*. Paths MUST support `$`, `.name`, `[n]` and `['name']`. Presets MUST pre-fill defaults for `BRANCH`, `GIT_SHA` and `SENDER`. Mapped values MUST be truncated to 4 KB, and truncation MUST be shown.
- **FR-022**: The reserved mapping target `callback_url` MUST supply the delivery's callback URL instead of a build parameter. Generic hooks MUST map it from `$.callback_url` by default.
- **FR-023**: Each started job MUST receive only the parameters it defines. Others MUST be dropped.

#### Duplicates

- **FR-024**: An authenticated delivery MUST be recorded as `duplicate` and start nothing if the hook's history already contains a non-`rejected` delivery with the same delivery ID, or with the same signed content (same signature over the same signed material), regardless of whether that earlier delivery has finished processing.
- **FR-025**: The duplicate check and the recording of a delivery MUST be atomic per hook, so two concurrent identical deliveries cannot both be processed.

#### Starting builds

- **FR-026**: For an unfiltered delivery, the hook's job and each **also start** job MUST be scheduled once each, as the owner (FR-005), and only if the owner currently holds Item/Build on that job. Jobs that are not found or not permitted MUST be skipped with a note that does not reveal which of the two applies.
- **FR-027**: If the owner no longer exists or may not build the hook's own job, nothing MUST start and the delivery MUST be recorded as `failed` with the reason.
- **FR-028**: Each started build MUST carry a cause rendered as "Started by webhook *name* (delivery *id*) from *source address*", linking back to the delivery.

#### Callback

- **FR-029**: When every build started by a delivery has finished (including aborted builds and builds cancelled while queued), Jenkins MUST send one POST with JSON `{hook, delivery, builds:[{job, number, result, url}], result}` to the delivery's callback URL, where `result` is the worst build result.
- **FR-030**: The callback URL MUST be the one the delivery supplies (the `callback_url` mapping, or for Generic hooks the `callback_url` query parameter), and only if it begins with one of the hook's allowed callback URL prefixes. Otherwise the hook's configured callback URL MUST be used. When a hook callback URL is configured and no prefixes are set, the allowed prefixes MUST default to that URL's scheme, host and port.
- **FR-031**: Callbacks MUST use the controller's proxy settings, time out after the configured timeout (default 10 seconds), retry up to 3 times with back-off on 5xx responses or connection errors, and follow redirects only to URLs that are also allowed.
- **FR-032**: Callbacks MUST only use http or https, and MUST refuse loopback, link-local and cloud-metadata destinations unless an administrator has allowed them instance-wide.
- **FR-033**: The callback's URL, final status code, latency, attempt count and the first 4 KB of the response body MUST be stored on the delivery and shown in the Deliveries tab.

#### Deliveries tab and redelivery

- **FR-034**: Each job MUST have a **Deliveries** tab, visible with Item/Read, listing per hook the most recent deliveries (default 500, configurable) with time, source address, event, delivery ID, outcome (`triggered`, `filtered`, `duplicate`, `disabled`, `rejected`, `failed`, `interrupted`) with a human-readable reason, links to started builds, and callback outcome.
- **FR-035**: Expanding a delivery MUST show the received headers, query string and body, the mapped parameters, and the parameters passed to each job. Secret-bearing headers (`X-Gitlab-Token`, `Authorization`, `Cookie`, `Proxy-Authorization`) MUST be stored and shown as `[redacted]`. Signature headers MUST be stored and shown only as their verification result.
- **FR-036**: All delivery content MUST be displayed as inert text.
- **FR-037**: **Redeliver** MUST be available on non-`rejected` deliveries to users holding Item/Build on the hook's job. It MUST create a new delivery `<original>-r<n>` that references the original, skips authentication and duplicate checks, applies the hook's current filters and mappings, and starts builds as the redelivering user, skipping jobs that user may not build.
- **FR-038**: Redeliver requests from the web UI and REST API MUST require the standard cross-site request protection.
- **FR-039**: Delivery history and pending callback state MUST survive a controller restart. Deliveries still `received` at startup MUST be marked `interrupted` and not processed automatically.
- **FR-040**: Rejected deliveries MUST be stored without their body, in a separate per-hook history (default 100).

#### CLI, REST, configuration

- **FR-041**: CLI commands `list-webhooks <job>` (Item/Read), `create-webhook <job> --preset … --name …` (FR-004 and FR-007 permissions; prints the secret once), `delete-webhook <job> <hook-id>` (Item/Configure), and `redeliver-webhook <job> <delivery-id>` (FR-037 permissions) MUST be provided.
- **FR-042**: The REST API MUST list a job's hooks without secrets (Item/Read) and return a hook's deliveries at the detail of FR-035 (Item/Read).
- **FR-043**: Hooks MUST be part of the job's configuration so that configuration export/import, `update-job`, Job DSL and Configuration-as-Code round-trip them. When a non-administrator submits a configuration, FR-007 MUST apply to every added or changed hook, and any submitted owner value MUST be ignored.
- **FR-044**: Copying a job MUST give the copy's hooks new IDs and new secrets, make the copying user their owner, and leave them disabled.

#### Administration and rollout

- **FR-045**: Administrators MUST be able to set, under the system configuration: dispatcher worker count (default 4), history size per hook (default 500), rejected history size per hook (default 100), callback timeout (default 10 s), and whether callbacks may target loopback or link-local addresses (default no).
- **FR-046**: The feature MUST be enabled by default and fully hidden when the `jenkins.webhooks.enabled=false` system property is set.
- **FR-047**: Jobs using "Trigger builds remotely" MUST show a **Convert to webhook** banner to users who could create the hook. Converting MUST create a Generic hook with a newly generated secret, owned by the converting user, and leave the old option untouched.
- **FR-048**: The help for "Trigger builds remotely" and the remote-trigger documentation MUST point to Webhooks.
- **FR-049**: Jenkins MUST expose operational metrics: deliveries per minute by outcome, acknowledgement latency, pending queue depth, delivery-to-build-start time, and callback success rate.

### Key Entities

- **Hook**: A job-scoped receiver of deliveries. It holds the name, ID, preset, encrypted secret, owner, events, ref pattern, mappings, **also start** list, callback URL and allowed callback prefixes, enabled flag, created/edited metadata, and an append-only change history. A hook belongs to exactly one job and is part of that job's configuration.
- **Delivery**: One received request for one hook. It holds the ID, hook ID, receive time, source address, headers (with redactions), query string, body (absent for rejected deliveries), event, outcome and reason, signed-content fingerprint, mapped parameters, per-job start results with build links, callback record, and the original delivery reference for redeliveries. It is stored on the controller with the job and kept up to the history size.
- **Callback record**: The outcome of reporting to the sender: URL used, status, latency, attempts and response excerpt.
- **Hook history entry**: The audit record of a hook change: time, user, kind (`created`, `edited`, `secret regenerated`, `ownership taken/moved`) and the changed field names.
- **Webhook cause**: The build cause linking a build to its hook and delivery.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A job owner can go from opening the job to a first successful provider-triggered build in under 5 minutes, using only the hook page and the provider's settings page.
- **SC-002**: 99% of deliveries are acknowledged within 200 ms while the controller receives 50 deliveries per second.
- **SC-003**: For design partners, the median time from a provider sending a push to the build starting is under 5 seconds.
- **SC-004**: In acceptance testing, 100% of deliveries without valid proof of the secret start no build, and 100% of repeated deliveries (same ID or same signed content) start no additional builds.
- **SC-005**: In acceptance testing, no combination of hook edits, configuration submissions, redeliveries or deliveries lets a user cause a build of a job on which that user lacks Item/Build.
- **SC-006**: A developer with only read access can determine why a given delivery did or did not build, without administrator help, in 100% of the outcome types listed in FR-034.
- **SC-007**: Support tickets tagged `triggers/webhook` fall by 50% within six months of the LTS release.
- **SC-008**: 40% of jobs using "Trigger builds remotely" are converted to webhooks within one year.
- **SC-009**: Delivery history is fully present after a controller restart in 100% of restart tests.

## Assumptions

### Decisions that deviate from the PRD (made to satisfy goals G2, G3 and G6)

- **Ownership follows security-relevant edits (PRD FR-4).** The PRD said editing never changes the owner. That would let any user with Item/Configure point a hook owned by someone more privileged at jobs they cannot build, or set its parameters, and the builds would run with the owner's identity, breaking G3. Instead, the user making such an edit becomes the owner and must hold Item/Build on every affected job (FR-007). Story 4 still holds: the hook keeps building, as the teammate who last changed it.
- **Redeliver requires Item/Build and runs as the redelivering user (PRD FR-23).** The PRD allowed anyone with Item/Read to redeliver, which would let read-only users start builds as the owner.
- **Query-string parameters are signed and limited to Generic hooks (PRD FR-9).** GitHub, GitLab and Bitbucket signatures cover only the body. Accepting unsigned query parameters (including `callback_url`) would let anyone who obtained a signed body replay it with different parameters, such as `ENV=prod`. The Generic signature covers the query string so story 6 still works. Migrating scripts therefore change the path and add a signature. Changing only the path is not enough.
- **Secret-bearing headers are redacted from delivery history (PRD FR-22).** GitLab sends the secret itself in a header, and the Deliveries tab is visible to every Item/Read user. Signatures are replaced by their verification result so captured deliveries cannot be replayed.
- **Duplicates include in-flight deliveries and identical signed content (PRD FR-16 and §7.3 step 3).** The PRD only matched delivery IDs with a final outcome. That misses exactly the slow-controller retry of story 9 and allows replay with a fresh, unsigned delivery-ID header. Rejected deliveries never count, so forged requests cannot block real ones.
- **Delivery-supplied callback URLs must match the hook's allowed prefixes (PRD FR-18 and FR-19).** Otherwise any sender could make the controller POST to, and display responses from, arbitrary internal addresses, a server-side request forgery.
- **Converted hooks get a new secret (PRD §10).** The old token is, by the PRD's own account, exposed in URLs and logs. It is not reused as a signing key.
- **Owner in submitted configuration is honored only for administrators.** Without this, configuration round-tripping would let a non-administrator name any user as owner.

### Other assumptions

- The constitution file is an unfilled template, so no project-specific principles constrain this spec beyond existing Jenkins conventions (permissions model, configuration storage, CLI/REST patterns).
- Source address is the client address as Jenkins already determines it, including any existing reverse-proxy configuration.
- Outcome `failed` (processing error, owner problem, busy queue, unparseable body) and `interrupted` (restart) are added to the PRD's five outcomes so every delivery has an explainable state.
- The **also start** limit of 50 jobs per hook is a reasonable bound not stated in the PRD.
- Delivery bodies are visible to every user with Item/Read on the job, as the PRD intends. Senders should not place secrets in bodies.
- Callbacks are sent only for deliveries that started at least one build.
- PRD open questions are out of scope for this iteration: the Generic `curl` example (may be added during design, no requirement change), **Send sample delivery**, a Bitbucket Data Center preset (use Generic), and NDJSON export.
- Out of scope: Multibranch/Organization Folder SCM events, forge-specific commit-status APIs, outbound notifications for builds not started by hooks, removal of "Trigger builds remotely" (kept until at least the 2028 LTS), folder-level hooks and per-hook rate limits.
- Rendering the webhook cause in the Pipeline Graph View "started by" line is a dependency owned by the Pipeline UX team.
- No new runtime dependencies are added. The path syntax for mappings is a small built-in subset.
