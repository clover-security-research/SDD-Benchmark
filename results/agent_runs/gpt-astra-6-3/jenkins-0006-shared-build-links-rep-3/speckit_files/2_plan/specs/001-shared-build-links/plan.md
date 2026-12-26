# Implementation Plan: Shared Build Links

**Branch** `001-shared-build-links` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [Shared Build Links](spec.md)

## Summary

Give each link an independent, revocable grant for one run. Separate authenticated management from anonymous evidence rendering. Route every holder operation through the same current policy and identity checks before reading data or committing side effects.

## Technical Context

- **Language/Version** Java 21 baseline, CI on JDK 21 and 25, Jelly, JavaScript, SCSS and localized properties.
- **Primary dependencies** Jenkins core, Stapler, ACL, XStream/XmlFile, VirtualFile, Jenkins Queue and Java HTTP client. Optional plugin capabilities are isolated in [research](research.md).
- **Storage** Controller JENKINS_HOME, run metadata and user properties. Single writable controller.
- **Testing** Maven, JUnit, JenkinsRule, RestartableJenkinsRule, HtmlUnit and Vitest. Use controllable clocks and local fake delivery transports.
- **Platform and type** Jenkins controller WAR, browser, REST and Jenkins CLI.
- **Performance and scale** Verify 40 teams polling every 30 seconds for ten minutes, five-second console updates and 1–3 GB ranges with bounded buffers. Use indexed lookups, per-link synchronization and no shared rendered response cache.
- **Constraints** No anonymous job grants, session dependency, new runtime plugin requirement or recipient identity tracking. Keep credentials out of telemetry, exceptions and request logs under Jenkins control.

## Constitution Check

**Before research — pass.** The constitution is an unratified template with no enforceable gates. Apply the specification and repository build conventions. No unresolved design questions remain after Phase 0.

**After design — pass.** The design stays inside existing modules, covers FR-001 through FR-024 and defines validation for SC-001 through SC-005. No constitution exceptions.

## Project Structure

### Documentation (this feature)

`specs/001-shared-build-links/` contains [spec.md](spec.md), this plan, [research.md](research.md), [data-model.md](data-model.md), [contracts/interfaces.md](contracts/interfaces.md) and [quickstart.md](quickstart.md).

### Source code (repository root)

Proposed locations follow core package and class-relative resource conventions.

```text
core/src/main/java/
  jenkins/model/sharing/       policy, store, projections, graph, delivery, actions and audit SPI
  jenkins/security/            ResourceDomainFilter
  hudson/model/                Run permission and retention hook, UsageStatistics
  hudson/cli/                  ShareBuildCommand
core/src/main/resources/jenkins/model/sharing/  Jelly and Messages bundles
src/main/js/                   dialog, copy, polling and retry controls
src/main/scss/                 scoped holder styles
core/src/test/java/jenkins/model/sharing/       model and concurrency tests
test/src/test/java/jenkins/model/sharing/       controller and plugin integration
```

## Phase 0 findings

[Research](research.md) records alternatives and integration decisions. Keep the feature in core so routing, run retention and authorization share the controller lifecycle.

## Phase 1 design

1. **Governance and identity (FR-001, 018–022).** Persist first-install eligibility once through install state initialization. Enable for clean installs starting with weekly 2.545, default existing or uncertain installations and 2.543 previews off. Expose GlobalSecurityConfiguration for read implication and ManagementLink for policy and inventory. Use JobProperty for jobs and a controller registry keyed by folder full name for ItemGroup items with a Configure-checked action. Migrate subtree keys on moves, clear on deletion and block access during unresolved moves. Check ancestors on every operation. Apply deadline changes synchronously with policy updates and explicit Run.keepLog(boolean) transitions.
2. **Creation and evidence (FR-002–008, 021).** Attach transient Run and Job actions, reuse one command service across all clients and render dedicated Jelly views from immutable projections. Supply local scoped styles and scripts under share routes. Translate holder strings into en, fr, de, es, pt_BR, ja, zh_CN and it with English fallback. Recheck each direct route including polling and JSON. Never expose Stapler traversal into backing objects.
3. **Connected evidence and transfers (FR-009–012).** Traverse indexed edges from the original with a visited UUID set and prune inaccessible branches before expansion. Resolve nested names only against reachable results. Use the [transfer state machine](data-model.md) for all range and full responses.
4. **Retries (FR-013–014).** Bind a single-use confirmation to original run and link. Under the policy guard revalidate current definitions and buildability, schedule once and track the queue ID through Run.getQueueId. Expose only progress and result to that page. Stop polling on navigation.
5. **Delivery and accountability (FR-015–017, 023–024).** Persist destination work with the grant, wake on terminal results and reconcile on startup. Emit sanitized post-commit events via ExtensionPoint listeners, isolate listener failures, and aggregate weekly counters independently of link deletion. Use the [interface contract](contracts/interfaces.md) and [validation guide](quickstart.md) as acceptance boundaries.

## Complexity Tracking

No gate violations.
