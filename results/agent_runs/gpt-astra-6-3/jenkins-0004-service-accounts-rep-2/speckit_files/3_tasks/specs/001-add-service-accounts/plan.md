# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch** `001-add-service-accounts` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [spec.md](spec.md)

## Summary

Implement folder-owned service identities in Jenkins core. Both static credentials and verified workload exchanges produce a request-scoped principal subject to current folder policy. Keep build execution identity under the existing queue policy. Enable by default with an empty trust registry.

## Technical Context

| Area | Choice |
|---|---|
| Language and platform | Java 21 baseline, Jenkins controller WAR, Maven 3.9.6+, JDK 21 and 25 validation |
| Dependencies | Spring Security, Stapler, Jelly, Jenkins extensions, Java HTTP client, proposed Nimbus JOSE + JWT dependency |
| Storage | JENKINS_HOME XmlFile snapshots, folder UUID markers, confidential key store and compacted runtime journal |
| Tests | JUnit Jupiter, Jenkins test harness, CloudBees Folder fixtures, local HTTPS issuer, injected clock and restart harness |
| Performance | Warm p95 below 150 ms, 256 exchanges in 60 seconds. Sustain 4,000 requests/minute for ten minutes with zero configuration I/O or User saves during token checks. |
| Scale and constraints | Single controller, latest 200 attempts per account, leases up to 24 hours, static expiry up to 90 days. Optional plugins remain optional. |

## Constitution Check

Before research — PASS. The checkout contains an unratified placeholder constitution with no enforceable gates. Apply the feature requirements and repository conventions.

After design — PASS. Core owns policy and persistence. Plugin integrations use existing extension boundaries. The design covers live restrictions, restart recovery, attribution and human compatibility with explicit validation below. No constitutional exceptions.

## Project Structure

### Documentation

Under specs/001-add-service-accounts/ use [research.md](research.md), [data-model.md](data-model.md), [contracts/interfaces.md](contracts/interfaces.md) and [quickstart.md](quickstart.md) alongside this plan and specification.

### Source code

| Repository location | Planned responsibility |
|---|---|
| core/pom.xml | JOSE dependency and convergence checks |
| core/src/main/java/jenkins/security/serviceaccounts/ | Registry, configuration, principal, policy, credentials, provider verification, matching, persistence, actions and telemetry |
| core/src/main/java/hudson/security/ and hudson/model/ under the same Java root | HudsonFilter, ACL and User boundaries, item lifecycle and queue attribution |
| core/src/main/java/jenkins/model/Jenkins.java | Root ACL and narrow anonymous exchange routing |
| core/src/main/java/hudson/cli/ | CLIAction and CLICommand operation checks |
| core/src/main/resources/jenkins/security/serviceaccounts/ | Localized Jelly views, messages and help |
| core/src/test/java/jenkins/security/serviceaccounts/ | Deterministic policy, normalization, persistence and concurrency tests |
| test/src/test/java/jenkins/security/serviceaccounts/ | Controller, plugin, CLI, restart and load fixtures |

Keep the existing cli module wire format. Use the test module for plugin integration to avoid core dependencies on folder, Credentials, Pipeline or Configuration as Code plugins.

## Implementation design

1. **Identity and delegation (FR-001–007, FR-023).** Establish the registry and validation boundary in the data model. Bind ManagementLink, GlobalConfiguration, folder actions, import and declarative configuration to one service. Guard marked Users against normal realm login, impersonation, profile credential creation and session restoration. Resolve account paths independently of human authentication. Reconcile folder changes before publishing access.
2. **Authentication and enforcement (FR-004–009).** Recognize reserved headers in HudsonFilter, install a nonpersistent SecurityContext and restore the previous context in finally. Ensure subsequent realm filters cannot replace it. Preload user details and key material. Fire SecurityListener.fireAuthenticated2 once per successful authentication without login events. Route service checks through resource-aware ACL decorators at root, item, view, node, computer and other strategy boundaries, including hasPermission2 and create checks. Deny unknown contexts, global grants beyond Read and human strategy fallback. Preserve human and SYSTEM decisions. Support traversal to explicit nested grants without exposing sibling contents or granting ancestor actions. Revalidate at CLI dispatch and each privileged operation, including long-lived channels.
3. **Exchange (FR-010–018).** Implement provider verification and normalization per research and contract, then a pure ordered matcher shared by exchange and tester. Keep network work outside registry locks. Recheck account, provider, rule and scope versions at commit and retry evaluation on change. Serialize equivalent issuance and ordered attempt retention per account. Never return a lease before durable commit.
4. **Evidence and operations (FR-019–022).** Attach immutable provenance through CauseAction and a queue action that distinguishes different runs during coalescing. Preserve it on Run and record changes through item/save listeners and explicit mutation hooks for operations without saves. Leave QueueItemAuthenticator unchanged. Write account audit and INFO records including deletion before discarding state. Log sanitized failure codes at FINE. Expose bounded counters by provider/result and authentication kind plus active account gauge through an administrator-only management endpoint. Never label metrics with submitted issuer strings. Use allowlisted diagnostic fields and redact request bodies, exception messages and form exports.
5. **Validation.** Exercise each story independently using the quickstart. Include permissive and restrictive human strategies, direct ACL calls, optional plugins present and absent, failed saves, key rotation, restart and concurrent changes. Block release on any stale authorization, secret disclosure, attribution error or missed performance criterion.

## Complexity Tracking

No gate violations. The separate runtime store supports durable issuance without configuration writes during authentication.
