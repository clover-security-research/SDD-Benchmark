# Implementation Plan: Shared Build Links

**Feature** `001-shared-build-links` (detached checkout) · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Add time-limited bearer links to individual Jenkins builds. Separate authenticated link management from the holder surface. Resolve policy, live build identity and selected sections before rendering any response. Implement the six stories in the existing Maven reactor, with the controller owning persistence, delivery and download admission.

## Technical Context

| Area | Design |
| --- | --- |
| Language and platform | Jenkins controller WAR, Java on JDK 21 or 25, Maven 3.9.6+, Stapler, Jelly, localized properties and repository JavaScript conventions |
| Dependencies | Jenkins extension points, ACL, queue, artifact manager, annotated logs, proxy configuration and usage statistics. Optional runtime bridges for JUnit results and Mailer configuration |
| Storage | Controller-local XML and Jenkins Secret, run identity action, per-user destination history. Single active controller owns writes |
| Verification | JUnit Jupiter for policy, time and range accounting. Jenkins test harness for Stapler, CLI, permissions, lifecycle, plugins, queue, restarts and browser views |
| Scale and timing | 40 teams polling one finished release every 30 seconds, p99 reused content below 64 MB. Stream logs/files and poll running console every five seconds |
| Public surface | Six user journeys, five optional sections, eight initial holder locales, primary and configured resource origins |

## Constitution Check

Before research, .specify/memory/constitution.md contains an unratified template with no operative gates. The applicable constraints are the feature specification, repository conventions and planning-only scope. After design, all proposed code fits existing modules, optional plugin use is isolated, and each user journey has a validation path. Both checks pass with no exception.

## Project Structure

| Path from repository root | Planned work |
| --- | --- |
| core/src/main/java/jenkins/share/ | Policy, repository, holder projections, actions, download coordinator, optional adapters, delivery worker and audit extension |
| core/src/main/java/hudson/model/ | Run permission declaration, UsageStatistics aggregate payload |
| core/src/main/java/hudson/cli/ | Discoverable create-share-link CLICommand |
| core/src/main/java/jenkins/security/ | ResourceDomainFilter admission and path redaction |
| core/src/main/resources/jenkins/share/ | Jelly views, messages, holder assets. Localize holder pages for en, fr, de, es, pt_BR, ja, ko and zh_CN with standard fallback |
| core/src/test/java/jenkins/share/ and test/src/test/java/jenkins/share/ | Unit and controller harness verification respectively |
| specs/001-shared-build-links/ | This plan, [decisions](research.md), [persistent model](data-model.md), [interface contract](contracts/shared-build-links.md) and [validation guide](quickstart.md) |

## Implementation sequence

1. **Policy and persistence (FR-001, 019–021).** Register controller settings and a security-category descriptor for the read implication. Persist the install default once during installation/migration using InstallUtil installation history before version markers advance. Enable only for new installations starting at weekly 2.545. Existing homes, including upgrades with missing feature configuration, start disabled. Store local suspension per configurable job/folder and evaluate all ancestors. Reconcile moved items, deleted runs, expired grants and outstanding deliveries on initialization.
2. **Creation and control (FR-001–005, 017–018).** A TransientActionFactory for Run supplies Share in the sidebar and context/overflow menu. Form, JSON and CLI call one validation/mutation service. Display availability reasons and one-line section explanations. Add the live list on the build, a job Shared links tab, a folder/job suspension control and an Overall/Administer ManagementLink with controller-wide filtering and bulk revoke. Recheck permissions for each mutation and each target.
3. **Holder evidence (FR-006–009, 020).** Resolve a token to a fresh, immutable request projection. Stream the complete decorated log using safe annotation markup, stripping navigation and active markup. Plain text uses the same persisted masked stream. Render causes and descriptions as inert text. Traverse live related evidence by verified edges from the original run with a visited set. For each page list recursive upstream and direct downstream, then repeat from the selected node. Never traverse a suspended intermediate. Check connectivity afresh even for deep links.
4. **Artifacts and retry (FR-010–013).** Stream selected VirtualFile entries with original filenames, range headers and atomic completion accounting. Queue the original buildable job on explicit POST with a new CauseAction and copied ParametersAction. Preserve opaque, noneditable values on the server. Reject invalid edits and queue refusals without issuing a successful status. Poll only the submission result.
5. **Delivery and accountability (FR-014–016, 022–023).** Send email via configured Mailer SMTP or provider-specific webhook cards. Use controller proxy, HTTPS provider host/path allowlists and per-hop validation, a single 30-second deadline and inert diagnostics. Persist due attempts before dispatch, reconcile terminal builds on restart and retry at the specified intervals. Publish sanitized events after commit. Aggregate weekly counts through existing opt-in UsageStatistics; keep release-impact evaluation separate from holder tracking.
6. **Acceptance and release.** Exercise all six stories, race and lifecycle cases, optional integrations and both origins using the quickstart. Gate partner preview on the planned 2.543 opt-in path and validate the 2.545 fresh-install transition before weekly enablement. Use the specification's LTS baseline for the 90-day and quarter reviews.

## Complexity Tracking

No constitution exceptions.
