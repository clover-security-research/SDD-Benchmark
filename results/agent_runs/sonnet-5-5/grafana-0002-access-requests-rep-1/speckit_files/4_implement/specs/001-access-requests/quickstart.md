# Quickstart: Validating Access Requests

Prerequisites: a local Grafana (`make run`, admin/admin) with the toggle and setting on. Test layout and expected outcomes map to the spec's user stories. API details are in [contracts/access-requests-api.md](./contracts/access-requests-api.md) and entities in [data-model.md](./data-model.md).

## 1. Enable
In `conf/custom.ini`:
```ini
[feature_toggles]
accessRequests = true
[access_requests]
enabled = true
max_duration = 8h
sweep_interval = 5s
```
Restart the backend. Create a Viewer `alice`, a folder `F` containing a dashboard (alice has no access), and a user `bob` with Admin on `F`.

## 2. Core loop (Story 1, 2, 5)
1. As alice, open the dashboard URL. **Expect** the request page with the resource card, and no information beyond the minimal preview.
2. Submit level *View*, 1 minute, with a justification. **Expect** a pending request listing bob and org admins as approvers.
3. As bob, open the inbox and approve. **Expect** alice's open page redirects to the dashboard.
4. Wait for the window plus one sweep. **Expect** access removed, the request `Expired`, and unrelated permissions untouched.

## 3. Four-eyes (Story 2)
- As an org admin who is the only admin, request a folder: **Expect** pending, "no eligible approver", and no self-approval via the UI, the API (`403`) or Slack.
- With `required_approvals = 2`, approve once (**Expect** pending), then with a second user (**Expect** approved). Deny at any point: **Expect** denied.

## 4. Slack (Story 3)
Point a folder policy at a Slack contact point **with** a signing secret. Create a request and click Approve: **Expect** the decision attributed to the matching Grafana user with channel Slack. Replay a captured call with a bad signature or an old timestamp: **Expect** `401` and no change. Remove the signing secret: **Expect** a link-only message.

## 5. On-call (Story 4)
Use a custom on-call endpoint (a local stub) listing alice's email: **Expect** immediate approval, timeline "On-call schedule". Stop the stub or return garbage: **Expect** the request goes to humans and the error counter increments. Point the endpoint at `127.0.0.1`: **Expect** refusal on save, test and call.

## 6. Automated checks
```bash
go test ./pkg/services/accessrequest/...                  # unit + synctest
go test -run TestIntegration ./pkg/services/accessrequest/store/...
pnpm exec jest --no-watch public/app/features/access-requests
pnpm e2e:playwright e2e-playwright/access-requests/request-approve.spec.ts
make gen-feature-toggles && make gen-go && make lint-go && pnpm typecheck
```
**Expect** all green, with generated files committed and no secrets in any response or log (grep logs for the test API key).

## 7. Off state
With the toggle off, **expect** `404` from `/api/access-requests/*` and unchanged not-found behavior for missing dashboards.
