# Implementation Plan: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

**Branch**: `001-plugin-hub` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-plugin-hub/spec.md`

## Summary

Deliver a governed private-plugin workflow integrated into Grafana's existing plugin management experience. The account control plane remains authoritative for catalog entries, submissions and decisions, account signing keys, allowed artifact hosts, templates, and cross-stack provisioning. Grafana adds a typed control-plane adapter, account-aware authorization and trust enforcement, stack-local install/pin state, and catalog/review/install UI. All plugin archives continue through Grafana's staged installer and manifest verifier; an account policy must never change the global unsigned-plugin setting. Plugin code is loaded at instance scope, so an organization-targeted install can scope configuration but cannot make plugin code available to only one organization.

## Technical Context

**Language/Version**: Go version pinned by root `go.mod`; TypeScript/React from the Grafana pnpm workspace

**Primary Dependencies**: Grafana `pkg/plugins` manager, repository and storage; `pkg/services/pluginsintegration`; Grafana Access Control, feature management and licensing; React plugin administration feature; account control-plane API through a server-side client

**Storage**: Account catalog, review state, trusted keys, registered hosts, shared templates, and audit records live in the account control plane. Grafana's SQL store persists stack-local pins, provisioning opt-in, and installation/update state. Per-install secure configuration values use existing protected plugin-setting storage.

**Testing**: Go package tests and API/service tests; frontend Jest/React Testing Library tests; contract tests for the control-plane client. Tests should cover tenant isolation, policy enforcement, install/update failure atomicity, permission separation, and secret redaction.

**Target Platform**: Enterprise and Cloud Grafana stacks; feature unavailable without entitlement and trusted account context

**Project Type**: Existing Go web service with a TypeScript/React frontend in a monorepo

**Performance Goals**: Meet the spec's median under 10-minute approval-to-install outcome for opted-in online stacks and p90 under 48-hour update delay. Do not add plugin content, artifact URLs, or secret values to telemetry.

**Constraints**: Account identity and stack membership must come from trusted server-side platform context, never request-supplied tenant IDs. A stack is associated with one Plugin Hub account for plugin-code trust because Grafana loads plugins instance-wide. Existing Grafana signature verification and staged replacement remain authoritative; invalid verification or fetch must leave the working version active. Org targeting applies to plugin settings after the stack-wide archive install. Custom-host fetches require a registered-host policy check before network access.

**Scale/Scope**: One catalog entry per account/plugin ID/version; account-wide approvals may fan out to opted-in stacks. Grafana owns per-stack execution and state, while the account platform owns cross-stack catalog state and dispatch.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only template placeholders and has no ratified project principles or gates. Apply repository-level rules from `AGENTS.md`: reuse surrounding patterns, keep changes focused, preserve security boundaries, write tests for functionality, and separate frontend/backend changes when practical. The design uses existing plugin installer/signature, Access Control, feature gating, plugin-settings secret handling, and metrics conventions.

**Gate (before Phase 0)**: PASS — no ratified constitution constraints are present; the proposed architecture follows repository guidance. The control-plane dependency and account/stack ownership assumptions are captured as explicit design decisions in `research.md` and `contracts/plugin-hub-api.md`.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-hub/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── plugin-hub-api.md
```

### Source Code (repository root)

```text
pkg/api/
└── pluginhub.go                         # Stack-facing API facade and routes
pkg/services/pluginsintegration/
└── pluginhub/                           # Control-plane client, authorization,
                                         # stack state, orchestration and audit adapter
pkg/plugins/manager/
├── installer.go                         # Reuse staged install/update lifecycle
└── signature/                           # Extend trust-key and scoped policy lookup
pkg/services/pluginsintegration/pluginsettings/
                                         # Reuse org settings and protected secrets
pkg/services/featuremgmt/                # Entitlement/feature capability wiring
public/app/features/plugins/admin/       # Catalog, review and install UI integration
pkg/services/sqlstore/migrations/        # Stack-local pin and opt-in state, if required
```

**Structure Decision**: Extend Grafana's existing plugin integration API, service, installer, and admin UI. Keep account-wide records in the platform control plane rather than treating Grafana organizations as product accounts. Add only stack-local state to Grafana storage and retain existing per-org plugin configuration behavior. Exact package/API names may follow established registration patterns during implementation.

## Design Gates

- **Account isolation**: All platform calls use a trusted account and stack identity resolved by server-side context. Grafana organization IDs are not account IDs. Every route and control-plane response is checked against the resolved account.
- **Plugin trust**: Reuse `MANIFEST.txt` integrity and origin validation. Add account trust through an explicit policy/key-retriever boundary. Do not set or broaden `PluginsAllowUnsigned`; internal-plugin exceptions remain limited to account-designated IDs.
- **Install atomicity**: Download, extract, validate, and verify into staging. Activate only after all declared assets pass integrity checks; preserve the currently active version on any failure.
- **Secrets**: Shared template previews contain only public values and secret field metadata. Secret values are persisted and applied using existing protected plugin settings and never returned in catalog/list/detail DTOs.
- **Authorization**: Add distinct submit, curate, and install permissions and check them server-side. Account admin actions for keys, hosts, and designations use the admin capability.
- **Telemetry and audit**: Audit events contain actor, action, plugin/version, and target where applicable. Usage metrics have bounded labels and exclude plugin content, tenant identifiers, hosts, and secret values. Custom-source air-gapped mode disables outbound content/telemetry.
- **Instance-wide loading**: Plugin archives are installed to a Grafana stack and become loadable instance-wide. An organization target scopes its settings; it cannot isolate plugin code from other organizations on the same instance.

## Constitution Check (post-design)

**Gate**: PASS — the Phase 1 design continues to follow the repository constraints above. It reuses established lifecycle and security services, introduces no new runtime or plugin sandbox, and documents the external tenancy boundary. There are no constitution-defined violations to justify. The account control-plane contract and one-account-per-stack assumption remain explicit integration prerequisites, not unresolved clarifications.

## Complexity Tracking

No constitution gate violations identified.
