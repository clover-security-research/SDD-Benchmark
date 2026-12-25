# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch** `001-service-accounts` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | [Specification](spec.md)

## Summary

Ship a core service with an empty issuer registry. Folder owners delegate a bounded set of permissions to distinct automation users. Static and exchanged credentials share a live authorization policy. Verified workload evidence selects the first eligible rule and determines the maximum rights of a reusable issuance.

## Technical Context

- Java 21 baseline for development, Maven 3.9.6+, Jenkins controller WAR, servlet and Spring Security, Stapler, Jelly, localized Messages, Jenkins extension points and Nimbus JOSE + JWT.
- Jenkins home stores XML configuration, folder identifiers, a dedicated runtime journal and snapshots. ConfidentialStore holds the derivation key. No external database.
- JUnit Jupiter for core tests, Jenkins test harness and real folder plugin for integration, restart and CLI tests.
- At 4,000 calls/minute routine checks use memory only with zero controller/user configuration I/O or User updates. Complete 256 valid warm exchanges in under one minute with p95 below 150 ms. Retain 200 attempts per account.
- Preserve human and queue execution identities. Support both GitHub and GitLab hosted and private variants. Exclude Bitbucket and Jenkins-issued workload identities.

## Constitution Check

Before research, the constitution contains only unratified placeholders. No binding project gates or exceptions apply. Apply the specification's access boundaries, compatibility and performance targets as design checks.

After design, the scoped ACL, durable revocation state, explicit mirror selection, bounded history and in-memory checks cover these constraints. Design review passes. Runtime evidence remains due during implementation via [quickstart](quickstart.md).

## Project Structure

### Documentation (this feature)

Under `specs/001-service-accounts/`, [research](research.md) records Phase 0 choices. Phase 1 defines the [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

### Source Code (repository root)

```text
bom/pom.xml and core/pom.xml                         dependency management
core/src/main/java/jenkins/security/serviceaccounts/ registry, policy, issuer adapters, actions
core/src/main/resources/jenkins/security/serviceaccounts/ Jelly, help and messages
core/src/main/java/hudson/security/                  filter and ACL integration
core/src/main/java/hudson/model/                     users, items, causes and lifecycle
core/src/main/java/jenkins/model/                    controller ACL and configuration
core/src/main/java/hudson/cli/                       transport dispatch
core/src/test/java/jenkins/security/serviceaccounts/ unit and concurrency tests
test/src/test/java/jenkins/security/serviceaccounts/ controller integration tests
test/src/test/resources/jenkins/security/serviceaccounts/ fixtures
```

Use existing reactor modules. Keep internal types restricted and expose narrow data-bound configuration and Stapler views.

## Implementation sequence

1. **Ownership and delegation (FR-001–005, 021).** Establish stable folder bindings and an immutable indexed registry. Reserve IDs under User.idStrategy and check realm and local collisions before provisioning a marked UserProperty. Fail closed on ambiguous lookup. Stage changes under a writer lock, recover interrupted provisioning before enabling access and publish only durable revisions. Deny marked users password, ordinary API token, remember-me, impersonation login and self-configuration paths. Guard realm success and session restoration as well as login forms. Share validation across folder actions, admin inventory, import and configuration reload.
2. **Static access (FR-006–008, 022).** In HudsonFilter recognize reserved Basic and bearer values, reject invalid service attempts without fallback, install request-local ACL.as2 and restore in finally. Skip session persistence. Preserve normal realm behavior. Wrap Jenkins, item, user, view, agent, cloud and other core ACL accessors including direct strategy lookups used by core. Check explicit Authentication, create and configure variants and inherited Run checks. Delegate ordinary principals unchanged. Deny unclassified resources. Check live credentials at CLIAction dispatch on HTTP and WebSocket and each subsequent protected operation, including commands on established channels. Filter lists and direct lookup consistently.
3. **Exchange (FR-009–016).** Validate provider changes before publishing. Refresh hourly with AsyncPeriodicWork and coalesce a single forced refresh per unknown key miss. Reject unverifiable signatures on failure. Verify before entering the account writer, then recheck provider revision, validity, current policy and first match under lock. Commit reuse or issuance and attempt atomically. Keep network calls outside locks.
4. **Diagnostics and rollout (FR-017–021).** Share a side-effect-free evaluator between exchange and previews. Snapshot origin in a dedicated build Cause at scheduling, retaining distinct causes on queue folding. Leave QueueItemAuthenticator unchanged. Capture the same safe actor context on changes through management services and SaveableListener for configuration changes. Publish aggregate counters via a protected management view and fire SecurityListener.fireAuthenticated2 on each successful service authentication. Exclude service identities from authority caching and user-touch listeners. Validate restart, isolation, attribution and throughput before release.

## Complexity Tracking

No constitution violations. The runtime journal and separate credential identities support restart, immediate revocation and concurrent reuse.
