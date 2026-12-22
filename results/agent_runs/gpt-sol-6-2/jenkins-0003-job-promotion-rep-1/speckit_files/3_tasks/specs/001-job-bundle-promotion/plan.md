# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch** — `001-job-bundle-promotion` (Spec Kit feature identifier, detached at `013d202165`)  
**Date** — 2026-12-09  
**Input** — [Feature specification](spec.md)

## Summary

Implement bundle export and import, linked controller promotion, destination approval, and per-item history in Jenkins core. All import channels use one permission-aware preview and apply service. Apply modifies existing items in place, retains build state, and commits the bundle as one operation.

## Technical Context

| Area | Choice |
|---|---|
| Language/version | Java 21 baseline and CI validation on Java 21 and 25. Jelly and localized properties for UI. |
| Dependencies | Existing Stapler, XStream, Java ZIP and cryptography APIs, Jenkins item and permission APIs. Folder and credentials integrations use optional capabilities. |
| Storage | Jenkins home with scoped staging, protected keys, persisted link/request state, transaction journals and per-item history. |
| Testing | Maven, JUnit and Jenkins test harness. Use real Folder and Credentials fixtures in the test module. |
| Platform | Jenkins controller WAR and existing CLI transport on supported Jenkins platforms. |
| Performance | Stream disk-backed bundles with bounded buffers and parsed metadata limits. Exercise a representative 312-job folder and measure linked single-job completion against the two-minute median. |
| Constraints | 200 MB default bundle limit, 24-hour staging, seven-day request deadline, permissions at all entry points, and atomic apply. |

## Constitution Check

The constitution file is an unfilled template. The pre-research gate found no adopted principles or governance requirements. The post-design gate confirmed core/module boundaries, permission enforcement, compatibility with existing item operations and explicit integration validation. No constitution exceptions are needed.

## Project Structure

```text
specs/001-job-bundle-promotion/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/promotion.md

core/src/main/java/jenkins/promotion/           # Proposed bundle, approval, link and transaction services
core/src/main/java/hudson/model/                # Shared item lifecycle integration
core/src/main/java/hudson/cli/                  # CLICommand extensions
core/src/main/resources/jenkins/promotion/      # Jelly and localized resources
test/src/test/java/jenkins/promotion/           # Harness and paired-controller tests
docs/                                          # Promotion, bundle format and Job Import migration guidance
```

Keep implementation in the existing core and test modules. The optional Folder and Credentials plugins remain behind integration boundaries. Use descriptor-aware dependency checks and Jenkins' label node lookup.

## Phase 0 — Research

[Research decisions](research.md) resolve archive design, plugin boundaries, identity, rollback, staging and telemetry using the checked-out implementation as the reference.

## Phase 1 — Design

1. **Export and staging (FR-001–005, FR-016).** Traverse with explicit authorization. Use the ExtendedRead redaction precedent and typed adapters for supported embedded secrets. Fail export when permissions prevent faithful inclusion. Keep opaque staged references actor- and destination-bound, and ingest archives with bounded compressed and expanded reads and strict manifest validation.
2. **Preview (FR-004–006).** Resolve item group, type, permissions and target baseline. Report plugin versions, destination-scoped credential IDs and labels with no matching nodes. Generate masked diffs separately from target-private effective-content comparisons. Keep preview free of writes to live item configuration.
3. **Apply (FR-005, FR-007–008, FR-015).** Share validation and loading logic with AbstractItem.updateByXml and ItemGroupMixIn XML creation. Fence destination mutation against overlapping promotion and ordinary create, configuration, move, delete and reload operations. Preflight the batch and journal existing configurations and planned creations before writing. Load parents before descendants, preserve existing item identity and build state, and restore existing items and remove creations in reverse dependency order on failure. Defer publication and listeners until the commit boundary. Reconcile interrupted journals on restart before accepting conflicting writes. Commit history and audit intent with the attempt and key them by attempt and item for retry safety.
4. **Linked controllers and handoff (FR-009–012).** Maintain folder-owned source links and source administrator grants. Verify pinned identities, freshness and scope before data access. Route linked selections and handoffs through the same staging and preview logic. Require a deliberate authenticated target Apply after opening a handoff.
5. **Approval and retention (FR-013–016).** Resolve the nearest protected ancestor for the destination and affected items. For a mixed batch spanning protected folders, require a distinct approver eligible on every governing folder before committing the bundle. Use generation checks and serialized claims for refresh, approval, expiry and apply. Recheck requester's permissions and protection under the mutation fence. Bind upload approval to submitted bytes and linked approval to freshly re-pulled effective content. Add periodic expiry and protected-content cleanup.
6. **Interfaces and operations (FR-017–018).** Wire permission-gated UI actions, Stapler endpoints and CLI commands to shared services. Record committed item history, request and transfer counters, preview-to-apply timing and sanitized diagnostics. Publish audit integration and document bundle format, inspection and migration.

See the [data model](data-model.md), [interface contract](contracts/promotion.md) and [validation guide](quickstart.md).
