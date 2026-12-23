# Quickstart: Access Requests Validation

This guide describes the end-to-end validation expected after the implementation tasks are complete. It does not execute tests or start Grafana as part of the planning step.

## Prerequisites

- A Grafana development checkout with the Go and frontend dependencies installed.
- SQLite for a local run, plus the standard SQL integration matrix for migration coverage.
- Access Requests enabled at instance level and for the test organization. Configure the instance grant maximum to eight hours (the default) and cross-org requests only for the cross-org scenario.
- Two ordinary Grafana users: a requester without target permissions and at least one eligible approver. For the two-approval scenario, use two distinct approvers.
- Optional integration credentials and test endpoints for Slack, IRM, PagerDuty, Opsgenie, and custom HTTPS. Use non-production destinations.
- Slack actions use `GF_ACCESS_REQUESTS_SLACK_SIGNING_SECRET` and `GF_ACCESS_REQUESTS_SLACK_BOT_TOKEN` environment overrides. The configured Slack destination reference is the channel ID; the bot needs `chat:write` for that channel, and the Slack app request URL must point at `/api/access-requests/slack/actions`.

## Start Grafana

1. Configure the Access Requests instance settings and enable its feature toggle in the local development configuration.
2. Start the backend with `make run` from the repository root. The normal local account is `admin` / `admin`.
3. Start the frontend with `pnpm start` in a login shell when exercising the development UI.
4. Sign in as the requester and approver in separate browser sessions. Set each session to the intended organization before creating a request.

## Backend and Frontend Validation Commands

Run these after the implementation adds the documented packages and tests:

```bash
go test ./pkg/services/accessrequests/...
go test ./pkg/api/accessrequests/...
pnpm exec jest --no-watch public/app/features/access-requests
```

For database compatibility, run the Access Requests migration/service integration suite using Grafana's SQL integration test classification and the repository's PostgreSQL/MySQL test setup. A migration succeeds only if all supported dialects create the same constraints and indexes and can upgrade from the preceding schema.

## Scenarios

1. **Direct-link request without read access**: Open a dashboard, folder, or data source URL as a user without its read permission. Confirm the request page loads through the sanitized context endpoint, shows the correct target/home and permitted choices, and reveals no protected content or datasource secret. Submit a request with a justification and valid duration. Confirm it appears in the requester list and authorized approver inbox.
2. **One-approval decision**: Approve a pending request in Grafana. Confirm a single decision finalizes the request, the grant becomes effective through ordinary Grafana authorization, email and in-app delivery records are visible, and history records actor/channel/time.
3. **Two-approval and self-approval**: Configure two approvals. Confirm the requester cannot decide, the first approval leaves the request pending, and a denial by an authorized approver finalizes denial. In a separate request, two distinct approvals produce one grant.
4. **Slack action**: Configure an action-capable Slack destination and mapped approver. Decide a request from the notification. Confirm signature validation, user attribution, exact-notification association, message update, and replay rejection. Confirm an unauthorized or unmapped Slack user cannot decide.
5. **Temporary access ending**: Approve a short-duration request, then exercise the due-grant processor with a due grant. Confirm expiry/revocation removes only grant-owned permission, restores a prior role only when unchanged by other actors, preserves independent access, and writes a visible history event. Confirm a pending extension does not change the active grant end time.
6. **Cross-org access**: Enable cross-org requests at instance and owner-org levels. Request an owner-org target from a non-member user, approve, and confirm the user is added with basic role `None` plus the approved access only. Repeat with either setting disabled and confirm no request is created.
7. **Policy inheritance and authorization**: Configure a folder policy, submit for a descendant folder/dashboard, then add an overriding child policy. Confirm nearest-policy resolution and reject policy mutation by users who administer neither the home nor the organization.
8. **Team membership and permanent option**: Approve a temporary team request and confirm membership removal at expiry without disturbing independently added membership. Permit permanent membership in a team policy and confirm it has no expiry; reject the permanent choice when policy disallows it.
9. **On-call verification**: Test each source configuration. A positive, unambiguous current schedule match approves an eligible request and records the source; a no-match, timeout, invalid response, or provider outage leaves the request on the normal approval path. Confirm custom HTTPS rejects unsafe destinations and oversized/slow responses.
10. **Organization and instance controls**: Disable requests at org level and at instance level in separate runs. Confirm creation and decision routes are unavailable under the disabled scope, role elevation obeys both policy and org settings, and org settings cannot raise the instance maximum above 24 hours.

See [contracts/access-requests.openapi.yaml](contracts/access-requests.openapi.yaml) for the HTTP surface and [data-model.md](data-model.md) for the persistence and state-transition model.
