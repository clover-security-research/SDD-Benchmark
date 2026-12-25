# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch** `001-promote-job-bundles` (Spec Kit identifier, checkout detached at `013d202165`)  
**Date** 2026-12-24  
**Input** [Feature specification](spec.md)

## Summary

Build one enabled-by-default Jenkins core promotion service for file transfer and trusted controller pulls. Route UI, CLI and automation through the same authorization, masked preview, review and recoverable application logic. Keep controller policy, credentials and build state local.

## Technical Context

| Area | Choice |
|---|---|
| Language and build | Java 21 baseline, Maven reactor, JDK 21 and 25 validation |
| Primary dependencies | Jenkins extension APIs, Stapler, Jelly, Messages.properties, args4j, JDK ZIP/JCA/HTTP, existing JSON and Jenkins XML facilities |
| Storage | Private JENKINS_HOME/promotions files, AtomicFileWriter for record replacement, original item config.xml locations |
| Testing | JUnit Jupiter, JenkinsRule, RestartableJenkinsRule where appropriate, HtmlUnit, CLICommandInvoker, two isolated controllers |
| Target and type | Jenkins controller WAR on supported platforms, built-in web and CLI functionality |
| Performance | Stream one configuration at a time, page diffs, median linked single-job start to apply under 120 seconds |
| Scale and constraints | 312 nested jobs, default 200 MB archive, 24-hour staging, seven-day review, no partial commits or secret disclosure |

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md is an unratified placeholder with no active gates. Apply the specification and repository build conventions. No new runtime service or mandatory plugin dependency.

**After design — pass.** The design keeps plugin fixtures in test, uses existing core interfaces and limits new public extension surfaces to integration and audit needs. Authorization, protected review, recovery and confidentiality have explicit validation scenarios. No constitution exceptions.

## Project Structure

### Documentation (this feature)

```text
specs/001-promote-job-bundles/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── bundle.md
│   └── promotion.md
└── quickstart.md
```

### Source Code (repository root)

```text
cli/src/main/java/hudson/cli/CLI.java   client file streaming
core/src/main/java/
  jenkins/promotion/             service, codec, trust, policy, review, journal, audit
  hudson/cli/                    CLICommand extensions
  hudson/model/AbstractItem.java update lifecycle
  hudson/model/Items.java        configuration loading
  hudson/model/ItemGroupMixIn.java creation lifecycle
core/src/main/resources/jenkins/promotion/  Jelly, help, localized messages
core/src/test/java/jenkins/promotion/       codec, protocol and state tests
test/src/test/java/jenkins/promotion/       controller integration and UI tests
test/src/test/resources/jenkins/promotion/  fixtures
docs/                                       operator and migration guide (AsciiDoc)
```

**Structure decision.** Keep implementation classes internal. Use TransientActionFactory for item actions, a root action for orchestration, ManagementLink for trust, GlobalConfiguration for limits and a folder configuration section for local policy. Keep CLI transport unchanged.

## Phase 0 — Research

[Research decisions](research.md) resolve integration, security, persistence and review choices. Require a real Folder round trip and failure recovery with plugin-backed jobs before declaring a type supported.

## Phase 1 — Design and delivery sequence

1. **Offline transfer and preview (FR-01–06).** Implement the [bundle contract](contracts/bundle.md). Walk authorized branches parent first. Validate the entire archive and resolve local names before diffing. Compare normalized XML excluding only declared local fields, retaining order-sensitive lists. Match secret slots by structural location. Page side-by-side results with counts, plugin/version, credential and node warnings. Treat load failures as fatal even after warning.
2. **Application (FR-07–08).** Bind confirmation to actor, destination and preview revision. Acquire the commit lock and coordinate affected parent/item writes with ordinary save, rename, delete and create paths in stable path order. Re-read versions, ACLs and protection under lock. Preflight new parents using staged hierarchy and recheck actual parent permissions before each create. Suspend queue dispatch for affected items until resolution. Factor creation and update routines to defer saves' notifications, triggers and scheduling until commit. Preserve existing object identity, builds, next numbers, workspaces, local folder policy and stores. Follow the [journal protocol](data-model.md). Test both in-memory and on-disk recovery.
3. **Controller links (FR-09–12).** Add identity testing, acceptance and isolated signed endpoints per [interface contract](contracts/promotion.md). Bind the source action to the accepted target URL. Resolve handoff selection through the target's own link after login. Never import browser-supplied configuration or trust decisions.
4. **Independent review (FR-13–15).** Resolve protection across all ancestors and affected existing folders. Route the entire submission to one durable request when any match. Use versioned transitions, fresh linked pulls and separate reviewed/applied snapshots. Revalidate deadline, requester submission eligibility and approver rights immediately before commitment.
5. **Operations (FR-16–19).** Expose item-scoped history and a post-commit ExtensionPoint event. Add AsyncPeriodicWork for expiry and cleanup, admin-only settings and aggregate counters. Provide opt-in FINE diagnostics with operation ID, step, duration and outcome codes only. Document setup, trust scope, CLI/API, independent inspection and comparison, and migration from Job Import by recreating links, verifying previews and retiring old automation after validation. Never migrate stored passwords.
6. **Validation.** Execute [quickstart](quickstart.md) against the proposed interfaces. Include Windows path collisions, concurrent writes, interruption and replay in CI. Track release outcomes separately from test results.

## Complexity Tracking

No gate violations.
