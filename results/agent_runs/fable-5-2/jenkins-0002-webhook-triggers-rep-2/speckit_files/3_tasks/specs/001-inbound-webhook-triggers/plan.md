# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-inbound-webhook-triggers` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-inbound-webhook-triggers/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Give every Jenkins job up to 20 webhooks, each with its own URL (`/webhook/<hook-id>/`) and secret, that authenticate a provider's delivery, filter it by event and ref, map payload fields to build parameters, start the job (and optionally other jobs), record the delivery for inspection and redelivery, and post one signed result back to a permitted callback destination.

Technical approach: a new core package `jenkins.webhooks`. Hooks are stored in the job's `config.xml` as a `JobProperty` that cannot be data-bound; one guard class applies the ownership and permission rules to every path that can change a hook (pages, CLI, `config.xml` submission, creation from XML, copy). An unprotected root action authenticates deliveries in constant time, records them durably under the job directory and answers `202`; a bounded worker pool filters, maps and schedules builds through the normal queue, checking for each target that the hook's owner may build it right now. Builds get a plain `Cause` and no special identity. Callbacks go only to administrator-permitted destinations, are signed with a key derived from the hook secret, and never follow a redirect to a destination that is not permitted. Decisions and rejected alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Java 21 (builds with JDK 21 or 25); Jelly views; a small amount of JavaScript (ES modules via the existing webpack build, adjunct scripts for page behaviour); SCSS only if existing components do not suffice

**Primary Dependencies**: Jenkins core `2.591-SNAPSHOT` and what it already ships — Stapler (routing, `@POST`, `@ExportedBean`), XStream via `XmlFile`/`Items.XSTREAM2`, Spring Security (`Authentication`, ACLs), args4j (CLI), localizer (`Messages.properties`), `net.sf.json`, `java.net.http` through `hudson.ProxyConfiguration`, `javax.crypto` (HMAC-SHA256), `jenkins.util.Timer`, `jenkins.util.SystemProperties`. No new third-party runtime dependency

**Storage**: Files under `$JENKINS_HOME` — hooks in each job's `config.xml`; hook history, delivery records, bodies and rejected attempts under `<job root>/webhooks/<hookId>/`; open-delivery markers and request spool under `$JENKINS_HOME/webhooks/`; instance settings in a `GlobalConfiguration` XML file ([research § D6](./research.md#d6-delivery-storage-fr-023-fr-039-fr-041-fr-043))

**Testing**: JUnit 5 unit tests in `core/src/test/java`; functional tests in `test/src/test/java` with `jenkins-test-harness` (`JenkinsRule` via `@WithJenkins`, `MockAuthorizationStrategy`, HtmlUnit `WebClient`, `CLICommandInvoker`), Hamcrest, Awaitility, Mockito; a JDK `com.sun.net.httpserver.HttpServer` as callback receiver; Checkstyle, Spotless, SpotBugs, ESLint, Prettier as configured in the repository

**Target Platform**: Jenkins controller (WAR on the bundled Jetty or a servlet container), Linux/Windows/macOS, JVM 21+

**Project Type**: Feature inside an existing multi-module Maven web application (`core`, `war`, `test`, `cli`); server-rendered UI

**Performance Goals**: 99% of deliveries answered within 200 ms at 50 deliveries/s (SC-002); median push-to-build-start under 5 s (SC-003); processing must not delay other builds' scheduling more than manual starts would (FR-055)

**Constraints**: Unauthenticated endpoint — body capped at 5 MB without buffering in the heap, constant-time secret comparison, bounded backlog (`503` when full), bounded storage per hook (history size, 50 rejected attempts). The secret is never recoverable after its one-time display. No outbound request to any destination outside the administrator's list, including redirects. No external content rendered as markup. No change to how build identity is assigned

**Scale/Scope**: Up to 20 hooks per job; 500 deliveries per hook by default (1–10 000); 4 workers by default (1–64); backlog 1000 by default. Roughly 35 new Java classes, 4 CLI commands, about 12 Jelly views, 3 small edits to existing core classes (`AbstractItem`, `ItemGroupMixIn`, `Job`) and 1 help text edit

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it defines no principles, so it imposes no gates and there is nothing to violate. That is recorded here rather than treated as a pass by default. In its absence the plan holds itself to the gates below, taken from the repository's contribution rules (`CONTRIBUTING.md`, PR template) and from the two goals the specification marks as release-blocking (G2, G3).

| # | Working gate | Source | Before research | After design |
|---|---|---|---|---|
| G-1 | Existing languages, frameworks, module layout and conventions; no new runtime dependency | User instruction; spec assumption | PASS | PASS — see Project Structure; [research § A](./research.md#a-platform-and-conventions) |
| G-2 | Every delivery is authenticated; the secret is never disclosed after creation | Spec G2, FR-004, FR-016, FR-017, SC-007 | PASS | PASS — [research § B5, B6, D1, D2](./research.md); callback signature uses a derived key so it cannot be replayed inbound ([E3](./research.md#e3-proof-of-origin-fr-037)) |
| G-3 | A webhook never starts a build its owner, its last editor or the redeliverer could not start; identical rules on every change path | Spec G3, FR-009 – FR-013, FR-045, SC-004 | PASS | PASS — single guard on all paths ([B3](./research.md#b3-one-guard-for-every-way-a-hook-can-change-fr-005-fr-010-fr-012)), owner check per target at delivery time ([C3](./research.md#c3-the-owner-is-the-ceiling-at-delivery-time-fr-009)), plain `Cause` and no authenticator ([C4](./research.md#c4-identity-of-started-builds-fr-013-fr-014)) |
| G-4 | Changes come with automated tests, including a negative test for each access rule on each path | `CONTRIBUTING.md` "Testing changes"; PR template | PASS | PASS — test layout below; rule × path matrix in `WebhookConfigGuardTest` / `WebhookPermissionsTest` |
| G-5 | Code passes Checkstyle, Spotless, SpotBugs, ESLint, Prettier; new API marked `@since TODO` and restricted where not meant for plugins | `CONTRIBUTING.md` | PASS | PASS — [research § A3](./research.md#a3-new-public-api-surface) |
| G-6 | User-visible text is localizable; external content is rendered inert; no inline script | Core UI practice (CSP), FR-042 | PASS | PASS — [research § F1](./research.md#f1-pages) |

No violations; Complexity Tracking is empty.

**Recommendation**: run `/speckit-constitution` before `/speckit-tasks` if the project wants binding principles; this plan does not depend on it.

## Project Structure

### Documentation (this feature)

```text
specs/001-inbound-webhook-triggers/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── delivery-endpoint.md
│   ├── callback.md
│   ├── rest-api.md
│   └── cli.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/webhooks/
├── Webhooks.java                      # feature switch (jenkins.webhooks.enabled), shared constants and limits
├── Webhook.java                       # hook value object                           (data-model: Webhook)
├── ParameterMapping.java
├── Preset.java                        # GitHub / GitLab / Bitbucket Cloud / Generic: headers, events, defaults
├── WebhooksJobProperty.java           # JobProperty in config.xml; not data-bound; reconfigure() returns this
├── WebhookRegistry.java               # hook ID → job; ItemListener keeps it current
├── WebhookService.java                # create/edit/enable/disable/delete/regenerate/take ownership/convert/redeliver
├── WebhookConfigGuard.java            # the one place for FR-005/FR-010/FR-012 and XML reconciliation
├── TargetAccess.java                  # Build check on a target without an existence oracle (FR-009/FR-011)
├── HookHistory.java, HookHistoryEntry.java
├── WebhookRootAction.java             # UnprotectedRootAction "webhook" + CrumbExclusion
├── DeliveryReceiver.java              # per-hook POST handler: limits, secret check, claim, record, 202
├── SecretVerifier.java                # HMAC / token, constant time
├── DeliveryId.java                    # validation, generation, redelivery IDs
├── Delivery.java, DeliveryTarget.java, RejectedAttempt.java, CallbackOutcome.java
├── HookDeliveryLog.java               # per-hook lock, dedupe map, trimming, rejected ring
├── DeliveryStore.java                 # files under <job root>/webhooks/, pending markers, spool
├── DeliveryProcessor.java             # bounded backlog, worker pool, restart recovery
├── PayloadDocument.java, PayloadPath.java, RefGlob.java
├── ParameterResolver.java             # mapping + URL parameters → per-target ParameterValues
├── WebhookCause.java                  # extends Cause (not UserIdCause)
├── WebhookDeliveryAction.java         # invisible, foldable link from queue item/build to delivery
├── DeliveryBuildListener.java         # QueueListener + RunListener
├── CallbackDestinationRule.java       # component-wise URL matching
├── CallbackSender.java                # HTTP client, manual redirects, retries, signature
├── WebhooksGlobalConfiguration.java   # workers, history size, timeout, permitted destinations
├── WebhookStatistics.java             # counters and histograms
├── WebhookStatisticsLink.java         # ManagementLink (SystemRead) + exported API
├── WebhooksAction.java                # job/<name>/webhooks/ ; TransientActionFactory<Job>
├── HookPage.java, HookDeliveries.java, DeliveryPage.java   # Stapler objects under WebhooksAction
└── DeliveriesTab.java                 # jenkins.model.Tab for the new job page

core/src/main/java/hudson/cli/
├── ListWebhooksCommand.java
├── CreateWebhookCommand.java
├── DeleteWebhookCommand.java
└── RedeliverWebhookCommand.java

core/src/main/java/hudson/model/           # small edits to existing classes
├── AbstractItem.java                  # updateByXml: dry-run + reconcile through the guard
├── ItemGroupMixIn.java                # createProjectFromXML: reconcile before add()
└── Job.java                           # doConfigSubmit keeps the property; onCopiedFrom applies copy rules

core/src/main/resources/jenkins/webhooks/
├── Messages.properties
├── WebhooksAction/      index.jelly, new.jelly, created.jelly, deliveries.jelly, jobMain.jelly (convert banner), *.properties, *.js
├── HookPage/            index.jelly, configure.jelly, secret.jelly, *.properties
├── HookDeliveries/      index.jelly
├── DeliveryPage/        index.jelly (expanded delivery)
├── DeliveriesTab/       index.jelly
├── WebhooksGlobalConfiguration/  config.jelly, help-*.html
└── WebhookStatisticsLink/        index.jelly
core/src/main/resources/hudson/cli/Messages.properties      # command descriptions (edit)
war/src/main/webapp/help/project-config/triggerRemotely.html # pointer to Webhooks (edit)

core/src/test/java/jenkins/webhooks/       # unit tests (JUnit 5)
├── SecretVerifierTest, DeliveryIdTest, PayloadDocumentTest, PayloadPathTest, RefGlobTest
├── CallbackDestinationRuleTest, CallbackSignatureTest, PresetTest, WebhookStatisticsTest

test/src/test/java/jenkins/webhooks/       # functional tests (JenkinsRule)
├── WebhookEndpointTest                # status codes, limits, presets, CSRF/anonymous access, feature switch
├── WebhookTriggerTest                 # filters, mapping, URL parameters, fan-out, cause, parameter validation
├── WebhookPermissionsTest             # FR-005/009/010/011/045 through UI, REST and CLI
├── WebhookConfigGuardTest             # config.xml POST, update-job, create from XML, copy, form save
├── WebhookSecretExposureTest          # secret absent from pages, API, CLI, config.xml (redacted), logs, records
├── DeliveryDedupeTest                 # sequential and concurrent duplicates; rejected attempts ignored
├── DeliveryHistoryTest                # trimming, rejected ring, restart persistence, rename/delete, inert rendering
├── RedeliverTest
├── CallbackTest                       # allow lists, redirects, retries, signature, replay to endpoint refused
├── WebhooksGlobalConfigurationTest, WebhookStatisticsTest, ConvertRemoteTriggerTest
test/src/test/java/hudson/cli/
└── ListWebhooksCommandTest, CreateWebhookCommandTest, DeleteWebhookCommandTest, RedeliverWebhookCommandTest
```

**Structure Decision**: The feature is added to the existing modules rather than as a new module or plugin: production code in `core` under the new package `jenkins.webhooks` (CLI commands with the other built-ins in `hudson.cli`), views and messages in the matching resource packages, one static help edit in `war`, unit tests in `core/src/test`, functional tests in `test`. Three existing core classes get minimal, clearly delimited calls into `WebhookConfigGuard`, because job configuration submitted as XML has no veto point today ([research § B3](./research.md#b3-one-guard-for-every-way-a-hook-can-change-fr-005-fr-010-fr-012)).

## Design Overview

Component responsibilities and the requirements each carries, for `/speckit-tasks`.

| Area | Components | Requirements |
|---|---|---|
| Hook model and storage | `Webhook`, `ParameterMapping`, `Preset`, `WebhooksJobProperty`, `WebhookRegistry`, `HookHistory` | FR-001 – FR-004, FR-007, FR-024, FR-026 (defaults), FR-049 |
| Change control | `WebhookService`, `WebhookConfigGuard`, `TargetAccess`; edits in `AbstractItem`, `ItemGroupMixIn`, `Job` | FR-005, FR-006, FR-010 – FR-012 |
| Receiving | `WebhookRootAction`, `DeliveryReceiver`, `SecretVerifier`, `DeliveryId`, `HookDeliveryLog`, `DeliveryStore` | FR-015 – FR-023, FR-030, FR-031, FR-043, FR-051 |
| Processing | `DeliveryProcessor`, `PayloadDocument`, `PayloadPath`, `RefGlob`, `ParameterResolver`, `WebhookCause`, `WebhookDeliveryAction`, `DeliveryBuildListener` | FR-009, FR-013, FR-014, FR-018, FR-024 – FR-029, FR-040, FR-055 |
| Callback | `CallbackDestinationRule`, `CallbackSender`, `CallbackOutcome` | FR-032 – FR-038 |
| Pages and API | `WebhooksAction`, `HookPage`, `HookDeliveries`, `DeliveryPage`, `DeliveriesTab`, Jelly views | FR-001, FR-006 – FR-008, FR-039 – FR-046, FR-048, FR-052, FR-053 |
| CLI | four `CLICommand`s | FR-047 |
| Administration | `WebhooksGlobalConfiguration`, `Webhooks` (switch), `WebhookStatistics`, `WebhookStatisticsLink` | FR-050, FR-051, FR-054 |

### Suggested build order

1. **Foundation**: feature switch, model, property, registry, service + guard with the Build rule, hook history. Unit and guard tests first.
2. **Story 1 (P1)**: endpoint, secret verification, store, processor, filters, mapping, scheduling, cause; hook pages (create, show-once secret, edit).
3. **Story 2 (P1)**: guard wired into `updateByXml`, `createProjectFromXML`, copy and form save; take ownership; per-target owner check; the rule × path test matrix.
4. **Stories 3 – 5 (P2)**: Deliveries views and API with redaction; duplicate handling under concurrency; also-start fan-out.
5. **Stories 6 – 8 (P3)**: redeliver; callback; system settings, statistics, CLI, convert banner, help text.

Stories 1 and 2 are both P1 and ship together: Story 1 without the Story 2 rules must not be merged.

### Decisions taken without confirmation

Nobody was available during planning. Beyond the specification's own assumptions, these planning decisions deserve a reviewer's eye; each is argued in [research.md](./research.md).

| Decision | Where |
|---|---|
| Hooks are a non-data-bound `JobProperty`; three core save paths call one guard | B1 – B3 |
| On copy, hooks the copying user may not fully build are left out instead of failing the copy | B3 |
| Automation running as SYSTEM may name a hook's owner | B3 rule 6 |
| Builds use quiet period 0 | C5 |
| Callback signature uses a key **derived** from the secret and its own header, so callbacks cannot be replayed as deliveries | E3 |
| Destination and prefix matching is by URL components, not raw string prefix; only `307`/`308` redirects are followed | E1 |
| A delivery-supplied callback URL that is not allowed suppresses the callback entirely (no fall-back to the hook's URL) | data-model, FR-034 |
| Delivery listings in the API link to the body instead of inlining it | F3 |
| Measurements are an administrator page with a JSON export (core has no metrics library) | F5 |
| `redeliver-webhook` takes `--hook` when a delivery ID is ambiguous within a job | F4 |

Five assumptions could not be checked because no JDK/Maven was available in the planning environment; each has a deciding test and a fallback in [research.md § Unverified assumptions](./research.md#unverified-assumptions). Nothing was compiled or run as part of this plan.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
