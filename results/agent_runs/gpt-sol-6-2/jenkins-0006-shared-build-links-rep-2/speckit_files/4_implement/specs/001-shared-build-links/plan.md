# Implementation Plan: Shared Build Links

**Branch** — Detached HEAD at `013d202165` (Spec Kit feature ID `001-shared-build-links`)  
**Date** — 2026-12-09  
**Spec** — [Shared Build Links](spec.md)

## Summary

Add expiring bearer links for individual Jenkins builds, with selectable holder views and actions, internal governance, and delivery. Use one core service for authorization, a persistent share store and dedicated Stapler routes that evaluate current policy for each request.

## Technical Context

| Area | Choice |
| --- | --- |
| Language | Java with the checkout’s JDK 21 baseline and JDK 25 CI coverage, Jelly, JavaScript and Jenkins message bundles |
| Dependencies | Stapler, Jenkins ACL and queue APIs, XStream/XmlFile, VirtualFile, optional Mailer/JUnit/folder integrations |
| Storage | Versioned controller files under JENKINS_HOME and in-memory lookup indexes rebuilt on startup |
| Testing | Maven reactor, core JUnit tests, test module JenkinsRule/RestartableJenkinsRule and browser tests, Vitest for client behavior where needed |
| Platform | Existing Jenkins controller WAR and CLI on supported controller platforms; main and configured resource origins |
| Performance | p95 at most one second for 40 finished-build links polling every 30 seconds on a busy test controller; bounded-memory streaming for 1–3 GB artifacts |
| Constraints | Finite expiry, immediate policy enforcement for subsequent requests, scoped responses and status correlation, durable history and retry state |
| Scope | Six user stories, three management scopes and eight holder locales. Product rollout targets remain 2.543 preview, 2.545 weekly and 2.552 LTS; the checkout is newer. |

## Constitution Check

**Before research** — Pass. The constitution file contains an unratified template. The feature uses the requested repository conventions and the specification supplies its acceptance gates.

**After design** — Pass. Core remains in the existing reactor, and plugin integration uses optional interfaces. Request-path scope, revocation, persistence and concurrency have explicit validation scenarios. Complexity tracking has no entries.

## Project Structure

```text
specs/001-shared-build-links/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/shared-build-links.md
core/src/main/java/
├── jenkins/share/                 # proposed feature package
├── jenkins/security/              # resource host routing
├── hudson/model/                  # Run permission and action integration
└── hudson/cli/                    # creation command
core/src/main/resources/
├── jenkins/share/                 # Jelly views and localized messages
└── hudson/model/Run/               # build UI integration
core/src/test/java/                  # service and model regression tests
src/main/js/                        # webpack frontend sources
test/src/test/java/                  # Jenkins harness and plugin integration tests
```

**Structure decision** — Keep durable state and scoped authorization under `jenkins.share` in core. Reuse core build actions, GlobalConfiguration, management links, item/run listeners, and the existing webpack asset pipeline.

## Implementation Design

1. Establish the store, job identity and indexes, inheritance and controller defaults, Run/Share evaluator, and atomic create/extend/revoke operations. Wire Run actions into the sidebar and overflow, job configuration/list and controller administration. Expose create via build POST, CLI and authenticated Pipeline calls through either transport. Expose audit events through an extension point and aggregate opt-in telemetry separately.
2. Add holder routes and isolated views with Summary, masked annotated and text console, Tests and scoped JSON. Resolve current policy for each request and suppress unavailable options. Poll status and console offset every five seconds while running. Localize holder strings in English, French, German, Japanese, Korean, Brazilian Portuguese, Simplified Chinese and Spanish.
3. Resolve related builds through actual cause edges with cycle detection and durable eligibility. Stream artifact bytes through the same policy guard with atomic transfer reservations. Add rerun with validated parameters, ordinary queue authorization and holder-specific progress correlation.
4. Add optional Mailer and four chat delivery adapters, recent approved destinations, test sends, deferred dispatch and durable retry. Revalidate link and destination each attempt and record sanitized outcomes.
5. Validate scope, policy, persistence and concurrency using the [quickstart](quickstart.md). Keep the performance and large-transfer checks separate from the routine integration run. Track SC-001/002 in the rollout cohort and SC-006 through observed design-partner onboarding.

See [research](research.md), [data model](data-model.md) and [interface contract](contracts/shared-build-links.md).
