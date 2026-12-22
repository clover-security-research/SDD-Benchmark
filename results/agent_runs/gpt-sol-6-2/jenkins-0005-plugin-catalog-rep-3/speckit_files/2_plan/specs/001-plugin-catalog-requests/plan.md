# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch** — `001-plugin-catalog-requests` (Spec Kit selector, checkout detached at `013d202165`)  
**Date** — 2026-12-09  
**Spec** — [Feature specification](spec.md)

## Summary

Add an opt-in controller-wide catalog with delegated plugin stewardship, version-aware approval, private signed repositories and scheduled installation. Integrate with Jenkins core while maintaining the existing Plugin Manager entry points and authorization.

## Technical Context

- **Language and build** — Java at the checkout's Maven compiler baseline, localized Stapler/Jelly and existing JavaScript assets.
- **Primary dependencies** — Jenkins ACLs, Stapler, UpdateSite and UpdateCenter, PluginManager, ProxyConfiguration, Jenkins safe restart, XmlFile, Secret and CronTabList. No new runtime dependency planned.
- **Storage** — Controller-local XML state and protected staging and backups under JENKINS_HOME, plus the specified audit log.
- **Testing** — Maven reactor, JUnit and Jenkins Test Harness under `test/`, plus packaged WAR and accessibility validation.
- **Target** — Jenkins controller deployments supported by the checkout. Release coordination targets March 2027 weekly and June 2027 LTS per the specification.
- **Performance** — Preview permits at most 5 MB and 20 seconds. Validate a 40-action window under 15 minutes when build draining permits. Keep completed actions for 400 days and retain the provenance needed to explain them.
- **Scope** — One catalog and scheduler per controller, one plugin per request, reusable dependency resolution and one active application run.

## Constitution Check

**Before research** — The constitution is an unfilled template and establishes no binding gates. Use the feature specification and repository conventions as design constraints.

**After design** — The design preserves the existing administrator paths, uses established controller infrastructure, and includes acceptance scenarios for permissions, persistence, safety checks and accessibility. No constitution exception is required.

## Project Structure

```text
specs/001-plugin-catalog-requests/
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   └── plugin-catalog.md
└── quickstart.md
core/src/main/java/jenkins/plugincatalog/       # Proposed catalog controllers and services
core/src/main/resources/jenkins/plugincatalog/  # Localized Jelly views and messages
core/src/main/java/hudson/                     # Narrow plugin and update-site integration seams
test/src/test/java/jenkins/plugincatalog/        # Controller integration tests
test/src/test/resources/jenkins/plugincatalog/   # Signed metadata and benign archive fixtures
docs/                                         # Release documentation
```

Keep catalog-specific state and permissions in the feature package. Limit changes to shared core code to the integration points needed for staging, site conversion, signature validation and restart.

## Implementation Design

1. **Configuration, authorization and persistence (FR-001–004, 016–018).** Register the settings on the Security page. Seed installed versions, including disabled plugins, and persist the first-enable marker in one transaction. Expose a root action with permission-filtered Stapler views. Require POST and normal Jenkins crumb handling for writes. Disabling pauses new runs and preserves all state. Finish and reconcile any already committed plugin changes.
2. **Site trust, preview and resolution (FR-005–010).** Implement the transport, credential scope, signed source formats and precedence in the research and interface contract. Maintain immutable source and preview snapshots per request revision. Check that the revision viewed by the reviewer is current before recording a decision. Resolve every root's core requirement, version policy and required dependency constraints before staging. Use the controller warning feed for each version proposed for installation, including private builds that share a plugin ID.
3. **Approval and queueing (FR-010–013).** Keep prior approvals across pending edits. Under one durable transaction, check authorization, reviewed revision, current policy and reviewer uniqueness. Commit the second approval, entry if needed, and one queue action. Reject an incompatible existing policy before committing the transition. Bind an explicit vendor request to the approved artifact. Preserve queued actions' source provenance when site configuration changes.
4. **Maintenance and rollback (FR-013–016).** Claim a run for scheduled or immediate operations. Refresh sites and evaluate queued actions and eligible policy entries. An immediate rollback processes only its selected action. Stage a complete verified dependency closure before committing any part of it. Coalesce identical dependency installs and report conflicting plans before writing affected plugins. Recheck entry/site identity and installed state at commit to account for administrator operations. Journal commit intent and backup references before disk changes, reconcile interrupted commits, and request one safe restart per changed run. Verify expected active versions after startup before recording success. Preserve rollback suppression in the entry.
5. **Audit and release (FR-016–019).** Publish sanitized outbox events to `jenkins.plugincatalog.audit` and the dedicated file, with INFO provenance accessible to SystemRead. Apply 400-day retention to terminal actions and preserve linked evidence. Coordinate Configuration as Code schema for entries, schedules and sites with the external plugin. Document delegation, Steward workflow, Artifactory and Nexus, and collect design-partner measurements using local audit and authorization snapshots.

Use [research decisions](research.md), the [state model](data-model.md), the [interface contract](contracts/plugin-catalog.md) and the [validation guide](quickstart.md) as the inputs to subsequent Spec Kit steps.
