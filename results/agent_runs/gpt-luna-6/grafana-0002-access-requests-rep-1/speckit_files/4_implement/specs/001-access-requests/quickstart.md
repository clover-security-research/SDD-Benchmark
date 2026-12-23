# Access Requests Quickstart

This guide validates the end-to-end request, review, and temporary-grant lifecycle after implementation. API payloads and authorization rules are defined in [contracts/access-requests-http.md](contracts/access-requests-http.md); persisted entities and state transitions are defined in [data-model.md](data-model.md).

## Prerequisites

- A local Grafana development build with the Access Requests instance setting enabled and an organization with the feature enabled.
- One valid dashboard/folder or data source target, one team target, and one organization with role elevation enabled.
- A signed-in requester without the target access; one or two independent eligible approvers depending on policy.
- Email configured for notification validation. For interactive Slack validation, a configured Slack contact point and its verified callback integration are required. For on-call validation, a configured resolver test double or supported provider source is required.
- The request and access-control app platform resources registered and persisted by the local app platform storage backend.

Enable the instance feature in the local Grafana configuration before starting the server:

```ini
[access_requests]
enabled = true
cross_organization = false
maximum_duration = 8h
```

Organization feature and role-elevation settings are stored per organization and can be changed from the Access Requests settings page. To resolve a resource owned by another organization, pass its owning organization ID as `orgId` to the context route; the instance must also have `cross_organization = true`.

Set local connection values in the shell without putting credentials in this document:

```bash
export GRAFANA_URL=http://localhost:3000
export REQUESTER_USER=access-requester
export APPROVER_USER=access-approver
```

Use the repository's local test authentication setup or a private local credential store when issuing authenticated API requests. Do not place passwords, Slack signing secrets, or provider credentials in shell history.

## Backend and frontend validation

From the repository root, run focused tests after the implementation has added these packages:

```bash
go test ./pkg/services/accessrequests/...
pnpm exec jest --no-watch public/app/features/accessRequests
```

Expected result: service tests cover policy resolution, request transitions, approval thresholds, requester exclusion, resource disappearance, idempotent callbacks, grant retries, and preservation of independent access. Frontend tests cover request submission, status/timeline display, decision actions, policy constraints, and unavailable/error states.

## Manual API scenarios

The examples below use `curl` with the requester's local Grafana session or an equivalent test authentication helper. Add the authentication option used by your local setup to each command.

1. Resolve a valid target and check that request options use its owning home:

   ```bash
   curl -fsS "$GRAFANA_URL/api/access-requests/context?kind=dashboard&uid=cpu-overview"
   ```

   Expected: safe target summary, approval home, access levels, default/maximum duration, and policy revision. Repeat with a nonexistent UID and expect `404`; no request can be created for it.

   For a resource owned by organization `12`, include `&orgId=12`. When cross-organization requests are disabled, the context lookup is rejected.

2. Submit and approve a one-approval request:

   ```bash
   curl -fsS -X POST "$GRAFANA_URL/api/access-requests" \
     -H 'Content-Type: application/json' \
     -d '{"kind":"resource","target":{"kind":"dashboard","uid":"cpu-overview"},"access":"view","durationSeconds":3600,"justification":"Investigating a production alert"}'
   ```

   As an eligible approver, post an `approve` decision using the returned request UID and resource version. Expected: the decision and actor/channel are recorded, email and in-app notifications are created, and the requester can open the dashboard. The request timeline shows the grant end time.

3. Validate two approvals and four-eyes enforcement:

   Submit under a policy requiring two approvals. Attempt a decision as the requester and expect `403`. One approver approval must leave it pending; a second eligible approval must approve it. In a separate request, one eligible denial must deny immediately. Replaying an earlier action must not change the terminal state.

4. Validate temporary expiry and overlapping independent access:

   In service tests, apply a request-owned permission and then an independently assigned permission for the same effective access. Expire or revoke the request grant. Expected: the request is expired/revoked, only the request-owned contribution is removed, and independent access still authorizes the requester. Advance the test clock to the 15-minute reminder point and confirm one reminder plus an extension request path.

5. Validate cross-organization and role/team routing:

   Request access to a resource owned by another organization with cross-organization requests enabled. Expected: request and policy belong to the owner organization; approval creates membership with no basic role plus the requested access. Disable the instance setting and repeat; expect a clear denial and no request. Submit team and role requests and verify team-owner routing and dashboard-folder/organization home selection.

6. Validate on-call and Slack paths:

   With the on-call resolver returning the requester as currently on call, submit an eligible request. Expected: automatic approval records the schedule as actor and the grant is usable within one minute. Simulate timeout, malformed identity, and provider error; each must remain pending for human review. If Slack is configured, approve and deny from its interactive message; verify verified actor, idempotent callback handling, and message update. A forged, stale, or replayed callback must not decide a request.

## Expected operational checks

- Expiry and reminder workers run on one coordinated Grafana replica per pass, tolerate restart, and retry incomplete grant/delivery work without duplicates.
- Request list APIs paginate and never expose another organization's requests to unrelated users.
- Disabling the instance feature gates request creation and decision operations; disabling an organization gates only that organization's feature operations.
