# Research: Inbound Webhook Triggers

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

This file resolves every open technical question in the plan's Technical Context, records the design decisions (each with rationale and alternatives), and records where the specification conflicts with itself or with the codebase. The codebase facts below were checked in this repository (Jenkins core 2.1413, `pom.xml`, `core/`, `test/`). Items marked **to verify** name a Jenkins API that is confirmed to exist but whose exact behaviour must be checked during implementation.

## Resolved Technical Context

| Question | Resolution | Evidence |
|----------|------------|----------|
| Language and version | Java 21; JDK 25 also supported | CONTRIBUTING.md (line 12) |
| UI technology | Stapler + Jelly views; external JS only | Existing `core/src/main/resources/.../*.jelly` pattern; Content Security Policy in `core/src/main/java/jenkins/security/csp/` |
| Build/test framework | Maven; JUnit 5; `JenkinsRule` from jenkins-test-harness; `test/` module for behaviour tests | `test/src/test/java/hudson/*Test.java` use `JenkinsRule`; `ban-junit4-imports` in `pom.xml` |
| Restart testing | `RestartableJenkinsRule` from jenkins-test-harness | **To verify**: not yet used in this repository's tests (grep found no use); confirm it is on the `test` module's classpath |
| JSON | `net.sf.json` (json-lib) already a dependency of `core/pom.xml` | `core/pom.xml` line ~347 |
| Secret storage | `hudson.util.Secret` (encrypted in XML) | `core/src/main/java/hudson/util/Secret.java`; `BuildAuthorizationToken` uses it for the remote-trigger token |
| Unauthenticated root endpoint | `hudson.model.UnprotectedRootAction` | `core/src/main/java/hudson/model/UnprotectedRootAction.java` |
| CSRF exclusion | `hudson.security.csrf.CrumbExclusion` | Existing: `hudson/cli/CliCrumbExclusion.java`, `jenkins/security/ApiCrumbExclusion.java` |
| Per-job persistence | `hudson.XmlFile`; job root directory via `Job.getRootDir()` | `core/src/main/java/hudson/XmlFile.java` |
| Start a build as the owner | `User.impersonate2()`, `ACL.as2(Authentication)`, `ParameterizedJobMixIn.scheduleBuild2(...)` | `core/src/main/java/hudson/model/User.java:427`, `hudson/security/ACL.java:477`, `jenkins/model/ParameterizedJobMixIn.java:133` |
| Cause shown as start reason | Subclass of `hudson.model.Cause` | `Cause.RemoteCause` at `core/src/main/java/hudson/model/Cause.java:537` as the model |
| Queue and run events | `QueueListener`, `RunListener` | `core/src/main/java/hudson/model/queue/QueueListener.java`, `hudson/model/listeners/RunListener.java` |
| Job rename, copy, delete | `ItemListener.onRenamed/onCopied/onDeleted` | `core/src/main/java/hudson/model/listeners/ItemListener.java:88,114,128` |
| Startup ordering | `InitMilestone.JOB_LOADED`, `COMPLETED` | `core/src/main/java/hudson/init/InitMilestone.java` |
| Job-level pages | `TransientActionFactory<Job>` returning `Action`s | `core/src/main/java/jenkins/model/TransientActionFactory.java`, `jenkins/model/Tab.java` |
| Outbound HTTP with proxy | `hudson.ProxyConfiguration` | `core/src/main/java/hudson/ProxyConfiguration.java` |
| Timers | `jenkins.util.Timer` | `core/src/main/java/jenkins/util/Timer.java` |
| System properties | `jenkins.util.SystemProperties` | `core/src/main/java/jenkins/util/SystemProperties.java` |
| Public API marking | `@since TODO` (filled by `update-since-todo.py`) | `update-since-todo.py`; 5 existing `@since TODO` in core |
| Formatting | `mvn spotless:apply` | CONTRIBUTING.md line 130 |
| Performance | 200 ms p99 ack at 50/s; 5 s median push-to-start | Spec FR-016, SC-006, SC-007 |

## Design decisions

### D-01 Package and placement

- **Decision**: New package `jenkins.webhook` in `core/`, with Jelly views under `core/src/main/resources/jenkins/webhook/`.
- **Rationale**: Every job type must offer the page (FR-001), the remote-trigger banner and help are core concerns (FR-045/FR-046), and Pipeline Graph View needs a `Cause` type that core owns.
- **Alternatives considered**: A separate plugin. Rejected: it would need core hooks for job properties and the start-reason cause that the spec wants available to all of Jenkins, and it would ship the feature later than core.

### D-02 Webhook configuration as a `JobProperty`

- **Decision**: `WebhookJobProperty` holds the webhooks and is added to a job the first time a webhook is created.
- **Rationale**: Job properties are saved in `config.xml` for every job type, so export, re-import and configuration-as-code round-trip them (FR-043). Secrets go through `Secret`, so they are stored encrypted. Owner is stored as the user id.
- **Alternatives considered**: A separate file per job. Rejected: it would not round-trip through `config.xml` and would need its own export code.

### D-03 Delivery storage

- **Decision**: One directory per delivery: `$JENKINS_HOME/jobs/<job>/webhooks/<webhook-id>/deliveries/<delivery-dir>/` containing `delivery.xml` (metadata, headers, outcome, reason, parameters, builds, callback result, links) and `body` (the raw bytes). The store keeps at most 500 directories per webhook and deletes the oldest on each write.
- **Rationale**: Bodies can be 5 MB (FR-036). Rewriting one growing XML file per delivery would be expensive, and XStream escaping of large text is wasteful. Directories also follow the job when it is renamed or moved, and are removed with the job.
- **Alternatives considered**: One XML file per webhook (rejected for the rewrite cost above); an embedded database such as H2 (rejected: a new dependency, which the spec excludes).

### D-04 Reception: `UnprotectedRootAction` and `CrumbExclusion`

- **Decision**: `WebhookReceiver` implements `UnprotectedRootAction` with URL name `webhook`, and `getDynamic(id)` returns a `WebhookEndpoint` whose `@RequirePOST doIndex` handles deliveries. `WebhookCrumbExclusion` exempts only the `/webhook/` path prefix from the crumb check.
- **Rationale**: This is the core mechanism for unauthenticated, signature-authenticated endpoints. Limiting the exclusion to one path keeps CSRF protection for the rest of Jenkins.
- **Ordering inside `doIndex`**: (1) read the body up to 5 MB + 1 byte before touching any request parameter, because form parsing would consume the stream; (2) extract query parameters from the raw query string only, so the form field `payload` is never treated as a build parameter; (3) look up the webhook by id (unknown → `404`, nothing recorded); (4) authenticate by preset signature (failure → `403`, recorded `rejected`); (5) check enabled (disabled → `202`, recorded `disabled`); (6) duplicate check and insert under a per-webhook lock; (7) persist; (8) enqueue; (9) `202`, or `503` if the queue is full (recorded `dropped`).
- **Alternatives considered**: Authenticating before the enabled check was chosen over checking enabled first (see D-10).
- **Alternatives rejected**: Using API tokens for senders (requires Jenkins users on the sender side, which the spec excludes).

### D-05 Acknowledge first, process asynchronously, durable acceptance

- **Decision**: Steps 1-8 of D-04 run on the request thread. The record is written as `accepted` before the `202` is sent. Processing runs on `DeliveryQueue`, a `ThreadPoolExecutor` with a bounded `LinkedBlockingQueue` (capacity 10,000; default 4 core threads; resized when the global configuration is saved). When the queue is full, the record is updated to `dropped` and `503` is returned.
- **Rationale**: FR-015 and FR-016 require acknowledgement before processing and within 200 ms at p99. A persisted `accepted` state survives restart: on startup, `accepted` records that have no scheduled builds are re-enqueued (edge case: accepted deliveries are processed after restart).
- **Known limitation (R-2)**: A crash between scheduling a build and writing its queue reference can start the build twice after restart. The window is narrow. The mitigation is to write the queue reference before scheduling where the API allows; otherwise this is recorded as a residual risk for the security/operations review.

### D-06 Duplicate detection and the `dropped` outcome (spec conflict C-1)

- **Decision**: A new delivery is a duplicate when an earlier delivery to the same webhook with the same provider delivery ID has an outcome other than `rejected`, `disabled` or `dropped` (that is, `accepted`, `triggered`, `filtered` or `failed`). A delivery recorded as `duplicate` is never itself the match: the original it points to is.
- **Rationale**: The spec says a provider retry after `503` must be processed (edge case: "the sender receives 503 so the provider can retry"), but FR-030 as written ("any outcome other than rejected or disabled") would make the retry of a `dropped` delivery a duplicate that starts nothing. Excluding `dropped` alongside `rejected` and `disabled` is the only reading that makes both requirements true.
- **Spec change needed**: FR-030 should list `dropped` explicitly. Recorded here, not edited in the spec, because the spec is not this step's output.

### D-07 Owner authority and permission check

- **Decision**: The owner's `Authentication` is obtained with `User.impersonate2()`; the Build check (`job.hasPermission(Item.BUILD)`) and `scheduleBuild2` run inside `ACL.as2(auth)`. If the owner's user record is missing or the check fails, the delivery records `failed` for that job with the reason "owner cannot build this job" (FR-029, US5-4) and the other jobs still run.
- **Rationale**: This is the standard way to act as another user in Jenkins core, and it guarantees "never start a build the owner could not start with Build Now".
- **Alternatives considered**: Checking permission at configuration time only. Rejected: the spec requires the check at delivery time (Assumptions: owner permissions are checked at delivery time).

### D-08 Build completion tracking and callbacks

- **Decision**: Each started build carries a `WebhookCause` (delivery id, webhook id, owner). `BuildTracker` listens to `RunListener.onStarted`/`onCompleted` to record the build number and result on the delivery, and to `QueueListener.onLeft` to record items cancelled from the queue (result: cancelled). When every build of a delivery has a final result, the delivery's callback is sent.
- **Rationale**: The `Cause` is how the start reason is recorded and shown (FR-036; Pipeline Graph View). The queue item's cancellation must be observed so that a cancelled build still counts (edge case).
- **Persistence**: The delivery stores queue item ids and build references, so after a restart the tracker re-attaches to pending deliveries and still sends callbacks.
- **Verified (T004)**: `QueueListener.onLeft` reports every cancellation with `LeftItem.isCancelled()` true. All cancel paths (`Queue.cancel(Task)`, `Queue.cancel(Item)`, `Queue.clear()`) call `Item.cancel(Queue)`, which enters a `LeftItem(Item)` whose `outcome` is null (`core/src/main/java/hudson/model/Queue.java:2602`, `:2933`, `:2956`). Items that start enter through `LeftItem(WorkUnitContext)` with a non-null outcome (`Queue.java:2927`), so they are not reported as cancelled.

### D-09 Callback sending

- **Decision**: `CallbackSender` uses `java.net.HttpURLConnection` opened via `ProxyConfiguration`, with connect and read timeouts of 10 s, `setInstanceFollowRedirects(true)` (FR-033), and retries on 5xx or connection failure at waits of 5 s, 20 s and 60 s (three retries; "increasing waits" per US9-3). The retries are scheduled with `jenkins.util.Timer`. The final status, latency and the first 4 KB of the response body are stored on the delivery.
- **Rationale**: `HttpURLConnection` is what core already uses for outbound requests and honours the administrator's proxy settings. It does not follow redirects across protocols (https to http); this is accepted and noted in the callback contract.
- **Alternatives considered**: `java.net.http.HttpClient`. Rejected: it ignores `ProxyConfiguration` unless wired manually, which would diverge from the rest of core.

### D-10 Signature check before the enabled check

- **Decision**: Authentication (D-04 step 4) precedes the enabled check (step 5).
- **Rationale**: A disabled webhook otherwise answers `202` to anyone, so unauthenticated senders could fill the history with unverified bodies under `disabled` and learn the enabled state. Checking the signature first means only holders of the secret can produce `disabled` records. The spec's edge case ("sender gets 202, recorded disabled") is satisfied for every correctly signed delivery.

### D-11 Body size and status codes

- **Decision**: A body larger than 5 MB is answered `413 Payload Too Large` and recorded as `rejected` with "body too large". Its signature cannot be verified because it was not read, so it is recorded without the signature check.
- **Rationale**: The spec fixes the outcome (`rejected`) and the reason but not the HTTP status. `413` is the HTTP-standard status and tells the sender why. This is recorded as a choice, not a spec conflict.

### D-12 JSON path notation

- **Decision**: `JsonPath` parses `$`, `.name`, `['quoted name']`, `[n]`, and evaluates against a `net.sf.json` tree. Syntax errors make a mapping row invalid at save time (validation message in the form), not at delivery time.
- **Rationale**: FR-026 needs only these forms. A library would be a new dependency, which the spec rules out.

### D-13 Webhook change history

- **Decision**: Each webhook keeps its history (creation, edits naming the fields changed, secret regeneration, ownership changes) in `WebhookJobProperty` data, capped at 200 entries per webhook, oldest removed first. The secret never appears in history; only the fact of regeneration is recorded.
- **Rationale**: FR-011 requires visible history; the cap bounds `config.xml` growth. The 200 figure is a chosen default, not from the spec.

### D-14 Secrets, identifiers and comparison

- **Decision**: Webhook identifiers and generated secrets come from `SecureRandom` (identifier: 32 hex characters; secret: 32 random bytes, Base64URL). Signatures are compared with `MessageDigest.isEqual` on the byte arrays. GitLab's custom secret (FR-006) must be at least 16 characters.
- **Rationale**: Identifiers appear in URLs and must be unguessable (`404` for unknown ids reveals nothing). Constant-time comparison avoids timing leaks. The 16-character minimum for user-entered GitLab tokens is a chosen default.

### D-15 CLI placement

- **Decision**: CLI commands (`list-webhooks`, `create-webhook`, `delete-webhook`, `redeliver-delivery`) extend `CLICommand` in `jenkins.webhook.cli`, registered with `@Extension`.
- **Rationale**: Keeps the feature in one package. `CLICommand` is the existing extension point for `hudson.cli` commands.
- **Alternatives considered**: Placing them in `hudson.cli`. Rejected: it would split the feature across packages.

### D-16 Job copy

- **Decision**: `ItemLifecycleListener.onCopied` regenerates every webhook identifier and secret on the copy, and does not copy delivery history.
- **Rationale**: Two jobs sharing a webhook id would make the registry ambiguous, and a copied job must not accept the original's senders.
- **Alternatives considered**: Keeping the copied secret. Rejected: a copied job would accept the original's senders, which is surprising and unsafe.

### D-17 Administration settings

- **Decision**: `WebhookFeature` reads system property `jenkins.webhook.enabled` (default `true`). When false, `/webhook/` answers `404` and the Webhooks and Deliveries pages are hidden. `WebhookGlobalConfiguration` (a `GlobalConfiguration`, admin only) holds worker count (default 4), history size (default 500) and callback timeout (default 10 s). Worker count changes take effect on save; history size and timeout apply to new deliveries and callbacks.
- **Rationale**: The spec asks for a system property for the whole feature and one place for the three numeric settings (FR-044). `GlobalConfiguration` is Jenkins' place for admin settings.

### D-18 Metrics

- **Decision**: `WebhookMetrics` keeps in-process counters and simple summaries (deliveries by outcome, acknowledgement latency, queue depth, delivery-to-start time, callback success rate). They are exposed through the admin-only JSON API on the global configuration page.
- **Rationale**: FR-047 asks for the numbers, not a backend. Core has no metrics backend of its own that is not a plugin (`micrometer-observation` is present on the classpath but is not a registry); integration with a metrics plugin can follow later.

### D-19 UI refresh and CSP

- **Decision**: The Deliveries page loads its rows from the JSON API and refreshes every 5 s from `deliveries.js` (an external file). Expansion uses native `<details>` elements, so no inline script is needed.
- **Rationale**: Jenkins' Content Security Policy blocks inline script; the spec accepts a few-second refresh instead of push (Assumptions: Deliveries tab refresh).

### D-20 Redelivery

- **Decision**: Redeliver runs `DeliveryProcessor` on the stored body, headers and query string with the current webhook configuration, creates a new delivery with id `<original>-r<n>` (n counted from the original, per the edge case), links it to the original, skips the signature check (FR-039), and is offered only to users with `Item.BUILD` on a non-`rejected` delivery (FR-040).
- **Rationale**: Build rights are required because redelivery starts builds (spec Assumptions: redeliver is limited to users who can build the job; a deliberate change from the PRD to be confirmed by the product manager).

### D-21 Remote-trigger migration

- **Decision**: `RemoteTriggerMigration` shows a banner on jobs with a `BuildAuthorizationToken` (FR-045). **Convert to webhook** (POST, `Item.CONFIGURE`) creates a Generic webhook using the old token as its secret, owned by the converting user. The old `buildWithParameters?token=` path is unchanged.
- **Rationale**: Matches US10 and keeps the old mechanism working until 2028.
- **Verified (T004)**: core has no extension point that adds a banner to every job's main page. `hudson/model/Job/index.jelly` renders a fixed layout with no hook for it. Decision: the banner is shown on the job's Webhooks page, which every job type has (FR-001), and the remote-trigger help file points to that page (FR-046). The job main page is unchanged.

## Spec conflicts and gaps found during research

| ID | Where | Issue | Resolution in this plan |
|----|-------|-------|-------------------------|
| C-1 | FR-030 vs edge case "503 so the provider can retry" | A `dropped` delivery is "accepted" under FR-030's wording, so the retry would be a duplicate that starts nothing | Exclude `dropped` from duplicate detection (D-06). Spec should list it explicitly. |
| C-2 | FR-019 vs FR-013/FR-021 | Ordering of enabled and signature checks is not stated | Signature first (D-10). |
| C-3 | Edge case "body larger than 5 MB" | HTTP status not stated; signature cannot be checked on an unread body | `413`, recorded `rejected` (D-11). |
| C-4 | FR-033 "follow redirects" | `HttpURLConnection` does not follow https-to-http redirects | Accepted and documented in the callback contract. |
| C-5 | FR-034 vs FR-033 | Callback retry waits are "increasing" but not specified | 5 s, 20 s, 60 s (D-09). |

## Risks carried forward

| ID | Risk | Owner / next step |
|----|------|-------------------|
| R-1 | Disk: 500 deliveries × 5 MB bodies × 20 webhooks = up to 50 GB per job in the worst case. Typical GitHub payloads are KB-sized, but the bound is large. | Administrators should be able to lower history size (D-17). Security/operations review to decide whether a per-body cap below 5 MB or a total-size cap is needed. |
| R-2 | Crash between scheduling and recording a build can start it twice after restart. | Write the queue reference before scheduling where possible; otherwise review in the restart test (WebhookRestartTest). |
| R-3 | Query-string parameters are not covered by the signature (spec Assumptions). A captured signed body can be replayed with different query parameters unless the provider's delivery id repeats. | Already flagged in the spec and in the checklist for the security review; HTTPS required. |
| R-4 | Callback targets are not host-restricted (spec Assumptions). A caller holding the secret can name any callback address. | Flagged for the administrator team (spec Assumptions); not changed here. |
| R-5 | Callbacks wait without time limit; a stuck queue item delays its callback indefinitely and keeps the tracker entry in memory. | Persisted tracker state limits memory to pending deliveries; a time limit is a later setting (spec Assumptions). |
| R-6 | Pipeline Graph View must show the webhook start reason (spec Dependencies), owned by another team. | Provide `WebhookCause` as the stable interface; coordinate with the Pipeline UX team. |
| R-7 | Unauthenticated endpoint can be used to fill history with `rejected` records. | Bounded by 500 per webhook and the 5 MB limit; rate limiting is out of scope (spec). |
