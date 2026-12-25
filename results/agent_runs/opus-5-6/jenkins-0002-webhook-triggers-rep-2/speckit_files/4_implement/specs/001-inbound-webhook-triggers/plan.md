# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-inbound-webhook-triggers` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-inbound-webhook-triggers/spec.md`

## Summary

Every buildable job gets up to 20 webhooks. Each has its own URL, secret, filters, parameter mappings, extra target jobs and optional result callback.

The feature lives in Jenkins core, in a new package `jenkins.webhooks`:

- **Hooks** are a `JobProperty`, so they are part of `config.xml`.
- **Deliveries** are received by a servlet filter that runs *before* authentication. It checks the signature, stores the delivery durably, and answers `202`.
- **A small worker pool** then filters, maps parameters and queues builds, writing its intent to disk before each start so that a restart never starts a job twice.
- **Builds run as the hook owner**, through a high-priority `QueueItemAuthenticator`.
- **Callbacks** go through a small HTTP client that connects only to an address it has already checked.

Reasons and rejected alternatives are in [research.md](./research.md) (R1 to R20).

## Technical Context

**Language/Version**: Java 21 (the build also supports JDK 25); Jelly views; JavaScript and SCSS built by webpack

**Primary Dependencies**: Existing core only: Stapler, XStream, Spring Security, Jakarta Servlet, Ant `SelectorUtils`, `jenkins.util.Timer`. No new runtime dependency

**Storage**: Files under `JENKINS_HOME`. Hooks are in the job's `config.xml`; delivery state is in `<job root>/webhooks/<hook-id>/`; settings are a `GlobalConfiguration` file

**Testing**: JUnit 5 and Mockito in `core/src/test`; `JenkinsRule` (`@WithJenkins`) and `RealJenkinsExtension` in `test/src/test`; Vitest in `src/test/js`

**Target Platform**: Jenkins controller on any supported OS and servlet container

**Project Type**: Web application (existing multi-module Maven project)

**Performance Goals**: 50 deliveries/s per controller with p99 acknowledgement under 200 ms; median push to build start under 5 s with a free executor

**Constraints**: Body limit 5 MB; an acknowledged delivery survives a crash; at most one start per target job per delivery ID; no disk or network I/O by this feature while holding the `Queue` lock

**Scale/Scope**: 20 hooks per job; 500 deliveries plus 100 rejected per hook; 7-day duplicate memory, sized for a sustained 100,000 deliveries/day per controller (50/s is a burst rate)

No `NEEDS CLARIFICATION` items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so it defines no gates. The repository's own conventions were used instead:

| Convention | Before research | After design |
|---|---|---|
| No new runtime dependency in core | Pass | Pass: JSON reader and callback client are small internal classes (see Complexity Tracking) |
| New types are `@Restricted(NoExternalUse.class)` until an API is wanted; public API carries `@since TODO` | Pass | Pass: no public Java API is added |
| State-changing web methods use `@RequirePOST`/`@POST` and an explicit permission check | Pass | Pass: see [web-api-and-cli.md](./contracts/web-api-and-cli.md) |
| Jelly uses `escape-by-default='true'`; no inline scripts (CSP) | Pass | Pass: scripts are in a webpack bundle |
| User-visible text is in `Messages.properties` or `.properties` files | Pass | Pass |
| Behaviour is covered by automated tests | Pass | Pass: see Test Strategy |

## Project Structure

### Documentation (this feature)

```text
specs/001-inbound-webhook-triggers/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── delivery-endpoint.md     # POST /webhook/<hook-id>/, signatures, presets
│   ├── result-callback.md       # outbound POST and destination rules
│   ├── web-api-and-cli.md       # pages, JSON API, CLI, permissions
│   └── job-configuration.md     # config.xml format and submission rules
└── tasks.md                     # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/webhooks/
├── WebhookJobProperty.java          # list of hooks on a job; setOwner() applies the submission rules
├── Webhook.java, ParameterMapping.java, WebhookPreset.java
├── WebhookRegistry.java             # hook ID -> job and current hook; rename, copy, delete listeners
├── WebhookPermissions.java          # the only implementation of FR-003 to FR-006
├── WebhookSubmissionCheck.java      # refuses bad config.xml before the job is changed
├── WebhookSettings.java             # GlobalConfiguration
├── WebhookMetrics.java, WebhooksManagementLink.java
├── receive/   WebhookFilter, SignatureVerifier, QuerySignature, DeliveryIds
├── payload/   JsonReader (strict, records offsets), JsonPath, EventInfo, RefMatcher
├── delivery/  Delivery, TargetRecord, DeliveryStore, SeenIds, RejectedLog, ChangeLog, Redaction
├── process/   DeliveryProcessor, BuildStarter, WebhookCause, WebhookBuildAction,
│              WebhookQueueItemAuthenticator, BuildTracker, DeliveryRecovery
├── callback/  CallbackSender, CallbackHttpClient, DestinationPolicy
├── ui/        WebhooksAction (Tab), WebhookPage, DeliveriesPage, DeliveryPage, RemoteTriggerConversion
└── cli/       ListWebhooksCommand, CreateWebhookCommand, DeleteWebhookCommand, RedeliverWebhookCommand

core/src/main/resources/jenkins/webhooks/      # Jelly views, help, Messages.properties
core/src/main/resources/META-INF/web-fragment.xml              # register WebhookFilter before authentication-filter
core/src/main/java/hudson/model/AbstractItem.java              # updateByXml calls WebhookSubmissionCheck
core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly   # pointer to Webhooks
war/src/main/webapp/help/project-config/triggerRemotely.html               # pointer to Webhooks
war/src/main/resources/images/symbols/webhook.svg

src/main/js/pages/project/webhooks.js      # dialogs, one-time secret, URL generator
src/main/scss/pages/_webhooks.scss
webpack.config.js                          # new entry "pages/project/webhooks"

core/src/test/java/jenkins/webhooks/       # unit tests
test/src/test/java/jenkins/webhooks/       # integration and restart tests
src/test/js/webhooks.test.js
```

**Structure Decision**: Extend the existing `core`, `war`, `test` and front-end source trees. All feature code is in one package tree. Only `AbstractItem.java`, `web-fragment.xml`, `webpack.config.js` and the two remote-trigger texts change among existing files, apart from the SCSS index.

## Design Overview

### Receiving a delivery

`WebhookFilter` runs these steps in order. Any failure ends the request with the status shown.

1. Match `/webhook/<hook-id>` with an optional final slash. All other paths continue down the filter chain unchanged.
2. Feature switched off → `404`. Jenkins still starting or stopping → `503`. Method is not `POST` → `405`.
3. Look up the hook ID → `404`.
4. Read at most 5 MB of raw bytes → `413`. A global limit on bytes being read protects memory → `503`.
5. Verify the body proof, then the query proof → `403`, plus a `rejected` entry.
6. Validate the delivery ID → `400`.
7. Hook disabled → record as `disabled`, `202`.
8. Reserve a backlog place → `503`.
9. Claim the delivery ID. If already claimed, wait for the first copy to be stored, then record as `duplicate`, `202`. If the first copy could not be stored, this copy takes over the claim.
10. Write and fsync the delivery. On failure release the claim → `503`. Otherwise `202`, and hand over to the workers.

The filter never reads the session, cookies or `Authorization`, and never calls `getParameter`, which would consume the body.

### Processing a delivery

1. Reload the hook. Deleted hooks start nothing.
2. Parse JSON, determine event and ref, apply filters.
3. Extract mapped values and overlay query values.
4. For each distinct target job: check the owner, permission, job state and parameter values. Record a reason for each skip.
5. Save `STARTING` with fsync, call `Queue.schedule2`, then record the queue item ID, which is saved with the next target or the outcome (each save costs two `fsync`s, and recovery finds the item without it).
6. Outcome is `triggered` if any target started, else `failed`.

`BuildTracker` follows queue items and builds to completion. When all are done it hands the delivery to `CallbackSender`.

### Restart

`DeliveryRecovery` runs after jobs and the queue have loaded:

| State on disk | Action |
|---|---|
| Not yet processed | Process normally |
| Target not yet `STARTING` | Start it |
| Target `STARTING`, matching queue item or build found | Link it |
| Target `STARTING`, nothing found | Mark `UNKNOWN`: "may already have started; not started again" |
| Target queued, neither item nor build found | Complete as not built |
| Callback waiting or interrupted | Resume; an interrupted attempt counts as one attempt |

### Who can do what

All routes call `WebhookPermissions`. There are three entry points:

- **UI and CLI** call it directly.
- **`config.xml` updates** are parsed into a detached copy and checked *before* the live job is touched, so a refusal leaves the job unchanged.
- **Every hook that reaches a job** passes through `WebhookJobProperty.setOwner`, which fixes owner, creator, editor and timestamps and disables anything the first check did not approve. This is the safety net for copy, create, races and plugins.

Submission rules are in [job-configuration.md](./contracts/job-configuration.md).

## Requirement Coverage

| Requirements | Where |
|---|---|
| FR-001 to FR-011 | `WebhookJobProperty`, `WebhookPermissions`, `WebhookSubmissionCheck`, `WebhookRegistry`; R2, R3, R4 |
| FR-012 to FR-019 | `receive/`; [delivery-endpoint.md](./contracts/delivery-endpoint.md); R1, R5, R6, R7 |
| FR-020 to FR-024 | `payload/`, `BuildStarter`; R8, R9, R10 |
| FR-025 to FR-027 | `BuildStarter`, `WebhookQueueItemAuthenticator`, `WebhookCause`; R11, R12 |
| FR-028 to FR-031 | `SeenIds`, `DeliveryStore`, `DeliveryRecovery`; R13, R14 |
| FR-032 to FR-037 | `BuildTracker`, `callback/`; [result-callback.md](./contracts/result-callback.md); R15, R16 |
| FR-038 to FR-046 | `delivery/`, `ui/`; R14, R17 |
| FR-047 to FR-049 | `cli/`, `ui/`, `WebhookJobProperty` |
| FR-050 to FR-055 | `WebhookSettings`, `RemoteTriggerConversion`, `ChangeLog`, `WebhookMetrics`; R18, R19 |

SC-011 and SC-012 are measured after release and need no code beyond FR-055.

## Test Strategy

| Level | Covers |
|---|---|
| Unit (`core/src/test`) | Published GitHub and Bitbucket signature vectors; query signature and non-interchangeability; JSON reader limits and offsets; paths; ref patterns; event tables; address policy including IPv6-embedded IPv4; body masking; `SeenIds` concurrency |
| Integration (`test/src/test`) | Every acceptance scenario; a permission matrix across UI, CLI, API and `config.xml` (SC-005); a secret-leak sweep over pages, API, logs and files (SC-007); fold and identity rules; callback receiver with redirects and DNS changes |
| Restart (`RealJenkinsExtension`) | Kill at each write point: before processing, during `STARTING`, while waiting for a callback (SC-004, SC-009) |
| Load (manual, see quickstart) | 50 deliveries/s, acknowledgement latency, build scheduling delay (SC-002, SC-010) |
| Front end (Vitest) | Dialog behaviour, one-time secret, URL generator |

## Suggested Delivery Order

1. **Foundation**: hook model, permissions, submission check, registry, settings, feature switch.
2. **P1**: endpoint, storage, duplicates, processing, identity, parameters, history pages, restart recovery.
3. **P2**: also-start jobs, ownership, redelivery, callbacks, signed query URLs.
4. **P3**: conversion, CLI, remaining API, metrics page.

The submission check belongs in the first step. Without it, any released hook could be reassigned to an administrator through `config.xml`.

## Points to Confirm

These were decided without a reviewer. None blocks implementation.

1. **GitLab delivery ID (differs from FR-019).** `webhook-id` and `Idempotency-Key` are preferred, with `X-Gitlab-Event-UUID` as fallback. GitLab documents that the event UUID is shared by recursive webhooks, so distinct events could be dropped as duplicates (R7).
2. **GitHub manual "Redeliver" is a duplicate.** GitHub reuses the delivery ID, so FR-028 applies. Users should redeliver from Jenkins. GitHub also does not retry automatically, unlike the story 4 example.
3. **Ref deletions are `filtered`.** There is no revision to build (R9).
4. **The default quiet period is not applied.** It is 5 s, which alone would break SC-003. A job's own quiet period is honoured (R11).
5. **Webhook builds do not merge in the queue with builds of another identity.** Merging would run one of them as the wrong user (R12).
6. **Callbacks through a proxy use `CONNECT` to a checked address, for HTTP too.** Some proxies refuse this for port 80, and the callback then fails with a clear reason (R16).
7. **The spec's accepted risks stand**, notably that anyone who can change a target job influences what runs as the hook owner.

## Complexity Tracking

The constitution defines no gates, so there are no violations. These additions are larger than a reviewer might expect:

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Internal JSON reader | Needs depth limits, exact values, and source offsets for masking sensitive values in the body | `json-lib` reinterprets strings that look like JSON or `null`, and has no offsets; Jackson is a banned core dependency |
| Internal callback HTTP client | FR-035 requires checking the address actually contacted | `java.net.http.HttpClient` resolves names itself, so DNS can change between check and connection |
| Check in `AbstractItem.updateByXml` | A refusal must happen before the live job is modified | `JobProperty.setOwner` runs after the job's fields have been replaced |
