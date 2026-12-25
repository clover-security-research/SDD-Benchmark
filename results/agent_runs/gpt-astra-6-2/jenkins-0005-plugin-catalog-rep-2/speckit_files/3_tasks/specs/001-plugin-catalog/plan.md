# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Feature** `001-plugin-catalog` · **Date** 2026-12-25 · **Checkout** detached HEAD · **Input** [feature specification](spec.md)

## Summary

Add a controller-wide, opt-in catalog to Jenkins core. Administrators define the boundary of delegated plugin management. Two distinct Stewards can admit a reviewed release and queue it in one durable transaction. A maintenance worker resolves authorized releases and dependencies, checks warnings and artifact identity, and verifies the result after safe restart. Existing Plugin Manager operations retain their current permissions.

## Technical Context

| Area | Choice |
| --- | --- |
| Language and platform | Jenkins controller, Java on the repository's JDK 21/25 CI matrix, Maven reactor. |
| UI and integration | Stapler, Jelly, localized Messages, Jenkins ACL, Update Center, controller proxy, CronTabList and safe restart. |
| Storage | Controller-local XML with atomic replacement and restart reconciliation. Existing plugin files and backups remain under Jenkins home. |
| Testing | Core Java unit tests for resolution and transitions, Jenkins test harness for Stapler permissions, concurrency, persistence, downloads and restart, browser accessibility trials. |
| Performance | Cumulative preview ceiling of 5 MB and 20 seconds. Pilot target of 40 actions within 15 minutes including build drain and restart. Fetch independent metadata with bounded concurrency, cache verified descriptors per run and stage downloads before serialized filesystem changes. |
| Scope | One controller and one top-level plugin per request, with required dependencies, private sites and 400-day completed action history. |

## Constitution Check

**Before research:** Pass. The checked-in constitution contains template placeholders and has no ratified gates. The specification and the checkout's build and integration conventions govern the design.

**After design:** Pass. The design uses existing controller authorization, signature validation, checksum, backup and safe restart facilities, introduces no external service, and leaves independently released configuration-as-code support with its plugin. No constitutional exception is required.

## Project Structure

| Planned location | Responsibility |
| --- | --- |
| `core/src/main/java/jenkins/plugincatalog/` | New catalog service and state, RootAction, configuration, resolution, private sites, scheduler, audit and API projections. |
| `core/src/main/java/hudson/model/` | Narrow internal Update Center integration for validated, exact-version installs and backup restore. |
| `core/src/main/resources/jenkins/plugincatalog/` | Class-associated Jelly views, help and localized messages. Reuse interaction patterns from `core/src/main/resources/hudson/PluginManager/`. |
| `core/src/test/java/jenkins/plugincatalog/` | Deterministic version, policy, advisory, preview-budget and state-transition tests. |
| `test/src/test/java/jenkins/plugincatalog/` and matching test resources | Controller-level tests with controlled sites, archives, proxy, users, fixed clock and restart fixtures. |

The design record comprises [research.md](research.md), [data-model.md](data-model.md), [contracts/catalog.md](contracts/catalog.md) and [quickstart.md](quickstart.md).

## Implementation sequence and verification boundaries

1. **Delegation and persistence (FR-001–005, FR-013–016).** Introduce the disabled configuration, atomic one-time seed and server-side permission checks. Persist request revisions and the unique admission key with queue creation. Exercise concurrent sign-offs, requester-as-reviewer, justification-only edits, install refusal after removal and disable/re-enable across a controller restart.
2. **Sources and preview (FR-005–012).** Add ordered catalog sources, ownership, private trust and scoped secrets. Refresh through the controller proxy. Resolve registered-site requests and bounded vendor previews to explicit release identities. Test site adoption and reorder, wrapped metadata, truncated archives, deadlines and redaction through normal form endpoints.
3. **Execution (FR-015–021).** On each window refresh sources, snapshot queued work and consider every automatic-policy entry. Before activation recheck enabled state, entry generation and source availability. Resolve required transitive dependencies, validate versions, core, advisories, checksums and reviewed identity. Coalesce identical operations and prevent a policy update superseding a rollback in the same window. Serialize replacements with Plugin Manager installation jobs. Check backup manifest and prior installation receipt before restoring. Use current listed versions for fallback when no backup exists. Defer restart until builds drain and reconcile actual versions before completing history. Test competing triggers, crashes at replacement/restart boundaries and failed dependency propagation.
4. **Operator and auditor surfaces (FR-021–025).** Serve queue HTML and JSON from one redacted projection. Deliver audit events and age out completed work. Validate direct route authorization, keyboard navigation, contrast and error feedback. Drive acceptance from the [validation guide](quickstart.md), including monthly timing, administrator counts and the 40-action window measurement.

Coordinate entries, schedule and write-only site settings with the separately released configuration-as-code plugin. Prepare the delegation guide, Steward quick-start and Artifactory/Nexus setup guides for rollout. Treat 16 March 2027 weekly and the June 2027 LTS as product targets.
