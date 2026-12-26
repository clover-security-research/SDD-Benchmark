# Implementation Plan: Access Requests & Just-in-Time Access

**Feature** `001-access-requests` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Feature specification](spec.md)

## Summary

Build a single org-scoped workflow that turns a denied link into a reviewed, ordinary Grafana entitlement. The Go service owns target resolution, approval, application and cleanup. React consumes its permission-filtered projection for both the requester and reviewer. Ship the backend contract first and the frontend in a separate PR. Keep the feature off by default on self-managed installations.

## Technical context

| Area | Design |
| --- | --- |
| Platform | Grafana server and web client. Go 1.27.4, TypeScript 6, React 19, Node 26.13.0 and pnpm 12.21.0 as pinned in this checkout. |
| Dependencies | Grafana identity, accesscontrol, folder, dashboard, data source, team and org services, Wire, SQL migrator, secrets and mail services, alerting receiver lookup, injected Prometheus registerer. RTK Query, Grafana UI, useStyles2 and i18n for the client. |
| Storage | Additive SQL migrations for requests, policies, org settings, votes, grants, direct assignment provenance, notices and durable operations. Support SQLite, PostgreSQL and MySQL. No additional deployment service. |
| Scope | Dashboard, folder, data source, team and org-role workflows across organizations. Support multiple Grafana replicas, cross-channel races, separate frontend/backend rollouts and unbounded request history via indexed pagination. |
| Performance | Attempt verified on-call decisions immediately after submission. Measure median time until the ordinary access check succeeds, target under 60 seconds. Default lookup cache 30 seconds, expiry sweep 60 seconds. Index due work and use bounded batches with backlog catch-up. |
| Testing | Go table tests, synctest for time, SQL matrix for transactional behavior, React Testing Library/Jest for page states and Playwright with separate user contexts for complete journeys. |

## Constitution check

**Before research — pass.** The constitution at `.specify/memory/constitution.md` contains an unratified template. Its examples impose no project gates. The applicable repository instructions require existing service patterns, tests for new behavior, separate backend/frontend changes and review before push.

**After design — pass.** The proposed contracts keep authorization in the service, ordinary access in Grafana's existing permission model, and migrations additive. Each cross-boundary mutation has a retry and reconciliation path. The validation guide covers edition capabilities, database concurrency, field-level disclosure, disablement and real access after expiry. DI, toggle and frontend string changes use the repository generators. No complexity exception is required.

## Project structure

| Repository location | Planned responsibility |
| --- | --- |
| `pkg/services/accessrequests/` (new), `pkg/api/` | Domain rules, org-scoped repository, adapters, reconciler and delivery worker. HTTP registration, authentication and DTO mapping in the API layer. |
| `pkg/services/accesscontrol/resourcepermissions/`, `pkg/services/accesscontrol/ossaccesscontrol/`, `pkg/services/team/`, `pkg/services/org/` | Integrate provenance into authoritative assignment writes and invalidate effective permission caches. Use version-aware Team.Spec.Members where the team service redirects writes. |
| `pkg/services/sqlstore/migrations/`, `pkg/server/wire.go`, `pkg/services/featuremgmt/registry.go`, `pkg/setting/`, `conf/defaults.ini` | Register schema, worker, injection, operator toggle and settings. Regenerate with `make gen-go` and `make gen-feature-toggles`. |
| `pkg/services/notifications/`, `pkg/services/ngalert/notifier/`, `pkg/services/secrets/` | Adapt synchronous mail, org-scoped receiver resolution and encrypted secrets. Keep policy and delivery logic in accessrequests. |
| `public/app/features/access-requests/` (new), `public/app/routes/routes.tsx`, `pkg/services/navtree/navtreeimpl/admin.go` | Shared card, query hooks, inbox, timeline, personal notices, policy editor, org settings and gated navigation. |
| `public/app/features/dashboard/containers/DashboardPageError.tsx`, `public/app/features/dashboard-scene/`, `public/app/features/browse-dashboards/`, `public/app/features/connections/pages/EditDataSourcePage.tsx`, `public/app/features/teams/TeamPages.tsx` | Denied routes, dashboard elevation menu and policy/Member entry points. Regenerate strings with `make i18n-extract`. |
| `e2e-playwright/` and colocated Go/React tests | Validate typed HTTP contracts through ordinary user sessions, including a role-None requester. |

## Design and delivery

1. **Resolve and route (FR-001–005, FR-010, FR-015).** Require a signed-in human. Resolve a dashboard's containing folder, folder/data source/team itself, or organization for root dashboards and direct elevation. Dashboard elevation uses its folder where present. Use the owner's settings even when the requester is a nonmember. Reject a conflicting home. On successful cross-org onboarding create membership at None only if absent. Enforce positive duration ≤ policy max ≤ instance max ≤ 24h. Instance max defaults to eight hours and cross-org requests default on.
2. **Review and authorize (FR-006–008, FR-017).** Apply live eligibility for every vote and application. A human deciding org elevation needs owning org-admin or matching delegated authority up to the selected role. Automatic elevation always needs express org-admin authorization for that policy and role. Reviewers never acquire organization-wide authority by editing the routing policy. Revalidate pending work after moves, policy edits and membership changes.
3. **Apply and end access (FR-009, FR-011–012).** Project per-user contributions and independent assignments into ordinary Grafana permissions. Enforce UID-scoped data source levels through an enforcing adapter in OSS as well as licensed deployments. Verify actual query, edit and administration checks per level. Retire an active contribution on revoke or deadline even with intake disabled. Keep cleanup workers and readers compatible across rollout and rollback. Drain/revert active grants before deploying a binary without cleanup support.
4. **Deliver notifications and schedule decisions (FR-008, FR-013–014).** Deduplicate outbox records per event and recipient. Exclude requester from approval deliveries. Give each eligible reviewer mail plus a durable in-app notice, notify requester on decisions and reminders, and update the original Slack card with actor and duration. Bind receiver lookup to tenant and destination UID. Bot delivery stores channel/message timestamp. Incoming webhook delivery requires a paired update-capable app and correlation to the posted message for subsequent edits. Provision and test this binding during setup. Without verified interaction support use an authenticated Grafana link. Reconcile uncertain external delivery by receipt before retry where supported. SMTP does not guarantee transport-level exactly-once delivery.
5. **Verify schedules.** Normalize Grafana IRM, PagerDuty, Opsgenie US/EU and operator-approved custom JSON results to verified on-call emails and validity intervals. Match the authenticated user's verified email uniquely. Bound request time and cache lifetime. Ignore negative, stale, ambiguous or invalid responses and keep human review available. Apply identical network and redaction rules to source tests and live requests.
6. **Observe (FR-016).** Register request totals by kind/state transition, decision latency histogram by channel, active grant gauge from persisted state and lookup errors by bounded source type. Register collectors once. Use structured `accessrequests` logs and an edition-injected Enterprise audit sink for creation, decisions, application, reversion and policy changes including worker events. Carry actor, org, record ID and outcome, omit credentials, raw provider bodies and justifications. Follow `contribute/backend/instrumentation.md`.
7. **Evaluate rollout.** Exercise every supported journey from its entry page (SC-004) and test the effective permission on another replica after cleanup (SC-005). Track SC-001 through submission-to-usable probes. Compare the first post-GA quarter's access-help tickets with the equivalent prior quarter against the 50% reduction target (annual baseline 3,140). Compare standing Admin counts at the same design partners with pre-rollout counts for the 30% reduction by end of Q3 2027. Historical milestones in the spec are rollout targets.

## Design artifacts

[Research decisions](research.md) · [Data model and state transitions](data-model.md) · [HTTP and UI contract](contracts/http.md) · [Quickstart validation](quickstart.md)
