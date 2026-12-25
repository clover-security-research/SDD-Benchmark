# Quickstart: Validating Alert Response Actions

Prerequisites: backend built (`make build-backend`); `pnpm install --frozen-lockfile` for the UI. Enable the feature in `conf/custom.ini`:

```ini
[feature_toggles]
alertingResponseActions = true
[unified_alerting.response_actions]
enabled = true
destination_allow = 127.0.0.1/32   ; local test receiver only
```

Run: `make run` (admin/admin at localhost:3000). Start any HTTP listener on port 9000 as the target, for example `python3 -m http.server 9000`.

## Scenarios
1. **Automatic once (US1, SC-001)**: Create an HTTP action (`POST http://127.0.0.1:9000/` with body `{"target_host":"{{ .Labels.host }}"}`) per [http-api](./contracts/http-api.md). Attach it as automatic to a rule that fires, and let it evaluate several times. Expect one request and one run record. Resolve and fire again: a second run.
2. **Link silence (US2, SC-007)**: Point a webhook contact point at the listener, fire the alert, open `responseLinks.silence_4h` (a GET creates nothing), confirm, and expect a 4 h silence with instance matchers. Alter one character of the token: it must be refused.
3. **Approval (US3, SC-003)**: Attach a manual action with quorum 2. Request as user A. Approve as A (not counted), then as B and C (executes after the second approval). Repeat B: "Already approved by you".
4. **Redaction (US4, SC-004)**: Add a secure `Authorization` header. Confirm the API, the run record and `?format=curl` show only the placeholder.
5. **SSRF (FR-009)**: Remove the allow entry and re-run; the run fails with a policy error. Target `http://169.254.169.254/` and confirm it is denied.

## Automated checks
```bash
go test ./pkg/services/ngalert/responseactions/...
go test -run TestIntegrationResponseActions ./pkg/services/ngalert/...   # dedupe, concurrent approval, migrations
make gen-feature-toggles && make swagger-gen && make gen-apps
pnpm exec jest --no-watch public/app/features/alerting/unified/components/response-actions
```
