# Quickstart: Validate Alert Response Actions

This guide describes focused validation for the Alert Response Actions implementation. See [the API contract](contracts/response-actions-api.md) for request fields and [the data model](data-model.md) for lifecycle and redaction rules.

## Prerequisites

- A Grafana development checkout with Go and pnpm dependencies installed.
- A local Grafana server using its default embedded SQLite database, with the response-actions preview feature toggle enabled.
- An organization with an Editor, Viewer, and a user granted the dedicated approval permission.
- One Grafana-managed alert rule with a controllable test alert instance.
- A local HTTP test receiver that records requests and returns selectable status codes, response headers, and body sizes. Do not point validation runs at production systems.
- For notification checks, one configured email receiver and, where available, Slack, Microsoft Teams, and webhook test receivers.

## Generate schema and feature-toggle output

After editing CUE schemas, API definitions, or the feature-toggle registry, regenerate derived files:

```bash
make gen-cue
make gen-feature-toggles
make -C apps/alerting/rules generate
make openapi3-gen
pnpm generate-apis
```

Confirm that generated app SDK resources and plugin types preserve `responseActions`, and that the managed-rule form round-trips attachments. The OpenAPI/API-client commands regenerate Grafana's REST clients. The response-action preview flag is `alerting.responseActions`; the operator setting `unified_alerting.response_actions_enabled` must also be enabled.

## Focused backend validation

Run focused service, API, rule-resource, and notification tests:

```bash
go test ./pkg/services/ngalert/responseactions/...
go test ./pkg/services/ngalert/api/...
go test ./apps/alerting/rules/...
```

The implementation tests should cover at least:

1. Create an HTTP action with a protected header, read it back, and verify the value is encrypted at rest and absent from API JSON, logs, run detail, and safe curl output.
2. Render against sample alert data and an accessible real instance; verify missing template inputs fail clearly without dispatching an unintended request.
3. Send an automatic firing event more than once and from competing worker replicas; verify one run for the episode. Verify a resolve attachment runs once only when enabled.
4. Exercise manual run with and without approval, including requester self-approval, unauthorized approver, duplicate approval, rejection, quorum, expiry, and race at expiry.
5. Have the HTTP fixture return success, an unaccepted status, network failure, and server error. Verify retry caps, timeout limits, sanitized errors, and 4 KiB body truncation.
6. Create an action run, delete the action, and verify the run remains readable while the rule cannot create a new run for the deleted action.
7. Apply retention with a controlled clock and verify terminal history is removed at the configured age while pending approvals remain until their two-hour deadline.

## Focused frontend validation

Run the alerting UI tests without watch mode:

```bash
pnpm exec jest --no-watch public/app/features/alerting/unified/components/response-actions
```

Exercise the action library/editor, protected-field update behavior, sample/real-instance test flow, rule attachment inputs and run mode, alert instance run history, permission-based controls, approval view, and safe curl display. Use generated API clients and MSW to cover loading, success, validation, and authorization errors.

## End-to-end scenarios

1. **Create and run**: As an Editor, create an HTTP action, mark a header protected, test it against a sample alert, attach it in manual mode, and run it from a firing alert. Verify request and outcome appear on the instance and rule history; protected values remain hidden.
2. **Automatic deduplication**: Attach an automatic action to a test rule, trigger one firing episode, and replay the same transition across two Grafana replicas. Verify one run record and one external request. Resolve and verify run-on-resolve behavior both off and on.
3. **Notification response safety**: Deliver acknowledgement and silence links in each configured provider. Simulate a mail/chat client prefetching the link with GET and verify no mutation. Confirm via POST and verify the correct alert instance/rule/matcher scope and duration are recorded. Open a run or approval link and verify sign-in is required.
4. **Approval quorum**: Request an approval-gated run with quorum two. Verify it stays pending after one eligible approval, reaches queued only after a second distinct eligible approver, and then executes. Verify requester, unauthorized, duplicate, rejected, and expired decisions cannot execute it.
5. **Access and rate limits**: Read history as a Viewer with rule access, then as a user without rule access. Verify only the former sees it. Exceed the configured organization run limit across concurrent workers and verify excess requests receive a clear rate-limit response without creating duplicate or unbounded jobs.
6. **Provisioning round trip**: Provision a Grafana-managed rule with an attachment, export it, and compare the attachment fields. Verify unsupported/data-source-managed rule inputs are rejected. Exercise the same API representation with the Terraform provider integration once its repository-side schema update is available.

Expected outcomes are defined by the acceptance criteria in [spec.md](spec.md) and status/field contract in [response-actions-api.md](contracts/response-actions-api.md). The focused Go packages, frontend typecheck, and response-action/notification-link component suites have been run successfully. Run the browser end-to-end scenarios against a configured local Grafana and test receiver before release.
