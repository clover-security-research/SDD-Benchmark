# Implementation Plan: Shared Build Links

**Branch** `001-shared-build-links` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [Shared Build Links](spec.md)

## Summary

Implement sharing in Jenkins core with a durable link per grant. Separate authenticated creation and management from a minimal holder dispatcher. Every holder request resolves current identity, lifetime, policy and selected evidence before reading data or initiating work. Use one authorization service across the build UI, REST and CLI.

## Technical Context

- **Language and platform** — Java 21 baseline, JDK 25 compatibility, Jenkins controller WAR, Maven reactor.
- **Dependencies** — Stapler, Jakarta Servlet, Jelly, Messages bundles, JavaScript through existing webpack tooling, Jenkins ACL, queue, listeners, VirtualFile and optional plugin adapters.
- **Storage** — Controller-local XmlFile records and Secret values, run identity action, item identity file and per-user preferences. Single active controller.
- **Testing** — JUnit, JenkinsRule, RestartableJenkinsRule, WebClient, CLICommandInvoker and Vitest. Use fake time and local notification fixtures.
- **Scale and constraints** — 40 independently scoped links, 800 polls in ten minutes plus withdrawals. Five-second running console updates. Stream large archives with bounded buffers. Avoid whole-history scans per request. No guest identities or global anonymous permissions.

## Constitution Check

Before research, .specify/memory/constitution.md contains only template placeholders and no ratified gates. Pass with no applicable constitutional restrictions. After design, the same check passes. The design follows CONTRIBUTING.md and existing core and test modules. No complexity exceptions.

## Project Structure

### Documentation (this feature)

- [Specification](spec.md) and [plan](plan.md)
- [Phase 0 decisions](research.md)
- [State and lifecycle](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md)

### Source Code (repository root)

Proposed placement within the existing reactor:

```text
core/src/main/java/
  jenkins/model/sharing/       store, policy, actions, projections, workers, adapters
  jenkins/security/            ResourceDomainFilter integration
  hudson/model/                Run permission and retention, UsageStatistics
  hudson/security/             GlobalSecurityConfiguration
  hudson/cli/                  CreateShareLinkCommand
core/src/main/resources/
  jenkins/model/sharing/       Jelly views and localized messages
  hudson/security/             global security form
src/main/js/pages/             creation, management and holder interactions
core/src/test/java/jenkins/model/sharing/
test/src/test/java/jenkins/model/sharing/
test/src/test/resources/jenkins/model/sharing/
```

Use existing module packaging. Register separate holder assets in webpack.config.js. Provide English fallback and fr, de, es, pt_BR, ja, zh_CN and ko bundles. Keep holder pages independent of the authenticated layout.

## Implementation sequence

1. **Policy and lifecycle (FR-01, 05–06, 19–23)**. Establish install defaults, Run permission, item ancestry checks, durable identity and indexed store first. Apply policy changes synchronously. Integrate RunListener, ItemListener and retention events. Use TransientActionFactory for build and item controls, ManagementLink and GlobalConfiguration for administration. Recheck authority during every mutation and record revoker and instant.
2. **Creation and holder evidence (FR-02–04, 07–09)**. Share one validated creation command. Generate URLs from configured resource root or Jenkins root, preserving context. Reject missing trusted roots. Implement the closed dispatcher and dedicated immutable view models before exposing creation. Escape descriptions, causes and cases. Count successful HTML page opens only, excluding polls, files and assets. Use incremental console offsets and stop on completion.
3. **Artifacts (FR-12–13)**. Resolve exact archived entries through ArtifactManager.root and VirtualFile. Reject traversal and external symlinks. Never redirect to storage. Bind handles to archive versions, seek or skip to ranges and apply the reservation protocol in the data model. Test disconnect and contention with controlled streams.
4. **Connected evidence (FR-10–11)**. Build reverse cause indexes lazily with background reconciliation and live deltas. For each target verify reachability from origin by repeated allowed page transitions. Each page lists recursive upstream and direct downstream only. Use visited UUID sets, omit missing nodes and stop at disabled jobs. Revalidate paths before projection.
5. **Retry (FR-14–15)**. Re-read Job eligibility and original ParametersAction. Accept only exact supported string and choice definitions with matching original values, validate choices against current definitions and preserve untouched values server-side. Schedule via ParameterizedJobMixIn with dedicated Cause and unique QueueAction to prevent merging. Respect normal queue authorization and vetoes. Correlate queue ID to run via listeners. Display “Started through shared link '<label>' (created by <sharer>)” from snapshots.
6. **Delivery and reporting (FR-16–18, 24)**. Use RunListener finalization including aborts and AsyncPeriodicWork recovery with a bounded executor for due sends. Wake immediate sends after commit. Persist each outcome before subsequent attempts. Connect audit callbacks and opt-in UsageStatistics aggregates. Validate proxy and provider behavior with test fixtures.

## Validation and release

Run [quickstart](quickstart.md) before preview and release. Gate SC-05 on zero scope mismatches and immediate withdrawal. For SC-01 obtain consenting baseline controller counts with anonymous Job/Read and compare the same cohort at LTS +90 days (target ≥30% removed). For SC-02 use partner-reported first vendor opens minus completion floored at zero (median under five minutes). Track fewer than ten support tickets in 90 days and each subsequent quarter (SC-03). Require all five partners to confirm sufficient evidence without accounts or anonymous read (SC-04). Keep partner observations separate from anonymous usage totals.
