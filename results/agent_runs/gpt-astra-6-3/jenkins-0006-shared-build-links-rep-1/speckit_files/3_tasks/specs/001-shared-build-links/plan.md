# Implementation Plan for Shared Build Links

**Branch** `001-shared-build-links` (Spec Kit identifier, detached checkout at `013d202165`) | **Date** 2026-12-24 | **Spec** [Shared Build Links](spec.md)

**Input** [specs/001-shared-build-links/spec.md](spec.md)

## Summary

Give signed-in sharers a revocable URL for selected evidence from one build. Put policy, lifecycle and accounting in Jenkins core. Route all holder requests through a fresh authorization decision and an allowlisted presentation model. Share creation logic across Jelly, REST and CLI.

## Technical Context

- **Language and platform** — Java 21 baseline, JDK 21 and 25 validation, Jenkins 2.591 Maven reactor, Jakarta servlet controller and browser clients.
- **Dependencies** — Stapler, Jelly, Jenkins extensions, ACL, Secret, XmlFile, VirtualFile, ProxyConfiguration, bundled JavaScript and SCSS via Webpack. Optional JUnit and Mailer integrations as described in [research](research.md).
- **Storage** — Single controller, local Jenkins home, atomic record replacement and rebuildable indexes. No external service required for reading evidence.
- **Testing** — JUnit Jupiter, JenkinsRule, RestartableJenkinsRule, WebClient, CLICommandInvoker, Vitest and local HTTP fixtures.
- **Scale and performance** — 40 clients every 30 seconds for ten minutes, five-second live output, bounded buffers for 1–3 GB transfers. Index link and cause lookups so polling never scans controller history.
- **Constraints** — No anonymous read grant, session dependence or stale evidence reuse. Preserve existing plugin APIs and installed-controller defaults.

## Constitution Check

Before research, pass. The repository constitution is an unratified placeholder with no operative gates. The requested scope permits planning documents only.

After design, pass. The design uses existing modules and optional integrations, defines validation for all stories and introduces no new build dependency. No complexity exception is required.

## Project Structure

### Documentation for this feature

```text
specs/001-shared-build-links/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/shared-links.md
└── quickstart.md
```

### Source code at repository root

```text
core/src/main/java/
├── hudson/model/{Run,UsageStatistics}.java
├── hudson/cli/ShareBuildCommand.java
├── jenkins/security/ResourceDomainFilter.java
└── jenkins/model/sharing/
core/src/main/resources/
├── hudson/cli/ShareBuildCommand/
└── jenkins/model/sharing/
src/main/js/pages/
core/src/test/java/jenkins/model/sharing/
test/src/test/java/jenkins/model/sharing/
```

Keep business rules in the proposed sharing package. Register transient Run and Job actions via TransientActionFactory, a ManagementLink and job/folder actions. Use the standard action menu and sidebar, Jelly forms, package Messages bundles and page scripts. CLICommand runs server-side through the existing CLI client.

## Implementation sequence

1. **Policy and lifecycle (FR-001–006, 018–022)**. Initialize settings as decided in research. Implement [record transitions](data-model.md) with injected time. Under the same service validate request fields and eligibility immediately before saving. Publish the URL only after commit. Connect management surfaces and automation to the [contract](contracts/shared-links.md). Keep withdrawal controls available while sharing is suspended.
2. **Evidence (FR-007–010, 025)**. Resolve binding and policy before reading any content. Use Run.getLogText() annotated and plain writers preserving existing masking. Sanitize annotations to inert formatting, strip controller links and escape descriptions, causes and test output. Fetch incremental console chunks by byte offset and stop after final drain. Build reverse cause indexes from existing runs in a background pass and maintain via RunListener and ItemListener. During warm-up use authoritative lookup on related requests. Revalidate actual Cause.UpstreamCause edges and every intermediate policy, prune missing nodes, deduplicate by build identity and never traverse arbitrary dependency graphs. Supply English fallback plus fr, de, es, pt_BR, ja, zh_CN and ko bundles including client messages.
3. **Downloads and retry (FR-011–014)**. Use the transfer ledger below the HTTP layer. Enforce archive containment including symlink checks and never redirect to storage. Reconstruct ParametersAction from original values, validate current definitions and preserve protected values server-side. Attach a dedicated Cause and unique queue correlation action preventing unrelated queue coalescing. Schedule through ParameterizedJobMixIn with normal quiet period. Observe queue cancellation and Run.getQueueId() through completion.
4. **Delivery and reporting (FR-015–017, 023–024)**. Persist recipients before dispatch, wake on RunListener.onFinalized and reconcile due work on startup and via AsyncPeriodicWork. Use bounded workers and per-recipient claims. Emit structured INFO events and an ExtensionPoint callback after mutation, isolate subscriber failures and use FINE for access counts. Integrate weekly opt-in aggregates into UsageStatistics. Validate using the [quickstart](quickstart.md).

## Complexity Tracking

No constitution violations.
