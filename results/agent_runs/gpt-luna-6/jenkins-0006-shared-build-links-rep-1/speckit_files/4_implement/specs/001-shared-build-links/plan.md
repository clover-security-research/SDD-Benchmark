# Implementation Plan: Shared Build Links

**Branch**: 001-shared-build-links | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from specs/001-shared-build-links/spec.md

## Summary

Add a core capability that grants anonymous, bearer-link access to one Jenkins build and an explicitly selected set of read and rerun capabilities. Implement policy, management, and persistence in Jenkins core; use Stapler actions and Jelly for web flows, a CLI command for command-line creation, and one service layer for authorization and link operations. Resolve public requests through an opaque random secret whose digest is stored in a controller-side link registry. Check revocation, expiry, and live controller/job/folder policy on every request. The share URL can use the configured resource-domain host by wrapping the public route in the existing ResourceDomainRootAction capability URL; the wrapper naturally redirects to the Jenkins root after its short resource-token lifetime while the underlying share token remains valid.

## Technical Context

**Language/Version**: Java, using the Jenkins core Maven compiler and compatibility configuration; Jelly and JavaScript for existing core web views.

**Primary Dependencies**: Jenkins core APIs already in this checkout: Stapler, XStream-backed persistence, Jenkins permissions and item model, CLICommand, Run/ArtifactManager, Timer, and extension points. Optional email delivery integrates through the configured mail service when present; no new runtime dependency is planned.

**Storage**: GlobalConfiguration for controller policy; a separately persisted controller-level link registry for hashed link secrets, scope, expiry, revocation, delivery state, and download accounting. Job/folder sharing switches remain attached to their existing persisted item configuration.

**Testing**: Core Maven/JUnit 5 test suites and the repository's frontend validation tooling for changed UI resources. The feature should add focused unit and JenkinsRule integration coverage; this plan does not execute tests.

**Target Platform**: Jenkins controller, with APIs compatible with the repository's supported Java runtime and Jenkins core baseline. New-install defaults follow the feature policy for release 2.545 and later.

**Project Type**: Jenkins core web application and server.

**Performance Goals**: Resolve and authorize an ordinary shared-page request with one indexed token lookup plus current scope and build checks; avoid scanning jobs or links per request. Artifact transfer throughput should remain delegated to the configured ArtifactManager.

**Constraints**: Public access is capability-based and limited to the selected build/sections; secrets are high-entropy and persisted only as digests. Revoke and policy changes take effect on the next request. All mutations require POST and Jenkins permission checks. Download accounting must be atomic and range-resume aware. Do not expose unrestricted Run JSON or ordinary job/build routes.

**Scale/Scope**: Core modules only: shared service, policy/store, Stapler/Jelly actions and resources, one CLI command, lifecycle listeners, translations, and focused tests. Integrations cover email when configured, incoming webhook destinations for the four specified chat systems, and the eight localization languages named in the specification.

## Constitution Check

The file .specify/memory/constitution.md is still the Spec Kit placeholder template: its principles and governance fields contain unfilled bracketed text. There are no ratified project-specific gates to evaluate. The design follows the repository's established core conventions: Jenkins extensions and permissions, GlobalConfiguration, Stapler/Jelly, CLICommand, XStream persistence, and core tests. Re-evaluate against an approved constitution if one is added before implementation.

## Project Structure

### Documentation (this feature)

    specs/001-shared-build-links/
    ├── plan.md
    ├── research.md
    ├── data-model.md
    ├── quickstart.md
    └── contracts/
        ├── public-http.md
        ├── management-http.md
        └── cli.md

### Source Code (repository root)

    core/src/main/java/jenkins/model/sharedbuildlinks/
    ├── SharedBuildLinksConfiguration.java
    ├── SharedBuildLinkStore.java
    ├── SharedBuildLinkService.java
    ├── SharedBuildLink.java
    ├── SharedBuildView.java
    ├── SharedBuildLinksRootAction.java
    ├── Run and job action factories
    ├── lifecycle and delivery listeners
    └── destination adapters

    core/src/main/resources/jenkins/model/sharedbuildlinks/
    ├── Jelly views and forms
    ├── help text
    └── Messages.properties and translations

    core/src/main/java/jenkins/cli/
    └── ShareBuildLinkCommand.java

    core/src/test/java/jenkins/model/sharedbuildlinks/
    ├── unit tests
    └── JenkinsRule integration tests

    core/src/test/java/jenkins/cli/
    └── ShareBuildLinkCommandTest.java

**Structure Decision**: Implement the feature in Jenkins core, primarily under a focused jenkins.model.sharedbuildlinks package, because the requirements add native controller policy, permissions, build-page surfaces, an anonymous public route, and CLI support. Reuse existing Jenkins models and extension points rather than introducing a plugin or separate frontend. Keep the CLI adapter thin and route all creation and management through SharedBuildLinkService.

## Phase 0: Research

See research.md for the resolved design choices and alternatives. The main decisions are a token-digest registry, unprotected but capability-guarded public route, live scope-policy checks, existing Run data APIs, ArtifactManager delegation, Jenkins lifecycle listeners, and a resource-domain URL wrapper.

## Phase 1: Design

See data-model.md for entities and invariants, contracts/ for public and authenticated HTTP and CLI boundaries, and quickstart.md for end-to-end validation scenarios.

## Constitution Check (post-design)

No ratified constitution requirements are present to re-check. The design remains aligned with current Jenkins core extension, permission, persistence, UI, and test structure. No constitution violation is identified.

## Complexity Tracking

No constitution violations identified; no exception is required.
