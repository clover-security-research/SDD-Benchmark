# Quickstart: validating Alert Response Actions

Prerequisites: Go and Node per `go.mod`/`.nvmrc`, `make run`, login `admin/admin` at `localhost:3000`. In `conf/custom.ini`:

```ini
[feature_toggles]
alertingResponseActions = true
[unified_alerting.response_actions]
max_runs_per_minute = 60
```

A request catcher is needed for the target, for example `python3 -m http.server`-style listener or `nc -l 9999`, anywhere reachable.

## 1. Automatic run exactly once (US1, SC-001)

1. Create an HTTP action (UI: Alerting → Response actions, or `POST /api/alerting/response-actions/actions`) with URL `http://localhost:9999/restart` and body `{"host":"{{ .Labels.host }}"}`.
2. Attach it in Automatic mode to a rule that fires for `host=ingest-07`.
3. Expect one request containing `ingest-07`, and a run on the instance timeline.
4. Start three Grafana processes on one database (`[unified_alerting] ha_peers`), repeat; expect still one request per episode.

Automated: `go test ./pkg/services/ngalert/store/ -run TestIntegrationResponseActionsEpisode` and `go test ./pkg/services/ngalert/responseactions/...`.

## 2. Approval (US4, SC-004)

Mark the action Requires approval, quorum 2. Request a run as user A, approve as A, B, C, in that order. Expect no request until C's approval, then exactly one.

Automated: `go test ./pkg/services/ngalert/responseactions/ -run TestApprovals`, concurrent variant in `ngalert/store`.

## 3. Response link without login (US2, SC-002/003/005)

1. Fire a rule with an attached action and a webhook contact point; copy `responseLinks.silence_4h` from the payload.
2. In a private browser window, open it: a confirmation page appears, `GET /api/silences` shows nothing new.
3. Confirm with a name; a silence with the expected matchers and duration exists and the comment marks the name unverified.
4. Change any value in the link; expect `invalid_link`.

## 4. Secrets (US5/US6, SC-006)

Create an action with a secure header; reload via UI and API: no value shown. Run against an endpoint answering 400; `GET /runs/{uid}/curl` shows a placeholder. `grep` of the Grafana log for the secret must find nothing.

## 5. Grafana actions (US8, SC-012)

As Editor, create a Pause rule action; attach; delete the author; fire. The run succeeds under `grafana-alerting-actions`. As Editor, creating `api_request` returns `403`.

## Test and lint commands

```bash
go test ./pkg/services/ngalert/responseactions/... ./pkg/services/ngalert/store/... ./pkg/services/ngalert/api/...
make gen-feature-toggles && make swagger-gen && make gen-apps
make lint-go
pnpm exec jest --no-watch public/app/features/alerting/unified/response-actions
pnpm typecheck && pnpm lint
pnpm e2e:playwright e2e-playwright/alerting-suite/response-actions.spec.ts
```
