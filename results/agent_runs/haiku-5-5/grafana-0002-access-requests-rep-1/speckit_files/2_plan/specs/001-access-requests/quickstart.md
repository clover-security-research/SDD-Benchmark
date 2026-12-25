# Quickstart: Validating Access Requests

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide runs the feature end to end on a local Grafana. It is a validation guide, not an implementation guide. Implementation tasks live in `tasks.md`.

## Prerequisites

- Repository checkout with dependencies installed (`pnpm install --frozen-lockfile`) and Go toolchain matching `go.mod`.
- Node version from `.nvmrc`. Run `pnpm` and Go commands from a login shell so the pinned Node is used (see AGENTS.md, Cursor Cloud notes).
- Optional, for Slack scenarios: a Slack workspace and an app with a bot token and interactivity URL pointing at your Grafana (a tunnel is required for a local instance).
- Optional, for on-call scenarios: a reachable HTTP endpoint that returns JSON with emails (a small local stub is enough).

## Setup

1. Enable the feature toggle and instance settings in `conf/custom.ini`:

   ```ini
   [feature_toggles]
   enable = accessRequests

   [access_requests]
   enabled = true
   max_grant_duration = 8h
   sweep_interval = 30s
   cross_org_enabled = true
   oncall_cache_ttl = 30s
   ```

2. Start backend and frontend:

   ```bash
   make run          # backend on http://localhost:3000, admin/admin
   pnpm start        # frontend dev server
   ```

3. Create the test users and resources:
   - Users `viewer` (Viewer role), `folderadmin` (Viewer role, Admin on folder `Payments`), `orgadmin` (Admin role).
   - Folder `Payments` with dashboard `Checkout latency`.
   - A second org with its own dashboard (for cross-org scenarios).

## Scenario A: Request access from a blocked dashboard (US1, US2)

1. Sign in as `viewer`. Open the `Checkout latency` link.
   - Expect: the request page in place of "Dashboard not found" or the permission error. (FR-002, SC-006)
2. Submit with level `Edit`, duration 2 hours, justification of at least 10 characters.
   - Expect: `201` from `POST /api/access-requests`; the card shows approvers (`folderadmin`) and the channel (web, email).
3. Sign in as `folderadmin`, open the *Access requests* inbox, approve.
   - Expect: state `approved`; `viewer` can edit the dashboard on the next page load (FR-020).
4. Sign in as `folderadmin` and try to decide a request they submitted.
   - Expect: `403` (FR-012, SC-004).
5. Submit a 9-character justification.
   - Expect: `400`.
6. Submit with duration above policy max.
   - Expect: `422` with `maxDurationSeconds` (FR-022).

## Scenario B: Two-approval policy (US2, US10)

1. As `folderadmin`, set a folder policy with `requiredApprovals: 2`, `maxDurationSeconds: 7200` (`PUT /api/access-requests/policies`).
2. Submit a request as `viewer`. Approve as `folderadmin`. Expect `pending`.
3. Approve as a second approver (add `orgadmin` as an approver through the policy). Expect `approved`.
4. Repeat with a deny from one approver. Expect `denied` immediately (US2 scenario 6).

## Scenario C: Grant expiry and revert (US3, SC-003, SC-005)

1. Submit a 2-minute `Editor` request on the folder for `viewer`. Approve.
2. As `orgadmin`, add a separate `Admin` permission to `viewer` on the same folder during the window.
3. Wait until the end time plus up to 60 seconds.
   - Expect: the grant's managed permission is removed, the request is `expired`, and the separate `Admin` permission remains (FR-017, FR-018).
4. Restart Grafana during a second 5-minute window. After restart, expect the grant to revert at its end time within 60 seconds (FR-019, SC-003).

## Scenario D: Role elevation from a dashboard (US6)

1. As `viewer`, open the dashboard `⋯` menu and request `Editor` for 1 hour.
   - Expect: home is the folder of that dashboard (`folderadmin` is approver).
2. Approve. Expect `viewer` to be `Editor`. After the window, expect the role to return to `Viewer` (US6 scenario 3).

## Scenario E: Slack approval (US4)

1. Create a Slack contact point with a bot token (no signing secret). Attach it to the folder policy.
2. Submit a request. Expect one message with **Approve** and **Deny** buttons in the channel (FR-026).
3. Click **Approve** as a Slack user whose email matches the approver.
   - Expect: request approved, message updated to `Approved by <name> · <elapsed>`, requester receives email and in-app notice (FR-040).
4. Add a signing secret to the contact point and send a click with a bad signature. Expect refusal (FR-027).

## Scenario F: On-call auto-approval (US5, SC-001, SC-002)

1. Point a `http_json` on-call source at a stub returning `{"oncall":[{"email":"viewer@example.com"}]}`.
2. Use **Test source** in the policy editor. Expect the status, body and selected emails (FR-032).
3. Attach the source to the folder policy. Submit as `viewer`.
   - Expect: approved within 60 seconds, recorded as `On-call schedule` (FR-029, FR-021).
4. Change the stub to return no matching emails, submit again. Expect `pending`.
5. Stop the stub. Submit again. Expect `pending` and an increase in `grafana_access_requests_oncall_errors_total{source="http_json"}` (FR-031).

## Scenario G: Team membership (US7)

1. As `viewer`, request membership in a team with a time-boxed policy of 30 minutes. Approve.
2. Expect membership. After the window, expect removal, unless the user was already a member before the grant (edge case).

## Scenario H: Cross-org (US8)

1. As a member of org A only, open a dashboard link in org B.
   - Expect: request page for org B (FR-004).
2. Approve. Expect membership in org B with basic role `None` plus the requested access, and the link opens.
3. Set `cross_org_enabled = false`, restart, and open the link.
   - Expect: existing not-found or permission error and no request page (US8 scenario 3).

## Scenario I: Feature disabled (US10 scenario 3)

1. Org admin turns off Access Requests for the org (`PUT /api/access-requests/settings` with `enabled: false`).
2. Open a link that would show a request page.
   - Expect: the existing not-found or permission error; `/api/access-requests` returns `404`.
3. Disable the toggle globally; pending requests are cancelled and active grants still revert on schedule (spec edge case).

## Automated checks

```bash
# Backend: domain and API unit tests
go test -run TestAccessRequest ./pkg/services/accessrequests/...
go test -run TestAccessRequest ./pkg/api/...

# Backend: database matrix (after devenv)
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
make test-go-integration-mysql

# Feature toggle generation
make gen-feature-toggles
make gen-go

# Frontend
pnpm exec jest --no-watch public/app/features/accessRequests
pnpm e2e:playwright e2e/access-requests/request-access.spec.ts

# Lint and types
make lint-go
pnpm lint
pnpm typecheck
```

Expected: all pass. Sweeper and window tests use `testing/synctest`, so they need no real waiting.

## Pass criteria

- Scenarios A through I behave as described.
- No grant is applied without a recorded decision (FR-016) — verify through the timeline.
- No request is decided by its requester (SC-004).
- Revert keeps access granted by others (SC-005).
- Every create, apply, revert and policy change appears in the server log under source `accessrequests` (FR-041).
