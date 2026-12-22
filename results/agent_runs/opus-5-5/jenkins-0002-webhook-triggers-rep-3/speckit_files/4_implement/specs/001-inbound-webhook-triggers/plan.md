# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-inbound-webhook-triggers` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-inbound-webhook-triggers/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Give every buildable job (`ParameterizedJobMixIn.ParameterizedJob`: Freestyle, Pipeline, Matrix, …) first-class
inbound webhooks, implemented **in Jenkins core** as a new package `jenkins.webhooks`. A new
`UnprotectedRootAction` serves `POST /webhook/<hook-id>/` (CSRF-exempt through a dedicated `CrumbExclusion`),
authenticates the request per preset (GitHub / GitLab / Bitbucket Cloud / Generic HMAC or token, constant-time),
claims the delivery ID atomically in a per-hook duplicate register, writes the delivery durably to an on-disk
inbox and answers `202 {"delivery": "<id>"}` before any filtering, mapping or scheduling. A bounded worker pool
then filters (event + ref glob), maps payload fields to parameters (small built-in JSON path evaluator over
Groovy's `JsonSlurper` output — no new libraries), authorizes the hook owner (or redelivering user) against each
target job and schedules builds with a `WebhookCause extends Cause.UserIdCause`, so the controller's existing
build-authorization (`QueueItemAuthenticator`) configuration decides the run-time identity exactly as for
**Build Now**. Hooks live in a hidden `WebhookJobProperty` in the job's `config.xml` (secret as `hudson.util.Secret`);
a `WebhookRegistry` holds the validated, authoritative view (hook ID → job, owner, execution fingerprint), and an
`OwnershipGuard` normalizes owner/IDs/secrets on every configuration channel (UI, `config.xml`, `update-job`,
create-from-XML, copy, Job DSL, CasC) using `Items.currentlyUpdatingByXml()` and `ItemListener`. Delivery
history, rejected-attempt summaries, hook change history and the duplicate register are stored beside the job
(`<job root>/webhooks/<hook-id>/`), so they follow renames/moves and disappear with the job. A `CallbackTracker`
(`RunListener` + `QueueListener`, persisted) sends exactly one result `POST` through `ProxyConfiguration`'s
`java.net.http` client to an allow-listed destination, with manual, re-validated redirects and 3 retries.
UI is Jelly (Webhooks page, hook pages, Deliveries tab, global config section, "Convert to webhook" banner);
REST via Stapler `@ExportedBean`; four new CLI commands; metrics exposed as an exported API object.

## Technical Context

**Language/Version**: Java 21 (Jenkins core's supported floor per `JavaVersionRecommendationAdminMonitor`, compiled at the parent POM's release level); Jelly + Stapler views; existing frontend build (Sass/JS under `war/src/main`) only if a small behaviour script is needed.

**Primary Dependencies**: Jenkins core APIs only — Stapler (routing, `@POST`, `@ExportedBean`), XStream (`Items.XSTREAM2`, `XmlFile`, `AtomicFileWriter`), `hudson.util.Secret`, `CrumbExclusion`, `ItemListener` / `RunListener` / `QueueListener` / `SaveableListener`, `ParameterizedJobMixIn`, `Cause.UserIdCause`, `ProxyConfiguration.newHttpClientBuilder()` (`java.net.http`), `jenkins.util.Timer`, `AsyncPeriodicWork`, `GlobalConfiguration` + `@Symbol`, `CLICommand` (args4j), `groovy.json.JsonSlurper`/`JsonOutput` (Groovy already in core), `javax.crypto.Mac`, `MessageDigest.isEqual`, `SecureRandom`. **No new runtime libraries** (spec dependency).

**Storage**: Files under `JENKINS_HOME` (no database, consistent with core): hook definitions in the job's `config.xml`; per-hook sidecar files under `<job root>/webhooks/<hook-id>/` (deliveries, bodies, rejected summaries, hook history, delivery-ID register); durable intake inbox and pending callbacks under `$JENKINS_HOME/webhooks/`; global settings in `jenkins.webhooks.WebhookConfiguration.xml`. See [data-model.md](./data-model.md).

**Testing**: JUnit 5 + `@WithJenkins` / `JenkinsRule` integration tests in `test/src/test/java/jenkins/webhooks/` (HTTP via `JenkinsRule.WebClient`/`java.net.http`, CLI via `CLICommandInvoker`, restarts via `JenkinsSessionExtension`/`RealJenkinsExtension`, permissions via `MockAuthorizationStrategy`); pure unit tests (signature verification, JSON path, glob, masking, URL policy) in `core/src/test/java/jenkins/webhooks/` with JUnit 5 + Mockito; a local callback receiver via an embedded `com.sun.net.httpserver.HttpServer` in tests; Spotless/SpotBugs/access-modifier checks as in the normal build.

**Target Platform**: Jenkins controller (Linux/Windows/macOS JVM), served by Winstone/Jetty; Jenkins weekly line, shipped to the next LTS baseline.

**Project Type**: Feature inside an existing monolithic Java web application (Jenkins core module `core/`, tests in `test/`).

**Performance Goals**: 202 answer within 200 ms p99 at a sustained 50 deliveries/s per controller (SC-002) — the request thread only does a size-bounded body read, HMAC, an in-memory duplicate claim and one durable file write; median provider-send → build-start < 5 s (SC-003) with default 4 workers and quiet period 0.

**Constraints**: Body ≤ 5 MB; inbox ≤ 10,000 waiting deliveries (else 503); mapped values ≤ 4 KB; ≤ 20 hooks/job; history default 500/hook; duplicate IDs remembered ≥ 7 days; callback timeout default 10 s, ≤ 3 retries; secrets never displayed after creation nor written in plaintext to disk or logs; must not alter administrator build-authorization configuration; endpoint must not reveal hook existence to unauthenticated callers beyond 403 vs 404 required by FR-019.

**Scale/Scope**: Controllers with up to tens of thousands of jobs; ~20 hooks/job max; ~50 deliveries/s; ~12 user stories, 54 FRs. Roughly 40–50 new main classes, ~25 Jelly views, ~4 CLI commands, plus localization `Messages.properties` (English only; translations follow the usual community flow).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (no ratified principles). Per the
instruction to decide without asking, the gates below are derived from the repository's own enforced
conventions (`CONTRIBUTING.md`, the Maven build's Spotless/SpotBugs/access-modifier/enforcer checks, and the
Jenkins core security practices). They are evaluated as if they were the constitution.

| # | Gate (derived from repository conventions) | Pre-design | Post-design |
|---|---|---|---|
| G-1 | **Use existing stack, no new runtime dependency** (spec "Dependencies"; core dependency policy) | PASS — JDK + existing core libs only | PASS — research R-4/R-6/R-12 pick JDK/Groovy/json facilities already in core |
| G-2 | **Follow core structure** — Java in `core/src/main/java/<pkg>`, views/`Messages.properties` in `core/src/main/resources/<pkg>`, integration tests in `test/`, unit tests in `core/src/test` | PASS | PASS — see Project Structure |
| G-3 | **Security by default** — permission checks on every Stapler web method, `@POST` + CSRF for state changes, `Secret` for credentials, no secret in UI/API/CLI/logs, untrusted input escaped in Jelly (`escape-by-default`) | PASS | PASS — contracts specify permission + method per endpoint; masking at persistence (R-9) |
| G-4 | **API hygiene** — new Java types `@Restricted(NoExternalUse.class)` unless intended as API; `@since TODO` on public API; Stapler/`@Exported` for REST | PASS | PASS — only `WebhookCause`, `WebhookDeliveryAction` and `WebhookJobProperty` getters are public API (`@since TODO`) |
| G-5 | **Backward compatibility** — "Trigger builds remotely" unchanged; no change to existing job config semantics; existing `config.xml` loads unchanged | PASS | PASS — property absent unless hooks exist; R-15 |
| G-6 | **Tests accompany changes** — `JenkinsRule` integration tests for behaviour, unit tests for logic; tests for each acceptance scenario and the G3 permission matrix | PASS | PASS — quickstart maps scenarios to test classes |
| G-7 | **Localizable UI** — strings in `Messages.properties` / Jelly `${%…}`; accessible design-library components (`l:`, `f:`, `l:copyButton`) | PASS | PASS |
| G-8 | **Feature flag** via `SystemProperties` (`jenkins.webhooks.enabled`) — documented system property | PASS | PASS |

No violations; Complexity Tracking left empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-inbound-webhook-triggers/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── receive-endpoint.md
│   ├── rest-api.md
│   ├── web-ui-actions.md
│   ├── cli.md
│   ├── callback.md
│   └── configuration.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/webhooks/
├── package-info.java
├── WebhookFeature.java               # jenkins.webhooks.enabled flag (SystemProperties)
├── WebhookConfiguration.java         # GlobalConfiguration @Symbol("webhooks"): workers, history size, timeout, allow-list
├── Webhook.java                      # hook definition (AbstractDescribableImpl, @DataBoundConstructor/@DataBoundSetter)
├── WebhookPreset.java                # enum GITHUB/GITLAB/BITBUCKET_CLOUD/GENERIC: headers, known events, ref paths, default mappings
├── ParameterMapping.java             # parameter name ← path
├── WebhookJobProperty.java           # hidden JobProperty holding List<Webhook>; reconfigure() returns this
├── WebhookRegistry.java              # @Extension: hookId → (job, validated owner, execution fingerprint)
├── OwnershipGuard.java               # FR-008..FR-012 normalization for every config channel
├── WebhookItemListener.java          # onCreated/onCopied/onUpdated/onLocationChanged/onDeleted
├── WebhooksAction.java               # job/<name>/webhooks/ (TransientActionFactory<Job>) + Deliveries tab
├── WebhookAction.java                # job/<name>/webhooks/<hook-id>/ (edit, regenerate, take ownership, delete, history)
├── ConvertTokenAction.java           # "Convert to webhook" banner + POST
├── receive/
│   ├── WebhookRootAction.java        # UnprotectedRootAction "webhook"; POST /webhook/<id>/
│   ├── WebhookCrumbExclusion.java
│   ├── SignatureVerifier.java        # per-preset HMAC/token checks, constant time, timestamp window
│   ├── IncomingDelivery.java         # raw request capture (bounded body read, headers, query, source IP)
│   ├── DuplicateRegister.java        # per-hook atomic claim, ≥7-day retention, append log + compaction
│   ├── DeliveryInbox.java            # durable spool $JENKINS_HOME/webhooks/inbox, capacity 10,000
│   └── RejectedAttemptLog.java       # bounded, rate-limited summaries
├── process/
│   ├── DeliveryProcessor.java        # worker pool: parse → filter → map → authorize → schedule
│   ├── PayloadParser.java            # JSON / GitHub form payload= via JsonSlurper
│   ├── JsonPath.java                 # $ .name [n] ['name']
│   ├── RefGlob.java                  # glob matcher for refs
│   ├── ParameterBuilder.java         # ParametersAction per target job (FR-030/031, 4 KB truncation)
│   ├── TargetAuthorizer.java         # FR-013 user exists/active/Build check
│   ├── WebhookCause.java             # extends Cause.UserIdCause (FR-014/015)
│   └── WebhookDeliveryAction.java    # InvisibleAction + QueueAction: links queue item/run ↔ delivery, prevents folding
├── history/
│   ├── Delivery.java                 # @ExportedBean record (masked)
│   ├── DeliveryStore.java            # per-hook files, trimming, lazy index
│   ├── HeaderMasker.java             # FR-041
│   └── HookHistory.java              # created/edited/secret regenerated/ownership changed
├── callback/
│   ├── CallbackTracker.java          # RunListener + QueueListener; persisted pending callbacks
│   ├── CallbackSender.java           # ProxyConfiguration HttpClient, manual redirects, retries
│   └── CallbackUrlPolicy.java        # FR-036 scheme/host/port + admin allow-list + link-local refusal
├── metrics/
│   └── WebhookMetrics.java           # @ExportedBean counters/gauges (FR-054)
└── cli/
    ├── ListWebhooksCommand.java
    ├── CreateWebhookCommand.java
    ├── DeleteWebhookCommand.java
    └── RedeliverWebhookCommand.java

core/src/main/resources/jenkins/webhooks/
├── Messages.properties
├── WebhookConfiguration/config.jelly (+ help-*.html)
├── WebhooksAction/{index,deliveries,new}.jelly
├── WebhookAction/{index,configure,secret,history,example}.jelly
├── ConvertTokenAction/jobMain.jelly
├── history/Delivery/detail.jelly
├── process/WebhookCause/description.jelly
└── metrics/WebhookMetrics/index.jelly

core/src/test/java/jenkins/webhooks/           # unit tests (SignatureVerifier, JsonPath, RefGlob, HeaderMasker,
                                               #   CallbackUrlPolicy, ParameterBuilder, DuplicateRegister, PayloadParser)
test/src/test/java/jenkins/webhooks/           # JenkinsRule integration tests per user story + security matrix
docs/                                          # (no change; user docs live on jenkins.io)
```

**Structure Decision**: Implement as a self-contained package `jenkins.webhooks` inside the existing `core`
module (the PRD replaces a core feature, "Trigger builds remotely", and must be available on every job without
plugins), following the core layout: Java under `core/src/main/java/jenkins/webhooks`, Jelly views and
`Messages.properties` under the mirrored `core/src/main/resources/jenkins/webhooks`, unit tests in
`core/src/test/java/jenkins/webhooks`, and `JenkinsRule` integration tests in `test/src/test/java/jenkins/webhooks`.
No new Maven modules.

## Phase 0 / Phase 1 outputs

- [research.md](./research.md) — 24 decisions (R-1 … R-24), no remaining NEEDS CLARIFICATION.
- [data-model.md](./data-model.md) — entities, fields, validation, state transitions, on-disk layout.
- [contracts/](./contracts/) — receive endpoint, REST API, UI actions, CLI, callback payload, configuration formats.
- [quickstart.md](./quickstart.md) — runnable validation scenarios mapped to user stories and tests.

## Post-Design Constitution Re-check

Re-evaluated after Phase 1 (see table above, "Post-design" column): all gates PASS. The design introduces no new
module, no new dependency and no public API beyond the three documented types. Residual risks (provider-body
replay with a new delivery ID; DNS-rebinding window between callback address check and connect) are accepted and
documented in research.md R-10/R-17, consistent with the spec's "Residual risk accepted".

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| — | — | — |
