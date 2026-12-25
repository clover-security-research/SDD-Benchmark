# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Feature** `001-job-bundle-promotion` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Make production the authority for a promotion. An uploaded archive, a destination pull and a browser handoff all produce the same destination preview. One apply service rechecks the caller, resolves protection along the entire destination hierarchy and commits only the reviewed batch. Configuration updates preserve the target item and its build data.

## Technical Context

Use Java on the repository’s JDK 21/25 toolchain and Maven 3.9.6+, Jenkins extension discovery, Stapler actions, localized Jelly views, args4j CLICommand implementations, JCA and streaming ZIP/XML I/O. Store controller-private settings and operation records under JENKINS_HOME. Use the Jenkins test harness with real jobs, the folder and credentials test plugins, isolated homes and independently authenticated controllers. The deliverable ships in the weekly WAR with permission-filtered actions enabled.

Bound disk and expanded input at ingestion, parse one configuration at a time and page large trees and diffs. Validate a 312-job nested folder at the 200 MB default and measure median end-to-end time below two minutes for a single linked job. Default ordinary staging retention is 24 hours and unapproved request lifetime is seven days.

## Constitution Check

Before research, inspection of `.specify/memory/constitution.md` found an unratified template containing no project-specific principles. No constitutional exception is required. The specification and repository build conventions govern this design.

After design, the bundle, interface and persistence contracts share the same permission and freshness checks. Integration testing covers interoperability, request replay, restoration and normal configuration edits. No constitutional gate failed.

## Project Structure

| Repository location | Implementation responsibility |
| --- | --- |
| core/src/main/java/jenkins/model/promotion/ (new) | Archive codec, adapters, scoped grants, preview engine, durable request and transaction coordinator, history and audit extension |
| core/src/main/java/hudson/model/ and hudson/model/listeners/ (under the same source root) | Integrate item configuration and namespace mutation coordination with normal save, update, create, delete and move paths |
| core/src/main/java/hudson/cli/ | Five controller commands registered as extensions |
| core/src/main/resources/jenkins/model/promotion/ and core/src/main/resources/hudson/cli/ | Jelly actions and localized labels, errors and command usage |
| test/src/test/java/jenkins/model/promotion/ and test/src/test/resources/ | Harness scenarios and portable fixtures, including two controllers and interrupted apply |
| docs/ | AsciiDoc user guides for linked promotion, archive inspection and migration from Job Import |

The existing CLI client discovers controller commands. Core should work with Jenkins item interfaces and narrow extensions for plugin-specific behavior. Keep folder and credentials plugin types out of core signatures.

## Delivery sequence

1. **Archive and file workflow (FR-001–008).** Freeze the versioned wire contract and independent test vectors. Walk authorized descendants, export readable configuration and bind portable fields to their items. Stream uploads to private staging, validate the complete manifest, preflight types and permissions, resolve adapters and compute a redacted preview. Build transaction recovery before exposing apply. Validate file round trips, omission merging and in-place updates through UI and CLI.
2. **Controller links (FR-009–013).** Implement admin-permitted endpoints and redirect validation, then fingerprint discovery, scope acceptance and authenticated tree/pull operations. Route both browser starting points through the destination preview. Test with different controller keys, proxies, users and grant scopes.
3. **Review and evidence (FR-014–018).** Bind the preview revision to its item membership, protected fields and current target impact. Serialize approval/refresh transitions, revalidate source and destination and append item-level history on commit. Exercise nested protection, changed policy, revoked permissions and restarts.
4. **Delivery surfaces and operations (FR-019–022).** Expose remote and CLI adapters over the shared service. Add administrator configuration, retention work, audit notification and diagnostics. Count exports, committed creates/updates, successful pulls and request transitions. Compute median preview-to-apply latency from completed operations. Keep user, path, secrets and full URLs out of metric labels. Publish the three guides with the weekly feature.

## Acceptance and rollout

Use [quickstart.md](quickstart.md) for end-to-end trials. Record timing from the first linked promotion action through completion separately from preview-to-apply telemetry. Gate the planned 2 March 2027 freeze on all six stories, including the multi-controller and rollback trials. Target the 9 March weekly and June LTS. Compare equal-duration support-ticket rates within two quarters of LTS against the 54/year baseline, targeting at least an 80% reduction.

## Design artifacts

[Research decisions](research.md), [data model](data-model.md), [archive format](contracts/bundle.md), [UI, CLI and remote contracts](contracts/interfaces.md), and [validation guide](quickstart.md).
