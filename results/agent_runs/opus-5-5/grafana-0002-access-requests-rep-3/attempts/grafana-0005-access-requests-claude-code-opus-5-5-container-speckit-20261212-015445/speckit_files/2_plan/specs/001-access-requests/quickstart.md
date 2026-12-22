# Quickstart: validating Access Requests & Just-in-Time Access

How to prove the feature works end to end once implemented. Contracts:
[accessrequests-api.md](./contracts/accessrequests-api.md),
[slack-interactivity.md](./contracts/slack-interactivity.md),
[oncall-sources.md](./contracts/oncall-sources.md),
[configuration.md](./contracts/configuration.md), [ui.md](./contracts/ui.md). Entities:
[data-model.md](./data-model.md).

## Prerequisites

- Go and Node versions as pinned in `go.mod` and `.nvmrc`. `pnpm install --frozen-lockfile`.
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  accessRequests = true

  [access_requests]
  enabled = true
  max_grant_duration = 8h
  sweep_interval = 60s
  ```
- `make run` (backend, http://localhost:3000, admin/admin) and `pnpm start` (frontend).
- Test data (as admin, through the UI or API): folder **Payments** with dashboard **Settlement latency**.
  Users `ines` (Viewer), `jonas` (Viewer + Admin permission on Payments), `kemal` (Viewer), `ravi`
  (Viewer). Team `sre-platform` with an Admin.

## Automated checks

```bash
# Backend unit tests (routing, decide, granter, sweeper, on-call, slack, settings)
go test ./pkg/services/accessrequests/... ./pkg/setting/ -run 'AccessRequest'
go test ./apps/accessrequests/...

# Backend integration (unified storage + SQL matrix; TestIntegration* naming)
go test ./pkg/tests/apis/accessrequests/... -run TestIntegrationAccessRequests

# Feature toggle and generated code are in sync
go test ./pkg/services/featuremgmt/ -run TestFeatureToggleFiles

# Frontend
pnpm exec jest --no-watch public/app/features/accessrequests
pnpm typecheck && pnpm lint

# E2E
pnpm e2e:playwright e2e-playwright/various-suite/access-requests.spec.ts
```

Expected: all pass. The security tests (self-approval, Admin elevation by non-org-admin, forged/replayed
Slack actions, redaction, cross-org oracle) are table-driven in
`pkg/services/accessrequests/*_test.go` and `pkg/tests/apis/accessrequests`, and must be present and
green (SC-004, SC-005, SC-006).

## Manual scenarios

### S1. Core loop (Story 1, SC-001, SC-003)

1. Sign in as `ines` and open the Settlement latency URL. **Expect** the request page (not "Dashboard
   not found"), with the folder path, a level picker and *Jonas* listed as approver. No emails are shown.
2. Pick *Edit*, keep the default duration, enter a justification and submit. **Expect** state *Pending*
   and a new request in `jonas`'s inbox (`/access-requests`, badge count 1) and his email (check the
   SMTP sink, e.g. `make devenv sources=smtp`).
3. As `jonas`, open the request and choose **Approve**. **Expect** `ines`'s page to navigate to the
   dashboard within ~5 s, with edit possible and no re-login.
4. Create another request with duration `1m` (set policy max/default accordingly), approve it and wait
   ≤ 2 min. **Expect** edit to be gone, the request to show *Expired*, and a timeline entry "reverted".
5. Before expiry, give `ines` Admin directly on the dashboard. After expiry **expect** Admin to be kept
   and the timeline to say "not reverted: changed externally".
6. Submit with duration > policy max. **Expect** `400 accessrequests.durationExceedsMax` with the max
   shown.
7. Deny and cancel paths: **expect** *Denied* (requester notified) and *Cancelled* (no longer
   decidable, `409`).

### S2. Policies and four-eyes (Story 2, SC-004)

1. As `jonas`, open Payments → *Access requests* tab and set `requiredApprovals = 2` and max `2h`.
2. As a non-admin, call `GET …/accesspolicies/folder-<uid>`. **Expect** 403/404.
3. New request by `ines`: approve as `jonas`, **expect** still pending with 1 of 2. Approve as `jonas`
   again (or via Slack), **expect** it to still count once. Approve as org admin, **expect** approved.
4. As `jonas`, request Editor elevation from a dashboard in Payments. **Expect** `jonas` not to be
   listed as approver and `decide` by `jonas` to return `403 accessrequests.notApprover`.
5. Request **Admin** elevation as `kemal` from a Payments dashboard. **Expect** only org admins
   listed, and `jonas`'s decide to be rejected.
6. Save a policy with `maxDuration: 48h`. **Expect** a validation error.

### S3. Slack (Story 3, SC-005)

Needs a Slack workspace/app with a bot token, `users:read.email`, and the interactivity URL pointing at
the instance (use a tunnel for local runs). Set `signing_secret` on the Slack contact point and select
it in the Payments policy.

1. Create a request. **Expect** one message with Approve/Deny in the channel.
2. Click Approve as a Slack user whose email maps to `jonas`. **Expect** the message to update to
   "Approved by Jonas …" and the request to be approved with channel `slack`.
3. Replay the captured HTTP request (same body and headers). **Expect** 401 and no change. Change one
   byte, **expect** 401. Send it with a timestamp 6 min old, **expect** 401.
4. Click as an unmapped Slack user. **Expect** an ephemeral refusal and no decision.
5. Remove `signing_secret`. **Expect** new requests to get a link-only message.

### S4. On-call auto-approval (Story 4, SC-002)

1. Start a stub HTTPS on-call endpoint returning `{"oncall":[{"email":"kemal@…"}]}`, and allow-list its
   host in `oncall_allowed_hosts` if it is local. As org admin configure Payments' `onCall` as
   `custom`, selector `oncall[].email`, and run **Test source**. **Expect** `ok`, status 200 and the email
   list (no body).
2. As `kemal`, on Settlement latency → ⋯ → *Request elevation* → Editor, 2h. **Expect** approved in
   < 10 s by "On-call schedule", channel `oncall`, and basic role Editor.
3. Stop the stub. Request again as another user. **Expect** pending, routed to humans, and the metric
   `grafana_access_requests_oncall_lookup_errors_total{source_type="custom"}` incremented.
4. Point the custom URL at `https://127.0.0.1/` without an allow-list. **Expect** the save (or Test) to
   be rejected as `blockedAddress`.
5. Let the elevation expire. **Expect** the role to go back to Viewer. Repeat, demoting `kemal` to None
   during the window. **Expect** None to be kept.

### S5. Org and instance controls (Story 5)

1. Set `max_grant_duration = 48h` and restart. **Expect** a warning log and an effective max of 24h.
2. As org admin, disable the feature for the org. **Expect** inaccessible links to show the old
   behaviour and `POST /requests` to return `403 accessrequests.disabled`.
3. Disable role elevation. **Expect** the ⋯ menu entry to be hidden and create to return
   `403 accessrequests.elevationDisabled`.

### S6–S8. Cross-org, team join, extend/revoke (Stories 6–8)

- Set `allow_cross_org_requests = true`. A user in org A opens an org B dashboard link. **Expect** the
  org B card (title + org name only). After approval, membership in B with role None and only that
  dashboard. After expiry, no longer a member. With the toggle off, **expect** the identical 404 for an
  existing UID and a random UID (SC-006).
- `ravi` requests to join `sre-platform`. A team admin approves, membership is added, and it's removed
  at expiry if time-boxed.
- A 30-minute grant sends a reminder at T-15. **Extend** creates a linked request, and its approval moves
  `endTime`. **Revoke** by approver or requester removes access immediately.

## Observability check

`curl -s localhost:3000/metrics | grep grafana_access_requests_` shows the families listed in
[research.md R17](./research.md), and no label contains user, org or resource identifiers.
