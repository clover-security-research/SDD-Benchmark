# Quickstart: Validate Alert Response Actions

This guide is for validating the implementation after the response-action service, UI, API contract and generated clients are present. See [the data model](data-model.md) and [API contract](contracts/response-actions-api.md) for schemas and authorization details.

## Prerequisites

- Run Grafana with unified alerting enabled and an organization administrator account.
- Enable the `alertingResponseActions` feature toggle and organization-level response-action setting.
- Provide a test HTTP endpoint reachable under the configured Grafana outbound-network policy. Use a non-production endpoint and a credential dedicated to validation.
- Create a Grafana-managed alert rule that can be put into firing state and a user with rule edit/read access.
- For notification checks, configure a non-production Slack, Teams, email, or webhook contact point and a response-enabled notification template.

## Validate action creation, secret handling and test preview

1. As an authorized action editor, create a web request action with a required string input, an HTTPS URL template, a secure authorization header, a 10-second timeout and an accepted 2xx status.
2. Test it first with a sample alert, then with an accessible firing alert instance.
3. Open the action again and verify the credential is shown only as present, never as readable text. Check test results for status, redacted response headers, body preview and duration.
4. Try a missing template variable, an unsafe destination and a timeout above 60 seconds. Each must fail validation/rendering before a request is sent.

**Expected**: Valid test requests reach the endpoint; invalid requests do not. Secure values do not appear in API reads, errors or logs.

## Validate automatic and manual execution

1. Attach the tested action to the Grafana-managed rule in automatic mode and configure inputs.
2. Trigger the alert to firing, wait for at least two rule evaluations, and inspect the alert instance and rule run history.
3. Verify exactly one logical run exists for the firing episode. If running multiple Grafana replicas, verify concurrent observations still produce one run.
4. Attach a second action in manual mode. From an authorized active alert instance, request a manual run and inspect the result from the instance, rule and organization run history.
5. Verify a reader of the rule can view the safe run snapshot, while a user without rule access cannot read the run.

**Expected**: Automatic deduplication is durable; manual runs require authorization; run history is queryable from all specified entry points.

## Validate approval quorum

1. Set a manual action's approval quorum to two and request a run.
2. Attempt approval as the requester; verify it is rejected as ineligible.
3. Approve twice as the same eligible user; verify the second request returns “Already approved by you” without increasing the count.
4. Approve as a second eligible user; verify the run is queued and then executed once.
5. Repeat with a pending run that is rejected and with a pending run whose two-hour deadline passes.

**Expected**: The action never executes before quorum; duplicate/self approval does not count; rejection and expiry are final non-executing states.

## Validate notification response controls

1. Preview a response-enabled notification template using sample alert data. Verify acknowledge and duration/scope-specific silence controls render for the configured channel.
2. Open an acknowledge or silence link in a browser and verify that the landing GET only shows confirmation. Confirm using the page control and verify the resulting alert acknowledgement or silence.
3. Open the same link in a link-preview client or issue a GET without confirming; verify no state changes.
4. Disable organization response links and retry a previously delivered link; verify it cannot apply an operation.
5. Follow a Run or Approve notification link as an unauthenticated user; verify Grafana sign-in is required and the operation is still permission checked after sign-in.

**Expected**: Anonymous access is limited to explicitly confirmed acknowledge/silence; action execution and approval remain authenticated.

## Validate run history and retention

1. Cause one successful and one failed request. Inspect both run records and verify request, trigger, requester, approval history, response status/headers, up to 4 KiB response body, duration, attempt count and sanitized error.
2. Use Copy as curl and verify the request fields match the safe request snapshot and secure headers are redacted for manual replacement.
3. Set a short organization retention value in a disposable test environment, create an old run record, run retention cleanup and verify only expired history is removed.

**Expected**: Run data is visible to associated rule readers, secrets remain redacted, and retention follows the configured duration (30 days by default).

## Automated validation commands

Run from the repository root after implementation:

```bash
go test ./pkg/services/ngalert/responseactions/...
go test ./pkg/services/sqlstore/migrations/ualert/...
pnpm exec jest --no-watch public/app/features/alerting/unified/components/response-actions
make gen-feature-toggles
```

Also run the generated API client/schema verification command selected by the API tooling during implementation. The API contract and affected UI test paths should be kept aligned with the generated resource names.
