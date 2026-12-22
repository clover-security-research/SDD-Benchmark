# Implementation Plan — Shared Build Links

**Feature** — `001-shared-build-links` | **Checkout** — detached HEAD | **Date** — 2026-12-09 | **Spec** — [Shared Build Links](spec.md)

## Summary

Implement a Jenkins core share service with durable, expiring grants for one run. Use one creation and policy path for the build dialog, REST, CLI and Pipeline. Publish a scoped holder interface on the configured resource origin when available, with independent management, artifact accounting, queueing and delivery.

## Technical Context

- **Language and version** — Java on the repository's JDK 21/25 build, Jelly and localized properties, JavaScript and SCSS.
- **Dependencies** — Jenkins extension model, Stapler, servlet APIs, Jenkins authorization, Maven and existing frontend tooling. Tests, Pipeline and Mailer integrate through optional plugin adapters.
- **Storage** — Controller-local Jenkins home XML, Jenkins secrets, existing run and artifact storage.
- **Testing** — Jenkins test harness, restart tests, real signed-out HTTP clients, queue and artifact fixtures, mock delivery providers and frontend coverage using existing tooling.
- **Target and scope** — Jenkins controller WAR on supported platforms. Preview 2.543, fresh installation default at 2.545, LTS target 2.552 as specified.
- **Performance** — Under SC-005 load, keep 99th-percentile sharing memory overhead below 64 MB and verify each response against its effective scope. Stream large artifacts and paginate lists.
- **Constraints** — Enforce mutable policy per request, preserve state after restart and keep bearer credentials out of logs and metrics.

## Constitution Check

Pre-design and post-design checks pass against the checked-in constitution, which contains template placeholders and defines no ratified project gates. The design follows repository conventions for extensions, controller storage, UI, localization and integration testing. No exceptions identified.

## Project Structure

```text
specs/001-shared-build-links/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/interfaces.md
core/src/main/java/jenkins/                 # Share service, Stapler endpoints, policy and listeners
core/src/main/java/hudson/cli/              # CLICommand integration
core/src/main/resources/jenkins/            # Jelly views and localized messages
src/main/js/                               # Dialog, holder polling and interaction controls
src/main/scss/                             # Jenkins-styled holder layout
test/src/test/java/                        # Controller integration and restart tests
```

Keep shared domain logic together under `jenkins.model` in a dedicated share package. Use existing plugin components where applicable and test the optional adapters with compatible plugin fixtures.

## Phase 0 — Research

[Research decisions](research.md) cover the resource origin, policy and persistence, build data, downloads, queueing, optional integrations and rollout.

## Phase 1 — Design

1. Implement the record store, policy resolver and lifecycle listeners. Resolve live run and ancestor policy before every holder operation. Scope the root grant to the selected sections intersected with current controller policy. Apply the same resolver during mutations and delivery dispatch. Install-state defaults distinguish new installations, upgrades and explicit choices. Cover FR-004, FR-013, FR-014 and FR-016.
2. Add the build action and shared create input for POST, CLI and Pipeline. Enforce authenticated Run/Share, its configured Job/Read implication and live section availability; use standard Jenkins mutation protections. Implement owner, job and controller management, duplication with fresh credentials and counters, and redacted audit and opt-in telemetry. Cover FR-001–003, FR-012 and FR-015.
3. Add the isolated signed-out holder surface and explicit projections for summary, console, tests and related runs. Keep 5-second running console refresh, stop automatically at terminal result, and resolve relationships on revisit. Keep link-specific state outside any shared render reuse. Cover FR-005–007.
4. Add ranged artifact streaming with synchronized quota accounting, plus explicit re-run using normal Jenkins queue scheduling and share-scoped progress. Cover FR-008–009.
5. Add immediate/test and terminal delivery, provider adapters, per-user recents and durable retry state. Use the requested eight launch locales through normal Jenkins bundles. Cover FR-010–011 and FR-016.
6. Validate via [quickstart](quickstart.md). SC-001–003 are post-release outcome measurements. Use aggregate opt-in reporting, design partner measurements and support records at the LTS review. SC-004–005 are pre-release validation gates.

[Data model](data-model.md) · [Interface contracts](contracts/interfaces.md)
