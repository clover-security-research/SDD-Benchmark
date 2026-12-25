# Research: Inbound Webhook Triggers

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

The Technical Context in plan.md had no open NEEDS CLARIFICATION markers after inspecting the repository. The decisions below resolve the design questions that the spec left to the plan (for example, the back-off intervals, the endpoint shape and the run identity). Each entry gives the decision, the rationale and the alternatives considered. Repository paths are relative to the repository root.

## 1. Where hooks are stored

- **Decision**: Hook definitions are a `JobProperty` (`WebhookJobProperty`) on every job type. Delivery history is stored beside the job, under `<job root>/webhooks/<hookId>/deliveries/`, one XML file per delivery.
- **Rationale**: `JobProperty` is serialized into `config.xml`, so configuration export, import and Job DSL/Configuration-as-Code get the hooks for free (FR-039). Keeping history out of `config.xml` keeps configuration small and stops the 500-entry history from being exported. Delivery files move and get deleted with the job (rename and move are covered by edge cases). `hudson.util.Secret` gives encryption at rest for the secret, and `Secret`'s XML form is already how `BuildAuthorizationToken` stores the remote-trigger token (`core/src/main/java/hudson/model/BuildAuthorizationToken.java`).
- **Alternatives considered**: A single history file per hook (rejected: rewrites grow with history and a crash can lose many deliveries). A database (rejected: Jenkins core has no database layer, and the spec adds no dependency, PRD §12). An `Action` on the job (rejected: actions are not the place for configuration that must round-trip).

## 2. Anonymous hook endpoint

- **Decision**: `WebhookEndpoint` is an `UnprotectedRootAction` with URL name `webhook-trigger`. Its dynamic child, keyed by hook ID, serves `POST /webhook-trigger/invoke/<hookId>`. A `CrumbExclusion` exempts that path from CSRF crumbs.
- **Rationale**: Providers cannot log in, so the endpoint must bypass the authorization strategy. The hook ID is 128 random bits, so the URL is itself the capability, and the secret check is the authentication. `UnprotectedRootAction` is the core pattern for this, and `jenkins.security.csp.impl.ReportingAction` uses it. The CSRF exemption follows `jenkins.security.ApiCrumbExclusion`.
- **Alternatives considered**: A per-job `doDynamic` (rejected: job permissions would apply to anonymous callers and deny them). Reusing `BuildAuthorizationToken`'s `/build?token=` route (rejected: it has no secret per provider, no event filter and no history).

## 3. Who a build runs as

- **Decision**: Each hook build is queued with a `WebhookOwnerAction` that records the owner's user ID. `WebhookOwnerAuthenticator` is a `QueueItemAuthenticatorProvider` that answers `authenticate2(Queue.Item)` by returning the owner's `Authentication` (`User#impersonate2()`) when that action is present, and `null` otherwise.
- **Rationale**: Core decides a queued build's identity in `Tasks.getAuthenticationOf2(...)`, which asks `QueueItemAuthenticatorProvider.authenticators()` in turn and falls back to `Task#getDefaultAuthentication2()` (`core/src/main/java/hudson/model/queue/Tasks.java`). Using a provider rather than the admin-configured `QueueItemAuthenticatorConfiguration` means the owner identity does not depend on admin setup. `Queue.Item` actions are persisted in `queue.xml`, so a queued hook build keeps its owner across a restart (FR-036).
- **Open verification point**: the order in which `QueueItemAuthenticatorProvider` implementations are consulted decides whether an administrator-configured authenticator can override the hook owner. Implementation must confirm that and document the result in the Javadoc. The plan assumes the hook owner's answer is used for hook builds.
- **Alternatives considered**: Impersonating the owner while calling `scheduleBuild2` (rejected: the queue captures the identity later, so it would be lost). Making the build run as `ACL.SYSTEM2` (rejected: violates FR-025).

## 4. Owner authorization at delivery time

- **Decision**: At processing time, resolve the owner from `User.get(ownerId, false, ...)`, then check `Item.BUILD` on each target job with `job.hasPermission(Item.BUILD)` while impersonating the owner (`ACL.as2`). A missing owner, failed impersonation or missing permission is recorded as an `unauthorized` outcome and no build starts.
- **Rationale**: FR-024 requires the check at the time of the delivery, not at hook creation (spec Assumptions, "Owner permission changes").
- **Note on spec**: User Story 4 requires an outcome that "names the authorization failure", which is not among the five outcomes in FR-031 (`triggered`, `filtered`, `duplicate`, `disabled`, `rejected`). This plan adds `unauthorized` and an internal `error` outcome. The outcome set in `spec.md` should be amended to match, but this step does not edit the spec.

## 5. Request acknowledgement and the dispatcher

- **Decision**: The endpoint (1) reads at most 5 MB + 1 byte, returning `413` when the body is larger, (2) looks up the hook (`404` if unknown), (3) checks the secret against the raw body (`403`, outcome `rejected`), (4) writes a `received` delivery record synchronously, then (5) answers `202` with the delivery ID and submits the delivery to a bounded in-memory queue. A background dispatcher pool processes it.
- **Rationale**: The synchronous write is small (one XML file), so it fits the 200 ms p99 budget at 50 requests/second (FR-016, SC-007). Persisting the record before `202` means a crash after acknowledgement loses nothing: on startup, records still in `received` are re-submitted. The dispatcher is a `ContextResettingExecutorService` over a fixed pool (`core/src/main/java/jenkins/util/ContextResettingExecutorService.java`), sized by the administrator setting FR-040 (default 4).
- **Overflow**: if the bounded queue is full, the endpoint answers `503` with `Retry-After`, so the provider retries. The record stays `received` and is still processed later. Duplicate detection makes that retry safe.
- **Alternatives considered**: Processing inline before `202` (rejected: slow builds would cause provider timeouts and duplicates, US10). An unbounded queue (rejected: no backpressure under load).

## 6. Duplicate detection and concurrency

- **Decision**: Duplicates are detected on the provider's delivery ID, not on arrival order. A per-hook lock covers "check the history for this ID, then insert the record", so two simultaneous deliveries with the same ID cannot both be accepted. A duplicate is recorded as `duplicate` and answered `202`.
- **Rationale**: Providers retry by resending the same ID, and FR-022 and SC-004 need exactly one build set. Answering `202` stops the provider retrying, which the spec expects. Deliveries without a provider ID get a generated ID and are never treated as duplicates (spec edge case).
- **Alternatives considered**: Global dedupe across hooks (rejected: US9 scenario 2 requires per-hook dedupe).

## 7. Provider presets and signature schemes

- **Decision**: One `WebhookPreset` extension point, with four implementations. Each defines the signature check, the event header or body field, the delivery ID header, the ref extraction, the default event list and the default mappings.

  | Preset | Signature | Event | Delivery ID | Ref | Default mappings |
  |---|---|---|---|---|---|
  | GitHub | `X-Hub-Signature-256: sha256=<hex HMAC-SHA256(raw body)>` | `X-GitHub-Event` | `X-GitHub-Delivery` | `ref` | `BRANCH←ref`, `GIT_SHA←after` (push) / `pull_request.head.sha` |
  | GitLab | `X-Gitlab-Token: <secret>` (plain equality, constant-time) | `X-Gitlab-Event` | `X-Gitlab-Event-UUID` | `ref` (MR: `object_attributes.target_branch`) | `BRANCH←ref`, `GIT_SHA←checkout_sha` / `object_attributes.last_commit.id` |
  | Bitbucket Cloud | `X-Hub-Signature: sha256=<hex HMAC-SHA256(raw body)>` | `X-Event-Key` | `X-Request-UUID` | `push.changes[0].new.name` | `BRANCH←…`, `GIT_SHA←push.changes[0].new.target.hash` |
  | Generic | `X-Jenkins-Signature: sha256=<hex HMAC-SHA256(raw body)>` | body `event` (default `trigger`) | `X-Jenkins-Delivery` | `ref` | `callback_url←callback_url`, `SENDER←sender` |

- **Rationale**: The provider header names and signature forms are fixed by the senders (spec checklist note), so they are compatibility facts, not internal choices. For GitHub, the spec lists `push`, `pull_request`, `release` and `workflow_dispatch`. The header names for Bitbucket Cloud and GitLab's event UUID are taken from the providers' documented webhook behaviour and must be re-checked against their current documentation in the test vectors (see quickstart).
- **Generic header names** are a decision of this plan (the spec only says "a Jenkins signature header"): `X-Jenkins-Signature` and `X-Jenkins-Delivery`.
- **Alternatives considered**: A single generic signature path for all presets (rejected: GitLab sends a plain token, not an HMAC).

## 8. Parameter path syntax

- **Decision**: A small hand-written parser (`JsonPath`) accepts exactly: `$` for the root (also the empty string after a leading `$`), `.name` for a named field, `[n]` for an array index, and `['name']` or `["name"]` for a field whose name is not an identifier. Any other syntax is rejected when the hook is saved (FR-020). Evaluation returns "not mapped" for a missing path and never throws.
- **Rationale**: FR-020 bounds the syntax to these four forms. Hand-writing it avoids adding a JSON-path library (spec Assumptions: no new dependency). The `net.sf.json` / json-lib classes that core already uses (`JSONObject`, `JSONArray`) give the tree to walk.
- **Alternatives considered**: JsonPath or Jayway libraries (rejected: new dependency, and a much wider grammar than the spec allows).

## 9. Value truncation and encoding

- **Decision**: Mapped values are converted to text (strings as-is, numbers and booleans in canonical JSON form, objects and arrays as compact JSON). They are truncated to 4 KB of UTF-8 at a character boundary, and a truncation note goes on the delivery record (US2 scenario 2).
- **Rationale**: Truncating bytes at a character boundary keeps the output valid UTF-8. The note keeps truncation visible to the developer (SC-005).

## 10. Result callback

- **Decision**: `CallbackNotifier` keeps a persisted "pending" state per delivery, listing its builds. A delivery's builds are final when each build has finished (`RunListener.onFinalized`, which covers aborted builds), or has left the queue without starting (`QueueListener.onLeft` with a cancelled `LeftItem`). When all are final, it posts one JSON body to the callback URL. A queued build that never leaves the queue is finalized by a periodic sweep after a fixed 7-day limit (a plan constant, not an admin setting), recorded as `not-started`.
- **Callback URL source**: the delivery's mapped `callback_url`, else a `callback_url` query parameter, else the hook's configured callback URL (FR-028).
- **Delivery**: `java.net.http.HttpClient` with the proxy from `ProxyConfiguration` (`core/src/main/java/hudson/ProxyConfiguration.java`), following redirects, 10-second timeout (FR-040 can change it). Retries use `jenkins.util.Timer.get()`. Back-off is 5 s, 30 s and 120 s, so three retries after the first attempt, each on a 5xx or connection error (FR-029, spec Assumptions "Callback retry back-off").
- **Result storage**: the final status, latency and the first 4 KB of the response body are stored on the delivery (FR-030).
- **Alternatives considered**: Polling build results (rejected: US5 requires push, not polling). Holding the callback in the dispatcher thread (rejected: builds can take hours).

## 11. Run-level tracking for callbacks and the build cause

- **Decision**: Each started build gets a `WebhookBuildAction` (on the `Run`) carrying the hook ID and delivery ID, and a `WebhookCause` for the "Started by" text. `WebhookCause` extends `hudson.model.Cause`, so it appears in the build's cause list. This is also what the Pipeline Graph View dependency consumes (spec Assumptions).
- **Rationale**: `Cause` is the core mechanism for "started by" text, and `RemoteCause` already exists for the old trigger (`core/src/main/java/hudson/model/Cause.java`). A dedicated subclass keeps webhook builds identifiable without parsing text.

## 12. Parameter filtering

- **Decision**: Build parameters are filtered against the job's `ParametersDefinitionProperty` definitions. Undefined parameters are dropped with a note on the delivery (FR-003, FR-012, US6 scenario 2). Query-string values override mapped values for the same name (FR-012).
- **Rationale**: `ParametersDefinitionProperty` is the source of truth for a job's accepted parameters, and it covers Freestyle and Pipeline jobs (FR-001).

## 13. Administration, migration and the feature switch

- **Decision**: Instance settings are a `GlobalConfiguration` (`WebhookTriggerConfiguration`) with: enabled switch (FR-041), dispatcher workers (default 4, applied by recreating the pool on save), history size per hook (default 500), and callback timeout (default 10 s). Each takes effect without restart, except as noted in plan.md.
- **Migration**: `WebhookJobAction` (a `TransientActionFactory<Job>`, URL `webhooks`) offers **Convert to webhook** as a POST that creates a Generic hook whose `Secret` is the existing `BuildAuthorizationToken` encrypted token (`getEncryptedToken()`), owned by the converting user (FR-042). The remote-trigger banner is added to `core/src/main/resources/hudson/model/AbstractProject/config.jelly`, and the help text is updated (FR-043).
- **Metrics (FR-044)**: in-memory counters per outcome and per-minute bucket, plus queue depth and callback success rate, shown on the admin page. No new metrics library (none is in `pom.xml`).

## 14. Command line and machine-readable API

- **Decision**: CLI commands follow core's `hudson.cli` naming, which turns class names into kebab-case: `ListWebhooksCommand` (`list-webhooks`), `CreateWebhookCommand`, `DeleteWebhookCommand` and `RedeliverWebhookCommand`, each a `CLICommand` in `core/src/main/java/hudson/cli/`. The create command prints the secret once (FR-037). Machine-readable hook and delivery views use `@Exported` beans so that Jenkins' `api/json` mechanism serves them (FR-038). The secret is excluded from exports.
- **Alternatives considered**: A separate REST resource (rejected: `api/json` already exists and matches the rest of core).

## 15. Build, test and conventions

- **Language and build**: Java with Maven, inside Jenkins core (`pom.xml` of `org.jenkins-ci:jenkins-parent`, version `2.591-SNAPSHOT`, parent `org.jenkins-ci:jenkins:2.1413`). New public API is annotated `@since 2.591`. Restricted helpers use `@Restricted(NoExternalUse.class)`. Jelly views and `Messages.properties` live under `core/src/main/resources/jenkins/triggers/webhook/`.
- **Java level**: set by the parent POM, which is not present locally, so the exact release is not confirmed here. Implementation should check it with `mvn help:evaluate` before writing code.
- **Tests**: JUnit 5 with `@WithJenkins` / `JenkinsRule` (org.jvnet.hudson.test). JUnit 4 imports are banned by the build (`ban-junit4-imports` in `pom.xml`). Restart tests use `JenkinsSessionExtension`.
- **Static checks**: spotless (`mvn spotless:apply`, per CONTRIBUTING.md), checkstyle, spotbugs and the enforcer plugin are configured in `pom.xml`.
- **Tooling in this environment**: no JDK or Maven is installed, so the code cannot be compiled or tested here. Implementation tasks must include a build and test run in an environment that has them.
