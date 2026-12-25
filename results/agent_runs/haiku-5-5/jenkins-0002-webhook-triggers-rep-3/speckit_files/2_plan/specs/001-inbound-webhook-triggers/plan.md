# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-inbound-webhook-triggers` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-inbound-webhook-triggers/spec.md`

**Note**: This plan was produced by the `/speckit-plan` command. Phase 0 output is [research.md](research.md).
Phase 1 outputs are [data-model.md](data-model.md), [contracts/](contracts/) and [quickstart.md](quickstart.md).

## Summary

Give every buildable job a managed set of up to 20 webhooks. Each hook has a random URL
(`/webhook-trigger/{hookId}`), a secret, a preset (GitHub, GitLab, Bitbucket Cloud or Generic), event and
ref filters, parameter mappings from the delivery body and query string, optional also-start jobs and an
optional result callback. Deliveries are authenticated over the raw body, stored before the sender is
answered, then processed on a bounded dispatch pool. Builds run as the hook's owner through the existing
scheduling path, so quiet periods, queue limits and permissions apply as for Build Now. Every delivery is
kept (last 500 per hook) with its outcome and reason, and is shown in a Deliveries tab that job readers can
use without an administrator.

Technical approach (from research.md): a `JobProperty` holds the hooks, so they are saved in job
configuration; an `UnprotectedRootAction` receives deliveries, with a global index mapping hook identifiers
to jobs; deliveries are persisted as XML files under the job root; dispatch runs on a bounded
`ThreadPoolExecutor`; builds start under `ACL.impersonate2` with `ParameterizedJobMixIn.scheduleBuild2`;
the callback uses `ProxyConfiguration`. No new third-party dependency is added.

## Technical Context

**Language/Version**: Java, at the source level the `core` module compiles at. JDK 21 or 25 (CONTRIBUTING.md).

**Primary Dependencies**: Jenkins core only: `JobProperty`/`JobPropertyDescriptor`, `UnprotectedRootAction`,
`CrumbExclusion`, `ItemListener`, `RunListener`, `QueueListener`, `Cause`, `ParameterizedJobMixIn`,
`ACL.impersonate2`, `User.impersonate2`, `hudson.util.Secret`, `XmlFile`, `ProxyConfiguration`,
`GlobalConfiguration`, Stapler and Jelly for the UI. No new dependency (research R1 to R22).

**Storage**: The hooks are in the job's `config.xml` (through `WebhookJobProperty`). Deliveries are one XML
file each under `<job root>/webhooks/<hookId>/deliveries/`. Global settings are in the global configuration.
All survive restart (FR-048).

**Testing**: JUnit 5 unit tests and the Jenkins test harness (`JenkinsRule` / `@WithJenkins`, see
`core/src/test/java/hudson/model/StubJob.java`). Spotless formatting is enforced by the build.
Commands in quickstart.md.

**Target Platform**: Jenkins controller on Linux, Windows and macOS, the same as the rest of core.

**Project Type**: Core server feature: backend (receiver, dispatch, storage, callback), server-rendered web UI
(Jelly), REST via `api/json`, and CLI commands.

**Performance Goals**: The "accepted" answer within 200 ms for 99% of valid deliveries at 50 deliveries per
second per controller (SC-003). Median push-to-build under 5 seconds for design partners (SC-010). Callback
within 30 seconds of the last build for 95% of deliveries (SC-007).

**Constraints**:
- Body limit 5 MB, refused before storage (FR-021).
- Up to 20 hooks per job (FR-002), 500 deliveries kept per hook (FR-043), mapped values up to 4 KB (FR-028).
- Secrets stored encrypted and never shown again in full (FR-004, FR-046).
- A webhook can never start a build the owner could not start with Build Now (G3, FR-034, FR-035, FR-039).
- No sign-in needed to deliver; the secret is the only credential (FR-022).
- Callbacks: http and https only, 10 s timeout by default, up to 3 retries (FR-042).
- Refused deliveries (queue full) leave no record and are answered 503 (FR-062).

**Scale/Scope**: Per controller: thousands of jobs at most, each with up to 20 hooks, each keeping up to 500
delivery records. Dispatch: 4 workers by default, configurable.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: its principles and governance are
placeholders such as `[PRINCIPLE_1_NAME]`. No ratified principle exists to check against, so no gate can
fail on a principle. Research R26 records this.

In place of the missing principles, the plan applies the repository's own rules, and each one is met by
design:

| Rule (source) | How the plan meets it |
|---|---|
| Java build and tests per CONTRIBUTING.md | Maven build commands and JUnit/Jenkins-harness tests in quickstart.md. |
| Spotless formatting enforced by `spotless-maven-plugin` in `pom.xml` | Applies to all new Java files. |
| `@since TODO` on new public API (`update-since-todo.py`) | Required for every new public type and method (R24). |
| Internal state marked `@Restricted(NoExternalUse.class)` | Registry, stores, dispatch and callback internals. |
| Crumb exclusion only where needed (`ApiCrumbExclusion`, `CliCrumbExclusion` precedents) | Only `/webhook-trigger/` is exempt; it is protected by the secret instead (R5, R6). |
| English strings in `Messages.properties`; translations via the translation process | Only English is written (R25). |
| No new dependency in core unless needed | None added (R1 to R22). |

**Result**: PASS under the repository's own rules. No principle is violated because none is defined.

## Project Structure

### Documentation (this feature)

```text
specs/001-inbound-webhook-triggers/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output (decisions R1 to R26)
├── data-model.md        # Phase 1 output (entities, states, relationships)
├── quickstart.md        # Phase 1 output (end-to-end validation guide)
├── contracts/
│   ├── delivery-endpoint.md        # Public HTTP receiver contract
│   ├── callback-message.md         # Result message posted to the sender
│   └── management-interfaces.md    # Web UI routes, REST and CLI operations
├── checklists/          # Existing, from earlier steps
└── tasks.md             # Phase 2 output (/speckit-tasks command, NOT created here)
```

### Source Code (repository root)

Jenkins core layout. New code is added to existing modules; no new module is created.

```text
core/src/main/java/jenkins/webhook/
├── WebhookJobProperty.java          # JobProperty holding the job's hooks (FR-003, FR-012)
├── WebhookHook.java                 # Hook value: id, name, preset, Secret, owner, filters, mappings, audit
├── ParameterMapping.java            # Parameter name and body path
├── WebhookPreset.java               # GitHub, GitLab, Bitbucket Cloud, Generic: headers, verification, refs, defaults
├── WebhookAuthenticator.java        # Constant-time signature and token checks over the raw body (R6)
├── WebhookRegistry.java             # Global hookId -> job index, rebuilt at startup (R4)
├── WebhookReceiver.java             # UnprotectedRootAction at /webhook-trigger; answers 202/403/404/413/503
├── WebhookCrumbExclusion.java       # CrumbExclusion for /webhook-trigger/ (R5)
├── DeliveryStore.java               # One XML file per delivery; bounded history; duplicate lookup (R9, R16)
├── WebhookDelivery.java             # Delivery record; outcome, reason, stages, masked headers (data-model §5)
├── StartedBuild.java                # Build reference on a delivery
├── CallbackRecord.java              # Callback outcome on a delivery
├── DispatchService.java             # Bounded executor, workers, pipeline: filter, map, authorise, schedule (R8, R10)
├── RefGlob.java                     # Exact glob matcher for ref patterns, no regex (R12)
├── ParameterPath.java               # Parser and evaluator for $, .name, [n], ["quoted"] (R11)
├── ParameterFilter.java             # Keeps only parameters the job defines (FR-030)
├── WebhookCause.java                # Cause shown on builds started by a hook (FR-036, R13)
├── BuildCompletionListener.java     # RunListener and QueueListener: tracks builds, triggers callback (R14)
├── CallbackSender.java              # Callback POST with proxy, redirects, timeout, retries (R15)
├── WebhookGlobalConfiguration.java  # Admin settings: enabled, workers, history size, callback timeout (R20)
├── WebhookJobAction.java            # Job page: hooks, create, edit, delete, regenerate, take ownership, convert (UI)
├── WebhookDeliveriesAction.java     # Deliveries tab, expanded delivery, redeliver (UI)
├── WebhookApi.java                  # Exported model for api/json; never includes secret (R22)
├── WebhookFactory.java              # TransientActionFactory adding the Webhooks page to every Job (FR-001)
├── LegacyTokenMigration.java        # Banner and Convert to webhook for the remote-trigger token (R21)
├── WebhookStartupInitializer.java   # @Initializer: builds the registry, resumes pending callbacks (FR-048)
└── Messages.properties              # English UI strings

core/src/main/resources/jenkins/webhook/
├── WebhookJobProperty/               # config.jelly for the job configuration section
├── WebhookJobAction/                 # index, hook, create, edit, audit, banner jelly views
├── WebhookDeliveriesAction/          # deliveries.jelly, delivery.jelly (masked headers, mapped values)
├── WebhookGlobalConfiguration/       # config.jelly for admin settings
└── *.html                            # help text for each field (FR-059 for the legacy option)

core/src/main/java/hudson/cli/
├── ListWebhooksCommand.java          # list-webhooks (contract management-interfaces.md)
├── CreateWebhookCommand.java         # create-webhook: secret shown once
├── DeleteWebhookCommand.java         # delete-webhook
└── RedeliverWebhookCommand.java      # redeliver-webhook: FR-047, needs Item.BUILD

core/src/main/resources/hudson/model/AbstractProject/
└── (existing, edited) help-authToken.html: point to Webhooks (FR-059)

core/src/test/java/jenkins/webhook/
├── RefGlobTest.java                  # exact glob semantics, no regex (FR-024)
├── ParameterPathTest.java            # path syntax, unmatched paths, truncation (FR-027, FR-028)
├── WebhookAuthenticatorTest.java     # four presets, wrong and missing secret (SC-002)
├── WebhookDeliveryMaskingTest.java   # masked headers stored (FR-046)
├── DeliveryStoreTest.java            # duplicate rules, history bound, survive restart (FR-031, FR-043, FR-048)
├── WebhookIntegrationTest.java       # US1 to US12 end to end with JenkinsRule
├── DispatchPermissionTest.java       # owner lacks Build; owner missing; also-start partial (FR-035, FR-038)
├── CallbackSenderTest.java           # retries, redirects, schemes, timeouts (FR-042)
└── WebhookRestartTest.java           # restart keeps history and resumes callbacks (FR-048)

cli/ or core/src/test/java/hudson/cli/
└── WebhookCliTest.java               # CLI commands (contract management-interfaces.md)
```

**Structure Decision**: All server code goes into a new `jenkins.webhook` package in `core`, because the
feature is part of the core product (FR-057) and must not need a separate installation. It follows the
existing split of `core/src/main/java/jenkins/*` (job extension points) and `hudson/cli` (CLI commands). The
UI uses Jelly views under `core/src/main/resources/jenkins/webhook/`, the same as the other job pages. The
only edits to existing files are the help text of the legacy remote-trigger option (FR-059).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. The constitution has no ratified principles, and the repository's own rules are met (see
Constitution Check above). The package has about 25 classes, which is the size the feature needs: the
spec covers a receiver, a dispatcher, storage, a callback, three interfaces and an admin page. Each class
has one job, and none is a pattern without a current use.

## Decisions Recorded Without a Reviewer

The skill ran without anyone to answer questions. These choices were made on the basis of the spec and the
repository, and they can be revisited. Each one is also recorded in research.md.

1. **Hooks as a `JobProperty`** (R3): so copy, export and import carry them (FR-012).
2. **URL uses a global random identifier, not the job name** (R4): renames do not break senders; unknown
   identifiers are answered 404 quickly.
3. **Persist first, then queue; refuse with 503 if the queue is full** (R7): an accepted delivery is never
   lost; a refused one leaves no record (FR-062).
4. **Disabled feature answers 404, the same as an unknown hook** (R20): the feature does not reveal hook
   identifiers when it is turned off.
5. **Body over 5 MB answered 413** (R7): the spec says "refused" without a status; 413 is the standard answer.
6. **Duplicate answered 202, with the record marked `DUPLICATE`** (contract): stops retry storms; the spec
   does not name a status.
7. **Source address is the TCP peer address** (contract): the core has no trusted-proxy setting, and reading
   `X-Forwarded-For` would let any sender forge it.
8. **GitLab pasted secret must be at least 16 characters** (R18): a judgement call that blocks trivially
   guessable tokens; the spec does not give a minimum.
9. **Glob matching supports `*`, `**` and `?`, with no regex** (R12): FR-024 requires exact matching.
10. **Credential headers masked with a fixed-length mask** (R17): the spec asks for masking but not for a format.
11. **Owner lookup by user id; a missing or unknown user is "owner could not be resolved"** (R19, US8 AS-3).
    Jenkins core has no per-user disabled flag, so a disabled account is handled by the permission check
    (it is treated as lacking permission), not by a separate check.
12. **Callback pending state persisted and resumed at startup** (R14): needed for FR-048 when a restart
    happens mid-delivery.

## Open Items for Later Steps

- Tasks (`/speckit-tasks`) break this plan into work items. Nothing in `tasks.md` exists yet.
- Security review of the two known limitations (replay with a new delivery identifier, query parameters
  not signed) is listed in the spec and is not part of this plan.
- The Pipeline Graph View "started by" line is a dependency owned by another team (spec Assumptions).
