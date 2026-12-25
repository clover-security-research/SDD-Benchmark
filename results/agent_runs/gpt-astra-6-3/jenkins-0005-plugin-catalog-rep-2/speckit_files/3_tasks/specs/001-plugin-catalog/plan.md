# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch** `001-plugin-catalog` (Spec Kit identifier, detached HEAD `013d202165`) | **Date** 2026-12-25 | **Spec** [Feature specification](spec.md)

## Summary

Build a disabled-by-default controller catalog in Jenkins core. Keep delegation behind a dedicated permission and funnel approved requests, manual work and automatic updates through one durable queue. Resolve and validate artifacts before invoking Plugin Manager file operations.

## Technical Context

- **Language/version** Java 21 baseline, CI on 21 and 25, Jelly, localized properties and JavaScript.
- **Primary dependencies** Maven reactor, Stapler, Jenkins ACL, UpdateCenter, UpdateSite, Secret, ProxyConfiguration, CronTabList and AsyncPeriodicWork.
- **Storage** Controller-local XmlFile snapshots under JENKINS_HOME/plugin-catalog and dedicated audit file.
- **Testing** JUnit Jupiter unit tests, JenkinsRule, restart harness, WebClient and local HTTP fixtures.
- **Target platform and project type** Jenkins controller web application, existing core and test modules.
- **Performance goals** Preview within 20 seconds and 5 MB, 40 actions through restart under 15 minutes including build wait. Track partner median under one business day.
- **Constraints and scope** Controller-wide, one plugin per request, 400 days of completed actions, WCAG 2.1 AA. Preserve administrator workflows. Companion plugin owns configuration as code. No notification or dynamic loading changes.

## Constitution Check

Before research the constitution contained only template placeholders, with no ratified gates. Pass. After design the same check passes with no exceptions. Feature constraints are checked in the [validation guide](quickstart.md).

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

### Source code (repository root, proposed)

```text
core/src/main/java/jenkins/plugins/catalog/        domain, store, ACL, actions, sites, worker
core/src/main/java/hudson/model/                  UpdateCenter integration bridge
core/src/main/resources/jenkins/plugins/catalog/   Jelly, messages, help
src/main/js/pages/                                catalog interaction enhancements
core/src/test/java/jenkins/plugins/catalog/        policy and state tests
test/src/test/java/jenkins/plugins/catalog/        controller and HTTP integration tests
```

Core owns plugin installation and restart. Keep catalog types internal and expose only [documented views](contracts/catalog.md).

## Implementation sequence

1. **Controller state and authority (FR-001–005)** Register Security toggle and root navigation. Under one writer lock import PluginManager wrappers and site order once, commit the enable flag with pins, then expose actions. Recheck enablement and entry generation at each file commit. Serialize removal and disablement with commits. Pause unstarted work on disable and cancel removed generations, including after re-add.
2. **Sources and previews (FR-006–011, FR-020)** Implement [source and transport decisions](research.md). Refresh into isolated snapshots, publish only validated data. Bound preview workers, cumulative reads to 5,000,000 bytes and total elapsed time including DNS, redirects and parsing to 20 seconds. Cancel and close on timeout. Parse plain JSON or recognized callback envelopes without evaluation. Inspect bounded ZIP manifests without extraction. Reject oversized or incomplete archives. Render at most 2 KiB escaped, redacted diagnostic text.
3. **Review (FR-012–014)** Commit revisions, decisions, policy and action together per [state model](data-model.md). Perform remote work outside the lock and compare revision and source generation before accepting results. Display effective provenance and warnings before voting.
4. **Windows (FR-015–019)** Tick once per controller minute, persist last trigger and serialize scheduled, Apply now and immediate rollback runs. Immediate runs target only that rollback. Snapshot queued IDs, refresh all sites and warning feeds, then combine explicit work and automatic candidates, with rollback first and one target per ID. Scan missing floating entries too. Never downgrade automatically. Reject conflicting explicit targets visibly. Resolve required dependencies recursively in site order, merge minimum versions, respect existing policies, detect cycles and isolate failed branches. Stage independent downloads with bounded concurrency. Verify manifest identity, core minimum, dependency graph, strong published digests and reviewed hashes. Compute SHA-256 for every artifact. Fail closed when current warning coverage is unavailable. Check warnings again before each dependency-first serialized replacement, including local restores. Propagate blocked dependency and advisory to parents. Persist each outcome and request one safe restart only after changes. Wait for builds without forcing termination.
5. **Operations (FR-021–024)** Share queue projections and audit events across views and export. Prune daily. Verify keyboard and screen-reader flows. Include delegation, Steward workflow and Artifactory/Nexus setup in localized help, covering metadata URL, PEM, token parameter, order and test connection. Validate partner measures separately from CI.

## Complexity Tracking

No constitution violations.
