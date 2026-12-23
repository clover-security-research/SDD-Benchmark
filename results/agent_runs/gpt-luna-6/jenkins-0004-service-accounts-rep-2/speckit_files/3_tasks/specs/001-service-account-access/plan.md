# Implementation Plan: Service Account Access

**Branch**: `001-service-account-access` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-account-access/spec.md`

## Summary

Add folder-owned, non-interactive service accounts to Jenkins core. Persist each account with its owning item group, grant scopes and trust rules; authenticate static and exchanged credentials through dedicated core handlers; and enforce a live intersection of the token scope, current account scope, and current rule state in Jenkins authorization checks. Verify GitHub Actions and GitLab CI identity tokens using provider metadata and signing keys, issue short-lived Jenkins credentials, and expose management, audit, rule testing, migration preview, and build attribution through Jenkins-native UI and extension points. See [research.md](research.md) for the key choices and constraints.

## Technical Context

**Language/Version**: Java in Jenkins core (current repository build targets supported JDKs including 21 and 25); Jelly for controller UI views.

**Primary Dependencies**: Jenkins core extension, Stapler, Spring Security, XStream persistence, and `hudson.ProxyConfiguration` HTTP client helpers. Add a maintained JOSE/JWT library (Nimbus JOSE+JWT) for signature and claims validation; do not implement JWT cryptography locally.

**Storage**: XStream-backed account data beneath each owning `ItemGroup` persistence root, plus a `GlobalConfiguration` for provider registrations and the controller lifetime maximum. Persist static token verifiers as hashes and encrypt the short-lived reusable exchange credential and retained identity-token history with Jenkins confidential-key facilities.

**Testing**: Core Maven test module conventions, JUnit Jupiter, and Jenkins test harness integration tests. Do not use the quick-build profile for test runs because it skips tests.

**Target Platform**: Jenkins controller, across supported servlet containers and HTTP/WebSocket remote access paths.

**Project Type**: Jenkins core module in the existing Maven multi-module server project.

**Performance Goals**: With provider keys already cached, 95% of exchanges complete in under 150 ms. Support 256 successful exchanges for one account in one minute. Keep per-account history to 200 entries and make scope and account-disable checks effective on the next authorization decision.

**Constraints**: Preserve the configured human security realm and authorization strategy. Service accounts must not be human-directory users. Verify issuer, signature, `exp`, `nbf`, and controller-root-URL audience; allow only configured issuers and safe signing algorithms. Provider metadata and key retrieval must use Jenkins' configured proxy, bounded timeouts, response-size limits, and cached keys. The exchange route is unauthenticated by Jenkins session but accepts only POST with an identity token; no session crumb is required. Never write raw identity tokens or credentials to logs. Handle account, rule, folder, and permission removal as live authorization changes.

**Scale/Scope**: Account names are unique within an owner folder. Each account has ordered folder grants, ordered trust rules, named static tokens, and at most 200 recent exchange records. First release supports GitHub Actions and GitLab CI, optional Credentials/View when that permission is installed, JCasC serialization, and import preview for an existing bot user. No provider configuration is required for static-token use.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders and no ratified project principles or constraints. **Pre-design gate: PASS with no enforceable constitution rules to evaluate.** This plan uses the repository's existing Java, Maven, Jenkins extension, persistence, and Jelly conventions and does not alter the human security realm.

**Post-design gate: PASS.** The feature adds a dedicated domain and authorization path because the existing API-token implementation is coupled to human `User` records and does not carry folder scope. The added JOSE dependency is required to validate external signatures safely; the simpler alternative of hand-written JWT parsing/verification is rejected. No constitution violation is recorded because the constitution is not populated.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-account-access/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── service-account-exchange.openapi.yaml
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/security/serviceaccount/
├── model/                 # Accounts, grants, rules, provider registrations, tokens, history
├── auth/                  # Basic and Bearer authenticators; scoped principal and token lookup
├── authorization/         # Service-account permission evaluation and live revocation checks
├── exchange/              # Exchange endpoint, OIDC verifier, provider claim normalizers, rule matching
├── persistence/           # Per-owner store, global provider configuration, bounded audit retention
├── ui/                    # Folder actions, Stapler endpoints, validation and migration preview
└── cause/                 # Persisted service-account build cause

core/src/main/resources/jenkins/security/serviceaccount/
├── AccountAction/         # Jelly pages for account list, details, tokens, rules, history, rule tester
└── GlobalConfiguration/   # Jelly settings for providers and controller token lifetime

core/src/test/java/jenkins/security/serviceaccount/
├── model/                 # Model validation and scope/rule matching tests
├── auth/                  # Static/exchanged credential and revocation tests
├── exchange/              # Provider fixtures, claims, concurrency, and endpoint tests
├── authorization/         # Permission checks across descendants and remote interfaces
└── ui/                    # Jenkins harness permission and workflow tests
```

**Structure Decision**: Implement the capability in the `core` Maven module and follow its Java, Jelly, Stapler, extension, XStream, and JUnit Jupiter patterns. Jenkins core has the generic `ItemGroup` and `PersistenceRoot` APIs but does not contain the concrete Folder implementation. Treat a non-root `ItemGroup` that is also an `Item` as an owner, store its data below that group's persistence root, and contribute management actions through `TransientActionFactory`; avoid a compile-time dependency on the separately distributed folder plugin. Map folder-reader access to `Item.READ` on the owning group and account changes to `Item.CONFIGURE` there; administrators retain controller-wide management. Keep the exchange HTTP contract stable and independent of the management UI. Integrate JCasC through symbols/configurators for the core global configuration and the folder-owned model, without introducing a compile-time dependency on the optional Configuration as Code plugin.

## Complexity Tracking

No constitution gate failed; no exception is required.
