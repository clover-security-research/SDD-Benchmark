# Quickstart: Alert Response Actions

This guide describes validation of the implemented feature. It is not an implementation recipe. The API and state details are in [contracts/alert-response-actions.openapi.yaml](contracts/alert-response-actions.openapi.yaml) and [data-model.md](data-model.md).

## Prerequisites

- A local Grafana checkout with Go and frontend dependencies installed, using the versions pinned by `go.mod` and `.nvmrc`.
- SQLite-backed Grafana running locally (`make run`) with an organization containing two signed-in users: an Editor/action author and a separate approver with approval access. A Viewer account is useful for read-only access checks.
- Enable the proposed `alertingResponseActions` feature toggle for the local instance. The toggle must enable the API, UI, notifier link generation, and worker together.
- A Grafana-managed test alert rule that can be fired and resolved. Keep a rule with at least one label and annotation for template rendering.
- For outbound HTTP scenarios, a controlled test endpoint that records requests and can return chosen status codes, a network failure, or a delayed response. Do not use production credentials or destinations.

## Focused validation commands

Run these focused checks from the repository root:

```bash
go test ./pkg/services/ngalert/actions ./pkg/services/ngalert/state ./pkg/services/ngalert/api
```

Run the alerting service and provisioning packages to cover worker and provisioning changes:

```bash
go test ./pkg/services/ngalert ./pkg/services/ngalert/notifier ./pkg/services/ngalert/provisioning
```

```bash
pnpm exec jest --no-watch --runInBand public/app/features/alerting/unified/actions public/app/features/alerting/routes.test.tsx public/app/features/alerting/unified/rule-editor/responseActions.test.tsx
```

Run the frontend and generated-client checks with `pnpm typecheck` and `pnpm --filter @grafana/api-clients typecheck`. Regenerate the client after editing the contract by running `pnpm exec rtk-query-codegen-openapi ./src/scripts/generate-rtk-apis.ts` from `packages/grafana-api-clients`.

The focused Go command includes the SQL-backed tests for deduplication, leases, approvals, rate admission, and retention. Run it with SQLite by default; use the project SQL integration matrix for backend-specific compatibility.

## End-to-end scenarios

1. **Create, protect, and test an action**: As Editor, create an HTTP action with a required typed input, an alert-label template, and a protected header. Test with sample data and with a recent alert instance. Confirm rendered URL/body and response status/headers/body are visible; the credential value is not returned. Update the protected value and verify the old value cannot be retrieved. Verify default accepted status is 2xx, timeout is 10 seconds, a 60-second timeout is accepted, and a value above 60 seconds is rejected. Attempt a loopback/private or metadata-service destination and verify the test is rejected before network access.
2. **Attach and fire once in HA**: Attach an Automatic action to a Grafana-managed rule with valid inputs. Cause a firing transition, then repeat evaluations and run the same trigger through two Grafana nodes. Verify exactly one automatic run for the alert fingerprint and episode. Resolve the alert with run-on-resolve disabled and verify no resolution run; enable it and repeat, verifying one resolution run. Fire the same instance again and verify the new episode permits one more firing run.
3. **Manual run and retries**: Attach a Manual action and request it from the alert instance as an authorized Editor. Verify the run contains the selected alert context. Return a server error or network failure from the test endpoint and verify at most two retries, a stable run idempotency header, and one final run record. Return an unaccepted client error and verify it is recorded as failed without retry.
4. **Approval concurrency and expiry**: Configure quorum two and request a run. Verify it does not execute while pending. Attempt approval as requester and as a user without approval access; neither counts. Submit duplicate and concurrent approvals from the same eligible user; count only one. Add a second eligible approver and verify execution starts once. Separately reject another run and age a pending run past two hours; neither executes.
5. **Safe notification responses**: Deliver a notification containing acknowledge, one-, four-, and twenty-four-hour silence choices and each manual action. Fetch a response URL as a preview client; verify no change. Open its confirmation page and abandon it; verify no change. Confirm acknowledge and silence as a chat-only responder; verify timeline attribution and requested scope/duration. Change a token parameter, replay a consumed token, disable response links, and remove the referenced rule; each confirmation must be refused. Verify Run and Approve links lead to signed-in Grafana flows.
6. **History, access, retention, and provisioning**: As Viewer with rule-read access, inspect the rule's run history and confirm redactions; verify Viewer cannot create, test, attach, request, or approve. Inspect the same run from alert, rule, and organization history; copy the reproduction command and confirm it contains placeholders only. Verify the response body cap is 4 KiB, the default history retention is 30 days, and a shortened retention removes expired records only. Provision an action definition and rule attachment, restart Grafana, and confirm both are applied with the same validation and permissions as UI/API-created records.

## Expected outcomes

- All mutation paths enforce organization, rule/folder, and action permissions on the server.
- Automatic duplicate count is zero under repeated evaluations and simultaneous multi-node trigger handling.
- Protected values do not appear in browser responses, run history, logs, exports, or reproduction commands.
- Link previews perform no operation, and only a confirmed, valid, unused capability can acknowledge or create the bound silence.
- Failed work remains visible with a sanitized reason; rate-limited requests are explicitly reported rather than dropped.
