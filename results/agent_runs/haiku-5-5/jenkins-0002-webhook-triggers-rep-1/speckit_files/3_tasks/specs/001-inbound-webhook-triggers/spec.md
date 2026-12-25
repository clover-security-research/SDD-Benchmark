# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: `001-inbound-webhook-triggers` (no branch created; the `before_specify` git hook is not registered in this repository)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Inbound Webhook Triggers (v1.3)"

## User Scenarios & Testing *(mandatory)*

Every job gets one or more **webhooks**: a URL plus a secret that an external system (GitHub, GitLab, Bitbucket Cloud, or an internal tool) calls to start builds. A webhook can filter events, map the payload to build parameters, start extra jobs, and send the result of the builds back to the caller. Each delivery is recorded so that anyone working on the job can see what arrived and why it did or did not start a build.

### User Story 1 - Start a build from a signed push (Priority: P1)

A job owner opens the **Webhooks** page of a job, adds a webhook, chooses the GitHub preset, ticks `push` and `pull_request`, and copies the generated URL and secret into the repository settings. The next push to the repository starts a build of that job.

**Why this priority**: This is the core value of the feature. Without it no other story is possible, and it replaces the deprecated "Trigger builds remotely" token for the most common case.

**Independent Test**: Create a GitHub-preset webhook on a test job, configure a real or simulated signed push delivery with the generated secret, and confirm one build starts with the pushed branch and commit available to it.

**Acceptance Scenarios**:

1. **Given** a job with no webhooks, **When** the owner adds a webhook with the GitHub preset and the `push` event, **Then** the page shows one URL and one secret exactly once, with a copy action for each.
2. **Given** an enabled GitHub-preset webhook listening to `push`, **When** a delivery arrives with a valid signature and event `push`, **Then** exactly one build of the job starts and the delivery is recorded as `triggered` with a link to that build.
3. **Given** a webhook is created, **When** the owner returns to the page later, **Then** the secret is no longer displayed in full and can only be replaced with **Regenerate secret**.

---

### User Story 2 - Only senders that know the secret can start builds (Priority: P1)

An administrator or job owner must be able to rely on the fact that a build is started only by a delivery that proves it knows the webhook's secret. Deliveries that are unsigned, signed with a wrong secret, or addressed to an unknown webhook must start nothing.

**Why this priority**: Webhook URLs are reachable by anyone on the network. Authentication is the condition under which the feature can be exposed at all.

**Independent Test**: Send the same body to a webhook with no signature, with a wrong signature, and to a non-existent webhook identifier, and confirm no builds start and that the responses and recorded outcomes match the rules below.

**Acceptance Scenarios**:

1. **Given** an enabled webhook, **When** a delivery arrives without a signature or with a signature computed from a different secret, **Then** the sender receives `403`, no build starts, and the delivery is recorded as `rejected` with the source address and received headers.
2. **Given** a webhook identifier that does not exist, **When** a delivery is posted to it, **Then** the sender receives `404` and nothing is recorded against any job.
3. **Given** a webhook whose secret was regenerated, **When** a delivery is signed with the old secret, **Then** it is recorded as `rejected`.

---

### User Story 3 - Filter events and map payload fields to parameters (Priority: P2)

A job owner restricts a webhook to the branches that matter and passes the pushed branch and commit into the build's parameters, so the Pipeline builds exactly what was pushed.

**Why this priority**: Without filtering, every push builds; without mapping, the build cannot know what to check out. Together they make the webhook useful for real pipelines.

**Independent Test**: Configure a webhook with a ref pattern and two mapping rows, send one matching and one non-matching delivery, and verify the matching build receives the mapped values and the other delivery is recorded as `filtered` with the reason.

**Acceptance Scenarios**:

1. **Given** a webhook with ref pattern `refs/heads/main`, **When** a valid `push` for `refs/heads/feature/x` arrives, **Then** no build starts and the delivery is recorded as `filtered` with a reason that names both the ref and the pattern.
2. **Given** mapping rows `BRANCH ← $.ref` and `GIT_SHA ← $.head_commit.id`, **When** a valid push arrives, **Then** the started build's `BRANCH` and `GIT_SHA` parameters equal the values in that payload.
3. **Given** a mapped value longer than 4 KB, **When** the delivery is processed, **Then** the parameter holds the first 4 KB of the value and the delivery records that it was truncated.
4. **Given** a mapping row whose path does not exist in the payload, **When** the delivery is processed, **Then** that parameter is left at the job's default and the delivery records the missing path; the build still starts.
5. **Given** a parameter the job does not define, **When** it is mapped, **Then** it is silently dropped from that build, as with any parameterized build today.

---

### User Story 4 - Start several jobs from one delivery (Priority: P2)

One webhook on a monorepo dispatch job starts several service pipelines, each with the same branch and commit parameters.

**Why this priority**: A monorepo push is one event that should trigger many builds. Today this needs a seed job and custom glue.

**Independent Test**: Add three full job names to the **also start** list of one webhook, send one valid delivery, and verify that the hook's own job and all three listed jobs each start one build with the same mapped values.

**Acceptance Scenarios**:

1. **Given** a webhook whose **also start** list contains `halden/services/svc-billing` and `halden/services/svc-ledger`, **When** a valid delivery passes filtering, **Then** the hook's job and both listed jobs each start one build with the same mapped parameters.
2. **Given** an **also start** entry that names a job that no longer exists or that the webhook's owner cannot build, **When** a delivery passes filtering, **Then** the other jobs still start and the delivery records that entry as failed with the reason.

---

### User Story 5 - Team ownership and shared editing (Priority: P2)

A release lead sets up webhooks for a team and then leaves for a period. Teammates keep editing filters, mappings, extra jobs and callbacks, and the builds keep starting as the person who created the webhook. Any teammate with configure rights can take ownership when the original owner is no longer around.

**Why this priority**: Most jobs are shared by a team; webhooks that stop working when their creator is away would make the feature unusable for teams.

**Independent Test**: Create a webhook as user A, edit its events and mapping as user B (who has configure rights on the job), confirm the owner is still user A and builds still start, then have user B take ownership and confirm the owner changes to user B.

**Acceptance Scenarios**:

1. **Given** a webhook created by user A, **When** user B with configure rights edits its events, ref pattern, mapping, **also start** list or callback, **Then** the change is saved and the owner remains user A.
2. **Given** a webhook owned by user A, **When** user B selects **Take ownership**, **Then** user B becomes the owner and subsequent builds run as user B.
3. **Given** a webhook is edited, **When** anyone views its history on the hook page, **Then** the page shows who made each change, when, and which fields changed.
4. **Given** the owner of a webhook no longer has permission to build the target job, **When** a valid delivery arrives, **Then** no build starts, the delivery is recorded as `failed` with the reason "owner cannot build this job", and the hook page tells users that **Take ownership** resolves it.

---

### User Story 6 - Debug a delivery in the Deliveries tab (Priority: P2)

A developer whose push did not build opens the job's **Deliveries** tab, sees the reason (for example "filtered: ref `refs/heads/feature/x` does not match `refs/heads/main`"), expands the delivery to compare its headers and body with the provider's own delivery log, and fixes the filter. No administrator is involved.

**Why this priority**: The main support cost today is "the webhook arrived but nothing happened" with no way to see why. This story removes that cost.

**Independent Test**: Send one delivery that will be filtered and one that will trigger, then, as a user with read access only to the job, confirm both appear with the correct outcomes, that the filtered one shows its reason, and that expanding it shows every header, the query string, the body and the mapped parameters exactly as received.

**Acceptance Scenarios**:

1. **Given** a job with deliveries, **When** a user with read access opens the Deliveries tab, **Then** the last 500 deliveries of each webhook are listed with time, source address, event, delivery ID, outcome, builds started (with links) and callback outcome.
2. **Given** a delivery row, **When** the user expands it, **Then** all received request headers, the query string, the body and the parameters derived from it are shown side by side, and nothing is altered or redacted except the secret, which is never received or stored.
3. **Given** a delivery with the outcome `filtered`, **When** the user views it, **Then** the reason for the filter result is stated in plain language.
4. **Given** the Deliveries tab is open, **When** a delivery arrives, **Then** the new row appears without the user needing to reload the page. *(Acceptable as a near-real-time refresh; see Assumptions.)*

---

### User Story 7 - Redeliver after fixing the cause (Priority: P2)

After fixing a typo in the Jenkinsfile, a developer clicks **Redeliver** on the failed delivery instead of pushing an empty commit, and the build starts from the stored delivery.

**Why this priority**: It turns a debugging session into a single click and removes the need for dummy commits or asking the provider's administrator to resend.

**Independent Test**: Create a delivery that starts a build which fails because of a configuration error, fix the configuration, click **Redeliver** on that delivery, and confirm a new build starts with the same parameters and that the new delivery references the original.

**Acceptance Scenarios**:

1. **Given** a stored delivery with outcome `triggered`, **When** a user who can build the job clicks **Redeliver**, **Then** the stored body, headers, query string and filters are applied again, a new delivery is created that references the original, and the builds it starts are recorded on the new delivery.
2. **Given** a stored delivery whose secret check failed (`rejected`), **When** a user clicks **Redeliver**, **Then** the action is not offered, because a rejected delivery never carried a valid secret.
3. **Given** a user with read-only access to the job, **When** they view a delivery, **Then** the **Redeliver** action is not available to them.
4. **Given** a redelivery is requested, **When** it is processed, **Then** the secret is not checked again, because it passed when the delivery first arrived.

---

### User Story 8 - Retries never start builds twice (Priority: P2)

A provider retries a delivery it believes failed, for example because the controller was slow to answer. The release pipeline must run once.

**Why this priority**: Duplicate production deployments are a serious failure. Providers retry routinely, so this must be automatic.

**Independent Test**: Send one delivery with a fixed delivery ID, then send the identical delivery again with the same ID, and confirm one set of builds starts and the second delivery is recorded as `duplicate` with a link to the first.

**Acceptance Scenarios**:

1. **Given** a delivery with ID `D1` that was accepted, **When** a delivery with ID `D1` arrives again, **Then** no build starts, the sender receives `202`, and the new delivery is recorded as `duplicate` linking to the first.
2. **Given** a delivery with ID `D1` that was rejected for a bad secret, **When** a correctly signed delivery with ID `D1` arrives, **Then** it is processed normally.
3. **Given** a provider that sends no delivery ID, **When** the same body is sent twice, **Then** each arrival is treated as a new delivery (Jenkins generates an ID for each).

---

### User Story 9 - Send the result back to the caller (Priority: P3)

A deploy portal posts a JSON request with its own callback address for that request. When all builds started by that delivery have finished, Jenkins posts the results back to that address.

**Why this priority**: It closes the loop for internal tools that track each request, but a portal can still poll Jenkins without it, so it is less critical than starting builds correctly.

**Independent Test**: Send a delivery that names a callback address, let the builds finish, and confirm the caller receives one message listing every build with its result and link; then make the caller fail and confirm the retries and the recorded outcome.

**Acceptance Scenarios**:

1. **Given** a delivery that starts two builds and supplies a callback address, **When** both builds finish, **Then** the callback is sent once, containing the webhook name, delivery ID, each build's job, number, result and link, and an overall result.
2. **Given** the callback address is supplied in the body (`callback_url` mapping) and also configured on the webhook, **When** the delivery is processed, **Then** the address from the delivery is used.
3. **Given** the caller answers with a server error or the connection fails, **When** the callback is attempted, **Then** it is retried up to three times with increasing waits, and the final status code, latency and first 4 KB of the response are stored on the delivery and shown in the Deliveries tab.
4. **Given** the caller answers with a redirect, **When** the callback is sent, **Then** the redirect is followed.

---

### User Story 10 - Move from "Trigger builds remotely" (Priority: P3)

A job that uses the deprecated remote-trigger token shows a banner offering **Convert to webhook**. Converting creates a Generic webhook that uses the same secret, so existing scripts keep working by changing only their path.

**Why this priority**: Adoption depends on migration, but the old mechanism keeps working until at least 2028, so this is not urgent for launch.

**Independent Test**: On a job with a remote-trigger token, use **Convert to webhook**, then call the new webhook path with the old token value as the signature secret and confirm a build starts and the converting user is recorded as owner.

**Acceptance Scenarios**:

1. **Given** a job that uses the remote-trigger token, **When** a user with configure rights views the job, **Then** a banner offers **Convert to webhook**.
2. **Given** the user selects **Convert to webhook**, **When** the conversion completes, **Then** a Generic webhook exists with the old token as its secret, the converting user as owner, and the old remote-trigger option keeps working unchanged.
3. **Given** a script that used `buildWithParameters?token=…&ENV=staging`, **When** it is changed to call the new webhook path with the same query parameters, **Then** the build starts with `ENV=staging`.

---

### Edge Cases

- A delivery arrives while the webhook is disabled: the sender gets `202`, the delivery is recorded as `disabled`, and nothing starts.
- A delivery body is larger than 5 MB: it is refused and recorded as `rejected` with the reason "body too large"; no build starts.
- A delivery arrives in a payload format the preset does not understand (not JSON and not the form-encoded `payload=` body): it is recorded as `rejected` with the reason; nothing starts.
- The event type is missing or not in the webhook's event list: the delivery is recorded as `filtered` with the event named.
- Many deliveries arrive at once: the sender still receives its acknowledgement promptly; processing is queued and, if the queue is full, the delivery is recorded as `dropped` and the sender receives `503` so the provider can retry.
- The controller restarts while deliveries are waiting to be processed: accepted deliveries are processed after restart, not lost.
- A job reaches its maximum of 20 webhooks: creating another is refused with a clear message.
- A build started by a delivery is cancelled from the queue: it counts as finished with the result of the cancellation for the callback.
- A callback address points to a host that cannot be reached: the callback is retried, then recorded as failed; the builds are unaffected.
- A redelivery of a delivery is itself redelivered: each redelivery is numbered from the original (`<original>-r1`, `<original>-r2`, …) and runs as a new delivery.
- The owner's account is disabled or removed: builds from that webhook do not start; the delivery is recorded as `failed`, and a teammate can take ownership.

## Requirements *(mandatory)*

### Functional Requirements

**Webhooks on a job**

- **FR-001**: Every kind of job (freestyle, pipeline and any other job type) MUST offer a **Webhooks** page.
- **FR-002**: A job MUST be able to hold up to 20 webhooks.
- **FR-003**: Each webhook MUST have a name, a generated identifier that appears in its URL, a provider preset (GitHub, GitLab, Bitbucket Cloud or Generic), a secret, a set of events, an optional ref pattern, a list of parameter mappings, a list of additional jobs to start, an optional callback address, an enabled switch, and an owner.
- **FR-004**: The webhook's URL MUST be `https://<jenkins>/webhook/<webhook-id>/` and MUST be shown on the webhook's page.
- **FR-005**: When a webhook is created, the system MUST generate the secret and show it once with a copy action. **Regenerate secret** MUST replace it and invalidate the previous value immediately.
- **FR-006**: For the GitLab preset, the job owner MUST be able to enter their own secret instead of using a generated one.
- **FR-007**: The Generic preset's webhook page MUST show a ready-to-copy example command that sends a signed delivery.

**Ownership and editing**

- **FR-008**: Builds started by a webhook MUST run with the authority of the webhook's owner, the user who created it.
- **FR-009**: Any user with configure rights on the job MUST be able to edit a webhook's events, ref pattern, mappings, additional jobs, callback address and enabled switch, and to add, delete or regenerate the secret of any webhook on that job. Editing MUST NOT change the owner.
- **FR-010**: A user with configure rights MUST be able to take ownership of a webhook; the user taking ownership becomes the owner.
- **FR-011**: The owner MUST be shown at the top of the webhook page. Each webhook MUST keep a visible history of creation, edits (naming the fields changed), secret regeneration and ownership changes, with who did each and when. Users with read access can see this history; the secret value never appears in it.

**Receiving deliveries**

- **FR-012**: A delivery MUST be a POST to the webhook URL with a JSON body, or with the form-encoded `payload=` body that GitHub uses.
- **FR-013**: A delivery MUST be accepted only when it carries a signature or token that proves knowledge of the webhook's secret, in the form expected by its preset:
  - GitHub: an HMAC-SHA256 signature of the body in the `X-Hub-Signature-256` header, prefixed `sha256=`.
  - Bitbucket Cloud: an HMAC-SHA256 signature of the body in the `X-Hub-Signature` header, prefixed `sha256=`.
  - GitLab: the secret itself in the `X-Gitlab-Token` header.
  - Generic: an HMAC-SHA256 signature of the body in the `X-Jenkins-Signature` header, prefixed `sha256=`.
- **FR-014**: The event type MUST be taken from the provider's event header (`X-GitHub-Event`, `X-Gitlab-Event` or `X-Event-Key`); for Generic webhooks, from the `event` field of the body, defaulting to `trigger`.
- **FR-015**: The system MUST answer each accepted delivery with `202 Accepted` and a body containing the delivery's ID, and MUST process it after the answer has been sent.
- **FR-016**: The sender MUST receive the answer within 200 ms at the 99th percentile when a controller receives 50 deliveries per second.
- **FR-017**: Query-string parameters MUST be applied as build parameters on every delivery to the webhook, in the same way as the existing remote-trigger URL parameters. When a query-string parameter and a mapped value name the same parameter, the query-string value MUST win.
- **FR-018**: The delivery ID MUST be the provider's own (`X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, `X-Request-UUID` for Bitbucket Cloud, `X-Jenkins-Delivery` for Generic). When the provider sends none, the system MUST generate one.
- **FR-019**: A delivery to a disabled webhook MUST be answered `202` and recorded as `disabled`, and nothing starts.
- **FR-020**: A delivery to an unknown webhook identifier MUST be answered `404` and recorded nowhere.
- **FR-021**: A delivery without a valid secret MUST be answered `403` and recorded as `rejected`, with its source address and received headers. Nothing starts.

**Filtering, mapping and starting builds**

- **FR-022**: Each preset MUST offer a multi-select of events: GitHub (`push`, `pull_request`, `release`, `workflow_dispatch` and the other events the preset supports), GitLab (`Push Hook`, `Merge Request Hook`, `Tag Push Hook` and the other events the preset supports), and free text for Generic.
- **FR-023**: A delivery whose event is not in the webhook's list MUST be recorded as `filtered`, naming the event.
- **FR-024**: The ref pattern MUST be an optional glob matched against the reference the preset extracts from the payload (for GitHub and Generic `$.ref`; for GitLab merge requests the target branch; for Bitbucket Cloud the new branch name of the first change). A delivery that does not match MUST be recorded as `filtered`, naming both the reference and the pattern.
- **FR-025**: Parameter mappings MUST be rows of *parameter name ← path into the body*. Each preset MUST come with sensible defaults (`BRANCH`, `GIT_SHA`, `SENDER`). A mapped value MUST be truncated to 4 KB, and the delivery MUST record any truncation or missing path.
- **FR-026**: The path notation MUST support, at least, a root, named fields, array indexes and quoted field names, so that examples such as `$.ref`, `$.head_commit.id` and `$.push.changes[0].new.name` work.
- **FR-027**: A webhook MUST start one build of its own job and one build of each job in its additional-jobs list, using the same mapped parameters. Each started job receives only the parameters it defines.
- **FR-028**: Additional jobs MUST be given by their full name. A failure for one additional job MUST NOT prevent the others from starting; the failure MUST be recorded on the delivery with its reason.
- **FR-029**: A webhook MUST NEVER start a build that its owner could not start with **Build Now**. A webhook whose owner lacks the permission to build a job MUST record a failure for that job with the reason and MUST NOT start it.
- **FR-030**: A delivery whose ID matches an earlier delivery to the same webhook that was accepted (any outcome other than `rejected` or `disabled`) MUST be recorded as `duplicate`, link to that earlier delivery, and start nothing. A rejected or disabled earlier delivery does not count, so a corrected retry is processed.

**Result callback**

- **FR-031**: When every build started by a delivery has finished (succeeded, failed, unstable, aborted or cancelled), the system MUST send one POST to the callback address containing the webhook name, the delivery ID, a list of builds (job, build number, result, link) and an overall result.
- **FR-032**: The callback address MUST be the one supplied by the delivery (through the `callback_url` mapping or a `callback_url` query parameter) when present; otherwise the webhook's configured callback address; otherwise no callback is sent.
- **FR-033**: Callbacks MUST time out after 10 seconds, follow redirects, and be retried up to three times with increasing waits when the caller answers with a server error or the connection fails.
- **FR-034**: The callback's outcome (status code, latency and the first 4 KB of the caller's response body) MUST be stored on the delivery and shown in the Deliveries tab. A failed callback MUST NOT change the builds' results.

**Deliveries tab and debugging**

- **FR-035**: The job's **Deliveries** tab MUST list the last 500 deliveries of each webhook, showing time, source address, event, delivery ID, outcome, builds started (with links) and callback outcome. The outcome MUST be one of `triggered`, `filtered`, `duplicate`, `disabled`, `rejected`, `failed` or `dropped`.
- **FR-036**: Each delivery MUST be viewable in full: all received headers, the query string, the body (up to 5 MB), and the parameters derived from it, with the outcome reason stated in plain language.
- **FR-037**: Deliveries MUST be visible to anyone with read access to the job, and the Deliveries tab MUST be shown without requiring any administrator permission.
- **FR-038**: Delivery history MUST survive a controller restart.
- **FR-039**: Each delivery MUST have a **Redeliver** action, available only to users who can build the job. Redelivery MUST run the stored delivery through filtering, mapping and starting builds again, as a new delivery that references the original, and MUST NOT repeat the secret check.
- **FR-040**: Redelivery MUST be offered only for deliveries that were not `rejected`, and the redelivered delivery's ID MUST be the original ID with a `-r<n>` suffix.

**Command-line and programmatic access**

- **FR-041**: The system MUST provide command-line operations to list webhooks of a job, create a webhook (printing the secret once), delete a webhook, and redeliver a delivery.
- **FR-042**: The system MUST provide read-only programmatic access to a job's webhooks (without secrets) and to its deliveries with the same detail as FR-036.
- **FR-043**: Webhooks MUST be part of the job's saved configuration, so that exporting and re-importing the job, and configuration-as-code tools, round-trip them, including owner and mappings. Secrets MUST round-trip in encrypted form.

**Administration, rollout and migration**

- **FR-044**: An administrator MUST be able to disable the whole feature with a system property, and MUST be able to set, in one place, the number of processing workers (default 4), the history size per webhook (default 500) and the callback timeout (default 10 seconds).
- **FR-045**: Jobs that use the deprecated remote-trigger token MUST show a banner with **Convert to webhook**. Conversion MUST create a Generic webhook that uses the old token as its secret, owned by the converting user, and MUST leave the old option working.
- **FR-046**: Remote-trigger documentation and the job configuration help MUST point to Webhooks.

**Metrics**

- **FR-047**: The system MUST expose counts of deliveries by outcome, acknowledgement latency, processing queue depth, time from delivery to build start, and callback success rate.

### Key Entities

- **Webhook**: A named entry point on one job. Has an identifier (part of its URL), a preset, a secret, an owner, an event list, an optional ref pattern, parameter mappings, additional jobs, an optional callback address, an enabled switch, and a change history.
- **Delivery**: One received request. Has the delivery ID, receive time, source address, headers, query string, body, event, outcome, reason, derived parameters, builds started, callback outcome, and an optional link to the delivery it redelivers or duplicates.
- **Parameter mapping**: A row pairing a build parameter name with a path into the body. Missing or truncated values are recorded on the delivery.
- **Build started by a webhook**: A build linked to the delivery that started it, with its job, number, result and link.
- **Callback**: The result message sent to a caller for one delivery, with the caller's response recorded.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A job owner can create a working GitHub webhook and see the first build start from a real push in under 5 minutes, without help from an administrator.
- **SC-002**: 100% of deliveries without a valid secret, with a wrong secret, or with a secret from a regenerated-away value start zero builds.
- **SC-003**: In a usability test, developers who did not write the webhook can state why a given delivery did or did not start a build in under 2 minutes, using only the Deliveries tab.
- **SC-004**: After a developer fixes a configuration problem, a redelivery starts a new build within 10 seconds of the click, with the same parameters as the original delivery.
- **SC-005**: Retried deliveries with the same provider delivery ID start zero additional builds in 100% of cases where the earlier delivery was accepted.
- **SC-006**: Senders receive their acknowledgement within 200 ms for at least 99% of deliveries when a controller receives 50 deliveries per second.
- **SC-007**: Median time from a push to the start of the build is under 5 seconds for design-partner controllers.
- **SC-008**: Delivery history for the last 500 deliveries per webhook is fully available after a controller restart in 100% of restarts tested.
- **SC-009**: At least 99% of result callbacks reach a reachable caller within the three retries, and every callback attempt's outcome is visible on its delivery.
- **SC-010**: Webhooks keep starting builds for a team after the creator is away: in a test where a teammate edits a webhook and then the creator is removed from the job's configure rights, 100% of valid deliveries still start builds for the owner, or else are recorded with the reason "owner cannot build this job".
- **SC-011**: Within a year of release, 40% of jobs that used the remote-trigger token have been converted to webhooks.

## Assumptions

Decisions made where the feature description left a choice open. Each is a reasonable default that can be changed later without redesigning the feature.

- **Open questions resolved**:
  - Curl example on Generic webhook pages: **included** (FR-007); it is small and directly reduces setup support.
  - **Send sample delivery** button: **out of scope for v1**. Two design partners asked for it; it can be added later without changing the data model.
  - Bitbucket Data Center: **documented as Generic in v1**; no separate preset. Revisit after design-partner feedback.
  - History export as NDJSON: **out of scope for v1**. The Deliveries API (FR-042) already returns the same data in JSON.
- **Redeliver is limited to users who can build the job**: The PRD says anyone who can see the Deliveries tab can redeliver, but the Deliveries tab is visible to read-only users, and a redelivery runs builds with the owner's authority. Allowing read-only users to redeliver would let them start builds they could not start with **Build Now**, which breaks goal G3. FR-039 therefore requires build rights for Redeliver. This is a deliberate change from the PRD and should be confirmed by the product manager.
- **Duplicate detection** (FR-030) uses the provider's delivery ID within the per-webhook history. Duplicates older than the history window (default 500 deliveries) are not detected. Deliveries with no provider ID cannot be matched, so each arrival is a new delivery.
- **Rejected and disabled deliveries do not block retries**: a provider's corrected retry with the same ID is processed normally. This resolves the PRD's wording difference between FR-016 ("already appears") and §7.3 ("with a final outcome").
- **Query-string parameters are not covered by the signature**: this matches today's remote-trigger URL behaviour and is needed for FR-017. Consequence: a captured signed body could be replayed with different query parameters as a new delivery unless the provider's delivery ID repeats. Senders should use HTTPS, and this should be reviewed in the security review of the feature.
- **Callback targets are not restricted in v1**: a caller holding the secret can name any callback address in the body. Restricting callback hosts is out of scope for v1 and should be considered by the administrator team.
- **Callbacks wait for every build to finish** with no time limit in v1. A build that is stuck in the queue delays its callback. A time limit can be added as a later setting.
- **Owner permissions are checked at delivery time**: if the owner is removed or loses build rights, deliveries fail with a visible reason until a teammate takes ownership (FR-029, FR-010).
- **Deliveries tab refresh**: new deliveries appear on the tab without a manual reload within a few seconds; they are not pushed in real time.
- **Users and roles**: "Read access" and "configure rights" are the existing job permissions of the host system; no new permission roles are introduced. Only administrators can change system-wide webhook settings.
- **Outcomes**: the PRD lists five outcomes (`triggered`, `filtered`, `duplicate`, `disabled`, `rejected`). Two are added for conditions the PRD describes without naming them: `failed` (accepted, but a build could not be started, for example the owner lacks build rights or an additional job is missing) and `dropped` (the processing queue was full, per the queue-full edge case).
- **Limits**: the 5 MB body limit, 4 KB mapping and response-capture limits, 500-delivery history, 20 webhooks per job, 10,000-item processing queue and 10-second callback timeout are taken from the PRD. The processing queue is sized so that a full queue is answered with `503` rather than dropped silently.
- **Retention**: delivery records are kept for the 500 most recent per webhook; older records are removed automatically. Builds are retained under the job's existing build retention settings.
- **Scope of presets**: the four presets are the only ones in v1, and event lists follow the providers' documented event names as of the release.
- **Existing behaviours reused**: parameter handling for undefined parameters, Build Now permissions, and the remote-trigger URL semantics are those the system already has; this feature does not change them.
- **Out of scope** (from the PRD's non-goals and future list): replacing SCM polling or multibranch discovery; forge-specific status reporting; notifications for builds not started by a webhook; folder-level webhooks; per-webhook rate limits; removing the remote-trigger token in this release.
- **Dependencies**: no new third-party dependencies. The Pipeline Graph View must show the webhook as the start reason of a build (owned by the Pipeline UX team, a small change in their area).
