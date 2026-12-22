# Shared Build Links research

## Holder routing and rendering

- **Decision** — Use a narrow Stapler `UnprotectedRootAction` with explicit holder handlers. Extend `ResourceDomainFilter` for the canonical share route family and existing static assets. Check the effective policy and requested section before producing any response. Render holder-specific Jelly templates and JSON projections with no general-purpose Run or Job export. Use private, no-store responses, no-referrer policy and same-origin assets.
- **Rationale** — The resource origin currently admits static resources only. A dedicated route supports signed-out access on either configured origin and keeps the normal Jenkins permission checks on management surfaces. Render finished output from build-scoped data, incrementally read logs, and avoid buffering per-link copies.
- **Alternatives considered** — Normal build pages require broad controller navigation permissions. Whole-page caching would duplicate content and require invalidation on policy and lifecycle changes.

## Persistence and lifecycle

- **Decision** — Use Jenkins-home XML records with atomic replacement based on `XmlFile`, indexed by token digest, build and creator. Use `ItemListener.onLocationChanged` and delete listeners for persistent locator changes, with startup reconciliation. Record a monotonic expiry ceiling per issuance or extension. Persist a lowered limit and its effect before serving under the new policy. Serialize record mutations and reconcile any interrupted policy update at startup.
- **Rationale** — Jenkins already persists controller configuration locally. Full names are mutable, and a ceiling retained with each record prevents a subsequent limit increase from reviving access. Explicit extension creates a new expiry window.
- **Alternatives considered** — External databases add deployment requirements. Stateless tokens cannot carry mutable revocation, usage or retry state.

## Build data and optional integrations

- **Decision** — Use Run metadata and existing annotated console APIs with a holder-safe HTML projection preserving masking. Use recorded `Cause.UpstreamCause` relationships and a reverse lookup of recorded direct edges, maintained on run load/start/delete and reconciled at startup. Integrate Tests, Pipeline and Mailer behind narrow optional adapters using the existing plugin extension model. Recursively walk recorded upstream edges with visited identities and filter related targets by scope policy. Maintain bounded traversal work per response and support continuation when needed.
- **Rationale** — Trigger configuration describes what may run, while recorded causes describe what did run. Core can expose stable capabilities across job types without requiring optional plugins. Preserve historical recorded upstream edges where the source supports them.
- **Alternatives considered** — Dependency graph alone cannot identify the exact downstream run. Mandatory plugin dependencies would prevent operation on minimal controllers.

## Downloads and queueing

- **Decision** — Stream via the build's `ArtifactManager.root()` and `VirtualFile`. Keep durable normalized delivered-byte intervals per transfer. Bind a transfer identifier to the link and exact artifact version, reserve a slot per active stream, merge successful coverage under the record lock, and commit consumption when full coverage is reached. Use a server-issued resume identifier carried by the download URL. Track server-observed writes and flush outcomes.
- **Rationale** — A browser's receipt cannot be proven by HTTP alone. Server-observed completion provides a testable boundary and interval coverage handles resumptions without counting a tail-only request. Artifact manager integrations need streaming through the accounting layer for limited links.
- **Alternatives considered** — Counting requests or final ranges breaks resumption. Redirecting to storage bypasses accounting.
- **Decision** — Schedule with `ParameterizedJobMixIn.scheduleBuild2`, `ParametersAction` and `CauseAction`; give each accepted submission an opaque interaction handle and let normal queue authentication govern build execution.
- **Rationale** — A link grants only the explicit scheduling action. The original creator's account can disappear, and the executor identity belongs to Jenkins queue policy.
- **Alternatives considered** — Replaying the creator's authentication would make link lifetime dependent on their account.

## Delivery and rollout

- **Decision** — Persist an outbox driven by `RunListener` and periodic work. Use per-provider card formatting over one policy-checked outbound transport, with redirects checked hop by hop and a 30-second chat deadline. Use Jenkins secret storage for delivery credentials and separately protected recent destinations. Use `UsageStatistics` opt-in for aggregate weekly counters. Persist whether rollout enablement came from setup or an explicit admin selection.
- **Rationale** — Controller restarts must preserve retry deadlines and new-install defaults must be distinguishable from upgrades. Outbound retries have at-least-once semantics when a provider accepts a send before the controller can persist the outcome.
- **Alternatives considered** — In-memory timers lose work at restart. Version-only defaults silently enable existing controllers.
