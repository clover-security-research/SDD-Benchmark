# Quickstart: Validating Access Requests

**Feature**: `001-access-requests` | **Plan**: [plan.md](./plan.md) | **Contracts**: [http-api](./contracts/http-api.md), [slack-interactions](./contracts/slack-interactions.md), [oncall-source](./contracts/oncall-source.md)

This guide runs the feature end to end on a local Grafana and shows the expected outcome for each user story. It does not repeat implementation detail; see the data model and contracts for that.

## Prerequisites

- A local checkout of this repository with dependencies installed (`pnpm install --frozen-lockfile`) and the Go toolchain pinned in `go.mod`.
- Node version from `.nvmrc`, used through a login shell (see `AGENTS.md`).
- Three test users in the default org: **owner** (Admin on folder *Payments*), **requester** (no access to *Payments*, basic role Viewer), and **orgadmin** (org admin, not a folder Admin).
- A dashboard *Payments latency* inside folder *Payments*, and a second org with one dashboard (for cross-org checks).
- For on-call checks, a local HTTP server that returns a JSON list of emails (see the custom source in the on-call contract).

## 1. Start the services

```bash
make run                   # backend on http://localhost:3000 (admin/admin)
pnpm start                 # frontend dev server
```

Enable the toggle for local testing with the `accessRequests` feature toggle set in `conf/custom.ini` under `[feature_toggles]`, then restart.

Set the rollout options if you want non-defaults (`[access_requests]` section): `max_grant_duration = 8h`, `sweep_interval = 60s`, `cross_org_enabled = true`, `oncall_cache_ttl = 30s`.

**Expected**: with the toggle off, the request page is not offered and the Access requests inbox does not appear.

## 2. Story 1: request access from the page I cannot open

1. Sign in as **requester**. Open the link to *Payments latency*.
2. **Expected**: the request page for that dashboard appears instead of "Dashboard not found" (User Story 1 scenario 1, SC-004).
3. Choose level **Edit**, a duration of 2 hours, and a justification. Submit.
4. **Expected**: the page shows the request as pending and lists the approvers asked and the channels (scenario 2).
5. Repeat with a duration of 24 hours. **Expected**: refused, and the message names the maximum allowed duration (scenario 4).

## 3. Story 2: owners decide

1. Sign in as **owner**. Open the Access requests inbox.
2. **Expected**: the request from step 2 appears; the owner is notified in-app and by email (FR-014).
3. Try to approve as **requester**. **Expected**: refused (FR-009).
4. Approve as **owner**.
5. **Expected**: the requester's request shows *Approved*, and the requester gets an email and an in-app notification (User Story 1 scenario 3).
6. Sign in as **orgadmin**. **Expected**: orgadmin is not asked first and does not see a decision prompt for a request that the folder's owners can decide (User Story 2 scenario 1).

## 4. Story 3: time-boxed access that ends

1. Approve an Editor grant of 15 minutes. As **requester**, confirm you can edit *Payments latency*.
2. Wait for the window to close, or shorten it for testing. **Expected**: within one minute of the end time, the requester can no longer edit, and the request shows *Expired* (scenario 1).
3. Repeat, but revoke early as **owner**. **Expected**: access removed within one minute and the request shows *Revoked* (scenario 3).
4. Test the org role case: set **requester** to Editor via a grant from the home. **Expected**: after the grant ends, the role is Viewer again (scenario 2).
5. Test coexistence: while the grant is active, give **requester** View on the folder by another admin. After the grant ends, **requester** still has View (scenario 4).

Check the server log for `grants reverted` entries with the reason (FR-041).

## 5. Story 4: Slack and email

1. Attach an existing Slack contact point to the *Payments* folder policy. Submit a request.
2. **Expected**: one message with the request card and **Approve** / **Deny** buttons appears in the channel (scenario 1).
3. Click **Approve** as a Slack user whose email matches **owner**. **Expected**: the message shows "Approved by <name> · <elapsed time>", and the requester is notified (scenario 2).
4. Click as a Slack user whose email matches no Grafana user. **Expected**: nothing is recorded, and the clicker sees that they cannot decide (scenario 3).
5. With a signing secret on the contact point, send a click with a bad signature. **Expected**: rejected, nothing changes (scenario 4).
6. Decide from the email link. **Expected**: the decision records channel `email` (scenario 6).

## 6. Story 5: on-call responder

1. Point the *Payments* policy at the local on-call server, with `email_path = $.oncall[*].email`. Use **Test source** first. **Expected**: status and response body are shown (scenario 5).
2. Include **requester**'s email in the response. Request Editor for 2 hours. **Expected**: approved within one minute, recorded as decided by "On-call schedule" (scenario 1).
3. Remove **requester** from the response and request again. **Expected**: pending for normal approvers (scenario 2).
4. Stop the on-call server and request again. **Expected**: falls back to normal approvers; the failure is logged and counted, and nothing is approved (scenario 3).

## 7. Story 6: policies

1. As **owner**, open the *Payments* folder settings and the new policy tab next to *Permissions*. Set two required approvals and a 2-hour maximum. **Expected**: saved (scenario 1).
2. Open a subfolder with no policy. **Expected**: the parent's policy applies (scenario 2).
3. As a user with View only on the folder, open the policy tab. **Expected**: read-only (scenario 3).
4. Save a maximum of 48 hours. **Expected**: saved as the instance maximum, with `capped: true` (scenario 4).

## 8. Story 7 and 8: teams, role elevation and cross-org

- **Team**: from a team page, request membership for a time-boxed window. Approve as a team admin, and confirm removal at the end. A membership held before the request remains.
- **Elevation**: as **requester** (Viewer), request Editor from a dashboard inside *Payments*. **Expected**: the folder's approvers are asked. From the home page, **Expected**: org admins are asked.
- **Disable elevation**: as orgadmin, turn off role elevation for the org. **Expected**: the option is gone from the request page.
- **Cross-org**: from org 1, open a dashboard link in org 2. **Expected**: the request page for org 2 appears. Approve as an org 2 approver; the user joins org 2 with role None plus the requested access. With `cross_org_enabled = false`, **Expected**: a normal not-found error and no request created.

## 9. Automated checks

```bash
# Backend
go test -run TestAccessRequest ./pkg/services/accessrequests/...   # unit tests
go test -run TestIntegrationAccessRequest ./pkg/services/accessrequests/...  # store and migrations (needs a database)
make lint-go

# Frontend
pnpm exec jest --no-watch public/app/features/access-requests
pnpm typecheck
pnpm lint

# E2E
pnpm e2e:playwright e2e-playwright/access-requests/
```

The package and test names above are the planned layout; the task list confirms the exact paths.

## Done when

- Every scenario above produces the expected outcome.
- Each story's *Independent Test* in the spec passes.
- SC-002 (access removed within one minute of end) and SC-003 (no self-approval) are demonstrated in the logs and in the decision timeline.
