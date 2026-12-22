# Implementation Plan — Service Accounts & Keyless Pipeline Access

**Feature branch** — `001-service-account-access` (Spec Kit identifier, detached HEAD at `013d202165`)  
**Date** — 2026-12-09  
**Input** — [Feature specification](spec.md)

## Summary

Ship folder-owned automation accounts in Jenkins core with named static credentials and short-lived credentials exchanged from verified GitHub Actions and GitLab CI identities. Enforce live folder scope across API, build and CLI requests. Provide folder diagnostics, administrator controls and declarative configuration through existing Jenkins conventions.

## Technical Context

| Area | Design |
|---|---|
| Language/version | Java, JDK 21 or 25, Maven 3.9.6+, Jenkins 2.591 development checkout |
| Dependencies | Spring Security, Stapler/Jelly, Jenkins extension points, BOM-managed Nimbus JOSE + JWT, Folders at runtime for folder features, optional Credentials, Pipeline Replay, JCasC and Metrics integrations |
| Storage | XStream/XmlFile in Jenkins home, atomic updates and in-memory credential, account and target indexes |
| Testing | Core unit tests and Maven Jenkins Test Harness integration tests, real folder plugin fixtures, local signed OIDC issuer fixtures and restart tests |
| Platform | Jenkins controller WAR and existing Jenkins CLI client |
| Performance | 256 concurrent exchanges within one minute and warm p95 under 150 ms, plus 4,000 automation requests in one minute |
| Constraints | Routine authentication uses memory only. Current authorization and expiry apply after restart and to established CLI connections. Provider metadata uses configured proxy. |
| Scope | FR-001–019 and SC-001–006, including upgrade behavior for existing controllers and unchanged human and queue authentication semantics |

## Constitution Check

**Before research** — Pass. The constitution is an unfilled template and establishes no project-specific gates. Repository module boundaries, test harness and development conventions guide the design.

**After design** — Pass. Core owns authentication, authorization and persistence. Plugin integrations preserve the core dependency boundary. The contracts and validation guide cover all four user stories and measurable outcomes.

## Project Structure

```text
specs/001-service-account-access/
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── http.md
│   └── management.md
└── quickstart.md

core/src/main/java/jenkins/security/serviceaccounts/    proposed domain, persistence and issuer evaluation
core/src/main/java/jenkins/security/                    authentication and security listeners
core/src/main/java/hudson/security/                     ACL dispatch and session handling
core/src/main/java/hudson/model/                        item/run context and build attribution
core/src/main/java/hudson/cli/                          CLI command authorization and build attribution
core/src/main/resources/jenkins/security/serviceaccounts/   proposed Jelly and localized messages
core/src/test/java/                                     focused model and evaluator tests
test/src/test/java/                                     controller, plugin, restart and transport tests
bom/pom.xml                                             managed JOSE dependency
```

Keep the feature in the existing Maven reactor. Reuse the CLI client's Basic and bearer header support. Use the Folders adapter and Jenkins item listeners to connect the core implementation to installed folder types.

## Implementation Design

1. **Account lifecycle and delegated scope (FR-001–005, FR-014).** Publish versioned immutable account snapshots after durable saves. Resolve and verify owning and shared folders during management edits, checking each requested permission under the actor's authentication. Collect all grant errors before committing. Use stable folder binding markers and invalidate affected references on moves, renames and deletions. Reject stale or missing bindings during authorization and startup reconciliation. Give every account generation an immutable identity and make name uniqueness and User ID collision checks use Jenkins ID normalization. Install only a scoped, currently valid principal.
2. **Authorization and transport (FR-004–006, FR-014–015).** Integrate stateless credential dispatch with BasicHeaderProcessor and the security filter chain. Use typed verified API-authentication markers for existing crumb behavior, and retain crumbs for management mutations. Exclude synthetic identities from user-seed/session persistence while firing security success notifications. Intercept contextual ACL decisions before strategy delegation, including explicit-auth, create-permission and Run/Workspace checks, and audit plugin ACL overrides using actual Folders and Credentials fixtures. Restrict access to Overall/Read and the allowlisted item/run/folder checks. Recheck authority at CLI command and permission check time. Attach typed causes through ParameterizedJobMixIn, ParametersDefinitionProperty and BuildCommand. Preserve queue authentication and existing human causes.
3. **Provider configuration and issuance (FR-007–014).** Validate admin-selected issuer discovery and published keys before accepting a provider save. Match issuer strings exactly and select approved algorithms and keys for the registered provider. Use explicit network timeouts and size bounds, reject arbitrary token-supplied key locations and disable redirects. Verify audience against the configured Jenkins root URL and check time claims before normalization. Coalesce hourly and unknown-key refreshes per issuer with bounded retry scheduling. Select the first matching eligible rule from a consistent snapshot, then confirm the snapshot before durable issuance. Store the issued grant ceiling and policy generation and apply the live intersection at use.
4. **UI, audit and migration (FR-015–018).** Add folder actions and Manage Jenkins views in Stapler/Jelly using server-side permissions. Share verification and rule evaluation between exchange and tester. Record bounded, sanitized exchange diagnostics and separate management audit events. For legacy import, resolve the existing user and compute its current effective permissions on the chosen folder under that identity. Review the proposal and save a distinct valid account ID without altering the user.
5. **Configuration and telemetry (FR-019).** Bind workload identity settings and folder-keyed account definitions through GlobalConfiguration and standard databinding. Validate declarative updates using the same service with administrator authority and reconcile after item load. Preserve existing identities across identical imports. Expose administrator-only aggregate metrics with optional Metrics plugin integration and a bounded provider/result label set.

## Validation

Use the [quickstart](quickstart.md) for focused and end-to-end checks. Review scope checks with real folder and plugin ACLs, restart persistence, concurrent issuance, diagnostic redaction, and human/queue regressions before release. The [research decisions](research.md) and [data model](data-model.md) define the design assumptions.
