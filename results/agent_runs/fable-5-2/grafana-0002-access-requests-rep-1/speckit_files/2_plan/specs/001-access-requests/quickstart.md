# Quickstart: validating Access Requests & Just-in-Time Access

**Feature**: `001-access-requests` — a run-and-verify guide. Interfaces: [contracts/](./contracts/); entities: [data-model.md](./data-model.md); decisions: [research.md](./research.md).

## Prerequisites

- Toolchain per `AGENTS.md` (Go from `go.mod`, Node from `.nvmrc`, GCC for SQLite).
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  accessRequests = true

  [access_requests]
  enabled = true
  sweep_interval = 10s

  [smtp]
  enabled = true
  host = localhost:1025        ; any local mail catcher
  [users]
  verify_email_enabled = true
  ```

- Run: `make run` (backend, `localhost:3000`, `admin`/`admin`) and `pnpm start` (frontend).
- Seed (UI or HTTP API): users `alice` (Viewer), `bob` (Viewer), `carol` (Viewer); folder **Prod** with `bob` as Admin; dashboard **Payments** in **Prod** not visible to Viewers (remove the Viewer/Editor role permissions on the folder); team **SRE** with `bob` as team Admin; a second org **Org B** with a folder admin `dave` and a dashboard.

## Automated checks

```bash
go test ./pkg/services/accessrequest/...                      # unit tests (synctest for sweeper timing)
go test -run TestIntegrationAccessRequest ./pkg/services/accessrequest/...   # SQL-backed (DB matrix in CI)
go test ./pkg/services/sqlstore/migrations/...                # migration IDs golden test
make lint-go
pnpm exec jest --no-watch public/app/features/access-requests
pnpm typecheck && pnpm lint
pnpm e2e:playwright e2e-playwright/access-requests-suite/          # P1 journeys
```

## Manual scenarios

Each lists the outcome that must hold. "Minimal page" = kind + the UID from the URL, nothing else.

### 1. Request → approve → access → expiry (US1, US2, US3)

1. As `alice` open `/d/<payments-uid>`. **Expect** the minimal request page, not "Dashboard not found"; no title, folder or approver names in the page or in any network response.
2. Open `/d/does-not-exist`. **Expect** a page and, after submitting, a confirmation identical in shape and status to step 1/3; nobody is notified.
3. Back on the real dashboard: View, 15 minutes, a justification → submit. **Expect** confirmation; request listed under *Access requests → My requests*; submitting again shows the existing request.
4. As `bob`: **expect** an e-mail and an inbox entry with badge; the e-mail link requires sign-in and changes nothing by itself. Approve.
5. `alice`'s open request page **opens the dashboard within a few seconds**. Timeline shows the decision with actor, time, channel "Grafana".
6. Immediately `alice` gets a reminder with *Extend* (grant ≤ 15 min). After 15 min (+ sweep interval): dashboard is inaccessible again, request `expired`, `alice` notified.

### 2. Nobody decides their own request (US2-6, FR-018)

1. As `bob` (Admin of **Prod**) request Admin on a dashboard in a folder where `bob` is the only admin-equivalent approver other than org admins. **Expect** `bob` not notified as approver, request not in `bob`'s inbox, `POST …/approve` as `bob` refused; org admin can decide.
2. Make `alice` a member of a team listed as approver in **Prod**'s policy; `alice` requests Admin there. **Expect** pending — not auto-approved — and `alice` cannot approve it.
3. Approve an elevation of `carol` to org Admin, then as `carol` try to approve another pending request of `carol`'s. **Expect** refusal.

### 3. Revert is exact (US3-3/4/5/9, SC-005)

1. `alice` holds permanent Edit on dashboard X; grant Admin for 15 min; after expiry **expect** Edit.
2. During a grant window, as an admin set `alice`'s permission on the same dashboard manually (any level). After expiry **expect** the manually set level untouched.
3. Elevate `alice` Viewer → Editor; during the window an org admin sets her role to Admin (or back to Viewer and then Editor again). After expiry **expect** the role exactly as the admin left it.
4. Two overlapping grants (View 15 min, Edit 30 min) on one dashboard: when the first ends **expect** Edit still present; when the second ends **expect** no access.
5. Stop Grafana past a grant's end time, start it. **Expect** revert within one sweep interval.

### 4. Policies (US4)

1. As `bob` open folder **Prod** → *Access requests* tab; set two named approvers, 2 approvals, max 4 h. As `alice` (no Admin on the folder) **expect** no tab and 404 from the policy API.
2. Request from a subfolder without its own policy → parent policy applies; one approval leaves it pending, a second by a different approver approves; the same approver approving twice is refused.
3. As a requester who **can** see the folder, ask 6 h → refused with "maximum is 4h". As a requester who cannot see it, ask 6 h → uniform confirmation; approvers see "exceeds maximum" and cannot approve.
4. Save a policy with max 48 h → refused. Pick a notification destination: only contact points `bob` can read are listed; saving another UID through the API is refused.
5. `POST /api/access-requests` with `home` set to a different folder than the dashboard's → refused; request is never routed to that folder's approvers.
6. Policy change appears in the change record with who/when.

### 5. Elevation and on-call (US5)

1. As org admin create an elevation rule for **Prod** with a `custom` on-call source pointing at a public HTTPS test endpoint returning `{"oncall":["alice@example.com"]}`, expression `oncall`. Give `alice` a verified e-mail equal to that address.
2. As `alice`, from a **Prod** dashboard choose *Request elevation* → Editor, 2 h. **Expect** approval in < 10 s, timeline "On-call schedule", role Editor at once; after the window, Viewer.
3. As `carol` (not on call) → pending for humans. Request Admin as `alice` with `max_auto_role = Editor` → pending.
4. Turn `verify_email_enabled` off, have `carol` change her own e-mail to `alice@example.com` (after renaming `alice`'s) → **expect** no auto-approval.
5. As `bob` (folder admin, not org admin): the folder policy editor offers no elevation settings; `PUT` with elevation fields → 400; `bob` cannot approve an elevation request originating from **Prod**.
6. Point the source at `http://169.254.169.254/latest/meta-data/`, `https://localhost:3000/api/admin/settings`, and a public URL that redirects to an internal address. *Test source* **expects** `destination_not_allowed` / unusable answer each time, with no response body from the internal service; requests fall back to the human path and the error counter increases. Add a host to `oncall_custom_allowed_hosts`, restart → that host works.
7. Change the source URL without re-entering the header value → save refused (`secretRequired`); `GET` policy never returns the secret.
8. Disable elevation for the org → menu item gone, API refuses.

### 6. Slack (US6)

1. Policy with a bot-token Slack contact point and **no** signing secret → message has a link, no buttons.
2. Register the signing secret under *Access requests* settings and set the shown interaction URL in the Slack app → new messages carry Approve / Deny. Click Approve as a Slack user whose workspace e-mail matches eligible approver `bob` → approved, channel "Slack", message rewritten without buttons.
3. Replay the captured request with `curl` → ignored. Send a hand-made payload with the right request UID and channel ID but no / wrong / stale signature → 401, request unchanged. Send a correctly signed payload from a different Slack workspace's secret → 401.
4. Click as the requester, or as a Slack user with no (or more than one) matching Grafana user → private message, no decision.

### 7. Teams and cross-org (US7, US8)

1. `alice` requests to join **SRE** → `bob` approves → member; on expiry removed. If `bob` re-adds her directly during the window → kept.
2. Team policy without *allow permanent* → `permanent: true` refused.
3. With `allow_cross_org_requests = true` and Org B opted in: as `alice` open `/d/<orgB-dashboard>?orgId=<B>` → minimal page, same for a random UID and for a non-existent org ID. `dave` approves (request marked "outside this organisation") → `alice` is in Org B with role None and exactly the requested permission. After expiry both are gone — unless she was given something else in Org B meanwhile.
4. `allow_cross_org_requests = false` → today's behavior, API 404.

### 8. Operators (US9)

1. Toggle or `enabled` off → every entry point gone, pages show today's errors, API 404; a grant made active beforehand is still reverted on time.
2. `max_grant_duration = 1h` → 2 h requests and policies refused.
3. `/metrics` shows the series in [contracts/config-and-rbac.md](./contracts/config-and-rbac.md) §5; logs under `logger=accessrequest` contain each lifecycle step and no justification text or secrets.
4. As `carol` (no relation to a request) `GET /api/access-requests/<uid>` of someone else's request → 404, same as a random UID.
5. Justification `<img src=x onerror=alert(1)> <https://evil.example|click> @channel` → displayed literally in the UI, e-mail and Slack.
