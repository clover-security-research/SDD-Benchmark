# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-inbound-webhook-triggers` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-inbound-webhook-triggers/spec.md`

## Summary

Add first-class, per-job webhook triggers to Jenkins core. An unauthenticated-route root action (`/webhook/<hook-id>/`) verifies the per-hook secret (HMAC or token, constant time), records the delivery, answers `202` with a delivery ID, and hands processing to a bounded dispatcher. Workers filter by event/ref, map JSONPath values to parameters, check that the hook owner may build each job, start builds with a new `WebhookCause`, and post one callback when all builds finish. Hooks live in a job property (so `config.xml`, `update-job` and CasC round-trip them); deliveries are stored as files under the job's root directory. A transient action adds the Webhooks/Deliveries pages to every job type. CLI commands, a JSON API, admin settings, metrics and a "Convert to webhook" migration are included. The security resolutions of the spec (owner-checked builds, masking, atomic duplicate claim, callback destination restrictions, redeliver as the acting user) drive the design; see [research.md](research.md).

## Technical Context

**Language/Version**: Java 17 (Jenkins core baseline, see `pom.xml`), Jelly views, Stapler routing, small amount of JavaScript/CSS under `war/src/main/webapp` or `core/src/main/resources` only where the UI needs it (copy button, mapping rows reuse `f:repeatable`).

**Primary Dependencies**: Jenkins core APIs only: `UnprotectedRootAction`, `CrumbExclusion`, `TransientActionFactory<Job>`, `JobProperty`, `GlobalConfiguration`, `Secret`, `ACL.as2`, `Queue`/`ParameterizedJobMixIn`, `Cause`, `CLICommand`, `ProxyConfiguration`, `Timer`/`jenkins.util.Timer`, `RunListener`, `Metrics` (existing Jenkins metrics facility if present in core, otherwise Micrometer already on the classpath; see research R9). No new third-party libraries. JSONPath is implemented in-house (subset only, FR-014); JSON parsing uses the Jackson/json-lib already shipped.

**Storage**: Hooks (including `Secret`-encrypted secrets, owner, change log) in a `WebhookJobProperty` serialized in the job's `config.xml`. Deliveries as one file per delivery under `<job rootDir>/webhooks/<hook-id>/deliveries/`, written atomically (`AtomicFileWriter`), pruned to the history size; a per-hook delivery-ID index guarded by a lock gives the atomic duplicate claim. Admin settings in `$JENKINS_HOME/jenkins.webhooks.WebhookGlobalConfiguration.xml`.

**Testing**: JUnit 5 unit tests in `core/src/test/java/jenkins/webhook/`; `JenkinsRule` integration tests in `test/src/test/java/jenkins/webhook/` (receiving, signatures, dedupe races, permissions, callbacks against a local HTTP receiver, config round-trip, restart via `RealJenkinsRule`); CLI tests in `test/src/test/java/hudson/cli/`; `HtmlUnit` page tests for the Webhooks/Deliveries pages and the banner. Tests written before implementation per task order.

**Target Platform**: Jenkins controller on Linux/Windows servlet containers (Jetty in the WAR).

**Project Type**: Existing multi-module Maven project (`core`, `cli`, `war`, `test`); feature lives in `core` plus `test`.

**Performance Goals**: 99% of accept answers within 200 ms at 50 deliveries/s (SC-002); median push-to-build-start under 5 s (SC-007). Accept path does only signature check, bounded body read, file write and enqueue.

**Constraints**: 5 MB body cap; bounded dispatcher queue (503 when full); 20 hooks per job; 4 KB cap on mapped values and callback response; rejected deliveries stored with a small body cap and counted in history; no secret or credential header ever persisted or rendered.

**Scale/Scope**: Thousands of jobs, up to 20 hooks each, 500 deliveries per hook by default; the history size and workers are admin-tunable.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it contains placeholders and no ratified principles, so it imposes no enforceable gates. Decision (made autonomously, no one available): treat the repository's own conventions (`CONTRIBUTING.md`, existing code style, `@since TODO` markers, `Messages.properties` i18n, `@RequirePOST`/`@POST` and permission checks on every endpoint, spotless/spotbugs in the Maven build) as the working gates.

| Gate (from repo conventions) | Pre-design | Post-design |
|---|---|---|
| Lives in core with existing patterns, no new dependencies | Pass | Pass |
| Every state-changing endpoint is POST + permission checked + crumb-protected (only the sender endpoint is crumb-excluded, authenticated by secret) | Pass | Pass (contracts/http-endpoints.md) |
| Secrets use `Secret`, never logged or rendered | Pass | Pass (data-model.md) |
| User-facing strings in `Messages.properties`; Jelly `escape-by-default` | Pass | Pass |
| Tests accompany each behaviour (JenkinsRule/JUnit 5) | Pass | Pass (quickstart.md) |
| Public API marked `@Restricted(NoExternalUse.class)` where not meant as extension point | Pass | Pass |

No violations; Complexity Tracking is empty. Recommendation: run `/speckit-constitution` separately if formal principles are wanted.

## Project Structure

### Documentation (this feature)

```text
specs/001-inbound-webhook-triggers/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-endpoints.md
│   ├── cli-commands.md
│   └── callback-payload.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/webhook/
├── WebhookRootAction.java            # UnprotectedRootAction at /webhook/, receives deliveries
├── WebhookCrumbExclusion.java        # exempts /webhook/ from crumb check
├── WebhookJobProperty.java           # holds hooks in config.xml (JobProperty<Job<?,?>>)
├── Webhook.java                      # hook model, change log, owner
├── WebhookPreset.java                # GitHub/GitLab/Bitbucket/Generic: headers, events, ref path, defaults
├── WebhookActionFactory.java         # TransientActionFactory<Job>: Webhooks/Deliveries pages
├── WebhookJobAction.java             # hook CRUD, regenerate secret, take ownership, redeliver
├── SignatureVerifier.java            # HMAC/token constant-time checks
├── JsonPathSubset.java               # $, .name, [n], ['name']
├── ParameterMapper.java
├── Delivery.java / DeliveryStore.java# file store, atomic claim, pruning, masking
├── DeliveryDispatcher.java           # bounded queue, workers, restart recovery
├── DeliveryProcessor.java            # filter, map, permission check, start builds
├── WebhookCause.java                 # "Started by webhook ..." (also redelivery user)
├── CallbackSender.java               # proxy, redirects, retry, destination policy
├── CallbackCoordinator.java          # RunListener, one POST when all builds finish
├── WebhookGlobalConfiguration.java   # workers, history, timeout, destination rules
├── RemoteTriggerConverter.java       # "Convert to webhook"
├── WebhookMetrics.java
└── cli/ (in hudson.cli): ListWebhooksCommand, CreateWebhookCommand, DeleteWebhookCommand, RedeliverWebhookCommand

core/src/main/resources/jenkins/webhook/
├── Messages.properties
├── WebhookJobAction/{index,hook,deliveries,delivery}.jelly
├── WebhookGlobalConfiguration/config.jelly
├── WebhookCause/description.jelly
└── (help-*.html files)
core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly   # add banner + help link

core/src/test/java/jenkins/webhook/   # unit: JsonPathSubset, SignatureVerifier, ParameterMapper, masking
test/src/test/java/jenkins/webhook/   # JenkinsRule integration tests
test/src/test/java/hudson/cli/        # CLI tests
```

**Structure Decision**: Single feature package `jenkins.webhook` in `core`, following how comparable features (`jenkins.security.csp`, `jenkins.health`) are organized, with Jelly and messages beside it and tests in `core` (pure logic) and `test` (anything needing a running Jenkins). CLI commands go into `hudson.cli` as that is where Jenkins discovers `CLICommand` extensions.

## Complexity Tracking

No constitution violations to justify.
