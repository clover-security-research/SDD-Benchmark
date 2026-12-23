# Implementation Plan: Job Bundles and Promotion

**Branch**: `001-job-promotion` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-job-promotion/spec.md`

## Summary

Add native Jenkins core support for previewing and applying item configuration transfers, either from a trusted linked controller or an encrypted portable bundle. Implement the domain services and persistent records in `core`, expose authenticated Stapler JSON endpoints and Jelly views for interactive and automation use, and reuse Jenkins item authorization and item lifecycle APIs. Stage and validate complete imports before changing destination items; update existing items in place so their histories, build numbers, and workspaces remain intact. Record requests and per-item promotion history, and publish audit events after successful commits.

## Technical Context

**Language/Version**: Java; use the Java level and compiler settings inherited from this Jenkins checkout's parent POM.

**Primary Dependencies**: Jenkins core item, security, persistence, Stapler, Jelly, and CLI APIs; existing XStream/XML configuration support; JDK cryptography APIs. Avoid a new runtime dependency unless repository review establishes it is necessary.

**Storage**: Jenkins item `config.xml` and item directories for item data; controller-level records beneath `$JENKINS_HOME` for source links, promotion requests/history, staging metadata, and transaction journal/backups. Keep staging and recovery data outside item build/workspace directories.

**Testing**: Maven reactor. Unit coverage in `core/src/test/java`; controller and HTTP integration coverage in `test/src/test/java` using `JenkinsRule` and `JenkinsRule.WebClient`. Browser behavior follows the existing Yarn/Vitest toolchain where interactive views require it. Validation commands are documented in [quickstart.md](quickstart.md); no tests are run during this planning step.

**Target Platform**: Jenkins controllers running supported Java versions; compatible with existing Jenkins item types and plugin-provided folder implementations that implement `ItemGroup`/`ModifiableItemGroup` contracts.

**Project Type**: Maven multi-module server application with a browser UI.

**Performance Goals**: Meet the spec's under-two-minute single-job promotion target when no approval is needed. Bound uploaded and expanded bundle data by the configured 200 MB default, and keep archive parsing, remote reads, and staging within configured size and time limits.

**Constraints**: Preserve destination build records, next build number, and workspace on updates. Validate authorization for each source item and destination path. Never expose secret values in preview/history or copy separately stored credentials. Treat imports as all-or-nothing, including failures while loading item configuration. Bound archive expansion and path traversal. Authenticate and freshness-check linked-controller requests; validate every redirect and final controller identity. Retain staged data for the configured period (24 hours by default) and expire requests after seven days by default.

**Scale/Scope**: One-way promotion of selected jobs and nested folders per operation; portable archive maximum 200 MB by default; configurable staging/request retention. No continuous synchronization, build/artifact/workspace migration, agent/global configuration migration, or credential-store migration.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the unfilled Spec Kit placeholder headings and example comments. It defines no project principles, constraints, or quality gates to evaluate, so there are no actionable constitution violations to record and no formal gate can be inferred. The design follows observed repository conventions and makes security, authorization, rollback, and audit behavior explicit below. The constitution should be populated separately if governance gates are expected for later implementation review.

## Project Structure

### Documentation (this feature)

```text
specs/001-job-promotion/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── promotion-api.md
└── tasks.md                 # Created by the separate Spec Kit tasks step
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/promotion/       # Promotion domain services, models, codecs, and persistence
core/src/main/resources/jenkins/promotion/  # Jelly views, help, and localized messages
core/src/test/java/jenkins/promotion/       # Unit tests for codecs, policy, and transaction logic
test/src/test/java/jenkins/promotion/       # JenkinsRule integration tests for endpoints and item lifecycle
```

**Structure Decision**: Keep the feature in the existing Jenkins core module because it must operate on core `Item`/`ItemGroup` types, Jenkins `Secret`, controller identity/security, and item lifecycle hooks. Put public-facing endpoints/actions and domain logic in a cohesive `jenkins.promotion` package, with Jelly resources under the corresponding `core/src/main/resources` path. Use the existing shared integration test module for multi-controller and web/API scenarios. Do not add a new Maven module or frontend application for this feature.

## Design Decisions

1. **Model transfers as staged promotion operations.** A preview references an immutable staged manifest, source versions, destination comparison, and warnings. Apply accepts only that preview revision; a changed source/request requires refresh and a new review. Use the same service layer for browser and automation calls.
2. **Use a portable archive with separated protected secret material.** Store a versioned JSON manifest and per-item Jenkins XML configuration in a ZIP-compatible archive. Replace portable `Secret` values with manifest references and encrypt their values using a passphrase-derived authenticated encryption envelope (AES-GCM with PBKDF2-HMAC-SHA-256 key derivation and random salt/nonce). Require the passphrase for file bundles. Never transfer source-controller ciphertext as destination ciphertext. For linked pulls, use the authenticated trusted connection over HTTPS and let the destination re-protect imported values with its own Jenkins secret key.
3. **Update existing items in place.** Use Jenkins item APIs and the existing configuration update lifecycle (including `AbstractItem.updateByXml` semantics) so build records, next-build-number files, and workspace paths are retained. Never delete/recreate a matching item or overwrite its item directory wholesale. New items use the destination `ModifiableItemGroup` creation lifecycle.
4. **Coordinate multi-item apply and recovery.** Validate and stage every item before publication. Add a promotion transaction coordinator that journals intended changes and snapshots affected configuration state, applies under a serialized destination transaction, defers externally visible promotion/audit notifications until commit, and restores prior state/removes newly created items on any failure. Recover or roll back incomplete journal entries at controller startup. Resolve how Jenkins item/listener lifecycle notifications participate in this coordinator before implementation; existing single-item update APIs alone do not provide multi-item atomicity.
5. **Use Jenkins permissions and authenticated Stapler endpoints.** The destination user's identity remains authoritative. Check `Item.CREATE` on creation parents and `Item.CONFIGURE` on updates/approval, plus source inspection permissions on every exported item. Linked trust authorizes controller-to-controller retrieval only and does not bypass the destination user's authorization. Expose JSON endpoints with POST-only mutations and Jenkins' standard authentication/CSRF behavior; interactive Jelly views call the same services.
6. **Treat source identity and remote URLs as security boundaries.** Persist an accepted source identity and administrator acceptance in each folder-scoped link. Sign canonical pull requests containing destination identity, nonce/timestamp, link, and requested paths; enforce freshness and replay protection before returning item data. Use Jenkins proxy-aware HTTP client conventions, bound redirects/timeouts/response sizes, and validate redirect targets and the final identity page to avoid proxy/sign-in confusion and unsafe URL fetches.
7. **Keep preview and history secret-safe.** Build redacted configuration diffs through a purpose-built secret-aware representation. Never put secret values or portable ciphertext into preview/history/audit payloads. Exclude separately stored credentials and report unresolved credential IDs. Persist per-item history and emit audit events only after the corresponding promotion transaction commits.
8. **Make format and limits versioned and bounded.** Validate archive format/version, manifest paths and types, entry count, compressed and expanded sizes, and checksums before parsing/loading item XML. Default maximum accepted bundle size to 200 MB; use the same configured ceiling for aggregate expanded content to prevent expansion abuse. Retain staging for 24 hours by default and expire requests after seven days by default; expose these settings through Jenkins global configuration.

## Constitution Check (Post-Design)

The constitution remains an unfilled placeholder, so there are still no defined gates to re-evaluate. The design introduces no separate project/module and follows existing core/UI/test locations. The principal implementation risks are multi-item rollback across Jenkins item lifecycle callbacks, generic secret extraction from plugin-owned configurations, and safe cross-controller URL/signature handling; these are surfaced as explicit design constraints and validation scenarios in the Phase 1 artifacts.

## Complexity Tracking

No constitution violations identified. The transaction journal/rollback mechanism is required by FR-005; controller identity signatures and encrypted portable secret envelopes are required by FR-002, FR-007, and FR-008. Simpler per-item import or source-ciphertext copying would violate atomicity or portability/security requirements.
