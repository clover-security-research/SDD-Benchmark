# Implementation Plan: Access Requests & Just-in-Time Access

**Feature** `001-access-requests` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Let a signed-in user request precisely scoped access from a restricted link, a team page or an elevation menu. A Go service resolves policy in the owning organization, records an independent decision, applies ordinary Grafana permissions and tracks each grant until it ends. The inbox and notification channels share the same decision service. Ship the backend contract first and the React experience in a separate PR.

## Technical context

| Area | Design |
|---|---|
| Platform | Grafana server and web app, Go 1.27.4, React 19.2.8, TypeScript 6, Node v26.13.0 and pnpm 12.21.0 |
| Dependencies | Existing identity, accesscontrol, org, team, dashboards, folder, datasources, contact points, secrets, mail, Wire and Prometheus services. RTK Query, Grafana UI, Emotion and existing i18n patterns. |
| Persistence | Grafana SQL database across SQLite, PostgreSQL and MySQL. Use authoritative permission and membership services for enforcement. |
| Performance | Under one minute median submission-to-usable-access for eligible on-call requests. Indexed due-work scans on startup and every expiry interval, default 60 seconds. Process overdue grants within one interval in normal operation. |
| Operational bounds | Default accessRequests off, eight-hour instance maximum, hard 24-hour ceiling, cross-org enabled, 30-second schedule freshness. Validate positive intervals and limits at config load. |
| Scope | Three grant families across dashboard, folder, data source, team and org targets. Human decisions from web, authenticated email landing or Slack, and independent schedule decisions. Paginate inbox and batch due work across replicas. |
| Testing | Go service and handler tests, synctest for time, SQL matrix integration tests, React Testing Library/Jest and Playwright journeys. Use provider fixtures, test mail and Slack receipts. |

## Constitution check

Before research, .specify/memory/constitution.md contained only unratified template placeholders. The applicable repository gates are existing Grafana services and language conventions, focused changes, tests for new functionality, separate backend/frontend PRs and instrumentation review. The proposed design passes these gates.

After design, the authority adapters stay within existing packages, SQL migrations are additive, and the client can be deployed after the server with the feature disabled. Worker recovery, SQL matrix tests, permission checks and frontend journeys have validation coverage in the design. No exception is required.

## Project structure

| Path | Planned work |
|---|---|
| pkg/services/accessrequests/ | New policy resolver, request and grant service, SQL store, source adapters, delivery and lifecycle worker |
| pkg/api/ and pkg/server/ | Org-aware handlers, Swagger annotations, Wire and worker registration |
| pkg/services/accesscontrol/, pkg/services/org/, pkg/services/team/ | Authoritative assignment projection, standing-write hooks, identity/permission invalidation and scoped data-source support |
| pkg/services/sqlstore/migrations/, pkg/setting/, conf/defaults.ini, pkg/services/featuremgmt/ | Additive schema, operator settings and toggle |
| pkg/services/ngalert/notifier/, pkg/services/notifications/, public/emails/ | Contact point integration lookup and secrets, user-specific email delivery/templates |
| public/app/features/access-requests/, public/app/routes/, pkg/services/navtree/ | New requester and approver experiences, lazy routes and Administration → Users and access navigation |
| public/app/features/ | Dashboard error/menu, folder, data-source and team entry points, policy editor alongside Permissions |
| specs/001-access-requests/ | [Research](research.md), [data model](data-model.md), [HTTP contract](contracts/http.md), [validation guide](quickstart.md) |

## Design and delivery order

1. **Resolve intent and policy (FR-001–006, FR-016).** Resolve home as containing folder for dashboard access/elevation, org for root dashboards or other elevation, and the target itself for folder, data source and team. Walk nearest folder ancestor, otherwise exact home then org default. Empty delegates resolve to home admins and unavailable owners fall back to org admins. Filter out the requester and show an unmet quorum. Org disable and elevation switches override every entry point. Use a safe preview followed by a fresh validation at submit. Snapshot only the specified descriptive, ownership and routing fields.
2. **Decide and apply (FR-007–008, FR-013).** Use the state and locking rules in the data model. Serialize voting with cancellation and grant reservation. A narrow internal writer takes only the persisted approved intent and rechecks its target association. Create cross-org membership with None only during successful application. Invalidate permission and org identity caches across replicas, including team-mediated permissions. Confirm the effective change before sending success. Include SQL and unified-authoritative team modes in compatibility testing.
3. **Operate the lifecycle (FR-014–016).** Claim due operations with leases and optimistic versions. Reconcile abandoned work on startup. Enqueue a reminder at end minus fifteen minutes or immediately at activation for shorter grants. Schedule reminders again for changed deadlines. Keep cleanup/revocation running when new requests are disabled. Test simultaneous expiry, extension and ordinary writes.
4. **Connect channels and sources (FR-009–012).** Persist inbox entries with the transition and retry external deliveries independently with bounded backoff. One Slack message per request uses the configured contact point and integration. Include only channel-safe fields. Update the original with outcome, actor and duration when the transport permits. Bind an authenticated email landing to the request for channel attribution. Configure provider adapters and verified interactive Slack actions as described in research and the contract.
5. **Expose the journeys (US1–US6).** Render restricted-link preview without granting underlying editor access. Show requester/approver inbox perspectives, status, missing approvals, timeline and permitted actions. Refresh a waiting dashboard automatically on activation in the owning org. Offer per-home policy preview, schedule test, team duration options, and org switches/defaults. Use accessible labelled controls, loading/error states and translated strings.
6. **Observe and roll out (FR-017, SC-001–005).** Expose request counts by kind/state, submission-to-decision histogram by channel, active grant gauge and on-call error counter by source type. Derive current counts from committed state, avoiding replica double counting in dashboards. Register once per injected registry. Emit structured accessrequests and Enterprise audit records with event ID, org, request/policy, actor, time and outcome for create, decision, apply, revert and policy edits. Keep secrets, raw source bodies and justifications out of telemetry. Compare submission and confirmed activation timestamps for SC-001. At rollout capture standing Admin counts for the partner cohort, compare the same orgs at Q3 2027 (30% reduction), and track first-quarter GA support tickets against the 392 ceiling. Use the card comprehension and lifecycle scenarios in the validation guide for SC-004/005.
