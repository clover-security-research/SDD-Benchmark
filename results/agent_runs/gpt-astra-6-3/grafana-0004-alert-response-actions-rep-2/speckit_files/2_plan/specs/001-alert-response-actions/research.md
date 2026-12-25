# Phase 0 research

## Evaluation and ownership

**Decision** — Observe the full result of ProcessEvalResults in pkg/services/ngalert/state/manager.go at the evaluation owner. Persist episode transitions and run intents together in shared Grafana SQL.

**Rationale** — allChanges includes missing series and precedes updateLastSentAt filtering. Notification grouping, silences and resend intervals cannot define a firing episode. Use evaluated state and scheduled timestamp across local, distributed and remote evaluation paths. Verify each path reaches the observer once logically even when multiple replicas evaluate.

**Alternatives considered** — Sender hooks miss suppressed alerts. Replica-local StartsAt and in-memory locks diverge after restart. Leader election adds infrastructure.

## Rule compatibility

**Decision** — Follow NotificationSettings through ngalert/models, store/rules, legacy Ruler and provisioning DTOs, apps/alerting/rules/kinds (v0alpha1 and v1beta1), pkg/app/convert and admission. Share validation through an injected organization lookup. Coordinate a provider release against provisioning APIs.

**Rationale** — Attachments must survive version conversions, group replacement, export and rollback. A reference to a stable action UID allows credential rotation without duplicating secrets.

**Alternatives considered** — Annotations leak configuration into notifications. A separate attachment API loses atomicity during rule edits.

## Delivery and trust

**Decision** — Extend the pinned github.com/grafana/alerting revision 56ba26dfa050 through a coordinated upstream release. Inject an optional organization-bound link builder in pkg/services/ngalert/notifier/alertmanager.go and an inert counterpart in templates.go. Use opaque random capabilities backed by SQL.

**Rationale** — NewGrafanaAlertmanager and Base.TestTemplate delegate rendering. Shared receiver support keeps both Slack modes, Teams, webhook and email consistent. Server-side offers bind grouped alerts and permit revocation without expiring on recovery.

**Alternatives considered** — Editing generated HTML alone misses receivers. Query-string parameters controlled by recipients cannot establish authority. Short-lived episode tokens break old messages.

## Execution and evidence

**Decision** — Reuse notifier/crypto.go patterns, notification transport policy and silence_svc.go. Use an organization service account for built-ins. Serialize approvals, starts and quota admission in SQL. Persist sanitized evidence separately from encrypted execution material.

**Rationale** — Author sessions can disappear. SQL uniqueness coordinates workers without another service. An HTTP timeout cannot establish whether the remote job started.

**Alternatives considered** — Replaying abandoned starts risks duplicate jobs. Raw exchange storage plus UI masking exposes exports. Bind secure headers to explicit author-approved origins even when the host is templated.

## Interface and release choices

**Decision** — Use existing unified Alerting RTK Query and Grafana UI patterns, server-enforced folder checks and a standalone mobile confirmation page. Treat resolve as a separate non-retrying trigger. Use one confirmation ID per deliberate submission.

**Rationale** — Login must survive navigation for privileged operations. Retries are reserved for automatic firing. A deliberate later request remains possible.

**Alternatives considered** — A single-use notification URL prevents reuse across episodes. Client-only permission checks cannot protect direct API calls.
