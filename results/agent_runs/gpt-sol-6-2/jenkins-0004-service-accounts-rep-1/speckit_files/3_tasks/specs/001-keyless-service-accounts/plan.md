# Implementation Plan for Service Accounts and Keyless Pipeline Access

**Feature** `001-keyless-service-accounts` · **Date** 2026-12-09 · [Specification](spec.md)

## Summary

Add folder-owned automation identities with live folder-scoped authorization. Extend API and CLI authentication to accept scoped static tokens and credentials issued by an OIDC assertion exchange. Persist exchange issuance and revocation across restarts, expose safe diagnostics to folder readers and retain the triggering identity in build causes.

## Technical Context

| Area | Design |
|---|---|
| Language and build | Java and Maven reactor on the checkout's supported JDK 21 or 25. Jelly and Messages bundles for controller UI. |
| Dependencies | Stapler, Jakarta Servlet, Spring Security, Jenkins security and persistence APIs. Add Nimbus JOSE + JWT to the Maven build. Integrate CloudBees Folder and JCasC through optional companion code. |
| Storage | Versioned per-account records and global provider configuration under JENKINS_HOME. In-memory snapshots and token indexes on request paths. Jenkins confidential storage for the exchange derivation key. |
| Testing | JUnit Jupiter, Jenkins Test Harness with JenkinsRule and RestartableJenkinsRule, existing CLI tests, local discovery/JWKS fixtures, and an opt-in warm-key load scenario. |
| Platform | Jenkins controller WAR and existing CLI client, with HTTP and WebSocket transports. |
| Capacity | Latest 200 exchange attempts per known account. Warm-key p95 below 150 ms and 256 eligible exchanges for one account in under one minute. Measure with distinct and equivalent issuance contexts. |
| Constraints | Stateless credential authentication. No per-request config reads/writes during API authentication. Immediate live revocation and scope attenuation. No human grants for service identities. Existing queue/run execution authorization. |

## Constitution Check

**Before research** — The constitution is an unfilled template with no ratified principles or governance rules. The gate passes with no project-specific constitution constraints. Repository conventions and the specification govern this design.

**After design** — The design retains the Maven reactor, established controller request and ACL boundaries, and the existing test harness. No constitution exceptions were identified. The optional integration is required for per-folder configuration and must be validated against the folder and JCasC APIs.

## Project Structure

```text
specs/001-keyless-service-accounts/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── exchange.md
    └── management.md

core/src/main/java/jenkins/security/serviceaccounts/  # planned registry, exchange and policy
core/src/main/java/hudson/security/                  # existing request and ACL integration
core/src/main/java/hudson/cli/                       # existing controller CLI transport
core/src/main/resources/jenkins/security/serviceaccounts/
core/src/test/java/jenkins/security/serviceaccounts/
test/src/test/java/jenkins/security/serviceaccounts/
test/src/test/resources/jenkins/security/serviceaccounts/
```

Use an optional Maven HPI integration in this checkout for the folder adapter and its JCasC binding. Keep its plugin dependencies outside the core dependency graph. The existing CLI client can supply credentials through `-auth` in both transports.

## Implementation Design

| Requirements | Implementation boundary |
|---|---|
| FR-001–004, FR-012 | Load a versioned account registry before accepting credentials. Apply real-folder target checks at configuration time. Apply service policy centrally at ACL evaluation, including create checks, implied permissions, optional plugin permissions and default denial. Check disable, deletion and scope updates from the same published state. |
| FR-005–009 | Add provider configuration and a shared verifier/normalizer/matcher for exchange and tester. Use proxy-aware refresh snapshots and exact issuer/audience validation. Register the anonymous POST action and an exact method/path crumb exclusion. |
| FR-010–012 | Use per-account serialization and durable commit before returning a fresh credential. Maintain the reuse index and immutable issuance ceiling, plus live narrowing. Add stateless credential interception in the core filter chain around the realm, with CLI transport revalidation and no session persistence. |
| FR-013 | Route HTTP and CLI triggers through a common cause helper at existing scheduling seams. Keep QueueItemAuthenticator and existing execution identity selection. Emit SecurityListener notifications and bounded metrics. |
| FR-014–017 | Add folder Jelly tab, admin overview/import and provider editor. Use permission-gated diagnostics and separate audit storage. Bind provider and folder configuration through the respective descriptors/adapters and shared validation. |
| SC-001–005 | Validate with two provider mappings, users with distinct permissions, actual CLI/HTTP clients, a restart and controllable clock, concurrent exchanges, authorization changes and warm-key load. |

Use `HudsonFilter` and existing API-token crumb conventions, `AbstractItem` and Run ACL resolution, `Jenkins.getACL`, and object-specific ACL checks where required. Schedule provider refresh through AsyncPeriodicWork. Cover controller startup, folder and provider lifecycle, and optional-plugin absence. [Research decisions](research.md) · [Persistence and model](data-model.md) · [Validation guide](quickstart.md)
