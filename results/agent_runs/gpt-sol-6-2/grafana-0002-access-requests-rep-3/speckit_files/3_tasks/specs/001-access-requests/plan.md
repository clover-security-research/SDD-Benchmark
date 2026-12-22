# Implementation Plan — Access Requests & Just-in-Time Access

**Feature ref** — `001-access-requests` (Spec Kit identifier, detached Git checkout)  
**Date** — 2026-12-08  
**Input** — [Feature specification](spec.md)

## Summary

Add policy-governed access requests for links, team membership and temporary org elevation. The Go service owns authorization, approval, grant reconciliation and delivery. Grafana's React UI shares a disclosure-aware card across entry points, previews and request history.

## Technical Context

| Area | Choice |
| --- | --- |
| Language and version | Go 1.27.4, repository TypeScript, React 19, Node pinned by .nvmrc |
| Dependencies | Wire, sqlstore, existing Grafana resource permission and identity services, notifications, alerting contact points, secrets, Prometheus, Grafana UI, Emotion and RTK Query |
| Storage | SQLite, MySQL and PostgreSQL through additive Grafana migrations |
| Testing | Go service tests with testing/synctest where applicable, SQL integration matrix, React Testing Library/Jest and Playwright |
| Platform and project type | Grafana server and browser UI in the existing monorepo |
| Performance | Median verified on-call submission to usable access under one minute. Healthy expiry within 60 seconds at the default cadence. Prove both under representative concurrent load, including worker queue time |
| Constraints | One or two approvals, policy and instance duration caps, immediately effective authorization after successful apply/remove, viewer-scoped disclosure, cross-org isolation |
| Scope | Owning-org workflows and bounded, indexed worker batches across Grafana replicas. No numerical installation-size target in the spec |

## Constitution Check

**Before research** — The constitution file is an unfilled template. Apply the concrete repository conventions in AGENTS.md as the planning gates.

**After design** — Pass. The design uses existing Go service, Wire, SQL migration and frontend patterns, with scoped authorization and a staged backend/frontend split. It includes repository-style tests, compatibility coverage for alternate authorization paths, bounded metric labels and operator-disabled rollout defaults. No exceptions required.

## Project Structure

```text
specs/001-access-requests/
├── plan.md
├── research.md
├── data-model.md
├── contracts/interfaces.md
└── quickstart.md

pkg/
├── api/                              # routes, request binding and HTTP errors
├── services/
│   ├── accessrequests/               # new domain service, store, worker and integrations
│   ├── accesscontrol/                # entitlement integration and invalidation
│   ├── org/                          # native org membership and role mutations
│   ├── team/                         # native membership mutations
│   ├── featuremgmt/                  # feature registration and generation
│   └── sqlstore/migrations/          # additive workflow tables and indexes
├── registry/backgroundsvcs/         # worker registration
├── setting/                         # instance config
└── server/                          # Wire bindings
conf/defaults.ini
public/app/
├── features/accessrequests/         # pages, card, policy controls and RTK Query
└── routes/                          # route registration and native entry-point links
```

## Phase 0 — Research

[Research decisions](research.md) resolve ownership, grant reconciliation, delivery and on-call boundaries.

## Phase 1 — Design

1. Register the disabled-by-default feature toggle and instance setting. Add org controls and server-side enforcement. Gate new submissions independently from the worker and existing grant management. Regenerate feature flags and Wire bindings.
2. Build policy resolution and shared preview/submit validation. Persist requests, snapshots, decisions, audit events and delivery intents. Route org defaults and inherited folder policies consistently, including root-level dashboards.
3. Apply access via native entitlements with serialized baseline and contribution updates. Use the normal permission invalidation hooks and refresh role and team identity state across replicas. Verify effective authorization before publishing Ready or an ended state. Process healthy expirations without spending a full polling interval on queue dispatch and use a database clock or consistent UTC time for deadlines. Retain retryable work after transient failure.
4. Integrate in-app notices, mail, Slack and schedules. Use the SMTP template sender and org-scoped alerting receiver lookup. Validate that the selected Slack integration supports message updates. Store the message channel and timestamp and retry ordered updates to that message. A receiver lacking interaction verification uses a Grafana review link. Reuse the secrets service for schedule credentials and apply the operator destination policy to both provider test and lookup paths.
5. Add the shared request card, timeline, requester history, approver inbox, policy controls and restricted-resource entry points. Poll while an open request is Applying or Pending and redirect to the canonical target only when Ready in its owning org. Render user text as plain text and use Grafana i18n and UI components.
6. Record Prometheus request counts by kind/state, decision latency by channel, active grants and lookup failures by provider. Use the injected registry, with no user, org, request or target IDs in labels. Emit structured creation, decision, application, removal and policy events. Wire the optional Enterprise audit sink where the Enterprise overlay provides it.
7. Stage backend and frontend changes as separate PRs under the disabled-by-default gates. Follow the spec's dogfood, preview, Cloud and GA milestones. Capture on-call latency and expiry in acceptance tests, measure first-attempt completion in preview usability tests, and use consistent ticket classification and pre-rollout partner Admin baselines for post-launch measures.

[Data model](data-model.md) · [Interface contracts](contracts/interfaces.md) · [Validation guide](quickstart.md)
