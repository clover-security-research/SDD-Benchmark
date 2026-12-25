# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: `001-inbound-webhook-triggers`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Inbound Webhook Triggers v1.3: Give every job a first-class webhook URL that GitHub, GitLab, Bitbucket or any internal tool can call, with a per-hook secret, event filtering, payload-to-parameter mapping and a result sent back to the caller, so teams stop wiring the deprecated 'Trigger builds remotely' token and four different plugins into their pipelines."

**Goals carried from the PRD** (requirements below refer to them):

- **G1** One URL per hook, any provider.
- **G2** Every delivery is authenticated: a build is started only by a delivery that proves knowledge of the hook's secret.
- **G3** Webhooks are not a side door: a webhook never lets anyone start a build they could not start themselves with **Build Now**.
- **G4** Developers can debug their own webhooks without an administrator.
- **G5** The caller can learn the result of the builds it started.
- **G6** Retries never double-deploy.

Where a detailed PRD requirement conflicted with one of these goals, the goal won. Each such change is listed under *Assumptions → Changes to the PRD*.

## User Scenarios & Testing *(mandatory)*

Permission names are the existing Jenkins ones: a **job owner** holds Item/Configure, a **developer** holds Item/Read (often Item/Build), an **administrator** holds Overall/Administer. The **hook owner** is the single user as whom a hook's builds run.

### User Story 1 - Start a build from a provider webhook (Priority: P1)

A job owner opens **Webhooks → Add webhook** on `payments-api`, chooses GitHub, ticks `push` and `pull_request`, and copies the URL and the once-shown secret into the repository settings. The next push builds.

**Why this priority**: This is the core value; everything else builds on an authenticated delivery starting a build.

**Independent Test**: Create a hook per preset, send correctly and incorrectly authenticated requests, and check that only the former start builds.

**Acceptance Scenarios**:

1. **Given** a user with Item/Configure and Item/Build, **When** they create a GitHub hook, **Then** a unique URL and generated secret are shown, and the secret cannot be displayed again after leaving the page.
2. **Given** an enabled hook reacting to `push`, **When** a correctly signed `push` arrives, **Then** Jenkins answers `202` with the delivery ID and one build starts, whose cause names the hook, delivery and source IP.
3. **Given** any hook, **When** a request arrives with a missing, malformed or wrong proof, **Then** Jenkins answers `403`, records `rejected`, and starts nothing.
4. **Given** an unknown hook ID, **When** a request arrives, **Then** Jenkins answers `404`.
5. **Given** a disabled hook, **When** a correctly authenticated delivery arrives, **Then** Jenkins answers `202`, records `disabled`, and starts nothing.
6. **Given** a controller that denies anonymous access, **When** a correctly authenticated delivery arrives, **Then** it is accepted without a login or a CSRF crumb.

---

### User Story 2 - See why a delivery did or did not build (Priority: P1)

A developer opens **Deliveries**, sees "filtered: ref `refs/heads/feature/x` does not match `refs/heads/main`", expands the delivery and compares its headers and body with the provider's log.

**Why this priority**: "GitHub delivered, Jenkins did nothing" is the main source of the 167 support tickets.

**Independent Test**: Produce one delivery per outcome and check, as a user with only Item/Read, that each reason is understandable and that no credential is visible.

**Acceptance Scenarios**:

1. **Given** a user with Item/Read, **When** they open Deliveries, **Then** they see time, source IP, event, delivery ID, outcome with reason, builds and callback outcome.
2. **Given** an accepted delivery, **When** it is expanded, **Then** headers, query string and body appear as received beside the mapped parameters, except that credential values are replaced by a redaction marker.
3. **Given** a GitLab delivery, **When** it is read through the page, the API or the stored record, **Then** the `X-Gitlab-Token` value is absent from all three.
4. **Given** a user without Item/Read, **When** they request the page or API, **Then** they get the same response as for any other page of a job they cannot see.
5. **Given** deliveries in the history, **When** the controller restarts, **Then** they are still listed.

---

### User Story 3 - Filter events and map the payload to parameters (Priority: P1)

A job owner maps `$.ref` to `BRANCH` and `$.head_commit.id` to `GIT_SHA`, and limits the hook to one ref, so the Pipeline builds exactly what was pushed.

**Why this priority**: Without filters and parameters most real pipelines cannot use a hook.

**Independent Test**: Send payloads with matching and non-matching events and refs and compare the build parameters.

**Acceptance Scenarios**:

1. **Given** those mappings, **When** a push arrives, **Then** the build's `BRANCH` and `GIT_SHA` equal the payload values.
2. **Given** a ref pattern, **When** a non-matching ref arrives, **Then** the outcome is `filtered`, stating the ref and pattern.
3. **Given** a mapped parameter the job does not define, **When** a build starts, **Then** that parameter is not available to the build.
4. **Given** a path that is absent from the payload, **When** a build starts, **Then** the job's own default is used.

---

### User Story 4 - Retried deliveries run once (Priority: P1)

GitHub sends a `release` delivery twice because the controller was slow. The release pipeline runs once.

**Why this priority**: Double deployment is the most damaging failure mode.

**Independent Test**: Send copies of a delivery sequentially, simultaneously and across a restart, and count builds.

**Acceptance Scenarios**:

1. **Given** a processed delivery, **When** the same delivery ID arrives again, **Then** it is recorded as `duplicate` and starts nothing.
2. **Given** two copies arriving at the same instant, **When** both are processed in parallel, **Then** exactly one starts builds.
3. **Given** a *rejected* request using some delivery ID, **When** an authentic delivery with that ID arrives, **Then** the authentic one is processed normally.

---

### User Story 5 - One delivery starts several jobs (Priority: P2)

One hook on `monorepo-dispatch` also starts `svc-billing`, `svc-ledger` and `svc-reports` with the same `BRANCH` and `GIT_SHA`.

**Why this priority**: Replaces seed jobs and glue for monorepo teams, but needs Stories 1 and 3 first.

**Independent Test**: Configure several jobs, some of which the hook owner may not build, and check which start.

**Acceptance Scenarios**:

1. **Given** the hook owner may build all listed jobs, **When** a matching delivery arrives, **Then** each starts once with the mapped parameters it defines.
2. **Given** the hook owner lacks Item/Build on one listed job, **When** a delivery arrives, **Then** the others start and that job is recorded as not started.
3. **Given** a job owner without Item/Build on `prod-deploy`, **When** they try to add it to a teammate's hook, **Then** the save is refused, even if the hook owner may build `prod-deploy`.

---

### User Story 6 - A team maintains a hook together (Priority: P2)

A release lead sets up hooks and goes on leave. Teammates adjust filters and add services, and builds keep starting.

**Why this priority**: Prevents hooks breaking with staff changes, without letting teammates borrow someone else's access.

**Independent Test**: Edit a hook as a second job owner with and without build rights on the listed jobs, through the UI, CLI and configuration upload.

**Acceptance Scenarios**:

1. **Given** a hook created by A, **When** job owner B, who may build every job it starts, edits its filter, **Then** the edit is saved and A remains the hook owner.
2. **Given** B with those rights, **When** B selects **Take ownership**, **Then** later builds run as B and the change is logged.
3. **Given** B is not an administrator, **When** B uploads job configuration naming another user as hook owner, **Then** B cannot make the hook run as that user.
4. **Given** the hook owner's account is removed or disabled, **When** a delivery arrives, **Then** nothing starts, the reason is recorded, and the hook page prompts a job owner to take ownership.

---

### User Story 7 - Redeliver after a fix (Priority: P2)

After fixing a Jenkinsfile, a developer with Item/Build clicks **Redeliver** instead of pushing an empty commit.

**Why this priority**: Closes the debugging loop.

**Independent Test**: Redeliver as users with and without Item/Build on each affected job.

**Acceptance Scenarios**:

1. **Given** an accepted delivery and a user with Item/Build, **When** they redeliver, **Then** a new delivery referencing the original and naming the requester runs with the hook's current settings.
2. **Given** a user with only Item/Read, **When** they view or call Redeliver, **Then** the action is not offered, and is refused through the UI, CLI and API.
3. **Given** a `rejected` delivery, **When** anyone attempts to redeliver it, **Then** it is refused.
4. **Given** the requester lacks Item/Build on one **also start** job, **When** they redeliver, **Then** that job is not started and the delivery says so.

---

### User Story 8 - Send the result back to the caller (Priority: P2)

A deploy portal posts a JSON body with a per-request `callback_url` and receives the result for that request at that URL.

**Why this priority**: Orbis' primary ask; useful only once builds start.

**Independent Test**: Send deliveries with approved, unapproved, redirecting and failing callback addresses and inspect what is sent.

**Acceptance Scenarios**:

1. **Given** an approved callback destination, **When** the last build of a delivery completes, **Then** exactly one result listing every build and an overall result is posted to it.
2. **Given** a delivery naming an unapproved destination, **When** builds complete, **Then** nothing is sent there, the builds are unaffected, and the reason is shown.
3. **Given** an approved destination that redirects to a prohibited one, **When** the callback is sent, **Then** the redirect is not followed.
4. **Given** a receiver answering with 5xx, **When** the callback is sent, **Then** it is retried up to 3 times with back-off and the final outcome is recorded.

---

### User Story 9 - Choose parameters per URL (Priority: P2)

An alerting tool calls one hook with `ENV=prod-eu` for one route and `ENV=prod-us` for another, with the same signed body.

**Why this priority**: Tamarind's primary ask.

**Independent Test**: Create two signed URLs, call each, then alter one and call again.

**Acceptance Scenarios**:

1. **Given** a job owner entitled to edit the hook, **When** they enter `ENV=prod-eu` on the hook page, **Then** they get a ready-to-paste URL carrying proof for exactly those parameters.
2. **Given** that URL and an authentic body, **When** it is called, **Then** the build gets `ENV=prod-eu`, overriding any body-mapped `ENV`.
3. **Given** that URL altered to `ENV=prod-us`, **When** it is called with the same signed body, **Then** Jenkins answers `403` and starts nothing.

---

### User Story 10 - Script and administer webhooks (Priority: P3)

Job owners manage hooks with the CLI, REST API and configuration as code; administrators set instance-wide limits.

**Why this priority**: Needed at scale, not for first value.

**Independent Test**: Perform each operation through each interface and compare permissions and results with the UI.

**Acceptance Scenarios**:

1. **Given** any operation, **When** it is attempted by UI, CLI, API or configuration upload, **Then** the same permission rules apply.
2. **Given** hooks in a job, **When** its configuration is exported and re-applied unchanged, **Then** the hooks are unchanged and still work.
3. **Given** the feature is switched off, **When** a delivery arrives, **Then** Jenkins answers `404` and nothing starts.

---

### User Story 11 - Convert from "Trigger builds remotely" (Priority: P3)

A job owner sees a banner and selects **Convert to webhook** to get an equivalent Generic hook.

**Why this priority**: Drives adoption, but depends on a complete feature.

**Independent Test**: Convert a job, then use both the old trigger and the new hook.

**Acceptance Scenarios**:

1. **Given** a job with a remote trigger token, **When** an entitled job owner converts it, **Then** a Generic hook owned by them is created and the old trigger keeps working.
2. **Given** an old token shorter than the minimum secret length, **When** it is converted, **Then** a new secret is generated and shown once instead.

### Edge Cases

- **Body over 5 MB**: answered `413`; nothing stored or started.
- **Authentic but not valid JSON**: answered `400`; recorded as `failed`.
- **Processing backlog full**: answered `503`; the delivery ID is not consumed, so a retry works.
- **Flood of unauthenticated requests**: must not displace accepted deliveries or fill the disk (FR-016).
- **Restart after `202` but before processing**: processed after restart. If starting had already begun, it is marked `failed` as interrupted, not repeated, so no job runs twice; a user can redeliver.
- **Hostile delivery ID, header or body** (path fragments, markup, very long or control characters): only ever treated as data.
- **No ref in payload while a pattern is set**: `filtered`, with that reason.
- **Parameter value the job would refuse** (e.g. not one of a choice's options): that job is not started, with the reason.
- **Also start** job deleted, disabled, or not buildable: not started, with the reason; other jobs start. A renamed or moved job is followed.
- **The hook's own job listed, or a job listed twice**: started once.
- **Queued build cancelled before starting**: counts as completed with result `ABORTED`, so the callback is still sent.
- **Jenkins merges a delivery's request with an identical queued one**: the delivery links to the shared build; the merge must not change the identity the build runs as. If identities differ, they are not merged.
- **No build started** (`filtered`, `duplicate`, etc.): no callback.
- **Hook or job deleted while deliveries are waiting**: they start nothing; history is deleted with the hook or job.
- **Job copied, or a hook ID that already exists elsewhere uploaded**: see FR-012.

## Requirements *(mandatory)*

### Functional Requirements

#### Hooks and ownership

- **FR-001**: Every job MUST have a **Webhooks** link, visible with Item/Read, and allow up to 20 hooks.
- **FR-002**: A hook MUST have a name, random unguessable ID, preset (GitHub, GitLab, Bitbucket Cloud, Generic), secret, events, optional ref pattern, parameter mapping, **also start** list, optional callback URL, approved callback destinations and enabled switch.
- **FR-003**: Creating a hook MUST make its creator the hook owner. The owner MUST be shown at the top of the hook page, and the creator told that builds will run as them and that others with Item/Configure can influence those builds.
- **FR-004**: Builds started by a hook MUST run as the hook owner, using the owner's permissions as they are at that time.
- **FR-005**: For every delivery and every job, including the hook's own, Jenkins MUST check that the hook owner currently holds Item/Build and can see the job. If not, or if the owner no longer exists or is disabled, that job MUST NOT start and the reason MUST be recorded. Jenkins MUST NOT fall back to another identity.
- **FR-006**: Editing MUST require Item/Configure and MUST NOT change the hook owner. In addition, creating a hook, enabling it, taking ownership, setting or regenerating its secret, generating a signed URL, or changing its events, ref pattern, mapping, **also start** list or callback settings MUST require the acting user to hold Item/Build on the hook's job and on every **also start** job in the resulting hook.
- **FR-007**: Disabling, deleting and only removing **also start** jobs MUST require Item/Configure alone.
- **FR-008**: **Take ownership** MUST only ever make the acting user the owner. Only an administrator, or trusted administrator-supplied configuration, may assign a different user.
- **FR-009**: Jenkins MUST generate a cryptographically random secret on creation and show it once with a copy button. **Regenerate secret** MUST replace it and immediately invalidate the old secret and all signed URLs. GitLab hooks MAY use a pasted secret of at least 16 characters. A hook without a secret MUST reject every delivery.
- **FR-010**: Secrets MUST be stored encrypted and MUST NOT appear in pages, API responses, logs, delivery records or change entries, apart from the one-time display.
- **FR-011**: Hooks MUST round-trip through job configuration. FR-006 to FR-008 MUST apply equally to configuration uploads: an unauthorised hook change MUST cause the upload to be refused, a new hook MUST be owned by the uploader, and recorded creator, editor and times MUST NOT be forgeable by the uploader. An upload that leaves hooks unchanged MUST need no extra permission.
- **FR-012**: Hook IDs MUST be unique per controller. When a job is copied, or configuration reuses an ID belonging to another job, the new hook MUST get a new ID, be owned by the acting user, have no usable secret, and stay disabled until a secret is generated. The original hook MUST be unaffected.

#### Receiving deliveries

- **FR-013**: Jenkins MUST accept `POST /webhook/<hook-id>/` with a JSON body, or GitHub's form-encoded `payload=` body, up to 5 MB, without a login or CSRF crumb. Other methods MUST be refused.
- **FR-014**: A delivery MUST be accepted only with valid proof, computed over the exact bytes received and compared without leaking information through timing:
  - GitHub: `X-Hub-Signature-256: sha256=<HMAC-SHA256 of body>`
  - Bitbucket Cloud: `X-Hub-Signature: sha256=<HMAC-SHA256 of body>`
  - GitLab: `X-Gitlab-Token: <secret>`
  - Generic: `X-Jenkins-Signature: sha256=<HMAC-SHA256 of body>`
- **FR-015**: Query-string parameters MUST also be authenticated. As the GitHub, Bitbucket and Generic proofs cover only the body, a request to such a hook with any query string MUST also carry a reserved `url_signature` parameter: an HMAC-SHA256, made with the hook's secret, over the hook ID and the exact remaining query string, constructed so that it cannot be interchanged with a body signature. If it is missing or wrong the delivery MUST be `rejected` (`403`). GitLab hooks need no `url_signature`, because every request carries the secret itself.
- **FR-016**: The secret MUST be checked before the enabled switch, duplicate check or payload parsing. Rejected requests MUST record only time, source IP, claimed event and ID (length-limited) and reason, never the body or proof. They MUST be kept in a separate list limited to the latest 50 per hook, and MUST NOT displace accepted deliveries or affect duplicate detection.
- **FR-017**: Jenkins MUST durably record an accepted delivery, answer `202` with `{"delivery": "<delivery id>"}`, and process it in the background.
- **FR-018**: Responses MUST be: `202` accepted or authenticated-but-disabled; `400` authentic but unparseable; `403` no valid proof; `404` unknown hook or feature off; `413` too large; `503` backlog full. Error responses MUST NOT reveal hook, job or owner details.
- **FR-019**: The delivery ID MUST come from `X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, `X-Request-UUID` (Bitbucket) or `X-Jenkins-Delivery` (Generic), or be generated if absent. IDs over 200 characters MUST be refused with `400`.
- **FR-020**: Sender-supplied content MUST NOT influence where records are stored, overwrite another record, or be interpreted as markup or script when displayed.

#### Filtering and parameters

- **FR-021**: The event type MUST come from `X-GitHub-Event`, `X-Gitlab-Event` or `X-Event-Key`; for Generic, from the body's `event` field, defaulting to `trigger`. Each preset MUST offer its events as a multi-select (Generic: free text).
- **FR-022**: The optional ref pattern MUST be matched against `$.ref` for GitHub and Generic (for GitHub `pull_request`, the target branch), `$.object_attributes.target_branch` for GitLab merge requests and `$.ref` for its other events, and `$.push.changes[0].new.name` for Bitbucket Cloud. `*` matches within one `/`-separated segment and `**` across segments.
- **FR-023**: Mapping rows MUST pair a parameter name with a path using the subset `$`, `.name`, `[n]`, `['name']`; invalid paths MUST be refused on save. Presets MUST supply defaults for `BRANCH`, `GIT_SHA` and `SENDER`. Values MUST be truncated to 4 KB.
- **FR-024**: Authenticated query-string parameters MUST override body-mapped values. `url_signature` and `callback_url` are reserved and MUST NOT be passed to builds.
- **FR-025**: Each job MUST receive only parameters it defines, regardless of any instance-wide setting that keeps undefined parameters. Values MUST pass the same validation as a normal parameterized build.
- **FR-026**: The hook page MUST let a user entitled under FR-006 enter query parameters and obtain a complete signed URL, and MUST document how callers compute `url_signature`. Generic hooks MUST also show a `curl` example with a placeholder secret.

#### Starting builds and duplicates

- **FR-027**: A matching delivery MUST start the hook's job and each **also start** job (identified by full name) once. One job failing to start MUST NOT prevent the others.
- **FR-028**: Every build MUST show the cause "Started by webhook *name* (delivery *id*) from *source IP*", and for redeliveries, who requested it.
- **FR-029**: A delivery whose ID was already accepted by the same hook MUST be recorded as `duplicate` and start nothing. The check MUST be atomic, so simultaneous copies cannot both proceed, and MUST include deliveries still in progress.
- **FR-030**: Accepted delivery IDs MUST be remembered for as long as the delivery is in the history and for at least 24 hours, including across restarts.

#### Result callback

- **FR-031**: When all builds started by a delivery have completed, Jenkins MUST send one `POST` with `{hook, delivery, builds:[{job, number, result, url}], result}`, where the overall `result` is the worst build result. Pending callbacks MUST survive a restart.
- **FR-032**: The address MUST be the authenticated `callback_url` query parameter, otherwise the `callback_url` mapping (default `$.callback_url` for Generic), otherwise the hook's configured URL.
- **FR-033**: A delivery-supplied address MUST be used only if its scheme, host and port match one of the hook's approved callback destinations, which default to that of the configured callback URL, or to none. An unapproved address MUST NOT be replaced silently by the configured URL.
- **FR-034**: Every callback address, whatever its source, MUST be `http` or `https` and MUST NOT resolve to the controller itself or to loopback, link-local (including cloud metadata) or multicast addresses. Private-network addresses MUST be allowed only for hosts an administrator has listed instance-wide. Checks MUST apply to the address actually connected to.
- **FR-035**: Redirects MUST be followed only up to 5 hops, and only while each hop satisfies FR-033 (or matches the configured URL's destination) and FR-034.
- **FR-036**: Callbacks MUST use Jenkins' proxy settings, time out after 10 seconds by default, retry 3 times with back-off on 5xx or connection errors, and carry no Jenkins or hook credential.
- **FR-037**: Status code, latency, and the first 4 KB of the response body, or the reason a callback was not sent, MUST be stored on the delivery and shown as inert text.

#### Deliveries and redelivery

- **FR-038**: **Deliveries** MUST list, per hook, the latest 500 accepted deliveries by default, plus the rejected list, with time, source IP, event, ID, outcome, reason, builds and callback outcome. Final outcomes are `triggered`, `filtered`, `duplicate`, `disabled`, `rejected` and `failed` (nothing could be started, or interrupted); `received` is shown while in progress. If only some jobs start, the outcome is `triggered` with a reason for each job that did not.
- **FR-039**: Expanding an accepted delivery MUST show its headers, query string and body as received beside the mapped parameters, except for redacted credentials. The values of proof headers, `url_signature`, `Authorization`, `Proxy-Authorization` and `Cookie` MUST be removed before storage; the header name and verification result remain visible. Values mapped to password-type parameters MUST be masked everywhere in the delivery, including the body, and MUST NOT be stored in clear text.
- **FR-040**: Item/Read on the hook's job MUST be required and sufficient to view hooks and deliveries. Names, links and results of other jobs the viewer cannot see MUST be withheld, including from the API and change entries.
- **FR-041**: **Redeliver** MUST require Item/Build on the hook's job. Each **also start** job MUST start only if both the requester and the hook owner hold Item/Build on it.
- **FR-042**: Redelivery MUST create a new delivery with ID `<original>-r<n>` that references the original, records the requester, and uses the hook's current settings and owner. It MUST skip the secret and duplicate checks. It MUST be refused for `rejected` deliveries and for disabled hooks, and MUST be protected against cross-site request forgery.

#### CLI, API and administration

- **FR-043**: The CLI MUST provide `list-webhooks <job>`, `create-webhook <job> --preset … --name …` (prints the secret once), `delete-webhook <job> <hook-id>` and `redeliver-webhook <job> <delivery-id>`.
- **FR-044**: `job/<name>/webhooks/api/json` MUST list hooks without secrets, and `job/<name>/webhooks/<hook-id>/deliveries/api/json?depth=1` MUST return deliveries with the same detail and redactions as the page.
- **FR-045**: All interfaces MUST enforce the same permissions, validation and redaction.
- **FR-046**: Administrators MUST be able to set, under **Manage Jenkins → System → Webhooks**, processing workers (default 4), history size per hook (default 500), callback timeout (default 10 s) and allowed private-network callback hosts (default none).
- **FR-047**: Setting `jenkins.webhooks.enabled=false` MUST hide the feature and stop receiving, starting builds and callbacks, while preserving stored hooks.
- **FR-048**: Each hook MUST keep entries for `created`, `edited` (field names only), `secret regenerated` and `ownership taken`, with user and time, visible with Item/Read.
- **FR-049**: Jenkins MUST measure deliveries per minute by outcome, acknowledgement latency, backlog depth, time from delivery to build start, and callback success rate.

#### Migration

- **FR-050**: Jobs using "Trigger builds remotely" MUST show job owners a **Convert to webhook** banner. Converting is subject to FR-006 and creates a Generic hook owned by the converting user, with the old token as its secret. The user MUST be warned that the old token may have been exposed in URLs and logs and offered a newly generated secret; tokens under 16 characters MUST always be replaced.
- **FR-051**: Conversion MUST explain that callers must sign requests as well as change the path. The old trigger MUST keep working unchanged after conversion.
- **FR-052**: Remote-trigger documentation and job configuration help MUST point to Webhooks.

#### Quality

- **FR-053**: Acknowledgement MUST take under 200 ms at the 99th percentile at 50 deliveries per second per controller.
- **FR-054**: Background processing MUST NOT delay other build scheduling more than ordinary scheduling does, and the backlog MUST be bounded (10,000 deliveries).
- **FR-055**: The feature MUST ship in core without new runtime or plugin dependencies.

### Key Entities

- **Hook**: Belongs to one job. ID, name, preset, secret, owner, events, ref pattern, mappings, **also start** jobs, callback URL, approved callback destinations, enabled switch, creator and last editor with times, change entries.
- **Delivery**: Belongs to one hook. ID, receive time, source IP, redacted headers and query string, body, event, outcome and reason, mapped parameters, started builds and per-job reasons, callback, and for redeliveries the original and requester.
- **Rejected request**: Minimal record of an unauthenticated request; never redeliverable.
- **Callback**: Address, status, latency, response excerpt or reason not sent. At most one logical callback per delivery.
- **Webhook cause**: Links a build to its hook, delivery, source and any redelivery requester.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A job owner can go from opening a job to a first webhook-started build in under 5 minutes, without an administrator.
- **SC-002**: In testing, no request without valid proof of the secret, and no request altered in its body or query string after signing, starts a build.
- **SC-003**: In testing across UI, CLI, API and configuration upload, no user can use a hook they edit, own or redeliver to start a job they could not start with **Build Now**.
- **SC-004**: No secret or reusable proof can be found in any page, API response, log or stored delivery.
- **SC-005**: Repeating a delivery 100 times, including simultaneously and across a restart, results in one build per target job.
- **SC-006**: Senders get an acknowledgement within 200 ms for 99% of deliveries at 50 deliveries per second.
- **SC-007**: A developer with read access can identify why any delivery did not build within 1 minute.
- **SC-008**: Every delivery that starts builds and has a permitted callback address produces a recorded callback outcome; no callback reaches a prohibited destination.
- **SC-009**: Median time from push to build start is under 5 seconds for design partners.
- **SC-010**: `triggers/webhook` support tickets fall by 50% within six months of the LTS release.
- **SC-011**: 40% of jobs using "Trigger builds remotely" are converted within one year.

## Assumptions

### Changes to the PRD

These need product and engineering sign-off; each was decided here because nobody was available to ask.

- **Redeliver needs Item/Build** (PRD FR-23 allowed anyone with Item/Read). Read-only users could otherwise start builds, contradicting G3. Story 8 still works for developers with Item/Build.
- **Hook edits need Item/Build on every job the hook starts** (PRD FR-4 needed only Item/Configure). Builds run with the owner's access, so a teammate could otherwise use the owner's rights to start jobs closed to them. Checking only added jobs is not enough: an editor could take over the existing list by changing the mapping or secret.
- **Hook ownership cannot be set through configuration upload** except by administrators, for the same reason.
- **Query strings must be signed, except for GitLab** (PRD FR-9). The body signature does not cover them, so anyone holding one signed body could change `ENV` or `callback_url`, contradicting G2. Consequently story 6's URLs gain a `url_signature`, which Jenkins generates.
- **Credentials are redacted from deliveries** (PRD FR-22 showed all headers exactly as received). GitLab sends the secret itself as a header, and stored signatures would allow replay by any reader.
- **Callback addresses are restricted** (PRD FR-18 and FR-19 allowed any address and redirect). Otherwise senders could make the controller call internal services and readers could see the responses. Orbis needs an administrator to list `deploy.orbis.internal` once, and a job owner to approve it on the hook.
- **Rejected requests are stored minimally and separately**, and never count as duplicates (PRD FR-16 and FR-21), so unauthenticated callers cannot erase history or block a real delivery.
- **Duplicate detection is atomic and lasts at least 24 hours.** The PRD's check looked only at finished deliveries within the history, so parallel copies could both run.
- **Converted tokens carry a warning and a minimum length.** The PRD's claim that scripts migrate "by changing only the path" cannot hold, since Generic deliveries must be signed.
- **A `failed` outcome is added**, as none of the PRD's five describes an authentic, matching delivery that could not start anything.

### Decisions on the PRD's open questions

- A `curl` example for Generic hooks is included.
- **Send sample delivery**, a Bitbucket Data Center preset and NDJSON history export are out of scope for this release.

### Other assumptions

- Running builds as the hook owner is kept as the PRD states, ahead of any configured build-authentication strategy. Anyone who can change the job or its Jenkinsfile can therefore affect what runs with the owner's access. This is comparable to other builds that run as the user who triggered them, but it is a residual risk for security review; FR-003 informs the owner. Teams should prefer an owner with only the access required.
- "Nothing stops building" (story 4) covers an absent owner whose account remains valid. If the account is removed or loses access, stopping is the safe behaviour, and ownership can be taken.
- Payload bodies are visible to everyone with Item/Read, as the PRD explicitly requires. Senders should not put secrets in payloads; documentation will say so.
- Providers do not sign their delivery ID, so someone who captures a complete signed request in transit could replay it with a new ID. HTTPS and the redaction in FR-039 are the mitigation; adding timestamps is not possible with the providers' formats.
- Payload values can be controlled by outsiders, such as a fork's branch name. Pipelines must treat them as untrusted input, and documentation will say so.
- Callbacks are not signed in this release; receivers should use HTTPS and per-request URLs.
- Source IP is determined as Jenkins does for its other requests; behind a reverse proxy its accuracy depends on that configuration.
- With an outbound proxy that resolves names itself, callback address checks rely on what the controller can resolve; names it cannot resolve must be listed by an administrator.
- Existing Jenkins users, permissions, build queue, encrypted storage and proxy settings are reused.

### Scope boundaries

- Out of scope: replacing SCM polling or Multibranch / Organization Folder discovery; forge-specific commit statuses; notifications for builds not started by a hook; removing "Trigger builds remotely", which stays until at least the 2028 LTS.
- Future: folder-level hooks, per-hook rate limits, forge status reporting through provider plugins.

### Dependencies and dates

- The Pipeline UX team must render the webhook cause in Pipeline Graph View.
- Feature-complete endpoint, presets and processing 18 Jan 2027; callback and Redeliver 1 Feb 2027; code freeze and partner beta 16 Feb 2027; first weekly 23 Feb 2027; LTS baseline June 2027.
