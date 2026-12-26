# Phase 0 research

## Visibility and computation

**Decision** — Follow apps/api/plane/app/views/analytic/base.py and utils/analytics_plot.py for Issue.issue_objects, issue_filters and active, nondeleted ProjectMember scope. Apply dashboard access separately so guests can read. Resolve the effective principal before every computation. Use Django Redis directly after authorization.

**Rationale** — utils/cache.py path/user response caching cannot represent changing project sets, saved revisions or temporary filters. Use test_workspace_analytics_project_scope_app.py as the regression baseline. Share aggregates across readers only if the complete predicate matches, including identity for any user-relative rule.

**Alternatives considered** — Owner snapshots for all would expose restricted work. Per-user-only caching would waste equivalent reads at peak.

## Rendering and editing

**Decision** — Use React Router, MobX, CSS grid with pointer and keyboard controls, and existing Recharts in packages/blocks. Render light email and download PNGs from the same typed series specification with Pillow, pinned via uv with lockfile and packaged Unicode fonts. Use golden fixtures for parity.

**Rationale** — Web and Space can share presentation without sharing authenticated data access. A worker can draw bounded images without browser sessions. Pillow is a proposed new direct dependency.

**Alternatives considered** — Headless browser rendering adds deployment and startup cost. Client screenshots cannot serve scheduled email.

## Scheduling and delivery

**Decision** — Use plane/celery.py Beat dispatchers, PostgreSQL claims, Python zoneinfo, and the email configuration, EmailMultiAlternatives and sanitize_csv_row patterns in bgtasks/analytic_plot_export.py.

**Rationale** — A persisted local occurrence survives worker restarts and repeated hours. A common materialized report prevents divergence across recipients.

**Alternatives considered** — Per-digest cron entries complicate edits and gaps. SMTP cannot guarantee exactly once after uncertain acceptance. Quarantine ambiguous attempts for reconciliation instead of blind retries. Require provider idempotency for a strict transport guarantee.

## Connections and publication

**Decision** — Extend plane/utils/url_security.py with an opt-in dashboard policy on each pinned hop. Use license/utils/encryption.py for secrets and license/utils/instance_value.py for instance flags. Use Django signed, purpose-separated public tokens with database revocation.

**Rationale** — Existing trusted-host exceptions alone cannot enforce absolute address exclusions. Empty encryption or decryption results must fail closed. Space already has a separate public URL namespace.

**Alternatives considered** — Generic redirect following cannot enforce per-hop credentials. Stateless expiry alone cannot withdraw embeds immediately.

## Product choices

**Decision** — Default workspace availability and both instance capabilities on, with workspace public permission also on. Use creation date unless completion is selected, daily buckets by default, and completed divided by total matching cycle items for progress. Use neutral assignee aliases on public charts and omit public downloads.

**Rationale** — These defaults make unspecified behavior testable and minimize public data. Guest copies retain owner control while ordinary creation stays restricted.

**Alternatives considered** — Named public assignees risk contact disclosure. Estimate-weighted progress would conflate two measures. No outstanding design questions remain.
