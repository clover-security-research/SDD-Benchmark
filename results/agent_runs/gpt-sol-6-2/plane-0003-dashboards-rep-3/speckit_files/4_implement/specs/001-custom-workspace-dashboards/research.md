# Dashboard Research and Decisions

## Workspace UI

**Decision** — Use React Router workspace routes, a MobX dashboard store, Propel controls, Recharts and the existing Atlaskit drag-and-drop dependency. Keep personal filters in per-user client state keyed by workspace and board. Use distinct saved-default actions. Use Plane analytics as the reference for charts, pickers and filters.

**Rationale** — `apps/web/package.json` and `apps/web/components/analytics/` already support the required chart and interaction patterns. CSS Grid can represent the persisted coordinates, with validated resize handles and keyboard move/resize controls.

**Alternatives considered** — A separate dashboard frontend or an additional grid framework would introduce another routing and interaction model.

## Scope, filters and metric semantics

**Decision** — Use active project membership and existing issue visibility rules. Require both current owner project eligibility and current viewer access for Plane data. Use saved defaults until a viewer overrides a filter, then intersect active dashboard and widget filters. Define cycle progress as completed eligible items divided by eligible cycle items, with an empty denominator rendered as unavailable. Bucket calendar dates in the dashboard reporting timezone, defaulting to UTC. Define multivalue buckets independently and count each item once per bucket.

**Rationale** — `apps/api/plane/app/views/analytic/project_analytics.py` and its workspace project-scope contract test anchor scope handling. Restricting owner project eligibility makes retained selections safe after owner changes. When an owner departs, use the previously accepted configuration intersected with viewer permissions for in-app reads, and suspend owner-scoped surfaces.

**Alternatives considered** — Viewer-only permission checks for owner-scoped delivery and unrestricted configuration replay would violate delivery or copy requirements. Keep metric semantics explicit rather than inheriting different chart-specific denominators.

## Result reuse and revocation

**Decision** — Check live authenticated access before evaluating result keys. Use normalized filters, sorted effective scope and applicable visibility/revision inputs, widget configuration revision and audience in the cache identity. Share only when the complete effective visibility is equivalent. Warm owner-saved projections in bounded batches. Use a Redis publication gate containing current publication, owner-scope and policy generations, backed by durable state. Run every public action through the gate before returning a projection.

**Rationale** — Equivalent scopes can reuse work at peak while membership and policy changes take effect on the next request. Serialize relevant state changes and projection publication per affected scope. Close the public gate before a revoking write can commit, rebuild after commit from current state and discard jobs with stale generations. Missing gates and cache failures deny anonymous content until reconciliation. Keep revocable responses outside shared HTTP caches.

**Alternatives considered** — TTL-only revocation leaves a stale-read window. Primary DB lookup on each embed would miss SC-003. Owner-only cache keys cannot represent viewer access.

## External metrics

**Decision** — Centralize destination authorization and transport in a bounded background fetch service using the existing `apps/api/plane/utils/url_security.py` primitives, with workspace-scoped approval available on self-managed deployments and a current policy check before metric results are served. Store header secrets encrypted using the deployment's managed secret configuration. Return an allowlisted, sanitized diagnostic and a bounded sanitized preview for editors. Changes to source identity invalidate prior samples. Copies of authenticated sources require new credentials.

**Rationale** — A single fetch path can enforce destination checks at each connection and redirect, block loopback and management endpoints, prevent credentials from crossing their authorized destination, and enforce a ten-second overall deadline and 1 MB response cap. Reads use stored samples and do not wait on the upstream service.

**Alternatives considered** — Browser fetches expose credentials and depend on CORS. Synchronous fetches make dashboard latency depend on upstream availability. Raw response previews would expose sensitive content.

## Scheduling and rendering

**Decision** — Use a periodic Celery dispatcher with indexed due times and a durable occurrence/outbox record. Use IANA zones via Python zoneinfo, skip absent monthly dates, advance through local-time gaps within the day and use the first occurrence of an ambiguous local time. Generate a single immutable snapshot per trigger and render PNGs using the existing server plotting stack in `apps/api/plane/utils/analytics_plot.py`. Use independent recipient deliveries and tokenized unsubscribe.

**Rationale** — A unique occurrence and recipient dispatch claim handles duplicate workers, while one snapshot keeps recipients consistent. Use stable delivery identifiers with provider idempotency where supported. For ambiguous handoff through a provider without idempotency, record the outcome for reconciliation instead of automatically resending.

**Alternatives considered** — One Beat entry per digest complicates local time rules and edit races. Browser screenshots would add a browser runtime to the backend. Treating manual sends as scheduled occurrences would interfere with legitimate ad hoc sends.

## Rollout and instrumentation

**Decision** — Use explicit workspace dashboard enablement with existing workspaces initially off, default-enabled instance external metrics and publication switches and a default-enabled workspace publication policy. Emit durable activity and delivery records and aggregate operational measurements using existing telemetry.

**Rationale** — Workspace enablement supports staged Cloud rollout and self-managed release. Measure render and queue durations, result hit ratio, delivery timing, external fetch outcome and latency, and count weekly unique authenticated dashboard viewers separately from weekly embed loads.

**Alternatives considered** — Global release booleans alone cannot target design partners. Client-only telemetry cannot measure delivery or worker outcomes reliably.
