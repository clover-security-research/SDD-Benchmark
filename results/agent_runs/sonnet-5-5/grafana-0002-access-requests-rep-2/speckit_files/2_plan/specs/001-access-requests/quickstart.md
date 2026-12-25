# Quickstart: Validating Access Requests

## Prerequisites
- `[feature_toggles] accessRequests = true` in `conf/custom.ini`; optionally `[access_requests] sweep_interval = 5s` for quick checks.
- `make run` and `pnpm start`; users: `admin`, and a Viewer `alice` with no access to a test folder `Ops` holding a dashboard.

## Automated checks
- `go test ./pkg/services/accessrequests/...`
- `go test -run TestIntegration ./pkg/services/accessrequests/...` (SQLite; run the Postgres and MySQL variants per AGENTS.md)
- `pnpm exec jest --no-watch public/app/features/access-requests`
- `pnpm e2e:playwright` for the access-requests golden-path spec

## Manual scenarios
1. **Request and approve (US1)**: Open the dashboard link as `alice`; the request page appears. Submit with level View, 10 minutes and a justification. As `admin`, approve from the inbox. Alice's page opens on its own.
2. **Expiry (US2)**: Wait past the end time plus the sweep interval; the dashboard becomes inaccessible again and the request shows *Expired*. Repeat with a separately granted permission and confirm that it survives.
3. **Four eyes (US3)**: Make `admin` the requester; confirm they cannot decide their own request. Set a 2-approval policy and check that one person approving twice counts once.
4. **Slack (US4)**: Configure a Slack contact point with a signing secret and send a signed and a tampered action payload to `/api/access-requests/slack/actions`; only the signed one changes state.
5. **On-call (US5)**: Point a custom source at a local stub returning the requester's email (allowed via the instance outbound allowlist); expect an instant approval. A URL targeting `169.254.169.254` must be refused.
6. **Elevation (US6)**: As a Viewer, request Editor from a dashboard menu; confirm only org admins can approve, and the role reverts at the end.
7. **Team join (US7)**, **policies (US8)** and **inbox (US9)**: follow the acceptance scenarios in the spec.
8. **Toggle off**: Disable the toggle; confirm not-found and forbidden pages behave as before and active grants still end on time.

Expected outcomes and request/response shapes: see [contracts/http-api.md](./contracts/http-api.md) and [data-model.md](./data-model.md).
