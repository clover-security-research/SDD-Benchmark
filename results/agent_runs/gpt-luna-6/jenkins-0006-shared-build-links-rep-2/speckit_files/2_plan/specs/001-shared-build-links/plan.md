# Implementation Plan: Shared Build Links

**Branch**: `001-shared-build-links` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-shared-build-links/spec.md`

## Summary

Implement Shared Build Links as Jenkins core functionality: a durable controller-wide link registry issues opaque bearer capabilities for individual builds, while a narrowly scoped anonymous route serves only the granted summary and selected sections. Authenticated build actions, job/folder settings, and controller management use Jenkins permissions and configuration conventions. A shared service is used by the UI, JSON REST interface, and CLI so they enforce the same validation and permission rules. Link policy is checked on every holder request; artifact downloads use resumable sessions and atomic allowance reservations. Run lifecycle listeners handle build completion, deletion, reruns, and deferred delivery.

## Technical Context

**Language/Version**: Java for Jenkins core; use the source/release level and supported runtime inherited from the repository Maven parent. The checked-in release workflow configures JDK 25. UI behavior uses the repository's JavaScript toolchain (Node 24, Yarn, Vitest).

**Primary Dependencies**: Jenkins core extension APIs, Stapler, Jelly, Jenkins `GlobalConfiguration`, `CLICommand`, and existing `ArtifactManager`/`VirtualFile`/console/test-result APIs. Email remains an optional Mailer plugin capability. Chat delivery uses Jenkins' configured HTTP/proxy facilities and service-specific webhook adapters; do not require chat plugins.

**Storage**: Durable XML-backed registry beneath `JENKINS_HOME` using Jenkins `Saveable`/`XmlFile` conventions. Persist only token hashes, link metadata, download-session state and delivery state. Controller policy follows `GlobalConfiguration`; job/folder disablement follows item configuration and folder inheritance conventions.

**Testing**: Java integration coverage with `JenkinsRule` for permission, lifecycle, and HTTP behavior; unit coverage for token/policy/quota transitions; browser JavaScript coverage with Vitest where interactive UI behavior requires it. No tests were run as part of this planning step.

**Target Platform**: Jenkins controller core and its bundled web application; supported installations include upgraded and new controllers, external artifact managers, and optional plugins.

**Project Type**: Maven multi-module Java application (`core`, `war`, CLI module) with core Jelly/JavaScript UI.

**Performance Goals**: Link lookup and policy validation should be bounded by an indexed token-hash lookup and a small number of job/folder policy reads; do not scan the registry on holder requests. Holder-page rendering must not synchronously traverse an unbounded related-build graph or block on remote artifact contents.

**Constraints**: Every anonymous request must validate link, expiry, revocation, controller policy and inherited job/folder policy before accessing a build. Unknown and unavailable links return a uniform response. Never expose normal Jenkins navigation or arbitrary Stapler paths through a grant. Coordinate downloads and state mutations atomically. Deferred delivery state and retries must survive controller restarts. Preserve Jenkins' permission, localization, CSRF, and external `ArtifactManager` conventions.

**Scale/Scope**: One controller registry may contain links across all jobs/builds. Each link grants one build, up to five optional sections, optional artifact downloads, and the delivery/rerun capabilities explicitly selected by its creator. Initial UI localization uses English, Brazilian Portuguese, French, German, Italian, Japanese, Russian, and Traditional Chinese.

## Constitution Check

The repository's `.specify/memory/constitution.md` contains only the uncustomized Spec Kit template placeholders; it defines no enforceable project principles, constraints, or gates. Initial gate: **PASS** because no project-specific constitution rules can be evaluated or violated. The plan follows existing Jenkins core conventions visible in `core/`, `war/`, and `src/`.

Post-design gate: **PASS** for the same reason. The proposed registry, narrow unprotected capability route, Jenkins permission checks, global/item configuration, lifecycle listeners, and optional service integrations fit the existing core architecture. No constitution violation is identified.

## Project Structure

### Documentation (this feature)

```text
specs/001-shared-build-links/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── shared-build-links-rest.md
│   └── shared-build-links-cli.md
└── tasks.md                 # Phase 2; not created by this command
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/sharing/                 # Registry, policy, link, download, and delivery services
core/src/main/java/jenkins/sharing/actions/         # Run action and holder/manage route actions
core/src/main/java/jenkins/sharing/cli/             # CLICommand implementations
core/src/main/java/jenkins/sharing/listeners/       # Run/item lifecycle and deferred delivery listeners
core/src/main/resources/jenkins/sharing/            # Jelly views, help, and localized message bundles
core/src/test/java/jenkins/sharing/                 # Unit and JenkinsRule integration coverage
src/main/js/                                         # Share-dialog and holder-page behavior, if needed
src/test/js/                                         # Vitest coverage for browser behavior
```

**Structure Decision**: Implement in Jenkins `core`, with package ownership grouped by sharing domain. Build-page actions attach through `TransientActionFactory<Run>`; shared content and management routes are Stapler/Jelly actions with explicit authorization. Static UI assets use the existing frontend source tree only where interaction needs JavaScript. The WAR remains the delivery artifact and does not own feature state or policy.

## Implementation Design

1. Add a dedicated item-scoped Run/Share permission whose default inheritance is `Item.READ`, while allowing administrators to restrict it through the standard permission strategy. Check it for UI, REST, and CLI creation and management operations.
2. Add a persistent indexed registry and one service API for create, extend, revoke, query, and holder authorization. Generate 256-bit random capability secrets; return the secret once at creation and store only a cryptographic hash. Persist the referenced job/build identity and update it on item rename/move; remove records on build/job deletion.
3. Add controller `GlobalConfiguration` and item/folder sharing settings. Record a one-time install-kind marker so upgraded installations default off and new installations default on, then persist the result. Recheck effective controller and inherited item policy on every holder request; policy disablement suspends access and re-enablement restores otherwise valid links. When `Run.keepLog(false)` unmarks a forever-kept build, assign its previously non-expiring links the current maximum lifetime from that timestamp.
4. Add a narrow `UnprotectedRootAction` holder dispatcher. It exposes only the explicit summary, console, tests, artifact, related-build, rerun, and JSON operations permitted by the stored grant. Use existing `Run`, console annotation, test action, `ArtifactManager`/`VirtualFile`, relationship, and queue APIs. Related builds are resolved at request time and omit missing builds. The configured resource-root origin is selected when enabled, with a route integration that remains confined to the holder dispatcher; otherwise use the configured controller root URL.
5. Add resumable artifact download sessions. Reserve quota atomically before streaming, tie resumed `Range` requests to a secure session cookie, count the allowance once when the file response completes, release abandoned reservations after 24 hours, and reject new reservations when completed plus active reservations reach the limit. Preserve the original filename and use the artifact-manager abstraction.
6. Add authenticated build/sidebar/overflow actions, per-build live-link listing, job/folder settings, and administrator management. Add JSON REST and CLI interfaces that call the same service and validation path. Use POST and Jenkins CSRF protections for mutations.
7. Add rerun scheduling from the original job using supported parameter definitions, preserving other parameters, and attach a cause identifying the link label and creator. Display the queued build and progress on its originating holder page.
8. Add delivery adapters for configured email and the named incoming-webhook providers. Offer email only when Mailer is installed and configured. Validate webhook destinations and use Jenkins proxy/network configuration. Persist deferred deliveries and retry timestamps/status across restart; trigger at build completion or abort and schedule attempts at 1, 5, and 15 minutes.
9. Add audit events and usage counters, route-sensitive security headers, no-store behavior, no-referrer behavior, and localized holder messages in English, Brazilian Portuguese, French, German, Italian, Japanese, Russian, and Traditional Chinese.

## Complexity Tracking

No constitution violations require justification. The registry, item/job configuration, holder dispatcher, and download-session records are necessary to meet the specification's cross-build management, reversible policy, and concurrent/resumable quota requirements.
