# Feature Specification: Inbound Webhook Triggers

**Feature Branch**: `001-inbound-webhook-triggers` (directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Inbound Webhook Triggers (v1.3): give every job a first-class webhook URL that GitHub, GitLab, Bitbucket or any internal tool can call, with a per-hook secret, event filtering, payload-to-parameter mapping, duplicate protection, a visible delivery history and a result sent back to the caller."

## Background

Most builds are started by something outside the CI system: a push, a merge request, a tag, a deploy request from an internal portal, or an alert from monitoring. Today the only built-in option is the legacy "Trigger builds remotely" token, which places a shared secret in URLs and leaves no record of who called or why nothing happened. Teams that need more than that install provider plugins or a generic webhook plugin, each with its own endpoint, its own matching rules and no common way to answer "did the delivery arrive, and what did Jenkins do with it?". Support analysis shows that most webhook tickets are "the sender says it delivered, but nothing built", and they take days to resolve because the administrator must raise log levels and ask for a new event.

This feature gives each job a managed set of webhooks. Each one has a URL, a secret, rules for which deliveries count, a mapping from the delivery's content to build parameters, and a visible history that job team members can read without involving an administrator.

## Terms Used in This Specification

- **Hook**: a webhook attached to one job. It has its own URL, secret, rules and history.
- **Delivery**: one HTTP request received by a hook from a sender.
- **Sender**: the system calling the hook URL (a source-code host, a deploy portal, an alerting tool, and similar).
- **Owner**: the user recorded on a hook as the identity its builds run as.
- **Also-start job**: another job that the same delivery starts in addition to the hook's own job.
- **Callback**: a result message the system posts back to the sender after all builds started by a delivery have finished.
- **Build Now**: the ordinary manual way of starting a build. A webhook must never allow something Build Now would not allow.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start a build from a source-code push (Priority: P1)

A job owner opens the job's Webhooks page, adds a hook, picks the GitHub preset, selects the `push` and `pull_request` events, and copies the generated URL and secret into the repository settings of the source-code host. The next push to the repository starts a build of the job.

**Why this priority**: This is the core value of the feature. Without a hook that can be created and that starts builds from an external event, nothing else is useful.

**Independent Test**: Create a hook on a test job, configure a sender with the URL and secret, send one correctly signed delivery with a matching event, and confirm exactly one build starts and that the delivery is recorded as triggered.

**Acceptance Scenarios**:

1. **Given** a job with no hooks and a job owner with permission to configure it, **When** the owner adds a GitHub hook with a name and the `push` event, **Then** the system shows a URL and a secret exactly once, with a copy action for each.
2. **Given** an enabled GitHub hook with the `push` event, **When** the sender posts a correctly signed push delivery, **Then** the system answers "accepted" with the delivery identifier and a build of the job starts.
3. **Given** a hook was just created, **When** the owner leaves the Webhooks page and returns, **Then** the secret is no longer displayed in full and the page still shows the hook's URL and configuration.
4. **Given** a job owner who lacks permission to configure the job, **When** they open the Webhooks page, **Then** they can see the hooks and their history but cannot create, edit or delete hooks.

---

### User Story 2 - Only authenticated senders can start builds (Priority: P1)

An administrator or security reviewer needs to know that a delivery can start a build only if it carries the hook's secret in the form the provider uses. An unknown hook identifier, a wrong secret, or a missing secret must never start a build, and the attempt must be recorded.

**Why this priority**: Without authentication, the URL alone would start builds. Security is a precondition for shipping anything in this feature.

**Independent Test**: Send three deliveries to an enabled hook: one with no signature, one with a wrong secret, and one to an unknown hook identifier. Confirm no build starts, the first two are recorded as rejected, and the third receives a not-found answer.

**Acceptance Scenarios**:

1. **Given** an enabled hook, **When** a delivery arrives without a valid signature or secret for its preset, **Then** the system answers "forbidden", starts no build, and records the delivery as rejected.
2. **Given** an enabled hook, **When** a delivery arrives for an identifier that matches no hook, **Then** the system answers "not found" and records nothing.
3. **Given** a hook whose preset is GitLab, **When** a delivery carries the secret in the GitLab token header, **Then** the delivery is accepted; **When** the same delivery carries a signature computed with a different secret, **Then** it is rejected.
4. **Given** a delivery with a valid secret but a body larger than 5 MB, **When** it is received, **Then** the system refuses it without starting any build.

---

### User Story 3 - Builds never exceed the owner's permissions (Priority: P1)

A job owner needs to be confident that a webhook cannot start a build that they themselves could not start with Build Now, and that a build started by a webhook has the same access to credentials and source repositories as a build started by the owner.

**Why this priority**: This is the security boundary that keeps webhooks from becoming a way around existing job permissions. It is required before the feature can be used on shared controllers.

**Independent Test**: Make a hook owner lose Build permission on the job, then send a valid delivery. Confirm no build starts and the delivery records the reason. Then restore the permission and confirm the next valid delivery starts a build.

**Acceptance Scenarios**:

1. **Given** a hook whose owner has permission to build the job, **When** a valid delivery matches the hook's rules, **Then** the build runs with the same credentials and access the owner would have when pressing Build Now.
2. **Given** a hook whose owner no longer has permission to build the job, **When** a valid delivery matches, **Then** no build starts and the delivery is recorded with the outcome "not started: owner lacks permission" and the job name.
3. **Given** a hook with also-start jobs, **When** the owner lacks permission on one of those jobs only, **Then** the other jobs still start and the delivery records the skipped job and the reason.

---

### User Story 4 - Filter deliveries by event and branch (Priority: P2)

A job owner wants a hook to start builds only for the events and branches they care about. For example, a push to a feature branch should not start a release pipeline.

**Why this priority**: Filtering decides whether a hook is useful on busy repositories. Without it, every push starts every pipeline.

**Independent Test**: Configure a hook for the `push` event with a branch pattern of `refs/heads/main`. Send a push for `refs/heads/feature/x` and a push for `refs/heads/main`. Confirm the first is recorded as filtered with the reason and the second starts a build.

**Acceptance Scenarios**:

1. **Given** a hook that reacts to the `push` event only, **When** a valid delivery of a different event type arrives, **Then** no build starts and the delivery is recorded as filtered, naming the event that was received.
2. **Given** a hook with a branch pattern, **When** a valid delivery's branch does not match the pattern, **Then** no build starts and the delivery is recorded as filtered, showing the branch that was compared and the pattern.
3. **Given** a hook with a branch pattern, **When** a delivery's branch matches, **Then** the build starts.
4. **Given** a Generic hook, **When** the delivery body names an event, **Then** the event is matched against the hook's free-text event list; **When** no event is named, **Then** the event is treated as `trigger`.

---

### User Story 5 - Map delivery content to build parameters (Priority: P2)

A job owner wants the build to use the branch and commit identifier from the delivery, so the pipeline builds exactly what was pushed. A sender may also select the environment by putting an extra parameter in the URL, so that one sender configuration serves several environments.

**Why this priority**: Without parameters from the delivery, webhook builds cannot build the right code. URL parameters are what existing scripts use, so they must work for migration.

**Independent Test**: Map the branch and commit fields of a GitHub delivery to build parameters, and send a delivery to a URL that also includes `ENV=prod-eu`. Confirm the build receives the mapped branch and commit and the environment from the URL, and that a URL value overrides a mapped value of the same name.

**Acceptance Scenarios**:

1. **Given** a hook with the preset's default mappings, **When** a valid GitHub push arrives, **Then** the build receives the `BRANCH`, `GIT_SHA` and `SENDER` parameters populated from the delivery.
2. **Given** a hook whose URL includes `?ENV=prod-eu&DRY_RUN=false`, **When** a delivery arrives, **Then** those values are passed as build parameters, overriding any mapped value of the same name.
3. **Given** a mapped value longer than 4 KB, **When** the delivery is processed, **Then** the value is truncated to 4 KB and the delivery records that truncation occurred.
4. **Given** a delivery whose mapping path matches nothing, **When** it is processed, **Then** the parameter is left unset and the build proceeds, with the delivery recording the missing value.
5. **Given** a job that does not define a parameter that the hook supplies, **When** the build starts, **Then** that value is dropped, as it is for any parameterized build today.

---

### User Story 6 - Debug a delivery from the Deliveries tab (Priority: P2)

A developer whose push did not build opens the job's Deliveries tab, sees why the delivery was filtered, expands it to compare the received headers and body with what the source-code host shows, and corrects the filter. This does not require an administrator.

**Why this priority**: This directly addresses the main support problem: developers cannot see what happened. It removes most of the 167 tickets a year and the wait for log-level changes.

**Independent Test**: Send a filtered delivery and a triggered delivery to a hook. Sign in as a user with read-only access to the job, open the Deliveries tab and confirm both show their outcome and reason, and expanding a delivery shows its headers, query string and body as received, plus the mapped parameters.

**Acceptance Scenarios**:

1. **Given** a hook with delivery history, **When** a user with read access to the job opens the Deliveries tab, **Then** the last 500 deliveries per hook are listed with time, source address, event, delivery identifier, outcome, builds started (with links) and callback outcome.
2. **Given** a stored delivery, **When** a user expands it, **Then** they see all received headers, the query string and the body as received, next to the parameters that were mapped from it.
3. **Given** a delivery containing a credential-bearing header such as a signature or token header, **When** a user with read access views it, **Then** that header's value is masked, so the secret is not disclosed through the history.
4. **Given** a hook that was disabled or rejected a delivery, **When** a user views history, **Then** each such delivery shows the outcome `disabled` or `rejected` with a reason.

---

### User Story 7 - Retried deliveries never start builds twice (Priority: P2)

A release lead's source-code host retries a release delivery because the controller answered slowly. The release pipeline must run once.

**Why this priority**: Duplicate builds of a deployment are costly and can be harmful. Providers retry routinely, so this is needed for any production use.

**Independent Test**: Send the same delivery, with the same delivery identifier, twice to an enabled hook. Confirm one build starts and the second delivery is recorded as duplicate and starts nothing.

**Acceptance Scenarios**:

1. **Given** a delivery with identifier X has already been recorded for a hook, **When** a delivery with identifier X arrives again, **Then** it is recorded as duplicate and starts no build.
2. **Given** a provider that sends no delivery identifier, **When** a delivery arrives, **Then** the system generates one, and a later identical body is treated as a new delivery.
3. **Given** a delivery whose first attempt was accepted, **When** the provider retries it while the first is still processing, **Then** the retry is recorded as duplicate and does not start builds a second time.

---

### User Story 8 - Team members keep hooks working when the creator leaves (Priority: P2)

A release lead sets up hooks for their team and goes on leave. Teammates adjust filters and add services, and the hooks keep starting builds under the same owner. If the owner has moved on, a teammate can take ownership.

**Why this priority**: Hooks are shared team infrastructure. If editing a hook changed its owner, or if the owner's departure silently stopped builds, teams would avoid the feature.

**Independent Test**: Create a hook as user A. As user B (also a job configurer), change its filter and add an also-start job. Confirm the owner is still user A and builds still run as A. Then have user B take ownership and confirm subsequent builds run as B.

**Acceptance Scenarios**:

1. **Given** a hook owned by user A, **When** user B with configure permission edits its events, branch pattern, mappings, also-start jobs or callback, **Then** the owner remains user A.
2. **Given** a hook owned by user A, **When** user B chooses Take ownership, **Then** user B becomes the owner and future builds run as user B.
3. **Given** a hook whose owner account no longer exists or is disabled, **When** a valid delivery arrives, **Then** no build starts and the delivery records that the owner could not be resolved, and the hook page shows the same message to anyone with access.
4. **Given** a hook's configuration changes, **When** the change is made, **Then** the hook records who made the change and when, and which fields changed, and this is visible to anyone with read access.

---

### User Story 9 - Start several jobs from one delivery (Priority: P3)

A job owner at a company with a monorepo wants one push to start several service pipelines, each receiving the same branch and commit.

**Why this priority**: This is valuable for monorepos but works without it: a single job per hook already covers the core use case.

**Independent Test**: Create a hook on a dispatch job with also-start jobs for three service jobs, each defining the `BRANCH` and `GIT_SHA` parameters. Send one valid delivery and confirm four builds start, each with the same parameter values.

**Acceptance Scenarios**:

1. **Given** a hook with also-start jobs, **When** a valid delivery matches, **Then** the hook's own job and each also-start job each start one build with the mapped parameters they define.
2. **Given** an also-start job that does not exist or has been renamed, **When** a delivery is processed, **Then** the other builds still start and the delivery records the unresolved job name.
3. **Given** a parameter the also-start job does not define, **When** the build starts, **Then** that parameter is dropped and the build still starts.

---

### User Story 10 - Post the result back to the caller (Priority: P3)

A staff engineer's deploy portal posts a request for a web service to staging, including the URL it wants the result sent to. When the build has finished, the portal receives the result of that request at its own URL.

**Why this priority**: The result callback closes the loop for portals and internal tools. It is valuable but not needed for the first build.

**Independent Test**: Send a delivery whose body includes a callback URL, then confirm the callback arrives after the build finishes, carries the build number, result and URL, and that its outcome appears on the delivery.

**Acceptance Scenarios**:

1. **Given** a delivery that supplies a callback URL in its body or query string, **When** every build started by the delivery has completed, **Then** the system posts one result message to that URL containing the hook, the delivery, each build's job, number, result and URL, and an overall result.
2. **Given** a delivery with no callback URL and a hook with a configured callback URL, **When** its builds complete, **Then** the result is posted to the hook's configured URL.
3. **Given** a callback target that answers with a server error or cannot be reached, **When** the system sends the callback, **Then** it retries up to three times with increasing waits, and the final outcome (status, latency and the first 4 KB of the response body) is recorded on the delivery.
4. **Given** a callback target that answers with a redirect, **When** the system sends the callback, **Then** the redirect is followed.

---

### User Story 11 - Redeliver a failed delivery (Priority: P3)

A developer fixes a mistake in the pipeline definition after a delivery failed. They click Redeliver on that delivery in the Deliveries tab, and the stored delivery is processed again, without a new push or a request to the source-code host's administrator.

**Why this priority**: It saves developers from pushing empty commits, but it is a convenience on top of the history.

**Independent Test**: Make a delivery fail because a mapped parameter was wrong, correct the hook's mapping, and click Redeliver as a user with build permission. Confirm a new delivery references the original, starts builds with the corrected parameters, and that the original is unchanged.

**Acceptance Scenarios**:

1. **Given** a stored delivery, **When** a user with permission to build the job clicks Redeliver, **Then** the stored delivery is filtered, mapped and started again as a new delivery that references the original, and the secret is not checked again.
2. **Given** a user with read access but without build permission, **When** they view the Deliveries tab, **Then** the Redeliver action is not offered to them.
3. **Given** a redelivery, **When** it is processed, **Then** it is not treated as a duplicate of its original.

---

### User Story 12 - Administer webhook behaviour and migrate from remote-trigger tokens (Priority: P3)

An administrator needs to set instance-wide limits and turn the feature off if necessary. Job owners who use the legacy "Trigger builds remotely" token need a one-step way to move to a webhook that keeps their sender working.

**Why this priority**: Administrative control and migration are needed for rollout, but they are not needed to create the first hook.

**Independent Test**: Disable the feature with the instance setting and confirm the Webhooks link is hidden and deliveries are not accepted. Re-enable it, then convert a job that uses a remote-trigger token and confirm the existing token-based URL's secret now works as a hook secret.

**Acceptance Scenarios**:

1. **Given** an administrator, **When** they change the number of dispatch workers, the per-hook history size or the callback timeout, **Then** the new values apply without restarting the controller.
2. **Given** the feature is turned off by the administrator, **When** a delivery arrives for any hook, **Then** the system does not accept it and does not show the Webhooks link.
3. **Given** a job that uses the legacy remote-trigger token, **When** the owner chooses Convert to webhook, **Then** a Generic hook is created using the old token as its secret, with the converting user as owner, and the legacy option keeps working.

---

### Edge Cases

- A delivery arrives while the hook is disabled: it is answered "accepted", recorded as disabled, and starts nothing.
- A delivery with a valid secret arrives while the processing queue is full: the system must not drop it silently. It answers "service unavailable" so the sender retries, and records nothing for the rejected attempt.
- A retry arrives after the original delivery has been pushed out of the 500-entry history: the retry is treated as new and may start builds again. This is accepted and documented.
- A delivery whose body is not valid JSON and is not a GitHub form-encoded body: it is recorded as received, its mappings are empty, and it is processed by any event and branch rules that do not need body content; mappings that need body content record "body could not be read".
- A hook's own job has been deleted or renamed after the hook was created: deliveries are recorded as "job not found" and start nothing.
- A hook has reached the maximum of 20 hooks on the job: creating another is refused with a clear message.
- A callback URL is not an http or https address: the callback is not sent, and the delivery records the reason.
- A build started by a delivery is cancelled or fails: the callback still fires once all builds reach a final state, and reports that result.
- Two senders send deliveries to the same hook at the same moment: both are processed independently, and each starts its own builds.
- A Multibranch or Organization Folder project is the target of a hook: the hook still starts builds of the job it names, but branch discovery and the project's own SCM event handling are unchanged (see Out of Scope).

## Requirements *(mandatory)*

### Functional Requirements

#### Hook management

- **FR-001**: Every job type that can be built (freestyle, pipeline and other job types) MUST offer a Webhooks page from the job.
- **FR-002**: A job MUST be able to hold up to 20 hooks.
- **FR-003**: A hook MUST have: a name; a random identifier that forms part of its URL; a provider preset (GitHub, GitLab, Bitbucket Cloud or Generic); a secret; the events it reacts to; an optional branch or ref pattern; a list of parameter mappings; a list of also-start jobs; an optional callback URL; and an enabled switch.
- **FR-004**: When a hook is created, the system MUST generate its secret and show the secret once, with a copy action. The secret MUST NOT be shown again in full afterwards.
- **FR-005**: Users with configure permission on the job MUST be able to regenerate a hook's secret, which immediately invalidates the previous secret.
- **FR-006**: For the GitLab preset, the job owner MUST be able to paste a secret of their own instead of using a generated one.
- **FR-007**: A hook MUST show its owner at the top of its page.
- **FR-008**: Users with configure permission on the job MUST be able to edit any hook of the job: its events, branch pattern, parameter mappings, also-start jobs, callback URL, name and enabled switch. Editing MUST NOT change the owner.
- **FR-009**: Users with configure permission on the job MUST be able to take ownership of a hook, which makes them its owner.
- **FR-010**: Users with configure permission on the job MUST be able to delete a hook.
- **FR-011**: Each hook MUST record who created it and when, and who last edited it and when. Each hook page MUST list, for anyone who can view it, the history of creation, edits (naming the fields changed), secret regeneration and ownership changes. The secret value MUST NOT appear in this list.
- **FR-012**: A hook's configuration MUST be part of the job's saved configuration, so that copying, exporting or importing the job also carries its hooks, and the hooks are restored when the job is imported.

#### Receiving deliveries

- **FR-013**: A delivery MUST be an HTTP POST to the hook's URL with a JSON body, or with GitHub's form-encoded body containing a JSON `payload` field.
- **FR-014**: A delivery MUST be accepted only if it carries the hook's secret in the form the preset uses:
  - GitHub: a SHA-256 signature of the body, computed with the secret, in the signature header GitHub uses.
  - Bitbucket Cloud: a SHA-256 signature of the body, computed with the secret, in the signature header Bitbucket uses.
  - GitLab: the secret itself, in the token header GitLab uses.
  - Generic: a SHA-256 signature of the body, computed with the secret, in the signature header `X-Jenkins-Signature` with the prefix `sha256=`.
- **FR-015**: The event type of a delivery MUST be read from the header that the preset uses (for GitHub, GitLab and Bitbucket) or from the `event` field of the body (for Generic, defaulting to `trigger` when absent).
- **FR-016**: When a delivery is accepted, the system MUST answer "accepted" with the delivery identifier as soon as the delivery is stored, and MUST process it afterwards, so that a slow build queue never causes a sender to time out and retry.
- **FR-017**: A delivery's identifier MUST be the sender's own delivery identifier from the preset's header (GitHub delivery, GitLab event UUID, Bitbucket request UUID, or `X-Jenkins-Delivery` for Generic). If none is sent, the system MUST generate one.
- **FR-018**: A delivery to a disabled hook MUST be answered "accepted", recorded with the outcome `disabled`, and start no build.
- **FR-019**: A delivery to an unknown hook identifier MUST be answered "not found" and MUST NOT be recorded.
- **FR-020**: A delivery without a valid secret MUST be answered "forbidden", recorded with the outcome `rejected`, and MUST start no build. The recorded entry MUST NOT reveal the secret that was expected.
- **FR-021**: Deliveries whose body is larger than 5 MB MUST be refused without being stored or processed.
- **FR-022**: The system MUST NOT require any user to be signed in to deliver to a hook; the secret is the only credential for a delivery.

#### Filtering and parameters

- **FR-023**: A hook MUST start builds only for events listed on it. The event list is a choice of the preset's known events (GitHub: `push`, `pull_request`, `release`, `workflow_dispatch` and others; GitLab: `Push Hook`, `Merge Request Hook`, `Tag Push Hook` and others; Bitbucket Cloud: its own event keys; Generic: free text).
- **FR-024**: A hook MAY have a ref pattern, a glob matched against the branch or ref that the preset extracts from the delivery. An empty pattern matches every ref. Patterns MUST be matched exactly as written, with no regular-expression interpretation.
- **FR-025**: Each preset MUST extract its ref from a fixed location in the body: GitHub `ref`; GitLab merge request target branch; GitLab push or tag `ref`; Bitbucket push change branch name; Generic `ref`.
- **FR-026**: A hook MUST have a list of parameter mappings, each pairing a build parameter name with a path into the delivery body. Presets MUST come with defaults: `BRANCH` and `GIT_SHA` from the preset's ref and commit fields, and `SENDER` from the preset's sender field.
- **FR-027**: The path syntax for mappings MUST support, at least, the root, named fields, array indexes and quoted field names. Paths that match nothing MUST leave the parameter unset and MUST be recorded on the delivery.
- **FR-028**: A mapped value MUST be truncated to 4 KB, and the truncation MUST be recorded on the delivery.
- **FR-029**: Query-string parameters on the hook URL MUST be passed to builds as build parameters, and when a query parameter and a mapped value have the same name, the query parameter MUST win.
- **FR-030**: Parameters that a job does not define MUST be dropped, as they are for any parameterized build today.

#### Duplicates

- **FR-031**: A delivery whose identifier is already recorded in the hook's history MUST be recorded with the outcome `duplicate` and MUST start no build.
- **FR-032**: A delivery whose identifier matches one still being processed MUST be treated as a duplicate.
- **FR-033**: Redelivered deliveries (FR-043) MUST NOT be treated as duplicates of their original.

#### Builds

- **FR-034**: A build started by a hook MUST run as the hook's owner, with the same credentials, source access and build steps that the owner would have when starting the build with Build Now.
- **FR-035**: A delivery MUST NOT start a build of a job the owner lacks permission to build. Instead, the delivery MUST be recorded with the outcome `not started` and the reason, and the other jobs of the same delivery MUST still be processed.
- **FR-036**: A build started by a hook MUST show that it was started by the hook, naming the hook, the delivery identifier and the source address, wherever the build's cause is shown.
- **FR-037**: The hook's own job and each also-start job MUST be started by the same delivery, each receiving the mapped parameters it defines.
- **FR-038**: An also-start job MUST be identified by its full name. If it cannot be found, the delivery MUST record it as unresolved, and the other jobs MUST still be started.
- **FR-039**: The system MUST limit the number of builds a single hook can start to the same rate a user could start them with Build Now; it MUST NOT bypass queue limits or concurrency limits that apply to the job.

#### Result callback

- **FR-040**: When every build started by a delivery has reached a final state, the system MUST send one result message to the delivery's callback URL. The message MUST contain the hook name, the delivery identifier, each build's job name, build number, result and URL, and an overall result.
- **FR-041**: The callback URL MUST be taken from, in order: the delivery's `callback_url` mapping, the delivery's `callback_url` query parameter, and the hook's configured callback URL. The callback MUST NOT be sent if none is present.
- **FR-042**: Callbacks MUST use the controller's configured outbound proxy, follow redirects, and time out after 10 seconds by default. They MUST be retried up to 3 times with increasing waits when the target answers with a server error or cannot be reached. Only http and https callback URLs are allowed.

#### Deliveries and redelivery

- **FR-043**: The Deliveries tab of a job MUST list the most recent 500 deliveries of each hook, showing time, source address, event, delivery identifier, outcome, builds started (with links) and callback outcome.
- **FR-044**: Outcomes MUST be one of: `triggered`, `filtered`, `duplicate`, `disabled`, `rejected`, `not started`, with a short reason for every outcome other than `triggered`.
- **FR-045**: Expanding a delivery MUST show its headers, query string and body as received, and the parameters mapped from it, so that a user can compare it line by line with the sender's own delivery log.
- **FR-046**: Credential-bearing headers (signature and token headers) MUST be masked in what is displayed and in the delivery history API, so that the secret cannot be read from the history. The masking MUST be applied when the delivery is stored, so the stored record never contains the full value.
- **FR-047**: Each delivery MUST have a Redeliver action, available to users with build permission on the job. Redelivery MUST run the stored delivery through filtering, mapping and starting builds again, as a new delivery referring to the original, and MUST NOT check the secret again.
- **FR-048**: Deliveries and their history MUST survive a restart of the controller.
- **FR-049**: The callback outcome (status, latency and the first 4 KB of the response body) MUST be stored on the delivery and shown in the Deliveries tab.

#### Access

- **FR-050**: Users with read access to a job MUST be able to view its hooks (without secrets), the hook history, and the expanded deliveries.
- **FR-051**: Users with configure permission on a job MUST be able to create, edit, enable or disable, delete, take ownership of and regenerate the secret of its hooks.
- **FR-052**: Users with build permission on a job MUST be able to redeliver its deliveries.
- **FR-053**: Only administrators MUST be able to change instance-wide webhook settings.

#### Programmatic interfaces

- **FR-054**: Command-line and REST interfaces MUST allow: listing a job's hooks without secrets; creating a hook for a job by preset and name, showing the secret once; deleting a hook; and redelivering a delivery. Redelivery through these interfaces MUST follow FR-047 and FR-052.
- **FR-055**: The REST interface MUST return a job's deliveries with the same detail as the Deliveries tab, including the expanded view described in FR-045.

#### Administration and rollout

- **FR-056**: Administrators MUST be able to set the number of dispatch workers (default 4), the per-hook history size (default 500) and the callback timeout (default 10 seconds).
- **FR-057**: The feature MUST be available in the core product without a separate installation. An administrator MUST be able to disable it through a system setting, in which case the Webhooks link is hidden and deliveries are not accepted.
- **FR-058**: Jobs that use the legacy "Trigger builds remotely" token MUST show a banner offering Convert to webhook, which creates a Generic hook using the existing token as its secret and the converting user as owner. The legacy option MUST keep working.
- **FR-059**: Documentation and the help text of the legacy remote-trigger option MUST point to Webhooks.

#### Operational

- **FR-060**: The system MUST record, for each delivery, the time of receipt, the source address, and the time each stage completed, so that a slow stage can be identified.
- **FR-061**: The system MUST expose counts of deliveries by outcome, the dispatch queue depth, the time from delivery to build start, and the callback success rate, for administrators to monitor.
- **FR-062**: When the dispatch queue is full, the system MUST refuse the delivery with "service unavailable" so the sender retries, and MUST NOT silently drop an accepted delivery.

### Key Entities

- **Hook**: belongs to one job. Attributes: identifier, name, preset, secret (stored protected), owner, events, branch pattern, parameter mappings, also-start jobs, callback URL, enabled switch, creation and last-edit records. Relates to many deliveries.
- **Delivery**: belongs to one hook. Attributes: identifier (the sender's, or generated), received time, source address, headers as received (credential-bearing values masked), query string, body, event, outcome and reason, mapped parameters, builds started, callback outcome, and the original delivery if it is a redelivery.
- **Build started by a delivery**: refers to one job and one build number, recorded on the delivery with its result once final.
- **Owner**: a user identity under which a hook's builds run.
- **Webhook settings (instance-wide)**: dispatch worker count, per-hook history size, callback timeout, and the enable switch.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A job owner can create a working GitHub hook and see the first build start from a real push in under 5 minutes, without help from an administrator.
- **SC-002**: 100% of deliveries with a missing or wrong secret are refused and start no builds, in testing that covers all four presets.
- **SC-003**: For a valid delivery, the sender receives its "accepted" answer within 200 milliseconds for 99% of deliveries at a load of 50 deliveries per second per controller.
- **SC-004**: When a delivery is retried by its sender, the number of builds started for it is the same as for one delivery, in 100% of tested retries.
- **SC-005**: A developer with read access can determine why a delivery did or did not start a build, from the Deliveries tab alone, in under 2 minutes, in usability testing with three or more participants.
- **SC-006**: 100% of builds started by a delivery run with the same access as the hook's owner's Build Now, and no delivery starts a build the owner cannot start, in permission tests covering each persona.
- **SC-007**: A callback reaches the sender's URL within 30 seconds of the last build of the delivery finishing, for 95% of deliveries, when the sender's endpoint responds normally.
- **SC-008**: Support tickets tagged to webhooks fall by half within six months of the feature being generally available.
- **SC-009**: At least 40% of jobs that used the legacy remote-trigger token have converted to a webhook within one year of release.
- **SC-010**: For design-partner teams, the median time from a push to the start of its build is under 5 seconds.

## Assumptions

The following decisions were made because the product requirements did not settle them. Each one was chosen as the most reasonable reading and can be revisited.

- **Scope of the first release**: this specification covers the PRD's goals, functional requirements and rollout. Items the PRD lists under non-goals stay out of scope: SCM polling and branch discovery for Multibranch and Organization Folder projects, forge-specific commit status reporting, outbound notifications for builds not started by a hook, and removal of the legacy remote-trigger option.
- **Open questions in the PRD are settled as follows**:
  - *Ready-made curl example on the hook page*: out of scope for the first release; documentation can carry it instead.
  - *"Send sample delivery" button*: out of scope for the first release; the Redeliver action covers the debugging need for real deliveries.
  - *Bitbucket Data Center*: not a separate preset in the first release; it is documented as Generic, which works with a signed body.
  - *History export as NDJSON*: out of scope for the first release; the existing deliveries API covers programmatic access.
- **Redeliver requires build permission**: the PRD's persona table gives developers read access, but the PRD also states that a webhook must never allow a build the user could not start with Build Now (G3). Redelivery starts builds, so it requires build permission on the job; read-only users can see the Redeliver action is unavailable to them.
- **Owner lacks permission at delivery time**: the delivery is recorded as `not started` rather than starting the build or failing silently, consistent with G3 and FR-035.
- **Owner account missing or disabled**: treated the same way as lacking permission; the hook page explains the problem and Take ownership is the remedy.
- **Replay of signed deliveries**: the secret signature covers the body only, as the providers do. Replay protection beyond the duplicate check on delivery identifiers is not included; an attacker who captured a valid signed delivery could resend it with a new delivery identifier. Query parameters are not covered by the signature for the same reason. This is recorded as a known limitation for security review before release.
- **Duplicate window**: duplicates are detected against the last 500 deliveries per hook, so a retry that arrives after its original has left the history is treated as new. This is an accepted trade-off to keep history bounded.
- **Callback URL validation**: callback targets are limited to http and https. The callback URL in a delivery body or query string is trusted because the delivery has already passed authentication with the hook's secret.
- **Credential-bearing headers are masked**: masking is applied when the delivery is stored, so the stored history never holds the full signature or token. This goes beyond the PRD's "exactly as received" wording, because otherwise any reader of the Deliveries tab could recover the GitLab token or a signature-based secret for replay.
- **Secret regeneration**: regenerating a secret takes effect immediately; deliveries using the old secret are rejected from that moment.
- **Legacy token conversion**: the converted hook keeps the old token as its secret, so senders already using the token need no reconfiguration beyond using the hook's URL.
- **Pipeline graph display**: the Pipeline Graph View's "started by" line showing the webhook cause is a small change owned by another team; it is treated as a dependency, not as part of this specification's deliverable.
- **Hook and delivery retention**: the most recent 500 deliveries per hook are kept; older ones are removed automatically, and no separate retention period is applied.
- **Availability of the Multibranch case**: a hook may name a Multibranch or Organization Folder job, but the feature does not change how that project type discovers branches.
- **Performance target**: the 200 ms acknowledgment target and 50 deliveries per second are taken from the PRD as the baseline for a single controller.
- **Redeliver rate**: redelivery is not rate-limited beyond the job's normal build limits (FR-039).
