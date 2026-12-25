# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-inbound-webhook-triggers` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-inbound-webhook-triggers/spec.md`

## Summary

Add first-class, per-job **hooks** to Jenkins core. A public `UnprotectedRootAction` at `/webhook/<hook-id>/` authenticates each POST against the raw body (HMAC or token, by preset), persists the delivery, answers `202`, and hands it to a per-hook ordered background executor. The processor filters, maps parameters, and starts builds for the hook's job and its also-start jobs as the hook owner (`ACL.as2` plus a fresh `Item.BUILD` check per job, failing closed). A callback dispatcher posts one signed JSON result when all builds of a delivery finish. Hooks live on the job as a `JobProperty`. Deliveries are stored as files under the job's root directory. A per-job **Webhooks** page and **Deliveries** tab, CLI commands, REST JSON, an admin settings page and the "Convert to webhook" action complete the feature. Decisions D1–D14 in the spec are adopted unchanged. The plan answers D1's residual-risk question in `research.md` §R3.

## Technical Context

**Language/Version**: Java 17 (core baseline of this checkout, Jenkins 2.591), Jelly views, Stapler, minimal JS under `core/src/main/resources`/`src/main` following existing patterns

**Primary Dependencies**: Jenkins core APIs only: Stapler, `Queue`/`ParameterizedJobMixIn`, `ACL`/`Item.BUILD`, `hudson.util.Secret`, `ProxyConfiguration`, `Timer`, `XStream2`/`XmlFile`, `CLICommand`, `CrumbExclusion`. JDK `javax.crypto.Mac` and `MessageDigest.isEqual`. No new third-party libraries

**Storage**: Hook configuration in job `config.xml` (via `JobProperty`, secret as `hudson.util.Secret`). Deliveries as one file per delivery under `<job rootDir>/webhooks/<hook-id>/deliveries/`, plus a per-hook `seen-ids` index (7-day dedupe) and a `pending/` spool for accepted-but-unprocessed deliveries. Admin settings in a `GlobalConfiguration` XML file

**Testing**: JUnit 5 with `JenkinsRule` in `test/src/test/java/jenkins/webhook/`, plain unit tests in `core/src/test/java/jenkins/webhook/`; `mvn -pl core,test test -Dtest='jenkins.webhook.*'`; Jelly/i18n checks as run by existing builds; Spotless/Checkstyle as configured by the repository

**Target Platform**: Jenkins controller (any servlet-container platform Jenkins supports)

**Project Type**: Single multi-module Maven project (Jenkins core); feature lives in `core`, tests in `core` and `test`

**Performance Goals**: Acceptance under 200 ms p99 at 50 deliveries/s (SC-004); median push-to-build-start under 5 s (SC-007)

**Constraints**: Body cap 5 MB; backlog 10,000; 20 hooks/job; 25 also-start entries; 4 KB value/response truncation; default 4 workers; history default 500; callback timeout 10 s; no identity required on receipt; no secret ever in logs, pages, API or history

**Scale/Scope**: Every job type except Multibranch/Organization Folder; about 40 functional requirements across hook management, receiver, processor, callbacks, history, CLI/REST, admin

All former NEEDS CLARIFICATION items are resolved in [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template. It defines no principles, so there are no project gates to fail. In its place the plan applies the repository's own conventions, each of which is checked:

| Convention | Status |
|---|---|
| Code in `core` under `jenkins.*`, extension points via `@Extension` | Pass: `jenkins.webhook` package |
| Security: permission checks, `@POST`, CSRF, `Secret`, no unauthenticated state change | Pass: see R2–R4; only `/webhook/` is crumb-exempt, and it is authenticated by secret |
| i18n through `Messages.properties`, Jelly `${%…}` | Pass |
| Tests with `JenkinsRule`, test-first for security-critical paths | Pass: tests precede implementation tasks |
| `@Restricted(NoExternalUse.class)` for non-API classes, `@since TODO` tags | Pass |
| Backward compatibility: legacy remote trigger untouched | Pass: FR-039 |

Post-design re-check (after Phase 1): still passing. No complexity violations, so the Complexity Tracking table is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-inbound-webhook-triggers/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-receiver.md
│   ├── rest-api.md
│   ├── cli.md
│   └── callback.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/webhook/
├── WebhookRootAction.java            # UnprotectedRootAction: /webhook/<id>/ receiver (POST only)
├── WebhookCrumbExclusion.java        # CrumbExclusion limited to /webhook/
├── WebhookProperty.java              # JobProperty holding hooks; adds Webhooks/Deliveries job actions
├── WebhookJobActionFactory.java      # TransientActionFactory<Job>: Webhooks page, Deliveries tab, REST
├── Hook.java                         # hook model (id, preset, Secret, events, mapping, ...)
├── HookHistoryEntry.java             # created/edited/secret regenerated/ownership taken
├── Preset.java                       # GitHub/GitLab/Bitbucket/Generic: auth, event, ref, delivery-id, defaults
├── PayloadPath.java                  # restricted path language (FR-015)
├── Delivery.java                     # delivery record + Outcome enum
├── DeliveryStore.java                # file persistence, ring limits, rejected cap, seen-id index
├── DeliveryQueue.java                # per-hook ordered executors on a shared pool, spool + restart recovery
├── DeliveryProcessor.java            # filter, map, resolve owner, start builds
├── WebhookCause.java                 # Cause (FR-021)
├── CallbackDispatcher.java           # completion tracking (RunListener), signed POST, retry
├── CallbackPolicy.java               # URL/IP/redirect validation (FR-032)
├── WebhookConfiguration.java         # GlobalConfiguration: workers, history, timeout, allow-list
├── WebhookMetrics.java               # counters/timers (FR-040)
├── WebhookFeature.java               # startup switch (FR-038)
├── LegacyTriggerConverter.java       # Convert to webhook (FR-039)
└── cli/ListWebhooksCommand.java, CreateWebhookCommand.java,
        DeleteWebhookCommand.java, RedeliverWebhookCommand.java

core/src/main/resources/jenkins/webhook/
├── Messages.properties
├── WebhookJobAction/{index,deliveries,delivery,hook,help-*}.jelly
├── WebhookConfiguration/config.jelly + help
└── WebhookProperty/config.jelly

core/src/main/resources/hudson/model/.../   # remote-trigger help text link (FR-039), small edit
core/src/test/java/jenkins/webhook/         # PayloadPathTest, PresetTest, CallbackPolicyTest, DeliveryStoreTest
test/src/test/java/jenkins/webhook/         # receiver, processor, permissions, restart, callback, CLI, copy/import tests
```

**Structure Decision**: Single feature package `jenkins.webhook` in `core`, matching how comparable features (`jenkins.security`, `jenkins.model`, `hudson.triggers`) are laid out. Integration tests in the `test` module, which hosts the `JenkinsRule` suites. The Pipeline graph view cause rendering (FR-021) is outside this repository (a separate Pipeline UX change, per the spec); here the cause supplies a standard `getShortDescription()` and `summary.jelly`.

## Complexity Tracking

No constitution violations to justify.
