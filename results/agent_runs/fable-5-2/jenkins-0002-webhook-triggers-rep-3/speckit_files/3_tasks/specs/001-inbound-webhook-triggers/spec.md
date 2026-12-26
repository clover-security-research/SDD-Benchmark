# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: `001-inbound-webhook-triggers`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Inbound Webhook Triggers (v1.3, approved for build). Give every job a first-class webhook URL that GitHub, GitLab, Bitbucket Cloud or any internal tool can call, with a per-hook secret, event filtering, payload-to-parameter mapping, a visible delivery history, redelivery, and a result sent back to the caller, so teams stop wiring the deprecated 'Trigger builds remotely' token and several provider plugins into their pipelines."

## User Scenarios & Testing *(mandatory)*

Personas used below:

- **Administrator** — holds Overall/Administer; sets instance-wide webhook settings.
- **Job owner** — holds Item/Configure on a job; creates and edits the job's hooks. Usually several people per team.
- **Developer** — holds Item/Read (often also Item/Build) on a job; on many controllers this is every authenticated user.
- **Sender** — GitHub, GitLab, Bitbucket Cloud or an internal tool that calls the hook URL.
- **Hook owner** — the single user whose build permission a hook relies on (initially the user who created it).

### User Story 1 - Connect a provider to a job with one URL and one secret (Priority: P1)

A job owner opens **Webhooks → Add webhook** on a job, picks a provider preset (GitHub, GitLab, Bitbucket Cloud or Generic), ticks the events to react to, and copies the hook URL and the secret (shown once) into the provider's settings. From then on, a delivery that proves knowledge of the secret and matches the hook's events starts a build of the job; anything else does not.

**Why this priority**: This is the core of the feature (goals G1 and G2). Without it nothing else has value.

**Independent Test**: Create a hook on a job, send a correctly signed delivery for a selected event and confirm one build starts; send the same request with a wrong signature and confirm no build starts.

**Acceptance Scenarios**:

1. **Given** a job with a GitHub hook reacting to `push`, **When** a `push` delivery arrives with a valid signature for the hook's secret, **Then** the sender receives an "accepted" answer containing the delivery ID and a build of the job starts shortly after, showing "Started by webhook *name* (delivery *id*) from *source IP*".
2. **Given** the same hook, **When** a delivery arrives with a missing or wrong signature, **Then** the sender receives a "forbidden" answer, no build starts, and the attempt is recorded as `rejected`.
3. **Given** a hook ID that does not exist, **When** any request is sent to it, **Then** the sender receives "not found" and nothing is recorded.
4. **Given** a newly created hook, **When** the job owner leaves the creation page and returns, **Then** the secret is no longer displayed anywhere and can only be replaced with **Regenerate secret**.
5. **Given** a GitLab hook, **When** the job owner pastes their own secret instead of using the generated one, **Then** it is accepted only if it meets the minimum strength rule, and deliveries carrying that token are accepted.
6. **Given** a disabled hook, **When** a delivery with a valid secret arrives, **Then** the sender receives "accepted", no build starts, and the delivery is recorded as `disabled`.

---

### User Story 2 - A hook never extends anyone's reach (Priority: P1)

A hook starts builds on the authority of its owner. Nobody — a teammate editing the hook, a developer browsing the delivery history, a sender, or someone uploading job configuration — can use a hook to start a build, or choose the parameters of a build, on a job they could not start themselves with **Build Now** (goal G3).

**Why this priority**: Hooks start builds without an interactive login, so any gap here is a way around the controller's permission model. It must hold from the first release.

**Independent Test**: With three users (hook owner with Build on jobs A and X; teammate with Configure and Build on A only; reader with Read on A only), confirm the teammate cannot make the hook start X, the reader cannot start anything, and no one can make a hook owned by somebody else.

**Acceptance Scenarios**:

1. **Given** a hook on job A owned by a user who can build job X, **When** a teammate who can configure A but cannot build X tries to add X to **also start**, or to edit, re-enable, take ownership of or regenerate the secret of a hook that already lists X, **Then** the change is refused with an explanation, and they can still disable or delete the hook.
2. **Given** a hook whose owner has lost permission to build one of its jobs (or whose account no longer exists or is disabled), **When** a valid delivery arrives, **Then** that job is not started, the delivery records why, and the hook page shows a warning inviting an eligible job owner to **Take ownership**.
3. **Given** a job configuration submitted by any route (configuration form, configuration file upload, command line, job creation or copy) containing a hook that names another user as owner, **When** it is saved, **Then** the hook's owner is the submitting user (or the previously stored owner if that hook already existed unchanged in that respect) — never a user chosen by the submitter.
4. **Given** a user with only Item/Read on a job, **When** they try to redeliver a delivery by any route, **Then** it is refused.
5. **Given** a job is copied, **When** the copy is created, **Then** its hooks have new hook IDs and new secrets and are owned by the user who made the copy.
6. **Given** a controller where administrators have configured which identity builds run under, **When** a hook starts a build, **Then** that policy applies exactly as if the hook owner had pressed **Build Now**; the hook does not override it.

---

### User Story 3 - Build exactly what was pushed (Priority: P2)

A job owner maps fields of the delivery body to build parameters (for example `$.ref` → `BRANCH`, `$.head_commit.id` → `GIT_SHA`), optionally limits the hook to refs matching a pattern, and may allow named parameters to be supplied on the hook URL so one sender configuration can serve several environments (`…/webhook/<id>/?ENV=prod-eu`).

**Why this priority**: Most real pipelines need to know what was pushed; without mapping the hook can only say "something happened".

**Independent Test**: Configure mappings and a ref pattern, send deliveries for matching and non-matching refs, and check the started build's parameters and the recorded `filtered` reason.

**Acceptance Scenarios**:

1. **Given** a hook mapping `$.ref` → `BRANCH` and `$.head_commit.id` → `GIT_SHA`, **When** a valid delivery arrives, **Then** the build starts with those two parameters set from the body.
2. **Given** a hook with ref pattern `refs/heads/main`, **When** a delivery for `refs/heads/feature/x` arrives, **Then** no build starts and the delivery is recorded as `filtered` with a reason naming the ref and the pattern.
3. **Given** a hook that allows the URL parameter `ENV`, **When** a valid delivery arrives at `…/?ENV=prod-eu`, **Then** the build receives `ENV=prod-eu`, taking precedence over any value mapped from the body.
4. **Given** the same hook, **When** a valid delivery arrives with a URL parameter that the hook does not allow, **Then** that parameter is ignored and the delivery record says so.
5. **Given** a mapping whose path is absent from the body, **When** a valid delivery arrives, **Then** the parameter is left unset (the job's default applies) and the build still starts.
6. **Given** a mapped value longer than 4 KB, **When** the build starts, **Then** the parameter holds the first 4 KB and the delivery record notes the truncation.

---

### User Story 4 - Developers see why a push did or did not build (Priority: P2)

A developer opens the job's **Deliveries** tab and sees every recent delivery with its time, source address, event, delivery ID, outcome and reason, the builds it started and the callback outcome. Expanding a delivery shows the request headers, query string and body next to the parameters derived from it, so it can be compared with the provider's own delivery log — without asking an administrator (goal G4).

**Why this priority**: "The provider says it delivered, Jenkins did nothing" is the main support burden this feature exists to remove.

**Independent Test**: Send triggered, filtered, duplicate, disabled and rejected deliveries; as a user with only Item/Read confirm each appears with the right outcome and reason, and that no secret or reusable credential is visible.

**Acceptance Scenarios**:

1. **Given** deliveries with each outcome, **When** a developer opens the Deliveries tab, **Then** each row shows time, source address, event, delivery ID, outcome with a human-readable reason, links to started builds and the callback outcome.
2. **Given** a delivery, **When** a developer expands it, **Then** they see headers, query string, body and mapped parameters, with the values of credential-bearing headers (the secret token, signatures, authorization and cookie headers) replaced by a marker such as "redacted — signature valid".
3. **Given** a delivery whose body or headers contain markup or script, **When** it is displayed, **Then** it is shown as inert text.
4. **Given** a delivery that started a job the viewer has no permission to read, **When** the viewer looks at the delivery or the hook page, **Then** that job's name and build link are not revealed.
5. **Given** a controller restart, **When** the developer reopens the tab, **Then** the same history is there.

---

### User Story 5 - Provider retries never start the same builds twice (Priority: P2)

A provider retries a delivery it believes failed, or sends the same delivery twice. The builds run once (goal G6).

**Why this priority**: Double-running a release or deployment pipeline is costly and hard to undo.

**Independent Test**: Send the same authenticated delivery ID twice — sequentially and simultaneously — and confirm exactly one set of builds starts and the other copy is recorded as `duplicate`.

**Acceptance Scenarios**:

1. **Given** a delivery already processed for a hook, **When** an authenticated delivery with the same delivery ID arrives, **Then** it is recorded as `duplicate` and starts nothing.
2. **Given** two authenticated copies of the same delivery arriving at the same moment, **When** both are processed, **Then** exactly one starts builds.
3. **Given** a `rejected` attempt that used some delivery ID, **When** a genuine delivery with that ID arrives later, **Then** the genuine delivery is processed normally.
4. **Given** a sender that supplies no delivery ID, **When** deliveries arrive, **Then** each gets a generated ID and is treated as distinct.

---

### User Story 6 - One delivery starts several pipelines; a team shares its hooks (Priority: P3)

A job owner lists other jobs under **also start**; one delivery then starts the hook's own job and each listed job with the same mapped parameters. Teammates who are job owners keep adjusting events, patterns, mappings and the list while the original creator is away, and builds keep starting.

**Why this priority**: Important for monorepo teams and for team continuity, but builds on stories 1–3.

**Independent Test**: Configure a hook with three also-start jobs, send one delivery, confirm four builds with matching parameters; have a second job owner (with Build on all four) edit the filter and confirm the owner is unchanged and builds still start.

**Acceptance Scenarios**:

1. **Given** a hook on `monorepo-dispatch` that also starts `svc-billing`, `svc-ledger` and `svc-reports`, **When** a valid matching delivery arrives, **Then** all four jobs start, each receiving only the mapped parameters it defines.
2. **Given** an also-start entry that no longer exists, is disabled, or that the hook owner may not build, **When** a delivery arrives, **Then** the other jobs still start and the delivery records the reason for the one that did not.
3. **Given** a hook created by a user who is now on leave, **When** a teammate with Item/Configure on the job and Item/Build on all its also-start jobs edits the hook, **Then** the edit is saved, the owner is unchanged, the edit is attributed to the teammate in the hook's change log, and deliveries keep starting builds.
4. **Given** a hook, **When** an eligible job owner clicks **Take ownership**, **Then** they become the owner and the change is logged.

---

### User Story 7 - Redeliver instead of pushing an empty commit (Priority: P3)

After fixing the pipeline, a developer who is allowed to build the job clicks **Redeliver** on an earlier delivery. The stored delivery runs through filtering, mapping and build start again under the hook's current configuration, as a new delivery that references the original.

**Why this priority**: A convenience that shortens the fix-and-retry loop; not needed for hooks to work.

**Independent Test**: Redeliver a previously authenticated delivery as a user with Item/Build and confirm a new linked delivery and build; attempt it as a Read-only user and on a `rejected` delivery and confirm refusal.

**Acceptance Scenarios**:

1. **Given** an authenticated delivery in the history and a user with Item/Build on the hook's job, **When** they click **Redeliver**, **Then** a new delivery with ID `<original>-r<n>` is recorded, referencing the original and naming who redelivered, and builds start according to the hook's current configuration.
2. **Given** a `rejected` delivery, **When** anyone views it, **Then** no redeliver action is offered and a direct request to redeliver it is refused.
3. **Given** a hook with also-start jobs, **When** a user redelivers who cannot build one of them, **Then** that job is skipped with a recorded reason and the rest start.
4. **Given** a delivery received before the hook's secret was last regenerated, **When** a user tries to redeliver it, **Then** it is refused with an explanation.

---

### User Story 8 - The caller learns the result (Priority: P3)

An internal portal posts a request and wants the outcome. When every build started by the delivery has finished, Jenkins posts one result summary to the delivery's callback address — the hook's configured address, or a per-request address supplied by the delivery within the destination the hook allows (goal G5).

**Why this priority**: Valuable for portal-style integrations; independent of the rest once builds start.

**Independent Test**: Configure a callback, send a delivery with a per-request callback address under the allowed destination, let the builds finish and confirm exactly one result is posted and its outcome is shown on the delivery; repeat with an address outside the allowed destination and confirm it is not called.

**Acceptance Scenarios**:

1. **Given** a hook with callback address `https://deploy.example.internal/api/requests/`, **When** a delivery supplies `callback_url` `https://deploy.example.internal/api/requests/8812/result` and its builds finish, **Then** one result summary listing each build (job, number, result, link) and an overall result is posted to that address.
2. **Given** the same hook, **When** a delivery supplies a `callback_url` on a different host, or the hook has no configured callback address, **Then** the supplied address is not called, the hook's configured address (if any) is used instead, and the delivery record notes the ignored address.
3. **Given** a callback destination that answers with a server error or cannot be reached, **When** the callback is sent, **Then** it is retried up to 3 times with increasing delay, and the final outcome (status, latency, first 4 KB of the answer shown as inert text) is recorded on the delivery.
4. **Given** a callback destination that redirects to a different host, **When** the callback is sent, **Then** the redirect is not followed and the outcome records it.
5. **Given** a delivery that started no builds, **When** processing ends, **Then** no callback is sent.

---

### User Story 9 - Automation, administration and migration (Priority: P4)

Job owners manage hooks from the command line and the remote API; hooks travel with the job's configuration. Administrators tune instance-wide settings. Jobs still using "Trigger builds remotely" offer **Convert to webhook**.

**Why this priority**: Rounds out the feature for larger installations; the UI path already delivers the value.

**Independent Test**: Create, list and delete a hook from the command line; read hooks and deliveries from the API as a Read-only user and check no secret appears; convert a job with a legacy token and confirm a working Generic hook with a new secret while the legacy trigger still works.

**Acceptance Scenarios**:

1. **Given** a user with Item/Configure, **When** they run the create command with a preset and name, **Then** the hook is created with them as owner and the secret is printed once.
2. **Given** a user with Item/Read, **When** they list hooks or deliveries through the command line or API, **Then** they receive the same information as the UI shows them, with no secrets and the same redactions.
3. **Given** a job's configuration exported and re-imported unchanged by the same controller, **When** it is loaded, **Then** its hooks, secrets and owners are preserved.
4. **Given** an administrator, **When** they change the number of processing workers, history size per hook, callback timeout or allowed callback destinations, **Then** the new values apply without a restart, and non-administrators cannot see or change them.
5. **Given** a job using "Trigger builds remotely", **When** a job owner clicks **Convert to webhook**, **Then** a Generic hook owned by them is created with a newly generated secret shown once, and the legacy trigger continues to work unchanged.
6. **Given** the feature is switched off for the controller, **When** any delivery is sent or any webhook page is requested, **Then** the answer is "not found" and no webhook link or page is shown.

---

### Edge Cases

- **Oversized body**: a delivery body over 5 MB is refused with "too large" and is not stored.
- **Body is not valid JSON** (and not GitHub's form-encoded `payload=`): if authenticated, it is recorded as `failed` with the reason; nothing starts.
- **Backlog full**: when the processing backlog is full, new deliveries are answered "temporarily unavailable" so the provider retries, rather than being accepted and dropped.
- **Restart between acceptance and processing**: deliveries accepted but not yet processed are processed after restart; none is lost or run twice.
- **Flood of rejected requests**: unauthenticated traffic cannot grow storage without bound, cannot push authenticated deliveries out of the history, and cannot affect duplicate detection.
- **Replay outside the history window**: duplicate detection covers the hook's retained history only; a delivery ID older than that is treated as new (see Assumptions).
- **Hook limit**: adding a 21st hook to a job is refused with an explanation.
- **Job renamed or moved**: hooks keep their URL and history. **Job deleted**: its hooks stop answering and their history is removed.
- **Imported configuration reuses a hook ID** that exists on another job: the imported hook gets a new ID and secret.
- **Also-start job listed twice or equal to the hook's own job**: started once.
- **Job not buildable** (disabled, or does not accept the build): recorded per job; other jobs still start.
- **Builds merged by the queue**: if two deliveries result in the same queued build, both deliveries link to it.
- **Build cancelled before or while running**: counts as completed for the callback, with its cancelled/not-built result.
- **Sensitive parameters**: a value mapped to a password-type parameter is masked wherever the delivery is displayed.
- **Hook owner removed while builds are queued**: builds already started are unaffected; later deliveries follow User Story 2, scenario 2.
- **Secret regenerated while the provider still uses the old one**: deliveries are `rejected` until the provider is updated; the Deliveries tab makes the reason visible.

## Requirements *(mandatory)*

References in parentheses point to the PRD's requirement numbers.

### Functional Requirements

#### Hooks

- **FR-001**: Every job of any type MUST offer a **Webhooks** entry visible to users with Item/Read. A job MUST hold at most 20 hooks. (FR-1)
- **FR-002**: A hook MUST have: a name; a random, unguessable hook ID that is unique across the controller and forms part of its URL; a provider preset (GitHub, GitLab, Bitbucket Cloud, Generic); a secret; at least one event it reacts to; an optional ref pattern; a parameter mapping; a list of allowed URL parameters; an **also start** list; an optional callback address; an enabled switch; and an owner. (FR-2)
- **FR-003**: On creation the system MUST generate a strong random secret and show it exactly once with a copy control. **Regenerate secret** MUST replace it and invalidate the old one immediately. For GitLab hooks the job owner MAY supply their own secret of at least 20 characters. (FR-5)
- **FR-004**: The secret MUST never be shown again after creation or regeneration, and MUST NOT appear in hook pages, lists, the remote API, command-line listings, logs, delivery records, causes or callbacks. It MUST be stored protected at rest like other controller secrets.
- **FR-005**: The hook page MUST show the owner prominently, and a change log of `created`, `edited` (names of changed fields only), `secret regenerated` and `ownership taken` entries with who and when, visible to Item/Read. (FR-4, §9)
- **FR-006**: The hook page for a Generic hook MUST show a ready-made example request with a placeholder in place of the secret.

#### Authority and permissions

- **FR-007**: A hook MUST start a build of a job only if, at the time the delivery is processed, the hook's owner is an existing, active user who holds permission to build that job. Otherwise the job MUST NOT be started and the delivery MUST record the reason. (FR-4, G3)
- **FR-008**: The owner of a hook MUST be set only by the system: to the creating user on creation, and to the acting user on **Take ownership**. No route for supplying job configuration (form, configuration upload, command line, job creation, copy, configuration-as-code tooling) may set the owner, creator, editor or timestamp fields to values chosen by the submitter; a hook that arrives with an owner different from the one stored for that hook ID MUST become owned by the submitting user.
- **FR-009**: Viewing hooks (without secrets), the change log and the delivery history MUST require Item/Read on the job. Creating, editing, enabling, deleting, taking ownership and regenerating the secret MUST require Item/Configure on the job. (§8)
- **FR-010**: In addition to FR-009, any change that leaves a hook able to start builds (create, edit of any field, enable, take ownership, regenerate secret) MUST require the acting user to hold permission to build every job in the hook's resulting **also start** list. Disabling or deleting a hook MUST require only Item/Configure. (G3)
- **FR-011**: Editing a hook MUST NOT change its owner. (FR-4, story 4)
- **FR-012**: Builds started by a hook MUST be attributed to the hook's owner and MUST be subject to the controller's configured build-identity and access-control policy exactly as a build the owner starts with **Build Now**. The feature MUST NOT override that policy, and nothing in a delivery or in stored build data that a user can supply may select the identity a build runs under.
- **FR-013**: Copying a job MUST give the copy's hooks new IDs and new secrets and make the copying user their owner. A hook ID MUST never be active on two jobs.
- **FR-014**: Names and links of jobs a viewer is not permitted to read MUST NOT be disclosed through hook pages, delivery records, the API or the command line.
- **FR-015**: All state-changing webhook management actions (including redeliver) MUST be subject to the controller's normal request-forgery protection; only the delivery-receiving address is exempt from it.

#### Receiving deliveries

- **FR-016**: Each hook MUST accept deliveries at `<controller>/webhook/<hook-id>/` by POST with a JSON body, or GitHub's form-encoded `payload=` body, without requiring a Jenkins login. (FR-6)
- **FR-017**: A delivery MUST be accepted only if it proves knowledge of the hook's secret in the preset's form, verified against the exact body bytes received and compared in a way that does not reveal partial matches through timing: (FR-6, G2)
  - GitHub: `X-Hub-Signature-256: sha256=<HMAC-SHA256 of body>`
  - Bitbucket Cloud: `X-Hub-Signature: sha256=<HMAC-SHA256 of body>`
  - GitLab: `X-Gitlab-Token: <secret>`
  - Generic: `X-Jenkins-Signature: sha256=<HMAC-SHA256 of body>`
- **FR-018**: The system MUST answer: "not found" for an unknown hook ID; "forbidden" for a missing or non-matching secret (recorded as `rejected`); "too large" for a body over 5 MB; "temporarily unavailable" when the processing backlog is full; otherwise "accepted" with `{"delivery": "<delivery id>"}`. The secret MUST be checked before the enabled switch, so a disabled hook answers "accepted" and records `disabled` only for authenticated deliveries. (FR-8, FR-11)
- **FR-019**: The "accepted" answer MUST be given as soon as the delivery is authenticated and durably recorded; filtering, mapping and build start MUST happen afterwards without delaying the answer or the receipt of other deliveries. (FR-8)
- **FR-020**: The event type MUST come from `X-GitHub-Event`, `X-Gitlab-Event` or `X-Event-Key` according to the preset, and for Generic hooks from the body's `event` field, defaulting to `trigger`. (FR-7)
- **FR-021**: The delivery ID MUST be the provider's (`X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, `X-Request-UUID`, `X-Jenkins-Delivery`), or system-generated if none is sent. (FR-10)
- **FR-022**: The source address of a delivery is recorded for information only and MUST NOT be used for any authorization decision.

#### Filtering and parameters

- **FR-023**: Events MUST be chosen from the preset's list (GitHub: `push`, `pull_request`, `release`, `workflow_dispatch` and others; GitLab: `Push Hook`, `Merge Request Hook`, `Tag Push Hook` and others; Bitbucket Cloud: its event keys) or entered as free text for Generic. A delivery whose event is not selected MUST be recorded as `filtered` with the reason. (FR-12)
- **FR-024**: The optional ref pattern MUST be a glob matched against the ref the preset extracts (GitHub and Generic: `$.ref`; GitLab: `$.ref`, or `$.object_attributes.target_branch` for merge requests; Bitbucket Cloud: `$.push.changes[0].new.name`). A non-matching or absent ref MUST be recorded as `filtered`, naming the ref and the pattern. (FR-13)
- **FR-025**: The parameter mapping MUST be rows of *parameter name ← path*, where paths support the root, named fields (`.name`, `['name']`) and list positions (`[n]`). Each preset MUST come with default rows for `BRANCH`, `GIT_SHA` and `SENDER`. A mapped value MUST be truncated to 4 KB. (FR-14)
- **FR-026**: A hook MUST accept build parameters from the URL query string only for parameter names the hook explicitly allows (none by default). Allowed URL values take precedence over body-mapped values; other URL parameters MUST be ignored and noted on the delivery. (FR-9 — see Assumptions)
- **FR-027**: Each started job MUST receive only the parameters it defines; others are dropped. (FR-3)
- **FR-028**: `callback_url` MUST be a reserved mapping target that supplies the per-delivery callback address rather than a build parameter; Generic hooks map it from `$.callback_url` by default. (FR-15)

#### Starting builds and duplicates

- **FR-029**: A delivery that passes filtering MUST start the hook's own job and each **also start** job (identified by full name), subject to FR-007, each at most once. Failure to start one job MUST NOT prevent the others. (FR-3)
- **FR-030**: Each started build MUST show a cause naming the hook, the delivery ID and the source address, and for redeliveries the user who redelivered. (§7.1)
- **FR-031**: An authenticated delivery whose delivery ID matches an earlier authenticated delivery in the hook's retained history MUST be recorded as `duplicate` and start nothing. This MUST hold when the copies arrive concurrently. `rejected` attempts MUST NOT count as earlier deliveries. (FR-16, G6)
- **FR-032**: Every authenticated delivery MUST end with exactly one outcome: `triggered` (at least one build started), `filtered`, `duplicate`, `disabled`, or `failed` (passed filtering but no build could be started, or the body could not be read), each with a human-readable reason and per-job detail.

#### Result callback

- **FR-033**: When every build started by a delivery has completed, the system MUST send exactly one POST to the delivery's callback address with a JSON summary: hook, delivery, each build (job, number, result, link) and an overall result equal to the worst build result. No callback is sent when no build started. (FR-17)
- **FR-034**: The callback address MUST be the per-delivery one (from the `callback_url` mapping or an allowed `callback_url` URL parameter) only if the hook has a configured callback address and the per-delivery address has the same scheme, host and port and lies under the configured address's path; otherwise the hook's configured address is used, if any, and the ignored address is noted on the delivery. (FR-18 — see Assumptions)
- **FR-035**: Callback addresses MUST be `http` or `https`. Callbacks MUST use the controller's outbound proxy settings, time out after the configured period (default 10 s), be retried up to 3 times with increasing delay on server errors or connection failures, follow redirects only within the same scheme, host and port, and respect the administrator's allowed-destinations setting when one is configured. (FR-19)
- **FR-036**: The callback MUST carry a signature of its body made with the hook's secret, so the receiver can verify it came from the hook, and MUST NOT contain the secret, request headers or parameter values.
- **FR-037**: The callback's outcome — address, status, latency and the first 4 KB of the answer — MUST be stored on the delivery and shown in the Deliveries tab as inert text. (FR-20)

#### Delivery history

- **FR-038**: The system MUST keep, per hook, the most recent authenticated deliveries up to the configured history size (default 500), surviving restart, with: ID, time, source address, headers, query string, body, event, outcome and reason, mapped parameters, started builds, callback outcome and, for redeliveries, the original delivery and the redelivering user. (FR-21, §6)
- **FR-039**: Before a delivery is stored, the values of headers that carry credentials or reusable proof — the preset's secret-token and signature headers, authorization, proxy-authorization and cookie headers — MUST be replaced by a redaction marker. Everything else is kept as received. (FR-22 — see Assumptions)
- **FR-040**: `rejected` attempts MUST be recorded with metadata only (time, source address, claimed event and delivery ID, reason) — no body or headers — in a separately bounded list of the most recent 100 per hook that does not displace authenticated deliveries.
- **FR-041**: The job's **Deliveries** tab MUST list each hook's history with time, source address, event, delivery ID, outcome and reason, links to started builds and callback outcome; expanding a row MUST show the stored headers, query string and body beside the mapped parameters. All sender-supplied content MUST be rendered as inert text, and values of password-type parameters masked. (FR-21, FR-22, G4)
- **FR-042**: When a job is deleted its hooks' delivery history MUST be removed; when it is renamed or moved the history MUST follow it.

#### Redeliver

- **FR-043**: **Redeliver** MUST be offered on authenticated deliveries only, to users with permission to build the hook's job, and MUST be refused for anyone else by every route. (FR-23 — see Assumptions)
- **FR-044**: A redelivery MUST reprocess the stored delivery unmodified through filtering, mapping and build start under the hook's current configuration, as a new delivery with ID `<original>-r<n>` that references the original and records the redelivering user. It skips the secret check and the duplicate check. (FR-23, §7.3)
- **FR-045**: A redelivery MUST start a job only if both the hook's owner (FR-007) and the redelivering user hold permission to build it; skipped jobs are recorded with the reason.
- **FR-046**: A delivery received before the hook's most recent secret regeneration MUST NOT be redeliverable. Redelivering on a disabled hook MUST record `disabled` and start nothing.

#### Command line, remote API and configuration

- **FR-047**: The command line MUST offer listing a job's hooks, creating a hook (preset and name; prints the secret once), deleting a hook and redelivering a delivery, each enforcing the same permissions as the UI. (§5.7)
- **FR-048**: The remote API MUST list a job's hooks without secrets and a hook's deliveries with the same detail, redactions and permission checks as the Deliveries tab. (§5.7)
- **FR-049**: Hooks MUST be part of the job's configuration so that existing export, import and configuration-as-code routes round-trip them, subject to FR-008 and FR-013. Secrets in exported configuration MUST remain protected. (§5.7, §8)

#### Administration, rollout and migration

- **FR-050**: Administrators (Overall/Administer only) MUST be able to set: number of processing workers (default 4), history size per hook (default 500), callback timeout (default 10 s) and an optional list of allowed callback destinations (default: unrestricted). (§10)
- **FR-051**: A controller-level switch MUST turn the feature off entirely: the receiving address answers "not found" for everything, nothing is processed or called back, and all webhook UI, API and commands are unavailable. (§10)
- **FR-052**: Jobs using "Trigger builds remotely" MUST show job owners a **Convert to webhook** action that creates a Generic hook owned by the converting user with a newly generated secret. The legacy trigger MUST keep working unchanged. (§10 — see Assumptions)
- **FR-053**: The job configuration help for "Trigger builds remotely" MUST point to Webhooks. (§10)
- **FR-054**: Administrators MUST be able to observe: deliveries per minute by outcome, time to answer, processing backlog depth, time from delivery to build start, and callback success rate. (§9)

### Key Entities

- **Hook**: a job's inbound trigger. Name, unique random ID, preset, secret (never readable), owner, events, ref pattern, parameter mappings, allowed URL parameters, also-start list, callback address, enabled flag, and system-maintained created/edited attribution. Belongs to exactly one job; a job has 0–20.
- **Hook change-log entry**: what happened to a hook (`created`, `edited` with field names, `secret regenerated`, `ownership taken`), by whom and when.
- **Delivery**: one authenticated request received by a hook, or a redelivery of one. ID, hook, time, source address, redacted headers, query string, body, event, outcome and reason, mapped parameters, started builds (per job: build or reason not started), callback outcome, original delivery and redelivering user if a redelivery.
- **Rejected attempt**: metadata-only record of a request that failed the secret check.
- **Callback outcome**: address used, status, latency, first 4 KB of the answer, attempts.
- **Webhook settings**: instance-wide values — workers, history size, callback timeout, allowed callback destinations, feature switch.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A job owner can go from opening the job to a first build started by a real provider delivery in under 5 minutes, using one URL and one secret.
- **SC-002**: In testing, 100% of deliveries without valid proof of the hook's secret start no build.
- **SC-003**: In permission testing covering every management route (UI, command line, API, configuration import, job copy, redeliver), there is no case in which a user causes a build of a job they cannot start with **Build Now**, or chooses the parameters of such a build.
- **SC-004**: No secret, and no header value that would let a viewer forge or replay a delivery, is retrievable by a user through any page, API, command, log or stored delivery record.
- **SC-005**: A developer with only read access can determine why a given delivery did or did not start a build in under 2 minutes without administrator help.
- **SC-006**: Under 50 deliveries per second on one controller, 99% of deliveries are answered within 200 ms.
- **SC-007**: The same delivery sent 2–10 times, sequentially or concurrently, starts its builds exactly once in 100% of trials.
- **SC-008**: Median time from a delivery arriving to its build starting is under 5 seconds for design partners.
- **SC-009**: No accepted delivery is lost or run twice across a controller restart; delivery history is intact afterwards.
- **SC-010**: For deliveries with a reachable callback destination, the result is posted exactly once within 1 minute of the last build finishing in 99% of cases.
- **SC-011**: No callback is ever sent to a destination outside what the hook (and, where set, the administrator) allows, including via redirects.
- **SC-012**: Support tickets tagged `triggers/webhook` fall by 50% within six months of the LTS release, and 40% of jobs using "Trigger builds remotely" are converted within a year.

## Assumptions

### Decisions that depart from the PRD

Nobody was available to answer questions, so the following were decided here. Each one resolves a conflict between a PRD detail and the PRD's own goals G2/G3; the product manager and engineering lead should confirm them before planning.

- **Redeliver requires Item/Build, not Item/Read** (FR-043, FR-045; PRD FR-23). As written, any reader — every authenticated user on most partner controllers — could start builds on the owner's authority, contradicting G3. Developers who already hold Item/Build (the common case per PRD §3) keep the story-8 workflow.
- **`rejected` deliveries cannot be redelivered and are stored as metadata only** (FR-040, FR-043). PRD FR-23 skips the secret check "which already passed", but FR-11 also records deliveries where it failed; redelivering those would run unauthenticated content. Storing their bodies would also let anyone who knows a hook URL fill disk and the 500-entry history, and their IDs must not suppress genuine deliveries as "duplicates" (FR-031).
- **Deliveries are not shown strictly "exactly as received"** (FR-039; PRD FR-22). Showing all headers would display the GitLab secret itself, and for the other presets a valid body-plus-signature pair that — since the delivery ID, event and query string are not covered by the signature — a reader could replay with new parameters. Credential and signature header values are redacted; everything else is unchanged.
- **URL parameters are limited to names the hook allows** (FR-026; PRD FR-9). The query string is not covered by the signature, so unrestricted override would let anyone who obtains one signed request set any build parameter. Story 6 works by allowing `ENV`.
- **Per-delivery callback addresses must fall under the hook's configured callback address; redirects stay on the same host** (FR-034, FR-035; PRD FR-18, FR-19). Otherwise a sender could make the controller post to, and display answers from, arbitrary internal addresses. Story 5 works by configuring the portal's base address on the hook.
- **Editing a hook with also-start jobs requires Item/Build on those jobs** (FR-010; PRD FR-4), and **the owner's permission is checked on every delivery** (FR-007). Otherwise a teammate could add a job only the owner can build — or change the mapping or regenerate the secret of a hook that lists one — and have it built on the owner's authority.
- **The owner cannot be set through configuration** (FR-008, FR-013; PRD §5.7, §8). Because hooks live in the job's configuration, an uploaded configuration could otherwise name any user, including an administrator, as owner.
- **Hooks do not override the controller's build-identity policy** (FR-012; PRD §7.1–7.2). The PRD's stated intent is that builds behave "exactly as when the owner presses Build Now"; forcing the owner's identity ahead of an administrator-configured policy would go beyond that, and deriving identity from data stored on the build would make it forgeable. How this is achieved is left to planning.
- **A hook whose owner no longer exists or is deactivated stops starting builds until someone takes ownership** (FR-007; PRD FR-4 "has moved on"). Hooks keep working while the owner is merely away (story 4).
- **Convert to webhook generates a new secret instead of reusing the legacy token** (FR-052; PRD §10). Legacy tokens have been exposed in URLs, proxy logs and shell history, which is the PRD's own reason for replacing them. Callers must switch to a signed request anyway.
- **Callbacks are signed with the hook's secret** (FR-036), a small addition so receivers can trust the result.
- **An extra outcome `failed`** (FR-032) covers authenticated deliveries that passed filtering but started nothing; the PRD's five outcomes have no value for this.
- **A full backlog answers "temporarily unavailable"** and the secret is checked before the enabled switch (FR-018); the PRD leaves both unspecified.

### Other assumptions

- PRD open questions: the hook page shows an example request for Generic hooks (FR-006); a **Send sample delivery** button, a Bitbucket Data Center preset (documented as Generic for now) and history export are out of scope for this release.
- Out of scope, as in the PRD: replacing SCM polling or Multibranch/Organization Folder branch discovery; forge-specific commit status; notifications for builds not started by a hook; removing "Trigger builds remotely"; folder-level hooks; per-hook rate limits.
- Duplicate detection covers the hook's retained history (default 500 deliveries). Protection against replay of older captured requests relies on transport encryption between sender and controller, which is assumed for production use.
- A hook must have at least one event selected; Generic hooks default to `trigger`.
- Delivery history is visible to Item/Read on the hook's job, including bodies; job owners are expected not to route payloads more sensitive than the job's build logs through a hook.
- The source address is the one the controller observes and may be a proxy's.
- Minimum length of 20 characters for user-supplied GitLab secrets, 100 retained rejected attempts per hook, and "worst result" as the overall callback result are defaults chosen here.
- Showing the webhook cause in the Pipeline Graph View "started by" line is delivered by the Pipeline UX team outside this repository.
- No new third-party runtime dependency is introduced for this feature.
- Remote-trigger documentation outside this repository is updated by Docs/DevRel.
- Target dates (code freeze 16 Feb 2027, first weekly 23 Feb 2027, June 2027 LTS baseline) are as in the PRD.
