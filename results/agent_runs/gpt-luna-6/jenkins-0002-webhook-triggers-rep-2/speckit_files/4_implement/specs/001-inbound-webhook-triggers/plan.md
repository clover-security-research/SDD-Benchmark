# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-inbound-webhook-triggers` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-inbound-webhook-triggers/spec.md`

## Summary

Add webhook support to Jenkins core. Store hook definitions, encrypted secrets, and audit history in a job-scoped `JobProperty`; expose an opaque-ID, POST-only endpoint for provider deliveries; durably record and deduplicate deliveries before acknowledging them; and process accepted deliveries on a bounded controller dispatcher. Schedule builds through Jenkins queue APIs with a queue action and `QueueItemAuthenticator` that preserve the hook owner's authority. Add provider adapters, parameter mapping, callbacks, job UI/JSON APIs, CLI commands, instance settings, and a conversion action for the legacy remote-trigger token without removing its existing behavior.

## Technical Context

**Language/Version**: Java; compile level inherited from the Jenkins Maven parent POM.

**Primary Dependencies**: Jenkins core APIs already present in this repository: Stapler, XStream/job configuration, `JobProperty`, `ParameterizedJobMixIn`, `QueueItemAuthenticator`, `RunListener`, `GlobalConfiguration`, existing CLI and configured HTTP client/proxy support. No new external library is required by this design.

**Storage**: Hook configuration and audit history in the owning job's normal `config.xml` via a persisted property; delivery records in a bounded, per-hook store under the owning job's root directory. No database or external queue.

**Testing**: Maven reactor; focused core tests under `core/src/test/java` and Jenkins controller integration tests under `test/src/test/java`, using the repository's existing JUnit and Jenkins test harness conventions.

**Target Platform**: Jenkins controller distributed as the existing WAR and run on a supported Jenkins Java runtime.

**Project Type**: Existing multi-module Java server application; implementation belongs primarily in `core`.

**Performance Goals**: Meet the spec's 99th-percentile 202 acknowledgment under 200 ms at 50 deliveries/second per controller. Acknowledge after request validation, authentication, atomic deduplication reservation, and durable acceptance record; do provider parsing beyond validation, mapping, scheduling, and callbacks asynchronously.

**Constraints**: 5 MB request limit; mapped values capped at 4 KB; maximum 20 hooks per job; default 500 deliveries per hook; bounded worker pool; constant-time secret comparison; mask authentication header values; enforce current `Item.BUILD` permission for each hook owner/target pair and never fall back to SYSTEM; preserve the legacy remote-trigger option through the period specified in the feature spec.

**Scale/Scope**: Controller-wide inbound endpoint and dispatcher; per-job configuration and authorization; per-hook deduplication and retention; up to the feature's configured request rate and per-job/per-hook limits.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders, not ratified principles, constraints, or gates. There are therefore no enforceable constitution gates to evaluate at this stage; the plan follows the repository's existing core APIs, Maven modules, and persistence conventions. This is recorded as N/A rather than treating placeholder text as project policy.

**Post-design check**: N/A for the same reason. The design uses existing core facilities and does not conflict with any ratified constitution requirement. Security and performance constraints below come from the feature specification.

## Project Structure

### Documentation (this feature)

```text
specs/001-inbound-webhook-triggers/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── webhook-http.md
│   └── webhook-cli.md
└── tasks.md              # Phase 2 output; not created by this planning step
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/webhook/             # Hook model, providers, dispatcher, store, endpoints
core/src/main/java/jenkins/webhook/security/    # Queue owner authentication and permission checks
core/src/main/java/hudson/cli/                  # Webhook CLI command(s)
core/src/main/resources/jenkins/webhook/        # Job/global configuration views and messages
core/src/test/java/jenkins/webhook/             # Core/provider/store tests
test/src/test/java/jenkins/webhook/             # JenkinsRule controller integration tests
```

**Structure Decision**: Keep the implementation in Jenkins core, with a cohesive `jenkins.webhook` package and subpackages for security and provider-specific behavior. Use `JobProperty` because `Job` is the common persisted extension seam across job families, whereas `Trigger` is only available to jobs implementing the trigger APIs. Add CLI commands under the existing core CLI package. Put controller-level integration tests in the existing `test` module.

## Complexity Tracking

No constitution violations identified. The separate delivery store is required to bound and retain operational history without rewriting the job configuration file for every delivery; the job property remains the canonical store for hook configuration.
