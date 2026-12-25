# Quickstart: validating Access Requests end to end

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **API**: [contracts/http-api.md](./contracts/http-api.md) | **Settings**: [contracts/configuration.md](./contracts/configuration.md)

A run guide for checking that the feature works once it is built. It contains no implementation. Scenarios are numbered after the user stories in the spec; scenario 1 is the minimum viable check.

## Prerequisites

- Go and Node at the versions pinned in `go.mod` and `.nvmrc`; `pnpm install --frozen-lockfile` done.
- A local mail catcher for email checks: `make devenv sources=maildev` (optional; without SMTP, email is skipped and everything else works). Use the SMTP port that block exposes in the `[smtp]` section below.

## Setup

1. Add to `conf/custom.ini`:

   ```ini
   [access_requests]
   enabled = true
   sweep_interval = 5s

   [feature_toggles]
   grafana.accessRequests = true

   [smtp]
   enabled = true
   host = localhost:1025
   skip_verify = true
   ```

2. Start Grafana: `make run` (backend, `localhost:3000`, `admin`/`admin`) and `pnpm start` (frontend).
3. As `admin`, create:
   - users `ines`, `jonas`, `kemal` and `ravi` with role Viewer;
   - folder **Payments** with dashboard **Latency** in it; give `jonas` Admin on the folder and remove the Viewer and Editor role permissions from it, so `ines` cannot open it;
   - team **sre-platform** with `jonas` as team admin.

The scenarios use the browser. Each can also be driven with `curl -u <user>:<password>` against the routes in the API contract.

## Scenario 1 — request, approve, expire (User Story 1)

| Step | Do | Expect |
|------|----|--------|
| 1 | As `ines`, open the URL of **Latency** | The request page, not "Dashboard not found". It shows the kind and the identifier from the link and nothing else about the dashboard |
| 2 | Pick **Edit**, 5 minutes, write a justification, submit | "Pending", with the number of people asked and their display names; no email addresses |
| 3 | As `ines`, `GET /api/access-requests/requests/<uid>` | `"view": "requester"`; no `targetSummary`, no `requester.login` |
| 4 | As `ravi`, `GET` the same URL | 404, same body as for a made-up UID |
| 5 | As `jonas`, open *Access requests* | The request is listed with requester, dashboard title, folder path, level, duration and justification |
| 6 | As `jonas`, approve | `ines`'s open page moves to the dashboard within about 5 seconds, and she can edit it |
| 7 | Wait until the window closes, plus up to one minute | Request shows **Expired**; `ines` gets the request page again when opening the link |
| 8 | Open the mail catcher | One email to `jonas` about the new request, emails to `ines` for approval and expiry; links open the request page and decide nothing |

Negative checks:

- As `jonas`, request Admin on a dashboard in **Payments**: refused as unnecessary.
- Open a link to a dashboard UID that does not exist: ordinary not-found, no request page.

## Scenario 2 — policy with two approvals and a maximum (User Story 2)

| Step | Do | Expect |
|------|----|--------|
| 1 | As `jonas`, **Payments** → *Folder actions* → *Approval policy*: two approvals, maximum 2 hours, approvers `jonas` and `kemal` | Saved |
| 2 | As `ines`, request Edit for 4 hours | Refused, with the 2-hour maximum stated |
| 3 | As `ines`, request Edit for 1 hour; as `jonas`, approve | Still **Pending**, one approval shown |
| 4 | As `jonas`, approve again | Refused |
| 5 | As `kemal`, approve | **Approved**; `ines` can edit |
| 6 | As `jonas`, try to enable role elevation on the policy | Refused; the control is read-only for non-org-admins |
| 7 | As `ravi`, `GET /api/access-requests/policies/folder/<uid>` | 404 |
| 8 | Try to save a maximum above the instance ceiling | Refused |
| 9 | As `kemal` (a named approver without access to the folder), request View on **Latency** | `kemal` is not among the people asked; `canDecide` is false; `approve` as `kemal` returns 403; because two approvals are needed and only `jonas` is left, `kemal` is told it cannot currently be fully approved and org admins are asked as well |

## Scenario 3 — on-call automatic approval (User Story 3)

Needs verified email addresses: set `[users] verify_email_enabled = true` and verify `kemal`'s address, or sign `kemal` in through an identity provider.

1. Serve a JSON file such as `{"oncall":[{"email":"kemal@example.com"}]}` from a local HTTP server.
2. As `admin`, edit the **Payments** policy: on-call source **Custom**, the server's URL, path `$.oncall[*].email`. **Expect** a refusal: the address is not permitted.
3. Add the host to `[access_requests] oncall_allowed_endpoints`, restart, save again, and enable role elevation on the policy with `kemal` or the on-call source named.
4. Press **Test source**. **Expect** success, status 200, `kemal`'s address listed, and no stored secret anywhere in the response.
5. As `kemal`, on **Latency**, choose **Request elevation**, Editor, 5 minutes. **Expect** Editor within a minute, the request approved by "On-call schedule", and Viewer again after the window.
6. As `ines` (not on the list), make a resource request for **Latency**. **Expect** it to wait for a human.
7. Stop the HTTP server and repeat step 6 as another user. **Expect** the request to wait for a human and the timeline to show that the on-call check failed.
8. Set the source URL to `http://169.254.169.254/` and to `http://localhost:3000/api/health`. **Expect** both refused on save and on test, even with the earlier host allow-listed.

## Scenario 4 — Slack (User Story 4)

Needs a Slack workspace, an app with a bot token (`chat:write`, `users:read.email`), and a URL at which Slack can reach the local Grafana (a tunnel). Follow [contracts/slack-interactivity.md](./contracts/slack-interactivity.md#setting-it-up-org-admin).

| Step | Do | Expect |
|------|----|--------|
| 1 | Before saving a signing secret, create a request under a policy with the Slack contact point | One message with an **Open in Grafana** link and no buttons |
| 2 | Save the signing secret, create another request | One message with **Approve** and **Deny** |
| 3 | An approver whose Slack email matches their verified Grafana email clicks **Approve** | Request approved by that user, channel "Slack"; message updated, buttons gone |
| 4 | A channel member who is not an approver clicks | Private "not an approver" reply; nothing changes |
| 5 | The requester clicks **Approve** on their own request | Private reply; nothing changes |

Without Slack, the forged-call check still runs locally:

```bash
curl -i -X POST "http://localhost:3000/api/access-requests/slack/actions/<hookId>" \
  -H "X-Slack-Request-Timestamp: $(date +%s)" \
  -H "X-Slack-Signature: v0=0000" \
  --data-urlencode 'payload={"type":"block_actions","user":{"id":"U1"},"actions":[{"action_id":"access_request_approve","value":"<request uid>"}]}'
```

**Expect** 401 with an empty body, identical for a real and a made-up request UID, and the request unchanged.

## Scenario 5 — team membership (User Story 5)

1. As `ravi`, open the **sre-platform** team page and request membership. As `jonas`, approve. **Expect** `ravi` listed as Member; with a time-boxed policy, gone at the end of the window.
2. Allow permanent membership on the team's policy and repeat with another user. **Expect** membership with no end time.

## Scenario 6 — reminder, extension, revoke (User Story 6)

1. With an active 20-minute grant, wait until 15 minutes remain. **Expect** a reminder in the inbox and by email with **Extend**.
2. As the holder, request an extension; as an approver, approve. **Expect** the same grant with a later end time, not beyond the policy maximum counted from the approval.
3. As the holder, try to approve the extension. **Expect** refusal.
4. As an approver, revoke. **Expect** access gone within a minute and the request **Revoked** with the approver's name.

## Scenario 7 — cross-org (User Story 7)

1. Set `[access_requests] allow_cross_org_requests = true`, restart, create a second org with a dashboard.
2. As a user who is only in org 1, open `/d/<uid>` (no `orgId`: Grafana itself answers a link carrying `orgId` for an org the user is not in with a plain 404 before any page loads), or `/access-requests/new?kind=dashboard&uid=<uid>&ownerOrgId=2`. **Expect** the request page naming org 2 and nothing else about the dashboard.
3. Approve as an owner in org 2. **Expect** the user in org 2 with role None and able to open only that dashboard.
4. After expiry. **Expect** the user is no longer a member of org 2.
5. Turn the setting off and repeat step 2. **Expect** the ordinary not-found.

## Scenario 8 — switches and recovery (User Story 8, FR-025, FR-051)

1. With a grant active, set the feature flag off and restart. **Expect** the grant still reverted at its end time and pending requests cancelled.
2. With a grant due in 2 minutes, stop Grafana, wait 5 minutes, start it. **Expect** the grant reverted before the API accepts new requests (creating a request immediately after start returns 503 until the first sweep is done).
3. During a grant that raised `kemal` to Editor, as `admin` set `kemal` to role None. After the window. **Expect** `kemal` still None, and the grant's outcome "superseded".

## Automated checks

| What | Command |
|------|---------|
| Backend unit tests | `go test ./pkg/services/accessrequests/... ./apps/accessrequests/...` |
| Backend API tests (database matrix in CI) | `go test -run TestIntegrationAccessRequests ./pkg/tests/api/accessrequests/` |
| Flag files are current | `make gen-feature-toggles` leaves no diff |
| Wire and app code are current | `make gen-go` and `make gen-apps` leave no diff |
| No new SQL migration | `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden` passes unchanged |
| Backend lint | `make lint-go` |
| Frontend unit tests | `pnpm exec jest --no-watch public/app/features/access-requests` |
| Frontend types, lint, strings | `pnpm typecheck`, `pnpm lint`, `make i18n-extract` leaves no diff |
| End to end | `pnpm e2e:playwright e2e-playwright/various-suite/access-requests.spec.ts` |

Metrics to look at after the scenarios (`/metrics`): `grafana_access_requests_total`, `grafana_access_requests_active_grants` back at 0, `grafana_access_requests_overdue_reverts` at 0.
