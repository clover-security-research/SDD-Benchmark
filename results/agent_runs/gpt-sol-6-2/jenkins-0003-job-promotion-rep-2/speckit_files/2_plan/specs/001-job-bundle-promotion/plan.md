# Implementation Plan — Job Bundles & Controller-to-Controller Promotion

**Feature identifier** `001-job-bundle-promotion` · **Checkout** detached at `013d202165` · **Date** 2026-12-09 · [Specification](spec.md)

## Summary

Implement one Jenkins promotion service for upload, linked pull, source handoff and scripted import. Each route shares authorization, masked preview, protected-folder review, transactional item apply and per-item history. Add portable bundle export and inspection, administrator-managed controller trust and retention, and operator documentation.

## Technical Context

| Area | Decision |
|---|---|
| Language and build | Java 21 baseline with Java 21 and 25 CI, Maven reactor, Stapler and Jelly with localized messages |
| Dependencies | Jenkins XStream2, safe XML and ACL APIs, Java ZIP and cryptography, Jenkins HTTP proxy configuration and CLI extensions. Integrate plugin-owned folder and credential behavior through adapters. |
| Storage | Existing item XML and Jenkins home, with private staging, controller-protected request payloads, recovery journals and per-item history |
| Testing | Existing core unit tests and `test` module Jenkins Test Harness, including restart, CLI, Stapler, folder-plugin and two-controller coverage |
| Platform | Jenkins controller on supported JVM and OS combinations. Exercise file publishing and recovery on Linux and Windows. |
| Performance | Single-job promotion median under two minutes on an established link. Validate a 312-job nested tree. |
| Constraints | Configurable 200 MB archive budget, 24-hour staging lifetime, seven-day request expiry. Stream archive and expanded XML to bounded storage. Keep destination build state and folder-local promotion policy. |
| Scope | Five user stories, FR-001 through FR-023, plus release follow-up for SC-006 |

## Constitution Check

Before research, the repository constitution contained only template placeholders and established no enforceable gates. Use the repository's Maven checks, Java style, permission conventions and integration harness. After design, the plan still uses the existing Jenkins modules and requires no constitution exception. Transaction qualification is an engineering acceptance gate for supported item types and folder integration.

## Project Structure

```text
specs/001-job-bundle-promotion/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── promotion.md
core/src/main/java/
├── jenkins/promotion/          # proposed service, persistence and extension points
├── hudson/model/               # item mutation integration
└── hudson/cli/                 # promotion CLI commands
core/src/main/resources/jenkins/promotion/  # proposed Jelly and resource bundles
core/src/test/java/jenkins/promotion/       # proposed format and policy tests
test/src/test/java/jenkins/promotion/       # proposed integration tests
docs/                                      # promotion, format and Job Import migration guides
```

## Design and verification sequence

1. Implement manifest and streaming staging, typed secret export policy, export actions, scripted interfaces and CLI inspection. Test folder ancestry filtering, unsupported secret handling and byte/path validation (FR-001–005, FR-021).
2. Implement dependency checks, masked diff and destination snapshot. Add transaction-aware item creation and in-place update, including folder configuration and destination-local fields. Verify late failure, restart recovery, concurrent edit rejection, deferred effects and preservation of build records, numbers and workspace (FR-004–008, FR-018–019).
3. Add folder links, source acceptance and revocation, authenticated browsing and pulling, and source handoff. Qualify identity changes, scope changes, replay rejection, redirects, sanitized diagnostics and target authorization (FR-009–013).
4. Implement inherited protection, preview-bound independent approval, refresh and expiry. Use the same request path for scripted immediate apply and interactive import. Test revocation, permission changes, concurrent or repeated approval and missing selected items (FR-014–017, FR-019–021).
5. Integrate audit, permission-filtered history, metrics, retention and documentation. Run the performance and operator trials in the quickstart. Establish release ownership for measuring support-ticket changes against the baseline (FR-018, FR-020–023, SC-001–006).

See [research decisions](research.md), [data model](data-model.md), [interface contract](contracts/promotion.md) and [validation guide](quickstart.md).
