# Implementation Plan — Job Bundles and Controller-to-Controller Promotion

**Feature branch reported by Spec Kit** — `001-job-bundle-promotion` (detached checkout)  
**Date** — 2026-12-09  
**Input** — [Feature specification](spec.md)

## Summary

Add permission-gated job and folder export, preview and promotion to Jenkins core. Uploaded bundles, linked pulls and source handoffs all produce a destination preview and use the same authorization, protected-folder review and transactional apply service. Updates retain existing job identity and storage. Committed changes produce redacted history and audit events.

## Technical Context

| Area | Design |
|---|---|
| Language and build | Jenkins 2.591 checkout, Java with JDK 21 or 25, Maven 3.9.6+ |
| Dependencies | Stapler, Jelly, XStream2 via Items, JCA, Jenkins CLI and optional Folder, Credentials and Instance Identity plugin capabilities |
| Storage | Existing item config.xml and controller-owned metadata, protected staging and recovery journal under JENKINS_HOME |
| Platform | Jenkins controller WAR and standalone Java CLI client |
| Tests | Core and CLI unit tests, JenkinsRule integration tests, restart tests and two-controller acceptance |
| Scale | One authorized 312-job nested tree, default 200 MiB bundle limit, bounded archive processing and per-item XML memory |
| Performance | Median established-link single-job promotion under two minutes, measured from opening the action to completion |
| Scope | Weekly permission-gated release with operator, format and Job Import migration documentation |

## Constitution Check

**Before design** — Pass. `.specify/memory/constitution.md` contains template placeholders and declares no ratified gates. Use the checkout's documented build and established module boundaries.

**After design** — Pass. The design uses the existing reactor, item model, authentication and UI and CLI conventions. Optional plugin integration gets coverage in the existing test module. Transaction coordination and durable recovery are required by FR-008.

## Project Structure

```text
specs/001-job-bundle-promotion/
  spec.md
  plan.md
  research.md
  data-model.md
  contracts/interfaces.md
  quickstart.md
core/src/main/java/jenkins/promotion/           proposed domain and web actions
core/src/main/resources/jenkins/promotion/     proposed Jelly views and messages
core/src/main/java/hudson/cli/                  server CLI commands
core/src/main/java/hudson/model/                existing item mutation integration
cli/src/main/java/hudson/cli/                   local inspection and shared format codec
core/src/test/java/                             headless component tests
cli/src/test/java/                              codec and offline invocation tests
test/src/test/java/                             JenkinsRule and restart coverage
docs/                                           operator, format and migration guides
```

Core already depends on the CLI module. Keep the shared format reader independent of controller classes. Use Stapler actions and Jelly views with localized messages and existing Jenkins components.

## Phase 0 — Research

[Research decisions](research.md) resolve the integration, format, storage, trust and transaction choices.

## Phase 1 — Design

1. **Format and export (FR-001–004).** Walk only visible items with ExtendedRead and prune inaccessible branches. Record folder XML as well as leaf XML. Introduce item-scoped secret export permission with explicit opt-in and source-grant enforcement in linked mode. Track omitted fields structurally, preserve matching destination values and report capability failures safely. Resolve discovered credential references in the prospective target item context, including inherited scope.
2. **Preview and apply (FR-005–008).** Stage and validate entire bundle before mutation, validate descriptor and naming rules, and build a parent-first plan with create, update and unchanged entries. Check permissions against every existing or projected container and item. Mask diff and warnings before presentation. Apply under a shared mutation boundary that covers overlapping promotion and ordinary edits, moves, deletes, creates and protection changes. Acquire locks consistently, recheck revisions and authorization, and prevent queue starts for affected items during the mutation. Coordinate supported plugin mutators through capability adapters and reject unsupported types before mutation. Reuse XML transformation, validation and in-place lifecycle logic with deferred listener effects. Journal each attempted mutation before it can change the live tree or disk. Restore live objects and config files and remove new registrations and directories in reverse order on failure. Recover incomplete operations before exposing affected items after restart. Commit before publishing notifications, history and metrics.
3. **Linked controllers (FR-009–012).** Manage named sources on destination folders and administrator-scoped grants on sources. Require explicit identity verification and acceptance. Enforce administrator network allowlists on discovery and across redirects, including resolved destinations. Authenticate each peer request and restrict traversal and export before exposing names or configurations. Reconfirm trust for linked apply and use the same target preview for a confirmed handoff.
4. **Protected review (FR-013–014).** Evaluate policy on the selected destination and all affected nested destinations, including existing protected ancestors. An apply intent opens a request if protected. A different reviewer must have Configure on all applicable protected folders. Re-fetch linked material under current trust before approval/apply, compare reviewed digests and return changed content to review. Recheck requester access and policy at commit and use durable state transitions for concurrency and expiry.
5. **Operations and rollout (FR-015–018).** Attach history to committed creates and updates. Filter history per field using current destination configuration and source visibility rights. Provide an audit listener with stable operation IDs, administrator-only metrics, safe diagnostics and retention cleanup. Ship the permission-gated UI, remote and CLI surfaces in the weekly WAR and document supported capabilities and Job Import migration.

The [data model](data-model.md) defines lifecycle and persistence. The [interfaces](contracts/interfaces.md) cover the file, user and peer boundaries. The [quickstart](quickstart.md) defines acceptance checks for correctness, 312-job capacity and timing, with follow-up measurement for release-lead completion and support tickets.
