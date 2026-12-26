# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch** `001-plugin-catalog` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [Feature specification](spec.md)

## Summary

Add an opt-in controller catalog in Jenkins core. Keep the administrative Plugin Manager independent. Link reviews to durable queue actions and run all software changes through one policy, verification and restart workflow.

## Technical Context

- **Language and platform** — Java on JDK 21 or 25, Jenkins controller WAR, Maven 3.9.6+, Jelly, localized properties, JavaScript and SCSS.
- **Dependencies** — Jenkins extensions, Stapler, ACL, Secret, ProxyConfiguration, UpdateSite, UpdateCenter, VersionNumber and Jenkins lifecycle. No new runtime dependency.
- **Storage** — Versioned XmlFile under JENKINS_HOME, protected staging files on the plugin filesystem and dedicated catalog audit history.
- **Testing** — JUnit, JenkinsRule, restart harness, HtmlUnit, local HTTP fixtures, Vitest and manual accessibility and partner trials.
- **Scale and performance** — One controller, 400 days of completed actions. Preview within 20 seconds and 5 MB. Target 40 actions through restart in under 15 minutes including drain. Measure partner median under one business day.
- **Constraints** — WCAG 2.1 AA, controller proxy, existing signature override and checksum rules, no dynamic loading changes, uninstall delegation, folder scope or configuration-as-code implementation.

## Constitution Check

Before research, the constitution contains only unfilled template placeholders. No ratified gates apply. After design, pass with no exceptions. The design uses existing modules and restricts changes to catalog behavior and shared internal routines. Acceptance checks are defined in [quickstart](quickstart.md).

## Project Structure

### Documentation

```text
specs/001-plugin-catalog/
  spec.md
  plan.md
  research.md
  data-model.md
  contracts/catalog.md
  quickstart.md
```

### Source code

```text
core/src/main/java/jenkins/plugins/catalog/       configuration, root action, store, resolver, worker
core/src/main/java/hudson/model/                  UpdateCenter shared installation internals
core/src/main/resources/jenkins/plugins/catalog/  Jelly pages, help and Messages.properties
src/main/js/                                     catalog interactions beside plugin-manager-ui.js
core/src/test/java/jenkins/plugins/catalog/       policy and persistence tests
test/src/test/java/jenkins/plugins/catalog/       controller, HTTP and restart tests
test/src/test/resources/jenkins/plugins/catalog/  signed feeds and plugin fixtures
```

Keep new services internal to core. Register the JS entry in webpack.config.js following Plugin Manager conventions. Provide localized help for delegation, Steward onboarding and signed Artifactory and Nexus repositories, including URL scope, PEM, query token and connection testing.

## Phase 0 findings

[Research](research.md) resolves release availability, trust, installation, persistence and reporting decisions. No outstanding choices.

## Phase 1 design

1. **Delegation and state (FR-01–09, 22)**. Register a Security GlobalConfiguration backed by the catalog store and a management link to the RootAction. Gate every operation per [contract](contracts/catalog.md). Import installed wrappers once, including disabled plugins. Preserve configured site order. Maintain a catalog overlay inserting private sites before the project site, preserving custom slots and converting in place without duplicate resolution. Recheck ownership and ordering under lock.
2. **Requests (FR-10–15)**. Search a read-only source snapshot. Fetch previews outside the write lock with a shared deadline and byte counter. Compare revision on save. Resolve omitted versions at review and bind decisions to the displayed revision and candidate. Commit final approval, entry creation if needed and linked enqueue together per [model](data-model.md).
3. **Windows (FR-16–20)**. Check controller-local cron each minute. Deduplicate trigger minutes and serialize manual, scheduled and isolated rollback runs. Snapshot pending IDs, refresh all sites and warnings, then merge automatic candidates with queued roots by plugin. Prefer rollback, coalesce identical targets and defer conflicting ordinary actions. Immediate rollback includes only its required closure. Select first listing before filtering versions. If a higher priority source cannot be verified and precedence is uncertain, block affected resolution. Never silently substitute a lower site.
4. **Execution**. Resolve required dependency minima across roots, reuse satisfying installed versions, respect pins and removals and allow unlisted-by-catalog libraries. Reject cycles, incompatible core, unsatisfied constraints and unsafe reverse dependencies on downgrade. Stage independent downloads with bounded concurrency. Check archive identity, version, manifest dependencies and published checksums. Before each dependency-first replacement recheck enabled state, entry and site generations, installed baseline and current advisories under the mutation lock. Fail closed on missing warning evidence. Propagate blocked children to parents and continue independent work. Persist replacement intent before touching disk. Restore original on failed move. Restart once after any actual changes, even with partial failures.
5. **Observation (FR-21–26)**. Expose the same redacted projection in Jelly and JSON. Record all transitions, export history and reconcile outcomes on startup. Exercise concurrency, secret handling, retention, accessibility and partner metrics per quickstart.
