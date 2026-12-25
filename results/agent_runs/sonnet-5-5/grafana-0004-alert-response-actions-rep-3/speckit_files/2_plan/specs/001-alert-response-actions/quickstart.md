# Quickstart: Validating Alert Response Actions

## Prerequisites
- `make run` (backend) with `alertingResponseActions = true` under `[feature_toggles]` in `conf/custom.ini`, and `pnpm start` for the UI.
- A throwaway HTTP receiver, for example `python3 -m http.server`, or any request-logging endpoint on `localhost:9000`.
  - Loopback targets need to be allowed by the outbound restriction setting while testing.
- Admin login `admin/admin`, and an Editor and a Viewer user.

## Backend automated checks
```bash
go test ./pkg/services/ngalert/responseactions/...
go test -run 'TestIntegration' ./pkg/services/ngalert/responseactions/...   # SQL concurrency suite
go test ./pkg/services/ngalert/api/... -run ResponseAction
make gen-feature-toggles && make gen-go && make lint-go
```
Expected: dedupe (1,000 simulated episodes across 3 replicas), approval-race, expiry-race, masking-scan and signed-link tests pass.

## Frontend automated checks
```bash
pnpm exec jest --no-watch public/app/features/alerting/unified/response-actions
pnpm typecheck && pnpm lint
```

## Manual end-to-end scenarios
1. **Automatic once (US1)**: create an HTTP action (secure header, body using `.Labels.host`), press Test with a sample instance, attach as Automatic, and make the rule fire for several evaluations. The receiver logs exactly one request, with the secure header present on the wire but masked in the run page. See [contracts/http-api.md](./contracts/http-api.md).
2. **Silence without login (US2)**: send a test notification to a webhook contact point and take `responseLinks.silence4h`. In a private window GET it (nothing changes), press Confirm, and verify a 4h silence with the instance's labels. Edit `duration` in the URL and verify it is refused. See [contracts/response-links.md](./contracts/response-links.md).
3. **Manual run and permissions (US3)**: Editor runs the action from "Run action". Viewer can open the run and copy curl (secret shown as `<SECRET:...>`) but gets 403 on `POST /runs`.
4. **Approval (US4)**: set quorum 2, run as user A, approve as B (count 1, not run), approve as B again ("Already approved by you"), approve as C (runs once). A cannot approve. An untouched run becomes Expired after 2 h (use the short test override in settings).
5. **Grafana actions (US5)**: as Editor create a "Pause rule" action and run it. Editor creating "Grafana API request" gets 403, Admin succeeds.
6. **Admin and operator (US7)**: turn response buttons off and confirm old links return `invalid_link`. Set `max_runs_per_minute = 2` and confirm extra runs show `failed: execution cap exceeded`. Disable the toggle and confirm routes return 404 and the UI entries disappear.

## Cleanup
Remove the toggle from `conf/custom.ini`; the migration is additive and leaves empty tables.
