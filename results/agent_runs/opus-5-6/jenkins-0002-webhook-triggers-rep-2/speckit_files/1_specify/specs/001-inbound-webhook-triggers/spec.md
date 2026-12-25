# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: `001-inbound-webhook-triggers`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Inbound Webhook Triggers (v1.3): Give every job a first-class webhook URL that GitHub, GitLab, Bitbucket or any internal tool can call, with a per-hook secret, event filtering, payload-to-parameter mapping and a result sent back to the caller, so teams stop wiring the deprecated 'Trigger builds remotely' token and four different plugins into their pipelines."

**Terms used throughout**

- *Job owner*: a person holding Item/Configure on the job. Several people usually share this.
- *Hook owner*: the one user whose identity a hook's builds run under.
- *Target jobs*: the hook's own job plus every job in its **Also start** list.
- *Sender*: the external system calling the hook URL.
- *Authenticated delivery*: a delivery that passed the checks in FR-013 to FR-016.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start a build from a provider event (Priority: P1)

A job owner opens **Webhooks → Add webhook** on `payments-api`, chooses GitHub, ticks `push` and `pull_request`, copies the URL and the once-shown secret into the repository settings, and the next push starts a build.

**Why this priority**: This is the core value. Without an authenticated delivery that starts a build, nothing else in the feature matters.

**Independent Test**: Create one hook per preset, send a correctly signed sample event to each, and confirm that a build starts; send the same event with a wrong secret and confirm that none does.

**Acceptance Scenarios**:

1. **Given** a job owner who may also build the job, **When** they create a GitHub hook, **Then** they see its URL and a generated secret with a copy button, and the secret cannot be viewed again after leaving the page.
2. **Given** an enabled GitHub hook reacting to `push`, **When** GitHub sends a correctly signed push, **Then** the sender receives `202` with the delivery ID and one build starts, showing "Started by webhook *name* (delivery *id*) from *source IP*".
3. **Given** any hook, **When** a delivery arrives with a missing or wrong secret or signature, **Then** the sender receives `403`, no build starts, and a `rejected` entry appears in the history.
4. **Given** no hook with the called ID, **When** a delivery arrives, **Then** the sender receives `404`.
5. **Given** a disabled hook, **When** an authenticated delivery arrives, **Then** the sender receives `202`, the delivery is recorded as `disabled`, and no build starts.
6. **Given** a hook whose owner no longer has permission to build the job, **When** an authenticated delivery arrives, **Then** no build starts and the history gives the reason.

---

### User Story 2 - Build exactly what was pushed (Priority: P1)

A job owner limits a hook to certain events and refs, and maps `$.ref` to `BRANCH` and `$.head_commit.id` to `GIT_SHA`, so the Pipeline builds exactly the pushed revision.

**Why this priority**: Real jobs need parameters and filtering; without them every event starts an undifferentiated build.

**Independent Test**: Configure mappings and a ref pattern, send matching and non-matching events, and check the build's parameters and the recorded reasons.

**Acceptance Scenarios**:

1. **Given** the mappings above, **When** a matching push arrives, **Then** the build receives `BRANCH` and `GIT_SHA` with the values from the body.
2. **Given** the ref pattern `refs/heads/main`, **When** a push for `refs/heads/feature/x` arrives, **Then** no build starts and the reason names both the ref and the pattern.
3. **Given** a mapping to a parameter the job does not define, **When** a delivery arrives, **Then** the build starts without that parameter.

---

### User Story 3 - See why a push did or did not build (Priority: P1)

A developer with Item/Read opens the job's **Deliveries** tab, sees "filtered: ref `refs/heads/feature/x` does not match `refs/heads/main`", and expands the delivery to compare headers and body with the provider's log.

**Why this priority**: "The provider says it delivered, Jenkins did nothing" is the largest support cost this feature is meant to remove.

**Independent Test**: Send deliveries producing each outcome, then sign in as a user with only Item/Read and confirm each can be explained without administrator help and without any credential being visible.

**Acceptance Scenarios**:

1. **Given** deliveries with different outcomes, **When** a developer opens the tab, **Then** each row shows time, source IP, event, delivery ID, outcome with reason, builds and callback outcome.
2. **Given** a GitLab delivery, **When** a developer expands it, **Then** all header names, the query string, the body and the mapped parameters are shown, but the `X-Gitlab-Token` value is replaced by a redaction marker.
3. **Given** a value mapped to a password-type parameter, **When** the delivery is viewed in the UI or API, **Then** that value is masked everywhere it is shown, including in the body and query string.
4. **Given** a delivery that started a job the viewer cannot see, **When** the viewer expands it, **Then** neither the job's name nor a link to it is revealed.
5. **Given** a body containing HTML or script, **When** it is displayed, **Then** it appears as inert text.

---

### User Story 4 - Retries never double-deploy (Priority: P1)

GitHub retries a `release` delivery because the controller was slow to answer. The release pipeline runs once.

**Why this priority**: A duplicate production deployment is the most damaging normal-operation failure of this feature.

**Independent Test**: Send the same delivery repeatedly, sequentially, simultaneously and across a restart, and count the builds.

**Acceptance Scenarios**:

1. **Given** a processed delivery, **When** the same delivery ID arrives again, **Then** it is recorded as `duplicate` and starts nothing.
2. **Given** two copies of a delivery arriving at the same moment, **When** both are processed, **Then** exactly one starts builds.
3. **Given** an unauthenticated request using delivery ID X, **When** an authenticated delivery with ID X arrives later, **Then** the authenticated delivery is processed normally.
4. **Given** an accepted delivery that is not yet processed, **When** the controller restarts, **Then** the delivery is processed after startup without starting any target job twice.

---

### User Story 5 - Start several jobs from one push (Priority: P2)

A job owner adds `svc-billing`, `svc-ledger` and `svc-reports` to the **Also start** list of one hook on `monorepo-dispatch`; one push starts all of them with the same `BRANCH` and `GIT_SHA`.

**Why this priority**: It replaces seed jobs and glue for monorepo teams, but single-job hooks deliver value without it.

**Independent Test**: Configure three extra jobs, send one delivery, and verify that each builds with the parameters it defines; repeat with permissions missing for the editor and for the hook owner.

**Acceptance Scenarios**:

1. **Given** a hook with three also-start jobs that its owner may build, **When** a delivery passes the filters, **Then** four builds start and all are linked from the delivery.
2. **Given** an editor without Item/Build on `prod-deploy`, **When** they try to add it to **Also start**, **Then** the save is refused even if the hook owner may build `prod-deploy`.
3. **Given** the hook owner has lost Item/Build on one target job, **When** a delivery arrives, **Then** the other jobs start and the skipped one is recorded with its reason.

---

### User Story 6 - A team maintains hooks together (Priority: P2)

A release lead sets up hooks before parental leave. Teammates keep adjusting filters and adding services, and builds keep starting.

**Why this priority**: Hooks that depend on one person's presence are an operational risk for every team.

**Independent Test**: Create a hook as user A, edit it as user B with equivalent permissions, and confirm that builds still run as A; then have B take ownership.

**Acceptance Scenarios**:

1. **Given** a hook owned by A, **When** B, who may configure the job and build all target jobs, changes its ref pattern, **Then** A remains the owner, builds continue, and the change log shows B, the time and the field name.
2. **Given** a hook owned by A, **When** B takes ownership, **Then** B becomes the owner only if B may build every target job.
3. **Given** a non-administrator, **When** they submit a job configuration naming someone else as a hook's owner, **Then** that person does not become the owner.
4. **Given** the hook owner's account is removed or disabled, **When** a delivery arrives, **Then** nothing starts, the history says so, and the hook page prompts a job owner to take ownership.

---

### User Story 7 - Redeliver after a fix (Priority: P2)

After fixing a typo in the Jenkinsfile, a developer who may build the job clicks **Redeliver** instead of pushing an empty commit.

**Why this priority**: It closes the debugging loop, but depends on delivery history.

**Independent Test**: Redeliver a stored delivery as a user with Item/Build, as one with only Item/Read, and for a rejected delivery.

**Acceptance Scenarios**:

1. **Given** a user with Item/Build on all target jobs, **When** they redeliver, **Then** a new delivery referencing the original is processed with the hook's current configuration, and the requester is recorded.
2. **Given** a user with only Item/Read, **When** they try to redeliver by UI, CLI or API, **Then** the request is refused.
3. **Given** a `rejected` delivery, **When** anyone tries to redeliver it, **Then** the request is refused.
4. **Given** a user who may build the hook's job but not one also-start job, **When** they redeliver, **Then** that also-start job is skipped with a recorded reason.

---

### User Story 8 - Report the result to the caller (Priority: P2)

A deploy portal posts `{"service":"web","env":"staging","callback_url":"https://deploy.orbis.internal/api/requests/8812/result"}` and gets the result for that request posted back to that URL.

**Why this priority**: It is the primary ask of portal integrations, but builds are useful without it.

**Independent Test**: Approve a test receiver, send a delivery naming a URL on it, and check that one callback arrives after all builds finish; repeat with unapproved destinations and redirects.

**Acceptance Scenarios**:

1. **Given** a hook that allows `deploy.orbis.internal` and an administrator who has approved that internal host, **When** all builds of the delivery complete, **Then** one callback with every build's result and an overall result is sent to the delivery's URL.
2. **Given** a delivery naming a host the hook does not allow, **When** its builds complete, **Then** no request is made and the callback outcome says that the destination is not allowed.
3. **Given** an allowed destination that redirects to a disallowed one, **When** the callback is sent, **Then** the redirect is not followed and nothing from the disallowed destination is contacted or stored.
4. **Given** a receiver answering with a server error, **When** the callback is sent, **Then** it is retried up to 3 times and the final status, latency and start of the response are shown on the delivery.

---

### User Story 9 - Serve several environments by URL (Priority: P2)

An ops engineer copies two URLs from the hook page, one for `ENV=prod-eu` and one for `ENV=prod-us`, into two alert routes. The alerting tool sends the same signed body to both.

**Why this priority**: It enables alert-driven runbooks and migration from today's remote triggers, for a subset of users.

**Independent Test**: Generate two parameter URLs, call both with the same signed body, then alter a parameter in one URL and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** a Generic hook, **When** a job owner enters `ENV=prod-eu`, **Then** the hook page produces a ready-to-paste URL that carries proof that its parameters were approved by someone holding the secret.
2. **Given** that URL and a correctly signed body, **When** it is called, **Then** the build receives `ENV=prod-eu`, even if the body maps another value to `ENV`.
3. **Given** that URL with `ENV` altered and an otherwise valid signed body, **When** it is called, **Then** the sender receives `403` and no build starts.

---

### User Story 10 - Convert a remote-trigger job (Priority: P3)

The owner of a job using "Trigger builds remotely" clicks **Convert to webhook** in a banner and gets a Generic hook with instructions for updating callers.

**Why this priority**: It drives adoption, but the old option keeps working in the meantime.

**Independent Test**: Convert a job, call the new hook, and confirm that the old trigger still works until it is explicitly removed.

**Acceptance Scenarios**:

1. **Given** a job with a remote-trigger token, **When** a job owner converts it, **Then** a Generic hook owned by that user is created with a newly generated secret, and the page explains how to sign requests.
2. **Given** a converted job, **When** an existing caller uses the old token URL, **Then** it still works until a job owner removes the old option.

---

### User Story 11 - Manage hooks by CLI, API and configuration (Priority: P3)

A platform team lists, creates and deletes hooks, inspects deliveries and redelivers from scripts, and keeps hooks in job configuration as code.

**Why this priority**: It matters at scale, but the UI covers first use.

**Independent Test**: Perform every operation by CLI/API and confirm the same permission results and redaction as in the UI; round-trip a job's configuration unchanged.

**Acceptance Scenarios**:

1. **Given** a user with Item/Configure and Item/Build, **When** they create a hook by CLI, **Then** the secret is printed once.
2. **Given** a user with Item/Read, **When** they list hooks or deliveries by API, **Then** they get the same information, redactions and masking as in the UI.
3. **Given** an exported job configuration, **When** it is submitted unchanged to the same job, **Then** hook IDs, secrets, owners and settings are unchanged.
4. **Given** a job with hooks, **When** it is copied, **Then** the copy's hooks have new IDs and secrets, belong to the person copying, and are disabled.

### Edge Cases

- **No delivery ID sent**: Jenkins generates one; retries of that delivery cannot be recognised, and the hook page says so for Generic hooks.
- **Delivery ID that is overlong or has unsafe characters**: answered `400`; it never influences where data is stored.
- **Body over 5 MB**: answered `413` without reading the remainder. **Non-`POST`**: answered `405`.
- **Authenticated body that is not valid JSON, or is nested excessively**: recorded as `failed` with the reason.
- **Processing backlog full**: answered `503`, not `202`, and the delivery ID is not marked as seen, so the provider's retry succeeds.
- **History cannot be written**: answered `503`; Jenkins never acknowledges a delivery it could lose.
- **Ref pattern set but the event carries no ref**: `filtered`, with that reason.
- **Mapped path not present in the body**: the parameter is treated as unmapped, so the job's default applies.
- **Also-start job deleted, disabled or not visible to the hook owner**: skipped with a reason; the others start.
- **Also-start job renamed or moved**: the hook follows it, still subject to the hook owner's permission.
- **Duplicate entries, or the hook's own job, in Also start**: each job starts at most once per delivery.
- **Two deliveries merged by the queue into one build**: both link to that build and both send their callback.
- **Queued build cancelled before it starts**: counted as completed and not built, so the callback is still sent.
- **No build started**: no callback is sent.
- **Hook deleted while deliveries are pending**: pending deliveries start nothing; callbacks for builds already started are dropped.
- **Provider "ping" events**: authenticated and recorded as `filtered`.

## Requirements *(mandatory)*

### Functional Requirements

#### Hooks and ownership

- **FR-001**: Every buildable job of any type MUST offer a **Webhooks** link and allow up to 20 hooks.
- **FR-002**: A hook MUST have a name, an unguessable unique hook ID, a preset (GitHub, GitLab, Bitbucket Cloud, Generic), a secret, events, an optional ref pattern, parameter mappings, an **Also start** list, an optional callback URL, an optional list of allowed callback hosts, and an enabled switch.
- **FR-003**: Creating, editing, enabling, disabling and deleting a hook, taking ownership and regenerating its secret MUST require Item/Configure on the job.
- **FR-004**: Creating a hook, taking ownership, regenerating or replacing a secret, generating a parameter URL (FR-016), and any edit MUST additionally require the acting user to hold Item/Build on every target job of the resulting hook. Disabling or deleting a hook, or only removing also-start jobs, MUST NOT require this. A refusal MUST NOT reveal the names of jobs the user cannot see.
- **FR-005**: The creator MUST be the initial hook owner. Editing MUST NOT change the owner. The owner MUST be shown at the top of the hook page.
- **FR-006**: Except for an administrator, no user may make anyone but themselves a hook's owner, by any route, including configuration submission, job creation, copy, import and CLI. A submitted hook whose owner is neither its current owner nor the submitter MUST be assigned to the submitter. Creator, editor and timestamp fields MUST be set by the system, not accepted from non-administrators.
- **FR-007**: The rules in FR-003 to FR-006 MUST apply equally to the UI, CLI, API and job-configuration submissions.
- **FR-008**: Before becoming an owner, the user MUST be told that builds will run with their permissions and that people able to change the target jobs influence what those builds do.
- **FR-009**: Jenkins MUST generate a cryptographically strong secret on creation and show it exactly once. **Regenerate secret** MUST invalidate the previous one immediately. For GitLab only, a job owner may supply their own secret of at least 16 characters. An empty or missing secret MUST never authenticate a delivery.
- **FR-010**: Secrets MUST be stored encrypted and MUST NOT appear in pages, list or delivery output, logs, change entries, or configuration shown to users who lack Item/Configure.
- **FR-011**: Hook IDs MUST be unique across the controller. Copied hooks, or submitted hooks whose ID belongs to another job, MUST receive a new ID and secret and be disabled until a job owner enables them.

#### Receiving and authentication

- **FR-012**: Jenkins MUST accept `POST /webhook/<hook-id>/` with a JSON body of up to 5 MB, or GitHub's form-encoded `payload=` body, without a Jenkins login or cross-site-request token. This exemption MUST cover only this endpoint, and any Jenkins session or credentials sent with the call MUST be ignored.
- **FR-013**: A delivery MUST be authenticated against the body exactly as received, before its content is interpreted, in the preset's form:
  - GitHub: `X-Hub-Signature-256: sha256=<HMAC-SHA256 of the body with the secret>`
  - Bitbucket Cloud: `X-Hub-Signature: sha256=<HMAC-SHA256 of the body with the secret>`
  - GitLab: `X-Gitlab-Token: <secret>`
  - Generic: `X-Jenkins-Signature: sha256=<HMAC-SHA256 of the body with the secret>`
- **FR-014**: Only the form belonging to the hook's preset MUST be accepted; weaker algorithms MUST NOT be. Comparison MUST NOT leak information through timing.
- **FR-015**: Any hook MUST accept build parameters, and `callback_url`, from the URL query string; these take precedence over values mapped from the body. Extra fields in a form-encoded body MUST NOT be treated as query parameters.
- **FR-016**: Because body signatures do not cover the URL, a non-empty query string on a GitHub, Bitbucket Cloud or Generic hook MUST carry its own proof: a signature over the complete query string made with the hook's secret, which cannot be interchanged with a body signature. The hook page MUST generate such URLs, and the format MUST be documented so that senders holding the secret can compute it. A missing or wrong query signature MUST be handled as a failed secret check. GitLab hooks do not need it, since the request carries the secret itself. Regenerating the secret invalidates these URLs, and the UI MUST warn of that.
- **FR-017**: Responses MUST be: `202` with `{"delivery": "<id>"}` once a delivery is authenticated and durably recorded; `202` for a disabled hook, after authentication; `403` for failed authentication, enabled or not; `404` for an unknown hook; and `400`, `405`, `413` and `503` as described under Edge Cases. Processing MUST happen after the response.
- **FR-018**: The event type MUST come from `X-GitHub-Event`, `X-Gitlab-Event` or `X-Event-Key`; for Generic hooks from the body's `event` field, defaulting to `trigger`.
- **FR-019**: The delivery ID MUST come from `X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, `X-Request-UUID` (Bitbucket) or `X-Jenkins-Delivery` (Generic), and be generated if absent. It MUST be treated as untrusted input wherever it is stored or displayed.

#### Filtering and parameters

- **FR-020**: Job owners MUST be able to select several events per preset (free text for Generic). Other events are `filtered`.
- **FR-021**: An optional glob MUST be matched against the event's ref: the pushed ref for pushes and tags, and the target branch for pull or merge requests; `$.ref` for Generic. A pattern matches if it matches either the full ref or its short branch or tag name.
- **FR-022**: Mappings MUST be rows of *parameter name ← path*, supporting `$`, `.name`, `[n]` and `['name']`. Presets MUST supply defaults for `BRANCH`, `GIT_SHA` and `SENDER`. Values from body or query MUST be limited to 4 KB each, and truncation MUST be shown on the delivery.
- **FR-023**: Each target job MUST receive only parameters it defines, with the same type and value validation as a parameterized build requested by a user. Undefined parameters are dropped.
- **FR-024**: `callback_url` MUST be a reserved mapping target, defaulting to `$.callback_url` for Generic hooks, and MUST NOT be passed to builds as a parameter.

#### Starting builds

- **FR-025**: At processing time the hook owner MUST exist, be enabled, and hold Item/Build on each target job; seeing the job is not sufficient. A target job failing this MUST be skipped with a reason, without preventing the others from starting.
- **FR-026**: Builds started by a hook MUST run as the hook owner, taking precedence over other configured build identities for those builds only. The identity MUST come from Jenkins' own record of the hook and MUST NOT be settable by a delivery or a build parameter.
- **FR-027**: Each build MUST show "Started by webhook *name* (delivery *id*) from *source IP*", plus the requesting user for a redelivery.

#### Duplicates and reliability

- **FR-028**: A delivery whose ID was already seen on an earlier authenticated delivery of the same hook MUST be recorded as `duplicate` and start nothing. Checking and marking an ID MUST be a single indivisible step, so that simultaneous copies, including ones still being processed, start builds only once.
- **FR-029**: Seen IDs MUST be remembered for at least 7 days, across restarts, even after the delivery has left the visible history.
- **FR-030**: `rejected` deliveries MUST NOT count as seen.
- **FR-031**: Acknowledged deliveries MUST survive a restart and then be processed. If it cannot be determined whether a target job was already started, it MUST NOT be started again, and the delivery MUST say so.

#### Result callback

- **FR-032**: When every build started by a delivery has completed, Jenkins MUST send one `POST` with `{hook, delivery, builds:[{job, number, result, url}], result}`, where `result` is the worst individual result. Waiting MUST survive a restart.
- **FR-033**: The callback URL MUST be the one supplied by the delivery (the query string first, then the mapping), otherwise the hook's configured URL.
- **FR-034**: A delivery-supplied callback URL MUST be used only if its host is that of the hook's configured callback URL or is in the hook's allowed callback hosts. Otherwise no callback is sent, with no fallback, and the reason is recorded.
- **FR-035**: Every callback destination MUST use HTTP or HTTPS. Loopback, link-local and cloud-metadata addresses MUST always be refused. Private-network destinations MUST be refused unless an administrator has approved the host. The check MUST apply to the address actually contacted, not only to the name.
- **FR-036**: Callbacks MUST use Jenkins' proxy settings, follow a limited number of redirects provided every hop satisfies FR-034 (for delivery-supplied URLs) and FR-035, time out after 10 seconds by default, and be retried up to 3 times with back-off on 5xx or connection errors.
- **FR-037**: The callback's status, latency and first 4 KB of the response MUST be stored on the delivery and shown as inert text. Callback URLs shown to users without Item/Configure MUST omit embedded credentials and query strings.

#### Delivery history and redelivery

- **FR-038**: The **Deliveries** tab MUST list, for users with Item/Read, the last 500 authenticated deliveries per hook with time, source IP, event, delivery ID, outcome and reason, builds and callback outcome. Outcomes are `triggered`, `filtered`, `duplicate`, `disabled`, `rejected` and `failed` (accepted, but no build could be started); pending deliveries are shown as `received`.
- **FR-039**: `rejected` deliveries MUST be kept separately, limited to the most recent 100 per hook and stored without their body, so that unauthenticated callers can neither push real deliveries out of the history nor consume unbounded storage.
- **FR-040**: Expanding a delivery MUST show all header names and values, the query string and the body as received, next to the mapped parameters, except for the redactions in FR-041 and FR-042.
- **FR-041**: Values of headers that carry credentials or proof (the preset secret and signature headers, `Authorization`, `Proxy-Authorization`, `Cookie`) and the query signature MUST be redacted before storage, for every preset, whichever preset the hook uses.
- **FR-042**: Values destined for sensitive parameters, such as passwords, MUST be encrypted in storage and masked wherever the delivery is shown, including at their source in the body and query string.
- **FR-043**: Names and links of target jobs that the viewer cannot see MUST be withheld from hook pages, deliveries and APIs.
- **FR-044**: **Redeliver** MUST require Item/Build on the hook's job. Only target jobs on which the requester also holds Item/Build are started; FR-025 applies as well. The requester MUST be recorded.
- **FR-045**: Redelivery MUST be available only for deliveries that were authenticated and only while the hook is enabled. It MUST use the hook's current configuration, repeat filtering and mapping, and create a new delivery `<original>-r<n>` with an unused ID that references the original.
- **FR-046**: Deleting a hook or job MUST delete its delivery history.

#### CLI, API and configuration

- **FR-047**: The CLI MUST provide `list-webhooks <job>`, `create-webhook <job> --preset … --name …`, `delete-webhook <job> <hook-id>` and `redeliver-webhook <job> <delivery-id>`.
- **FR-048**: `job/<name>/webhooks/api/json` MUST list hooks without secrets, and `job/<name>/webhooks/<hook-id>/deliveries/api/json?depth=1` MUST return deliveries in the detail of FR-040, with the same redactions. State-changing operations other than sending a delivery MUST keep Jenkins' normal cross-site-request protection.
- **FR-049**: Hooks MUST be part of the job configuration and round-trip through existing configuration export, update and configuration-as-code routes.

#### Administration, migration and observability

- **FR-050**: Administrators (Overall/Administer) MUST be able to set processing workers (default 4), history size per hook (default 500), callback timeout (default 10 s) and approved private callback hosts (default none). Out-of-range values MUST be refused.
- **FR-051**: The feature MUST be on by default. Setting `jenkins.webhooks.enabled=false` MUST hide it, make the endpoint answer `404`, and stop processing, while preserving hook configuration.
- **FR-052**: Jobs using "Trigger builds remotely" MUST show **Convert to webhook** to users allowed to create a hook. It creates a Generic hook owned by that user with a new secret, and offers, but does not force, removal of the old option. The old option MUST otherwise keep working.
- **FR-053**: The hook page MUST show a `curl` example for Generic hooks, using a placeholder for the secret. Remote-trigger documentation and configuration help MUST point to Webhooks.
- **FR-054**: Each hook MUST keep a log of `created`, `edited` (field names only), `secret regenerated` and `ownership taken` entries with user and time, visible with Item/Read.
- **FR-055**: Jenkins MUST expose deliveries per minute by outcome, acknowledgement latency, backlog depth, time from delivery to build start, and callback success rate.

### Key Entities *(include if feature involves data)*

- **Hook**: Belongs to one job and is part of its configuration. Holds the attributes in FR-002, its owner, and who created and last edited it and when.
- **Delivery**: One received or redelivered call to a hook. Holds its ID, receive time, source IP, headers (redacted), query, body, event, outcome and reason, mapped parameters, started and skipped jobs, callback outcome, and for redeliveries the original and the requester.
- **Seen delivery ID**: The record that an authenticated delivery ID was used on a hook, kept independently of the visible history.
- **Callback outcome**: Destination, status or refusal reason, latency and start of the response; belongs to one delivery.
- **Hook change entry**: Who did what to a hook and when, without values.
- **Webhook settings**: The controller-wide limits and approved private callback hosts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A job owner can go from opening **Webhooks** to a first provider-started build in under 5 minutes, for every preset.
- **SC-002**: At 50 deliveries per second per controller, 99% of senders receive an acknowledgement within 200 ms.
- **SC-003**: The median time from push to build start is under 5 seconds for design partners when an executor is free.
- **SC-004**: In tests with repeated, simultaneous and restart-interrupted copies of a delivery, no target job is started more than once per delivery ID.
- **SC-005**: Across all UI, CLI, API and configuration routes, permission tests find no case in which a user starts, or arranges for a hook to start, a job they lack permission to build.
- **SC-006**: Altering any part of the body or query string of a signed delivery results in refusal in 100% of tests.
- **SC-007**: No hook secret, credential header or sensitive parameter value appears in any page, API response, log or change entry in the test suite, apart from the one-time display of a new secret.
- **SC-008**: Every delivery that starts no build shows a specific reason to a user with only Item/Read.
- **SC-009**: 100% of acknowledged deliveries are present and accounted for after a controller restart.
- **SC-010**: Hook processing does not measurably delay the scheduling of other builds compared with the same number of manually requested builds.
- **SC-011**: `triggers/webhook` support tickets fall by 50% within six months of the LTS release.
- **SC-012**: 40% of jobs using "Trigger builds remotely" are converted within one year.

## Assumptions

### Decisions that change what the PRD literally says

The PRD contradicts its own goals in these places. The goal was taken as authoritative. The product manager and engineering lead should confirm them.

| # | PRD text | Decision here | Reason |
|---|----------|---------------|--------|
| 1 | FR-23, §8: anyone with Item/Read can redeliver | Item/Build is required, also per also-start job (FR-044) | Item/Read is held by every authenticated user on most partner controllers; this would let them start builds they cannot start themselves (G3). Developers with Item/Build keep story 8. |
| 2 | FR-23: the secret check "already passed" | `rejected` deliveries cannot be redelivered (FR-045) | For those the check failed; redelivery would bypass authentication (G2). |
| 3 | FR-4: any job owner may edit a hook that runs as someone else | Editors must themselves be able to build all target jobs (FR-004), and owners cannot be assigned (FR-006) | Otherwise an editor could use the owner's permissions to start other jobs, or name an administrator as owner in the job configuration (G3). Teammates with equivalent access keep story 4. |
| 4 | §7.2: jobs are looked up as the owner | An explicit Item/Build check is made for every target job (FR-025) | Finding a job only proves that it is visible (G3). |
| 5 | FR-9: unsigned query parameters override the signed body | The query string needs its own signature, generated by the hook page (FR-016) | Otherwise anyone holding one signed request could change `ENV` or `callback_url` (G2). Story 6 works with pasted URLs. |
| 6 | FR-22: headers shown exactly as received | Credential headers are redacted and sensitive values masked (FR-041, FR-042) | `X-Gitlab-Token` is the secret itself; showing it gives every reader the ability to send deliveries (G2). |
| 7 | FR-18, FR-19: callbacks go to any URL supplied and follow redirects | Destinations are limited per hook and by administrators, on every hop (FR-034 to FR-036) | The controller would otherwise fetch internal addresses on a sender's behalf and show the response to readers. Story 5 needs one-time approval of the portal's host. |
| 8 | FR-16, §7.3: duplicates are looked up in the 500-entry history, once processed | Indivisible check, 7-day memory, rejected deliveries ignored (FR-028 to FR-030) | Parallel copies, busy hooks and forged IDs would each defeat G6 or block real deliveries. |
| 9 | §10: the old remote-trigger token becomes the new secret | A new secret is generated (FR-052) | The PRD notes that these tokens sit in proxy logs and shell history. Callers must change to signed requests anyway, so reuse saves little; for the same reason "changing only the path" is not sufficient. |
| 10 | FR-21: five outcomes, and 500 deliveries including rejected ones | A `failed` outcome is added and rejected deliveries are kept separately (FR-038, FR-039) | Permission and format failures need a visible reason (G4), and unauthenticated traffic must not erase history. |
| 11 | FR-4: hooks keep working when the owner "has moved on" | They keep working during absence, but not once the account is removed or disabled, until someone takes ownership (FR-025) | A removed account must not keep starting builds. |

### Accepted risks

- Builds run as the hook owner, as the PRD requires. A person who can change a target job's definition can therefore influence what runs with the owner's permissions, including steps that start further jobs. Starting such a build is constrained by this specification, but the content of the job is not. FR-008 makes this visible; owners should use an account with only the access the hook needs. If this is unacceptable, FR-026 must be revisited before planning.
- The providers' signatures do not cover the delivery ID. Someone who captured a complete valid request could replay it under a new ID. This is mitigated by HTTPS and by not storing or displaying signatures; identical bodies cannot be refused because story 9 legitimately sends them.
- Delivery bodies are visible to everyone with Item/Read, as the PRD requires for G4. Hook setup pages should advise senders not to include credentials in bodies.

### Other assumptions

- "Every job" means every job that Jenkins can build. Jobs that only record external runs are excluded, and branch jobs generated by Multibranch projects keep their existing event mechanism.
- PRD open questions: the `curl` example is included; **Send sample delivery**, a Bitbucket Data Center preset and history export are out of scope for this release.
- Out of scope, as in the PRD: replacing SCM polling or branch discovery, forge-specific commit status, notifications for builds not started by a hook, removing "Trigger builds remotely", folder-level hooks and per-hook rate limits.
- Pull and merge requests match the ref pattern on their target branch, because GitHub pull-request events have no `$.ref`. In patterns, `*` matches within one path segment and `**` across segments.
- Deliveries are processed in parallel; no ordering between deliveries is guaranteed.
- The two alert routes in story 9 send different delivery IDs, or none; the same ID on the same hook is a duplicate even when the query differs.
- The provider header names are as given in the PRD. Planning should verify them against current provider documentation, in particular whether GitLab's event UUID is unique per event and stable across retries.
- Jenkins is served over HTTPS, and its reverse-proxy settings are correct where source IPs matter.
- No new runtime dependency is added to core. The PRD's §7 component design is input to planning, except where the decisions above supersede it.
- The Pipeline Graph View "started by" line depends on a small change by the Pipeline UX team; its absence does not block this feature.
- The project constitution is an unfilled template, so no additional governance constraints were applied.
