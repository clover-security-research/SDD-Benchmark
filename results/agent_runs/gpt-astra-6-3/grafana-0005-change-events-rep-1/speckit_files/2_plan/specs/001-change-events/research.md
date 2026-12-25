# Phase 0 research

The constitution contains template examples only. Initial review passed against repository guidance. The following decisions resolve the design choices left by the specification.

## Admission and ownership

- **Decision** Use Go HTTP handlers and a shared SQL-backed domain service for UI, API, provisioning and Terraform. Serialize admission and lifecycle changes on source version, and quota changes on owner. Issue a separate random Argo URL capability on the common endpoint.
- **Rationale** A source type supplies setup defaults while each request selects its verifier. A public identifier is visible to annotation readers. Durable grants survive creator departure.
- **Alternatives considered** User sessions exclude native webhooks. Membership alone gives excessive rights. In-memory queues lose acknowledged work on restart.

## Publication and retention

- **Decision** Use single-item Save with a transaction-aware SQL adapter. In pkg/services/annotations/annotationsimpl/xorm_store.go batch insertion cannot reliably return individual IDs. Review composite_store.go writer routing and use an idempotent outbox for secondary writes.
- **Rationale** Local annotation ID connects search, retention and detail. SQL can commit tags, marker and publication together. External stores need a stable event key and confirmation before retry.
- **Alternatives considered** Tag lookup before insert races concurrent workers. Dashboard copies break org discovery. Raw data in annotation Data bypasses source permissions.

## Notification state

- **Decision** Integrate pkg/services/ngalert/notifier/silence_svc.go with a grant-scoped system requester. Persist returned IDs and reconcile actual state after ambiguous writes using a stable system creator value.
- **Rationale** multiorg_alertmanager.go can acknowledge before durable persistence. Service checks preserve limits and permissions. An application window records intent across failures.
- **Alternatives considered** Blind creates duplicate silences. A separate notification filter loses ordinary Silences visibility.

## Secrets and repository access

- **Decision** Abstract protected storage behind org-scoped references using Grafana Secrets Manager for multi-tenant deployments. For legacy SQL use pkg/services/secrets envelope encryption before transactions and register re-encryption migrators. Stage new references before version swaps and collect orphaned versions.
- **Rationale** secrets.go warns of transaction locks. Separate immutable credential versions also partition cached results. Share enriched fields only with explicitly approved event recipients and disclose this on setup.
- **Alternatives considered** A global revision cache leaks private metadata. Provider calls during admission consume the acknowledgement budget.

## Presentation and delivery

- **Decision** Use the maintained dashboardNewLayouts scene path and existing serialization/annotations.ts, a shared React drawer and RTK Query. Derive automatic layers at runtime and persist explicit choices. Coordinate external Terraform and Enterprise releases through versioned fixtures.
- **Rationale** Runtime links can change without editing dashboards. This checkout cannot independently ship external integrations.
- **Alternatives considered** Rewriting saved dashboards creates unrelated revisions. Separate surface queries risk inconsistent filter semantics.
