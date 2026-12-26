# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Feature** `001-promote-job-bundles` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Deliver a portable folder or job snapshot and a single destination-side import pipeline. Uploads, accepted controller links, browser handoffs and automation all produce the same permission-checked preview. A transaction updates existing Jenkins items in place and creates missing items. Protection on any affected destination folder sends the whole selection to independent review.

## Technical Context

| Area | Design constraint |
| --- | --- |
| Runtime and build | Jenkins Maven reactor, Java on the repository-supported JDK 21 or 25, Maven 3.9.6+. Use core extension points, Stapler, Jelly, localized messages, args4j CLICommand implementations and Jenkins’ XML serialization. |
| Dependencies | Jenkins ACLs, Secret, ExtendedReadRedaction, InstanceIdentityProvider, ProxyConfiguration, Java ZIP and JCA. Support compatible jobs and mutable folders through explicit configuration adapters. Run plugin integration fixtures in the test module. |
| Storage | Controller-local private files for protected stages, approvals, write-ahead recovery and history. Use the item's existing storage APIs for config.xml. |
| Verification | Core unit tests, Jenkins test harness, restart and two-controller integration tests, UI/CLI/HTTP parity and a timed release rehearsal. |
| Deployment and scale | Ship permission-based controller actions directly. Stream the archive incrementally, spool to bounded disk and process one bounded item at a time. Limit compressed input, cumulative expansion, per-entry and metadata sizes, counts and concurrent staging. Measure peak heap and staging space on the 312-job fixture and ordinary promotion latency against the two-minute median. |

## Constitution Check

Before research, the project constitution contained an unratified template with no operative principles or gates. After design, the same result holds. Repository build conventions, the feature's manual-equivalent authorization rules and its all-or-nothing apply requirement govern implementation and validation.

## Project Structure

| Location | Planned responsibility |
| --- | --- |
| specs/001-promote-job-bundles/ | This plan, [research](research.md), [data model](data-model.md), [transport contract](contracts/transport.md), [user and automation interfaces](contracts/interfaces.md) and [validation guide](quickstart.md). |
| core/src/main/java/jenkins/model/promotion/ | Proposed package for bundle processing, preview, authorization, link and request services, transaction recovery, audit extension and metrics. |
| core/src/main/java/hudson/model/ and jenkins/model/ | Integrate the item lifecycle, mutation coordination, startup recovery, parent creation and queued work visibility. |
| core/src/main/java/hudson/cli/ | Command extensions calling the shared service. Reuse the existing CLI client and streamed standard I/O. |
| cli/src/main/java/hudson/cli/ | Read local passphrase files or prompt at the client, and frame the secret separately from streamed bundle bytes. |
| core/src/main/resources/ | Class-bound Jelly views, Messages.properties, settings/help and operator guides for transfer, inspection and migration from Job Import plugin. |
| core/src/test/java/ and test/src/test/java/ | Unit fixtures for codecs, paths and transitions. Harness tests for real items, filtered authorization, plugin data, restart and independent controllers. |

## Implementation design

### 1. Export and stage (FR-01–05, FR-19)

Expand each selected subtree on the source against the complete inventory. Check ExtendedRead and disclosure rules for every descendant or the link's delegated equivalent. Reject unauthorized expansion as a whole without disclosing hidden names. Snapshot typed item configs, plugin references and provenance consistently. Stream relative entries and the versioned manifest defined in the transport contract. Retain credential IDs as references. Exclude credentials stores, target-local policy, runs, workspace and global config even when embedded in folder serialization.

At the destination, enforce authenticated folder access, root administration for root import, destination Item/Create and parent- and descriptor-specific creation checks. Require Item/Configure on existing affected items and enforce manual naming/applicability constraints. Resolve nested planned parents against their intended destination context, then check again on their creation before exposing children. Reject aliases, platform path collisions, escapes, duplicate or undeclared entries, unsupported versions and malformed XML. Spool and authenticate the whole input before exposing a preview. Use a private destination-protected stage, never persist the passphrase.

### 2. Preview and commit (FR-04–08)

Compare normalized typed configurations with local credential stores and policy excluded. Preserve an omitted secret when it maps unambiguously to an existing field. Compare confidential values inside the service, then expose only change status and the mask ••••. For each path resolve descriptor, installed plugin/version, scoped credential references and label expressions against configured nodes. Warnings distinguish unavailable dependencies from fatal load/type failures. Show side-by-side diffs subject to configuration visibility. Capture destination revision, identity and absence checks for the entire selection.

Preflight deserialize and validate supported types in an isolated context with scheduling, persistence and external callbacks suppressed. Fail closed for adapters unable to stage and roll back their settings. Acquire locks in deterministic ancestor/path order, including absent child names and relevant protection settings. Coordinate ordinary config edits, saves, renames, deletes and creates through the same boundary. Revalidate permissions, target revisions, immutable reviewed selection and protection while locked. If destination data changed, stop for a fresh preview.

Persist and flush preimages and the create list before mutation. Gate affected reads, build starts and config writers during publication. Apply updates through in-place reload semantics, create parent-first, preserve existing job object identity and child registries, and skip unchanged entries. Keep target-only children, build data, numbering and workspace allocation untouched. Delay successful item notifications, triggers and graph rebuild until commit. On failure restore even the partially updated item from its preimage, remove only transaction-created items child-first and reload/reconcile live registries. Verify restoration before releasing the guard. On startup recover before affected paths become available. Retry unfinished rollback under the guard, reporting an administrative recovery error if storage remains unavailable. Use the durable commit marker to reconcile request status, history and event delivery after restart. Identify replayed events by commit ID.

### 3. Trust and linked handoff (FR-09–13)

Folder configurators define named sources. Discover through the Jenkins proxy and deployer-approved outbound destinations, checking each redirect, resolved address and final origin before sending identity-bearing traffic. Deny unapproved destinations and avoid forwarding credentials across origins. Show status and at most 2 KB of escaped inert diagnostic text only to authorized configurators, with sensitive headers and content redacted. Compare source and target fingerprints independently. Source administrators explicitly bind target key, team context, permitted source paths and secret scope. Browse and pull verify trust and current delegation, enforce freshness and bind signed selection to the target. Source identity mismatch blocks use pending verification. The destination performs all local checks as the target user.

A source browser handoff carries only a selection hint. Resolve it against a preconfigured accepted link at the authenticated destination, validate scope, then stage a preview. Require an independent target-side action and normal Stapler POST/crumb protection for browser submission. Token-authenticated combined preview/apply is an explicit automation operation and still enters review on protected paths.

### 4. Review, history and operation (FR-14–21)

Compute protected ancestors for every selected path from existing target state, including a selected protected folder itself. Hold the entire batch for review when any applies. Follow the [request lifecycle](data-model.md) for identity checks, separate preview revisions, expiry and at-most-once commit. Warn approvers before confirmation that a fresh pull may apply newer values for the same expanded item set. For a stale uploaded preview allow a new submission of the original file. Never substitute different uploaded content on approval.

Expose item history through transient actions and request listing filtered by destination access. Persist sanitized provenance, source mode, reviewed and actual changes, timestamps and actors. Render config details using current ACLs. Publish durable counters for exports, pulls, committed creates/updates and request openings/approvals/expirations. Compute median from successful preview-to-commit durations over a documented reporting interval. Log fine-level steps with correlation IDs and sanitized status. Emit an import audit extension event with outcome and commit ID where applicable. Periodic cleanup expires open requests, pins in-flight revisions and reclaims ordinary stages. Administrator configuration validates sizes and durations.

Publish operator guides for manual, scripted, protected and linked release, ZIP/passphrase inspection and migration from Job Import plugin. Include the mapping from a one-off copy to preview, apply and independent review, and how to provision credential references on the destination. Validate all six journeys using the quickstart, including historical build #412, the 312-job rollback rehearsal and the post-LTS support-ticket measure.
