# Quickstart: Validating Change Events

## Prerequisites
- Backend: `make run` with `[feature_toggles] changeEvents = true` in `conf/custom.ini`; log in as `admin/admin`.
- Tests: `go test` for packages under `pkg/services/changeevents/...`; `pnpm exec jest --no-watch public/app/features/change-events`.

## Scenarios
1. **Create and test a source** (Story 1): `POST /api/change-sources` (see [management-api](contracts/management-api.md)); note the one-time secret; `POST /api/change-sources/{uid}/test`; `GET /api/change-events/timeline` shows the sample within 5 s.
2. **Authentication matrix** (SC-004): send each format per [delivery-endpoint](contracts/delivery-endpoint.md) with valid, invalid, missing credential, stale Generic timestamp, and an imitated format not enabled on the source. Expect 202 only for valid enabled formats; identical 401 for unknown UID and bad credential; nothing recorded otherwise.
3. **Labels and dedup** (Story 1.6, FR-017): resend the same delivery; one marker. Defaults overlaid by delivery labels; `change_*` labels dropped.
4. **Dashboards/alerts** (Story 2): add the Changes annotation to a dashboard with a `service` variable; switch variable; open drawer; open an alert rule with a `service` label and confirm the 6 h panel.
5. **Viewer redaction** (FR-020): as a Viewer, confirm no raw delivery/curl/diagnostics in API or UI; as a source reader, confirm they appear and the curl contains no secret.
6. **Enrichment** (Story 3): point a source at a local fake provider added to `allowedEnrichmentHosts`; confirm enrichment, caching (one upstream call for ten environments), failure reason sanitisation, and that a non-listed or private host gets no request or token.
7. **Quiet during deploys** (Story 4): enable on a source; `deploy.started` creates a silence with exact matchers; `deploy.finished` with same ID expires it; no `service` label → none; verify comment/link on the Silences page.
8. **Multi-org** (Story 6): create two extra orgs; add them (non-manager is rejected); confirm events and silences in all; delete a target org and confirm others continue.
9. **Lifecycle** (Story 7): disable (410, pending discarded); delete, send deliveries, restore, no gap; rotate with overlap and revoke-now; purge destroys secrets.
10. **Limits** (Story 8): exceed per-source rate (429), per-org source quota, oversized body (413); provisioned source from `conf/provisioning/change-sources/`.

## Automated checks
- Unit: parsers, auth, detection, label merge, SSRF dialer, deploy-window logic (`testing/synctest`).
- Integration (`TestIntegration*`): migrations on all DBs, queue claim/discard/hold/restore, RBAC filtering, multi-org writes.
- Frontend: Jest/RTL for forms, drawer, tooltip, rule panel; one Playwright flow for Scenario 1 + 4.
- Lint/gen: `make gen-feature-toggles`, `make gen-go`, `make swagger-gen`, `make lint-go`, `pnpm lint`, `pnpm typecheck`, `pnpm i18n-extract`.
