# Implementation Plan: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

**Branch**: `001-plugin-hub` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-plugin-hub/spec.md`

## Summary

Add an account-governed private plugin catalog, review workflow, and stack installation flow while keeping public plugins on Grafana's existing catalog and trust path. Treat the account catalog, trusted-key administration, audit history, and multi-stack rollout coordinator as Cloud/Enterprise control-plane capabilities outside this Grafana checkout. In this repository, add the stack-side integration and authorization API, extend the existing plugin admin UI, and route private artifacts through Grafana's plugin installer and signature-validation pipeline. A private plugin must be staged and verified against an account-trusted key and permitted origin before it can be promoted to the normal plugin runtime. Reuse Grafana's encrypted plugin settings for shared configuration and never return secret values from preview or read APIs.

## Technical Context

**Language/Version**: Go 1.27.4 (`go.mod`); TypeScript/React with Node.js >=22 <27 (`package.json`).

**Primary Dependencies**: Existing Grafana HTTP APIs and access control, SQL store, Wire dependency injection, feature-management/entitlement checks, `pkg/plugins/manager` installer and signature pipeline, `pkg/services/pluginsintegration` settings and install sync, and React/Redux Toolkit frontend patterns.

**Storage**: Account catalog, approval records, trust configuration, audit events, and fleet desired state live in the Cloud/Enterprise control plane's durable store and artifact store. The Grafana stack stores existing per-org plugin settings and installation resources using its SQL store and existing secret encryption service. Do not replicate account catalog records into each stack's SQL database as an independent source of truth.

**Testing**: Go unit and service/API tests following package conventions; frontend React Testing Library/Jest tests; integration coverage for access control, signature and file-integrity rejection, secrets redaction, and stack reconciliation. Use Cloud/Enterprise control-plane contract tests for the cross-service boundary.

**Target Platform**: Eligible Enterprise and Grafana Cloud stacks with Plugin Hub enabled; public Grafana plugin installation remains supported through its current catalog and trust policy.

**Project Type**: Grafana monorepo web application with Go backend services and TypeScript/React frontend, integrated with an external account control plane.

**Performance Goals**: Meet the spec's median approval-to-install goal of under 10 minutes and p90 unpinned update-lag goal of under 48 hours. No request-latency or catalog-size targets are specified; set and measure those with the owning Cloud/Enterprise service before launch.

**Constraints**: Enforce account and stack authorization on the server; preserve existing plugin runtime/signature behavior; reject modified, invalid, untrusted, or unapproved artifacts before loading; allow only account-registered artifact hosts; reuse encrypted secure settings without exposing their values; retry interrupted stack rollouts without reporting false success; honor air-gapped operation without external telemetry or artifact traffic.

**Scale/Scope**: One account may have multiple stacks, keys, hosts, plugin identities and approved versions, shared templates, and per-stack install/pin state. A Grafana stack has one effective plugin runtime and plugin filesystem, so the account-to-stack binding and trust policy must be resolved at stack scope, not inferred from the currently logged-in Grafana org.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` contains only unfilled template placeholders and does not define ratified project principles or gates. The repository's supplied `AGENTS.md` guidance applies: use local Go/TypeScript patterns, keep changes focused, preserve security boundaries, and use existing test conventions. The proposed design reuses the plugin manager and secrets services, places cross-stack state in its owning control plane, and keeps authorization server-side. No constitution gate violation is identified.

**Post-design gate**: Pass. The design keeps account-wide catalog and fleet responsibilities outside the stack process, fails closed on untrusted plugin artifacts, and makes Grafana's stack adapter the boundary for the existing runtime. The account control-plane API and identity mapping are explicit integration contracts rather than inferred from Grafana org IDs.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-hub/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── plugin-hub-stack-api.yaml
└── tasks.md              # Phase 2 output; not created by this plan
```

### Source Code (repository root)

```text
pkg/api/
├── api.go                              # Register Plugin Hub stack routes
└── pluginhub.go                        # Account-service proxy and stack actions

pkg/services/pluginhub/                 # New stack-side service, client, DTOs, auth and status mapping
pkg/services/pluginsintegration/
├── plugininstaller/                    # Existing normal install lifecycle; add verified private-source handoff
├── pluginsettings/                     # Existing encrypted shared-setting persistence
└── pluginhub/                          # New account desired-state sync/reconcile adapter

pkg/plugins/manager/
├── installer.go                        # Existing extraction, staging, replacement and loading lifecycle
└── signature/                          # Existing manifest, key retrieval and validation seams

public/app/features/plugins/admin/
├── api.ts                               # Hub catalog/review/config-preview requests
├── pages/                               # Existing browse/details; add curator and trust-management flows
├── state/                               # Existing frontend state patterns
└── types.ts                             # Hub DTOs and state
```

The account control-plane implementation is not present in this checkout. Its catalog database, artifact object store, account-level role model, audit log, and multi-stack scheduler are owned by the Cloud/Enterprise service. The contract in `contracts/plugin-hub-stack-api.yaml` defines the Grafana-side API boundary to that authority. Keep new stack code in the existing `pkg/api`, `pkg/services`, and `public/app/features/plugins/admin` areas; do not add a second plugin installer or bypass the existing loader.

**Structure Decision**: Use Grafana's existing Go API/service and plugin-manager layers for stack integration and its existing plugin-admin feature for UI. Add a narrow `pkg/services/pluginhub` adapter and a plugin-integration reconciler. Keep account-wide records and rollout scheduling in the external control plane, which owns that scope and is not represented by this repository's org-scoped stores.

## Complexity Tracking

No constitution violations require justification.
