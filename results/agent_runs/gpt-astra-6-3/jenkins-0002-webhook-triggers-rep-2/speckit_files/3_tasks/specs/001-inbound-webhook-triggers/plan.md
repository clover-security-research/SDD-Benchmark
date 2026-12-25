# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-inbound-webhook-triggers` (Spec Kit identifier, detached HEAD) | **Date**: 2026-12-25 | **Spec**: [Inbound Webhook Triggers](spec.md)

**Input**: specs/001-inbound-webhook-triggers/spec.md

## Summary

Add a core job action and an authenticated public receiver. Commit each arrival before acknowledgement, dispatch through the existing build queue as the hook owner and track completion independently of visible history. Share configuration, authorization and replay logic across Jelly, remote API and CLI.

## Technical Context

- **Language/Version** — Java 21 baseline, CI on JDK 21 and 25, Jelly, localized properties and JavaScript.
- **Primary Dependencies** — Existing Jenkins extensions, Stapler, XStream, Spring Security ACLs, JSON-lib, JCA and JDK HTTP client. No new runtime dependency.
- **Storage** — Job config.xml, GlobalConfiguration and controller-local durable arrival files.
- **Testing** — Maven, JUnit, JenkinsRule, RestartableJenkinsRule, CLICommandInvoker and existing frontend tests.
- **Target Platform** — Jenkins controller, all Job types including Freestyle and Pipeline.
- **Project Type** — Jenkins core feature with WAR help and test harness integration.
- **Performance Goals** — p99 acknowledgement within 200 ms at 50/s, partner median push to start below five seconds.
- **Constraints** — 5 MiB raw input, 4 KiB values and excerpts, no network or storage work under exclusive queue access. Budget roughly 49 GiB for 10,000 maximum-size pending bodies before history, metadata and filesystem overhead. Stream to bounded temporary storage and clean abandoned files.
- **Scale/Scope** — 20 hooks per job, 500 visible arrivals each, 10,000 pending controller-wide. Exclude folder hooks, SCM changes and deferred features listed in the spec.

## Constitution Check

**Before research — Pass.** The constitution contains only unratified template placeholders. No project principles or exceptions are defined. Apply the feature's explicit compatibility, confidentiality and dependency constraints.

**After design — Pass.** Existing core APIs and local storage meet the dependency constraint. The design preserves legacy entry points, isolates the receiver exemption and requires explicit owner execution. Runtime security, interoperability and latency remain validation gates before release.

## Project Structure

### Documentation (this feature)

```text
specs/001-inbound-webhook-triggers/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/webhooks.md
└── quickstart.md
```

### Source Code (repository root)

```text
core/src/main/java/
  jenkins/webhooks/             receiver, configuration, journal, dispatch, listeners, API
  hudson/model/                 Job, AbstractItem, Queue and Executor integration
  hudson/cli/                   four CLICommand extensions
core/src/main/resources/
  jenkins/webhooks/             Jelly views, localized messages and help
  hudson/model/BuildAuthorizationToken/config.jelly
war/src/main/webapp/help/project-config/triggerRemotely.html
core/src/test/java/jenkins/webhooks/
test/src/test/java/jenkins/webhooks/
test/src/test/resources/jenkins/webhooks/
```

**Structure Decision** — Keep feature services in one core package. Limit shared model changes to lifecycle and identity enforcement. Follow [research](research.md), [storage invariants](data-model.md) and [interface contracts](contracts/webhooks.md).

## Integration design

1. **Configuration and migration (FR-01–04, 15–18).** Register job actions and System settings. Share validated writes and audit across all paths including update-job. Convert using BuildAuthorizationToken.getEncryptedToken without displaying or modifying it. Document signing and the [Generic example](quickstart.md) in remote-trigger help. Preserve legacy behavior through at least 2028 LTS.
2. **Receipt and routing (FR-05–10).** Resolve indexed hook, authenticate, commit and signal a bounded worker pool. Resolve owner via current realm without creating users. Reject missing or disabled identities. Under owner ACL resolve distinct source and additional jobs, check buildability and Item/Build per job, and isolate failures. Use ParametersDefinitionProperty definitions, createValue, isValid and defaults, dropping undeclared values and rejecting invalid conversions per target. Attach a localized Cause with hook name, delivery ID and source IP.
3. **Execution (FR-10, 14).** Persist identity and target key on queue and run. Recheck current authorization before execution outside queue locks, cancel revoked work and prevent default authentication fallback. Preserve the admitted owner across edits. Coordinate Pipeline Graph View cause presentation and verify resumed Pipeline identity before release. Unsupported job schedulers must record a safe failure.
4. **History and completion (FR-11–15).** QueueListener and RunListener enqueue lightweight reconciliation events. Persist terminal outcomes and schedule due notifications independently of dispatch workers. Retry from protected original input using current rules. Expose only permission-filtered views.
5. **Operations (FR-17, 19).** With jenkins.webhooks.enabled=false hide actions, reject admission and suspend new dispatch and replay. Continue tracking existing runs and settling outstanding callbacks. Expose administrator-only rolling minute outcome counts, acceptance and start-delay histograms, pending gauge and logical callback success fraction without job or delivery labels. Validate via [quickstart](quickstart.md).

## Complexity Tracking

No constitutional exceptions. Queue and filesystem commits are separate. Uncertain submissions require review, and callback recipients must deduplicate retries.
