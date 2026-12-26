# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Feature** `001-plugin-catalog` (detached checkout) · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Add an opt-in controller-wide catalog to Jenkins core. A developer files a request, two distinct Stewards sign off, and one durable action carries the reviewed candidate into a maintenance window. An administrator sets policy and timing. The controller resolves dependencies, checks each artifact, drains builds and reports the actual post-restart outcome.

## Technical Context

| Area | Design |
|---|---|
| Platform | Jenkins controller in the existing Maven reactor. Use Java with the repository CI matrix of JDK 21 and 25. |
| Server and UI | Jenkins extensions, Stapler, Jelly and localized Messages. Reuse Plugin Manager layout and existing sortable JavaScript. Provide keyboard move controls and live status announcements. Test focus, labels, contrast and screen-reader reading order against WCAG 2.1 AA. |
| Storage | Controller-local versioned XmlFile state, Jenkins Secret for site credentials, atomic saves and a controller-scoped lock. Persist decisions before acknowledging them. |
| Integration | PluginManager, UpdateCenter, UpdateSite, ProxyConfiguration, VersionNumber, CronTabList and Jenkins safe restart. Keep delegated actions behind a narrowly scoped catalog executor. |
| Validation | Java unit tests for policy and transitions, Jenkins test harness for permissions, restart and HTTP contracts, browser checks for accessibility. |
| Operating targets | One plugin per request, one executor per controller, 400 days of completed actions. Preview deadline 20 seconds and 5 MB total read budget. Benchmark 40 actions from trigger to availability in under 15 minutes, including build drain. |

## Constitution Check

**Before research:** The repository constitution contains unratified template fields and examples. It supplies no enforceable gates. The specification and existing controller permission and update mechanisms govern this design.

**After design:** Pass. The proposed changes fit the existing modules, confine delegation to catalog operations and preserve administrator control of legacy Plugin Manager operations and signature settings. No constitutional exception is required.

## Project Structure

| Repository location | Planned change |
|---|---|
| `core/src/main/java/jenkins/model/plugincatalog/` | New catalog state, command service, access checks, root action, Security configuration, preview and window coordinator. |
| `core/src/main/java/hudson/model/`, `core/src/main/java/hudson/PluginManager.java` | Integrate verified site data, artifact staging, checksums and backups at narrow internal seams. Preserve public install entry points. |
| `core/src/main/resources/jenkins/model/plugincatalog/` | Class-scoped Jelly views, configuration fragments, messages and help. Link from the existing Plugin Manager views and Manage Jenkins. |
| `src/main/js/` | Use existing sortable controls for Sites, with a keyboard-accessible equivalent. |
| `core/src/test/java/`, `test/src/test/java/`, `test/src/test/resources/` | Unit tests, controller lifecycle tests, signed fixture metadata and synthetic plugin versions. |
| `specs/001-plugin-catalog/` | [Research](research.md), [data model](data-model.md), [user and queue contract](contracts/catalog.md), [source contract](contracts/sources.md), [quickstart](quickstart.md). |

## Integration sequence

1. **Activation and delegation (FR-001–004, FR-024).** Add the Security toggle and Plugins/Install permission implied by Administer. Commit the first installed-plugin snapshot and seeded flag together. Disable pauses work and preserves state. Check authorization and feature status in command methods as well as the web layer.
2. **Sites and previews (FR-005–012, FR-026).** Compose private registrations with existing controller sites. Share one proxy-aware, destination-checked transport across metadata, preview and artifact fetches. Resolve identity, provenance and version choices as specified in the source contract. Persist bounded preview results against their request revisions.
3. **Decisions (FR-013–015).** Serialize edits and decisions by request. Retain the revision each reviewer saw. Revalidate the current reviewed candidate before closing. Commit the second approval, entry creation or reuse, and queue link in one write.
4. **Maintenance and recovery (FR-016–021).** A periodic worker evaluates controller-zone cron minutes and coalesces duplicate triggers. Persist a single window claim, snapshot due actions, refresh sites and include tracking policies. Resolve a dependency graph with minimum versions and core constraints before staging. Skip affected parents on conflicts, cycles or unavailable prerequisites. Recheck current policy, site trust, enabled state and advisories immediately before applying. Share matching dependency work across parents. An immediate rollback processes its selected action and necessary prerequisites. Suppress tracking upgrades of that plugin in the recovery window.
5. **Completion and visibility (FR-019, FR-021–023, FR-025).** Persist artifact intent and verified digest before replacing a plugin. Reconcile interrupted work against staged files, installed versions and active wrappers after restart. Report an indeterminate or failed action for operator review where evidence is insufficient. Build queue UI and API from the same sanitized projection. Record action-specific reasons and advisory links. Prune by completion time.
6. **Rollout and measurement (FR-027).** Derive monthly counts by filing time, approval and active-install latencies from linked events, and rollback rate as completed rollbacks divided by completed plugin changes. Report the denominator and failures separately. For SC-001 agree each partner’s business calendar, then compute median business time over installed requests and report pending counts. Collect aggregate administrator counts from partner access reviews before enabling and at follow-up. Coordinate delegation, Steward, Artifactory and Nexus guides for the March 2027 weekly and June 2027 LTS targets. Supply configuration semantics to the companion configuration-as-code plugin in that train.

## Complexity Tracking

No gate violations.
