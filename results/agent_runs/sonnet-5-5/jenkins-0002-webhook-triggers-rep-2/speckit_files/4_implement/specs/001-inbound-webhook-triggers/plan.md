# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-inbound-webhook-triggers` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-inbound-webhook-triggers/spec.md`

## Summary

Add first-class per-job webhooks to Jenkins core. A job holds up to 20 hooks. Each hook has a random URL ID, an encrypted secret, filters, a payload-to-parameter mapping, an also-start list and an optional callback.

A new unauthenticated root action (`/webhook/<id>/`) verifies the signature over the raw body, answers `202` and hands the delivery to a bounded background executor. A worker does the following:

1. Claims the delivery ID atomically.
2. Filters the delivery and maps its payload to parameters.
3. Re-resolves the hook owner and checks Build permission per target job.
4. Starts the builds as the owner with a `WebhookCause`.
5. Sends one result callback once all the builds are done.

Everything is persisted per job, so history survives restarts and follows renames. UI (Webhooks and Deliveries tabs), CLI commands, JSON endpoints and the admin settings follow existing core conventions.

Technical approach, in one line each:

- **Hook configuration**: a `JobProperty` carries the hooks, so `config.xml` round-trips them.
- **Owner**: stored outside `config.xml` so no import path can set it.
- **JSONPath**: a small in-house parser, because json-path is explicitly excluded from the build and FR-066 forbids new dependencies.
- **Deliveries**: stored as files under the job directory.
- **Callbacks**: `RunListener` plus a persisted pending-callback record.

## Technical Context

**Language/Version**: Java 17 (the repository's baseline in `pom.xml`; Jenkins 2.591-SNAPSHOT), Jelly views, plain JavaScript/CSS in the existing `src/main/webapp` and `core/src/main/resources` layout, `Messages.properties` i18n.

**Primary Dependencies**: Existing core only: Stapler (`@RequirePOST`, `HttpResponse`), XStream/`XmlFile`, `hudson.util.Secret`, `Queue`/`ParameterizedJobMixIn`, `ACL`, `hudson.ProxyConfiguration`, `net.sf.json`, `jenkins.util.Timer`, `SystemProperties`. No new third-party dependency (FR-066).

**Storage**: Files under the job directory. Hook configuration lives in `config.xml` (a `JobProperty`). Hook state is in `<jobDir>/webhooks/state.xml` (owner, activity log, pending callbacks). Deliveries are in `<jobDir>/webhooks/<hookId>/deliveries/<n>.xml` (accepted) and `rejected/` (small bounded set). Instance settings go in `GlobalConfiguration` XML.

**Testing**: JUnit 5 unit tests in `core/src/test/java` (JSONPath subset, signature verification, glob, redaction, callback-origin rule, ring buffer). `JenkinsRule` tests in `test/src/test/java/jenkins/webhooks/` (receiver, permission matrix, duplicates, redelivery, callbacks with a local HTTP server, CLI via `CLICommandInvoker`, restart with `RealJenkinsRule`/`JenkinsSessionExtension`). Jelly/JS are covered by the existing HtmlUnit tests.

**Target Platform**: Jenkins controller (servlet container, Linux/Windows).

**Project Type**: Web service and application: the Jenkins core Maven multi-module (`core`, `cli`, `test`, `war`).

**Performance Goals**: Receiver p99 ≤ 200 ms at 50 deliveries/s (FR-017/SC-006). Delivery-to-build-start median < 5 s (SC-007).

**Constraints**: The receiver does only the following: lookup, HMAC, one small file write for the `received` record, and an enqueue. All job resolution, parsing and scheduling happen on workers. Body ≤ 5 MB. Queue bounded at 10,000. Builds are never scheduled while holding long locks (FR-063). The feature is disabled by a startup system property.

**Scale/Scope**: 20 hooks per job, 500 deliveries per hook (configurable), 4 workers (configurable). Instance-wide: thousands of jobs, so the hook-ID index is in memory.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has placeholder principles and no ratified rules. There are therefore no project-specific gates to violate. In their place the plan applies the repository's own conventions and the spec's explicit requirements:

| Gate (from spec / repo conventions) | Status |
|---|---|
| No new third-party dependency (FR-066) | Pass: in-house JSONPath subset, existing HTTP/HMAC JDK APIs |
| G3: no build that the actor could not cause with Build Now | Pass: owner is re-checked per delivery and job (research D4–D6) |
| Secrets encrypted, never shown after creation (FR-003, SC-009) | Pass: `Secret`, redacted DTOs (research D7) |
| Repo conventions: Jelly + `Messages.properties`, `@Restricted`, `@since TODO`, `spotless`/`license` headers, tests in `test/` | Planned |

**Post-design re-check**: Pass. The design adds no new module and no new dependency, and every `[Security decision]` maps to a concrete mechanism (see `research.md`). Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-inbound-webhook-triggers/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── receiver-http.md
│   ├── rest-json.md
│   ├── cli.md
│   └── callback-payload.md
├── checklists/requirements.md
└── tasks.md              # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/webhooks/
├── WebhookJobProperty.java        # JobProperty holding Hook list; config.xml round-trip, hidden from the generic form
├── Hook.java, Preset.java         # hook model; GitHub/GitLab/Bitbucket/Generic presets (signature header, event header, ref path, defaults)
├── HookOwnership.java             # owner store (state.xml); the only code that may set the owner
├── WebhookRootAction.java         # UnprotectedRootAction at /webhook/ (receiver)
├── WebhookCrumbExclusion.java     # CrumbExclusion for /webhook/
├── SignatureVerifier.java         # constant-time HMAC/token checks
├── DeliveryQueue.java             # bounded executor (10,000), restart recovery
├── DeliveryProcessor.java         # claim, filter, map, owner check, schedule
├── DeliveryStore.java, Delivery.java, DeliveryOutcome.java   # file persistence, ring buffer, redaction view
├── JsonPathSubset.java            # $, .name, [n], ['name']
├── GlobMatcher.java               # ref pattern
├── ParameterMapper.java           # mapping, 4 KB truncation, query precedence, job-defined params only
├── WebhookCause.java              # "Started by webhook ..." cause
├── CallbackService.java           # origin rule, proxy, retries, redirects
├── CallbackRunListener.java       # RunListener: completion tracking, exactly-once
├── WebhookSettings.java           # GlobalConfiguration (workers, history, timeout)
├── WebhookMetrics.java            # in-memory counters, admin-only JSON
├── WebhookJobAction.java          # TransientActionFactory: Webhooks/Deliveries pages, REST, redeliver
├── ConvertRemoteTokenAction.java  # "Convert to webhook"
└── package-info.java
core/src/main/java/hudson/cli/
├── ListWebhooksCommand.java, CreateWebhookCommand.java, DeleteWebhookCommand.java, RedeliverWebhookCommand.java
core/src/main/resources/jenkins/webhooks/        # Jelly views, Messages.properties, help-*.html
core/src/main/resources/hudson/model/AbstractProject/ (help-authToken.html)  # point old help at Webhooks
core/src/test/java/jenkins/webhooks/             # unit tests
test/src/test/java/jenkins/webhooks/             # JenkinsRule integration tests
```

**Structure Decision**: Use the existing `core` module in a new `jenkins.webhooks` package, following the pattern of other self-contained core features (`jenkins.health`, `jenkins.security.csp`). Keep CLI commands in `hudson.cli`, as every other command is there. Keep tests in the existing `core/src/test` and `test/src/test` trees. No new Maven module.

## Complexity Tracking

No constitution violations to justify.
