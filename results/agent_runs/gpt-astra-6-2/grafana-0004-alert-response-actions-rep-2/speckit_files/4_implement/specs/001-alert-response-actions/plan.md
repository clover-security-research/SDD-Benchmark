# Implementation Plan: Alert Response Actions

**Feature** `001-alert-response-actions` · **Date** 2026-12-25 · **Input** [Feature specification](spec.md)

## Summary

Connect a reusable org action to a Grafana-managed alert instance. Use the evaluation result to open one durable run per firing or opted-in recovery. Manual, notification and test entry points share rendering, authorization, approval, dispatch and evidence capture. Keep outbound jobs off the evaluator's critical path and retain the evidence a folder reader needs to diagnose a failure.

## Technical context

| Area | Design |
|---|---|
| Platform | Grafana Go 1.27.4 server, TypeScript 6/React web client, Node 26.13.0, pnpm 12.21.0. Support both existing HA evaluation modes. |
| Integration | NGAlert scheduler/state, embedded Alertmanager, notification templates and transport, alerting App SDK APIs, Grafana RBAC, managed service accounts and contact-point secrets. |
| Persistence | Use the existing Grafana SQL database and dialect-compatible migrations. Durably coordinate episode identity, approval, admission and attempts without another process, coordination service or elected leader. |
| Client | Generated RTK Query clients, react-hook-form, Grafana UI, existing Alerting navigation, translated strings and Emotion styles. |
| Operating bounds | Default 60 dispatches per org in a rolling minute, 720-hour retention, 10-second timeout (60 maximum), two-hour decision deadline, first 4 KiB of response evidence. |
| Verification | Go unit and database-matrix integration tests, three-replica acceptance tests, Jest/React Testing Library and MSW, channel payload fixtures and browser confirmation walkthroughs. |

## Constitution check

**Before research — pass.** The checked-in constitution is an unratified template. Apply the repository and Alerting squad instructions. Use the established SQL, API, auth, secrets and UI stack, add behavioral tests, and stage backend and frontend changes in separate PRs.

**After design — pass.** The shared SQL claim protects both HA modes. Additive optional rule fields and a disabled preview flag preserve the existing path for unattached rules. The contracts include folder filtering and server-side gates at mutation time. Generated clients, bounded metrics and the database matrix are explicit delivery gates. No constitution exception is needed.

## Project structure

| Location | Planned changes |
|---|---|
| `apps/alerting/rules/kinds/`, `apps/alerting/rules/pkg/app/convert/` | Extend both rule versions and conversion tests. |
| `apps/alerting/notifications/`, `pkg/services/ngalert/api/` | Describe versioned action, run, settings and review APIs and implement org-scoped handlers. Expose the confirmation landing page through a separate Grafana route. |
| `pkg/services/ngalert/{models,store,state,schedule,accesscontrol,notifier}/` | Carry rule attachment fields, observe evaluated transitions, delegate to the new response action domain service, integrate channel rendering and folder checks. |
| `pkg/services/ngalert/responseactions/` (new) | Own request validation, immutable context, approval, dispatch and recording. Compose existing services in NGAlert initialization. |
| `pkg/services/provisioning/alerting/`, `pkg/services/sqlstore/migrations/` | File import/export and rule round trips, additive SQL migration and indexes. |
| `conf/defaults.ini`, `pkg/setting/`, `pkg/services/featuremgmt/` | Operator settings, preview flag and generated feature metadata. |
| `public/app/features/alerting/unified/`, `packages/grafana-api-clients/` | Generated hooks, action forms, rule editor, confirmation, settings, timeline and run history. |
| `pkg/services/ngalert/metrics/`, `pkg/infra/usagestats/`, `docs/` | Integrate operational and adoption measures, operator guidance and recipes. |

The feature directory holds [research](research.md), the [data model](data-model.md), interface descriptions in `contracts/` and the [validation guide](quickstart.md).

## Implementation sequence

1. **Establish storage and compatibility (FR-001, 002, 004, 007, 020–022).** Introduce the disabled feature flag and enabled operator setting, SQL migrations, action revision model, fixed roles, optional attachments and additive APIs. Regenerate affected App SDK schemas, OpenAPI and clients from source. Verify create/read/update/export/import across both rule versions, Ruler, provisioning files and provider fixtures. Preserve unknown-to-older-client attachments on unrelated edits where update semantics permit. Deploy backend support to every writer/evaluator before enabling attachment edits in a mixed-version deployment.
2. **Build a single execution service (FR-003–012, 017, 019).** Pass full successful evaluation transitions to the episode transaction, independent of notification grouping/resends. Drive bounded due work from existing NGAlert scheduling and cleanup lifecycles. User requests must carry an authorized folder context. Review the frozen rendered target, method and effect. At dispatch validate the current rule/attachment and the approved revision. Cancel with a diagnostic if changes revoke the operation. Test requests follow the same path. Keep private inputs and headers out of logs, audit payloads, metrics and generated curl.
3. **Constrain delegated authority (FR-003–005, 014–016, 021).** Bootstrap and bind the org identity through Grafana serviceaccounts. Use internal service calls for silence, annotation and pause. For generic Grafana API requests, accept only a normalized local API path, check a server-owned operation/method policy and target authorization, and reject org overrides and redirects. Define the allowed org operations before enabling this executor. For external HTTP, validate the rendered URL and every redirect with notification egress controls at connection time, strip credentials when authority changes and honor proxy and TLS configuration. Use a safe evidence projection for storage, API and export, including response echoes.
4. **Integrate notifications and UI (FR-006, 007, 009–019, 022).** Issue instance-specific links at notification render time. Preserve distinct targets in grouped notifications. Provide approve/reject choices for eligible reviewers, return results to the original Slack thread, and keep GET and preview side-effect free. Present library CRUD/test, rule attachments and run controls, settings and the three history surfaces. Enforce permissions in the API as well as the UI.
5. **Operate and release (FR-020, 023, 024).** Register metrics once with the injected registry. Use bounded type/trigger/state labels for counters, type for duration histograms, decision and operation for approval and link counters. Emit one structured info event on the winning terminal transition with org/rule/action/run IDs, trigger, state and duration. Gather action counts by type, attachment counts by mode and link-origin fraction over the same run population (report zero for an empty population). Publish AWX, Rundeck, Jenkins, GitHub and Kubernetes recipes. Coordinate provider acceptance and release for `grafana_alerting_response_action` and `grafana_rule_group.response_actions` externally. Target 13.3 preview on 2027-03-24 (flag off), Cloud on 2027-04-07 and 13.5 GA on 2027-06-16 (flag on) after acceptance and compatibility checks. Keep the operator off switch effective at every stage.

## Acceptance and rollback

Use the quickstart to exercise SC-001 through SC-005. Include concurrent last votes, stale evaluations, cap contention, redaction of reflected credentials, scope changes, anonymous confirmation, and old rule fixtures. Disable dispatch, issuance and confirmation immediately when the instance feature is disabled. Preserve definitions and history in place for re-enable. While only org response buttons are disabled, suppress notification controls and reject existing link confirmations. Ordinary rule evaluation and delivery continue throughout.
