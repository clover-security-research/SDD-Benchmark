# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch** `001-plugin-catalog` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [Feature](spec.md)

**Input** [specs/001-plugin-catalog/spec.md](spec.md)

## Summary

Add an opt-in controller catalog alongside Plugin Manager. Administrators establish policy, readers submit reviewed changes and Stewards manage approved software. Route manual, scheduled and recovery work through one dependency planner and staged installer. Confirm results against loaded plugins after safe restart.

## Technical Context

- **Language/version** — Java 21 baseline, Jelly, JavaScript and SCSS.
- **Primary dependencies** — Maven reactor, Jenkins core extensions, Stapler, UpdateSite, UpdateCenter, VersionNumber, ProxyConfiguration, Jenkins scheduler and lifecycle. Use existing webpack and Yarn tooling.
- **Storage** — Controller-local XmlFile, Secret, verified site caches, plugin backups and dedicated append-only audit file under JENKINS_HOME.
- **Testing** — JUnit Jupiter, Jenkins test harness, HtmlUnit, JenkinsSessionRule, Vitest and manual accessibility and partner trials.
- **Target platform and project type** — Jenkins controller web application in the existing Maven modules.
- **Performance goals** — Preview within 20 seconds and 5 MB. Forty actions through build drain and restart in under 15 minutes. Partner median below one business day.
- **Constraints and scale** — One catalog and one active window per controller, 400 days of completed actions, existing administrator workflows intact. No agent deployment, dynamic loading changes or external service.

## Constitution Check

**Before research — pass.** The constitution contains only unratified template placeholders. No project-specific gates exist. Apply the feature's authorization, trust, accessibility and compatibility constraints and repository build conventions.

**After design — pass.** The design isolates permissions, keeps default behavior off, uses core persistence and lifecycle APIs and defines verification for each success criterion. No constitutional exceptions. Runtime acceptance remains part of implementation.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-catalog/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/catalog.md
└── quickstart.md
```

### Source code (proposed locations)

```text
core/src/main/java/jenkins/plugins/catalog/       configuration, action, store, reviews, sources, windows
core/src/main/java/jenkins/management/            catalog link
core/src/main/java/hudson/model/                  narrow UpdateCenter and UpdateSite integration
core/src/main/resources/jenkins/plugins/catalog/  Jelly views and Messages.properties
src/main/js/pages/                               catalog interactions
core/src/test/java/jenkins/plugins/catalog/       policy, transport and state tests
test/src/test/java/jenkins/plugins/catalog/       controller and restart tests
test/src/test/resources/jenkins/plugins/catalog/  site and archive fixtures
```

**Structure decision** — Keep services internal to core. Bind only explicit form fields and expose sanitized projections. Use the existing frontend build and test reactor. Include delegation, onboarding and Artifactory/Nexus configuration examples in release help.

## Phase 0 findings

[Research](research.md) resolves source history, signature scope, authorization, persistence and restart integration. A site that never advertises an older release cannot supply it by inference.

## Phase 1 design

### Governance and review (FR-01–08)

Centralize authorization in service commands shared by Stapler handlers and configuration saves. Serialize state mutations under one controller lock. Do network work outside the lock and compare revision, entry generation, permissions and enabled state at commit. Publish only successfully saved snapshots. Update decisions, audit events and work together as described in the [data model](data-model.md). Disable prevents new commits to plugin files and pauses queued work. Finish reconciliation of already replaced files.

### Sources and preview (FR-04–05, FR-09–12)

Maintain one displayed order over stable UpdateCenter site IDs plus private site descriptors. Insert new private sites immediately before the project site. Preserve custom relative order and reject moves violating private precedence. Convert in place with administrator-supplied trust settings. Share source identity and credential handling across preview, refresh and artifact retrieval.

Permit HTTP(S) only, reject userinfo, local, link-local and private destinations for arbitrary submissions, and allow internal repositories through administrator-approved origins. Enforce resolved destinations at connection time through controlled egress or a filtering proxy, failing closed where unavailable. Revalidate redirects, reject TLS downgrade and strip tokens outside the configured repository scope. Limit redirect count to five. Apply one 20-second deadline including DNS, reads and parsing, cancel and close on expiry. Cap cumulative preview input at 5,000,000 bytes, reject oversized declared lengths and require confirmed end within budget. Bound decompression and manifest processing. Parse JSON wrappers as data. Never execute remote content.

### Maintenance and recovery (FR-13–17)

Validate local cron before saving. Claim each matching minute once and share the run guard with Apply now and immediate recovery. Refresh all sites, retain prior ownership information on failure and block ambiguous source choices. Resolve queued work first, suppress duplicate automatic work for the same ID and prioritize explicit recovery. Immediate recovery excludes unrelated actions.

Compare VersionNumber within the numeric major.minor prefix for patch policy, including fork suffixes. Hold opaque anchors with explanation. Never automatically downgrade. Build a graph of required and implied dependencies including DetachedPluginsUtil rules. Skip satisfied dependencies, merge minimums and respect catalog pins. Reject cycles and unsatisfiable constraints for affected roots. Evaluate core requirements and Warning.isRelevantToVersion across feeds for each candidate including backups. Fail closed on unavailable required evidence.

Stage verified artifacts in dependency order with up to four concurrent fetches across independent branches. Check manifest identity, version, core, dependencies and all published strong hashes. Require a trusted strong digest or reviewed archive hash, including recorded backup hashes. Recheck warnings, source generation and policy before replacement. Skip blocked roots and avoid committing orphan dependencies. Serialize file changes with existing installation work, preserve prior backups during recovery and journal each replacement. Isolate independent failures. Persist expected versions before one safe restart if any files changed. Surface unsupported restart and interrupted runs for reconciliation without blind replay.

### Evidence (FR-18–19)

Use the [interface contract](contracts/catalog.md) for views, audit and exports. Validate with the [quickstart](quickstart.md). Collect partner metrics locally with no automatic transmission.
