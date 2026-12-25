# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-inbound-webhook-triggers` (no branch created; `.specify/extensions.yml` does not exist, so no extension hooks ran) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-inbound-webhook-triggers/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Every job gets up to 20 **webhooks**. Each webhook has an unguessable identifier in its URL (`/webhook/<id>/`), a secret, a provider preset (GitHub, GitLab, Bitbucket Cloud, Generic), an event list, an optional ref glob, parameter mappings (JSON path to build parameter), additional jobs to start, an optional callback address, an enabled switch and an owner. An external sender POSTs a delivery. Jenkins authenticates it (HMAC-SHA256 or GitLab token), records it, acknowledges it with `202`, and then processes it on a bounded worker pool: filter, map parameters, check the owner's Build permission, schedule one build per job, and later post a callback when all builds finish. Every delivery is kept (last 500 per webhook) with its outcome and reason, and is shown on a **Deliveries** tab that can redeliver it.

Technical approach, as decided in [research.md](research.md): implement it as a new `jenkins.webhook` package in Jenkins core (`core/`). Webhook configuration lives in a `JobProperty` so it is stored in `config.xml` and round-trips through job export and configuration-as-code. Deliveries are stored on disk per job, one directory per delivery, using the existing `XmlFile` and `Secret` machinery. Reception uses an `UnprotectedRootAction` at `/webhook` plus a `CrumbExclusion`. Pages are Stapler/Jelly views with external JavaScript for the refresh, to satisfy the Content Security Policy. No new third-party dependencies are added.

## Technical Context

**Language/Version**: Java 21 (CONTRIBUTING.md: JDK 21 or 25); Jelly views for UI; small external JavaScript file for the Deliveries auto-refresh (CSP-compliant, no inline script)

**Primary Dependencies**: Jenkins core in this repository (2.1413 line): Stapler (`StaplerRequest2`/`StaplerResponse2`), `hudson.XmlFile` (XStream), `hudson.util.Secret`, `hudson.security.ACL` (`ACL.as2`, `User.impersonate2()`), `jenkins.model.ParameterizedJobMixIn.scheduleBuild2`, `hudson.model.Queue`/`QueueListener`, `hudson.model.listeners.RunListener`/`ItemListener`, `hudson.model.UnprotectedRootAction`, `hudson.security.csrf.CrumbExclusion`, `hudson.ProxyConfiguration`, `jenkins.util.Timer`, `jenkins.util.SystemProperties`, and the `net.sf.json` (json-lib) library already on core's classpath. No new third-party dependencies (spec Assumptions).

**Storage**: Job configuration (webhook definitions, owners, secrets encrypted via `Secret`) in the job's `config.xml` through `WebhookJobProperty`. Deliveries under `$JENKINS_HOME/jobs/<job>/webhooks/<webhook-id>/deliveries/<delivery-dir>/` (`delivery.xml` plus raw `body` file). Per-webhook history is capped at 500 directories. Webhook change history is stored in `WebhookJobProperty`'s data and is capped at 200 entries per webhook (decision D-13 in research.md).

**Testing**: JUnit 5 with Jenkins test harness (`JenkinsRule` for integration tests; `RestartableJenkinsRule` from jenkins-test-harness for restart durability, to be verified on the test classpath). Unit tests under `core/src/test/java/jenkins/webhook/`. Integration tests under `test/src/test/java/jenkins/webhook/`. JUnit 4 imports are banned in this repository (`ban-junit4-imports`), so only JUnit 5 is used.

**Target Platform**: Jenkins controller (JVM on Linux, Windows and macOS); no agent-side change.

**Project Type**: Jenkins core feature: web endpoint (inbound HTTP and outbound callback), UI pages, Jenkins CLI commands, and a read-only JSON API.

**Performance Goals**: Acknowledgement p99 ≤ 200 ms at 50 deliveries/s (FR-016/SC-006). Median push-to-build-start < 5 s (SC-007). Processing queue of 10,000 items, 4 workers by default (FR-044).

**Constraints**: Acknowledgement is sent after the delivery is persisted and before processing (FR-015). Bodies ≤ 5 MB (edge case). Mapped values truncated to 4 KB (FR-025). Callback response capture ≤ 4 KB (FR-034). Callback timeout 10 s, 3 retries (FR-033). Webhook endpoints are unauthenticated at the HTTP layer and authenticated only by the signature (CSRF crumb exempted for `/webhook/` only). Content Security Policy must allow the UI (no inline scripts).

**Scale/Scope**: Up to 20 webhooks per job; up to 500 deliveries retained per webhook (default, configurable); up to 10,000 queued deliveries; 4 presets; 3 callback retries; 47 functional requirements and 11 user stories in scope. Worst-case disk bound: 500 × 5 MB body per webhook (see research.md risk R-1).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]` and `[GOVERNANCE_RULES]`). It defines no ratified principles, so there are no gates to evaluate and nothing to violate. This is recorded rather than silently skipped. The constitution should be created with `/speckit-constitution` before `/speckit-tasks`, because the repository's contribution rules (CONTRIBUTING.md: changelog label, `@since TODO`, spotless formatting, JUnit 5 only) are the closest existing standard and are followed below.

Result: PASS (no gates defined). Post-design re-check: PASS, with the same caveat.

Repository conventions applied in place of constitution principles:

- New public API carries `@since TODO`; internals are `@Restricted(NoExternalUse.class)`.
- Formatting via `mvn spotless:apply`; JUnit 5 only.
- Protected endpoints use `@RequirePOST` and existing permission checks (`Item.READ`, `Item.CONFIGURE`, `Item.BUILD`).
- Every new user-facing string goes to `Messages.properties` (English only; translations follow the existing translation process).

## Project Structure

### Documentation (this feature)

```text
specs/001-inbound-webhook-triggers/
├── spec.md                    # Feature specification (input)
├── plan.md                    # This file (/speckit-plan output)
├── research.md                # Phase 0 output: decisions, alternatives, resolved conflicts
├── data-model.md              # Phase 1 output: entities, fields, rules, state transitions
├── quickstart.md              # Phase 1 output: runnable validation scenarios
├── contracts/
│   ├── receiver.md            # Inbound HTTP delivery contract (FR-012..FR-021, FR-030)
│   ├── callback.md            # Outbound result callback contract (FR-031..FR-034)
│   └── job-api.md             # CLI commands and read-only JSON API (FR-041, FR-042)
├── checklists/
│   └── requirements.md        # Spec quality checklist (existing)
└── tasks.md                   # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

The feature is a new package in Jenkins core, following the layout of `core/src/main/java/jenkins/model`, `jenkins/security` and `jenkins/job`. Jelly views follow the `core/src/main/resources/<package>/<Class>/` convention.

```text
core/src/main/java/jenkins/webhook/
├── WebhookJobProperty.java        # JobProperty<Job>: webhook list, copy/regen rules, save in config.xml
├── Webhook.java                   # Webhook data object (id, name, preset, secret, owner, events, refPattern, mappings, additionalJobs, callbackUrl, enabled, change history)
├── WebhookPreset.java             # Enum: GITHUB, GITLAB, BITBUCKET_CLOUD, GENERIC; header names, signature scheme, event/ref extraction, default mappings, event list
├── WebhookRegistry.java           # Global id -> (job, webhook) index; maintained by ItemListener
├── WebhookReceiver.java           # UnprotectedRootAction at /webhook; getDynamic(id) -> WebhookEndpoint
├── WebhookEndpoint.java           # @RequirePOST doIndex: read raw body (<=5 MB), authenticate, record, 202/403/404/413/503
├── WebhookCrumbExclusion.java     # CrumbExclusion for /webhook/ only
├── Delivery.java                  # Delivery record: id, receivedAt, sourceAddress, headers, query, outcome, reason, parameters, builds, callback, references
├── DeliveryOutcome.java           # Enum: TRIGGERED, FILTERED, DUPLICATE, DISABLED, REJECTED, FAILED, DROPPED (+ ACCEPTED pseudo-state)
├── DeliveryStore.java             # Disk persistence per webhook; 500-cap pruning; load on startup; redelivery id generation
├── DeliveryProcessor.java         # Filter -> map -> owner Build check -> schedule per job -> record
├── DeliveryQueue.java             # Bounded executor (10,000 items, default 4 workers), resizable on config save
├── JsonPath.java                  # Minimal path parser/evaluator: $, .name, [index], ['quoted']
├── ParameterMapper.java           # Mapping rows -> parameters; 4 KB truncation; missing-path reporting; drop undefined params
├── WebhookCause.java              # Cause subclass: names webhook, owner, delivery id (shown as the start reason)
├── BuildTracker.java              # QueueListener.onLeft + RunListener.onStarted/onCompleted; updates delivery build list; detects "all finished"
├── CallbackSender.java            # HTTP POST via ProxyConfiguration; 10 s timeout; redirects; retries 5/20/60 s; stores outcome
├── WebhookGlobalConfiguration.java# GlobalConfiguration: workers, history size, callback timeout (admin only)
├── WebhookFeature.java            # Reads jenkins.webhook.enabled system property (default true)
├── WebhookMetrics.java            # In-process counters (outcomes, ack latency, queue depth, delivery-to-start, callback success)
├── WebhookJobAction.java          # TransientActionFactory<Job>: "Webhooks" page (/job/<name>/webhooks/)
├── DeliveriesJobAction.java       # TransientActionFactory<Job>: "Deliveries" page (/job/<name>/deliveries/), read: Item.READ
├── RemoteTriggerMigration.java    # Detects remote-trigger token on job; banner + "Convert to webhook" (POST, Item.CONFIGURE)
├── cli/                           # CLI commands: list-webhooks, create-webhook, delete-webhook, redeliver-delivery (see contracts/job-api.md)
│   └── (classes in core/src/main/java/hudson/cli/ or jenkins/webhook/cli/, decided in research.md D-15)
└── ItemLifecycleListener.java     # ItemListener: onLoaded/onCreated/onDeleted/onRenamed/onCopied (copy regenerates webhook ids; history not copied)

core/src/main/resources/jenkins/webhook/
├── WebhookJobProperty/            # config.jelly for Job configure page section
├── WebhookJobAction/index.jelly   # Webhooks page: owner at top, secret shown once, history, enabled switch, Take ownership
├── WebhookJobAction/edit.jelly    # Create/edit form (preset, events, refPattern, mappings, additional jobs, callback)
├── DeliveriesJobAction/index.jelly# Deliveries list (last 500 per webhook), expandable rows, Redeliver button
├── DeliveriesJobAction/deliveries.js # Auto-refresh every 5 s via JSON API (external, CSP-compliant)
├── RemoteTriggerMigration/banner.jelly
├── Messages.properties            # English strings (new keys only)
└── help-*.html                    # Help for webhook fields; remote-trigger help points to Webhooks (FR-046)

core/src/test/java/jenkins/webhook/
├── JsonPathTest.java
├── ParameterMapperTest.java
├── WebhookPresetTest.java         # signature schemes, header names, event/ref extraction
└── DeliveryStoreTest.java         # 500-cap pruning, id generation, redelivery numbering

test/src/test/java/jenkins/webhook/
├── WebhookEndToEndTest.java       # JenkinsRule: GitHub push -> one build; 403/404/202/duplicate/filtered/disabled paths
├── WebhookOwnershipTest.java      # owner edit vs owner change; owner lacks BUILD -> failed; Take ownership
├── WebhookRedeliverTest.java      # Redeliver rules, -rN numbering, no second secret check
├── WebhookCallbackTest.java       # callback content, retry schedule, redirect, failure does not change builds
├── WebhookRestartTest.java        # RestartableJenkinsRule: deliveries and accepted-but-unprocessed survive restart
├── WebhookUiTest.java             # Deliveries visible to read-only users; Redeliver hidden; CSP/crumb path
└── WebhookRemoteTriggerMigrationTest.java
```

**Structure Decision**: One new package (`jenkins.webhook`) in `core/`, rather than a plugin. Reasons: the spec asks for behaviour across every job type (FR-001), for the remote-trigger migration (FR-045), and for Pipeline Graph View to show the start reason, which needs a `Cause` type that all parts of Jenkins recognise; a plugin would need core hooks that do not exist yet. The Pipeline Graph View change is owned by another team and is only a consumer of `WebhookCause`. Tests are split as the repository already does: unit tests in `core/src/test`, behaviour tests in `test/src/test`. Persistence follows the existing per-job directory layout so that job rename, move and delete need no extra code.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations (the constitution is not yet ratified). Items that would normally need justification, recorded for review:

| Item | Why Needed | Simpler Alternative Rejected Because |
|------|------------|-------------------------------------|
| Unauthenticated `UnprotectedRootAction` at `/webhook/` plus `CrumbExclusion` | FR-012/FR-013: external systems POST without Jenkins credentials or crumbs; authentication is the HMAC signature | Using API tokens would require sender-side Jenkins users, which the spec excludes; the crumb exclusion is limited to `/webhook/` |
| Own JSON path parser (≈ 200 lines) instead of a JSON-path library | Spec Assumptions: no new third-party dependencies; FR-026 needs only root, names, indexes and quoted names | A new library would add a dependency the spec rules out |
| Per-job on-disk delivery store with raw body files | FR-036 (full body up to 5 MB) and FR-038 (survive restart); XStream rewrite of a 500-item file on every delivery would be too costly with 5 MB bodies | Storing history in `config.xml` would bloat job configuration and break config round-trip |
| Bounded in-memory queue plus persisted `accepted` state | FR-015/FR-016 (acknowledge before processing) and the restart edge case (accepted deliveries are processed after restart) | Processing synchronously in the request would break the 200 ms acknowledgement target |
