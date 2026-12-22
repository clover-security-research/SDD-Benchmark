# Implementation Plan for Shared Build Links

**Feature branch** `001-shared-build-links` (Spec Kit identifier, detached checkout at `013d202165`)  
**Date** 2026-12-09  
**Input** [Feature specification](spec.md)

## Summary

Create independently revocable bearer links for individual Jenkins builds. Route holder traffic through a dedicated view and service that project only authorized content on each request. Use one creation service for the build dialog, REST, CLI and Pipeline integration. Persist link state, reservations and delivery work on the controller. Add owner and administrator controls through existing Jenkins configuration and action views.

## Technical Context

| Area | Choice |
| --- | --- |
| Language and build | Java on the checkout’s JDK 21/25 build matrix, Maven 3.9.6+, Jelly, resource bundles, JavaScript and SCSS in the existing frontend build |
| Dependencies | Stapler and Jenkins extension points in core. Optional adapters for plugin-provided capabilities |
| Storage | Versioned controller-local XML records with atomic writes, existing Jenkins global, item and user configuration for policy and preferences |
| Testing | Core unit tests, Jenkins test harness for HTTP, ACL, restart and controller behavior, plus WAR browser validation |
| Runtime | Jenkins controller on supported platforms, root or configured resource origin, including a Jenkins context path |
| Performance | Validate 40 independently scoped links polling every 30 seconds and measure p99 additional serving memory below 64 MB. Stream logs and artifacts and bound buffers, polling and graph traversal work |
| Constraints | Revalidate link, policy and scope on every holder request. Signed-out access requires no anonymous Job/Read. Keep bearer URLs out of telemetry and audit logs. Use eight specified holder locales |
| Scope | FR-001–017 and six user stories. SC-001–003 require post-rollout observation. SC-004–006 are pre-release validation targets |

## Constitution Check

**Before research** — The constitution is an unfilled template and supplies no ratified gates. Use the feature requirements and repository contributor conventions as the design baseline.

**After design** — The design stays in existing Jenkins modules, with plugin adapters across the core dependency boundary. The contracts specify per-request authorization, cache behavior and durable state. The quickstart covers HTTP isolation, lifecycle, concurrency, plugin integration and acceptance measures. There are no constitution exceptions to track.

## Project Structure

```text
specs/001-shared-build-links/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── creation-and-management.md
    └── holder.md

core/src/main/java/jenkins/share/            # Proposed service, policy, store and holder routing
core/src/main/java/hudson/model/Run.java     # Run permission and build action integration
core/src/main/resources/jenkins/share/      # Jelly views and localized messages
core/src/main/resources/hudson/model/Run/   # Build actions and menu integration
src/main/js/                               # Dialog, console polling and queue status
src/main/scss/                             # Scoped Jenkins styling
core/src/test/java/jenkins/share/            # Policy, state and accounting unit tests
test/src/test/java/jenkins/share/            # Controller, HTTP, restart and integration tests
```

Use the existing build action, item configuration and Manage Jenkins entry points. Keep plugin-specific implementations behind narrow optional interfaces. See [research decisions](research.md) for the integration choices.

## Implementation approach

1. Introduce controller and inherited policy, Run/Share checks, durable link records and lifecycle listeners. Coordinate item moves, deletions, link mutation and expiry so request-time decisions and inventories reflect committed state. Separate the bearer credential from an audit-safe record key.
2. Add the build dialog, REST, CLI and Pipeline entry points over common create, extend, share-again and revoke operations. Add build, job and controller inventories with the respective permissions and per-record mutation checks.
3. Serve a dedicated holder page and explicitly allowlisted endpoints using a common request gate. Add Summary and JSON, console streaming and polling, optional test projections and scoped relationship resolution. Keep holder models separate from Stapler-bound Jenkins model objects.
4. Add capped artifact streaming with durable transfer reservations and completed-range accounting. Add per-job rerun policy, validated parameter reconstruction, queue attribution and link-scoped queue/build status.
5. Add delivery adapters, deferred and retry work, private recent destinations, safe delivery diagnostics, audit events and opted-in aggregates. Exercise restart and failure recovery for each side effect.
6. Verify the [quickstart scenarios](quickstart.md), accessibility and locale completeness, rollout defaults and the planned weekly/LTS gates documented in the spec.
