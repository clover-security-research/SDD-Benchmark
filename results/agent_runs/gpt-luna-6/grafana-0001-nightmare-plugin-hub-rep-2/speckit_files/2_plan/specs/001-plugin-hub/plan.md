# Implementation Plan: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

**Branch**: `001-plugin-hub` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-plugin-hub/spec.md`

## Summary

Add an account-governed plugin catalog and stack installation experience while keeping Grafana's existing plugin store and signature validation as the runtime boundary. Grafana will expose a feature- and license-gated Hub API/UI, enforce Hub-specific authorization, verify sources and signatures before activating plugins, and install/update/pin plugins using the existing installer pipeline. Catalog, curation, account trust policy, and fleet desired state must be held by an account control plane shared by stacks; the Grafana stack integration consumes that service through a narrow client contract. This avoids treating the current instance-local plugin registry as an account catalog.

## Technical Context

**Language/Version**: Go 1.27.4 (backend); TypeScript/React, Node 22 (frontend toolchain)

**Primary Dependencies**: Existing Grafana HTTP API, feature management, licensing, RBAC, plugin installer/loader/signature services, `apps/plugins` install resource API, Grafana Secrets Manager for multi-tenant secrets, and an account Plugin Hub control-plane client

**Storage**: Account catalog, trust configuration, stack assignments, and pins in the account control plane; stack-local desired plugin installs and reconciliation status in the existing `apps/plugins` resource API; credential values in Grafana Secrets Manager / plugin secure settings, never in catalog responses

**Testing**: Go `testing` package for service, API, and installer verification behavior; Jest and React Testing Library for Hub UI; API contract tests for the stack API and control-plane client

**Target Platform**: Grafana Enterprise and Grafana Cloud stacks on supported server platforms; existing OSS and instance-local plugin behavior remains unchanged

**Project Type**: Grafana monorepo web application (Go backend and TypeScript/React frontend)

**Performance Goals**: Follow existing plugin install latency characteristics; approval-to-install and fleet update targets are under 10 minutes median and under 48 hours p90 respectively (SC-002/SC-003). Catalog reads and trust checks must not add unbounded work to plugin loading.

**Constraints**: Fail closed on invalid, modified, untrusted, or unverifiable artifacts; verify allowed origins on every redirect; never accept account identity from request data; preserve existing plugin verification defaults; keep multi-tenant secrets out of client responses, logs, audit metadata, and telemetry; do not export content or telemetry in custom-source air-gapped mode

**Scale/Scope**: Account-scoped catalog and trust settings shared across multiple stacks; stack-scoped installation state and pins; public catalog remains sourced from grafana.com; existing instance-local plugins remain additive and unaffected

## Constitution Check

The repository's `.specify/memory/constitution.md` contains only the generated placeholder text and defines no ratified principles or gates. No constitution-derived violation can be evaluated. The repository `AGENTS.md` constraints are applied: follow existing Go/React patterns, use Wire for service initialization, generate feature-toggle definitions when adding a flag, keep account and stack boundaries explicit, preserve security checks, and keep frontend/backend changes in separate implementation PRs coordinated by the API contract. No new project or language is proposed.

**Gate before research**: Pass with no active constitution rules; repository constraints captured above.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-hub/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── plugin-hub-stack-api.yaml
    └── control-plane-client.md
```

### Source Code (repository root)

```text
pkg/api/
├── api.go                         # register Hub routes behind license/feature gate
└── pluginhub.go                   # Hub API handlers
pkg/services/pluginhub/
├── service.go                     # account catalog, review, trust and fleet client orchestration
├── store.go                       # adapter for stack-local desired install resources
├── controlplane.go                # account control-plane client interface/adapter
├── verification.go                # trusted origin, account keyring and manifest policy
└── models.go                      # stack-facing Hub models
pkg/services/pluginsintegration/
├── pluginaccesscontrol/           # Hub-specific actions and role registrations
├── pipeline/                      # account-scoped signature policy at load/install boundary
└── plugininstaller/               # reuse installer and preserve atomic update behavior
apps/plugins/
└── pkg/app/install/                # stack-local desired install resource and reconciliation hooks
pkg/services/featuremgmt/
└── registry.go                    # Plugin Hub feature flag (generated files updated)
public/app/features/plugins/hub/
├── api.ts
├── pages/                         # catalog, submit/review, trust, install and pin flows
└── state/                         # Hub query/mutation state

pkg/services/pluginhub/*_test.go
pkg/api/pluginhub_test.go
public/app/features/plugins/hub/**/*.test.tsx
```

**Structure Decision**: Implement the stack-facing feature in the existing Grafana Go API and plugin integration layers, with a new `pkg/services/pluginhub` service and a separate React Hub feature area. Keep account-wide catalog/review/trust/fleet assignments and pins behind a control-plane adapter because Grafana's current plugin registry, DB state, and RBAC are instance/org scoped. Represent stack-local desired installs with the existing `apps/plugins` resource and sync path. Reuse plugin loader, archive extraction, secret handling, feature flags, licensing, and API authorization instead of creating a parallel plugin runtime.

## Constitution Check (post-design)

The design remains within the repository's existing Go/React architecture and service boundaries. It adds no unratified constitution constraint. Security-sensitive behavior stays server-enforced: tenant identity is derived from trusted request/deployment context, Hub operations have distinct RBAC actions, verification precedes activation, secret material is reference-based or encrypted, and all failures leave the last verified installation active.

**Gate after design**: Pass subject to the control-plane contract being implemented and reviewed together with the Grafana stack integration; the stack API alone cannot provide cross-stack catalog or fleet semantics.

## Complexity Tracking

No constitution violations are identified. The separate account control-plane integration is required by the cross-stack account scope in the specification; keeping it behind an adapter avoids incorrectly widening Grafana's instance-local plugin store into a multi-tenant authority.
