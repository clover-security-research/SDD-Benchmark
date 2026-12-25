# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch** `001-job-promotion` (Spec Kit context, detached Git HEAD `013d202165`) · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Route offline bundles, linked pulls, handoffs and automation through one target-side preview, authorization, approval and commit service. Keep governance local. Preserve existing item objects and their build data. Publish history only for committed changes.

## Technical Context

- **Language/Version** Java 21 baseline, CI on JDK 21 and 25, Jelly and localized properties.
- **Primary Dependencies** Jenkins core, Stapler, ACL, JCA, ZIP streams, Jenkins XML persistence, Maven. No required plugin dependency in core.
- **Storage** Private controller files under JENKINS_HOME/promotion with atomic metadata writes, encrypted staging and recovery journal.
- **Testing** JUnit, JenkinsRule, RestartableJenkinsRule, WebClient and CLICommandInvoker with real plugin fixtures in test.
- **Target Platform** Jenkins controllers on Linux and Windows.
- **Project Type** Maven multi-module server with bundled CLI commands.
- **Performance Goals** Median linked completion under two minutes. Stream 312 jobs within the default 200 MB limit using one bounded item buffer plus disk-backed payloads and compact indexes.
- **Constraints** No feature flag, implicit apply, source-account dependency, plugin installation or migration of runtime data. Reject unsupported item lifecycle behavior before mutation.
- **Scale/Scope** One destination subtree per batch, multiple selected roots, independent controllers, persistent overnight reviews.

## Constitution Check

Before research the constitution at `.specify/memory/constitution.md` contains only template placeholders and imposes no ratified gates. Pass. After design the same check passes. Core remains independent of plugin binaries and the design covers all four entry routes with common authorization and rollback. No exceptions required.

## Project Structure

### Documentation (this feature)

```text
specs/001-job-promotion/
  spec.md
  plan.md
  research.md
  data-model.md
  contracts/promotion.md
  quickstart.md
```

### Source Code (repository root)

```text
core/src/main/java/
  jenkins/promotion/             service, storage, transport, actions and extensions
  hudson/cli/                    CLICommand implementations
  hudson/model/AbstractItem.java mutation coordination
  hudson/model/Items.java        item loading and move integration
  hudson/model/ItemGroupMixIn.java  creation coordination
core/src/main/resources/jenkins/promotion/   Jelly views and messages
core/src/test/java/jenkins/promotion/        codecs and state tests
test/src/test/java/jenkins/promotion/        harness and paired controller tests
docs/                                       AsciiDoc operator guides
```

**Structure Decision** Register TransientActionFactory actions on items, a root action, GlobalConfiguration, management link and periodic cleanup extension. Keep HTTP and CLI adapters thin. Use existing CLI transport and server-side commands.

## Delivery sequence and verification

1. **Portable review (FR-001–008)** Build the [codec and interfaces](contracts/promotion.md), inventory authorized branches, validate paths and dependencies, then produce masked side-by-side rows. Compare normalized XML preserving meaningful order and whitespace, comparing secret values privately. Test round trips, omitted values, malformed input, idempotence and bounded memory.
2. **Atomic application** Implement the [journal protocol](data-model.md) before enabling writes. Integrate shared locking with normal save, rename, move, delete and creation paths. Test concurrent edits, restart and injected failure after live mutation. Verify folder views, builds and workspace against baseline.
3. **Trust and review (FR-009–015)** Implement pinned discovery and scoped source retrieval, then durable requests and handoffs. Test two independent homes, key rotation, proxy redirects, stale approvals, races and protected descendants. Enable delivery routes only with protection enforcement in place.
4. **Operations (FR-016–020)** Expose filtered history, audit extension, CLI and scripted adapters. Count exports, pulls, created and updated items, opened, approved and expired requests and median preview-to-apply time. Log trust and import stages at FINE with opaque IDs and safe reason codes. Publish promotion, bundle inspection/comparison and Job Import migration guides in docs with permission, warning and secret conventions. Run [acceptance scenarios](quickstart.md).

[Research decisions](research.md) record assumptions. Phase 2 task generation is separate.

## Complexity Tracking

No constitutional violations.
