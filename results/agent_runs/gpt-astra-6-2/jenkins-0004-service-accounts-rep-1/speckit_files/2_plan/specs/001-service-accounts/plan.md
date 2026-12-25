# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Feature** `001-service-accounts` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Ship a controller feature that lets folder owners delegate specific Jenkins operations to an automation identity. Static credentials authorize scripts. A verified GitHub Actions or GitLab CI identity can obtain a shorter-lived credential under the first eligible rule. Both paths produce a request-scoped principal whose access is evaluated against current state at the operation boundary.

## Technical Context

| Aspect | Design |
|---|---|
| Language and build | Java 21 baseline, Maven reactor, Jenkins WAR and CLI |
| Frameworks | Jenkins extensions, Spring Security Authentication, Stapler, Jelly and localized Messages, XStream/XmlFile, Jenkins Secret, maintained Nimbus JOSE + JWT library |
| Storage | Controller-local versioned XML, durable account transactions, immutable in-memory policy and credential indexes |
| Testing | JUnit Jupiter, JenkinsRule, JenkinsSessionExtension, real Folder plugin, CLI subprocesses, local test issuers and injected clock |
| Workload | 4,000 authenticated operations/minute with zero configuration I/O for token checks. Warm exchange p95 below 150 ms. 256 matrix jobs within one minute. |
| Delivery | Enabled with empty trust registry. Weekly target 2 March 2027, June 2027 LTS target. Validate against this tree before release integration. |

## Constitution Check

Before research, `.specify/memory/constitution.md` contained an unratified template with no project-specific gates. After design, the same assessment applies. The design uses the existing Maven modules, separates optional plugin APIs from core, and ties each feature boundary to a validation scenario. No constitutional exception is required.

## Project Structure

| Location | Planned responsibility |
|---|---|
| core/src/main/java/jenkins/security/serviceaccounts/ | Account registry, policy evaluator, verified claim adapters, token service, history, extensions and actions |
| core/src/main/java/hudson/{model,security,cli}/ and core/src/main/java/jenkins/{model,security}/ | User-ID reservation, target-aware ACL integration, request filters, CLI operation checks, queue attribution |
| core/src/main/resources/jenkins/security/serviceaccounts/ | Folder and Manage Jenkins Jelly views, form validation and localized strings |
| bom/pom.xml and core/pom.xml | Manage and consume the JOSE dependency. Check dependency convergence and WAR contents. |
| cli/src/main/java/hudson/cli/ | Existing auth flags and transport clients used for interoperability |
| core/src/test/java/ and test/src/test/java/ | Deterministic policy/claims tests and controller integration, restart and transport tests |
| test/pom.xml | Test fixtures for optional plugins and configuration-as-code compatibility |
| specs/001-service-accounts/ | [Research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md), [validation guide](quickstart.md) |

## Implementation sequence

1. **Ownership and static access (US1, FR-001–007).** Implement identity reservation, folder lifecycle and atomic grant edits first. Back management forms, import and declarative configuration with the same validator. Authenticate into a dedicated principal, then enforce scope at target ACLs before enabling any credential endpoint. Provide named issuance, revoke, expiry and last-used UI.
2. **Workload exchange (US2–3, FR-008–018).** Add administrator trust configuration and key cache, then pure normalization, mirror selection and ordered matching. Persist credential ceiling, attribution and account generation before issuing. Share a single evaluator between issue, reuse, live authorization and diagnosis. Verify matrix throughput and durable reuse together.
3. **Attribution and diagnosis (US2–4, FR-019–022).** Carry immutable origin into queue causes at web/API and CLI enqueue points. Expose bounded exchange history, separate owner-change history, tester, counters and security events. Verify reader access and redaction through rendered pages and exported data.
4. **Configuration and import (FR-023–024).** Bind controller configuration and folder-keyed definitions through Jenkins descriptors, validate reload idempotence and preview/import effective source rights. Run the [acceptance and performance checks](quickstart.md) with optional permissions available and absent.

## Complexity Tracking

No justified violations or unresolved design choices.
