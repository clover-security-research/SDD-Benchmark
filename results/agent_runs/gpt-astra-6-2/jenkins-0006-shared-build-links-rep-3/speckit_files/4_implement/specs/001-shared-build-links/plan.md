# Implementation Plan: Shared Build Links

**Spec Kit branch** `001-shared-build-links` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Feature specification](spec.md)

## Summary

Add an authenticated Share action to a build and a bearer-addressed holder view for one run. The controller stores each grant independently. Every holder operation resolves the grant, original run, effective policy, requested target and section before reading content or scheduling work. All creation channels call the same service.

## Technical Context

| Area | Design |
|---|---|
| Target and toolchain | Jenkins controller and CLI in the existing Maven reactor. JDK 21 or 25, Maven 3.9.6+, Java, Stapler, Jelly, localized resource bundles and existing frontend assets. |
| Storage | Controller-local XML under JENKINS_HOME, persisted stable item/run anchors, encrypted recoverable destinations and bearer material for authorized delivery. Index bearer IDs by digest. |
| Integrations | Run actions, CLICommand, ManagementLink, GlobalConfiguration, item/run listeners, queue authentication, VirtualFile, ProxyConfiguration, optional JUnit and Mailer adapters. |
| Verification | Core unit tests, JenkinsRule and RestartableJenkinsRule integration tests, CLI and browser clients, folder/matrix configurations and opt-in usage statistics tests. |
| Performance | Forty independent grants against one finished release every 30 seconds. Stream logs/files, bound response buffers, paginate large listings and avoid caching rendered holder content. Measure p99 retained reused content under 64 MB. |
| Scope | Signed-out HTML, JSON, files, related evidence and explicit re-run; authenticated creation, administration, notification, audit and rollout. |

## Constitution Check

Before research, inspection of .specify/memory/constitution.md found an unratified template with no operative principles or gates. The applicable constraints come from the feature and repository. After design, the proposed changes fit the existing core, CLI extension and test structure. No constitutional exceptions or unresolved design choices remain.

## Project Structure

| Repository location | Planned work |
|---|---|
| core/src/main/java/jenkins/share/ | Link store, policy, separate management and holder actions, projections, relationship index, delivery worker, optional adapters and audit extension point. |
| core/src/main/java/hudson/model/ and core/src/main/java/jenkins/security/ | Run permission, keep-log transition, aggregate usage statistics, narrow resource-host dispatch and holder POST crumb exclusion. |
| core/src/main/java/hudson/cli/ | Discoverable create-share-link CLICommand, delegating to the same creation service as the build action. |
| core/src/main/resources/jenkins/share/ | Jelly views for build actions, job/folder controls, security and administration, holder-specific layout and Messages bundles. Wire the build action into sidebar and overflow. |
| core/src/test/java/ and test/src/test/java/jenkins/share/ | Store, policy and interval tests, HTTP/CLI integration, optional plugin, concurrency, restart and isolation scenarios. |
| specs/001-shared-build-links/ | [Research](research.md), [data model](data-model.md), [interface contract](contracts/shared-links.md) and [validation guide](quickstart.md). |

## Implementation sequence

1. Establish the durable store, permission and install defaults. Bind job/run identities before publishing links. Add common policy checks and lifecycle reconciliation. Deliver Summary, creation, extension, duplication, revocation and management through UI, JSON and CLI (FR-001–006, FR-018–022).
2. Add scoped projections for holder HTML, JSON, annotated/plain console and per-case results. Resolve verified cause edges per visit; keep the current policy decision outside every cache. Add archive streaming and durable quota accounting, then explicit queue submission and a minimal progress projection (FR-007–014).
3. Add per-user destinations, provider adapters, Mailer and durable delivery scheduling. Emit redacted lifecycle and usage events, translate holder messages and validate rollout defaults (FR-015–017, FR-023–025).
4. Gate the January 26 feature-complete and February 2 partner preview (2.543) on the opt-in switch and acceptance trials. Verify fresh weekly 2.545 defaults for February 16 and existing install behavior before the May 2.552 LTS target. Backport and release decisions belong to maintainers. Validate adoption, first-view latency and support volume through the measurements in the quickstart.

## Complexity Tracking

No constitution violations require justification.
