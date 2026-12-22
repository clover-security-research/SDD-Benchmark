# Research for Custom Workspace Dashboards

## Access and queries

**Decision** — Extract the active project membership rule from `apps/api/plane/app/views/analytic/base.py` into a shared query helper. Apply actor scope before aggregation or row projection. Keep dashboard management authorization separate from data access. Use owner membership for picker options and owner-scoped publishing and delivery. In-app data uses configured projects intersected with viewer membership.

**Rationale** — The Analytics contract tests already exercise membership boundaries. Dashboard visibility, project eligibility and administrative authority have different lifetimes. Preserve existing project selections after ownership transfer or duplication and indicate unavailable picker selections without disclosing inaccessible metadata.

**Alternatives considered** — A workspace-wide data grant would exceed the specified access. Copying the Analytics predicate into each action would risk drift.

## Prepared results and presentation

**Decision** — Use PostgreSQL for configuration and Redis through Django's cache for saved-filter results. Track active view contexts by dashboard and effective scope and batch equivalent scopes. Refresh owner contexts and recently used viewer scopes on Celery workers. Compute cold scopes and personal overrides on demand. Use React Router, MobX, Recharts, Propel and CSS grid in the web app. Use an instrumented load test to size worker batches and concurrency.

**Rationale** — The repository already uses these components. A 12-column CSS grid can share the persisted coordinates across editor and readonly views. The export and background jobs under `apps/api/plane/bgtasks` give worker integration patterns.

**Alternatives considered** — A single prepared result per dashboard would mix audiences. Preparing every possible personal filter would multiply work without improving the saved-filter target. Persisting results in SQL would add write traffic and retention work.

## Digest scheduling and rendering

**Decision** — Use Celery Beat to dispatch due occurrences from indexed UTC timestamps. Resolve schedule timestamps from the stored IANA timezone and local recurrence. Store an immutable snapshot per run and individual delivery records. Reuse the repository's HTML email and export workflows. Use a server PNG renderer driven by the widget result schema and the digest light theme. Verify chart parity across browser and server and select a renderer compatible with the existing Python deployment during implementation.

**Rationale** — The existing export plotting code provides aggregation and export precedents. A server renderer can generate attachments without depending on a logged-in browser. All recipients receive the same captured payload. Recipient-level claims and a stable provider idempotency key where supported bound duplicate delivery. An ambiguous SMTP acceptance needs a recorded unknown state with no automatic replay of that recipient.

**Alternatives considered** — Browser screenshots would add a browser runtime and session coordination. Per-recipient computation would produce potentially different snapshots. Per-digest Beat entries would add scheduler churn.

## Publication and external sources

**Decision** — Follow the public routing split in `plane.urls` and `apps/space/app/routes.ts`. Use a revocable publication generation and opaque tokens. Define a separate anonymous response projection with safe aggregate labels. Keep external credentials encrypted behind a write-only interface. Bind each source authorization to a workspace and approved origin. Require an outbound client that enforces deployed destination policy at connection time and on redirects, suppresses credential forwarding across origins and enforces the specified resource limits.

**Rationale** — The Space app provides a public delivery surface. The instance configuration utilities and existing cryptography dependency provide precedents for secret handling. Redacted previews and restricted diagnostics need a shared sanitizer and controlled tests with known test secrets.

**Alternatives considered** — Filtering authenticated payloads in the browser would expose restricted fields over the wire. Self-contained public tokens alone could not provide immediate revocation. Reusing a stored credential automatically after a source change would broaden its authorization.

## Resolved defaults

- Intersect filter dimensions across dashboard and widget. Within one dimension, selected values are ORed. Personal values override the corresponding saved dashboard dimension for the current view. The widget filter still applies.
- Count uses distinct work-item IDs. Estimate points sum valid values once per bucket with missing estimates contributing zero. Cycle progress uses completed items divided by total eligible items for each selected cycle, with an empty denominator rendered as zero. Count shows zero for empty scopes. Label and assignee buckets may overlap, so drill-in selectors identify the bucket independently of its display label.
- Store bounded external history for a small sparkline and export the same displayed samples. Use the latest saved successful value for reports and carry its stale indicator. Run external refresh independently of dashboard preparation.
- Guest duplication grants limited ownership as specified. Permit changes to dashboard metadata, personal or saved filters, layout and Plane-data widgets on that copy. External configuration remains readonly for the guest. Shared source authorization is preserved by reference and source changes use a new authorization record.
- Count unique authenticated viewers per dashboard per UTC week and count anonymous embed loads separately. Count a digest run when the first message is handed off, with per-recipient delivery outcomes tracked separately.
