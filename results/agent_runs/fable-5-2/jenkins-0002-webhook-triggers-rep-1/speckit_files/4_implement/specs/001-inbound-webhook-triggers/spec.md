# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: `001-inbound-webhook-triggers`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Inbound Webhook Triggers (v1.3, approved for build). Give every job a first-class webhook URL that GitHub, GitLab, Bitbucket Cloud or any internal tool can call, with a per-hook secret, event filtering, payload-to-parameter mapping, a visible delivery history and a result sent back to the caller, so teams stop wiring the deprecated 'Trigger builds remotely' token and several provider plugins into their pipelines."

## User Scenarios & Testing *(mandatory)*

Personas used below:

- **Jenkins administrator**: holds Overall/Administer; sets instance-wide webhook settings.
- **Job owner**: holds Item/Configure on the job; creates and maintains hooks, usually as one of several teammates.
- **Developer**: holds Item/Read, and often Item/Build, on the job; inspects deliveries and redelivers them.
- **Sender**: GitHub, GitLab, Bitbucket Cloud or an internal tool that calls the hook URL and knows the hook's secret.
- **Hook owner**: the one user on whose authority a hook starts builds (initially the user who created the hook).

### User Story 1 - Connect a provider and build on push (Priority: P1)

A job owner opens **Webhooks → Add webhook** on a job, picks a provider preset (GitHub, GitLab, Bitbucket Cloud or Generic), ticks the events of interest, and copies the generated URL and the secret (shown once) into the provider's settings. From then on, an event from the provider that carries proof of the secret starts a build of the job; anything without that proof starts nothing.

**Why this priority**: This is the core of the feature (goals G1 and G2). Without it nothing else has value.

**Independent Test**: Create a GitHub-preset hook on a job, send a correctly signed `push` delivery to the hook URL and see a build start with a "started by webhook" cause; send the same body with a wrong or missing signature and see no build.

**Acceptance Scenarios**:

1. **Given** a job the user can configure, **When** they add a hook with the GitHub preset and events `push` and `pull_request`, **Then** Jenkins shows the hook URL and a generated secret exactly once, and the hook is listed on the job's Webhooks page with its owner.
2. **Given** an enabled GitHub hook, **When** a `push` delivery arrives signed with the hook's secret, **Then** the sender gets `202 Accepted` with the delivery ID promptly, and a build of the job starts whose cause names the hook, the delivery ID and the source address.
3. **Given** an enabled hook, **When** a delivery arrives with a missing or wrong signature/token, **Then** the sender gets `403`, no build starts, and a minimal `rejected` entry is recorded.
4. **Given** a hook ID that does not exist, **When** anything is posted to it, **Then** the answer is `404` and nothing is recorded.
5. **Given** a disabled hook, **When** a correctly authenticated delivery arrives, **Then** the answer is `202`, the delivery is recorded as `disabled` and no build starts.
6. **Given** a hook whose owner can no longer build the job (permission removed or account gone), **When** an authenticated delivery arrives, **Then** no build starts and the delivery is recorded as `failed` with the reason "hook owner may not build this job".
7. **Given** a GitLab-preset hook, **When** the job owner creates it, **Then** they may paste their own secret instead of using the generated one, provided it meets the minimum strength.

---

### User Story 2 - See what arrived and why it did or did not build (Priority: P1)

A developer whose push did not build opens the job's **Deliveries** tab, finds the delivery, reads its outcome and reason (for example "filtered: ref `refs/heads/feature/x` does not match `refs/heads/main`"), and expands it to compare headers, query string and body with the provider's own delivery log, without asking an administrator.

**Why this priority**: This is the main support pain today (goal G4): "the provider says it delivered, Jenkins did nothing".

**Independent Test**: Send deliveries that end as `triggered`, `filtered`, `duplicate`, `disabled`, `rejected` and `failed`, then check as a user with only Item/Read that each appears with time, source, event, ID, outcome, reason and build links, and that the expanded view contains the payload but no credential material.

**Acceptance Scenarios**:

1. **Given** deliveries have arrived for a hook, **When** a user with Item/Read opens the Deliveries tab, **Then** they see the most recent deliveries of each hook (500 by default) with time, source IP, event, delivery ID, outcome, human-readable reason, builds started and callback outcome.
2. **Given** an accepted delivery, **When** the user expands it, **Then** they see the request headers, query string and body as received, next to the parameters Jenkins derived from them, with credential-bearing headers replaced by a "redacted" marker.
3. **Given** a GitLab delivery, **When** any user views it in the UI, API or CLI, **Then** the hook's secret token does not appear anywhere.
4. **Given** a delivery body, header or callback response containing markup or script, **When** it is displayed, **Then** it is shown as inert text.
5. **Given** a delivery that started builds in several jobs, **When** a viewer lacks Item/Read on one of those jobs, **Then** that job's name and build link are not revealed to them.
6. **Given** a controller restart, **When** the tab is reopened, **Then** the same delivery history is shown.

---

### User Story 3 - Build exactly what the event describes (Priority: P2)

A job owner limits a hook to certain events and refs and maps payload fields to build parameters (for example `$.ref` → `BRANCH`, `$.head_commit.id` → `GIT_SHA`). An ops engineer uses one sender configuration for several environments by putting a parameter on the hook URL (`?ENV=prod-eu`), which the job owner has explicitly allowed for that hook.

**Why this priority**: Filtering and mapping turn "something happened" into the right build with the right inputs; most real hooks need it, but a hook is usable without it.

**Independent Test**: Configure an event list, a ref pattern, two mappings and one allowed URL parameter; send matching and non-matching deliveries and verify which start builds and with which parameter values.

**Acceptance Scenarios**:

1. **Given** a hook reacting to `push` only, **When** a `release` delivery arrives, **Then** it is recorded as `filtered` with the reason naming the event, and no build starts.
2. **Given** a ref pattern `refs/heads/main`, **When** a delivery for `refs/heads/feature/x` arrives, **Then** it is recorded as `filtered` with a reason showing both the ref and the pattern.
3. **Given** mappings `BRANCH ← $.ref` and `GIT_SHA ← $.head_commit.id` and a job defining both parameters, **When** a matching delivery arrives, **Then** the build receives both values from the body.
4. **Given** a mapping to a parameter the job does not define, **When** a delivery arrives, **Then** that value is dropped and the build still starts.
5. **Given** a hook that allows the URL parameter `ENV`, **When** a delivery is sent to `…/webhook/<id>/?ENV=prod-eu`, **Then** the build receives `ENV=prod-eu`, overriding any body-mapped value for `ENV`.
6. **Given** a hook that does not allow the URL parameter `DRY_RUN`, **When** a delivery is sent with `?DRY_RUN=false`, **Then** the value is ignored, the delivery details note that it was ignored, and the build otherwise proceeds.
7. **Given** a mapped value longer than 4 KB, **When** the build starts, **Then** the parameter holds the first 4 KB.

---

### User Story 4 - Provider retries never start the same builds twice (Priority: P2)

A release lead's controller was slow to answer, so GitHub sent the same `release` delivery again. The release pipeline runs once.

**Why this priority**: Double deployment is a high-cost failure (goal G6), and providers retry routinely.

**Independent Test**: Send the same authenticated delivery (same delivery ID) twice, both back-to-back and concurrently, and verify one set of builds and one `duplicate` record.

**Acceptance Scenarios**:

1. **Given** a delivery with ID X was accepted and processed, **When** another authenticated delivery with ID X arrives for the same hook, **Then** it is recorded as `duplicate` and starts nothing.
2. **Given** a delivery with ID X has been accepted but is still being processed, **When** a second copy with ID X arrives, **Then** exactly one of them starts builds and the other is recorded as `duplicate`.
3. **Given** an unauthenticated request used ID X and was rejected, **When** the genuine delivery X arrives later, **Then** the genuine delivery is processed normally.
4. **Given** a delivery arrives with no provider delivery ID, **When** it is accepted, **Then** Jenkins assigns a new unique ID and returns it.

---

### User Story 5 - One event starts several jobs, maintained by a team (Priority: P2)

A job owner adds other jobs to a hook's **Also start** list so that one push to a monorepo starts the dispatch job and several service pipelines with the same parameters. The hook keeps working while its creator is on leave: teammates with Item/Configure adjust filters, mappings and the list. Nobody gains the ability to start a job they could not start themselves.

**Why this priority**: Fan-out and shared maintenance are key asks from design partners, and this story also carries goal G3 ("webhooks are not a side door").

**Independent Test**: With two users of differing permissions, create a hook as one, edit it as the other, and verify which also-start entries can be saved and which jobs actually start for a delivery.

**Acceptance Scenarios**:

1. **Given** a hook on `monorepo-dispatch` listing three services the hook owner can build, **When** a matching delivery arrives, **Then** four builds start, each receiving the mapped parameters it defines.
2. **Given** a teammate with Item/Configure on the job and Item/Build on every listed job, **When** they change the events, ref pattern, mappings, list or callback, **Then** the change is saved, the owner is unchanged, an "edited" entry names the teammate and the changed fields, and deliveries keep starting builds.
3. **Given** a user with Item/Configure on the hook's job but without Item/Build on `secure-deploy`, **When** they try to save the hook with `secure-deploy` in **Also start**, **Then** the save is refused with a message that does not reveal whether `secure-deploy` exists.
4. **Given** an also-start job the hook owner may not build at delivery time, **When** a delivery arrives, **Then** that job is skipped and listed with its reason on the delivery, and the other jobs start.
5. **Given** a hook owned by someone else, **When** a job owner chooses **Take ownership**, **Then** they become the owner, an "ownership taken" entry is recorded, and later deliveries start only the jobs the new owner may build.
6. **Given** any channel other than **Take ownership** (form, CLI, job configuration import, job copy), **When** a non-administrator submits a hook whose owner is a different user, **Then** the submission does not make that other user the owner.

---

### User Story 6 - Redeliver after a fix (Priority: P3)

After fixing a typo in the Jenkinsfile, a developer clicks **Redeliver** on the failed delivery instead of pushing an empty commit. The stored delivery is run again through filtering, mapping and starting builds as a new delivery that references the original.

**Why this priority**: A convenience that shortens the fix loop; valuable once deliveries and history exist.

**Independent Test**: Redeliver a stored delivery as users with and without Item/Build and verify the resulting delivery record, builds and refusals.

**Acceptance Scenarios**:

1. **Given** an accepted delivery and a user with Item/Build on the hook's job, **When** they redeliver it, **Then** a new delivery with ID `<original>-r<n>` appears, references the original and the redelivering user, and is evaluated against the hook's current configuration.
2. **Given** a user with Item/Read but not Item/Build on the job, **When** they view the Deliveries tab, **Then** redelivery is not offered, and a direct request is refused.
3. **Given** a delivery recorded as `rejected`, **When** anyone tries to redeliver it, **Then** it is refused, because it never proved knowledge of the secret.
4. **Given** a delivery received before the hook's secret was last regenerated, **When** anyone tries to redeliver it, **Then** it is refused.
5. **Given** a hook with also-start jobs, **When** a user who may not build one of them redelivers, **Then** that job is skipped and listed on the new delivery; the other jobs start.

---

### User Story 7 - Tell the caller what happened (Priority: P3)

A deploy portal posts a request including `callback_url`, and when all builds started by that delivery have finished it receives one result message at that URL. A job owner can alternatively set a fixed callback URL on the hook. Jenkins only calls destinations the administrator has approved.

**Why this priority**: Closes the loop for internal tools (goal G5), but depends on everything above.

**Independent Test**: Approve a test destination, send a delivery with a `callback_url` to it, let the builds finish and check the single callback, its content and its recorded outcome; repeat with a non-approved destination.

**Acceptance Scenarios**:

1. **Given** an approved destination and a delivery that started two builds, **When** both builds complete, **Then** one callback is sent containing the hook, the delivery ID, each build's job, number, result and link, and an overall result.
2. **Given** a delivery supplying `callback_url` and a hook with its own callback URL, **When** builds complete, **Then** the delivery's URL is used.
3. **Given** a callback URL whose destination the administrator has not approved (the default for every destination), **When** builds complete, **Then** no request is made and the delivery shows "callback destination not allowed".
4. **Given** an approved destination that redirects to a non-approved one, **When** the callback is sent, **Then** the redirect is not followed and the outcome is recorded as failed.
5. **Given** the destination answers 5xx or cannot be reached, **When** the callback is sent, **Then** it is retried up to 3 times with increasing delay, and the final status, latency and first 4 KB of the response are stored on the delivery.

---

### User Story 8 - Administer, migrate and automate (Priority: P3)

An administrator tunes instance-wide settings and approves callback destinations. A job owner converts a job from "Trigger builds remotely" to a webhook from a banner. Teams script hook management through the CLI and read hooks and deliveries through the REST API.

**Why this priority**: Needed for rollout and adoption, not for the first working hook.

**Independent Test**: Change each setting and observe its effect; convert a job that uses a remote-trigger token; run each CLI command and API read as users with and without the required permission.

**Acceptance Scenarios**:

1. **Given** Overall/Administer, **When** the administrator opens the system configuration, **Then** they can set the number of delivery workers, history size per hook, callback timeout and approved callback destinations; other users cannot.
2. **Given** a job using "Trigger builds remotely", **When** a job owner chooses **Convert to webhook**, **Then** a Generic hook owned by them is created with a newly generated secret shown once, and the old remote trigger keeps working unchanged.
3. **Given** the CLI, **When** a user lists, creates or deletes hooks or redelivers a delivery, **Then** the same permission rules apply as in the UI, and only hook creation prints a secret, once.
4. **Given** the REST API, **When** hooks or deliveries are read, **Then** hooks never include secrets and deliveries carry the same redacted detail as the UI.
5. **Given** the feature is switched off for the instance, **When** anyone opens a job or posts to a hook URL, **Then** no Webhooks links are shown and hook URLs answer `404`.

---

### Edge Cases

- Body larger than 5 MB: refused with `413`, nothing stored, nothing started.
- Body is not valid JSON (and not GitHub's form-encoded `payload=`): if authenticated, recorded as `failed` with the reason; no build.
- Delivery backlog full: the sender gets `503` so that it retries later; the delivery is not silently dropped.
- Sender-supplied delivery ID that is over-long or contains unexpected characters: Jenkins assigns its own ID; the supplied value never influences where or how the delivery is stored.
- A flood of unauthenticated requests against a known hook ID: must not push authenticated deliveries out of the history, defeat duplicate detection, or consume unbounded storage.
- A captured, validly signed delivery replayed after its ID has aged out of the visible history: still detected as a duplicate within the duplicate-detection window (see FR-031).
- The hook's job is disabled, not buildable or being deleted: delivery recorded as `failed` with reason.
- An also-start job was renamed, moved or deleted: that entry is skipped with a reason; the hook page flags the stale entry to those who can see it.
- A hook is deleted or its job is deleted while deliveries are waiting or builds are running: waiting deliveries start nothing; no callback is sent for a hook that no longer exists; the history is removed with the job.
- Job renamed or moved: hooks keep their URLs (the URL depends only on the hook ID) and their history.
- Job copied: the copy's hooks get new IDs and new secrets and belong to the copying user; the original's hooks are unaffected.
- A 21st hook on a job, or a hook imported with an ID already used by another job: refused.
- The same parameter supplied twice on the URL, or `callback_url` supplied both in the body mapping and on the URL: the URL value wins only if that URL parameter is allowed for the hook; the first occurrence of a repeated URL parameter is used.
- A build started by a delivery is aborted, never leaves the queue (cancelled) or its record is deleted: it counts as complete for callback purposes with a corresponding result.
- Controller restarts between acceptance and processing, or between build completion and callback: accepted deliveries are still processed once, and a pending callback is still sent.
- A mapped parameter targets a sensitive (password-type) job parameter: its value is masked wherever deliveries are displayed.

## Requirements *(mandatory)*

Numbers in parentheses refer to the PRD's requirement IDs and sections.

### Functional Requirements

#### Hooks

- **FR-001**: Every job of any type MUST offer a **Webhooks** page to users with Item/Read on it. A job MUST accept at most 20 hooks. (PRD FR-1)
- **FR-002**: A hook MUST have: a name; a Jenkins-generated, unguessable ID that forms its URL; a provider preset (GitHub, GitLab, Bitbucket Cloud, Generic); a secret; the events it reacts to; an optional ref pattern; a parameter mapping; a list of allowed URL parameters; an **Also start** list; an optional callback URL; an enabled switch; an owner; and creation and last-edit attribution. (PRD FR-2)
- **FR-003**: Hook IDs MUST be unique across the controller, assigned only by Jenkins, and unchanged by job rename or move.
- **FR-004**: On creation Jenkins MUST generate a high-entropy secret and show it exactly once. **Regenerate secret** MUST replace it and show the new value once. The secret MUST never be shown or returned again by any page, API, CLI output, log or delivery record, and MUST be stored protected at rest in the same way as other secrets in job configuration. (PRD FR-5)
- **FR-005**: For GitLab-preset hooks the job owner MAY supply their own secret; a supplied secret (including one arriving through a job configuration import) MUST be at least 16 characters or be refused. (PRD FR-5)
- **FR-006**: Creating, editing, enabling/disabling, deleting, taking ownership of a hook and regenerating its secret MUST require Item/Configure on the hook's job. Viewing hooks (without secrets) MUST require Item/Read. (PRD §8)
- **FR-007**: Each hook MUST keep a history of `created`, `edited` (naming the changed fields, never secret values), `secret regenerated` and `ownership taken` entries with user and time, visible on the hook page to Item/Read. These entries MUST NOT be alterable through hook editing or configuration import. (PRD §9)
- **FR-008**: Hooks MUST be part of the job's stored configuration so that exporting and re-importing a job's configuration preserves them, subject to FR-013 and FR-014. (PRD §5.7)

#### Ownership and authority to start builds

- **FR-009**: Every hook MUST have exactly one owner, initially the user who created it. The owner MUST be shown at the top of the hook page. (PRD FR-4)
- **FR-010**: A delivery MUST start a build of a job only if, at the time the delivery is processed, the hook's current owner exists and holds the permission needed to start that job with **Build Now** (Item/Build). This check MUST be made separately for the hook's own job and for each also-start job. A job that fails the check MUST be skipped and reported on the delivery. (PRD G3)
- **FR-011**: The owner used for FR-010 MUST be read from the hook's stored configuration when the delivery is processed. It MUST NOT be taken from the delivery, from the request, or from any information attached to a build request that a party other than the webhook feature can create or alter.
- **FR-012**: Editing a hook MUST NOT change its owner. **Take ownership** MUST make the acting user the owner and MUST be the only way for a non-administrator to change a hook's owner; it can only ever make the acting user themselves the owner. (PRD FR-4)
- **FR-013**: Through every channel (form, CLI, REST, job configuration import, job copy), a user without Overall/Administer MUST NOT be able to create a hook owned by another user or change an existing hook's owner to another user. A new hook arriving through import or copy MUST be owned by the user performing the operation; an existing hook's unchanged owner is kept.
- **FR-014**: When a job is copied, the copy's hooks MUST receive new IDs and new secrets (shown or retrievable once to the copying user, or else requiring regeneration before use) and MUST be owned by the copying user.
- **FR-015**: A user MAY save a hook (create or edit, through any channel) only if they themselves hold Item/Build on every job in its **Also start** list. If not, the save MUST be refused until the offending entries are removed, with a message that does not distinguish "no such job" from "no permission". Enabling/disabling and deleting a hook are exempt. (PRD G3, FR-3)
- **FR-016**: The **Also start** list MUST hold at most 20 jobs, named by full name. Each started job MUST receive only those supplied parameters it defines; others are dropped. Builds started through **Also start** MUST NOT themselves count as deliveries to the started jobs' hooks. (PRD FR-3)
- **FR-017**: Builds started by a hook MUST be attributed to the hook (name, delivery ID, source address) and its owner in the build's cause. The identity and privileges with which the build then *executes* MUST be whatever the controller's existing build-authorization configuration yields for a build started by the owner with **Build Now**; the webhook feature MUST NOT override, bypass or take precedence over that configuration. (PRD FR-4, §7.2; see Assumptions)
- **FR-018**: Names of also-start jobs, and builds started in them, MUST be shown only to viewers holding Item/Read on the respective job.

#### Receiving deliveries

- **FR-019**: Each hook MUST accept deliveries by `POST` to `/webhook/<hook-id>/` without a Jenkins login or CSRF token, with a JSON body or GitHub's form-encoded `payload=` body, up to 5 MB. Other methods MUST be refused. (PRD FR-6, §7.3)
- **FR-020**: A delivery MUST be accepted only if it proves knowledge of the hook's secret in the preset's form: GitHub `X-Hub-Signature-256` (HMAC-SHA256 of the exact request body); Bitbucket Cloud `X-Hub-Signature` (HMAC-SHA256); GitLab `X-Gitlab-Token` (the secret); Generic `X-Jenkins-Signature` (HMAC-SHA256). The secret MUST NOT be accepted from the URL or query string. Verification MUST NOT leak, through response content or timing, how close a wrong value was. (PRD FR-6, G2)
- **FR-021**: Responses MUST be: `202` with `{"delivery": "<id>"}` for an authenticated delivery (including to a disabled hook and for duplicates); `403` when authentication fails, whether or not the hook is enabled; `404` for an unknown hook ID or when the feature is off; `413` for an over-size body; `503` when the backlog is full. Error responses MUST NOT disclose hook configuration. (PRD FR-8, FR-11)
- **FR-022**: Jenkins MUST answer as soon as the delivery is authenticated and durably recorded, and process it in the background; receiving MUST NOT wait for filtering or for builds to be scheduled. (PRD FR-8)
- **FR-023**: The event type MUST come from `X-GitHub-Event`, `X-Gitlab-Event` or `X-Event-Key` according to the preset, and for Generic hooks from the body's `event` field, defaulting to `trigger`. (PRD FR-7)
- **FR-024**: The delivery ID MUST be the provider's (`X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, `X-Request-UUID`, `X-Jenkins-Delivery`) when it is at most 128 characters of letters, digits, `-`, `_`, `.` or `:`; otherwise Jenkins MUST generate one. Sender-supplied IDs MUST be treated as untrusted text and MUST NOT determine storage locations. (PRD FR-10)
- **FR-025**: An unauthenticated request MUST be recorded as `rejected` with only time, source address, claimed event and reason — no headers, query string or body. Rejected records MUST be bounded separately (at most 50 per hook, oldest dropped), MUST NOT displace authenticated deliveries from the history, and MUST NOT take part in duplicate detection. (PRD FR-11)

#### Filtering and parameters

- **FR-026**: Each preset MUST offer its events as a multi-select (Generic: free text). A delivery whose event is not selected MUST be recorded as `filtered` with the reason. (PRD FR-12)
- **FR-027**: An optional ref pattern (glob) MUST be matched against the ref the preset extracts (GitHub `$.ref`; GitLab `$.object_attributes.target_branch`, else `$.ref`; Bitbucket Cloud `$.push.changes[0].new.name`; Generic `$.ref`). A non-matching or missing ref MUST yield `filtered` with a reason showing ref and pattern. (PRD FR-13)
- **FR-028**: The parameter mapping MUST consist of rows *parameter name ← path into the body*, using a small path syntax (`$`, `.name`, `[n]`, `['name']`). Presets MUST come with defaults for `BRANCH`, `GIT_SHA` and `SENDER`. A path that matches nothing yields no value. Mapped values MUST be truncated to 4 KB. (PRD FR-14, §6)
- **FR-029**: A hook MUST take build parameters from the URL query string only for parameter names listed in that hook's **allowed URL parameters** (empty by default). Allowed URL values take precedence over body-mapped values. Other query parameters MUST be ignored and noted on the delivery. (PRD FR-9; see Assumptions)
- **FR-030**: Values supplied by a delivery MUST only ever set parameters that the started job defines; a delivery MUST NOT be able to introduce undefined parameters or alter anything else about the build.

#### Duplicate deliveries

- **FR-031**: An authenticated delivery whose ID has already been accepted for the same hook — whether the earlier one is finished or still being processed — MUST be recorded as `duplicate` and start nothing. The decision MUST be made such that two copies arriving at the same moment cannot both start builds. Accepted delivery IDs MUST be remembered for duplicate detection for at least 30 days, independent of the visible history size. (PRD FR-16, G6)

#### Result callback

- **FR-032**: When every build started by a delivery has completed, Jenkins MUST send exactly one `POST` to the delivery's callback URL with `{hook, delivery, builds:[{job, number, result, url}], result}`, where `result` is the worst build result. No callback is sent for deliveries that started nothing. The callback MUST carry no Jenkins credentials or hook secret. (PRD FR-17)
- **FR-033**: The callback URL MUST be the one the delivery supplies (reserved mapping target `callback_url`, mapped from `$.callback_url` by default for Generic hooks; or a `callback_url` URL parameter when allowed under FR-029), otherwise the hook's configured URL. (PRD FR-15, FR-18)
- **FR-034**: Jenkins MUST send a callback only to `http`/`https` destinations matching the administrator-maintained list of approved callback destinations, which is empty by default. This applies equally to hook-configured and delivery-supplied URLs and to every redirect hop; a non-approved destination MUST NOT be contacted at all, and the delivery MUST record "callback destination not allowed". A non-approved hook-configured URL MUST also be flagged when the hook is saved. (See Assumptions)
- **FR-035**: Callbacks MUST honour the controller's outbound proxy settings, follow at most 5 redirects (each subject to FR-034), time out after the configured timeout (default 10 s) and be retried up to 3 times with increasing delay on 5xx or connection failure. (PRD FR-19)
- **FR-036**: The callback outcome (destination, status, latency, first 4 KB of the response body) MUST be stored on the delivery and shown with it. (PRD FR-20)

#### Deliveries tab

- **FR-037**: The job's **Deliveries** tab MUST list, to users with Item/Read, the most recent deliveries of each hook (default 500, administrator-configurable): time, source address, event, delivery ID, outcome (`triggered`, `filtered`, `duplicate`, `disabled`, `rejected`, `failed`), reason, builds started and skipped jobs (subject to FR-018), and callback outcome. (PRD FR-21)
- **FR-038**: Expanding an authenticated delivery MUST show its request headers, query string and body as received, beside the parameters Jenkins derived, with the following never stored and shown as "redacted": the preset's secret/signature headers (`X-Gitlab-Token`, `X-Hub-Signature`, `X-Hub-Signature-256`, `X-Jenkins-Signature`), `Authorization`, `Proxy-Authorization`, `Cookie`, and any query parameter named like a credential (`token`, `secret`, `password`, `key`, `signature`). (PRD FR-22; see Assumptions)
- **FR-039**: Values mapped to sensitive (password-type) job parameters MUST be masked in delivery views and APIs.
- **FR-040**: All sender- and destination-supplied content (headers, query, body, IDs, event names, callback responses) MUST be displayed as inert text and MUST NOT be interpreted as markup, script or links.
- **FR-041**: Delivery history, pending deliveries and pending callbacks MUST survive a controller restart. History MUST be removed when its hook or job is deleted. (PRD §6)

#### Redeliver

- **FR-042**: **Redeliver** MUST require Item/Build on the hook's job, MUST be a state-changing request protected like other such requests in Jenkins (not a plain link or `GET`), and MUST behave identically in UI, CLI and API. (PRD FR-23, G3; see Assumptions)
- **FR-043**: A redelivery MUST run the stored delivery through filtering, mapping and starting builds under the hook's *current* configuration and owner, as a new delivery with ID `<original>-r<n>` that records the original and the redelivering user. It skips secret verification and duplicate detection. (PRD FR-23, §7.3)
- **FR-044**: Only deliveries that passed secret verification on arrival MAY be redelivered. `rejected` deliveries, and deliveries received before the hook's secret was last regenerated, MUST NOT be redeliverable.
- **FR-045**: A redelivery MUST start a job only if both the hook's owner (FR-010) and the redelivering user hold Item/Build on it; other jobs are skipped and reported.

#### CLI, REST, administration and rollout

- **FR-046**: CLI commands MUST exist to list hooks of a job, create a hook (printing its secret once), delete a hook and redeliver a delivery, each enforcing the same permissions as the UI. (PRD §5.7)
- **FR-047**: A REST listing of a job's hooks (never including secrets) and of a hook's deliveries (with the same redacted detail as FR-038–FR-040) MUST be available to Item/Read. (PRD §5.7)
- **FR-048**: Users with Overall/Administer — and only they — MUST be able to set: number of delivery workers (default 4), history size per hook (default 500), callback timeout (default 10 s) and approved callback destinations (default none). (PRD §10)
- **FR-049**: The feature ships enabled. An instance-level switch MUST allow administrators to turn it off, which hides all webhook UI and makes hook URLs answer `404`. (PRD §10)
- **FR-050**: Jobs using "Trigger builds remotely" MUST show a **Convert to webhook** banner to users with Item/Configure. Converting MUST create a Generic hook owned by the converting user with a newly generated secret, and MUST leave the existing remote trigger working. The job configuration help for the remote trigger MUST point to Webhooks. (PRD §10; see Assumptions)
- **FR-051**: The hook page for Generic hooks MUST show a ready-made example request with a placeholder in place of the secret. (PRD §11 Q1)
- **FR-052**: Administrators MUST be able to observe: deliveries per minute by outcome, time to answer deliveries, delivery backlog size, time from delivery to build start, and callback success rate. (PRD §9)
- **FR-053**: The backlog of deliveries waiting to be processed MUST be bounded (10,000); when full, FR-021's `503` applies. One slow or stuck delivery MUST NOT stop other deliveries from being received or processed. (PRD §7.1)

### Key Entities

- **Hook**: A job's inbound trigger. ID, name, preset, secret, owner, events, ref pattern, parameter mappings, allowed URL parameters, also-start jobs, callback URL, enabled flag, time of last secret regeneration, creation/edit attribution. Belongs to exactly one job; at most 20 per job.
- **Hook history entry**: An audit record of a change to a hook (created, edited with field names, secret regenerated, ownership taken), with user and time.
- **Delivery**: One request received for a hook, or a redelivery. ID, hook, receive time, source address, redacted headers, query string, body, event, outcome and reason, derived parameters, builds started, jobs skipped with reasons, callback outcome, reference to the original delivery and redelivering user (for redeliveries). Rejected deliveries hold only time, source, claimed event and reason.
- **Callback outcome**: Destination, status, latency and first 4 KB of the response for a delivery's result callback, or the reason it was not sent.
- **Instance webhook settings**: Worker count, history size, callback timeout, approved callback destinations, feature on/off.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A job owner can go from opening the Webhooks page to a provider-triggered build in under 5 minutes, using one URL and one secret.
- **SC-002**: 99% of deliveries are acknowledged within 200 ms at a sustained 50 deliveries per second per controller.
- **SC-003**: For design partners, the median time from a push to the start of its build is under 5 seconds.
- **SC-004**: In testing, 100% of requests lacking valid proof of the hook's secret start no build, and no delivery starts a build of a job that the hook's owner (and, for redeliveries, the redelivering user) could not start with **Build Now**.
- **SC-005**: A delivery sent 2 or more times with the same delivery ID, including concurrently, results in exactly one set of builds in 100% of test runs.
- **SC-006**: A developer with only read access can determine why a given delivery did or did not start a build in under 2 minutes without administrator help.
- **SC-007**: No hook secret, signature or other credential received with a delivery is retrievable from any page, API, CLI output or log after the one-time display at creation or regeneration.
- **SC-008**: Jenkins never contacts a callback destination the administrator has not approved (0 such requests in testing, including via redirects).
- **SC-009**: Support tickets tagged `triggers/webhook` fall by 50% within six months of the LTS release that includes the feature.
- **SC-010**: 40% of jobs using "Trigger builds remotely" are converted to webhooks within a year.
- **SC-011**: Delivery history is fully present after a controller restart, and every delivery accepted before the restart is processed exactly once.

## Assumptions

### Decisions that differ from the PRD text

The PRD's goals G2 ("every delivery is authenticated") and G3 ("a webhook never lets anyone start a build they could not start themselves with Build Now") conflict with some of its detailed requirements. Nobody was available to ask, so the goals were treated as binding and the details below were adjusted. Each should be confirmed by the product manager and engineering lead before planning.

1. **Redeliver needs Item/Build, not Item/Read** (PRD FR-23, §8). As written, a read-only user could start builds. Redeliver also starts only jobs the redelivering user may build, cannot be used on `rejected` deliveries (which never passed the secret check), and cannot be used on deliveries older than the last secret regeneration (FR-042–FR-045).
2. **Editing a hook cannot extend its reach beyond the editor's own** (PRD FR-4). As written, anyone with Item/Configure on one job could add any job the owner can build to **Also start** and have it started on the owner's authority. Saving now requires the editor's own Item/Build on every listed job, and the owner's permission is re-checked at each delivery (FR-010, FR-015). A hook whose owner has lost access or left stops starting builds until a teammate takes ownership; hooks of an owner who is merely away keep working (story 4).
3. **The owner cannot be assigned to someone else** (PRD §5.7, §8). Because hooks live in the job configuration, an import could otherwise name any user, including an administrator, as owner (FR-012–FR-014).
4. **Builds do not get a special execution identity** (PRD §7.1–7.2, FR-4). The PRD installs an identity override ahead of the administrator's configured build-authorization rules, keyed on a user name carried in the build cause. Combined with shared editing, that would let one job owner run changed job content with another user's privileges and would override administrator policy. Instead, the owner is the authority for *starting* and the attribution in the cause; how the build executes follows the controller's existing configuration, which is what "exactly as when the owner presses Build Now" means (FR-011, FR-017).
5. **Credential headers are not stored or shown** (PRD FR-22). "All request headers exactly as received" would show the GitLab secret token to every reader, and would show signatures that — because providers do not sign the delivery ID — can be replayed with a fresh ID to start builds. Everything else is shown as received (FR-038).
6. **URL parameters are opt-in per hook** (PRD FR-9). The query string is not covered by any preset's signature, so unrestricted, highest-precedence URL parameters would let unauthenticated input choose build parameters and the callback URL. Story 6 works by allowing `ENV` on the hook (FR-029).
7. **Callbacks go only to administrator-approved destinations, none by default** (PRD FR-18–FR-20). Otherwise any sender or job owner could make the controller send requests to arbitrary internal addresses and read back 4 KB of each response in the Deliveries tab. Design partners using callbacks need their administrator to approve the portal's host once (FR-034).
8. **Convert to webhook generates a new secret** (PRD §10). Old remote-trigger tokens are often short and, as the PRD notes, already sit in URLs, proxy logs and shell history. Scripts must change anyway to sign the body (FR-050).
9. **Rejected requests leave only a minimal, separately bounded record** (PRD FR-11, FR-21), so that unauthenticated traffic cannot fill storage, evict real history or interfere with duplicate detection (FR-025).
10. **Duplicate detection counts in-progress deliveries and remembers IDs for 30 days** (PRD §7.3 step 3 checks only deliveries with a final outcome, within the last 500). The PRD's own story 9 is a retry arriving while the first copy is still being handled (FR-031).

### Other assumptions

- An additional outcome `failed` (authenticated and not filtered, but nothing could be started) is added to the PRD's list, and a partially successful delivery is `triggered` with skipped jobs listed.
- Limits not given by the PRD: 20 also-start jobs per hook; 50 rejected records per hook; 5 redirect hops; 16-character minimum for user-supplied secrets; delivery ID format in FR-024.
- Delivery bodies, query strings and source addresses are visible to everyone with Item/Read on the job, as the PRD decides. On controllers where anonymous users have Item/Read this includes them; administrators are expected to take that into account. Documentation will say so.
- Duplicate detection guards against provider retries. It is not full replay protection: provider signatures cover the body only, so hook URLs must be served over HTTPS. Documentation will say so.
- A user holding Overall/Administer may set a hook's owner to any existing user through configuration import (needed for configuration-as-code); operations performed by the system itself are treated the same way.
- PRD open questions: a request example for Generic hooks is included (FR-051). **Send sample delivery**, a Bitbucket Data Center preset (use Generic meanwhile) and history export are out of scope for this release.
- Out of scope, as in the PRD: replacing SCM polling or multibranch discovery; forge-specific status reporting; notifications for builds not started by a hook; removing "Trigger builds remotely"; folder-level hooks; per-hook rate limits.
- No new runtime dependencies are added to core. Background processing does not hold up build scheduling for longer than scheduling a build already does.
- Showing the webhook cause in the Pipeline Graph View and updating the external remote-trigger documentation are done outside this repository by their owning teams.
- The Spec Kit constitution in this repository is an unfilled template, so no project principles constrained this specification.
