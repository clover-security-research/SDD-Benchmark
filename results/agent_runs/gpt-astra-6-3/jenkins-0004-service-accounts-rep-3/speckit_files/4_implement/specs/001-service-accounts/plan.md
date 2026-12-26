# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch** `001-service-accounts` (Spec Kit identifier, detached checkout) • **Date** 2026-12-25 • **Input** [spec.md](spec.md)

## Summary

Add a default-enabled core service for folder-owned Jenkins users. Separate credential verification from resource authorization so static tokens follow live grants and exchanged credentials remain bounded by their original run and scope. Use one policy evaluator for exchange, diagnostics and preview, and one transactional validator for UI, import and declarative updates.

## Technical Context

- Java 21 baseline, Maven reactor, CI on JDK 21 and 25. Jenkins controller on Linux and Windows, existing Java CLI.
- Stapler, localized Jelly, Spring Security, Jenkins ACLs, XStream, ConfidentialStore and proposed Nimbus JOSE + JWT. Folder, credentials, replay and JCasC integration through optional plugin boundaries.
- Controller-local JENKINS_HOME configuration and dedicated runtime journal. No configuration file I/O on credential checks. Target 4,000 calls/min, warm exchange p95 below 150 ms, 256 jobs/account/min and 200 retained attempts/account.
- JUnit, Jenkins test harness, restart tests, local HTTPS issuer fixtures, controlled clock and concurrent load tests.

## Constitution Check

Before research, pass. The constitution is an unratified placeholder with no enforceable gates. The specification supplies the acceptance criteria. After design, pass. No constitutional exceptions or unresolved choices. Verification remains implementation work.

## Project Structure

### Documentation

- [Research](research.md) records decisions and alternatives.
- [Data model](data-model.md) defines durable state and revocation.
- [Interfaces](contracts/interfaces.md) defines the proposed exchange, management and configuration contracts.
- [Quickstart](quickstart.md) maps acceptance trials to planned tests.

### Source code

```text
core/pom.xml
core/src/main/java/
  jenkins/security/serviceaccounts/   registry, policy, authentication, issuer, storage, actions
  hudson/security/                    SecurityRealm, AccessControlled and ACL integration
  hudson/model/                       User, item and build attribution
  jenkins/model/                      Jenkins authorization strategy access
core/src/main/resources/jenkins/security/serviceaccounts/  Jelly and Messages.properties
core/src/test/java/jenkins/security/serviceaccounts/       unit tests
test/pom.xml
test/src/test/java/jenkins/security/serviceaccounts/       controller and CLI trials
test/src/test/resources/jenkins/security/serviceaccounts/  issuer and configuration fixtures
```

Keep authentication and enforcement in core because every installed strategy and transport must honor the same restrictions. Reuse cli/src/main/java/hudson/cli/CLI.java unchanged.

## Integration sequence

1. **Ownership and delegation (FR-001–007)** Build the registry, marker lifecycle, User restrictions and transaction validator first. Wrap strategy ACL results for root, items, jobs, views, users, agents and clouds including direct checks and creation checks. Resolve runs through jobs. For service principals bypass matrix and ambient authenticated grants entirely. Allow only Overall/Read at root and scoped rights at items. Preserve human and SYSTEM delegation. Exercise custom strategies and direct ACL checks before exposing issuance.
2. **Authentication (FR-008–009, 018)** Install a stateless filter before BasicHeaderProcessor in SecurityRealm and prevent session context saving. Clear context on exit. Revalidate token handle and expiry on each ACL decision and CLI dispatch, including existing CLIAction connections. Guard trigger-specific shortcuts. Emit SecurityListener.fireAuthenticated2 once per successful authentication. Test normal login, API tokens and CLI alongside service requests.
3. **Federation (FR-010–017)** Publish verified provider snapshots, schedule hourly refresh with AsyncPeriodicWork, then connect exchange to normalization, ordered matching and durable issuance. Recheck revisions after concurrent refresh, withdrawal and issue. Recover journal and validate folder markers before serving requests.
4. **Activity (FR-019–022)** Capture immutable origin before queue handoff using a dedicated Cause and distinguish different runs during queue folding. Keep executor authentication unchanged. Record item changes via ItemListener and SaveableListener with deduplication and explicit origin propagation across asynchronous boundaries. Maintain enabled-account gauge and counters by provider/result and token type. Use structured INFO management logs and FINE exchange reason codes. Redact secrets and unapproved claims before logging or persistence.
5. **Adoption (FR-023)** Wire folder actions, ManagementLink, provider configuration, import preview and declarative binding to the same services. Test plugin-present and absent states, export/reload parity, and failed saves preserving prior state.

## Complexity Tracking

No gate violations. The dedicated runtime store supports durable reuse without hot-path configuration writes.
