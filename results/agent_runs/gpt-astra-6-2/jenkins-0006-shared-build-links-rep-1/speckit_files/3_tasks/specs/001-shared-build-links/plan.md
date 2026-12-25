# Implementation Plan: Shared Build Links

**Feature** `001-shared-build-links` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Give a recipient a finite grant to selected material from one Run. Resolve an opaque bearer to a link record, evaluate effective policy and project only permitted fields. Use the same service for dialog, REST and CLI creation. Keep holder requests independent of the logged-in user, including on a controller that denies anonymous read.

## Technical Context

Jenkins core Maven reactor, Java 21 baseline (JDK 21 or 25 for development), Maven 3.9.6+, Jakarta Servlet, Stapler, Jelly and Java properties bundles. Target the controller WAR and configured resource origin. Use Jenkins XML storage, Secret and JDK SecureRandom. Test pure domain rules with JUnit Jupiter and web/CLI, plugin and lifecycle behavior with the Jenkins test harness in test/. Scale targets include 1–3 GB artifacts, running console polls every five seconds, and 40 finished-build recipients polling every 30 seconds for ten minutes with p99 retained shared-page storage below 64 MB.

## Constitution Check

Before research, .specify/memory/constitution.md contained only template placeholders and examples, with no ratified principles. No constitutional gate blocks planning. After design, the same finding applies. The design fits the existing reactor and uses the repository's integration harness. No exception requested.

## Project Structure

| Planned location | Responsibility |
| --- | --- |
| core/src/main/java/jenkins/share/ | Link records, policy, lifecycle, grant resolution, holder projections, transfers, dispatch and audit extension points |
| core/src/main/java/hudson/model/Run.java and hudson/cli under the same Java source root | Declare permission and register create-share-link via CLICommand |
| core/src/main/java/jenkins/security/ResourceDomainFilter.java | Admit the contracted holder routes on the resource origin |
| core/src/main/resources/jenkins/share/ | Action views, dialogs, configuration, English messages and fr, de, es, it, ja, ko, pt_BR holder bundles |
| src/main/js/ and war/src/main/webapp/ | Package dialog, copy, refresh and submission behavior through the existing asset build |
| core/src/test/java/jenkins/share/ and test/src/test/java/jenkins/share/ | Deterministic validation and controller integration trials |

Planning artifacts in this directory are [research](research.md), [data model](data-model.md), [interface contracts](contracts/shared-links.md) and [quickstart](quickstart.md).

## Design sequence

1. **Grant and lifecycle (FR-001–006, 017–021).** Add global security and management configuration, scoped item actions and the persisted store. Use a common validation service and current job ACLs. Publish indexes only after successful storage. Resolve the build by stable identity before serving any content.
2. **Read projections (FR-006–009, 024).** Share a projection layer across Jelly and JSON. Use Run.getLogText with the annotated writer and the annotation-stripping plain stream over the build's masked log. Sanitize annotated markup and links for the holder origin. Render descriptions and causes as safe text. For running logs use incremental offsets with fresh checks. Traverse current permitted cause edges with a visited set. Maintain a reverse index as causes appear and reconcile retained runs after startup, including running builds and queue-to-run transitions. Preserve resolved edge identities on rename so a reused old name cannot redirect a grant.
3. **Downloads and reruns (FR-010–013).** Confine VirtualFile traversal to archived regular files, reject unsafe segments and symlinks escaping the root. Serialize quota mutations per link. Use the queue API and validate job buildability and parameter definitions again on POST. Issue an unguessable operation handle scoped to this link so only its holder can poll that queue item's progress.
4. **Delivery and operations (FR-014–018, 022).** Register completion, deletion and location listeners. Recover pending deliveries with a single worker claim per destination. Allow HTTPS provider-specific endpoint hosts and paths. Validate every redirect, resolved destination and configured proxy route against the same outbound rules, reject local/private destinations and strip cross-origin credentials. Bound the entire operation to 30 seconds. Log lifecycle and delivery events under jenkins.share at INFO and view/download counts at FINE, excluding bearer tokens, addresses, webhook URLs and response bodies. Notify audit extensions after durable changes. Aggregate weekly creations, sections, delivery type and distinct opened links for opt-in Jenkins telemetry. Track adoption, first-view delay and support tickets through consenting partner cohorts for SC-001–003.
5. **Rollout (FR-023).** Preview requires -Djenkins.share.ShareLinks.enabled=true on Jan 26, 2027. Target design partners on 2.543 Feb 2, weekly 2.545 Feb 16, and LTS 2.552 in May. Persist an initial enablement decision once from install/upgrade state when introducing weekly defaults (on for new installs, off for upgrades). Preserve explicit administrator choices and the preview gate. This checkout declares revision 2.591. Verify compatibility in the target release branches before shipping.

## Validation

Use the [quickstart](quickstart.md) for all six journeys, restart, permission and performance gates. Measure first-view delay from recorded creation/build availability and first open separately so partner reporting can use the specified build-availability baseline. Review 90-day cohort adoption (at least 30%) and median first vendor view (under five minutes), and first-quarter ticket count (under ten) after LTS.
