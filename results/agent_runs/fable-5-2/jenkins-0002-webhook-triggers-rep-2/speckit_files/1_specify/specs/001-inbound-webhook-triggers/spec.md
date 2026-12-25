# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: `001-inbound-webhook-triggers`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Inbound Webhook Triggers (v1.3, approved for build). Give every job a first-class webhook URL that GitHub, GitLab, Bitbucket or any internal tool can call, with a per-hook secret, event filtering, payload-to-parameter mapping and a result sent back to the caller, so teams stop wiring the deprecated 'Trigger builds remotely' token and several provider plugins into their pipelines."

## User Scenarios & Testing *(mandatory)*

Personas used below:

- **Jenkins administrator** — holds Overall/Administer; sets instance-wide webhook settings.
- **Job owner** — holds Item/Configure on the job; creates and edits hooks. Several teammates usually share this role.
- **Developer** — holds Item/Read on the job, often Item/Build as well; inspects deliveries and, when permitted to build, redelivers them.
- **Sender** — GitHub, GitLab, Bitbucket Cloud or an internal tool that calls the hook URL with the hook's secret.

### User Story 1 - Create a hook and have the next push build (Priority: P1)

A job owner opens **Webhooks → Add webhook** on a job, chooses a provider preset (GitHub, GitLab, Bitbucket Cloud or Generic), ticks the events the hook should react to, optionally sets a ref pattern and a parameter mapping (for example `BRANCH ← $.ref`, `GIT_SHA ← $.head_commit.id`), and saves. Jenkins shows the hook URL and, once only, the generated secret. The job owner pastes both into the provider. The next matching event from the provider starts a build of the job with the mapped parameters.

**Why this priority**: This is the core value of the feature (one URL and one secret per hook, any provider). Everything else builds on a delivery arriving, being authenticated, and starting a build.

**Independent Test**: Create a GitHub-preset hook on a parameterized job, send a correctly signed `push` delivery to the hook URL, and confirm that exactly one build starts with `BRANCH` and `GIT_SHA` taken from the payload; send the same delivery with a wrong signature and confirm nothing starts.

**Acceptance Scenarios**:

1. **Given** a job with a GitHub-preset hook reacting to `push`, **When** a `push` delivery signed with the hook's secret arrives, **Then** the sender receives an "accepted" answer containing the delivery ID and one build of the job starts, attributed to the webhook (hook name, delivery ID, source address).
2. **Given** a hook mapping `BRANCH ← $.ref` and `GIT_SHA ← $.head_commit.id`, **When** a matching delivery arrives, **Then** the started build receives those two parameter values from the payload; parameters the job does not define are not passed to the build.
3. **Given** a hook reacting only to `push` with ref pattern `refs/heads/main`, **When** a `pull_request` delivery or a push to `refs/heads/feature/x` arrives, **Then** no build starts and the delivery is recorded as `filtered` with a reason that names the mismatching event or ref.
4. **Given** a delivery whose signature or token does not match the hook's secret, **When** it arrives, **Then** the sender receives a "forbidden" answer, nothing starts, and the attempt is recorded as `rejected`.
5. **Given** a hook that lists `ENV` as a parameter that may be supplied in the URL, **When** the same signed body is posted to `…/webhook/<id>/?ENV=prod-eu` and to `…?ENV=prod-us`, **Then** two builds start with `ENV=prod-eu` and `ENV=prod-us` respectively, and a URL parameter not on the hook's list is ignored.
6. **Given** a newly created hook, **When** the job owner leaves the creation page and returns, **Then** the secret can no longer be displayed by anyone; it can only be regenerated.

---

### User Story 2 - A team shares hooks without widening anyone's access (Priority: P1)

A release lead sets up the team's hooks and goes on leave. Teammates who can configure the job keep adjusting filters, mappings and the list of extra jobs while the lead is away, and builds keep starting. At no point does a hook let any person — the teammate editing it, the developer redelivering, or the sender — start a build on a job that person, or the hook's owner, is not allowed to build.

**Why this priority**: The PRD's goal G3 ("webhooks are not a side door") is a release blocker: a trigger mechanism that can be used to start builds beyond the user's own permissions cannot ship in core.

**Independent Test**: With two users of different permissions, verify that (a) a teammate can edit another person's hook when the teammate may build every job the hook starts, and builds continue; (b) a teammate cannot add a job they may not build; (c) a delivery never starts a build on a job the hook's owner may not currently build.

**Acceptance Scenarios**:

1. **Given** a hook owned by user A on a job that users A and B may both configure and build, **When** B changes the hook's ref pattern, **Then** the change is saved, the owner remains A, the change is recorded in the hook's history with B's name, and subsequent deliveries still start builds.
2. **Given** user B may configure the hook's job but may not build job `ops/deploy-prod`, **When** B tries to add `ops/deploy-prod` to the hook's **also start** list, **Then** the save is refused with a message that does not reveal whether that job exists.
3. **Given** a hook whose **also start** list contains a job that editor B may not build, **When** B tries to change the hook's mapping, re-enable it, replace its secret or take ownership, **Then** the change is refused; B may still disable or delete the hook.
4. **Given** a hook whose owner has since lost Build permission on one **also start** job (or whose account no longer exists), **When** a valid delivery arrives, **Then** no build starts on that job, builds still start on the jobs the owner may build, and the delivery shows which targets were not started.
5. **Given** a hook owned by A, **When** B (who may configure the job and build every job the hook starts) chooses **Take ownership**, **Then** B becomes the owner and the change is recorded in the hook's history.
6. **Given** a user submits a job configuration (file upload, CLI or API) containing a hook whose owner field names another user, **When** it is saved, **Then** the submitted owner value is not trusted: the hook is not saved as owned by a person who did not themself take ownership.

---

### User Story 3 - A developer sees why a push did or did not build (Priority: P2)

A developer opens the job's **Deliveries** tab and sees, per hook, the most recent deliveries with time, source address, event, delivery ID, outcome, started builds and callback outcome. Expanding a delivery shows the headers, query string and body as received next to the parameters Jenkins mapped from them, so the developer can compare with the provider's own delivery log and fix the filter or mapping without asking an administrator.

**Why this priority**: Removes the main support burden ("GitHub says it delivered, Jenkins did nothing"). It depends on Story 1 but delivers its own value.

**Independent Test**: Send one delivery of each outcome to a hook and confirm a user with only Item/Read sees each with its reason, can expand it, and never sees the hook's secret or anything from which a valid delivery could be forged.

**Acceptance Scenarios**:

1. **Given** a filtered delivery, **When** a developer opens the Deliveries tab, **Then** the row reads, for example, "filtered: ref `refs/heads/feature/x` does not match `refs/heads/main`".
2. **Given** any authenticated delivery, **When** a developer expands it, **Then** they see its request headers, query string and body as received, plus the mapped parameters — except that headers carrying the secret or a signature are shown as present-but-redacted.
3. **Given** a GitLab-preset hook, **When** any user views any delivery through the UI, API or CLI, **Then** the token value sent by GitLab is never shown.
4. **Given** a delivery body or header containing markup or script, **When** it is displayed, **Then** it appears as literal text and is never interpreted by the browser.
5. **Given** a user without Item/Read on the job, **When** they request the Webhooks page, the Deliveries tab or the corresponding API, **Then** they are denied exactly as for the job itself.
6. **Given** the controller is restarted, **When** a developer opens the Deliveries tab afterwards, **Then** the delivery history recorded before the restart is still there.

---

### User Story 4 - Provider retries never start the same builds twice (Priority: P2)

A provider retries a delivery because the controller was slow to answer, or sends the same delivery twice. The release pipeline runs once.

**Why this priority**: Double deployments and double releases are costly; providers retry routinely.

**Independent Test**: Send the same authenticated delivery (same delivery ID) twice — once sequentially and once simultaneously — and confirm exactly one set of builds starts and the other copy is recorded as `duplicate`.

**Acceptance Scenarios**:

1. **Given** a delivery that already started builds, **When** a delivery with the same delivery ID arrives for the same hook, **Then** it is recorded as `duplicate` and starts nothing.
2. **Given** two copies of the same delivery arriving at the same moment, **When** both are processed, **Then** exactly one starts builds and the other is recorded as `duplicate`.
3. **Given** an unauthenticated request that used a particular delivery ID and was rejected, **When** a genuine delivery with that same ID arrives later, **Then** the genuine delivery is processed normally (rejected attempts never count as earlier deliveries).

---

### User Story 5 - One delivery starts several pipelines (Priority: P2)

A job owner at a monorepo team configures one hook on a dispatch job that **also starts** `svc-billing`, `svc-ledger` and `svc-reports`. One push starts all four jobs, each receiving the mapped parameters it defines.

**Why this priority**: Replaces seed jobs and glue for monorepo teams; depends on Story 1 and on the access rules of Story 2.

**Independent Test**: Configure a hook with two **also start** jobs the owner may build, send one delivery, and confirm three builds start with the same `BRANCH` and `GIT_SHA` and all three are linked from the delivery.

**Acceptance Scenarios**:

1. **Given** a hook with three **also start** jobs, **When** a matching delivery arrives, **Then** the hook's job and each listed job start one build each, and the delivery lists all started builds with links.
2. **Given** an **also start** job that does not define `GIT_SHA`, **When** it is started by a delivery, **Then** it does not receive `GIT_SHA`, and receives the mapped parameters it does define.
3. **Given** an **also start** entry naming a job that has been deleted, renamed or disabled, **When** a delivery arrives, **Then** the other jobs still start and the delivery records that target as not started.

---

### User Story 6 - Redeliver after a fix (Priority: P3)

After fixing a typo in the Jenkinsfile or a filter on the hook, a developer who is allowed to build the job clicks **Redeliver** on a stored delivery instead of pushing an empty commit. Jenkins runs the stored delivery through the hook's current filters and mapping again and records it as a new delivery that references the original.

**Why this priority**: A convenience that removes a common workaround; requires the delivery history from Story 3.

**Independent Test**: Redeliver a stored delivery as a user with Build permission and confirm a new delivery (referencing the original) starts builds; attempt the same as a user with only Read and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** a stored authenticated delivery and a developer with Build permission on the hook's job and on every job the hook would start, **When** the developer redelivers it, **Then** a new delivery with an ID derived from the original (`<original>-r<n>`) is processed with the hook's current configuration and references the original.
2. **Given** a user with Item/Read but not Item/Build on the hook's job, **When** they attempt to redeliver through the UI, CLI or API, **Then** the attempt is refused and nothing starts.
3. **Given** a hook that also starts a job the developer may not build, **When** the developer attempts to redeliver, **Then** the attempt is refused with an explanation and nothing starts.
4. **Given** a delivery recorded as `rejected`, **When** anyone views it, **Then** no Redeliver action is offered, and a redelivery request for it through the CLI or API is refused.
5. **Given** a redelivery, **When** it is recorded, **Then** the record shows who requested it.

---

### User Story 7 - The caller is told the result (Priority: P3)

An internal deploy portal posts a request that includes where it wants the result (`callback_url`). When every build started by that delivery has finished, Jenkins posts one result summary to that address — provided the destination is one the job owner and the administrator allow — and shows what the portal answered in the Deliveries tab.

**Why this priority**: Closes the loop for internal tools; independent of provider presets and can ship after the core path.

**Independent Test**: With an administrator-permitted destination, send a Generic delivery containing a `callback_url` under a prefix the hook allows, let the builds finish, and confirm exactly one result post arrives and its outcome is shown on the delivery; repeat with a destination that is not permitted and confirm nothing is sent.

**Acceptance Scenarios**:

1. **Given** a delivery that started three builds and has a permitted callback destination, **When** the last of the three completes, **Then** Jenkins sends exactly one result message containing the hook, the delivery ID, each build (job, number, result, link) and an overall result.
2. **Given** a hook with a configured callback URL and a delivery that supplies its own permitted `callback_url`, **When** the builds complete, **Then** the delivery's URL is used; if the delivery supplies none, the hook's URL is used.
3. **Given** a delivery supplying a `callback_url` that the hook does not allow, or that the administrator's permitted destinations do not include, **When** the builds complete, **Then** no request is sent to that address and the delivery shows "callback destination not permitted".
4. **Given** a permitted destination that answers with a redirect to an address that is not permitted, **When** the callback is sent, **Then** the redirect is not followed and the callback is recorded as failed.
5. **Given** a destination that answers with a server error or cannot be reached, **When** the callback is sent, **Then** it is retried up to 3 times with increasing delay and the final outcome (status, latency, start of the answer) is shown on the delivery.
6. **Given** a portal that knows the hook's secret, **When** it receives a callback, **Then** it can verify from the message that Jenkins sent it.

---

### User Story 8 - Administer, automate and migrate (Priority: P3)

An administrator adjusts instance-wide webhook settings or turns the feature off. Job owners manage hooks from the CLI and read hooks and deliveries through the REST API. A job owner converts a job that uses "Trigger builds remotely" into a Generic hook from a banner on the job.

**Why this priority**: Operational completeness and migration path; not required for the first usable slice.

**Independent Test**: Change the history size as an administrator and confirm older deliveries are trimmed; create, list and delete a hook from the CLI; convert a job with a remote-trigger token and confirm a Generic hook owned by the converting user exists while the old trigger still works.

**Acceptance Scenarios**:

1. **Given** an administrator, **When** they open the system configuration, **Then** they can set the number of background workers (default 4), the history size per hook (default 500), the callback timeout (default 10 s) and the permitted callback destinations (default: none).
2. **Given** the feature is switched off for the instance, **When** any delivery arrives or any user looks at a job, **Then** the hook endpoint answers "not found" and no Webhooks link or Deliveries tab is shown.
3. **Given** a job owner using the CLI, **When** they create a hook, **Then** the secret is printed once; listing hooks afterwards never prints secrets.
4. **Given** a job that uses "Trigger builds remotely", **When** a job owner clicks **Convert to webhook**, **Then** a Generic hook owned by that user is created with a newly generated secret shown once, and the old remote trigger keeps working unchanged.
5. **Given** a job's exported configuration containing hooks, **When** it is re-imported onto the same job by a user allowed to configure it, **Then** the hooks are preserved, subject to the ownership and permission rules of Story 2.

---

### Edge Cases

- **Body too large**: a delivery body over 5 MB is refused with a "too large" answer before it is stored or processed.
- **Body not parseable**: an authenticated delivery whose body is not valid JSON (or a valid GitHub form-encoded `payload=`) is recorded as `filtered` with the reason "body could not be read"; nothing starts.
- **Mapping path finds nothing**: the parameter is omitted (the job's default applies); the delivery shows the path as unmatched. A mapped value that is an object or array is passed as its JSON text. Values longer than 4 KB are truncated.
- **Unsafe or oversized delivery ID**: a sender-supplied delivery ID that is longer than 128 characters or contains characters other than letters, digits, `-`, `_`, `.` and `:` is refused with a "bad request" answer; it is never used to name or locate anything.
- **Disabled hook**: the secret is still checked; a valid delivery is accepted and recorded as `disabled`, an invalid one is rejected like any other.
- **Unknown hook ID or wrong HTTP method**: "not found" / "method not allowed"; nothing is recorded.
- **Backlog full**: when the background backlog is full, the sender gets a "try again later" answer rather than an acceptance that would be silently dropped.
- **Restart with accepted-but-unprocessed deliveries**: they are processed after restart; none is lost silently.
- **History rollover**: a delivery ID older than the retained history is no longer recognised as a duplicate (see Assumptions).
- **Flood of rejected requests**: rejected attempts are kept in a small separate allowance per hook and never displace authenticated deliveries or their duplicate detection; their bodies are not stored.
- **Build cancelled before it starts, or deleted before completion**: it counts as completed with a "not built / cancelled" result so the callback is still sent once.
- **Hook, job or owner changes mid-flight**: a delivery accepted before a hook was edited is processed with the hook as it is when processed; if the hook or job has been deleted in the meantime nothing starts.
- **Job renamed or moved**: the hook URL (based on the hook ID) keeps working and the history follows the job; **also start** entries naming a renamed job are reported as not started until corrected.
- **Job copied**: hooks in the copy get new IDs and new secrets, are owned by the user who made the copy, and are subject to the same permission checks as newly created hooks; delivery history is not copied.
- **Imported configuration reuses a hook ID** already used by another job: the imported hook gets a new ID; it can never capture or disturb the other job's deliveries.
- **21st hook**: refused with a message stating the limit of 20 per job.
- **Secret regenerated**: deliveries signed with the old secret are rejected from that moment.
- **Callback destination supplied both in body and in URL**: the URL value wins, as for other parameters, and is subject to the same destination checks.

## Requirements *(mandatory)*

### Functional Requirements

#### Hooks

- **FR-001**: Every job of any type MUST offer a **Webhooks** page to users with Item/Read on that job. A job MUST hold at most 20 hooks.
- **FR-002**: A hook MUST have: a name; a random, unguessable hook ID that is unique across the instance and forms part of its URL; a provider preset (GitHub, GitLab, Bitbucket Cloud, Generic); a secret; the events it reacts to; an optional ref pattern; a parameter mapping; a list of parameter names that may be supplied in the URL; an **also start** list of other jobs by full name; an optional callback URL; a list of allowed callback URL prefixes for delivery-supplied callbacks; an enabled switch; and an owner.
- **FR-003**: When a hook is created the system MUST generate a strong random secret and show it exactly once, with a way to copy it. **Regenerate secret** MUST replace it and show the new one once. For the GitLab preset the job owner MAY instead supply their own secret of at least 20 characters.
- **FR-004**: The secret MUST never be shown again after that single display, and MUST never appear in any page, API response, CLI listing, log, delivery record or hook history entry. In exported job configuration it MUST appear only in the protected form Jenkins already uses for stored secrets, under the same access rules as other secrets in job configuration.
- **FR-005**: Creating a hook, editing any hook of the job, enabling/disabling, deleting, taking ownership and regenerating or replacing the secret MUST require Item/Configure on the job.
- **FR-006**: The owner of a hook is the user who created it. The owner MUST be shown at the top of the hook page. Editing a hook MUST NOT change its owner. **Take ownership** MUST make the current user the owner.
- **FR-007**: Each hook MUST keep a history of `created`, `edited` (naming the fields changed, never their secret values), `secret regenerated`, `ownership taken` and `redelivered` entries with the acting user and time, visible to users with Item/Read. This history MUST NOT be alterable by importing job configuration.
- **FR-008**: The hook page MUST show the hook URL and, for Generic hooks, a ready-made example request that uses a placeholder in place of the secret.

#### Access rules — webhooks are not a side door (G3)

- **FR-009**: A delivery MUST start a build on a target job (the hook's own job or an **also start** job) only if, at the moment the delivery is processed, the hook's owner is an existing user who holds Item/Build on that target and the target can be built. Each target MUST be evaluated independently.
- **FR-010**: A user MUST be allowed to create a hook, or to save any change other than disabling or deleting it (including edits to events, ref pattern, mapping, URL-parameter list, **also start** list or callback settings, enabling, regenerating or replacing the secret, and taking ownership), only if that user holds Item/Build on the hook's own job and on every job in the resulting **also start** list.
- **FR-011**: When a target is refused under FR-009 or FR-010, the message shown MUST NOT distinguish between "does not exist" and "not permitted", so that hooks cannot be used to discover jobs a user may not see.
- **FR-012**: The rules in FR-005, FR-009 and FR-010 MUST apply identically to every way a hook can be created or changed: the web UI, CLI commands, REST API, and submission of a whole job configuration (upload, `update-job`, job creation from a configuration, copy). In particular, a submitted configuration MUST NOT be able to make a hook owned by any user other than the one submitting it, except where the hook is entirely unchanged by the submission; hooks added by a submission are owned by the submitting user.
- **FR-013**: Starting builds through a webhook MUST NOT give those builds any identity or authority beyond what the instance's existing build-authorization policy assigns to builds started by other automated triggers. The feature MUST NOT override or bypass an administrator's configured build-authorization policy, and nothing a sender supplies may influence the identity a build runs under.
- **FR-014**: A build started by a hook MUST show its cause as "Started by webhook *name* (delivery *id*) from *source address*" and MUST identify the hook's owner; for a redelivery it MUST also name the user who redelivered.

#### Receiving deliveries

- **FR-015**: A delivery is an HTTP `POST` to `/webhook/<hook-id>/` with a JSON body, or GitHub's form-encoded `payload=` body. The endpoint MUST be reachable without a Jenkins login and without a CSRF token; the hook's secret is the only credential.
- **FR-016**: A delivery MUST be accepted only if it proves knowledge of the hook's secret in the preset's form, checked against the exact bytes of the body as received:
  - GitHub: `X-Hub-Signature-256: sha256=<HMAC-SHA256 of the body with the secret>`
  - Bitbucket Cloud: `X-Hub-Signature: sha256=<HMAC-SHA256 of the body with the secret>`
  - GitLab: `X-Gitlab-Token: <secret>`
  - Generic: `X-Jenkins-Signature: sha256=<HMAC-SHA256 of the body with the secret>`
- **FR-017**: The secret check MUST NOT reveal, through response content or response timing, how much of a presented signature or token was correct.
- **FR-018**: The event type MUST be taken from `X-GitHub-Event`, `X-Gitlab-Event` or `X-Event-Key` according to the preset; for Generic hooks from the body's `event` field, defaulting to `trigger`.
- **FR-019**: The delivery ID MUST be the provider's own (`X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, `X-Request-UUID`, `X-Jenkins-Delivery`), or one generated by Jenkins if none is sent. Sender-supplied IDs MUST be validated (at most 128 characters; letters, digits, `-`, `_`, `.`, `:`) and refused with a "bad request" answer otherwise.
- **FR-020**: On accepting a delivery the system MUST durably record it and answer `202 Accepted` with `{"delivery": "<delivery id>"}` without waiting for filtering or build scheduling, which happen in the background.
- **FR-021**: Responses MUST be: `404` for an unknown hook ID or when the feature is switched off; `403` for a missing or non-matching secret; `413` for a body over 5 MB (enforced without reading or storing the excess); `400` for an invalid delivery ID; `503` when the background backlog is full; `202` for an authenticated delivery to an enabled or disabled hook.
- **FR-022**: A disabled hook MUST still check the secret; an authenticated delivery MUST be recorded as `disabled` and start nothing.
- **FR-023**: A delivery that fails the secret check MUST be recorded as `rejected` with time, source address, event, validated delivery ID (if any) and the reason (credential missing, malformed or not matching). Its body and its credential headers MUST NOT be stored. Rejected records MUST be kept in a separate allowance of the most recent 50 per hook, MUST NOT displace authenticated deliveries from the history, and MUST NOT take part in duplicate detection.

#### Filtering and parameter mapping

- **FR-024**: Events MUST be selectable per preset from the provider's event names (GitHub: `push`, `pull_request`, `release`, `workflow_dispatch`, …; GitLab: `Push Hook`, `Merge Request Hook`, `Tag Push Hook`, …; Bitbucket Cloud: its event keys); for Generic, free text. A delivery whose event is not selected MUST be recorded as `filtered`.
- **FR-025**: The optional ref pattern MUST be a glob matched against the ref the preset extracts from the body (GitHub and Generic: `$.ref`; GitLab: `$.ref` or `$.object_attributes.target_branch`; Bitbucket Cloud: `$.push.changes[0].new.name`). A non-matching delivery MUST be recorded as `filtered` with a reason naming the actual ref and the pattern.
- **FR-026**: Parameter mapping MUST be rows of *parameter name ← path into the body*, using a small path notation limited to the root (`$`), named members (`.name`, `['name']`) and array positions (`[n]`). Presets MUST come with default rows for `BRANCH`, `GIT_SHA` and `SENDER`. A mapped value MUST be truncated to 4 KB.
- **FR-027**: Build parameters MAY also be supplied in the URL query string of a delivery, but only for parameter names the hook explicitly lists as allowed in the URL (empty by default). For listed names the URL value MUST take precedence over the value mapped from the body. Unlisted query parameters MUST be ignored for building and shown as ignored on the delivery.
- **FR-028**: Each started job MUST receive only those parameters that it defines; all others MUST be dropped. Values MUST be subject to the same validation the job applies to parameters of manually started builds.
- **FR-029**: The reserved mapping target `callback_url` MUST be mappable like any parameter and MUST default to `$.callback_url` for Generic hooks; it is never passed to builds as a parameter.

#### Duplicate deliveries

- **FR-030**: An authenticated delivery whose delivery ID matches an earlier authenticated delivery in the same hook's retained history MUST be recorded as `duplicate` and start nothing.
- **FR-031**: Duplicate detection MUST hold when copies of a delivery are received or processed at the same time: at most one of them may start builds.

#### Result callback

- **FR-032**: When every build started by a delivery has completed (or can no longer run), the system MUST send exactly one `POST` with a JSON body `{hook, delivery, builds:[{job, number, result, url}], result}` to the delivery's callback URL, if it has one that is permitted.
- **FR-033**: The callback URL MUST be the one supplied by the delivery (the `callback_url` mapping, or a `callback_url` query parameter, the latter taking precedence), otherwise the hook's configured callback URL.
- **FR-034**: A delivery-supplied callback URL MUST be used only if it begins with one of the allowed callback URL prefixes configured on the hook; otherwise it MUST be ignored in favour of no callback, and the delivery MUST show "callback destination not permitted".
- **FR-035**: Every callback destination — whether configured on the hook or supplied by a delivery — MUST also fall within the instance-wide list of permitted callback destinations maintained by administrators. That list is empty by default, in which case no callbacks are sent. Destinations MUST use HTTPS unless an administrator has explicitly permitted a plain-HTTP destination.
- **FR-036**: Callbacks MUST use Jenkins' outbound proxy settings, time out after the configured callback timeout (default 10 s), and be retried up to 3 times with increasing delay on server errors or connection failures. A redirect MUST be followed only if its target also satisfies FR-035, up to 5 redirects; otherwise the attempt fails.
- **FR-037**: Each callback MUST carry proof that Jenkins sent it, verifiable by a receiver who knows the hook's secret (a signature over the callback body), without ever transmitting the secret itself.
- **FR-038**: The callback's outcome (destination, status code, latency and the first 4 KB of the response body, or the reason it was not sent) MUST be stored on the delivery and shown in the Deliveries tab.

#### Deliveries tab

- **FR-039**: The job's **Deliveries** tab MUST be visible to users with Item/Read on the job and MUST list, per hook, the most recent deliveries up to the configured history size (default 500): time, source address, event, delivery ID, outcome, builds started (with links), targets not started, and callback outcome.
- **FR-040**: Outcomes MUST be: `triggered` (at least one build started), `filtered`, `duplicate`, `disabled`, `rejected`, and `not started` (passed the filters but no target could be started), each with a human-readable reason.
- **FR-041**: Expanding an authenticated delivery MUST show its request headers, query string and body as received, next to the parameters mapped from them, with these exceptions: the values of headers that carry the hook's secret or a signature derived from it (`X-Gitlab-Token`, `X-Hub-Signature`, `X-Hub-Signature-256`, `X-Jenkins-Signature`) and of general credential headers (`Authorization`, `Proxy-Authorization`, `Cookie`) MUST NOT be stored or shown; the delivery shows only that the header was present and whether verification passed. Values mapped to parameters that the job defines as sensitive MUST be masked.
- **FR-042**: All content that originates outside Jenkins (headers, query string, body, event names, delivery IDs, callback responses) MUST be displayed as inert text.
- **FR-043**: Delivery history MUST survive a controller restart and MUST be removed when its hook or job is deleted.

#### Redeliver

- **FR-044**: Each authenticated delivery MUST offer a **Redeliver** action that processes the stored delivery again through the hook's current filters, mapping and build starting, as a new delivery with ID `<original>-r<n>` that references the original and records the requesting user. Redelivery does not repeat the secret check and is not treated as a duplicate of the original.
- **FR-045**: Redelivering (UI, CLI or API) MUST require Item/Build on the hook's job and on every **also start** job the hook currently lists; otherwise it MUST be refused and start nothing. The owner checks of FR-009 MUST still apply to the redelivered delivery.
- **FR-046**: Deliveries recorded as `rejected` MUST NOT be redeliverable by any means.

#### CLI and REST API

- **FR-047**: The CLI MUST provide `list-webhooks <job>`, `create-webhook <job> --preset … --name …` (prints the secret once), `delete-webhook <job> <hook-id>` and `redeliver-webhook <job> <delivery-id>`, each enforcing the same permissions as the corresponding UI action.
- **FR-048**: The REST API MUST list a job's hooks (without secrets) at `job/<name>/webhooks/api/json` and a hook's deliveries at `job/<name>/webhooks/<hook-id>/deliveries/api/json`, with the same detail and the same redactions as FR-041, for users with Item/Read.
- **FR-049**: Hooks MUST be part of the job's stored configuration so that exporting and re-importing a job's configuration preserves them, subject to FR-012. A hook whose ID is already used by a different job MUST be given a new ID on import.

#### Administration, rollout and observability

- **FR-050**: Users with Overall/Administer MUST be able to set, in the system configuration: number of background workers (default 4), history size per hook (default 500), callback timeout (default 10 s) and permitted callback destinations (default none).
- **FR-051**: The feature MUST be on by default and MUST be switchable off for the whole instance by an administrator-controlled startup setting (`jenkins.webhooks.enabled=false`), which hides all webhook UI and makes the endpoint answer `404`.
- **FR-052**: Jobs using "Trigger builds remotely" MUST show a **Convert to webhook** banner to users with Item/Configure. Converting MUST create a Generic hook owned by the converting user with a newly generated secret, and MUST leave the existing remote trigger in place and working.
- **FR-053**: The job configuration help for "Trigger builds remotely" MUST point to Webhooks.
- **FR-054**: The system MUST expose operational measurements to administrators: deliveries per minute by outcome, time to answer deliveries, background backlog depth, time from delivery to build start, and callback success rate.
- **FR-055**: Processing deliveries in the background MUST NOT delay the scheduling of other builds more than starting the same builds manually would, and one slow or failing delivery MUST NOT block receiving or processing others.

### Key Entities *(include if feature involves data)*

- **Hook**: A webhook configuration belonging to one job. Attributes: ID, name, preset, secret, owner, events, ref pattern, parameter mappings (name ← path), parameter names allowed in the URL, **also start** job names, callback URL, allowed callback URL prefixes, enabled flag, creation and last-edit user and time. Travels with the job's configuration.
- **Hook history entry**: An audit record on a hook: what happened (created, edited with field names, secret regenerated, ownership taken, redelivered), who did it, and when.
- **Delivery**: One received request for one hook. Attributes: delivery ID, hook, receive time, source address, headers (with credential values removed), query string, body, event, outcome and reason, mapped parameters, builds started, targets not started, callback outcome, reference to the original delivery and requesting user when it is a redelivery. Kept per hook up to the history size and across restarts.
- **Rejected attempt**: A minimal record of a request that failed the secret check (time, source address, event, reason); no body, no credentials; kept separately from deliveries.
- **Callback outcome**: Destination, status, latency and the first 4 KB of the answer, or the reason no callback was sent.
- **Instance webhook settings**: Worker count, history size, callback timeout, permitted callback destinations, feature on/off.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A job owner can go from opening the job to a first provider-triggered build in under 5 minutes, entering one URL and one secret at the provider.
- **SC-002**: 99% of deliveries are acknowledged to the sender within 200 ms while the instance receives 50 deliveries per second.
- **SC-003**: For design partners, the median time from a push to the start of its build is under 5 seconds.
- **SC-004**: In testing, 100% of deliveries without a valid secret start no build, and 0 builds are started on any job that the hook's owner, the person who last changed the hook, or the person redelivering could not start with **Build Now**.
- **SC-005**: In testing, 100% of repeated deliveries carrying the same delivery ID within the retained history — including simultaneous copies — start builds at most once.
- **SC-006**: A developer with only read access can determine why a given delivery did or did not start a build in under 2 minutes, without administrator help and without any log-level change.
- **SC-007**: The hook's secret, and any value from which a valid delivery could be forged, is retrievable from zero pages, API responses, CLI outputs or delivery records after its one-time display.
- **SC-008**: No callback request is ever sent to a destination outside the administrator-permitted list, including via redirects.
- **SC-009**: 100% of deliveries acknowledged before a controller restart are visible in the delivery history after it, each with a final outcome.
- **SC-010**: Support tickets tagged `triggers/webhook` fall by 50% within six months of the LTS release containing the feature.
- **SC-011**: 40% of jobs using "Trigger builds remotely" are converted to webhooks within one year of that LTS release.

## Assumptions

### Decisions that depart from the PRD

The PRD states G2 ("every delivery is authenticated") and G3 ("a webhook never lets anyone start a build they could not start themselves with Build Now") as goals. Several of its detailed requirements conflict with those goals or expose the hook's secret. Where they conflict, this specification follows the goals. Nobody was available to confirm these decisions; each should be reviewed by the product manager and engineering lead.

- **Editing a hook someone else owns (PRD FR-4)**: The PRD lets any job owner edit a hook's **also start** list and mapping while builds continue on the original owner's authority, which would let an editor start builds on jobs only the owner can build. Decision: editing still does not change the owner, but the editor must be able to build every job the hook starts (FR-010), and the same holds for enabling, replacing the secret and taking ownership. Story 4 (teammates keep hooks working while the creator is away) is preserved for teammates with the usual team permissions.
- **Builds "run as the owner" (PRD FR-4, §7.2)**: The PRD has builds run with the owner's identity through a built-in mechanism placed ahead of any administrator-configured build authorization. Because anyone who can configure the job controls what its build does, that would let teammates act with the owner's personal authority, and would override administrators' policy. Decision: the owner's permissions are the ceiling for what a hook may *start* (FR-009), but the running build gets no identity beyond what the instance's policy gives automated triggers (FR-013).
- **Who may redeliver (PRD FR-23, §8)**: The PRD lets anyone who can see the Deliveries tab redeliver, which would let read-only users start builds. Decision: redelivery requires Build permission on every job it would start (FR-045). Redelivery is refused entirely, rather than partially performed, when the user lacks permission on any target, to avoid surprising partial fan-outs.
- **Redelivering rejected deliveries (PRD FR-23)**: The PRD's reasoning that the secret check "already passed" does not hold for rejected deliveries. Decision: they cannot be redelivered (FR-046).
- **Showing deliveries "exactly as received" (PRD FR-22)**: Shown verbatim, the headers would reveal the GitLab token (which is the secret) and, for the other presets, a signature that could be replayed with the body by any reader. Decision: credential and signature header values are neither stored nor shown (FR-041); everything else is shown as received.
- **URL query parameters (PRD FR-9)**: The query string is not covered by any preset's signature, so accepting arbitrary build parameters from it would let anyone holding one validly signed body alter builds. Decision: only parameter names the job owner lists on the hook are accepted from the URL (FR-027). Story 6 works by listing `ENV`. Migrating scripts therefore need the hook to list their parameters in addition to changing the path.
- **Callback destinations (PRD FR-18, FR-19, FR-20)**: A callback address chosen by the sender, followed through redirects, with the answer displayed to readers, would let senders and job owners make the controller call arbitrary internal systems and read the responses. Decision: delivery-supplied addresses must match prefixes configured on the hook (FR-034); all destinations must be in an administrator-maintained permitted list that is empty by default (FR-035); redirects are followed only to permitted destinations (FR-036). Consequence: callbacks do not work until an administrator permits at least one destination.
- **Recording rejected deliveries (PRD FR-11, FR-16)**: Stored in full in the same history, unauthenticated requests could fill storage, push genuine deliveries out of the history, and cause genuine deliveries to be treated as duplicates. Decision: minimal, separately bounded records that are ignored by duplicate detection (FR-023).
- **Disabled hooks (PRD FR-11)**: The secret is checked before a delivery is recorded as `disabled`, so that a disabled hook does not accept unauthenticated content.
- **Convert to webhook (PRD §10)**: The PRD reuses the old remote-trigger token as the hook secret. That token is, by the PRD's own account, present in URLs, proxy logs and shell history. Decision: conversion generates a new secret (FR-052); callers must adopt the signed request format in any case.
- **Job configuration import (PRD §5.7, §8)**: Because hooks (including the owner field) travel in job configuration, the ownership and permission rules are applied to imports as well (FR-012), and hook history cannot be rewritten by import (FR-007).
- **Additions not in the PRD**: an outcome `not started` for deliveries that pass the filters but start nothing (FR-040); validation of sender-supplied delivery IDs (FR-019); `413` and `503` answers (FR-021); a signature on callbacks (FR-037); simultaneous-duplicate handling (FR-031), since the PRD's sequence would let two concurrent copies both start builds.

### Open questions from the PRD, resolved

- A ready-made example request is shown for Generic hooks, with a placeholder for the secret (FR-008).
- A **Send sample delivery** button is out of scope for this release.
- Bitbucket Data Center is not a preset in this release; it is documented as usable through the Generic preset.
- Export of delivery history as NDJSON is out of scope; the deliveries API covers programmatic access.

### Other assumptions

- A duplicate is defined relative to the hook's retained history; a retry arriving after its original has rolled out of the history is treated as new. An earlier delivery with any authenticated outcome (including `filtered` and `disabled`) makes a later one with the same ID a duplicate, as in the PRD; **Redeliver** is the way to re-run such a delivery after fixing a hook.
- Viewing delivery bodies requires only Item/Read, as the PRD specifies. Payloads may contain information such as commit messages and author e-mail addresses; teams that grant Item/Read broadly (including to anonymous users) are assumed to accept that readers of a job may see the payloads that trigger it. Documentation will call this out.
- Stored delivery bodies can be large (up to 5 MB each, up to the history size per hook). Administrators manage the resulting disk use through the history-size setting.
- The source address shown is the client address as Jenkins already determines it for other requests, including its existing handling of reverse proxies.
- Hooks defined by automation that runs without a personal user identity (for example configuration-as-code applied with administrative authority) must name an owner explicitly; this is accepted only from administrative contexts.
- Senders use HTTPS to reach Jenkins; protecting deliveries in transit is the responsibility of the instance's existing transport setup.
- Out of scope, as in the PRD: replacing SCM polling or Multibranch/Organization Folder branch discovery; forge-specific status reporting; notifications for builds not started by a hook; removing "Trigger builds remotely" (it stays until at least the 2028 LTS); folder-level hooks; per-hook rate limits.
- The feature adds no new third-party runtime dependency to core.
- Showing the webhook cause in the Pipeline Graph View's "started by" line depends on a small change owned by the Pipeline UX team and is tracked outside this specification.
- The project constitution (`.specify/memory/constitution.md`) is still an unfilled template, so no project-specific principles constrained this specification.
