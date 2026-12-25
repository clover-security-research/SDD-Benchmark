# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: `001-inbound-webhook-triggers`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Inbound Webhook Triggers (v1.3): give every job a first-class webhook URL that GitHub, GitLab, Bitbucket or any internal tool can call, with a per-hook secret, event filtering, payload-to-parameter mapping, a delivery history and a result callback to the caller."

Traceability: the requirement IDs below (FR-001 …) carry the PRD requirement they come from in parentheses, e.g. "(PRD FR-6)". Where the PRD left a question open, the decision is recorded under Assumptions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a hook and build on the next push (Priority: P1)

A job owner opens a job, goes to its Webhooks page, adds a webhook for GitHub, selects the `push` and `pull_request` events, and copies one URL and one secret into the repository's webhook settings. The next push to the repository starts a build of that job.

**Why this priority**: This is the core value of the feature (Goal G1). Without it, nothing else works, and it replaces the deprecated "Trigger builds remotely" token for the most common case.

**Independent Test**: On a job with no hooks, create a GitHub hook with `push` selected, configure a provider (or a test client that signs the body correctly) to send a `push` delivery, and confirm that exactly one build starts and that the delivery is listed as triggered.

**Acceptance Scenarios**:

1. **Given** a job with no hooks, **When** the owner creates a GitHub hook named "push-to-main" with event `push`, **Then** the hook page shows one webhook URL and the secret exactly once, with a copy button.
2. **Given** an enabled GitHub hook with event `push`, **When** a correctly signed `push` delivery arrives, **Then** one build of the job starts and the delivery is recorded with outcome `triggered` and a link to that build.
3. **Given** an enabled GitHub hook with event `push`, **When** a correctly signed `pull_request` delivery arrives, **Then** no build starts and the delivery is recorded with outcome `filtered` and the reason "event `pull_request` is not selected".
4. **Given** a job already at the maximum of 20 hooks, **When** the owner tries to add another, **Then** the creation is refused with a message stating the limit.

---

### User Story 2 - Pass the pushed commit to the build through parameter mapping (Priority: P1)

A job owner maps values from the incoming payload to build parameters: the pushed ref to `BRANCH` and the head commit identifier to `GIT_SHA`, so that the pipeline builds exactly the commit that was pushed.

**Why this priority**: Without parameter mapping, a webhook can only start a build with fixed parameters, which does not meet the core "payload in, parameters out" need of the design partners.

**Independent Test**: Create a hook with mappings `BRANCH ← ref` and `GIT_SHA ← head commit id`, send a delivery with known values, and verify the started build's parameters equal those values.

**Acceptance Scenarios**:

1. **Given** a hook mapping `BRANCH` to the ref field and `GIT_SHA` to the head commit field, **When** a delivery arrives, **Then** the started build has `BRANCH` and `GIT_SHA` set to the values in that delivery.
2. **Given** a mapped value longer than 4 KB, **When** a delivery arrives, **Then** the parameter value is truncated to 4 KB and the delivery's record notes the truncation.
3. **Given** a mapping whose path does not exist in the payload, **When** a delivery arrives, **Then** that parameter is left unset (or takes the job's default) and the delivery record shows it as not mapped.

---

### User Story 3 - One push starts several jobs with the same parameters (Priority: P2)

A job owner sets up one hook on a monorepo dispatch job and lists other jobs (by full name) in the hook's "also start" list. One delivery starts the dispatch job and each listed job with the same mapped parameters.

**Why this priority**: It is the Halden Energy need and removes a seed-job-plus-glue pattern, but a single-job hook already delivers value without it.

**Independent Test**: Create a hook on job A with "also start" jobs B and C, send one delivery, and verify that A, B and C each start one build with the same mapped parameters.

**Acceptance Scenarios**:

1. **Given** a hook on job A with "also start" jobs B and C, **When** a triggered delivery arrives, **Then** A, B and C each start one build, and the delivery lists all three builds.
2. **Given** an "also start" job that does not define one of the mapped parameters, **When** the delivery arrives, **Then** that job starts with the parameters it defines and the undefined ones are dropped.
3. **Given** an "also start" job that the hook's owner is not allowed to build, **When** a delivery arrives, **Then** that job is not started, the other builds still start, and the delivery record names the job and the reason.

---

### User Story 4 - Team hooks keep working when their creator leaves (Priority: P2)

A release lead sets up hooks for the team and goes on leave. Teammates with configure permission keep adjusting filters, mappings and "also start" lists, and deliveries continue to start builds as the owner. A teammate can take ownership of a hook.

**Why this priority**: Hooks that stop working when one person is unavailable would make the feature unreliable for teams, but this is a governance refinement on top of the core flow.

**Independent Test**: Create a hook as user X, have user Y (with configure permission) change its event list and mapping, then confirm the owner is still X and deliveries still start builds. Then have Y take ownership and confirm the owner is now Y.

**Acceptance Scenarios**:

1. **Given** a hook owned by X, **When** Y edits its events, ref pattern, mapping, "also start" list or callback, **Then** the changes are saved and the owner stays X.
2. **Given** a hook owned by X, **When** Y chooses "Take ownership", **Then** Y becomes the owner, the hook page shows Y, and an entry is added to the hook's history.
3. **Given** a hook whose owner no longer has permission to build the job, **When** a delivery arrives, **Then** no build starts, the delivery is recorded with an outcome that names the authorization failure, and the hook page shows a warning to job owners.

---

### User Story 5 - A portal sends a request and gets the result posted back (Priority: P2)

A deploy portal posts a JSON body containing the service, the environment and a per-request `callback_url`. When every build started by that delivery has finished, Jenkins posts the results to that callback URL.

**Why this priority**: This is the Orbis Media need and the only way for a caller to learn the outcome without polling (Goal G5). It depends on the core receiving flow (P1).

**Independent Test**: Run a local HTTP listener as the callback URL, send a delivery whose body carries that URL, let the build finish, and verify the listener receives one request with the hook, delivery, build and result details.

**Acceptance Scenarios**:

1. **Given** a delivery with a `callback_url` in its mapped body, **When** all builds it started complete, **Then** the callback URL receives one request containing the hook, delivery ID, each build's job, number, result and URL, and the overall result.
2. **Given** a delivery with no callback URL in its body or query string, **When** the hook has a configured callback URL, **Then** the hook's callback URL is used.
3. **Given** a callback endpoint that returns a server error or cannot be reached, **When** the notifier sends the callback, **Then** it retries up to 3 more times with increasing back-off, and the final status, latency and first 4 KB of the response body are stored on the delivery.
4. **Given** a callback endpoint that answers with an error explaining what it expected, **When** the owner views the delivery, **Then** that explanation is visible in the Deliveries tab.

---

### User Story 6 - One sender serves several environments through the URL (Priority: P2)

An ops engineer's alerting tool posts the same signed body to one hook URL with a different query string per alert route, for example `?ENV=prod-eu` or `?ENV=prod-us`. Query values set the build parameters and take precedence over values mapped from the body.

**Why this priority**: It lets existing scripts migrate from the old remote-trigger URLs by changing only the path, but it is an extension of the core parameter flow.

**Independent Test**: Send the same signed body twice, once with `?ENV=prod-eu` and once with `?ENV=prod-us`, and verify the two builds get the two different `ENV` values.

**Acceptance Scenarios**:

1. **Given** a hook that maps `ENV` from the body, **When** a delivery arrives with query `ENV=prod-eu` and the body says `staging`, **Then** the build runs with `ENV=prod-eu`.
2. **Given** a delivery with a query parameter that the job does not define, **When** it arrives, **Then** that parameter is ignored for the build.

---

### User Story 7 - Developers debug a missing build from the Deliveries tab (Priority: P1)

A developer opens the job's Deliveries tab, sees "filtered: ref `refs/heads/feature/x` does not match `refs/heads/main`", expands the delivery, and compares its headers and body with the provider's own delivery log line by line. The developer then corrects the filter without asking an administrator.

**Why this priority**: The support problem this feature addresses is "GitHub says it delivered, Jenkins did nothing" (Goal G4), and this story is the main answer to it.

**Independent Test**: Send a delivery that the ref pattern filters out, then, as a user with read-only access to the job, open the Deliveries tab and confirm the outcome, reason and full received content are visible.

**Acceptance Scenarios**:

1. **Given** a delivery that was filtered, **When** a user with read access to the job opens the Deliveries tab, **Then** the delivery shows its time, source address, event, delivery ID, outcome and the reason.
2. **Given** a delivery in the list, **When** the user expands it, **Then** all request headers, the query string and the body are shown exactly as received, next to the parameters Jenkins mapped from it.
3. **Given** a delivery that was rejected because the secret did not match, **When** the user views it, **Then** the record shows the outcome `rejected` and the received headers and body, and the secret is never shown.

---

### User Story 8 - Redeliver after fixing the Jenkinsfile (Priority: P2)

After fixing a typo in the Jenkinsfile, a developer clicks **Redeliver** on the failed delivery instead of pushing an empty commit to re-trigger the pipeline.

**Why this priority**: It saves developers from empty commits and removes the need to ask the provider's administrator to resend, but it relies on the delivery history (P1).

**Independent Test**: Make a delivery that starts a build that fails because of a parameter error, fix the job, click **Redeliver**, and verify a new delivery is recorded that references the original and starts a new build with the same parameters.

**Acceptance Scenarios**:

1. **Given** a delivery that started a build which failed, **When** a user with build permission on the job clicks **Redeliver**, **Then** the stored delivery is processed again (filtering, mapping, starting builds) as a new delivery that references the original.
2. **Given** a redelivery, **When** it is processed, **Then** it is not treated as a duplicate and does not require the provider's secret again.
3. **Given** a delivery that was rejected for a bad secret, **When** a user views it, **Then** Redeliver is not offered.

---

### User Story 9 - Provider retries do not start builds twice (Priority: P1)

GitHub retries a `release` delivery because the controller was slow to answer. The release pipeline runs once.

**Why this priority**: Double deployments are the most serious failure mode for a deployment trigger (Goal G6).

**Independent Test**: Send the same signed delivery twice with the same delivery ID; verify one build starts, and the second delivery is recorded as `duplicate`.

**Acceptance Scenarios**:

1. **Given** a delivery with ID `abc` that has already been accepted for a hook, **When** the same delivery ID arrives again for that hook, **Then** no build starts and the new delivery is recorded as `duplicate`.
2. **Given** the same delivery ID sent to a different hook, **When** it arrives, **Then** it is treated as a new delivery for that hook.

---

### User Story 10 - Fast acknowledgement for providers with short timeouts (Priority: P1)

Providers such as GitHub give up after about 10 seconds. Jenkins acknowledges a valid delivery immediately and processes it in the background.

**Why this priority**: Without a fast acknowledgement, slow controllers cause provider retries and duplicate builds.

**Independent Test**: Under a queue with many items, send 50 valid deliveries per second and measure the time to acknowledgement.

**Acceptance Scenarios**:

1. **Given** a valid delivery, **When** it is received, **Then** Jenkins answers `202 Accepted` with the delivery ID before any build is started.
2. **Given** a disabled hook, **When** a delivery arrives, **Then** Jenkins answers `202` and records the delivery as `disabled`; no build starts.
3. **Given** an unknown hook ID, **When** a delivery arrives, **Then** Jenkins answers `404`.
4. **Given** a delivery whose secret does not match, **When** it arrives, **Then** Jenkins answers `403` and records the delivery as `rejected`; no build starts.

---

### User Story 11 - Administrators migrate from "Trigger builds remotely" (Priority: P3)

A job still using the deprecated remote-trigger token sees a banner offering **Convert to webhook**. Converting creates a Generic hook that uses the old token as its secret, with the converting user as owner. The old URL keeps working.

**Why this priority**: Migration is needed to reach the adoption target, but the old option keeps working until at least the 2028 LTS, so it is not urgent for first release.

**Independent Test**: On a job using the old token, click **Convert to webhook**, then send a signed delivery to the new hook and verify a build starts; confirm the old token URL still starts a build.

**Acceptance Scenarios**:

1. **Given** a job that uses the remote-trigger token, **When** its configuration page is shown, **Then** a banner offers **Convert to webhook**.
2. **Given** the user clicks **Convert to webhook**, **When** the conversion completes, **Then** a Generic hook exists whose secret is the old token and whose owner is that user, and the old remote-trigger option still works.

---

### Edge Cases

- A delivery arrives with no provider delivery ID header: Jenkins generates an ID, so the delivery is recorded but duplicate protection cannot apply to it.
- The same delivery ID is re-sent after it has aged out of the hook's history (more than 500 later deliveries): it is treated as new. This is accepted and documented.
- A delivery body is larger than 5 MB: it is refused with `413 Payload Too Large` and recorded as `rejected`, with no secret check beyond size.
- A delivery's body is not valid JSON and is not GitHub's form-encoded `payload=` form: the secret check still runs, the delivery is recorded as `filtered` with the reason "body is not JSON", and no build starts.
- A mapping path or ref field is missing from the body: the parameter is left unset and the delivery is still processed.
- The hook's job or an "also start" job is renamed, moved or deleted after the hook was configured: the delivery records "job not found" for that job and other builds still start.
- A started build is aborted, or never leaves the queue: it counts as finished for the callback with its final state, so the callback is not held forever.
- The callback URL is unreachable, slow or returns a redirect: redirects are followed; timeouts and connection errors are retried as described in User Story 5.
- Two deliveries for the same hook arrive at the same moment: each is processed independently; duplicate detection uses the delivery ID, not arrival order.
- The hook owner's account is disabled or deleted: deliveries are recorded with an authorization outcome, no builds start, and job owners are warned on the hook page.
- An administrator turns the feature off: existing deliveries are not accepted and the Webhooks link is hidden.
- Secret regeneration while the provider still uses the old secret: deliveries signed with the old secret are rejected from the moment of regeneration.
- A GitHub `payload=` form-encoded body: the signature is checked against the raw body as received.

## Requirements *(mandatory)*

### Hooks

- **FR-001**: Every job (including Freestyle, Pipeline and any other job type) MUST have a **Webhooks** page, and a job MUST be able to hold up to 20 hooks. (PRD FR-1)
- **FR-002**: Each hook MUST have a name, a random hook ID that forms part of its URL, a provider preset (GitHub, GitLab, Bitbucket Cloud or Generic), a secret, a set of events, an optional ref pattern, a parameter mapping, an optional list of "also start" jobs, an optional callback URL, and an enabled switch. (PRD FR-2)
- **FR-003**: "Also start" MUST accept other jobs by full name. Each delivery that starts the hook's job MUST also start each listed job, passing the mapped parameters that job defines; parameters it does not define MUST be dropped. (PRD FR-3)
- **FR-004**: Builds started by a hook MUST run as the hook's owner, the user who created it, and the owner MUST be shown at the top of the hook page. Any user with configure permission on the job MUST be able to edit a hook's events, ref pattern, mapping, "also start" list and callback without changing the owner. A "Take ownership" action MUST make the current user the owner. (PRD FR-4)
- **FR-005**: When a hook is created the system MUST generate its secret and show it once with a copy button. "Regenerate secret" MUST replace it immediately. For GitLab, a user with configure permission MUST be able to paste their own secret instead. (PRD FR-5)
- **FR-006**: Each hook page MUST keep a history of "created", "edited" (listing the changed fields), "secret regenerated" and "ownership taken" entries, visible to anyone who can read the job. (PRD §9)
- **FR-007**: The hook page MUST NOT display the secret after it has been shown at creation or regeneration. (PRD FR-5, §8)

### Receiving deliveries

- **FR-008**: A delivery is an HTTP POST to the hook's URL with a JSON body, or GitHub's form-encoded `payload=` body. The system MUST accept it without requiring any Jenkins login. (PRD FR-6, §8)
- **FR-009**: A delivery MUST be accepted only if it carries the hook's secret in its provider's form: GitHub and Bitbucket Cloud use a SHA-256 HMAC of the raw body keyed with the secret; GitLab uses the secret as the token header value; Generic uses a SHA-256 HMAC of the raw body in a Jenkins signature header. (PRD FR-6)
- **FR-010**: The event type MUST be read from the provider's event header (GitHub, GitLab, Bitbucket Cloud); for Generic hooks it MUST be read from the body's `event` field, defaulting to `trigger`. (PRD FR-7)
- **FR-011**: The system MUST answer `202 Accepted` with the delivery ID as soon as a delivery passes the secret check, and MUST process it in the background. (PRD FR-8)
- **FR-012**: Query-string parameters MUST be applied as build parameters for the delivery's builds. When a query parameter and a mapped body value set the same parameter, the query value wins. (PRD FR-9)
- **FR-013**: The delivery ID MUST be taken from the provider's delivery header (GitHub, GitLab, Bitbucket Cloud or the Generic header); if none is sent, the system MUST generate one. (PRD FR-10)
- **FR-014**: A delivery to a disabled hook MUST be answered `202` and recorded with outcome `disabled`; a delivery to an unknown hook ID MUST be answered `404`; a delivery that fails the secret check MUST be answered `403` and recorded with outcome `rejected`. (PRD FR-11)
- **FR-015**: Deliveries whose body exceeds 5 MB MUST be refused with `413` and recorded as `rejected`. (PRD §7.3, see Assumptions)
- **FR-016**: Acknowledgement MUST complete within 200 ms at the 99th percentile for 50 deliveries per second per controller. (PRD §6)

### Filtering and parameter mapping

- **FR-017**: Each provider preset MUST offer a multi-select list of its events (GitHub: `push`, `pull_request`, `release`, `workflow_dispatch` and others; GitLab: `Push Hook`, `Merge Request Hook`, `Tag Push Hook` and others; Bitbucket Cloud: its standard repository events; Generic: free text). (PRD FR-12)
- **FR-018**: A hook MAY have a ref pattern, a glob matched against the ref the preset extracts from the body. For GitHub and Generic this is the `ref` field; for GitLab merge requests, the target branch; for Bitbucket Cloud, the changed branch name. A delivery whose ref does not match MUST be recorded as `filtered` with the reason. (PRD FR-13)
- **FR-019**: Parameter mapping MUST be a list of rows of *parameter name ← path into the body*. Each preset MUST provide defaults (`BRANCH`, `GIT_SHA`, `SENDER`). Mapped values MUST be truncated to 4 KB. (PRD FR-14)
- **FR-020**: The path syntax MUST support the root, named fields, array indexes and bracketed field names. Any other syntax MUST be refused when the hook is saved. (PRD FR-14, §6)
- **FR-021**: The mapping target `callback_url` MUST be mappable like any other field; the Generic preset MUST default it to the body's `callback_url` field. (PRD FR-15)

### Duplicate deliveries

- **FR-022**: A delivery whose ID already appears in the hook's delivery history MUST be recorded as `duplicate` and MUST NOT start any build. (PRD FR-16)
- **FR-023**: A redelivery (FR-034) MUST NOT be treated as a duplicate of its original. (PRD FR-23)

### Authorization and permissions

- **FR-024**: A delivery MUST start a build only if the hook's owner is allowed to start that build with **Build Now** at the time of the delivery. If not, the build MUST NOT start and the delivery MUST record the reason. (PRD G3, §7.2)
- **FR-025**: Builds started by a hook MUST have the owner's credentials and permissions for the build, SCM access and any credentials the job uses, exactly as when the owner presses **Build Now**. (PRD §7.2)
- **FR-026**: Receiving a delivery MUST NOT grant any other access to Jenkins; a delivery can start builds and nothing more. (PRD G2, G3)

### Result callback

- **FR-027**: When every build started by a delivery has reached a final state (including aborted or never-started builds), the system MUST send one `POST` to the delivery's callback URL with a JSON body containing the hook, the delivery ID, each build's job, number, result and URL, and the overall result. (PRD FR-17)
- **FR-028**: The callback URL MUST be taken from the delivery first (the mapped `callback_url`, or a `callback_url` query parameter), and otherwise from the hook's configured callback URL. (PRD FR-18)
- **FR-029**: Callbacks MUST use the instance's configured proxy, follow redirects, time out after 10 seconds, and be retried up to 3 times with back-off on server errors (5xx) or connection errors. (PRD FR-19)
- **FR-030**: The callback's status code, latency and the first 4 KB of the response body MUST be stored on the delivery and shown in the Deliveries tab. (PRD FR-20)

### Deliveries tab and redelivery

- **FR-031**: The job's Deliveries tab MUST list the last 500 deliveries of each hook, showing time, source address, event, delivery ID, outcome (`triggered`, `filtered`, `duplicate`, `disabled`, `rejected`, `unauthorized`, `error`), builds started with links, and callback outcome. (PRD FR-21)
- **FR-032**: Expanding a delivery MUST show all request headers, the query string and the body exactly as received, together with the build parameters the system derived from them. (PRD FR-22)
- **FR-033**: The secret MUST NOT appear in any delivery record, Deliveries tab, API response or log. (PRD §8)
- **FR-034**: Each delivery that was received and passed the secret check (any outcome except `rejected`) MUST offer **Redeliver**. Redelivery MUST run the stored delivery through filtering, mapping and starting builds again, as a new delivery that references the original. (PRD FR-23)
- **FR-035**: Redelivery MUST require that the user can build the job (Item/Build), in addition to being able to read the Deliveries tab. The builds it starts still run as the hook's owner, as in FR-024. (PRD FR-23, G3; see Assumptions)
- **FR-036**: Delivery history MUST survive a controller restart. (PRD §6)

### Command line and API

- **FR-037**: The command line MUST provide commands to list hooks of a job, create a hook (printing the secret once), delete a hook and redeliver a delivery. (PRD §5.7)
- **FR-038**: The hook list (without secrets) and each hook's deliveries MUST be available as machine-readable responses, with the same detail as the Deliveries tab. (PRD §5.7)
- **FR-039**: Hooks MUST be part of the job's configuration, so that configuration export, configuration import and Job DSL / Configuration-as-Code round-trip them, without the secret being exported in plain text. (PRD §5.7, FR-2)

### Administration and migration

- **FR-040**: Administrators MUST be able to set, instance-wide, the number of dispatcher workers (default 4), the delivery history size per hook (default 500) and the callback timeout (default 10 seconds). (PRD §10)
- **FR-041**: Administrators MUST be able to turn the feature off instance-wide; while off, the Webhooks link and hook URLs MUST not be served. (PRD §10)
- **FR-042**: Jobs that use "Trigger builds remotely" MUST show a banner offering **Convert to webhook**, which creates a Generic hook with the old token as secret and the converting user as owner. The old remote-trigger option MUST keep working. (PRD §10)
- **FR-043**: Remote-trigger documentation and the job configuration help MUST point to Webhooks. (PRD §10)
- **FR-044**: The system MUST report, to administrators, deliveries per minute by outcome, the time from delivery to build start, the dispatcher queue depth and the callback success rate. (PRD §9)

### Key Entities

- **Hook**: A webhook attached to one job. Attributes: name, hook ID, provider preset, secret (never shown after creation), owner, events, ref pattern, parameter mappings, "also start" jobs, callback URL, enabled flag, and a change history (created, edited, secret regenerated, ownership taken, each with user and time). Belongs to exactly one job; a job has up to 20 hooks.
- **Delivery**: One received request for a hook. Attributes: delivery ID, hook, received time, source address, headers and query string as received, body, event, outcome, derived build parameters, builds started, callback outcome (URL, status, latency, first 4 KB of response), and the delivery it redelivers if any. Each hook keeps its last 500 deliveries.
- **Build started by a delivery**: A reference from a delivery to a build it started, with the job, build number, result and URL. A delivery may start builds in several jobs (the hook's job plus its "also start" jobs).
- **Webhook callback**: The result notification sent to a caller after all builds of a delivery finish. Carries the hook, delivery, per-build results and overall result.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A job owner can create a working hook for a supported provider and see the first triggered build in under 5 minutes, without help from an administrator.
- **SC-002**: For design-partner repositories, the median time from a push to the start of its build is under 5 seconds.
- **SC-003**: A delivery signed with a wrong or missing secret never starts a build (0 builds started from rejected deliveries in acceptance testing).
- **SC-004**: When a provider retries or re-sends a delivery with the same delivery ID, exactly one set of builds starts for that delivery in 100% of tested retries.
- **SC-005**: 100% of accepted deliveries, including filtered, disabled and rejected ones, appear in the Deliveries tab with their outcome and reason, and a developer with read access can identify why a delivery did not start a build without contacting an administrator.
- **SC-006**: A developer can redeliver a failed delivery and see the new build start, without pushing a commit or contacting the provider's administrator, in under 2 minutes.
- **SC-007**: Under a load of 50 deliveries per second per controller, 99% of deliveries are acknowledged within 200 ms.
- **SC-008**: A deploy portal that supplies a callback URL receives exactly one result notification per delivery after all its builds finish, in at least 99% of cases when its endpoint is available.
- **SC-009**: Support tickets tagged for webhook triggers fall by 50% six months after the LTS release (measured against the 167 tickets in the 12 months before this feature).
- **SC-010**: 40% of jobs that use "Trigger builds remotely" are converted to webhooks within a year of release.

## Assumptions

The PRD's open questions and gaps were resolved as follows. No clarification markers were left in the specification.

- **Scope of this release**: Covers PRD §5–§10 (hooks, receiving, filtering and mapping, duplicates, callbacks, Deliveries tab and redelivery, command line and API, administration, migration banner). Out of scope, per the PRD: replacing SCM polling or Multibranch / Organization Folder event handling, forge-specific commit status (GitHub Checks, GitLab pipelines), outbound notifications for builds not started by a hook, and removing "Trigger builds remotely" (it remains until at least the 2028 LTS).
- **Future items, not in this release**: folder-level hooks, per-hook rate limits, and forge-specific status reporting (PRD §13).
- **Open question 1 (curl example)**: Decided yes. Each Generic hook page shows a ready-to-run example of a signed request for that hook (the URL and the signature header computed for a sample body). This is documentation only and does not change behavior.
- **Open question 2 ("Send sample delivery")**: Decided no for this release. It is deferred because it would create builds from a button press and needs its own permission design. Revisit after design-partner beta.
- **Open question 3 (Bitbucket Data Center)**: Decided to document Bitbucket Data Center as the Generic preset in this release; no separate preset. Revisit in the next minor release, as the PRD suggests.
- **Open question 4 (history export)**: Decided out of scope for this release. The delivery data is available through the deliveries API (FR-038), which partners can use to export it.
- **Redelivery permission (FR-035)**: The PRD says anyone who can see the Deliveries tab can redeliver, but Redeliver starts builds, and G3 forbids a webhook from starting builds the user could not start with **Build Now**. Decided that Redeliver requires Item/Build on the job in addition to read access. Developers on design-partner controllers usually hold Item/Build, so the practical effect is small.
- **Owner permission changes**: A hook runs with its owner's current permissions, not the permissions the owner had when the hook was created. If the owner loses build permission, deliveries are recorded with outcome `unauthorized` (see User Story 4).
- **Delivery outcomes**: The outcome set is `triggered`, `filtered`, `duplicate`, `disabled`, `rejected`, `unauthorized` and `error`. `unauthorized` covers an owner who cannot build the job or whose account cannot be resolved. `error` covers a delivery that could not be queued because the dispatcher queue is full, or that failed internally.
- **Secret regeneration**: The old secret stops working immediately when the secret is regenerated. No grace period.
- **Rejected deliveries**: Deliveries that fail the secret check are stored for debugging (FR-033 applies, and the secret is never recorded) but cannot be redelivered, because they were never authenticated.
- **Body size limit**: The 5 MB limit comes from the PRD. The `413` response code and the rejected outcome for oversize bodies are the chosen behavior; the PRD did not specify a code.
- **Non-JSON bodies**: A body that is neither JSON nor the GitHub `payload=` form is recorded as `filtered` with a clear reason, since it is still authenticated and should be visible for debugging.
- **Duplicate window**: Duplicate detection covers the hook's delivery history (last 500 deliveries). A delivery ID that has aged out of that history is treated as new. This follows the PRD and is accepted; a longer window is a possible future change.
- **Missing delivery ID**: When a provider sends no delivery ID, one is generated and duplicate protection cannot apply to that delivery.
- **Aborted or stuck builds**: A build that is aborted or never leaves the queue counts as final for the callback, so a callback is always sent eventually.
- **Callback retry back-off**: The exact back-off intervals are left to the plan; the requirement is "increasing intervals, 3 retries".
- **Metrics**: The metrics in FR-044 are for administrators; users see per-hook history on the Deliveries tab instead.
- **Dependencies**: No new plugin or library dependency (PRD §12). The "started by" line in the Pipeline Graph View must show webhook-started builds; that change is owned by the Pipeline UX team and is a dependency of the release.
- **Delivery history size**: The 500-delivery history per hook is also the Deliveries tab's list size and the administrator's default.
- **Hook limits**: 20 hooks per job, and mapped values of 4 KB, are from the PRD and apply to all presets.
- **Users and roles**: "Job owner" means a user with configure permission on the job, "developer" means a user with read permission (and build permission for Redeliver), and "sender" means any caller presenting the hook's secret. Instance administrators hold the instance-wide settings permission.
- **Design partners**: Kestrel Payments, Orbis Media, Halden Energy and Tamarind Health are the beta group; they are not part of the requirements themselves.
