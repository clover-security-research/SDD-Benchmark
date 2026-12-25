# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: `001-inbound-webhook-triggers` (no git branch was created by this step; the checkout is on a detached HEAD)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Inbound Webhook Triggers (v1.3): give every job a first-class webhook URL that GitHub, GitLab, Bitbucket or any internal tool can call, with a per-hook secret, event filtering, payload-to-parameter mapping, a result sent back to the caller, a per-job delivery history, and retry safety, replacing the deprecated "Trigger builds remotely" token and provider-specific plugin wiring."

## Summary

Most builds are started by something outside Jenkins. Today that means the deprecated remote-trigger token (no record of who called or why nothing happened), several provider plugins that each answer differently, or a third-party generic plugin with per-job tokens and no history. This feature gives every job one or more **hooks**. Each hook has its own URL and secret. A hook authenticates each delivery, filters it, maps its payload to build parameters, starts builds (optionally in other jobs too), keeps a visible history of what arrived and what happened, and tells the caller the result.

The PRD's six goals are binding. Where a PRD requirement conflicts with one of them, this specification resolves the conflict in favour of the goal and records the decision in **Assumptions & Decisions** (items D1–D14).

- **G1**: One URL per hook, any provider.
- **G2**: Every delivery is authenticated.
- **G3**: A webhook is never a side door: it never lets anyone start a build they could not start themselves with **Build Now**.
- **G4**: Developers can debug their own webhooks without an administrator.
- **G5**: The sender can learn the result of the builds it started.
- **G6**: Retries never double-deploy.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a forge to a job with one URL and one secret (Priority: P1)

A job owner opens a job's **Webhooks** page, adds a hook, chooses a provider preset (GitHub, GitLab, Bitbucket Cloud or Generic), selects the events to react to, and copies the URL and secret into the provider. The next matching event starts a build.

**Why this priority**: This is the core value (G1, G2). Nothing else is useful without it.

**Independent Test**: Create a GitHub hook on a job, send a correctly signed `push` delivery, and verify a build starts and the sender receives an immediate acceptance containing a delivery ID.

**Acceptance Scenarios**:

1. **Given** a job with no hooks, **When** a job owner adds a GitHub hook for `push` and `pull_request`, **Then** the hook page shows the hook URL and the generated secret exactly once with a copy control, and the secret is never shown again on any page or API.
2. **Given** an enabled hook, **When** a delivery arrives with a valid secret in the preset's form and a subscribed event, **Then** the sender gets an immediate "accepted" answer with the delivery ID and a build starts shortly afterwards.
3. **Given** an enabled hook, **When** a delivery arrives with a missing or wrong secret, **Then** the sender gets "forbidden", no build starts, and the attempt is recorded as `rejected`.
4. **Given** a hook ID that does not exist, **When** a delivery arrives, **Then** the sender gets "not found" and nothing is recorded.
5. **Given** a disabled hook, **When** a delivery arrives with a valid secret, **Then** the sender gets "accepted", no build starts, and the delivery is recorded as `disabled`. **When** a disabled hook receives a delivery with an invalid secret, **Then** it is answered "forbidden" and recorded as `rejected` (D5).
6. **Given** each of the four presets, **When** a delivery carries the secret in that preset's documented form (see FR-007), **Then** it is accepted; a delivery signed in another preset's form is rejected.

---

### User Story 2 - Developers see why a delivery did or did not build, and redeliver (Priority: P1)

A developer opens a job's **Deliveries** tab and sees every recent delivery with its time, source address, event, delivery ID, outcome (with the reason for `filtered`), builds started, and callback outcome. Expanding a row shows what arrived next to the parameters Jenkins derived from it. After fixing the Jenkinsfile, they redeliver a failed delivery instead of pushing an empty commit.

**Why this priority**: G4 is the main source of today's support load (167 tickets/year, 3.1-day median resolution).

**Independent Test**: Send a delivery whose ref does not match the hook's ref pattern, open the Deliveries tab as a user who can only read the job, and verify the outcome and reason are visible and the expanded view shows the received request.

**Acceptance Scenarios**:

1. **Given** a delivery whose ref does not match the ref pattern, **When** a user with read access opens the Deliveries tab, **Then** the delivery is shown as `filtered` with a reason naming the actual ref and the expected pattern.
2. **Given** any delivery, **When** the user expands it, **Then** they see the request headers, query string and body as received (with the redactions in FR-024) alongside the mapped parameters.
3. **Given** a user who can read the job but cannot build it, **When** they view a delivery, **Then** Redeliver is not offered, and an attempt through the CLI or API is refused (D2).
4. **Given** a user who can build the job and every job the hook also starts, **When** they redeliver an accepted delivery, **Then** it is processed again against the hook's current filters, mapping and targets as a new delivery that references the original, and the original is unchanged.
5. **Given** a delivery recorded as `rejected`, **When** a user views it, **Then** it cannot be redelivered, because it never passed authentication (D3).
6. **Given** a hook with more than the history limit of deliveries, **When** the tab is viewed, **Then** only the most recent deliveries up to the limit are listed per hook, and the history survives a controller restart.

---

### User Story 3 - Map payload fields to parameters (Priority: P1)

A job owner maps payload fields to build parameters (for example the pushed ref to `BRANCH` and the head commit to `GIT_SHA`) so the pipeline builds exactly what was pushed. Presets provide defaults. A sender can also override or supply parameters on the URL query string, so one signed payload can serve several environments.

**Why this priority**: Without it, a hook can only run an unparameterized build.

**Independent Test**: Configure a mapping, send a delivery, and verify the build received the mapped values; repeat with a query-string value for the same name and verify the query-string value wins.

**Acceptance Scenarios**:

1. **Given** a mapping of `BRANCH` to the ref field, **When** a matching delivery arrives, **Then** the build's `BRANCH` parameter has the ref value and the delivery shows the mapped parameters.
2. **Given** a query string `?ENV=prod-eu&DRY_RUN=false`, **When** the delivery arrives, **Then** those values are passed as parameters and take precedence over body-mapped values of the same name.
3. **Given** a mapped value longer than 4 KB, **When** the delivery is processed, **Then** the value is truncated to 4 KB.
4. **Given** a mapping path that matches nothing in the body, **When** the delivery is processed, **Then** the parameter is left to the job's own default and the delivery shows that it was not found; processing does not fail.
5. **Given** a target job that does not define a mapped parameter, **When** it is started, **Then** that parameter is dropped for that job only.

---

### User Story 4 - One delivery starts several jobs (Priority: P2)

A job owner lists additional jobs by full name (for example `halden/services/svc-billing`) that the same delivery also starts, each with the same mapped parameters.

**Why this priority**: Monorepo teams (Halden) need it; the single-job flow works without it.

**Independent Test**: Configure a hook with three also-start jobs, send one delivery, and verify four builds start with the same `BRANCH` and `GIT_SHA`, each listed on the delivery.

**Acceptance Scenarios**:

1. **Given** a hook with three also-start jobs, **When** a matching delivery arrives, **Then** one build starts in the hook's job and in each also-start job it may start, and the delivery lists all of them with links.
2. **Given** an also-start job that does not exist, is not visible to the hook's owner, or that the owner may not build, **When** a delivery arrives, **Then** that job is skipped, the reason is recorded per job on the delivery, and the other jobs still start (D1).
3. **Given** a user editing a hook who lacks permission to build an also-start job they try to add, **When** they save, **Then** the save is refused for that entry (D1).

---

### User Story 5 - Builds run as a responsible person and teams can keep hooks alive (Priority: P2)

A hook has an owner (initially its creator). Builds started by the hook run with that owner's identity and permissions. Any teammate who can configure the job can adjust the hook without changing its owner, so hooks keep working when the creator is away. A teammate can **Take ownership**.

**Why this priority**: It defines who builds run as and keeps teams unblocked, but a single-user setup works without it.

**Independent Test**: As user A create a hook; as user B (configure rights only) edit its filter; verify the owner is still A, the change is recorded with B's name, and a subsequent delivery builds as A.

**Acceptance Scenarios**:

1. **Given** a hook owned by A, **When** B (job configure rights) edits events, ref pattern, mapping, also-start list or callback, **Then** the owner remains A and the history shows B edited which fields.
2. **Given** a hook owned by A, **When** B takes ownership, **Then** B is the owner, subsequent builds run as B, and the history records the change.
3. **Given** a delivery for a hook whose owner no longer exists, is disabled, or no longer has build permission on the job, **When** it is processed, **Then** no build starts, the delivery shows an error outcome with the reason, and it is never run as an anonymous or system identity (D1).
4. **Given** a hook-started build, **When** its cause is shown, **Then** it reads "Started by webhook *name* (delivery *id*) from *source IP*", including in the Pipeline graph view.

---

### User Story 6 - Tell the caller the result (Priority: P2)

When every build started by a delivery has finished, Jenkins posts a JSON result to a callback URL so a deploy portal can show the outcome for its own request. The URL may be configured on the hook or supplied per delivery (body mapping or query parameter).

**Why this priority**: G5; essential for the portal use case (Orbis) but not for forge use.

**Independent Test**: Post a delivery with a per-request callback URL on an allowed host, let the build finish, and verify exactly one result callback arrives and the delivery shows its outcome.

**Acceptance Scenarios**:

1. **Given** a delivery that started builds, **When** all of them have completed (any result, including aborted or cancelled while queued), **Then** exactly one callback is sent containing the hook, the delivery ID, each build's job, number, result and URL, and an overall result.
2. **Given** a callback destination answering 5xx or failing to connect, **When** the callback is sent, **Then** it is retried 3 times with back-off, after which the failure is recorded.
3. **Given** any callback attempt, **When** it finishes, **Then** the delivery shows the status code, latency and the first 4 KB of the response body.
4. **Given** a sender-supplied callback URL that is not permitted under FR-032, **When** the delivery is processed, **Then** builds still start, no callback is sent, and the delivery shows that the callback URL was refused and why.
5. **Given** a delivery that starts no build (filtered, duplicate, disabled), **Then** no callback is sent.

---

### User Story 7 - Retries never double-deploy (Priority: P2)

When a provider re-sends a delivery with the same delivery ID, for example because Jenkins answered slowly, the builds start once.

**Why this priority**: G6; prevents double deploys.

**Independent Test**: Send the same delivery twice, including twice concurrently, and verify one set of builds and the second recorded as `duplicate`.

**Acceptance Scenarios**:

1. **Given** a delivery already accepted by a hook, **When** another delivery with the same ID arrives for that hook, **Then** it is recorded as `duplicate` and starts nothing, even if the first is still being processed.
2. **Given** two deliveries with the same ID arriving at the same moment, **Then** exactly one is processed.
3. **Given** a redelivery, **Then** it is never treated as a duplicate of its original.

---

### User Story 8 - Script and automate hooks; migrate off the legacy token (Priority: P3)

Administrators and job owners manage hooks and redeliver from the command line and REST API, and hooks round-trip through job configuration export/import and configuration-as-code. Jobs using "Trigger builds remotely" offer **Convert to webhook**.

**Why this priority**: Needed for adoption at scale and for retiring the legacy token, but not for first use.

**Independent Test**: Create a hook from the CLI (secret printed once), list hooks via the REST API (no secrets), export and re-import the job configuration, and confirm the hook is unchanged.

**Acceptance Scenarios**:

1. **Given** the CLI, **When** a user with configure rights runs `create-webhook`, **Then** the hook is created and the secret is printed once; `list-webhooks`, `delete-webhook` and `redeliver-webhook` behave as in the UI with the same permission checks.
2. **Given** the REST API, **When** a user with read access requests the hook list, **Then** hooks are returned without secrets; the deliveries endpoint returns the same detail and redactions as the expanded UI view.
3. **Given** a job configuration export, **When** it is imported into a different job, **Then** hook IDs that already exist on another job are not accepted as-is (D10).
4. **Given** a job with the legacy remote-trigger token, **When** a user with configure rights chooses **Convert to webhook**, **Then** a Generic hook is created using the old token as its secret, owned by the converting user; the legacy option keeps working.

---

### User Story 9 - Administrators control the feature (Priority: P3)

An administrator sets worker count, history size per hook and callback timeout, may maintain the allowed callback destinations, and can hide the whole feature.

**Why this priority**: Operability and rollout safety.

**Independent Test**: Change the history size and verify new limits apply; set the instance-level switch off and verify the Webhooks UI and endpoint are unavailable.

**Acceptance Scenarios**:

1. **Given** the instance-wide settings page, **When** an administrator changes the settings, **Then** they take effect without losing existing history, and only users with administer permission can change them.
2. **Given** the feature is turned off by the startup switch, **Then** no Webhooks links, pages, endpoint or commands are exposed, and existing configuration is preserved.

---

### Edge Cases

- **Body size**: a delivery body over 5 MB is refused with "payload too large", not recorded as accepted, and starts nothing.
- **Backlog full**: when the background backlog (10,000 deliveries) is full, the sender gets "service unavailable" with a retry hint and the delivery is not recorded as accepted, so the provider's retry is not mistaken for a duplicate (D6).
- **Restart mid-processing**: deliveries accepted but not yet processed when Jenkins restarts are processed after restart; completed-but-uncalled-back deliveries still send their callback. Builds are never started twice because of a restart (D6).
- **Invalid body**: a signed delivery whose body is not valid JSON (or GitHub form-encoded `payload=`) is recorded with an error outcome explaining why; nothing starts.
- **Missing event header** on a forge preset: recorded with an error outcome; Generic defaults the event to `trigger`.
- **Same hook, many deliveries**: deliveries for the same hook are processed in the order they were received (D7).
- **Hook limit**: creating a 21st hook on a job is refused with a clear message.
- **Job rename, move, delete, copy**: history follows rename/move, is removed with the job, and hook IDs and secrets are regenerated on copy (D10).
- **Hook deleted** while deliveries are being processed or awaiting callback: in-flight work finishes; no new deliveries are accepted.
- **Parameters on targets**: also-start jobs that are not parameterized still start (parameters dropped); a job that cannot accept builds (disabled) is skipped with a reason.
- **Self-reference / loops**: a hook listing its own job, or listing the same job twice, starts that job once. A cap of 25 also-start entries per hook applies (D8).
- **Query-string abuse**: parameter names that the sender supplies but the target job does not define are dropped, as with a parameterized build today.
- **Rejected-delivery flooding**: unauthenticated callers sending bad secrets cannot evict legitimate history or fill disk (D4).
- **Unreachable or slow callback host**: does not delay other deliveries or builds.
- **Multibranch / Organization Folder projects** are not targets of this feature; they keep their own SCM event handling.

## Requirements *(mandatory)*

### Functional Requirements

**Hooks (job-level management)**

- **FR-001**: Every job type shall offer a **Webhooks** page. A job may have at most 20 hooks.
- **FR-002**: A hook shall have a name, a randomly generated hook ID that forms part of its URL, a provider preset (GitHub, GitLab, Bitbucket Cloud, Generic), a secret, subscribed events, an optional ref pattern, a parameter mapping, an also-start list, an optional callback URL, an enabled switch, an owner, and a change history.
- **FR-003**: The also-start list shall name other jobs by full name. Each is started by the same delivery in addition to the hook's own job and receives the mapped parameters it defines. The list is limited to 25 entries (D8).
- **FR-004**: Builds started by a hook shall run as the hook's owner, the user who created it. The owner is shown at the top of the hook page. Editing a hook shall not change its owner. **Take ownership** makes the current user the owner. Users with configure rights on the job may edit, enable or disable, delete, regenerate the secret of, and take ownership of any hook of that job.
- **FR-005**: On creation, a secret shall be generated and shown once with a copy control. **Regenerate secret** replaces it (the old one stops working immediately). For GitLab hooks the user may instead paste their own secret. Secrets shall be stored protected, never displayed on any page, API response or log, and compared without timing leakage.
- **FR-006**: The hook page shall show the hook URL, the preset's expected secret header form, and, for Generic hooks, a ready-made example command (D12).

**Receiving deliveries**

- **FR-007**: Deliveries are `POST` requests to `/webhook/<hook-id>/` with a JSON body (or GitHub's form-encoded `payload=` body). No login or CSRF token is required; the secret is the credential. A delivery is accepted only if it carries the hook's secret in the preset's form: GitHub `X-Hub-Signature-256: sha256=<HMAC-SHA256 of the raw body>`; Bitbucket Cloud `X-Hub-Signature: sha256=<HMAC-SHA256 of the raw body>`; GitLab `X-Gitlab-Token: <secret>`; Generic `X-Jenkins-Signature: sha256=<HMAC-SHA256 of the raw body>`. The check is made against the raw body exactly as received.
- **FR-008**: The event type shall come from `X-GitHub-Event`, `X-Gitlab-Event` or `X-Event-Key` according to the preset; for Generic hooks from the body's `event` field, defaulting to `trigger`.
- **FR-009**: Once a delivery is authenticated and stored, Jenkins shall answer `202 Accepted` with `{"delivery": "<delivery id>"}` and process it in the background.
- **FR-010**: Build parameters may also be supplied in the URL query string (`/webhook/<hook-id>/?ENV=prod-eu&DRY_RUN=false`) and take precedence over body-mapped values.
- **FR-011**: The delivery ID shall be the provider's own (`X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, `X-Request-UUID` for Bitbucket, `X-Jenkins-Delivery` for Generic); if absent, Jenkins generates one.
- **FR-012**: Answers: unknown hook `404`; missing or invalid secret `403` (recorded as `rejected`, regardless of whether the hook is enabled); valid secret on a disabled hook `202` (recorded as `disabled`); body over 5 MB `413`; backlog full `503` with a retry hint; non-POST methods `405`.

**Filtering and mapping**

- **FR-013**: Subscribed events are a multi-select per preset (for example GitHub `push`, `pull_request`, `release`, `workflow_dispatch`; GitLab `Push Hook`, `Merge Request Hook`, `Tag Push Hook`); Generic takes free text. A delivery whose event is not subscribed is `filtered` with the reason recorded.
- **FR-014**: An optional ref pattern (glob) is matched against the ref the preset extracts (GitHub and GitLab push: the pushed ref; GitLab merge request: the target branch; Bitbucket Cloud: the new reference name; Generic: the `ref` field). A non-matching delivery is `filtered`, and the reason names the actual ref and the pattern.
- **FR-015**: A parameter mapping is a list of *parameter name ← field path* rows. Presets ship defaults (`BRANCH`, `GIT_SHA`, `SENDER`). Paths support only the root, dotted names, array indexes and bracketed quoted names. Mapped values are truncated to 4 KB. A path that matches nothing is reported, not fatal.
- **FR-016**: The name `callback_url` is reserved for the result callback and may be mapped like any parameter; Generic hooks map the body's `callback_url` field by default.

**Duplicates**

- **FR-017**: A delivery whose ID was already accepted by the same hook (any earlier outcome except `rejected`) shall be recorded as `duplicate` and start nothing. The check is atomic with acceptance, so concurrent duplicates cannot both proceed, and it remembers IDs for at least 7 days even beyond the displayed history size (D9). Redeliveries are exempt.

**Starting builds and identity**

- **FR-018**: Receiving a delivery requires no identity. Everything after acceptance shall run as the hook's owner: the hook's job and every also-start job are resolved as the owner, and each build is started only if the owner holds permission to build that job at that moment. The build itself runs with the owner's identity so that credentials and source-control access behave as when the owner presses **Build Now**.
- **FR-019**: If the owner cannot be resolved or lacks permission, no build starts for the affected job; the failure is recorded per job with a reason. Builds shall never fall back to an anonymous or system identity (D1).
- **FR-020**: A user adding or keeping an also-start entry when saving a hook shall themselves hold permission to build that job; otherwise the save is refused (D1).
- **FR-021**: A build's cause shall read "Started by webhook *name* (delivery *id*) from *source IP*" everywhere builds list their causes, including the Pipeline graph view.
- **FR-022**: Deliveries of one hook shall be processed in the order received; processing shall not hold the build queue longer than starting a build normally does (D7).

**Result callback**

- **FR-023**: When every build started by a delivery has completed (including aborted, or cancelled while queued), exactly one `POST` shall be sent with JSON `{hook, delivery, builds:[{job, number, result, url}], result}`. The callback carries a signature in the Generic form so the receiver can verify it came from this hook (D11).
- **FR-030**: The callback destination is the delivery-supplied one (the `callback_url` mapping or query parameter) when permitted by FR-032, otherwise the hook's configured URL.
- **FR-031**: Callbacks use the instance's outbound proxy settings, follow redirects, time out after the configured timeout (default 10 s), and are retried 3 times with back-off on 5xx or connection errors. Each redirect hop is subject to FR-032.
- **FR-032**: Callback URLs shall use http or https. A delivery-supplied URL is honoured only if its scheme, host and port equal those of the hook's configured callback URL or match an administrator-maintained list of allowed destinations; loopback, link-local and other non-routable addresses are refused unless explicitly allowed by an administrator (D11). The hook's own configured URL is subject to the same address restrictions at save time. A refused URL is recorded on the delivery.
- **FR-033**: The callback's outcome (status code, latency, first 4 KB of the response body) is stored on the delivery and shown in the Deliveries tab.

**Deliveries tab, history and redelivery**

- **FR-024**: Stored and displayed requests are "as received" except that values of authentication-bearing headers (the secret and signature headers, `Authorization`, `Cookie`, `Proxy-Authorization`) are never stored or shown; the header name is shown with a "redacted" marker (D4). Every other header, the query string and the body are shown exactly as received.
- **FR-025**: The Deliveries tab lists, per hook, the most recent deliveries up to the history size (default 500): time, source IP, event, delivery ID, outcome (`triggered`, `filtered`, `duplicate`, `disabled`, `rejected`, plus `error` with a reason), builds started with links, and callback outcome. Expanding a delivery shows the received request beside the mapped parameters.
- **FR-026**: History persists across restarts.
- **FR-027**: `rejected` deliveries are recorded with metadata only (time, source, event, reason), never their body, and are capped separately so they cannot displace accepted deliveries (D4).
- **FR-028**: **Redeliver** runs a stored accepted delivery again through filtering, mapping and starting as a new delivery with ID `<original>-r<n>` that references the original, using the hook's current configuration. It requires permission to build the hook's job and every also-start job; read access alone is not enough (D2). Rejected deliveries cannot be redelivered (D3). It is available in the UI, CLI and API with the same checks.
- **FR-029**: Viewing hook pages (without secret), the history of changes, the Deliveries tab, expanded deliveries and the deliveries API requires read access to the job; creating, editing, enabling/disabling, deleting, regenerating the secret and taking ownership require configure access; instance-wide settings require administer access. All state-changing actions are protected against cross-site request forgery.

**CLI, API, configuration, rollout**

- **FR-034**: CLI commands: `list-webhooks <job>`, `create-webhook <job> --preset … --name …` (prints the secret once), `delete-webhook <job> <hook-id>`, `redeliver-webhook <job> <delivery-id>`. REST: the hook list (never including secrets) and the per-hook deliveries with the same detail and redactions as FR-024/FR-025.
- **FR-035**: Hooks are part of the job configuration, so configuration export/import and configuration-as-code round-trip them. The secret is stored protected. Import rejects a hook ID already in use by another job (D10).
- **FR-036**: Each hook records `created`, `edited` (naming the fields changed, never their secret values), `secret regenerated` and `ownership taken` entries with who and when, visible with read access.
- **FR-037**: The administrator settings page (Manage Jenkins → System → Webhooks) controls the number of background workers (default 4), history size per hook (default 500) and callback timeout (default 10 s), and the allowed callback destinations (FR-032).
- **FR-038**: The feature ships enabled; a startup switch hides it entirely without deleting configuration.
- **FR-039**: Jobs that use "Trigger builds remotely" show **Convert to webhook**, available to users with configure access, which creates a Generic hook using the old token as its secret and the converting user as owner. The old option keeps working. Documentation and in-product help for the old option point to Webhooks (D13).
- **FR-040**: The system shall expose counts and timings for: deliveries per minute by outcome, acceptance latency, backlog depth, delivery-to-build-start time, and callback success rate.

### Key Entities

- **Hook**: Per-job configuration: name, ID, preset, secret, events, ref pattern, mapping, also-start list, callback URL, enabled flag, owner, creator, change history.
- **Delivery**: One received request and its processing: ID, hook, receive time, source address, redacted headers, query string, body, event, outcome with reason, mapped parameters, per-job build results, callback outcome, and a link to the delivery it redelivers.
- **Build cause**: The webhook, delivery and source shown on builds.
- **Callback destination allow-list**: Administrator-maintained destinations for sender-supplied callback URLs.
- **Instance webhook settings**: Worker count, history size, callback timeout.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A job owner can create a hook and have the first real provider event start a build in under 5 minutes, copying only one URL and one secret.
- **SC-002**: 100% of deliveries without a valid secret start no builds; 0 secrets or signature values appear in any page, API response, history or log.
- **SC-003**: A user with only read access can never cause a build to start through a webhook (by redelivery or editing), and no hook-started build ever runs with more permission than its owner holds on that job.
- **SC-004**: At 50 deliveries per second, 99% of senders receive their acceptance in under 200 ms.
- **SC-005**: A developer can answer "did the webhook arrive, and why did it (not) build?" from the job's page alone, in under 2 minutes and without administrator help.
- **SC-006**: Re-sent deliveries with the same ID result in builds from exactly one of them in 100% of tests, including concurrent sends and sends after a restart.
- **SC-007**: The median time from a push arriving to its build starting is under 5 seconds for design partners.
- **SC-008**: 100% of builds started by a delivery are reported in exactly one callback to a permitted destination.
- **SC-009**: Support tickets tagged for webhook triggering fall by 50% six months after the long-term-support release; 40% of jobs using the legacy remote-trigger token are converted within a year.
- **SC-010**: History survives a restart with no loss of accepted deliveries, and no accepted delivery is lost or processed twice across a restart.

## Assumptions & Decisions

The PRD is approved, but several of its requirements conflict with its own goals, were ambiguous, or were open questions. With nobody available to answer, these decisions were made and should be reviewed in planning.

- **D1 (G3, hook owner identity).** The PRD lets any job owner edit a hook that runs as another person. That would let a teammate start, with the owner's rights, builds they cannot start themselves. Decision: (a) permission is re-checked for the owner on every build at delivery time, failing closed (FR-018/019); (b) anyone adding or keeping an also-start entry must themselves be able to build that job (FR-020); (c) all edits are attributed (FR-036). *Residual risk, flagged for planning*: a configure-only teammate can change what the job itself does when the owner's identity runs it. This exists today for job-scoped credentials but is wider for the owner's personal permissions, and the plan should decide whether further limits are needed.
- **D2 (G3, Redeliver).** The PRD lets everyone who can see the Deliveries tab redeliver, which would let read-only users start builds as the owner. Decision: redelivery requires build permission on every job that would start (FR-028). The viewer role keeps seeing and comparing deliveries.
- **D3.** Rejected deliveries never passed authentication, so redelivery (which skips the secret check) is not offered for them.
- **D4 (secrets in history).** The PRD shows headers "exactly as received" to every reader, but the GitLab secret header contains the secret itself, and a visible signature plus body would let readers forge deliveries. Decision: authentication-bearing headers are never stored or shown (FR-024). Rejected attempts keep metadata only and are capped separately (FR-027). Bodies of accepted deliveries are visible to readers of the job; this is accepted because developers need them, and administrators should treat webhook payloads as readable by job readers.
- **D5.** A disabled hook still checks the secret before answering, so anonymous callers cannot generate history on it.
- **D6.** When the backlog is full, Jenkins refuses with a retryable error instead of silently dropping; accepted deliveries survive restart.
- **D7.** Deliveries of one hook are processed in receive order (the PRD's per-worker ordering could let a later push overtake an earlier one). Different hooks run in parallel.
- **D8.** The PRD sets no limit on also-start; 25 per hook is assumed, and duplicates collapse.
- **D9.** The PRD ties duplicate detection to the 500-entry display history; a busy hook would forget IDs quickly. Decision: remember delivery IDs for at least 7 days regardless of display size. A duplicate of a `filtered` or `error` delivery is also a duplicate; users use Redeliver.
- **D10.** Copying a job generates new hook IDs and secrets; import of a configuration whose hook ID belongs to another job is refused, to prevent two jobs sharing a URL and secret.
- **D11 (callbacks).** The PRD lets the sender choose any callback URL and stores the response body for readers, which would let a secret-holder probe internal networks and expose responses. Decision: sender-supplied URLs must be on the hook's configured callback origin or an administrator allow-list, non-routable addresses are refused by default, redirects are re-checked, and the callback is signed so receivers can verify it. Orbis-style portals set their portal as the hook's callback origin.
- **D12 (PRD open questions).** Example command on Generic hook pages: yes. "Send sample delivery" button, Bitbucket Data Center preset (documented as Generic for now) and NDJSON history export: out of scope for this release.
- **D13.** Conversion reuses the old token as the secret per the PRD; because that token has historically appeared in URLs and logs, the conversion screen recommends regenerating it. The converter becomes the owner and must have configure access.
- **D14 (scope).** Out of scope, as in the PRD: replacing SCM polling or Multibranch/Organization Folder event handling, forge-specific commit-status reporting, notifications for builds not started by a hook, removal of the legacy remote-trigger option (it stays through at least the 2028 LTS), folder-level hooks, per-hook rate limits.
- Other assumptions: the Pipeline graph view change (FR-021) is delivered by the Pipeline UX team as a small, separate change; the history size, worker count and callback timeout are the only administrator tunables; "full name" means the job's slash-separated path from the root.
