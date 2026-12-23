# Implementation Plan: Service Accounts and Keyless Pipeline Access

**Branch**: `001-service-accounts-keyless` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-accounts-keyless/spec.md`

## Summary

Add folder-owned, noninteractive service identities to Jenkins core. The feature will persist service-account, scope, token, provider, trust-rule, and audit state in a dedicated core security configuration. It will authenticate static and exchanged credentials through Jenkins' Basic authentication extension point, constrain authorization at the core ACL boundary, and expose folder management actions and an unauthenticated identity-token exchange endpoint. Provider JWTs will be verified with a maintained JOSE implementation and cached OpenID discovery/JWKS data. Folder integration will use generic Jenkins item and item-group contracts so core has no compile-time dependency on a particular folder plugin.

## Technical Context

**Language/Version**: Java, targeting the Jenkins 2.591 codebase and its Java 21 runtime baseline; JavaScript/SCSS for the existing web UI.

**Primary Dependencies**: Jenkins core extension APIs, Stapler, Spring Security authentication types, and a JOSE/JWT library. The repository does not directly declare a JOSE/JWT library in the core or BOM POMs; add Nimbus JOSE + JWT as a BOM-managed core dependency after normal license and dependency review. Reuse Jenkins' existing proxy, confidential-key, permission, configuration, and test-harness APIs.

**Storage**: Jenkins home XML persistence through a core `GlobalConfiguration` for account/provider state; encrypted secrets for retained source identity tokens and cached issued credentials; token verifiers stored as hashes. Exchange history is capped at 200 records per account.

**Testing**: Maven reactor; focused unit tests in `core/src/test/java` and Jenkins integration tests in `test/src/test/java`, following existing core conventions.

**Target Platform**: Jenkins controller running on supported Java 21 or newer; browser-based Jenkins UI; GitHub Actions and GitLab CI identity providers.

**Project Type**: Jenkins core server feature with Stapler endpoints, persisted configuration, and Jelly/JavaScript UI.

**Performance Goals**: At least 95% of valid exchanges with warm provider keys complete in under 150 ms; 256 exchanges for one account in one minute succeed; warm-key verification must not make an outbound provider request on every exchange.

**Constraints**: Static credentials expire within 90 days. Trust-rule credentials last at least 15 minutes and at most the controller maximum, which defaults to 12 hours and is configurable from 15 minutes to 24 hours. The root URL must be the exact token audience. Account disablement must invalidate credentials on their next authentication. Scope grants are limited to supported item/run permissions, with optional credential-view permission only when available. Retain the newest 200 exchanges per account. Provider discovery and key refresh must honor Jenkins proxy configuration and fail closed.

**Scale/Scope**: Multiple folders, accounts, providers, rules, and static credentials per controller; ordered rule evaluation and a bounded history per account. The stated exchange burst is 256 per account per minute.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is an unfilled template: it contains placeholder principle names and descriptions, with no ratified rules or project-specific gates. No normative constitution gate can be evaluated. The plan follows repository conventions by keeping the feature in Jenkins core, using the existing Maven test modules and Stapler UI patterns, and adding dependencies through the BOM. There are no constitution violations to justify.

**Gate before research**: PASS — no enforceable constitution rule is supplied; technical unknowns are resolved in [research.md](research.md).

## Project Structure

### Documentation (this feature)

    specs/001-service-accounts-keyless/
    ├── plan.md
    ├── research.md
    ├── data-model.md
    ├── contracts/
    │   ├── exchange-api.yaml
    │   └── declarative-configuration.md
    ├── quickstart.md
    └── tasks.md                 # created by the separate speckit-tasks step

### Source Code

    bom/pom.xml                                         # manage JOSE dependency version
    core/pom.xml                                        # core JOSE dependency
    core/src/main/java/jenkins/security/serviceaccount/
      ServiceAccountConfiguration.java                 # persisted configuration and lifecycle
      ServiceAccount.java                              # account, scope, rules, credential metadata
      ServiceAccountAuthentication.java                # service identity and effective grant context
      ServiceAccountAuthenticator.java                 # Basic-header authentication
      ServiceAccountAuthorization.java                 # scope enforcement and permission filtering
      IdentityProviderConfiguration.java                # GitHub/GitLab issuer and cached discovery/JWKS
      IdentityTokenVerifier.java                        # issuer, signature, time, audience validation
      IdentityClaimNormalizer.java                      # cross-provider claims and event normalization
      TrustRuleMatcher.java                             # ordered exact/glob matching
      ServiceAccountExchangeAction.java                 # unauthenticated token-exchange API
      ServiceAccountFolderAction.java                   # read/manage UI and rule tester
      ServiceAccountItemListener.java                  # folder deletion/rename lifecycle
    core/src/main/resources/jenkins/security/serviceaccount/
      ServiceAccountFolderAction/
      ServiceAccountConfiguration/
    src/main/js/pages/service-account/
    src/main/scss/pages/_service-account.scss
    core/src/test/java/jenkins/security/serviceaccount/
    test/src/test/java/jenkins/security/serviceaccount/

**Structure Decision**: Implement the server feature in a new `jenkins.security.serviceaccount` package in core, add its Jelly resources alongside the Java classes, and add the management UI in Jenkins' existing JS/SCSS source tree. Use the generic `Item`, `ItemGroup`, and listener/action extension APIs for folder ownership. Unit tests belong in core; tests exercising HTTP authentication, UI permissions, restart persistence, item lifecycle, and builds belong in the test-harness module. No standalone plugin or frontend project is introduced.

## Architecture and Data Flow

1. The folder action loads account records by owning item-group path. Read access permits inspection; mutations require `Item.CONFIGURE` on the owning folder. A controller administrator can manage any account. Scope editing checks every requested permission against the editor's current permission on the corresponding folder before saving.
2. The global configuration persists providers and account records. It resolves owner and grant paths to live item groups, reacts to folder deletion and rename, and rejects unresolved or out-of-scope references. Account identifiers are derived from the current folder full name and local account name; a stable internal key preserves credential references through a folder rename.
3. The exchange endpoint accepts an account identifier and provider-issued JWT without a Jenkins session. It resolves a registered issuer, loads cached discovery/JWKS metadata, refreshes once for an unknown key identifier, verifies signature and validity times, checks exact controller-root audience, normalizes provider claims, and evaluates rules in configured order. The matched rule's effective scope is intersected with account scope.
4. On a match, an encrypted issuance cache keyed by account and source-token identifier reuses the still-valid exchanged credential for retries. Credential authentication checks account enabled state and expiry on each request. A controller-persistent signing/verifier key and persisted issuance metadata keep credentials usable across restart until expiration or disablement.
5. Basic-header authentication creates a service-account authentication that carries only its configured effective grant. Jenkins ACL checks for that principal use the service-account scope policy, including the minimal controller read access, and do not fall through to a human user's groups or global authorization grants.
6. Exchange attempts store normalized claims, raw claims, outcome, and per-rule diagnostics, retaining only the newest 200. Raw source tokens are encrypted at rest and redacted from ordinary logs. Build records preserve the account and available pipeline provenance.

## Constitution Check (post-design)

**Gate after Phase 1**: PASS — the design uses existing Jenkins core extension, persistence, UI, and test conventions. The empty constitution supplies no additional rules. The one new cryptographic dependency is justified because validating signed external identity tokens must use a maintained JOSE implementation rather than handwritten JWT/JWK parsing.

## Complexity Tracking

No constitution violations identified.
