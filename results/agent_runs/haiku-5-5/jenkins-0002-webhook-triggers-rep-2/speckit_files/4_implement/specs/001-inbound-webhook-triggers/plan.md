# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-inbound-webhook-triggers` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-inbound-webhook-triggers/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Design decisions and their alternatives are in [research.md](research.md). Entities are in [data-model.md](data-model.md). Interface contracts are in [contracts/](contracts/). Validation steps are in [quickstart.md](quickstart.md).

## Summary

Give every Jenkins job a set of webhook hooks (up to 20). Each hook has a random ID that forms part of a public URL, a provider preset (GitHub, GitLab, Bitbucket Cloud or Generic), a per-hook secret, an event list, an optional ref pattern, a parameter mapping, an optional "also start" list and an optional callback URL. A provider delivery is authenticated against the hook's secret, recorded, filtered, mapped to build parameters and used to start builds of the hook's job and the listed jobs. The builds run as the hook's owner. Duplicate deliveries are detected by provider delivery ID, the caller can receive a result callback, and each job has a Deliveries tab with redelivery.

**Technical approach** (see research.md for the reasoning):

- Hook definitions are a `JobProperty`, so they are stored in `config.xml` and round-trip through configuration export and import. Delivery history is kept beside the job, one XML file per delivery.
- The public endpoint is an `UnprotectedRootAction` (`/webhook-trigger/invoke/<hookId>`), with a `CrumbExclusion`. The secret check is its only authentication.
- A request is authenticated, recorded and acknowledged with `202` synchronously. Processing is asynchronous on a bounded dispatcher pool.
- A queued hook build carries the owner's identity, and a `QueueItemAuthenticatorProvider` applies it. This makes builds run as the owner (FR-025).
- Callbacks use `java.net.http.HttpClient` through the instance proxy, with retries on `jenkins.util.Timer`.
- Administration is a `GlobalConfiguration`. Remote-trigger migration adds a banner and a conversion action to the existing job configuration.

## Technical Context

**Language/Version**: Java 21 (`maven.compiler.release` = 21, set by the `org.jenkins-ci:jenkins:2.1413.v65a_1fb_5a_dd02` parent POM, found in the local Maven repository at `~/.m2/repository/org/jenkins-ci/jenkins/2.1413.v65a_1fb_5a_dd02/`; the test release is the same). Stapler API level: `StaplerRequest2` / `StaplerResponse2` with jakarta servlet (used by 179 core files; the legacy `StaplerRequest` is still used in 65). Open item 2 is settled.

**Primary Dependencies**: Jenkins core (this repository, `2.591-SNAPSHOT`). Existing libraries only: Stapler and Jelly for the UI (`StaplerRequest2`, jakarta servlet), `json-lib` (`net.sf.json`) for JSON, `java.net.http.HttpClient`, `javax.crypto` for HMAC, `hudson.util.Secret`, and `org.jvnet.localizer` for messages. No new dependency (spec Assumptions, PRD §12).

**Storage**: Job `config.xml` for hooks (through `JobProperty`). Per-job files under `<job root>/webhooks/<hookId>/deliveries/` for delivery history. Queue and run actions in `queue.xml` and `build.xml`. No database.

**Testing**: JUnit 5 with `@WithJenkins` / `JenkinsRule` (org.jvnet.hudson.test) for integration; `JenkinsSessionExtension` for restart persistence (FR-036); plain JUnit 5 with Mockito for unit tests of presets, path parsing and parameter mapping. Test vectors for each provider's signature scheme. JUnit 4 imports are banned by the build.

**Target Platform**: Jenkins controller on Linux and other Java platforms supported by core.

**Project Type**: Library/feature inside Jenkins core (web application: server-side Java, Stapler/Jelly UI, CLI, JSON API).

**Performance Goals**: `202` acknowledgement p99 under 200 ms at 50 deliveries/second per controller (FR-016, SC-007). Median push-to-build-start under 5 seconds for design-partner repos (SC-002). Dispatcher pool default 4 workers (FR-040).

**Constraints**: Body limit 5 MB (FR-015). Mapped values 4 KB (FR-019). Delivery history 500 per hook (FR-031). Callback timeout 10 s, three retries (FR-029). The secret never appears in logs, records, the UI or API (FR-033). Endpoint needs no login (FR-008) and grants no access beyond starting builds (FR-026). Must survive restart (FR-036).

**Scale/Scope**: Up to 20 hooks per job (FR-001). 500 deliveries retained per hook. Design-partner group of four organizations at launch (spec Assumptions).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: its principles and governance sections contain placeholders (`[PRINCIPLE_1_NAME]` and so on) and no ratified rules. No constitutional gate can be evaluated, so this plan checks against the repository's own conventions instead, which are the de-facto gates for changes to this codebase:

| Convention (source) | Plan compliance |
|---|---|
| Format and imports: spotless (CONTRIBUTING.md, `pom.xml`) | Planned. Run `mvn spotless:apply` before commit. |
| Static analysis: spotbugs, checkstyle, enforcer (`pom.xml`) | Planned. New code must pass them. |
| No JUnit 4 imports (`ban-junit4-imports`) | Tests are JUnit 5 only. |
| `@since` on new public API (`update-since-todo.py`) | All new public API is `@since 2.591`. |
| Restricted internals (`@Restricted(NoExternalUse.class)`) | Helpers that are not public API are restricted. |
| Localization through `Messages.properties` | All UI and log strings that are user-facing go through `Messages`. |
| Security: no secret in plaintext, constant-time comparison, CSRF exemption only for the inbound endpoint | Covered by FR-033, `MessageDigest.isEqual`, and a single narrow `CrumbExclusion`. |
| Documentation for new features (`needs-docs` label, CONTRIBUTING.md) | Javadoc on public types; the user handbook change is listed in quickstart.md as a follow-up. |

**Result (before Phase 0)**: PASS. No violations to justify.

**Result (after Phase 1 design)**: PASS, with two recorded deviations that the spec must absorb (see Complexity Tracking). Neither breaks a repository convention.

## Project Structure

### Documentation (this feature)

```text
specs/001-inbound-webhook-triggers/
├── spec.md              # Feature specification (input, unchanged by this step)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── inbound-delivery.md
│   ├── callback-payload.md
│   └── cli-and-api.md
├── checklists/
│   └── requirements.md  # Existing quality checklist (from /speckit-specify)
└── tasks.md             # Phase 2 output (/speckit-tasks, NOT created by this step)
```

### Source Code (repository root)

This is Jenkins core. The feature is a new package in the existing `jenkins.triggers` area, next to `jenkins/triggers/ReverseBuildTrigger.java`, plus CLI commands and small edits to the existing remote-trigger UI.

```text
core/src/main/java/jenkins/triggers/webhook/
├── WebhookTriggerConfiguration.java   # GlobalConfiguration: enabled, workers, history size, callback timeout (FR-040, FR-041)
├── WebhookJobProperty.java            # JobProperty holding Hook list (FR-001, FR-039)
├── Hook.java                          # Hook entity, HookChange history, validation (FR-002, FR-006)
├── ParameterMapping.java              # parameter ← path row (FR-019)
├── JsonPath.java                      # Restricted path grammar and evaluator (FR-020)
├── ParameterResolver.java             # body + query → build parameters, truncation, notes (FR-003, FR-012, FR-019)
├── Delivery.java                      # Delivery entity (data-model.md)
├── DeliveryOutcome.java               # Enum of outcomes (FR-031 plus unauthorized, error)
├── BuildRef.java                      # Build started by a delivery
├── CallbackResult.java                # Callback status, latency, body excerpt (FR-030)
├── DeliveryStore.java                 # Per-hook persistence, duplicate index, pruning, restart reload (FR-022, FR-031, FR-036)
├── Dispatcher.java                    # Bounded queue + pool; processes deliveries (FR-011)
├── Authorizer.java                    # Owner resolution and Item.BUILD checks (FR-024, FR-035)
├── WebhookEndpoint.java               # UnprotectedRootAction: POST /webhook-trigger/invoke/<hookId> (FR-008, FR-014)
├── WebhookCrumbExclusion.java         # CSRF exemption for the inbound endpoint only
├── WebhookCause.java                  # Cause shown as "Started by webhook …"
├── WebhookOwnerAction.java            # Queue action holding the owner ID
├── WebhookOwnerAuthenticator.java     # QueueItemAuthenticatorProvider: run as owner (FR-025)
├── WebhookBuildAction.java            # Run action: hook ID and delivery ID on the build
├── CallbackNotifier.java              # Pending tracking, completion, HTTP delivery and retries (FR-027–FR-030)
├── WebhookStatistics.java             # Counters for administrators (FR-044)
├── WebhookJobAction.java              # TransientActionFactory<Job>: Webhooks page, hook edits, Convert to webhook (FR-004–FR-007, FR-042)
├── preset/
│   ├── WebhookPreset.java             # ExtensionPoint: signature, event, delivery-ID, ref, defaults
│   ├── GitHubPreset.java
│   ├── GitLabPreset.java
│   ├── BitbucketCloudPreset.java
│   └── GenericPreset.java
├── Messages.properties                # Localizable strings (plus Messages.java, generated)
└── package-info.java

core/src/main/java/hudson/cli/
├── ListWebhooksCommand.java           # list-webhooks (FR-037)
├── CreateWebhookCommand.java          # create-webhook; prints secret once (FR-037)
├── DeleteWebhookCommand.java          # delete-webhook (FR-037)
└── RedeliverWebhookCommand.java       # redeliver-webhook (FR-037, FR-035)

core/src/main/resources/jenkins/triggers/webhook/
├── WebhookJobAction/index.jelly       # Hooks list with owner shown at top (FR-004)
├── WebhookJobAction/hook.jelly        # Hook edit page; secret shown once (FR-005, FR-007)
├── WebhookJobAction/deliveries.jelly  # Deliveries tab (FR-031, FR-032)
├── WebhookJobAction/delivery.jelly    # Expanded delivery: headers, query, body, derived parameters
├── WebhookJobAction/history.jelly     # Hook change history (FR-006)
├── WebhookTriggerConfiguration/config.jelly  # Admin settings (FR-040, FR-041)
├── WebhookTriggerConfiguration/stats.jelly   # Admin statistics (FR-044)
├── WebhookJobAction/help-*.html       # Field help, including the path syntax (FR-020)
└── Messages*.properties               # Translations follow existing locale files

core/src/main/resources/hudson/model/AbstractProject/
├── config.jelly                       # Remote-trigger banner: "Convert to webhook" (FR-042)
└── help-authToken.html                # Points to Webhooks (FR-043)

core/src/test/java/jenkins/triggers/webhook/
├── WebhookEndpointTest.java           # 202/403/404/405/413/503 behaviour, disabled hook, duplicate (FR-008–FR-016, US10)
├── WebhookEndToEndTest.java           # Create hook → delivery → build with mapped parameters (US1, US2)
├── WebhookOwnerTest.java              # Run as owner, unauthorized outcome, ownership change (US4, FR-024–FR-026)
├── WebhookFilterMappingTest.java      # Event, ref, mapping, truncation, query override (US2, US6)
├── WebhookDuplicateTest.java          # Duplicate by provider ID, per-hook scope, concurrent duplicates (US9)
├── WebhookCallbackTest.java           # Single callback, retries, 4xx explanation, cancelled/aborted builds (US5)
├── WebhookRedeliverTest.java          # Redeliver permissions, reference, no dedupe, rejected not offered (US8)
├── WebhookRestartTest.java            # JenkinsSessionExtension: history and pending callbacks survive restart (FR-036)
├── WebhookConfigRoundTripTest.java    # config.xml round trip, secret not in plain text (FR-039, FR-033)
├── WebhookMigrationTest.java          # Convert to webhook keeps old token working (US11)
├── preset/
│   ├── GitHubPresetTest.java          # Test vectors: signature, event, delivery ID
│   ├── GitLabPresetTest.java          # Token header, Event-UUID
│   ├── BitbucketCloudPresetTest.java
│   └── GenericPresetTest.java
├── JsonPathTest.java                  # Grammar accepted and rejected forms (FR-020)
└── ParameterResolverTest.java         # Truncation at character boundary, not-mapped notes

core/src/test/java/hudson/cli/
└── WebhookCommandsTest.java           # CLI behaviour, secret printed once (FR-037)
```

**Structure Decision**: One new package, `jenkins.triggers.webhook`, in core, because webhooks are a job trigger and belong beside the existing `jenkins.triggers` code. Provider-specific logic is isolated behind the `WebhookPreset` extension point, so the four presets stay small and each has its own test vectors. Delivery history is separate from configuration so that `config.xml` stays small. Existing core extension points are used throughout (`JobProperty`, `UnprotectedRootAction`, `CrumbExclusion`, `QueueItemAuthenticatorProvider`, `RunListener`, `QueueListener`, `TransientActionFactory`, `GlobalConfiguration`, `CLICommand`). No new module and no new dependency.

## Phase 0 summary

All NEEDS CLARIFICATION items were resolved by repository inspection and recorded in research.md (15 decisions). The main ones: hook storage as `JobProperty` (§1), the unauthenticated endpoint (§2), run-as-owner through `QueueItemAuthenticatorProvider` (§3), synchronous receipt with asynchronous dispatch (§5), provider signature table (§7), path grammar (§8), callback back-off of 5 s, 30 s and 120 s (§10).

## Phase 1 summary

- **data-model.md**: Hook, ParameterMapping, HookChange, Delivery, DeliveryOutcome, DerivedParameter, BuildRef, CallbackResult, plus storage locations, validation, state transitions and pruning.
- **contracts/inbound-delivery.md**: endpoint, provider headers, check order, response table, processing rules.
- **contracts/callback-payload.md**: callback JSON, field rules, retry and response handling.
- **contracts/cli-and-api.md**: four CLI commands, JSON views, the web redeliver action.
- **quickstart.md**: runnable validation scenarios for each user story, including the build and test commands.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

The repository has no ratified constitutional rules, so there are no principle violations. The table records deviations from the spec's current wording, which the spec needs to absorb:

| Deviation | Why needed | Simpler alternative rejected because |
|---|---|---|
| Two delivery outcomes beyond FR-031's five: `unauthorized` and `error` | US4 requires an outcome that names the authorization failure. An internal failure also needs a visible outcome, so that SC-005 holds ("every accepted delivery appears with its outcome and reason"). | Folding authorization failures into `filtered` would hide that a build was refused for permission reasons, which a developer must see. Amending FR-031 is cheaper than the confusion. |
| Delivery history kept in job-directory files rather than only in `config.xml` | Up to 500 deliveries per hook with full bodies (up to 5 MB each) would bloat configuration, slow every job save and leak history into configuration exports. | Keeping history in `config.xml` makes saves slow and exports unwieldy. A separate database would add a dependency the spec rules out. |

## Open items for the implementer

These are verifications, not open design questions. Each must be settled while implementing and recorded in the code's Javadoc:

1. Confirm the order in which `QueueItemAuthenticatorProvider` implementations are consulted (`core/src/main/java/hudson/model/queue/Tasks.java`), so that the hook owner's identity is applied to hook builds even when an administrator has configured another queue authenticator.
2. Confirm the Java release from the parent POM and the Jelly/Stapler API level in use (`StaplerRequest2`).
3. Confirm the current provider documentation for the GitLab event-UUID header, the Bitbucket Cloud signature and request-ID headers, and the GitHub header names (research §7). These are the only externally-defined values that the test vectors depend on.
4. Amend `spec.md` FR-031 to add `unauthorized` and `error`, and update the spec's Assumptions to match. Done in T090: FR-031 and the Assumptions now list both outcomes.
5. The "started by" line in the Pipeline Graph View is owned by another team (spec Assumptions). Plan the integration point (`WebhookCause`) and confirm the owning team's timeline.
   - **Recorded (T089)**: The integration point is `WebhookCause` (`jenkins.triggers.webhook`, extends `hudson.model.Cause`, with `getHookName()`). `Dispatcher` attaches it as a `CauseAction` on each webhook build, next to `WebhookBuildAction` (hook ID and delivery ID). The Pipeline Graph View change is owned by the Pipeline UX team and is not implemented in this feature. Its timeline is still to be confirmed with that team.

## Next steps

Run `/speckit-tasks` to generate tasks.md from this plan. Implementation must include a build and test run in an environment with a JDK and Maven, which this environment does not have (see quickstart.md).
