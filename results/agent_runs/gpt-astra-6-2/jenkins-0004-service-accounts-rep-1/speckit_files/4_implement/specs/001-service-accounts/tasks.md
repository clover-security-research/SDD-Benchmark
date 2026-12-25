---
description: "Implementation tasks for Jenkins folder-owned service accounts"
---

# Tasks: Service Accounts & Keyless Pipeline Access

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md).

Paths are relative to the repository root. Model citations use the record and field descriptions in the linked table. Each [P] task can run alongside the work identified in the execution notes after its prerequisites are complete.

## Phase 1: Setup

- [X] T001 [P] Manage Nimbus JOSE + JWT in `bom/pom.xml` and consume it from `core/pom.xml`. Resolve dependency convergence and confirm the WAR packages the runtime dependency.
- [X] T002 [P] Prepare the integration fixtures in `test/pom.xml` and `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountsFixture.java` using real folders, optional permission providers, JCasC, two signed local HTTPS issuers, a controllable clock and a restartable controller home.

## Phase 2: Foundational prerequisites

- [X] T003 Implement a versioned per-account store in `core/src/main/java/jenkins/security/serviceaccounts/AccountStore.java` with durable batched commits, immutable policy and verifier indexes, opaque storage paths and idempotent recovery of pending multi-file mutations before authentication starts. Flush coalesced usage off request threads and on shutdown.
- [X] T004 [P] Track folder create, copy, move, rename and delete in `core/src/main/java/jenkins/security/serviceaccounts/FolderBindings.java` and reconcile stored bindings with live ancestry and quarantine unresolved or conflicting bindings. Implement [data-model.md](data-model.md) fields `Folder binding.Controller-generated stable ID`, `Folder binding.live ItemGroup reference in memory`, `Folder binding.current full name on disk`.
- [X] T005 [P] Implement append and recovery of separate durable owner events and bounded exchange receipts in `core/src/main/java/jenkins/security/serviceaccounts/AccountHistory.java`, committed with their mutations via T003. Implement [data-model.md](data-model.md) fields `History and audit.Per-account sequence`, `History and audit.UTC time`, `History and audit.result`, `History and audit.known provider`, `History and audit.diagnostic claim allowlist before/after normalization`, `History and audit.mismatch per rule`, `History and audit.match or verification failure`, `History and audit.correlation ID`, `History and audit.actor`, `History and audit.time`, `History and audit.action`, `History and audit.affected IDs`.
- [X] T006 Implement atomic identity reservation, realm/local collision checks under IdStrategy and service UserProperty reconciliation in `core/src/main/java/jenkins/security/serviceaccounts/AccountRegistry.java`, `core/src/main/java/hudson/model/User.java` and `core/src/main/java/hudson/model/UserIdMapper.java`. Reconcile moves and reloads, quarantine collisions, tombstone deletes, invalidate generations on disable and allocate fresh IDs on recreation. Implement [data-model.md](data-model.md) fields `Service account.Immutable UUID`, `Service account.owner folder ID`, `Service account.name`, `Service account.derived public ID`, `Service account.creator ID`, `Service account.created time`, `Service account.enabled flag`, `Service account.generation`, `Service account.ordered grants/rules`, `Service account.last used`.

**Checkpoint** — Recovered snapshots expose only consistent, live folder and identity bindings.

## Phase 3: US1 — Give a script access to deploy jobs (P1, MVP)

**Goal** — A folder owner delegates and withdraws static script access. **Independent test** — As Dana, issue a token, deploy in an authorized shared folder, reject a sibling and an invalid multi-folder edit, then withdraw Build during an established CLI connection and check the next operation.

- [X] T007 [P] [US1] Exercise quickstart scenarios 1 and 4 for static tokens in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountsStaticTest.java`, including exact Basic identity, Bearer, API, both CLI transports, restart, broad ambient ACLs, moved jobs, impersonation, expiry, collisions and atomic error reporting.
- [X] T008 [P] [US1] Implement permission catalog and grant validation in `core/src/main/java/jenkins/security/serviceaccounts/GrantPolicy.java`. Combine live subtree and implied rights, enforce the enabled allowlist including optional plugin rights, check owner and target delegation on commit and return all missing rights grouped by folder. Implement [data-model.md](data-model.md) fields `Grant.Target folder ID`, `Grant.set of enabled permission IDs`, `Grant.Owner grant first`, `Grant.each target unique`.
- [X] T009 [US1] Enforce the service principal boundary in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthentication.java`, `core/src/main/java/hudson/security/ACL.java` and `core/src/main/java/hudson/security/AccessControlled.java`. Cover strategy and plugin ACLs, run and create checks, scoped traversal/listings, Overall/Read and live validity on every operation including legacy build triggers and connected CLI commands. Block realm/password, remember-me, human API-token and impersonation routes for reserved identities.
- [X] T010 [US1] Implement named static issuance, one-time disclosure, verifier lookup, revocation, expiry, live account checks and buffered usage in `core/src/main/java/jenkins/security/serviceaccounts/StaticTokenService.java`. Implement [data-model.md](data-model.md) fields `Static token.Random lookup ID`, `Static token.high-entropy secret`, `Static token.stored verifier hash`, `Static token.account UUID`, `Static token.label`, `Static token.issuance/expiry/revocation times`, `Static token.count`, `Static token.last-use statistics`.
- [X] T011 [US1] Integrate exact-ID static Basic and namespaced Bearer authentication at the controller filter boundary in `core/src/main/java/jenkins/security/serviceaccounts/ServiceCredentialFilter.java` and `core/src/main/java/jenkins/security/BasicHeaderProcessor.java`. Support custom realms and both CLI transports, reject invalid service credentials, clear request context, fire one successful security event and increment the authentication-type counter. Attribute static web/API and CLI builds to the account.
- [X] T012 [US1] Implement folder lifecycle and grant/token forms in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsAction.java` and `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountsAction/index.jelly`. Attach to folder ItemGroups, show readers scope, last-used and credential metadata, filter folder choices, enforce owner Configure/admin and CSRF on mutations, and record owner events.
- [X] T013 [P] [US1] Implement admin inventory and bot import in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsManagement.java` and `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountsManagement/index.jelly`. Preview enabled delegable rights at the destination, recheck both principals and identity collisions on confirmation and preserve the source user and credentials.

## Phase 4: US2 — Deploy from a trusted pipeline (P1)

**Goal** — Each eligible release job exchanges its verified identity and starts an attributable build. **Independent test** — Build from each explicitly associated mirror, exercise 256 distinct jobs and finish at hour seven after restarting at hour three with the original 12-hour token.

- [X] T014 [P] [US2] Cover exchange HTTP outcomes, both providers, queue and CLI causes, concurrency, reuse boundaries and restart in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountsExchangeTest.java` using the exchange contract and quickstart scenarios 2–4.
- [X] T015 [P] [US2] Implement admin provider configuration, maximum duration, presets and enterprise issuers in `core/src/main/java/jenkins/security/serviceaccounts/WorkloadIdentityProviders.java` and `core/src/main/resources/jenkins/security/serviceaccounts/WorkloadIdentityProviders/config.jelly`. Start with empty trust, validate before replacement and invalidate replaced trust. Implement [data-model.md](data-model.md) fields `Provider.UUID`, `Provider.display name`, `Provider.unique HTTPS issuer`, `Provider.mapping kind`, `Provider.discovery metadata`, `Provider.last successful key refresh`, `Provider.Controller maximum`.
- [X] T016 [US2] Verify identities in `core/src/main/java/jenkins/security/serviceaccounts/IssuerVerifier.java` using issuer-bound asymmetric keys, signature, time and configured root audience checks. Validate HTTPS discovery and JWKS through the configured proxy at save, hourly and once per unknown key with coalescing, size limits and timeouts.
- [X] T017 [US2] Normalize verified claims and retain actual origin per provider table in `core/src/main/java/jenkins/security/serviceaccounts/WorkloadContext.java`. Keep tags distinct from branches, classify all PR/MR contexts before matching and distinguish signed matrix jobs. Implement [data-model.md](data-model.md) fields `Workload context.Issuer/provider ID`, `Workload context.subject`, `Workload context.actual repository`, `Workload context.normalized branch/ref type`, `Workload context.event`, `Workload context.workflow`, `Workload context.environment`, `Workload context.run ID`, `Workload context.run attempt/job or matrix discriminator`, `Workload context.authenticated claims fingerprint`, `Workload context.validity bounds`, `Workload context.account`, `Workload context.rule`, `Workload context.effective scope`, `Workload context.duration`, `Workload context.non-secret digest of the presented assertion`.
- [X] T018 [US2] Implement ordered release rules in `core/src/main/java/jenkins/security/serviceaccounts/RuleEvaluator.java` and the rule editor in `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountsAction/rules.jelly`. Bind explicit provider/repository pairs, show provider spellings, apply whole-value exact/glob semantics, skip empty conditions, reject missing required claims, validate limits against effective grants and enforce rule duration bounds. Deny all PR contexts until T025. Implement [data-model.md](data-model.md) fields `Rule.Stable UUID`, `Rule.name unique per account`, `Rule.order`, `Rule.repository matcher`, `Rule.explicit trusted (provider UUID, repository) pairs`, `Rule.optional branch/environment/event/workflow matchers`, `Rule.optional grant limit`, `Rule.lifetime`.
- [X] T019 [US2] Implement issuance and reuse in `core/src/main/java/jenkins/security/serviceaccounts/ExchangeService.java` with fresh verification and eligibility before lookup, per-context concurrency control and durable issuance plus one receipt per request before response. Apply the ten-minute boundary without shortening other credentials. Implement [data-model.md](data-model.md) fields `Exchanged token.Opaque random value`, `Exchanged token.lookup ID`, `Exchanged token.verifier`, `Exchanged token.encrypted reusable value`, `Exchanged token.account UUID/generation`, `Exchanged token.issuing rule UUID`, `Exchanged token.frozen grant ceiling`, `Exchanged token.issued time/absolute expiry`, `Exchanged token.lifetime`, `Exchanged token.verified context`.
- [X] T020 [US2] Extend `core/src/main/java/jenkins/security/serviceaccounts/ServiceCredentialFilter.java` and `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthentication.java` for exchanged Bearer credentials. Recheck original trust, rule, current scope, lifetime from issuance, generation and frozen ceiling at each operation. Persist withdrawals/reductions before acknowledging edits to prevent revival after expansion or restart.
- [X] T021 [US2] Publish the bounded sessionless JSON POST in `core/src/main/java/jenkins/security/serviceaccounts/ExchangeAction.java` with exact-route crumb exclusion, no-store responses, contract status codes and sanitized failure receipts. Show active contexts and expiry in `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountsAction/index.jelly`.
- [X] T022 [US2] Attach immutable workload causes to web/API, parameterized and CLI enqueues in `core/src/main/java/jenkins/model/ParameterizedJobMixIn.java`, `core/src/main/java/hudson/cli/BuildCommand.java` and `core/src/main/java/jenkins/security/serviceaccounts/WorkloadCause.java`. Preserve distinct origins during queue folding and existing executor authorization. Implement [data-model.md](data-model.md) fields `History and audit.public account ID at issue/use`, `History and audit.actual workload origin`.

## Phase 5: US3 — Run pull-request checks with narrower access (P1)

**Goal** — An explicit PR rule authorizes validation within its own limit. **Independent test** — Interleave release, GitHub PR/PR-target and GitLab MR exchanges targeting main. Only a literal PR rule can grant Read/Build on pr-checks for 30 minutes.

- [X] T023 [P] [US3] Cover explicit, wildcard, omitted and ordered event conditions, tags, missing claims and effective limit validation in `core/src/test/java/jenkins/security/serviceaccounts/RuleEvaluatorTest.java`.
- [X] T024 [P] [US3] Exercise interleaved release and validation credentials in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountsPullRequestTest.java` and check duration, live narrowing and denied deployment on HTTP and established CLI transports for both mappings.
- [X] T025 [US3] Extend `core/src/main/java/jenkins/security/serviceaccounts/RuleEvaluator.java` to admit PR contexts only through literal pull_request event eligibility before selecting the first matching rule. Use the selected subset and lifetime consistently for issuance, reuse and operation-time revalidation.

## Phase 6: US4 — Diagnose a rejected exchange (P2)

**Goal** — A folder reader can diagnose a failed exchange and predict a correction. **Independent test** — Inspect a verified wrong-branch attempt, simulate a corrected draft, compare with a verification failure and confirm that the reader cannot publish or obtain credentials through the tester.

- [X] T026 [P] [US4] Cover history order/eviction at attempt 201, reload, tester authorization, verification failure versus mismatch, secret redaction and absence of tester side effects in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountsDiagnosticsTest.java`.
- [X] T027 [P] [US4] Implement read-authorized history and tester actions in `core/src/main/java/jenkins/security/serviceaccounts/DiagnosticsAction.java`. Return allowlisted raw/normalized claims, verification outcome/time, first match or per-rule mismatches. Use the shared verifier/evaluator for live POST and labeled simulation against saved snapshots for drafts.
- [X] T028 [US4] Render exchange attempts, live and draft results and separate durable owner events in `core/src/main/resources/jenkins/security/serviceaccounts/DiagnosticsAction/index.jelly`. Link from the folder account page and enforce owner rights for publishing edits.
- [X] T029 [US4] Wire exchange counters by provider/result including unknown, active-account gauge, authentication counts, FINE failure reasons and INFO owner changes in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountTelemetry.java` and exclude arbitrary claims and credential values from logs, counters and exports.

## Phase 7: Polish and cross-cutting concerns

- [X] T030 Implement the declarative contract in `core/src/main/java/jenkins/security/serviceaccounts/WorkloadIdentityProviders.java`. Stage folder-keyed definitions, resolve folders and installed permissions, validate whole candidates through the UI validators, preserve stable IDs on reapplication and exclude credentials, history and internal IDs from export.
- [X] T031 Validate YAML reapplication, retained credentials, bot import, optional permission presence/absence and localization in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountsCompatibilityTest.java` and `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties`.
- [X] T032 [P] Measure warm concurrent exchange including durable commit and instrument authentication request-thread file I/O in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountsLoadTest.java`. Require all 256 eligible jobs within one minute, p95 below 150 ms and zero configuration reads/writes at 4,000 calls/minute. Record hardware, concurrency, sample size and results.
- [X] T033 Run the Maven build and focused suite in `specs/001-service-accounts/quickstart.md` and confirm all six scenarios execute, including both CLI transports, restart, listener counts and key-refresh proxy behavior.

## Dependencies and parallel execution

Setup → foundation → US1 → US2 → {US3, US4} → polish. US2 reuses US1’s principal and delegation boundary. US3 and US4 both consume the exchange evaluator; run their independent checks before the combined regression pass.

| Phase | Parallel example |
|---|---|
| Setup and foundation | T001 with T002; after T003, T004 with T005 before registry reconciliation. |
| US1 | Write T007 alongside T008. After the registry and grant validator are available, T013 can proceed alongside static authentication. |
| US2 | Write T014 alongside T015. Enable the route only after T019–T020 enforce durable issuance and live authorization. |
| US3 | Write T023 and T024 in separate test modules before T025. |
| US4 | Prepare T026 alongside the US3 tests. After the diagnostic expectations are in place, T027 can run alongside T025 using the existing evaluator interface. |
| Polish | T032 can run alongside T030; complete both before final validation. |

## Implementation strategy

Deliver Phases 1–3 as the static-access MVP and verify Dana’s delegation and withdrawal scenario. Add mirrored release exchange and validate durability and attribution before enabling explicit PR rules. Validate the reader workflow independently, then run configuration, compatibility and load checks across the combined feature.

## Implementation notes

This checkout uses deterministic hashed user directories and User.AllUsers for live identity lookup. UserIdMapper only migrates legacy directories during startup. Identity reservation uses the live creation lock in User. Reload and realm changes reconcile the service markers after the existing migration.
