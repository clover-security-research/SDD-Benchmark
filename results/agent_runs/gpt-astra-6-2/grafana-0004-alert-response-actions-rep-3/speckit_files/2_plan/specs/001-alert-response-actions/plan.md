# Implementation Plan: Alert Response Actions

**Feature** `001-alert-response-actions` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Let a Grafana-managed alert start a job, request approval, or offer a narrowly scoped response from chat. The evaluator creates durable run intents. An in-process dispatcher on each Grafana replica competes for eligible intents in SQL. Approvers review the exact request that will execute. Activity feeds and exports read the same masked evidence under the rule folder's permissions.

## Technical Context

| Area | Implementation baseline |
| --- | --- |
| Languages and frameworks | Go 1.27.4, Grafana Alerting and App SDK, TypeScript 6, React 19, RTK Query, React Hook Form, Emotion, pnpm 12 and Node 26 |
| Platform and storage | Existing Grafana server and web app, SQLite for single-node operation, shared PostgreSQL or MySQL for HA. Additive migrations and indexed, org-scoped SQL queries. |
| Dependencies | Grafana secrets, access control, service accounts, notification templates and transport, rule provisioners, upstream notification module and Terraform provider |
| Execution budget | Default 60 attempts per org per minute across replicas. Default 10-second HTTP timeout, maximum 60 seconds across redirects. Up to two backed-off automatic retries. Keep outbound I/O off the evaluation path. |
| Storage budget | Retain history 30 days by default. Capture first 4 KiB of masked response body. Page history by time and UID. Expire proposals after two hours regardless of cleanup cadence. |
| Verification | Go unit tests with fake time or testing/synctest, SQL matrix integration tests, recording HTTP receivers, Jest/RTL with MSW, browser and channel walkthroughs. Acceptance targets are SC-001 through SC-005. |

## Constitution Check

**Before research — pass.** The constitution is an unratified template with no operative principles. Apply repository gates for scoped design, security, tests, metric cardinality and independently deployable frontend/backend changes.

**After design — pass.** SQL transactions provide HA coordination inside Grafana. Secrets, authorization and transport checks cover all entry points. The backend ships additive fields and gates execution before UI rollout. The validation guide covers concurrency, permissions and cross-version round trips. No exception is required.

## Project Structure

Planning documents under `specs/001-alert-response-actions/` include [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [quickstart](quickstart.md).

| Source area | Planned changes |
| --- | --- |
| `pkg/services/ngalert/` | Introduce a responseactions service for validation, revision capture, decisions, dispatcher and queries. Connect state.Manager, store, api, accesscontrol, notifier, metrics and service lifecycle. Wire through existing providers. |
| `pkg/services/sqlstore/migrations/ualert/` | Register forward-compatible rule fields and action tables. Apply equivalent schema to rule versions. |
| `apps/alerting/rules/kinds/`, `apps/alerting/rules/pkg/app/convert/`, `pkg/registry/apps/alerting/rules/alertrule/` | Extend both API versions, generated types and conversion/storage adapters. Cover legacy ruler, SQL models, provisioning export and file import through `pkg/services/provisioning/alerting/`. |
| `pkg/services/featuremgmt/`, `pkg/setting/`, `conf/defaults.ini` | Register alertingResponseActions and response-actions enablement, retention and attempt-limit settings. Supply effective availability to frontend. |
| `public/app/features/alerting/`, `packages/grafana-api-clients/` | Register routes and generated API hooks. Add library, rule-editor attachment step, manual actions, confirmation and review views, settings, timeline and run history. Use existing Alerting components, styles and permission helpers. |
| `pkg/services/ngalert/notifier/`, `emails/templates/ng_alert_notification.mjml` | Pass instance-specific link generation to channel and template rendering. Integrate upstream alerting module update, rebuild email assets and add channel fixtures. |
| `docs/sources/alerting/` | Document configuration, RBAC, approval semantics, masking, retry ambiguity, and AWX, Rundeck, Jenkins, GitHub and Kubernetes recipes. |

### Delivery sequence

1. Land SQL migrations, versioned DTOs, feature registration and permission definitions behind the disabled toggle. Implement library, provisioning and representation round trips before writing nonempty attachments. Preserve missing attachment fields from older clients on update and use explicit empty lists for removal.
2. Implement the transition observer, authorization and render pipeline, immutable proposals, voting, attempt reservation, internal/HTTP adapters and evidence. Reconcile ready work, retries, expiry and abandoned claims inside the existing service lifecycle. Apply the same pipeline to manual, test, firing and recovery triggers.
3. Expose folder-filtered history and typed APIs. Register metrics once with the ngalert registry. Count logical runs by type/trigger/state on state entry, terminal durations by type, decisions and link uses by operation. Put identifiers in a single structured informational terminal outcome log per run (org, rule, action, run, trigger, state, duration). Drive accounting from committed transitions with stable run/event IDs. Report aggregate counts by action type and attachment mode and link-trigger share using logical runs as denominator.
4. Land UI independently against the gated API. Add settings and channel integration, provisioner fixtures, docs and the external provider acceptance job. Regenerate affected outputs with repository targets (`make gen-go`, `make gen-apps`, `make gen-feature-toggles`, `make swagger-gen`, and `make i18n-extract` as applicable).
5. Target 13.3 preview on 2027-03-24 with toggle default off and instance setting default true. Coordinate provider 13.3 and notification dependency before announcing preview. Target Cloud from 2027-04-07 and GA 13.5 on 2027-06-16 with toggle default on. Enable in HA only after every evaluator and writer understands the new fields. Disabling stops new dispatch and confirmation. Preserve durable state, honor elapsed approval deadlines on re-enable, and show last-run status on rule detail only.
