# Implementation Plan for Service Accounts & Keyless Pipeline Access

**Feature** `001-service-accounts-keyless` · **Checkout** detached at `013d202165` · **Date** 2026-12-09 · [Specification](spec.md)

## Summary

Add folder-owned service principals to Jenkins core with static API tokens and OIDC exchange. Both authenticate through the existing HTTP and CLI entry points and authorize against an in-memory snapshot of durable scope and revocation state. Use the same verified-claim evaluator for exchange and diagnostics. Keep queue execution authorization on the existing Jenkins path.

## Technical Context

| Area | Design |
| --- | --- |
| Languages and build | Java 21 baseline, Maven reactor, Stapler, Jelly and localized resource bundles. CI also exercises Java 25. |
| Dependencies | Spring Security, Jenkins ACLs, Stapler, proxy-aware Java HTTP client and a maintained JOSE library managed in Maven. Folders, Credentials, Pipeline Replay and JCasC use existing plugin boundaries. |
| Storage | Versioned controller-local XML, atomically committed per-account credential and revocation state, in-memory request indexes and deferred usage updates. |
| Tests | Unit tests in `core/src/test/java`, Jenkins test harness in `test/src/test/java`, existing CLI client for transport coverage. |
| Platform | Existing Jenkins controller WAR and CLI JAR on supported controller platforms. |
| Performance | Measure exchange through HTTP with warm keys, under 150 ms p95 and all 256 eligible callers receiving usable credentials within one minute. |
| Scale and constraints | One reuse candidate per account, earlier valid credentials retained, 200 exchange attempts per account, no controller or user configuration file I/O during credential authentication, zero issuers by default. |

## Constitution Check

**Before research.** `.specify/memory/constitution.md` contains template placeholders and supplies no adopted gates. The specification and repository conventions govern the design.

**After design.** The design stays within the existing Maven modules, preserves human ACL and queue execution paths, defines optional-plugin compatibility checks and includes explicit validation for restart, revocation, concurrency and both CLI transports. No constitution violations identified.

## Project Structure

| Path | Planned work |
| --- | --- |
| `core/src/main/java/jenkins/security/serviceaccounts/` | Registry, issuer configuration and verification, token lifecycle, rule evaluation, scoped principal, audit and diagnostics. |
| `core/src/main/java/hudson/security/`, `core/src/main/java/jenkins/security/` | Authentication chain, crumb exemption and target-aware authorization integration. |
| `core/src/main/java/hudson/model/`, `core/src/main/java/jenkins/model/` | Item and run authorization, folder lifecycle and queue attribution. |
| `core/src/main/java/hudson/cli/` | Command-boundary revalidation using existing transport authentication. |
| `core/src/main/resources/jenkins/security/serviceaccounts/` | Jelly pages and localization for account administration, diagnostics and issuer configuration. |
| `core/src/test/java/`, `test/src/test/java/` | Domain tests and real-controller integration through JenkinsRule and RestartableJenkinsRule. |

## Design sequence

1. Establish stable account, folder and grant identities, atomic persistence and permission evaluation. Validate folder lifecycle, scoped lookups, permissions and optional-plugin ACL behavior before exposing credential issuance. Add owner management, static tokens and management views (FR-001–004, FR-010–012, FR-014).
2. Register issuers in Security, resolve discovery and cache keys, normalize claims and implement ordered rules. Add transactional exchange, restart recovery and immediate revocation (FR-005–011).
3. Add safe diagnostics, audit, metrics, build attribution and read-only views. Complete declarative configuration and administrator import (FR-012–016).
4. Validate the security and rollout matrix in the [quickstart](quickstart.md). Release defaults are enabled with an empty issuer list and a 12-hour controller cap. Use the specification's weekly and LTS targets for release planning.

Design artifacts include [research](research.md), the [data model](data-model.md) and the [interface contract](contracts/service-accounts.md).
