# Research: Inbound Webhook Triggers

**Feature**: `001-inbound-webhook-triggers` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

This document resolves every open technical question for the plan. The Technical Context in
[plan.md](plan.md) contains no remaining `NEEDS CLARIFICATION` markers after this research.

Research was done by reading the repository (`core/`, `cli/`, `test/`, `CONTRIBUTING.md`, `pom.xml`).
Where a decision depends on a Jenkins API that was only checked by name, the decision says so.

---

## R1. Language, build and test toolchain

- **Decision**: Java, built with Maven, at the source level the `core` module already compiles at.
  The build and test commands are the ones in `CONTRIBUTING.md`:
  `mvn -am -pl war,bom -Pquick-build clean install` for a fast build, and
  `mvn -pl core test -Dtest=...` (with `-Dmaven.test.skip=false`) for tests.
  Supported JDKs are 21 and 25.
- **Rationale**: The feature lives in Jenkins core, and core is Java. CONTRIBUTING documents the supported JDKs.
- **Alternatives considered**: A separate plugin (rejected by FR-057, which requires the feature to ship in
  core without a separate installation). A Node or JavaScript front end (rejected: the existing job pages
  are server-rendered Jelly views).

## R2. Where the code lives

- **Decision**: New package `jenkins.webhook` under `core/src/main/java/jenkins/webhook/`, with
  Jelly views under `core/src/main/resources/jenkins/webhook/`, English strings in
  `Messages.properties` next to the classes, and tests under `core/src/test/java/jenkins/webhook/`.
  CLI commands go to `core/src/main/java/hudson/cli/`, following the existing commands there.
- **Rationale**: `core/src/main/java/jenkins/` already holds the job-level extension points
  (`jenkins/model`, `jenkins/triggers`, `jenkins/security`). No `jenkins/webhook` package exists yet.
- **Alternatives considered**: Putting the code under `jenkins/triggers` (rejected: that package is for
  polling and scheduled triggers; the webhook feature has its own receiver, storage and UI, and a
  dedicated package keeps the boundary clear).

## R3. How a hook is attached to a job and persisted

- **Decision**: The hooks of a job are stored in a `JobProperty` subclass, `WebhookJobProperty`,
  with its own `JobPropertyDescriptor`. Job configuration (`config.xml`) then carries the hooks
  automatically, which satisfies FR-012 (copy, export, import and restore) without custom code.
- **Rationale**: `JobProperty` is how Jenkins attaches per-job configuration that is saved with the
  job. The repository has `core/src/main/java/hudson/model/JobProperty.java` and
  `JobPropertyDescriptor.java` for this. Its persistence is the same mechanism every job property uses.
- **Alternatives considered**: A separate file per job outside `config.xml` (rejected: copy and
  export would have to be handled by hand, and FR-012 would need extra code). Storing hooks inside
  `AbstractProject` fields (rejected: it works only for `AbstractProject`, and FR-001 requires every
  buildable job type to get the page).
- **Notes**: The `Secret` type (`core/src/main/java/hudson/util/Secret.java`) stores the secret encrypted
  at rest with the controller master key. Hook secrets use it, so the secret is not stored in plain text
  in `config.xml`. The legacy `authToken` on `AbstractProject` is a `BuildAuthorizationToken`, which uses
  `Secret` too; that is why the legacy token can be copied into a Generic hook (FR-058).

## R4. How a delivery finds its hook (URL routing and the global index)

- **Decision**: The receiver is an `UnprotectedRootAction` at `/webhook-trigger/{hookId}`, with `hookId`
  a random 128-bit identifier. The URL does not contain a job name, so renaming or moving a job does
  not break existing senders. A global index, `WebhookRegistry`, maps each `hookId` to the job's full
  name and the hook's position. The index is built at startup after jobs load, and kept up to date when
  a property is saved, a job is renamed, or a job is deleted (`ItemListener`).
- **Rationale**: FR-019 requires an unknown identifier to be answered "not found" and recorded nowhere,
  which needs a fast lookup without knowing the job first. Scanning every job per delivery is too slow
  for the 50 deliveries per second target (SC-003).
- **Alternatives considered**: Putting the job name in the URL (rejected: breaks on rename, and the
  identifier alone must be enough to authenticate the route). A scan of all jobs per delivery (rejected
  for the performance reason above). The `UnprotectedRootAction` pattern (existing
  `core/src/main/java/hudson/model/UnprotectedRootAction.java`) is the right way to expose an
  endpoint that has no signed-in user (FR-022).
- **Notes**: The index is a `@Restricted(NoExternalUse.class)` class, which is the repository's convention
  for internal state. A cross-check on lookup keeps the index honest: if the job named by the index no
  longer holds the hook, the request is answered "not found" and the index entry is removed.

## R5. CSRF protection on the receiver

- **Decision**: Add a `CrumbExclusion` extension that exempts `/webhook-trigger/` from the crumb check.
- **Rationale**: Jenkins rejects POST requests without a crumb. External senders cannot provide one, so
  the receiver must be excluded explicitly. The repository already does this for other endpoints: see
  `core/src/main/java/jenkins/security/ApiCrumbExclusion.java` and
  `core/src/main/java/hudson/cli/CliCrumbExclusion.java`. The secret check in R6 is the authentication
  for this route, and the exemption does not weaken it.
- **Alternatives considered**: Requiring a crumb from senders (impossible for GitHub, GitLab and Bitbucket).

## R6. Authenticating a delivery (per preset)

- **Decision**: Verify in constant time with `MessageDigest.isEqual` over the raw body bytes:
  - GitHub: HMAC-SHA256 of the raw body with the secret, compared with the value of
    `X-Hub-Signature-256` (after the `sha256=` prefix).
  - Bitbucket Cloud: HMAC-SHA256, compared with `X-Hub-Signature` (after `sha256=`).
  - GitLab: compare the secret itself with `X-Gitlab-Token`.
  - Generic: HMAC-SHA256, compared with `X-Jenkins-Signature` (after `sha256=`).
- **Rationale**: These are the schemes the providers use; spec FR-014 fixes them. Verification runs over
  the raw bytes before any JSON parsing, so an unparsable body is still authenticated (spec edge case).
  Constant-time comparison avoids timing leaks.
- **Alternatives considered**: `String.equals` (rejected: timing leak). Signing the query string too
  (rejected: providers do not sign it; the spec records this as a known limitation).

## R7. Limits and the synchronous answer

- **Decision**: The body is read with a hard cap of 5 MB. A larger body is answered 413 and is neither stored
  nor processed (FR-021). The request is handled synchronously up to "stored and queued": the
  secret check, then persistence of the delivery record, then a non-blocking offer to a bounded
  dispatch queue. Only after that is the sender answered 202 Accepted with the delivery identifier.
  Build starting and filtering happen afterwards, on dispatch workers (FR-016).
- **Rationale**: The 200 ms acknowledgement target (SC-003) requires that the sender is not kept
  waiting on builds. The order "persist, then offer; on offer failure delete the record and answer 503"
  satisfies FR-062: a refused delivery leaves nothing behind, and an accepted one is never dropped.
- **Alternatives considered**: Offering first and persisting after (rejected: a worker could run before
  the record exists). An in-memory-only queue without persistence (rejected: FR-048 requires history to
  survive a restart; an accepted delivery that is lost on restart would violate FR-062).

## R8. Dispatch workers and admin settings

- **Decision**: A `ThreadPoolExecutor` with a bounded `ArrayBlockingQueue`. The worker count (default 4),
  history size (500) and callback timeout (10 s) come from `WebhookGlobalConfiguration`, a
  `GlobalConfiguration`. A change to the worker count is applied with `setCorePoolSize` and
  `setMaximumPoolSize` on the existing executor, so no restart is needed (US12).
- **Rationale**: `jenkins.util.Timer` is a shared timer for periodic work, not a place for bounded
  dispatch with back-pressure, so a dedicated executor is clearer. The queue size is fixed in code
  (it is not an admin setting in the spec).
- **Alternatives considered**: Running dispatch on `jenkins.util.Timer` (rejected for the reason above).
  Unbounded queue (rejected: FR-062 needs a "service unavailable" answer when the queue is full).

## R9. Deduplication and ordering per hook

- **Decision**: A per-hook lock guards the check-then-store step. A delivery is a duplicate if its sender
  identifier is in the stored history of that hook (last 500) or in an in-memory set of identifiers
  currently being processed (FR-031, FR-032). Redeliveries skip this check (FR-033). A missing
  sender identifier is replaced by a generated UUID, so a repeated identical body is a new delivery (spec
  US7 AS-2).
- **Rationale**: The lock keeps two simultaneous retries from both passing the check (SC-004).
  Bounding the check to the stored history matches the accepted trade-off in the spec.
- **Alternatives considered**: A global lock (rejected: it serialises all hooks; "two senders at the same
  moment" must be processed independently).

## R10. Starting builds as the owner, within existing limits

- **Decision**: For each job in a delivery, the dispatch worker:
  1. resolves the owner with `User.getById(ownerId, false)`; a missing owner is recorded as
     "owner could not be resolved" (US8 AS-3);
  2. runs the permission check and the scheduling inside `ACL.impersonate2(owner.impersonate2())`,
     so the owner's authorities apply (FR-034);
  3. checks `job.hasPermission(Item.BUILD)` and records "not started: owner lacks permission" with the
     job name if it fails (FR-035); the other jobs of the delivery are still processed;
  4. calls the existing scheduling entry point, `ParameterizedJobMixIn.scheduleBuild2`, with a
     `CauseAction` holding a `WebhookCause` and the mapped `ParametersAction`. This keeps quiet periods,
     queue limits and concurrency limits (FR-039).
- **Rationale**: `ACL.impersonate2` and `User.impersonate2()` (checked: `core/src/main/java/hudson/security/ACL.java:398`,
  `core/src/main/java/hudson/model/User.java:427`) are the repository's way to run code as a user. Using
  `scheduleBuild2` means no other scheduling path can bypass limits.
- **Alternatives considered**: Calling `Queue.schedule` directly (rejected: it skips the job's own
  scheduling checks).
- **Notes**: Parameter values are filtered against the job's `ParametersDefinitionProperty` definitions
  (FR-030). Values not defined by the job are dropped, as Build Now does. The same parameter path is used
  for the also-start jobs, each filtered against its own definitions (FR-037).

## R11. Parameter mapping and paths

- **Decision**: A small in-house path parser, not a general JSON-path engine. Supported syntax:
  `$` for the root, `.name` for a field, `[n]` for an array index, `["quoted name"]` for a field name
  containing dots or spaces. The result is always a string; objects and arrays are rejected as "not a
  scalar". Values longer than 4 KB are truncated and the truncation is recorded on the delivery (FR-028).
  A path that matches nothing leaves the parameter unset and is recorded (FR-027). Query-string
  parameters override mapped values of the same name (FR-029).
- **Rationale**: FR-027 requires only root, named fields, indexes and quoted names. A small parser is
  easier to review than a JSON-path library, and it avoids bringing in a new dependency to the core.
- **Alternatives considered**: JSONPath (rejected: a new dependency and more syntax than the spec asks for).
  Using a regular expression for paths (rejected: a path is not a pattern).

## R12. Ref patterns

- **Decision**: A ref pattern is a glob with `*` (any run of characters except `/`), `**` (any run,
  including `/`) and `?` (one character except `/`). It is compiled by a small matcher without regular
  expressions, so the pattern is matched exactly as written (FR-024). An empty pattern matches every ref.
- **Rationale**: FR-024 forbids regular-expression interpretation, so the matcher must be explicit.
  Glob syntax is what users expect for branches (`refs/heads/feature/*`).
- **Alternatives considered**: `java.util.regex` (rejected by FR-024). Ant-style `SelectorUtils` (rejected:
  it is not available as a stable core API for this purpose).

## R13. Recording the cause on builds

- **Decision**: A `WebhookCause extends Cause` holds the hook name, hook identifier, delivery
  identifier and source address, and its `getShortDescription` states that the build was started by the
  hook (FR-036). The Pipeline Graph View's "started by" line is out of scope (spec Assumptions) and is
  not changed here.
- **Rationale**: `Cause` is how Jenkins shows "why did this build start". `hudson.model.Cause` already has
  `RemoteCause` and `UserIdCause` as examples.

## R14. Tracking builds to completion and the callback

- **Decision**: The delivery record lists the builds it started (job name, build number, final result).
  Two listeners update it: a `RunListener` on run completion and a `QueueListener` for queue items that
  leave the queue without running (cancelled before start). When every build of a delivery is final, the
  callback is sent once (FR-040). Pending state is persisted, so after a restart the controller checks the
  stored builds again and sends the callback if all are final (FR-048).
- **Rationale**: `RunListener` and `QueueListener` are the repository's standard hooks for build
  lifecycle (existing examples: `core/src/main/java/jenkins/model/PeepholePermalink.java` `RunListenerImpl`,
  `core/src/main/java/hudson/model/FileParameterValue.java` `CancelledQueueListener`).
- **Alternatives considered**: Polling the queue (rejected: slower and loses state on restart).

## R15. The callback sender

- **Decision**: Use the controller's configured proxy (`ProxyConfiguration`,
  `core/src/main/java/hudson/ProxyConfiguration.java`), follow redirects, time out after the configured
  callback timeout (default 10 s), and retry up to 3 times with growing waits when the target answers with
  a server error or cannot be reached. Only `http` and `https` URLs are accepted (FR-042). The response
  status, latency and first 4 KB of the body are recorded on the delivery (FR-049).
- **Rationale**: FR-042 names these behaviours. Using the existing `ProxyConfiguration` means callbacks
  respect the same outbound proxy as plugin HTTP calls.
- **Alternatives considered**: A new HTTP client library (rejected: the core already has the HTTP
  connection path it needs).

## R16. Storage of deliveries

- **Decision**: One XML file per delivery, written with `XmlFile` (the core's standard persistence) under
  the job's root directory, in `webhooks/<hookId>/deliveries/`. Files past the per-hook history size are
  removed when a new delivery is stored (FR-043 keeps the most recent 500). Credential-bearing headers are
  masked before the record is written (FR-046).
- **Rationale**: One file per delivery makes writes small and makes survival across restarts simple
  (FR-048). `XmlFile` is what Jenkins uses for all job state, so backups and copies of `JENKINS_HOME` carry
  the history.
- **Alternatives considered**: A single growing file per hook (rejected: rewriting it on every delivery
  is slow and risks corruption of all history). A database (rejected: Jenkins core has no database).
- **Note**: Deliveries are stored with the job's root directory, not inside `config.xml`, so copying or
  exporting a job does not copy its history. This matches the spec: FR-012 covers the hooks, not the history.

## R17. Masking credential-bearing headers

- **Decision**: The header names to mask are fixed per preset (signature and token headers listed in R6).
  Masking keeps the header name and replaces the value with a fixed-length mask that shows no part of
  the value. Masking is done when the record is created, so the stored record never holds the full value
  (FR-046, spec Assumptions).
- **Rationale**: The spec requires that the history cannot reveal a secret that could be replayed.

## R18. Secret rules

- **Decision**: The generated secret is a random 256-bit value, base64url-encoded, and is shown once at
  creation with a copy action. Regeneration replaces it at once (FR-005). The GitLab preset also accepts
  an owner-supplied secret (FR-006), subject to a minimum length of 16 characters. Secrets are not part of
  the audit list (FR-011). Secret values in the audit list are masked the same way as headers.
- **Rationale**: 256 bits of randomness exceeds what HMAC needs. The minimum length for a pasted GitLab
  token is a judgement call that avoids trivially guessable tokens; it is listed in the plan's decisions.

## R19. Owner, ownership and audit

- **Decision**: The hook stores the owner's user id. Editing never changes it (FR-008). Taking ownership
  is a separate action that needs configure permission (FR-009). Every change is written to an audit list
  on the hook: who, when, which fields changed (FR-011). The list is shown to anyone with read access,
  and it excludes secret values.
- **Rationale**: Keeping ownership separate from editing is what US8 requires.

## R20. Administration and the enable switch

- **Decision**: `WebhookGlobalConfiguration` (a `GlobalConfiguration`, admin only, FR-053) holds
  `enabled`, `dispatchWorkers`, `historySize` and `callbackTimeoutSeconds`. When `enabled` is false, the
  receiver answers 404 for every request and the Webhooks link is hidden (FR-057, US12 AS-2). The 404
  answer is the same as for an unknown identifier, so a disabled feature does not reveal hook identifiers.
- **Rationale**: A global switch needs one place to read it; `GlobalConfiguration` is how Jenkins
  exposes such switches.

## R21. Legacy remote-trigger migration

- **Decision**: On a job that has an `authToken` (`AbstractProject.getAuthToken()`, checked at
  `core/src/main/java/hudson/model/AbstractProject.java:905`), the Webhooks page shows a banner with a
  "Convert to webhook" action. It creates a Generic hook whose secret is the existing token, with the
  converting user as owner (FR-058). The legacy field and its option stay unchanged. Help text for the
  legacy option is updated to point to Webhooks (FR-059).
- **Rationale**: Keeping the token as the secret means senders already using the token need no change
  beyond using the new URL (spec Assumptions).

## R22. Programmatic interfaces

- **Decision**: The REST interface is the Stapler `api/json` of the job's `webhooks` page (`@Exported` model
  classes; secrets excluded). The CLI gets four commands in `hudson/cli/`: list, create (secret shown once),
  delete, and redeliver. Both follow FR-047 and FR-052 (redelivery needs build permission; the secret is
  not checked again).
- **Rationale**: These are the two interfaces the repository already uses for job operations
  (`hudson/cli/*` commands and the `api/json` pattern on job pages).

## R23. Testing approach

- **Decision**: Unit tests for the pure logic (glob matcher, path parser, preset signature checks, masking,
  duplicate rules, filter outcomes) in `core/src/test/java/jenkins/webhook/`. Integration tests with the
  Jenkins test harness (`JenkinsRule`, as `core/src/test/java/hudson/model/StubJob.java` shows) cover the
  end-to-end scenarios of the user stories, including restart and permission cases. The success
  criteria SC-002 (secret refusal, all four presets) and SC-004 (retried deliveries) are direct test
  targets. UI tests use the Jenkins test harness' web client.
- **Rationale**: The repository's tests are JUnit with the Jenkins harness. Spotless formatting is
  enforced by the build (`spotless-maven-plugin` in `pom.xml`).

## R24. Versioning and the `@since` tag

- **Decision**: Every new public type and method is annotated `@since TODO`, and the repository's
  `update-since-todo.py` fills in the release at release time.
- **Rationale**: The repository already uses this convention (`update-since-todo.py` is at the root).

## R25. Translations

- **Decision**: Only the English `Messages.properties` and Jelly strings are written. Translated files are
  produced by the project's translation process, not by this change.
- **Rationale**: New strings are added through the normal translation process; translated resource
  files are not hand-edited in feature work.

## R26. Constitution

- **Decision**: `.specify/memory/constitution.md` is still the unfilled template (placeholders such as
  `[PRINCIPLE_1_NAME]`). There are no ratified principles to check against. The Constitution Check in
  plan.md therefore records that no project principles exist and applies the repository's own rules
  (CONTRIBUTING.md, `@since`, Spotless, Javadoc and test conventions) instead.
- **Rationale**: Inventing principles would make the gate meaningless. Recording the gap lets the user
  fill in the constitution later.
