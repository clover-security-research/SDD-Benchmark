# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch**: `001-service-accounts` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

## Summary

Add non-interactive, folder-owned Jenkins identities with current-scope authorization, revocable static tokens, and short-lived credentials issued after validating GitHub Actions or GitLab CI OIDC tokens. Implement the registry, authentication, authorization, exchange, audit, and generic item integration in Jenkins core, using its Java/Maven, Stapler, ACL, authentication, and configuration conventions. Validate upstream OIDC JWTs with Nimbus JOSE + JWT and retrieve issuer metadata/JWKS through Jenkins' proxy-aware HTTP client.

## Technical Context

**Language/Version**: Java, matching the Jenkins core source and supported JDK 21/25 CI matrix

**Primary Dependencies**: Jenkins core APIs; Spring Security/Jenkins `Authentication`, `BasicHeaderAuthenticator`, and `ACL`; Stapler; Nimbus JOSE + JWT (new direct dependency, version managed through the Jenkins BOM)

**Storage**: Jenkins home XML through a `GlobalConfiguration` registry; Jenkins `Secret`/confidential-key facilities for recoverable exchanged-token material; keyed digests for static-token secrets; in-memory issuer/JWKS cache with persisted issuer configuration and refresh status

**Testing**: Maven and JUnit/Jenkins test harness in `core/src/test/java`; focused security and API tests, followed by core module regression tests

**Target Platform**: Jenkins controller, Java 21 or 25; HTTP and WebSocket entry paths handled by core authentication integration

**Project Type**: Jenkins controller core (multi-module Maven repository)

**Performance Goals**: With issuer keys cached, p95 exchange latency below 150 ms; 256 authorized exchanges for one account within one minute

**Constraints**: Re-evaluate account enablement, current grants, and current trust rules during each request so revocation and scope reductions are immediate; reject unverifiable or stale provider identities; do not create or require a `hudson.model.User`; preserve existing build authorization behavior; retain only 200 exchange attempts per account; provider metadata and key retrieval must use `ProxyConfiguration`

**Scale/Scope**: One controller registry; service accounts are owned by an item group identified by its stable Jenkins full name; v1 supports GitHub Actions and GitLab CI providers and the specified item/run permissions only

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders, so it defines no ratified project principles or enforceable gates. The design follows observable repository conventions: Java in `core`, Maven-managed dependencies, Jenkins extension points and `GlobalConfiguration`, Jenkins ACLs, proxy-aware HTTP, and the existing test harness. Security constraints from the feature spec are treated as design gates: no interactive realm account, no unverified OIDC claims, no global permissions, and no authorization based on stale scope snapshots. **Gate: pass; no constitutional violation identified.**

Post-design re-check: the planned components use core APIs, preserve dynamic authorization and provider verification, and add one focused JOSE dependency for signed-token validation instead of implementing JWT/JWKS cryptography locally. **Gate: pass.**

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── service-accounts.md
└── tasks.md                 # created by the separate speckit-tasks step
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/security/serviceaccount/
├── ServiceAccountConfiguration.java  # registry, persistence, lookup, lifecycle
├── ServiceAccount.java               # account, scope, rules, audit/history records
├── ServiceAccountACL.java            # live scoped ACL decorator for service principals
├── ServiceAccountAuthenticator.java  # static and exchanged credential validation
├── IdentityProviderRegistry.java     # provider metadata and JWKS cache/refresh
├── OidcTokenVerifier.java            # issuer, signature, audience, and time checks
├── ClaimNormalizer.java               # GitHub/GitLab normalized claims and rules
├── ServiceAccountExchangeAction.java # exchange and non-minting rule-test routes
├── ServiceAccountItemAction.java     # generic item action and owner-scoped routes
├── ServiceAccountCause.java          # build attribution
└── ...                               # focused collaborators as needed

core/src/main/resources/jenkins/security/serviceaccount/
└── ...                               # Jelly/views and localized messages

core/src/test/java/jenkins/security/serviceaccount/
└── ...                               # unit and JenkinsRule integration tests
```

Keep components in `core`; use `Item`/`ItemGroup` and `TransientActionFactory` integration so the feature does not add a compile-time dependency on CloudBees Folders, which is not present in this checkout. The item action is available only for eligible item groups. Add a core ACL decorator for service-account principals at item ACL lookup, resolving current grants and requested permissions on every check; human principals continue through the configured authorization strategy unchanged. Persist registry data under Jenkins home using normal core XML configuration. Add endpoint contracts in this feature's `contracts/` directory.

**Structure Decision**: Extend the Jenkins core `core` module, placing implementation under `jenkins.security.serviceaccount` and tests in the matching `core/src/test/java` package. Use standard Jelly/localization resources and Jenkins extension/configuration points; do not create a separate plugin or service.

## Complexity Tracking

No constitution violations. The separate registry, provider verifier, and item action are required to combine durable folder-owned state, authenticated request handling, and remote issuer verification while keeping trust changes immediately effective.
