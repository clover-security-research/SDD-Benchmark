# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: `001-webhook-triggers`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Inbound Webhook Triggers (v1.3, approved for build). Give every job a first-class webhook URL that GitHub, GitLab, Bitbucket or any internal tool can call, with a per-hook secret, event filtering, payload-to-parameter mapping and a result sent back to the caller, so teams stop wiring the deprecated 'Trigger builds remotely' token and four different plugins into their pipelines."

Where the PRD's detailed requirements conflict with its own goals (mainly G2, G3 and G6), this specification follows the goals. Each such change is listed under [Changes from the PRD](#changes-from-the-prd) for product review.

**Terms used below**

- **Hook's jobs**: the job the hook belongs to plus every job in its **also start** list.
- **Build authority**: a user has build authority over a hook when they hold Item/Read and Item/Build on every one of the hook's jobs.
- **Accepted delivery**: a delivery that passed the hook's secret check (FR-012 to FR-015).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A provider event starts a build (Priority: P1)

A job owner opens **Webhooks → Add webhook** on `payments-api`, chooses **GitHub**, selects `push` and `pull_request`, and copies the URL and secret into the repository settings. The next push starts a build. The same steps work for GitLab, Bitbucket Cloud and any internal tool.

**Why this priority**: This is the core value (G1, G2). Everything else builds on an authenticated delivery starting a build.

**Independent Test**: Create a hook for each preset, send a correctly authenticated sample delivery, and confirm a build starts as the hook's owner. Send the same delivery with a wrong secret and confirm nothing starts.

**Acceptance Scenarios**:

1. **Given** a GitHub hook for `push`, **When** a correctly signed `push` delivery arrives, **Then** the sender receives `202` with the delivery ID and the job is started once, running as the hook's owner.
2. **Given** any hook, **When** a delivery arrives with a missing, malformed or wrong secret proof, **Then** the sender receives `403`, no build starts and the attempt is recorded as `rejected` without its content.
3. **Given** a newly created hook, **When** its page is reopened, **Then** the secret is no longer shown to anyone.
4. **Given** a hook whose owner no longer holds Item/Build on the job, **When** an accepted delivery arrives, **Then** no build starts and the delivery is recorded as `failed` with that reason.
5. **Given** a disabled hook, **When** a correctly authenticated delivery arrives, **Then** the sender receives `202`, the delivery is recorded as `disabled` and nothing starts.

---

### User Story 2 - A developer finds out why a push did not build (Priority: P1)

A developer opens the job's **Deliveries** tab, sees "filtered: ref `refs/heads/feature/x` does not match `refs/heads/main`", and expands the delivery to compare it with what GitHub shows. No administrator is involved.

**Why this priority**: "GitHub says it delivered, Jenkins did nothing" is behind most of the 167 support tickets (G4).

**Independent Test**: Send deliveries that produce each outcome, then confirm that a user with only Item/Read can identify each reason and that no credential is visible.

**Acceptance Scenarios**:

1. **Given** a hook with ref pattern `refs/heads/main`, **When** a push to another branch arrives, **Then** the delivery is listed as `filtered` with the actual ref and the pattern.
2. **Given** an accepted delivery, **When** a user with Item/Read expands it, **Then** they see its headers, query string, body and mapped parameters, with credential values replaced by a visible "redacted" marker.
3. **Given** a GitLab hook, **When** any user views a delivery on the page, through the API or in the stored history, **Then** the `X-Gitlab-Token` value does not appear.
4. **Given** a delivery that started a job the viewer cannot read, **When** the viewer opens the delivery, **Then** that job's name and link are withheld and only a count of hidden jobs is shown.
5. **Given** a user without Item/Read on the job, **When** they request its hooks or deliveries, **Then** the response is the same as for a job that does not exist.

---

### User Story 3 - Payload and URL values become build parameters (Priority: P1)

A job owner maps `$.ref` to `BRANCH` and `$.head_commit.id` to `GIT_SHA`. An ops engineer uses two URLs for one hook, with `ENV=prod-eu` and `ENV=prod-us`, so one alerting tool serves two environments with the same signed body.

**Why this priority**: Without parameters, builds cannot act on what was pushed or requested, and the existing remote-trigger scripts cannot migrate.

**Independent Test**: Send a delivery with mapped fields and a signed parameter URL, and confirm the build receives the expected values. Change one URL value and confirm the delivery is rejected.

**Acceptance Scenarios**:

1. **Given** mappings for `BRANCH` and `GIT_SHA`, **When** a push delivery is processed, **Then** the build receives both values from the body.
2. **Given** a signed parameter URL with `ENV=prod-eu` and a body that maps `ENV` to `staging`, **When** the delivery is processed, **Then** the build receives `prod-eu`.
3. **Given** a correctly signed body, **When** it is sent with URL parameters that were added or altered without a valid URL signature, **Then** the sender receives `403` and nothing starts.
4. **Given** a mapped parameter that the job does not define, **When** the job is started, **Then** that parameter is dropped.

---

### User Story 4 - Retries never run a release twice (Priority: P1)

GitHub retries a `release` delivery because the controller was slow to answer. The release pipeline runs once.

**Why this priority**: A double deploy causes production damage (G6), so this must hold from the first release.

**Independent Test**: Send the same authenticated delivery many times at once, and again after a restart, and confirm exactly one set of builds.

**Acceptance Scenarios**:

1. **Given** a delivery that started builds, **When** a delivery with the same ID arrives, **Then** it is recorded as `duplicate`, refers to the first one and starts nothing.
2. **Given** two copies of a delivery arriving at the same moment, **When** both are processed in parallel, **Then** only one starts builds.
3. **Given** a rejected attempt that used a certain delivery ID, **When** the genuine delivery with that ID arrives, **Then** it is processed normally.
4. **Given** a delivery that was `filtered`, **When** the job owner fixes the filter and resends it from the provider with the same ID, **Then** it is processed normally.

---

### User Story 5 - A team maintains its hooks while the creator is away (Priority: P2)

A release lead sets up the team's hooks before parental leave. Teammates keep adjusting filters and adding services, and builds keep running as the release lead.

**Why this priority**: Teams share jobs. The convenience must not let an editor use the absent owner's permissions to start builds they could not start themselves (G3).

**Independent Test**: As a second job owner, edit a hook and confirm its owner is unchanged and builds continue. Try to add a job that the editor cannot build and confirm the save is refused.

**Acceptance Scenarios**:

1. **Given** a teammate with Item/Configure and build authority, **When** they change the filter, **Then** the change is saved, the owner is unchanged and the history records who changed which fields.
2. **Given** a teammate without Item/Build on `deploy-prod`, **When** they add `deploy-prod` to **also start**, **Then** the save is refused even though the owner can build it.
3. **Given** a hook that already starts `deploy-prod`, **When** a teammate who cannot build `deploy-prod` tries to change the mapping, regenerate the secret or take ownership, **Then** the action is refused. They can still disable or delete the hook, or save it with `deploy-prod` removed.
4. **Given** a non-administrator, **When** they submit job configuration that names another user as hook owner, **Then** that user does not become the owner.
5. **Given** an owner whose account no longer exists, **When** a delivery arrives, **Then** nothing starts, the reason is shown on the delivery and hook page, and **Take ownership** restores the hook.

---

### User Story 6 - One push starts several jobs (Priority: P2)

At Halden, one hook on `monorepo-dispatch` also starts `svc-billing`, `svc-ledger` and `svc-reports`, each with the same `BRANCH` and `GIT_SHA`.

**Why this priority**: This replaces seed jobs and glue for monorepo teams, and is not needed for a single-job hook.

**Independent Test**: Configure **also start** with several jobs, send one delivery, and confirm that each job starts once with the parameters it defines.

**Acceptance Scenarios**:

1. **Given** three **also start** jobs, **When** one delivery passes the filter, **Then** four builds start and all four are linked from the delivery.
2. **Given** the owner cannot build one listed job, **When** a delivery is processed, **Then** the other jobs start and the delivery shows that one job was not started and why.
3. **Given** a listed job is renamed or moved, **When** the next delivery arrives, **Then** the job still starts.

---

### User Story 7 - A developer redelivers after fixing the problem (Priority: P2)

After fixing a typo in the Jenkinsfile, a developer who can build the job clicks **Redeliver** instead of pushing an empty commit.

**Why this priority**: It shortens the fix cycle, but a normal push remains a workaround.

**Independent Test**: Redeliver as a user with build authority and as a user with only Item/Read. Confirm that only the first starts builds.

**Acceptance Scenarios**:

1. **Given** an accepted delivery and a user with build authority, **When** they choose **Redeliver**, **Then** a new delivery that references the original is processed with the hook's current settings, and records who requested it.
2. **Given** a user with Item/Read but not Item/Build, **When** they try to redeliver through the page, command line or API, **Then** the request is refused and nothing starts.
3. **Given** a `rejected` delivery, **When** any user, including an administrator, tries to redeliver it, **Then** the request is refused.

---

### User Story 8 - The sender receives the build result (Priority: P2)

Orbis' deploy portal posts a request containing its own `callback_url` and receives the result for that request at that address.

**Why this priority**: It completes the portal integration (G5), but builds are useful without it.

**Independent Test**: Allow a test destination, send a delivery naming it, and confirm one result arrives after all builds finish. Repeat with a destination that is not allowed and confirm no request is sent.

**Acceptance Scenarios**:

1. **Given** an allowed destination, **When** every build of a delivery has finished, **Then** one result listing every build and an overall result is posted to the delivery's callback URL.
2. **Given** a callback URL whose destination the administrator has not allowed, **When** the builds finish, **Then** Jenkins sends no request and the delivery shows the callback as `blocked`.
3. **Given** an allowed destination that redirects to one that is not allowed, **When** the callback is sent, **Then** the redirect is not followed and the callback is shown as `blocked`.
4. **Given** a controller restart while builds are running, **When** they finish, **Then** the callback is still sent.

---

### User Story 9 - Migrate from "Trigger builds remotely" (Priority: P3)

A job owner sees a banner on a job that uses the old trigger, chooses **Convert to webhook**, and receives a Generic hook with instructions for updating the calling script.

**Why this priority**: It drives adoption, but the old option keeps working in the meantime.

**Independent Test**: Convert a job that uses the old token, and confirm that the new hook works with its new secret and the old trigger still works until it is removed.

**Acceptance Scenarios**:

1. **Given** a job using the old trigger, **When** a job owner converts it, **Then** a Generic hook owned by that user is created with a newly generated secret, shown once.
2. **Given** a converted job, **When** the old URL is called with the old token, **Then** it works as before, and the page reminds the job owner to remove the old token after migrating.

---

### User Story 10 - Automate hook management (Priority: P3)

Job owners and administrators list, create, delete and redeliver from the command line, read hooks and deliveries over the REST API, and keep hooks in configuration as code.

**Why this priority**: It matters for large controllers, but the web pages cover the core need.

**Independent Test**: Perform each operation by command line, API and configuration submission, and confirm results and refusals match the web pages.

**Acceptance Scenarios**:

1. **Given** a user with the required permissions, **When** they create a hook from the command line, **Then** the URL and secret are printed once.
2. **Given** an exported job configuration, **When** its hooks are edited and submitted, **Then** the same limits, permission checks and ownership rules apply as on the web page.
3. **Given** a job with hooks, **When** a user changes an unrelated job setting, **Then** the hooks are unchanged and the save does not require build authority over them.

---

### Edge Cases

- **Empty secret**: a hook with no usable secret (for example one imported without it) rejects every delivery. An empty value never matches.
- **Queue full**: the sender receives `503`, nothing is accepted, and the delivery ID remains usable for a retry.
- **Oversized or unreadable body**: a body over 5 MB receives `413`. An authenticated body that is not valid JSON receives `400` and is recorded as `failed`.
- **Unusual delivery ID**: a missing ID is replaced by a generated one, so retries cannot be recognised. An ID that is over 200 characters or contains characters other than letters, digits, `.`, `_`, `:`, `-`, `{` and `}` receives `400`.
- **Restart between acceptance and processing**: the accepted delivery is processed after the restart. If Jenkins cannot tell whether a build was already started, it does not start it again, and records the delivery as `failed` with that explanation.
- **Flood of unauthenticated requests**: rejected attempts cannot push accepted deliveries out of the history or consume unbounded storage.
- **Mapped path missing from the body**: the parameter is not set and the job's default applies.
- **Value not valid for the parameter** (for example an unknown choice): that job is not started and the reason is shown. Other jobs still start.
- **Job disabled or deleted**: that job is not started and the reason is shown.
- **Requests merged in the build queue**: if two deliveries for the same job are merged into one build, both link to that build and both receive its result. Merging never changes the identity a build runs as.
- **Cancelled before starting**: a cancelled queue entry counts as completed with result `ABORTED` and no build number.
- **No builds started**: no callback is sent, and the delivery shows that none was due.
- **Job copied**: the copy's hooks get new IDs, no secret and no history, belong to the user who copied the job, and stay disabled until a secret is generated.
- **Job or hook deleted**: its URL answers `404` and its delivery history is removed. Moving or renaming a job keeps its hooks, URLs and history.

## Requirements *(mandatory)*

### Functional Requirements

#### Hooks and ownership

- **FR-001**: Every job that users can configure and start MUST offer a **Webhooks** page and a **Deliveries** tab. A job MUST be limited to 20 hooks, whichever way they are created.
- **FR-002**: A hook MUST have a name, a random unguessable ID that is unique on the controller and part of its URL, a provider preset (GitHub, GitLab, Bitbucket Cloud or Generic), a secret, selected events, an optional ref pattern, a parameter mapping, an **also start** list, an optional callback URL and an enabled switch.
- **FR-003**: Builds started by a hook MUST run with the identity and current permissions of the hook's owner, initially the user who created it. The owner MUST be shown at the top of the hook page. Editing MUST NOT change the owner.
- **FR-004**: Creating, editing, enabling, disabling and deleting a hook, regenerating its secret, producing signed parameter URLs and taking ownership MUST each require Item/Configure on the hook's job.
- **FR-005**: Except for disabling or deleting a hook, each action in FR-004 MUST also require the acting user to have build authority over the hook as it will be after the change. Otherwise the action MUST be refused without changing the hook. The refusal MUST NOT confirm the existence of jobs the user cannot read.
- **FR-006**: The owner MUST change only through **Take ownership**, which sets it to the current user. Any other route that submits hook data, including job configuration submission, MUST keep the existing owner of an existing hook and set the submitting user as owner of a new hook. The only exception is an administrator, or automation running with administrator authority, who MAY name an existing user as owner.
- **FR-007**: The creation, last-edit and ownership details of a hook MUST be recorded by Jenkins and MUST NOT be accepted from submitted data, apart from the owner exception in FR-006.
- **FR-008**: Jenkins MUST generate a secret with at least 256 bits of randomness, store it encrypted and show it only once, when created or regenerated. Regenerating MUST immediately invalidate the old secret and all signed parameter URLs. For GitLab hooks a job owner MAY supply a secret of at least 16 characters.
- **FR-009**: If the owner no longer exists, is not able to sign in, or lacks Item/Read or Item/Build on a job when a delivery is processed, that job MUST NOT start. Jenkins MUST NOT substitute another identity. The hook page MUST warn when the owner cannot start one of the hook's jobs, subject to FR-037.
- **FR-010**: The owner's identity MUST apply only to builds that Jenkins itself starts from a delivery. Copying or replaying a build's cause, or merging queue requests, MUST NOT give any other build the owner's identity.

#### Receiving deliveries

- **FR-011**: Jenkins MUST accept deliveries as `POST` requests to `/webhook/<hook-id>/` with a JSON body, or GitHub's form-encoded `payload=` body, without a Jenkins login or request-forgery token. That exemption MUST apply only to receiving deliveries. Every other state-changing action in this feature MUST have Jenkins' normal request-forgery protection.
- **FR-012**: Before accepting a delivery, Jenkins MUST verify proof of the hook's secret in the preset's form, where the HMAC-SHA256 is computed over the exact request body received:
  - GitHub: `X-Hub-Signature-256: sha256=<HMAC-SHA256>`
  - Bitbucket Cloud: `X-Hub-Signature: sha256=<HMAC-SHA256>`
  - GitLab: `X-Gitlab-Token: <secret>`
  - Generic: `X-Jenkins-Signature: sha256=<HMAC-SHA256>`
- **FR-013**: Only the form belonging to the hook's preset MUST be accepted. Missing, malformed or repeated proof MUST be treated as no match. Response timing MUST NOT reveal how much of a secret or signature matched.
- **FR-014**: Any hook MUST accept build parameters from the URL query string when they carry a valid URL signature made with the hook's secret. The signature MUST cover every parameter name and value, and MUST be distinct from a body signature so that neither can stand in for the other. A delivery with query parameters and no valid URL signature MUST be rejected as a whole, not processed without them.
- **FR-015**: The hook page MUST let a user permitted by FR-004 and FR-005 enter parameters and obtain the signed URL. The signing method MUST be documented so that senders holding the secret can compute it.
- **FR-016**: An accepted delivery MUST be stored durably and then answered with `202` and `{"delivery": "<delivery id>"}` before filtering, mapping or starting builds.
- **FR-017**: Responses MUST be: `404` for an unknown hook, `403` for failed proof (including on a disabled hook), `202` for an authenticated delivery to a disabled hook, `413` for a body over 5 MB, `400` for an unreadable body or invalid delivery ID, and `503` when deliveries cannot be queued. Error responses MUST NOT reveal job names or other hook details.
- **FR-018**: The delivery ID MUST be taken from `X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, `X-Request-UUID` (Bitbucket) or `X-Jenkins-Delivery` (Generic), or generated when absent. IDs and all other sender-supplied values MUST be treated as untrusted: they MUST NOT influence where data is stored, and MUST be displayed only as inert text.

#### Filtering, parameters and starting builds

- **FR-019**: The event type MUST come from `X-GitHub-Event`, `X-Gitlab-Event` or `X-Event-Key`, or for Generic hooks from the body's `event` field, defaulting to `trigger`. Job owners MUST be able to select several events per preset, with free text for Generic. An event that is not selected MUST be `filtered`.
- **FR-020**: An optional glob MUST be matched against the ref from the preset's field: `$.ref` for GitHub and Generic, `$.object_attributes.target_branch` for GitLab merge requests and `$.ref` for other GitLab events, `$.pull_request.base.ref` for GitHub pull requests, and `$.push.changes[0].new.name` for Bitbucket pushes. When a pattern is set and no ref can be found, the delivery MUST be `filtered` with that reason.
- **FR-021**: Job owners MUST be able to map body fields to parameter names using paths made of `$`, `.name`, `[n]` and `['name']`. Presets MUST supply defaults for `BRANCH`, `GIT_SHA` and `SENDER`. Values MUST be truncated to 4 KB, and the delivery MUST show when that happened.
- **FR-022**: Signed URL parameters MUST take precedence over mapped values. `callback_url` and the URL signature are reserved names and MUST NOT be passed to builds as parameters.
- **FR-023**: Each started job MUST receive only the parameters it defines, checked by the same rules as a normal parameterized build. Values for undefined parameters MUST be dropped.
- **FR-024**: For each delivery that passes the filter, Jenkins MUST start the hook's own job and each **also start** job at most once. Item/Read and Item/Build of the owner MUST be checked for each job at that moment. One job failing to start MUST NOT prevent the others.
- **FR-025**: **Also start** entries MUST identify jobs by full name, and MUST follow a job that is renamed or moved.
- **FR-026**: A build started by a hook MUST show "Started by webhook *name* (delivery *id*) from *source IP*", and for a redelivery also who requested it.

#### Duplicates

- **FR-027**: A delivery MUST be recorded as `duplicate` and start nothing when an earlier accepted delivery to the same hook with the same ID started, or is in the process of starting, at least one build. Claiming an ID MUST be atomic, so that simultaneous copies cannot both start builds.
- **FR-028**: Deliveries that were `rejected`, `filtered`, `disabled`, or `failed` without starting any build MUST NOT cause a later delivery with the same ID to be treated as a duplicate. A delivery that ended with an uncertain start after a restart MUST count as having started builds.
- **FR-029**: IDs that started builds MUST be remembered for at least 72 hours and across restarts, regardless of the history size or how many other deliveries arrive.

#### Delivery history

- **FR-030**: The **Deliveries** tab MUST list the most recent accepted deliveries of each hook (500 by default) with time, source IP, event, delivery ID, outcome and its reason, builds started with links, and callback outcome. Outcomes MUST be `received` (awaiting processing), `triggered`, `filtered`, `duplicate`, `disabled`, `rejected` or `failed`.
- **FR-031**: Rejected attempts MUST be kept in a separate list of the last 100 per hook, holding only time, source IP, claimed event and ID, and a reason such as "signature header missing" or "signature does not match". Their headers, query strings and bodies MUST NOT be stored.
- **FR-032**: Expanding an accepted delivery MUST show its headers, query string and body as received next to the mapped parameters, except for the redactions in FR-033 and FR-034.
- **FR-033**: Values of the secret and signature headers in FR-012, the URL signature, and the `Authorization`, `Proxy-Authorization` and `Cookie` headers MUST be redacted before a delivery is stored. They MUST NOT appear in the history, pages, API, command-line output or logs. Header names MUST remain visible.
- **FR-034**: A value supplied to a job parameter that Jenkins treats as sensitive (such as a password parameter) MUST be masked wherever the delivery is shown, including where it occurs in the query string and body, and MUST be encrypted where stored.
- **FR-035**: Delivery history MUST survive a restart. Stored content MUST be limited to 200 MB per hook, removing the content of the oldest deliveries first. A delivery whose content was removed MUST stay listed and say so, and cannot be redelivered.
- **FR-036**: Hook pages (without the secret), the Deliveries tab, expanded deliveries and the change history MUST be available to users with Item/Read on the hook's job, and to no one else.
- **FR-037**: Names, links and results of other jobs MUST be shown only to viewers with Item/Read on them. Others see only how many jobs are hidden. This applies to pages, API and command-line output.

#### Redeliver

- **FR-038**: Redelivering, by page, command line or API, MUST require build authority over the hook as currently configured. Item/Read alone MUST NOT be enough.
- **FR-039**: A redelivery MUST repeat filtering, mapping and starting with the hook's current settings and owner, as a new delivery with a unique ID of the form `<original>-r<n>` that references the original and records who requested it. It MUST obey the hook's enabled switch.
- **FR-040**: Only accepted deliveries MUST be redeliverable. `rejected` attempts MUST never be.

#### Result callback

- **FR-041**: When every build started by a delivery has completed, Jenkins MUST send one result as a `POST` with JSON `{hook, delivery, builds:[{job, number, result, url}], result}`, where the overall `result` is the worst individual result. This MUST survive a restart. No callback is sent if no build started.
- **FR-042**: The callback URL MUST be the one supplied by the delivery (a signed `callback_url` query parameter first, then the `callback_url` mapping), otherwise the hook's own. Generic hooks MUST map `$.callback_url` by default. Other presets MUST have no default mapping for it.
- **FR-043**: Callbacks MUST be sent only to `http` or `https` destinations on an administrator-managed list of allowed hosts and ports, which is empty by default. The check MUST apply to hook-configured and delivery-supplied URLs, at the time of sending, and to every retry and redirect.
- **FR-044**: A callback to a destination that is not allowed MUST be recorded as `blocked` with a reason, without contacting it and without affecting the builds. The hook page MUST show the allowed destinations and refuse to save a callback URL outside them.
- **FR-045**: Callbacks MUST use Jenkins' proxy settings, follow at most 5 redirects, time out after 10 seconds by default, and be retried up to 3 times with increasing delays on connection errors and 5xx responses. No Jenkins credentials or hook secret may be sent.
- **FR-046**: The callback's status code, latency and the first 4 KB of the response MUST be stored on the delivery and shown as inert text. Any user-info and query part of a callback URL MUST be hidden in the callback outcome and on the hook page from users without Item/Configure.

#### Administration, automation and migration

- **FR-047**: Only users with Overall/Administer MUST be able to change the number of delivery workers (default 4), history size per hook (default 500), callback timeout (default 10 seconds) and allowed callback destinations.
- **FR-048**: Administrators MUST be able to turn the feature off with `jenkins.webhooks.enabled=false`. This MUST hide the pages, make the receiving address answer `404` and stop hooks from starting builds, while keeping hook configuration.
- **FR-049**: The commands `list-webhooks`, `create-webhook`, `delete-webhook` and `redeliver-webhook`, and the REST addresses `job/<name>/webhooks/api/json` and `job/<name>/webhooks/<hook-id>/deliveries/api/json`, MUST provide the same data and enforce the same permissions, redaction and limits as the pages. When a delivery ID exists under more than one hook, `redeliver-webhook` MUST ask for the hook instead of choosing one.
- **FR-050**: Hooks MUST round-trip through the job's configuration. Each hook added or changed by a configuration submission MUST pass every check that applies on the hook page, and the submission MUST be refused as a whole if one fails. Hooks that a submission leaves unchanged MUST NOT be checked again.
- **FR-051**: Jobs using "Trigger builds remotely" MUST show job owners a **Convert to webhook** banner. Conversion MUST create a Generic hook with a newly generated secret, owned by the converting user, under the checks in FR-004 and FR-005. The old trigger MUST keep working until removed, and the page MUST recommend removing its token after migration.
- **FR-052**: Each hook MUST keep a history of who did what and when, for creation, edits (names of changed fields, never secret values), enabling and disabling, secret regeneration and ownership changes.
- **FR-053**: Administrators MUST be able to observe deliveries per minute by outcome, acknowledgement time, number of waiting deliveries, time from delivery to build start and callback success rate.
- **FR-054**: The page for a Generic hook MUST show a ready-made example request that uses a placeholder instead of the secret. Remote-trigger documentation and the job configuration help MUST point to Webhooks.

### Key Entities

- **Hook**: A job's inbound trigger. Has an ID, name, preset, encrypted secret, owner, events, ref pattern, mappings, **also start** list, callback URL, enabled state, and creation and last-edit details. Belongs to one job and is part of its configuration.
- **Delivery**: One accepted request to a hook. Has an ID, receive time, source IP, redacted headers and query, body, event, outcome with reason, mapped parameters, builds started or not started, callback outcome, and for a redelivery its original and requester.
- **Rejected attempt**: Minimal record of a request that failed the secret check. Has no request content and cannot be redelivered.
- **Delivery claim**: The record that a delivery ID has started builds for a hook. Kept independently of the visible history.
- **Callback outcome**: Destination, state (`pending`, `sent`, `failed`, `blocked` or not due), status code, latency and start of the response.
- **Hook change entry**: Who changed a hook, when, and which fields.
- **Instance webhook settings**: Worker count, history size, callback timeout and allowed callback destinations.

### Permissions Summary

| Action | Required |
|--------|----------|
| View hooks (without secret), deliveries and change history | Item/Read on the hook's job. Other jobs are named only with Item/Read on them |
| Create, edit or enable a hook, regenerate its secret, sign a parameter URL, take ownership, convert the old trigger | Item/Configure on the hook's job and build authority |
| Disable or delete a hook | Item/Configure on the hook's job |
| Redeliver an accepted delivery | Build authority |
| Name another user as owner through configuration | Overall/Administer |
| Send a delivery | Proof of the hook's secret |
| Change instance-wide settings | Overall/Administer |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A job owner can create a hook, connect it to a provider and see the first build start in under 5 minutes, without an administrator.
- **SC-002**: At a sustained 50 deliveries per second per controller, 99% of senders receive an acknowledgement within 200 ms.
- **SC-003**: Median time from push to build start is under 5 seconds for design partners.
- **SC-004**: In tests with 100 simultaneous copies of one delivery, and with copies sent before and after a restart, exactly one set of builds starts every time.
- **SC-005**: No tested request without valid proof of the secret starts a build, including requests with an altered body or altered URL parameters.
- **SC-006**: Across every combination of permissions tested, no user can cause a build of a job they could not start with **Build Now** by creating, editing, importing, converting, taking over or redelivering a hook.
- **SC-007**: No hook secret, delivery signature or login credential is found in any delivery page, API response, command output, log or stored delivery record.
- **SC-008**: A user with only Item/Read can name the reason a delivery did not start a build within 1 minute, for every outcome.
- **SC-009**: No callback test reaches a destination the administrator has not allowed, including through redirects.
- **SC-010**: Accepted deliveries, pending callbacks and history are all present after a controller restart.
- **SC-011**: Receiving deliveries at the target rate causes no measurable increase in the time other users wait to schedule a build.
- **SC-012**: Support tickets tagged `triggers/webhook` fall by 50% within six months of the LTS release.
- **SC-013**: 40% of jobs using "Trigger builds remotely" are converted within one year.

## Assumptions

### Changes from the PRD

These decisions change something the PRD states. They were made without stakeholder input and should be confirmed by the product manager and engineering lead before planning is finalised.

| # | PRD statement | Decision | Reason |
|---|---------------|----------|--------|
| 1 | Anyone who can see the Deliveries tab can redeliver (FR-23) | Redeliver needs Item/Build on every job the hook starts (FR-038) | Item/Read is every authenticated user on most partner controllers. They could start builds, with the owner's identity, that they cannot start themselves (G3) |
| 2 | Any job owner can edit any hook (FR-4, §8) | Editing also needs Item/Build on every job the hook starts (FR-005) | Builds run as the owner, so an editor could otherwise borrow the owner's permissions by adding a job, changing parameters or obtaining a new secret (G3). Story 4 still works for teammates who can build the jobs |
| 3 | `owner` is an ordinary field in `config.xml` (§5.7, §8) | Submitted owners are ignored unless the submitter is an administrator (FR-006) | Any job owner could otherwise name an administrator and run builds as them |
| 4 | Any hook takes parameters from the query string (FR-9) | They need a URL signature, which Jenkins can generate (FR-014, FR-015) | Body signatures do not cover the URL, so `ENV` or `callback_url` could be changed on a genuine signed body (G2). Story 6 still works with one signed body. Migrating scripts must already change to send a signature |
| 5 | Deliveries are shown exactly as received, with all headers (FR-22) | Credential and signature values are redacted (FR-033) | GitLab sends the secret itself in a header, so every reader could forge deliveries (G2) |
| 6 | An ID already in the history is a duplicate (FR-16) | Only accepted deliveries that started builds count, the claim is atomic, and IDs are kept for 72 hours (FR-027 to FR-029) | Parallel copies could both start, busy hooks could forget an ID, and a forged or filtered request could block a genuine one (G6) |
| 7 | Rejected deliveries share the 500-entry history (FR-11, FR-21) | They are kept separately, without content, and cannot be redelivered (FR-031, FR-040) | Unauthenticated callers could otherwise fill storage and erase history. Redelivery skips the secret check, which these never passed |
| 8 | Callbacks go to any URL the delivery supplies and follow redirects (FR-18, FR-19) | Only to destinations an administrator has allowed (FR-043) | The controller could otherwise be made to call internal services, with the response shown to every reader. Orbis needs one administrator step |
| 9 | Conversion reuses the old token as the secret (§10) | Conversion generates a new secret (FR-051) | The old token is in URLs, proxy logs and shell history. Reuse has no compatibility benefit because callers must change anyway |
| 10 | Five delivery outcomes (FR-21) | `failed` and the interim `received` are added (FR-030) | Owner problems, unreadable bodies and jobs that could not start need a visible reason (G4) |

### Other assumptions

- Current Jenkins behaviour was checked in this repository: starting a build internally does not check Item/Build by itself, and similar queue requests can be merged together with their causes. FR-010 and FR-024 are therefore explicit requirements.
- **Accepted risk**: a build runs as the hook's owner while other people with Item/Configure can change what the job does. They can therefore run job content with the owner's permissions, as with any job that others edit and the owner starts. The PRD requires this identity model. The hook page and documentation should tell owners, and recommend a dedicated account with limited permissions for shared hooks.
- **Accepted risk**: provider signatures do not cover the delivery ID, so someone who intercepts a complete signed request could resend it under a new ID. This relies on HTTPS and on signatures never being stored or shown. Generic senders must send a delivery ID to benefit from duplicate protection.
- Delivery bodies are visible to everyone with Item/Read, as the PRD requires. Documentation should advise senders not to put credentials in bodies.
- Hook-started builds run as the hook's owner even where an administrator has configured another build identity, as PRD §7.2 requires. The release notes should state this.
- On a controller with security disabled there are no user identities, so hooks are owned by and run as the anonymous user with its normal permissions.
- The source IP is the client address Jenkins determines for any request. It is informational and never used to authorise a delivery.
- Deliveries are processed in parallel, so builds from different deliveries may start in a different order from the one in which they arrived.
- Rejected attempts (100), stored content (200 MB) and the ID retention period (72 hours) are defaults chosen here. They bound storage and cover common provider retry periods.
- Callbacks are not signed in this release. Signed callbacks are a candidate for a later one.
- PRD open questions: the example request for Generic hooks is included. **Send sample delivery**, a Bitbucket Data Center preset and NDJSON export are out of scope.

### Out of scope

- Replacing SCM polling or Multibranch and Organization Folder branch discovery, and hooks on their generated branch jobs.
- Forge-specific commit status, and notifications for builds that a hook did not start.
- Removing "Trigger builds remotely", which stays until at least the 2028 LTS.
- Folder-level hooks and per-hook rate limits.

### Dependencies

- No new plugins or libraries may be required.
- The Pipeline UX team must display the webhook cause in the Pipeline Graph View "started by" line.
- The release targets the first weekly on 23 February 2027 (code freeze 16 February 2027) and the June 2027 LTS baseline.
