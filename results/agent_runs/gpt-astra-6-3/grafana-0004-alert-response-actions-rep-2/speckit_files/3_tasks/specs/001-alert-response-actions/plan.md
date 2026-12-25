# Implementation Plan: Alert Response Actions

**Branch** `001-alert-response-actions` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [Alert Response Actions](spec.md)

**Input** [specs/001-alert-response-actions/spec.md](spec.md)

## Summary

Add organization-owned HTTP and Grafana operations to Grafana-managed alert rules. Capture firing and recovery independently of notification delivery. Route manual requests, tests and evaluation events through one approval and execution service. Share sanitized run evidence across history views. Limit anonymous confirmation to the exact acknowledgement or silence offered.

## Technical Context

- **Language/version** — Go 1.27.4, TypeScript 6, React 19.2.8, Node 26.13.0, pnpm 12.21.0 and CUE.
- **Primary dependencies** — ngalert, Grafana App SDK rule schemas, access control, service accounts, secrets service, grafana/alerting, Grafana UI, Emotion and RTK Query.
- **Storage** — Grafana SQL migrations for SQLite, PostgreSQL and MySQL plus versioned rule fields.
- **Testing** — Go testing/synctest, SQL integration matrix, Jest, RTL, MSW and Playwright.
- **Target platform and project type** — Grafana server and browser application including mobile notification flows.
- **Performance goals** — No remote calls on the evaluation path. Bound worker concurrency, page history and index due work. Meet SC-001–005 in [quickstart](quickstart.md).
- **Constraints** — Existing evaluation modes, no leader or external queue. Preserve unattached rules. Coordinate provider and receiver releases.
- **Scale/scope** — Three replicas, 100 episodes, default 60 starts per organization per minute and 720 hours of history. Exclude data-source rules, scripts, scheduling, escalation, paging, AI and preset gallery.

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md contains unratified placeholders and no active gates. Apply repository guidance on focused changes, tests, generated sources and separate frontend and backend reviews.

**After design — pass.** Existing service boundaries, SQL, permission checks and test matrix cover the design. No new runtime service or constitution exception. Keep generated clients compatible with the backend before enabling UI.

## Project Structure

### Documentation (this feature)

```text
specs/001-alert-response-actions/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── api.md
│   └── notifications.md
└── quickstart.md
```

### Source Code (repository root)

```text
pkg/services/ngalert/
  responseactions/                 proposed domain, SQL workers and tests
  api/ accesscontrol/ provisioning/ models/ rules/ store/rules/
  state/ schedule/ notifier/ metrics/
pkg/services/sqlstore/migrations/ualert/
pkg/services/provisioning/alerting/
pkg/services/featuremgmt/
pkg/setting/  conf/  pkg/server/
apps/alerting/rules/kinds/  apps/alerting/rules/pkg/app/
emails/templates/
public/app/features/alerting/unified/
  api/ components/ response-actions/ (new screens)
docs/sources/alerting/
```

**Structure decision** — Wire the service through ngalert.go. Keep HTTP handlers thin and inject interfaces for rule resolution, delivery and operations to avoid import cycles. Collocate tests with owners.

## Design and delivery sequence

1. Establish additive migrations, configuration, fixed roles and library CRUD (FR-001–007). Implement [API contracts](contracts/api.md) and [state model](data-model.md). Provision the dedicated identity lazily under an organization lock. Dispatch allowlisted internal Grafana API routes through normal authorization under this identity. Reject external paths, organization overrides, admin or identity management and redirects.
2. Carry optional responseActions through current and historical rule storage, equality, scheduler updates, cloning, import/export, provisioning and both resource versions (FR-008–009). Update rules_types.go, Ruler and provisioning definitions, conversion, mutator and validator. Preserve omitted fields on updates from older clients and clear with an explicit empty array. Test round trips and coordinate Terraform action CRUD and nested rule blocks for 13.3.
3. Connect evaluation, durable decisions, real tests and bounded workers (FR-010–015). Reconcile pending revisions on edits and before dispatch. Verify stale and concurrent requests across databases. Emit approval messages only after commit.
4. Integrate [notifications](contracts/notifications.md) (FR-016–021) after the receiver dependency update. Regenerate HTML from emails/templates/ng_alert_notification.mjml. Keep read-only landing routes separate from authenticated run and decision routes.
5. Deliver frontend separately (FR-001–024). Reuse @grafana/alerting, @grafana/ui, useStyles2, localized function components and RTK Query cache invalidation. Add library editor, secure indicators, real-test warning, rule wizard step, alert list and instance menus, settings, mobile confirmation and approval review. Share a run detail component and paged queries across timeline, rule Runs and filtered organization Runs. Show last status only on rule detail. Provide keyboard access, loading, empty, denied, stale, duplicate and error states.
6. Roll out FR-025–028. Add unified_alerting settings response_actions_enabled=true, response_actions_retention=720h and response_actions_max_runs_per_minute=60. Validate positive values. Require operator enablement and alertingResponseActions at issuance, confirmation, admission and each attempt. Suppress controls while disabled, preserve data, expire pending requests and prevent queued work replay on re-enable. Drain in-flight work before rollback. Upgrade all writers before enabling attachments.
7. Follow contribute/backend/instrumentation.md. Register once with ngalert metrics. Count run state entries by type/trigger/state, terminal duration histogram by type, decisions by outcome and link confirmations by operation with bounded enums. Emit one structured info summary from the winning terminal transition with org, rule, action and run IDs, trigger, state and duration. Report action totals by type, attachment totals by mode and link-origin starts divided by all starts (zero when empty). Keep identifiers out of metric labels.
8. Regenerate affected outputs with make gen-apps, swagger-gen, gen-feature-toggles, gen-go and i18n-extract as applicable. Document setup, permissions, approval, credential handling and troubleshooting for AWX, Rundeck, Jenkins, GitHub and Kubernetes. Gate 13.3 preview (March 24, 2027, flag off) and Cloud (April 7) on dependency and acceptance checks. Switch default on for 13.5 GA June 16 after validation.

## Complexity Tracking

No exceptions. [Research](research.md) records decisions and alternatives.
