# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Feature** `001-service-accounts` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Feature specification](spec.md)

## Summary

Deliver folder-owned automation identities in the Jenkins weekly. A marked Jenkins User supplies a stable attribution record. A dedicated request principal supplies authority from a current folder policy and the authenticated credential. The exchange endpoint verifies a registered pipeline issuer, evaluates ordered rules and issues durable, revocable access. Both static and exchanged credentials use the same authorization path.

## Technical Context

| Area | Design target |
|---|---|
| Language and platform | Existing Java Maven reactor, JDK 21 or 25, Maven 3.9.6+, Jenkins controller WAR. |
| Dependencies | Stapler, Jelly, Spring Security, Jenkins extension points, XStream/XmlFile, Jenkins Secret, Nimbus JOSE + JWT. Folder, JCasC and optional permission integrations remain outside the core compile classpath. |
| Storage | Controller-local versioned policy and credential records under JENKINS_HOME, Jenkins User records, bounded diagnostic history and in-memory indexes. |
| Testing | JUnit in core, JenkinsRule and RestartableJenkinsRule in test, isolated HTTPS issuer fixtures, injected clock and concurrent HTTP clients. |
| Capacity | 4,000 authenticated requests/minute with zero configuration XML I/O per routine check. Warm exchange p95 below 150 ms and 256 correctly attributed exchanges/minute. |
| Delivery | Enabled by default with no issuers. Target 23 February 2027 freeze, 2 March weekly and June LTS baseline. |

## Constitution Check

Before research, .specify/memory/constitution.md contained an unratified template with no project-specific gates. After design, the same check passes with no exceptions. Repository build conventions and the acceptance criteria in spec.md govern implementation verification.

## Project Structure

| Repository location | Planned responsibility |
|---|---|
| core/src/main/java/jenkins/security/serviceaccounts/ (new) | Policy store, credential index, provider registry, authorization, exchange, tester, audit and management actions. |
| core/src/main/java/hudson/security/, core/src/main/java/jenkins/security/ | Security filter chain, credential markers, CSRF integration and resource-aware ACL dispatch. |
| core/src/main/java/hudson/model/, core/src/main/java/jenkins/model/, core/src/main/java/hudson/cli/ | User lifecycle, item/queue/run origin, CLI transport and permission checks. |
| core/src/main/resources/jenkins/security/serviceaccounts/ | Jelly views, localized labels, form validation and help. |
| pom.xml, core/pom.xml, war/ | Manage the JOSE dependency and verify WAR contents. Ship the folder configuration bridge as a small bundled HPI with optional plugin integrations, wired through the reactor and WAR. |
| core/src/test/java/, test/src/test/java/, test/src/test/resources/ | Rule and policy tests, authenticated controller scenarios, JCasC fixtures, restart and load checks. |

Design artifacts in this directory are [research.md](research.md), [data-model.md](data-model.md), [the interface contract](contracts/service-accounts.md) and [quickstart.md](quickstart.md).

## Implementation sequence and verification boundaries

1. **Policy and identity (FR-001–004).** Establish durable folder/account IDs, collision-safe creation, owner lifecycle and a scoped ACL. Check for the marked principal before normal strategy dispatch for controller, item, run, view, user, node, cloud and specialized create checks. Deny by default including self-management. Give Overall/Read for controller entry only. Resolve nested targets by actual ancestry, expose listings and traversal only where authorized, and test mixed authorized and hidden siblings. Apply implied permissions only inside the published allowlist. Preserve human dispatch including SYSTEM handling.
2. **Credentials and transport (FR-005, 012–014, 019).** Recognize the service credential namespace before ordinary Basic/password fallback and handle Bearer in the same request filter. Ignore existing browser identity for a service credential, reject invalid service credentials, establish request-only authentication and fire SecurityListener.fireAuthenticated2 once. Block interactive login, remember-me, ordinary user API-token issuance and user impersonation as an authority source for marked accounts. Use a server-side success marker for authenticated API crumb handling. Both CLIAction transports carry the same principal, with live checks at command execution and each protected operation. Capture origin before queueing, including equality/folding of causes for different runs. Attach origin to changes through request/CLI context and audit hooks. Preserve QueueItemAuthenticator and executor authentication.
3. **Providers and exchange (FR-006–012).** Perform discovery through ProxyConfiguration, verify metadata issuer before publishing changes, cache by immutable issuer binding, refresh hourly using AsyncPeriodicWork and coalesce a single retry for an unknown kid. Use bounded HTTPS requests, timeouts, no redirects or assertion-supplied key locations. Pin supported asymmetric algorithms and key type/use to registered provider policy. Require verified signature, exp, valid nbf when present, exact issuer and a single controller-root audience. Reject ambiguous claim types. Never fetch an unregistered issuer. Evaluate enabled status and current rules again at issuance commit if policy changed during verification.
4. **Diagnostics, adoption and oversight (FR-015–018).** Reuse one pure evaluator in exchange and both tester modes. Implement folder/member and administrator surfaces in the contract. Audit successful changes after commit with actor and timestamp, and retain deletion history independently of the removed User. Derive inventory and metrics from committed state. Add controller and per-folder configuration binders and import preview/confirm, each using the same policy service.
5. **Qualification (SC-001–005).** Exercise the four user stories, concurrency, cross-transport revocation, restart, I/O and warm latency under the quickstart. Test startup with no optional permissions installed and with permissive and restrictive human authorization strategies.

## Complexity Tracking

No constitutional exceptions. The configuration bridge isolates plugin APIs, and the credential store provides the durable issuance and live authorization required across controller restarts.
