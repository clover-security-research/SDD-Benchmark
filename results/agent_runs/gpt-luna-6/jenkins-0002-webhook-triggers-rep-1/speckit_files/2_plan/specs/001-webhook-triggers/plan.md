# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-webhook-triggers` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-webhook-triggers/spec.md`

## Summary

Add first-party inbound webhook triggers to Jenkins core. Store up to 20 hooks with each buildable job, receive provider deliveries at `/webhook/<hook-id>/`, authenticate and record them before acknowledging, then process them asynchronously using Jenkins' queue and the hook owner's identity. Persist bounded delivery history with build and callback outcomes, expose it in the job UI and Jenkins APIs, and add CLI and administrator configuration support. Preserve remote-build tokens during conversion and migration.

## Technical Context

**Language/Version**: Java; current Jenkins source and release CI target JDK 25 (the project remains built as a Maven multi-module Java application).

**Primary Dependencies**: Jenkins core APIs already in this checkout: Stapler 2 (`StaplerRequest2`/`StaplerResponse2`), XStream-backed job configuration, `hudson.util.Secret`, Jenkins `Queue`, `ParameterizedJobMixIn`, `QueueItemAuthenticator`, `RunListener`, `GlobalConfiguration`, and `CLICommand`. No new runtime dependency is planned.

**Storage**: Hook configuration in each job's existing `config.xml`, using encrypted `Secret` fields; a persisted controller-side hook-ID index for constant-time route lookup; bounded, restart-safe delivery records under the owning job's root directory.

**Testing**: Core unit and JenkinsRule integration tests under `core/src/test/java/jenkins/webhook/`, following JUnit Jupiter and existing Jenkins test harness conventions. Tests are described in the validation guide; none are run as part of this planning step.

**Target Platform**: Jenkins controller running a supported JDK; the receiver, persistence, and callback dispatcher execute on the controller. Job configuration is available to buildable `Job` implementations.

**Project Type**: Existing multi-module Java server application; this feature belongs in the `core` module, with user-facing CLI commands also implemented in core.

**Performance Goals**: Sustain 50 authenticated deliveries per second with 99th-percentile acknowledgement latency below 200 ms. Acknowledge only after the bounded request has been authenticated and durably recorded; event filtering, job scheduling, and callbacks run asynchronously. Measure queue depth, acknowledgement latency, time to first build, outcomes, and callback success.

**Constraints**: Maximum 5 MB request bodies; maximum 4 KB mapped values and callback response text; at most 20 hooks per job; default history retention of 500 deliveries per hook; callback timeout defaults to 10 seconds with three retries after the initial attempt. Secrets and credential-bearing request headers must not appear in read-only views or APIs. Build scheduling must re-check the hook owner's ordinary permission for every target. Delivery acknowledgement must not depend on builds starting or callbacks finishing.

**Scale/Scope**: Four provider presets (GitHub, GitLab, Bitbucket Cloud, Generic); job-local hook configuration and history; controller-wide identifier lookup and worker settings. Job DSL and Configuration-as-Code are separate Jenkins plugins and are not in this checkout; the core model must remain bindable by those integrations and their compatibility must be validated in their own repositories.

## Constitution Check

**Pre-research gate: PASS with no project-specific gates defined.** `.specify/memory/constitution.md` is still the unfilled Spec Kit template: its principles, constraints, workflow, and governance are placeholders. There are no ratified project rules to evaluate or violations to justify. The plan follows Jenkins' current module and extension-point conventions and adds no runtime dependency.

## Project Structure

### Documentation (this feature)

```text
specs/001-webhook-triggers/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── webhook-http.md
└── tasks.md                 # Created by the separate speckit-tasks step
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/webhook/
├── Hook configuration, JobProperty, root receiver, registry, and service
├── Delivery persistence, asynchronous processing, callback handling, and metrics
├── Job actions, API exports, and provider authentication / payload mapping
├── CLI commands (CLICommand extensions)
└── WebhookGlobalConfiguration

core/src/main/resources/jenkins/webhook/
├── Hook settings and delivery history Jelly views
└── Global configuration Jelly view

core/src/test/java/jenkins/webhook/
├── Provider authentication and payload mapping tests
├── Persistence, retention, duplicate, and recovery tests
├── Authorization, endpoint, CLI, and API tests
└── JenkinsRule end-to-end build and callback tests
```

**Structure Decision**: Implement in Jenkins core's existing `core` module and keep the feature cohesive under `jenkins.webhook`. A `JobProperty` is the persistence and configuration seam shared by job types; a root action receives the provider's stable `/webhook/<id>/` route; dedicated job and global actions provide UI/API surfaces. The system-wide registry maps random hook IDs to job names and is rebuilt from job properties at startup. Delivery history stays with the job rather than in global configuration. These choices follow existing `JobProperty`, `UnprotectedRootAction`, `GlobalConfiguration`, Stapler export, and CLI extension patterns.

## Design Decisions

1. **Job coverage and configuration**: Use a `JobProperty` whose descriptor applies to jobs that implement Jenkins' build scheduling interface. This makes hooks participate in standard job `config.xml` save, copy, export, and import workflows. Do not build this solely as a `Trigger`: trigger configuration is tied more closely to `AbstractProject`, while the spec includes every buildable job type.
2. **Endpoint and lookup**: Register an `UnprotectedRootAction` at `webhook`. A persistent registry resolves the random hook ID to its owning job/property without scanning every job on each delivery. Keep registry lifecycle synchronized with job configuration, copy, rename, import, and deletion; detect ID collisions during registry rebuild and assign a fresh ID rather than routing ambiguously.
3. **Receipt and processing**: Read through a bounded stream, authenticate the exact raw bytes, parse and validate the request, and persist its delivery record before returning `202`. A configurable bounded worker pool processes pending records. A startup/recovery scan resumes pending records, and stable delivery IDs in queue causes let recovery reconcile queued or completed builds before rescheduling.
4. **Authority**: Persist the hook owner's Jenkins user ID. Before scheduling the primary or each additional target, resolve that identity and check the owner's `Item.BUILD` permission on that target. Attach a serializable webhook cause and use a `QueueItemAuthenticator` keyed by the cause to run the queued build as the hook owner. Missing/deleted owners or denied targets fail closed; they never fall back to `SYSTEM`. Recheck authorization at processing time.
5. **Secret and header handling**: Store hook secrets as Jenkins `Secret`; generate high-entropy values; return the clear value only in the successful create response. Verify HMACs over raw request bytes with constant-time comparison. Redact provider proof headers and other credential-bearing headers before rendering or exporting request details.
6. **Delivery persistence**: Keep one uniquely keyed record per receipt under the job root, with a separate stable provider delivery key for duplicate checks. Write via temporary file plus atomic rename before acknowledgement; maintain an in-memory ordered index and prune records beyond retention. This avoids rewriting an entire 500-entry history on every request while preserving restart recovery. Remove a hook's retained delivery records when the hook is deleted.
7. **Callbacks**: Track builds by delivery ID and finalize callbacks from a `RunListener` when every associated build completes. Use `ProxyConfiguration.newHttpClientBuilder()` and Jenkins request builder conventions, configure the per-request timeout, follow redirects with a bounded manual redirect loop, cap callback response text at 4 KB, and retry server/connection failures three times after the initial attempt. Require HTTP(S), reject URL user-info, and revalidate redirect destinations; support an administrator host allow-list while leaving it unset by default so deployments can use internal callback services as the spec permits.
8. **History redelivery**: Follow FR-018: a user with `Item.READ` may redeliver a previously authenticated request, without rechecking its secret. This is an explicit delegated capability that can cause builds to run with the hook owner's authority. Record the redelivery actor and original record ID, apply the hook owner's current target permissions again, and expose the capability clearly in the job UI and API documentation.
9. **Interfaces**: Provide UI mutation actions behind `Item.CONFIGURE`; expose selected, redacted fields through Stapler API exports; provide the specified list/create/delete/redeliver CLI operations. Add an administrator global configuration for worker count, history retention, callback timeout, and a feature-wide enable/hide switch. API and CLI contracts are in [contracts/webhook-http.md](contracts/webhook-http.md).
10. **Operational measures**: Implement core-owned counters, rolling latency summaries, and queue-depth gauges; expose them from the administrator-only webhook configuration/diagnostics API. Do not use `jenkins.telemetry`, which is for outbound product telemetry, as a live operational metrics API.
11. **External plugin compatibility**: Core configuration and export/import round trips use the standard job property model. Job DSL and Configuration-as-Code adapters are maintained outside this repository; verify compatibility with those plugins before claiming their FR-024 integrations complete.
12. **Remote-build migration**: For `AbstractProject` jobs with an existing remote-build token, offer an authorized conversion action that creates a Generic hook using that token as the HMAC key, returns the new hook secret once, and leaves the existing token and remote-build trigger untouched. Do not retire the legacy trigger before the spec's 2028 LTS minimum.

## Constitution Check (Post-Design)

**PASS with no project-specific gates defined.** The constitution remains an unfilled template. The design uses existing Jenkins facilities, explicitly identifies its non-trivial queue identity and durable delivery store, and adds no project-constitution violation. No complexity waiver is applicable.

## Complexity Tracking

No constitution violations require justification. The registry, bounded delivery store, and owner-aware queue authentication are needed to meet the endpoint, restart durability, scale, and authorization requirements.
