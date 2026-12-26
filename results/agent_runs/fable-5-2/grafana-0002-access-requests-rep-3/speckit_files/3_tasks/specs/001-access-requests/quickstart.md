# Quickstart: validating Access Requests end to end

**Feature**: `001-access-requests` | Contracts: [http-api](./contracts/http-api.md),
[slack-actions](./contracts/slack-actions.md), [configuration](./contracts/configuration.md),
[ui](./contracts/ui.md) | Data: [data-model.md](./data-model.md)

This guide is for checking the finished feature. It contains no implementation code.

## Prerequisites

- Go and Node versions pinned in `go.mod` and `.nvmrc`; GCC for SQLite.
- `pnpm install --frozen-lockfile`
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  accessRequests = true

  [access_requests]
  enabled = true
  revert_interval = 10s
  ```

- Start: `make run` (backend, `localhost:3000`, `admin`/`admin`) and `pnpm start` (frontend).
- Test users in the main org: `viewer1` (Viewer), `editor1` (Editor), `owner1` (Editor, Admin of
  folder **Payments**), `owner2` (Editor, Admin of folder **Payments**), `admin` (org Admin).
  Folder **Payments** contains dashboard **Checkout latency**; `viewer1` has no permission on the
  folder (remove the default Viewer permission).

## Automated checks

```bash
# Backend unit tests (eligibility, ledger, reverter, Slack verification, destination guard, views)
go test ./pkg/services/accessrequests/...

# Store tests on the SQL matrix
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres   # TestIntegration* under pkg/services/accessrequests

# Generated code is up to date
make gen-go && make gen-feature-toggles && make swagger-gen && git diff --exit-code

# Lint
make lint-go

# Frontend
pnpm exec jest --no-watch public/app/features/access-requests
pnpm typecheck && pnpm lint
pnpm e2e:playwright e2e-playwright/access-requests/core-loop.spec.ts
```

Expected: all pass; `git diff --exit-code` reports no changes after generation.

## Manual scenarios

### 1. Core loop (User Story 1)

1. As `viewer1`, open the link to **Checkout latency**.
   Expect the request page showing only kind, title and who will be asked — no folder path, tags,
   emails or logins.
2. Pick **View**, 1 hour, enter a justification, submit.
   Expect state Pending and "Asked: owner1, owner2".
3. As `owner1`, open Access requests → Inbox, open the request.
   Expect the full card (folder path, requester login/email). Approve.
4. Back in `viewer1`'s tab, without reloading: the dashboard opens within a few seconds.
5. Negative: as `editor1` (not an approver) open the request URL → not found.
6. Negative: as `owner1`, request **Admin** on a dashboard in **Payments** for yourself is refused as
   already held; request something homed on a folder where `owner1` is the only Admin → the request
   goes to org admins and `owner1` cannot decide it.

### 2. Expiry, revoke, restore (User Story 2)

1. Repeat scenario 1 with a 2-minute duration.
   Expect: access during the window; within 2 minutes after the end the dashboard is no longer
   reachable for `viewer1`, the request shows **Expired**, and `viewer1` has a notification.
2. Give `viewer1` **View** on the dashboard by hand, approve a request for **Edit** (2 minutes).
   After expiry `viewer1` still has **View**.
3. During a grant window, as `admin` set `viewer1`'s permission on the dashboard to **Edit** in the
   Permissions tab. After expiry `viewer1` still has **Edit**.
4. During a grant window, as `admin` remove `viewer1`'s permission. Access ends at once and is not
   restored at the end; the request shows **Revoked**.
5. Approve two overlapping elevation grants to Editor (5 and 10 minutes) for `viewer1`. After 5
   minutes the role is still Editor; after 10 minutes it is Viewer.
6. Stop the server during a window, start it after the end time. The grant is reverted in the first
   sweep after start.
7. With an active grant, set `[access_requests] enabled = false` and restart. The grant is still
   reverted at its end time; no Access Requests UI is visible.
8. As `owner1`, press Revoke on an active grant → access is gone on `viewer1`'s next action.

### 3. Policies (User Story 3)

1. As `owner1`, open **Payments** → Access requests tab; set required approvals to 2 and maximum
   duration to 2h. As `viewer1` request 4h → rejected with "maximum 2h". Request 1h; `owner1`
   approves → still Pending; `owner2` approves → Approved.
2. As `editor1` open the same tab URL → not available.
3. Try to save a maximum above the instance maximum → rejected.

### 4. On-call (User Story 4)

1. Run a local stub that answers `{"oncall":[{"email":"viewer1@example.com"}]}` on
   `http://127.0.0.1:8099/now`.
2. As `owner1`, set a custom on-call source with that URL → refused (destination not allowed).
3. Add `oncall_allowed_hosts = 127.0.0.1:8099`, restart, save again; press **Test source** →
   status 200 and the body are shown.
4. As `viewer1` (email verified, see `verify_email_enabled`, or signed in through an IdP) request
   access homed on **Payments** → Approved within seconds, timeline shows "On-call schedule".
5. Stop the stub and request again as another user → normal approval path; a lookup failure is
   logged and `grafana_access_requests_oncall_lookup_failures_total{source="custom"}` increases.
6. As `admin`, enable role elevation on **Payments**. As `owner1`, try to change the on-call source
   → refused. As `viewer1`, use "Request elevation" from **Checkout latency** for Editor →
   auto-approved; for Admin → waits for approvers.
7. With a user whose email is unverified and self-declared → never auto-approved.

### 5. Slack (User Story 5)

1. With an alerting Slack contact point (bot token) selected in the **Payments** policy and no
   signing secret: a new request posts one message with a link and no buttons.
2. As `admin`, add the Slack app's signing secret under Administration → Access requests and set the
   shown request URL in the Slack app. A new request posts Approve/Deny buttons.
3. Click Approve as a Slack user whose email matches `owner1` → request Approved, channel "Slack",
   message updated.
4. Click as a Slack user who is not an approver, or who is the requester → ephemeral refusal, no
   decision.
5. Forged call:

   ```bash
   curl -i -X POST localhost:3000/api/access-requests/slack/actions/<publicId> \
     -H 'X-Slack-Request-Timestamp: 1' -H 'X-Slack-Signature: v0=00' \
     --data-urlencode 'payload={"type":"block_actions"}'
   ```

   Expect `401`, no decision, a `slack.action_rejected` log line.
6. Change the contact point's token → buttons are no longer offered until the secret is re-entered.

### 6. Teams (User Story 6)

As `viewer1`, open a team → Request to join (1 hour). A team admin approves → `viewer1` is a member;
after the window the membership is gone. A user who was already a member keeps the membership.

### 7. Cross-org (User Story 7)

Create org B with a dashboard. As a user who is only in the main org, open its link with `orgId`.
Expect the request page; an approver in org B approves; the user can open that dashboard and nothing
else in org B (role `None`). After expiry the user is no longer a member of org B. Turn
"requests from non-members" off in org B → the link shows today's not-found page.

### 8. Administration and off-switches (User Story 8)

1. As `admin`, disable role elevation → the dashboard menu entry disappears and
   `POST /api/access-requests` with `kind=role` is rejected.
2. Disable the feature for the org → links to inaccessible dashboards show today's page.
3. Remove the toggle → no nav item, tab, menu entry or route exists; `/api/access-requests/*`
   answers `404`.

## Metrics spot check

`curl -s -u admin:admin localhost:3000/metrics | grep grafana_access_requests_` shows the five
series listed in [configuration](./contracts/configuration.md) with the label values exercised above.
