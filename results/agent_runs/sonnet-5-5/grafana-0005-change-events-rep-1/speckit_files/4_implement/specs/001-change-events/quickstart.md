# Quickstart: validating Change Events

## Prerequisites
- `[feature_toggles] changeEvents = true` in `conf/custom.ini`; `make run` (admin/admin).
- Backend tests: `go test ./pkg/services/changeevents/...` (SQL store tests are `TestIntegration*`; run with `make test-go-integration` or without `-short`).
- Frontend tests: `pnpm exec jest --no-watch public/app/features/changeevents`.

## Scenario 1 — Generic source and signed delivery (US1)
1. Create a Generic source via UI or `POST /api/change-events/sources`; note ingest URL and secret.
2. Send a payload per [ingest-api](./contracts/ingest-api.md) signed with the timestamped HMAC.
3. Expect `202 {"eventId":…}` in <150 ms and the event in `GET /api/change-events/timeline` within seconds, with merged labels.
4. Tamper with the signature → `401`, nothing stored. Claim `X-GitHub-Event` on a Generic-only source → `401`.

## Scenario 2 — Read surfaces (US2)
- Dashboard with `service` variable and the Changes annotation: only matching and service-less events appear.
- As a Viewer: event detail shows no ingest URL/raw delivery; `GET …/timeline` has no `rawDelivery`.

## Scenario 3 — Quiet during deploys (US3)
- Enable quiet mode; send `deploy.started` (deploymentId `d1`, `service=payments-api`): a silence appears on the Silences page with the specified comment. Send `deploy.finished` for `d1`: silence expired. Without `service`: event recorded, no silence.

## Scenario 4 — Lifecycle (US4)
- Disable → next delivery `410`; delete → `401`, nothing written; restore → events intact. Rotate secret: old secret works until revoked/24 h.

## Scenario 5 — Multi-org (US5) and enrichment (US6)
- Source in org A with org B in Also post to (as a user with rights in both): events in both. As a user lacking rights in B: create/update returns 400.
- Enrichment against a stub code host (unit/integration test): allowed host enriches; unlisted or private host makes no request and records `blocked host`; ten deliveries of one SHA → one outbound call.

## Expected automated coverage
Permission matrix (SC-008), authentication/format matrix (SC-004), disabled/deleted no-write (SC-003), rate-limit isolation (FR-032), silence scope/hard cap (FR-031/033) using `testing/synctest`.
