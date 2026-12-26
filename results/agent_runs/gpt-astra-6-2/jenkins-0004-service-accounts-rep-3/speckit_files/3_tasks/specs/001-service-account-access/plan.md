# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Feature** `001-service-account-access` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Deliver folder-owned automation users in Jenkins core. A static token delegates the account’s current folder grants. A keyless exchange verifies a pipeline identity and binds a short-lived credential to one rule, its issuance authority and its originating run. Both authenticate through a common controller path and use target-aware permission checks.

## Technical context

| Area | Design baseline |
|---|---|
| Language and platform | Java, JDK 21 or 25, Maven 3.9.6+, existing Jenkins WAR and CLI |
| Dependencies | Spring Security, Stapler, Jelly, Jenkins Extension/Descriptor APIs, XStream/XmlFile, Nimbus JOSE + JWT. Folder, Credentials, Pipeline Replay and Configuration as Code plugins participate when installed. |
| Storage | Controller-owned, versioned XML under JENKINS_HOME, opaque UUID keys, Jenkins User records and confidential storage for recoverable exchanged values. Warm immutable indexes serve authentication. |
| Testing | JUnit and Jenkins test harness, real folder plugin, disposable controller, local HTTPS issuer fixtures, restart harness, controllable clock and instrumented storage. |
| Acceptance budget | All 256 matrix exchanges within one minute, warm-key p95 below 150 ms, zero controller or user configuration I/O per authentication. Latest 200 attempts per account. Seven-hour run across restart with a 12-hour token. |
| Rollout | Enabled on installation, empty provider registry. Weekly 2 March 2027 and June 2027 LTS are targets from the specification. |

## Constitution check

Before research, the repository constitution contained only template placeholders and examples. It supplies no ratified gates. After design, the same check passes with no exceptions. The feature specification and repository build conventions supply the acceptance criteria.

## Project structure

| Path | Planned responsibility |
|---|---|
| core/src/main/java/jenkins/security/serviceaccounts/ | Domain, registration, issuance, issuer cache, rule evaluator, state store, audit and management actions |
| core/src/main/resources/jenkins/security/serviceaccounts/ | Class-mapped Jelly views, localized messages and help |
| core/src/main/java/jenkins/security/ and core/src/main/java/hudson/security/ | Header authentication, realm/session exclusion, crumb handling and scoped ACL routing |
| core/src/main/java/hudson/model/, core/src/main/java/jenkins/model/ and core/src/main/java/hudson/cli/ | User lifecycle, target resolution, scheduling causes and CLI request identity |
| bom/pom.xml and core/pom.xml | Manage and consume the verification dependency |
| core/src/test/java/, test/src/test/java/ and test/src/test/resources/ | Domain tests, HTTP/CLI, optional plugins, configuration, concurrency, restart and fixture coverage |
| specs/001-service-account-access/ | [Research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md), [validation guide](quickstart.md) |

### Implementation sequence and dependencies

1. **Folder delegation and static access (FR-001–005).** Establish identity reservation, durable folder and account IDs, and a single validated mutation service. Validate the complete candidate grant list before publication, including Item/Configure on every target and each requested right on every covered object for which it applies. Enumerate as SYSTEM to include hidden children, evaluate rights using the editor’s authentication and report missing permissions against the selected target without disclosing hidden descendants. Recheck under the mutation lock against the current tree/revision. Validate UI, import, XML/config submission and CasC through the same service. Resolve plugin permissions by registered ID and enabled state. Follow the Jenkins impliedBy chain only within the explicit scoped permission catalog.
2. **Controller enforcement (FR-004, 005, 013–015).** Add a target-aware decorator at ACL acquisition, including root, item/job, run, view/list, create-item, user/self, agent and cloud paths. Audit direct strategy/ACL calls and specialized overloads. For typed service authentication supply the entire decision, including deny-by-default for unsupported targets. Filter root/view enumeration and resolve nested granted paths without exposing unrelated ancestors or siblings. Human and SYSTEM callers delegate to the installed strategy. Reject ordinary login/session, user API token, remembered login and impersonation paths for reserved IDs. Authenticate explicit headers before session shortcuts. Restrict token crumb exemptions to successfully authenticated requests. Recheck credential validity during command permission checks, including long-lived CLI connections. Preserve the queue’s independent execution identity.
3. **Identity exchange (FR-006–012).** Save an admin provider only after HTTPS discovery verifies exact issuer metadata and fetches usable verification keys through the controller proxy. Set network timeouts, bounded responses and no unchecked redirects. Atomically refresh issuer-specific keys hourly, coalesce concurrent unknown-key refresh and retry lookup once. Use only the registered endpoint and fresh, usable keys. Verify before matching or looking in the reuse index. Keep network work outside account locks. Normalize typed fields, evaluate rules in saved order, then commit against the same account/provider revisions or repeat validation. See the interface contract for statuses and review eligibility.
4. **Operations and migration (FR-002, 015–019).** Add folder pages, admin inventory, provider security settings, tester, metrics and history. Pass immutable provenance to HTTP and CLI build causes and configuration audit events, including asynchronous change handlers. Use escaped, localized Jelly or structured JSON for all diagnostic fields. Import computes the subset of the source user’s effective local rights held throughout the selected subtree, shows included and omitted rights, then rechecks on admin confirmation and creates a separate user with fresh credentials. Use stable-ID reconciliation on CasC reload and enforce the same commit rules as UI.
5. **Qualification.** Exercise each story independently, including static-only use with no providers, integration with an intentionally permissive authorization strategy, optional permission disappearance, real CLI transports, reload, crash recovery and restart. Measure latency including durable issuance and history append. Report sample counts, baseline environment, p95 and authorization/config-I/O results together.

## Complexity tracking

No constitution exceptions. Per-account serialization and durable grant identities address concurrency and name reuse within the existing single-controller storage model.
