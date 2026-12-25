# Quickstart: validating Access Requests

## Prerequisites
- `make run` and `pnpm start` (or a built frontend), admin/admin.
- In `conf/custom.ini`: `[access_requests] enabled = true`, `sweep_interval = 5s`, and `[feature_toggles] accessRequests = true`.
- Users: `admin` (org admin), `fiona` (folder Admin of folder `payments`), `ines` (Viewer, no access to `payments`), `kemal` (Viewer, verified email).

## Automated checks
```bash
go test ./pkg/services/accessrequest/...                      # unit, incl. synctest timing
go test -run TestIntegration ./pkg/services/accessrequest/... ./pkg/api/ -run AccessRequest
make test-go-integration-postgres                              # migrations on Postgres/MySQL
pnpm exec jest --no-watch public/app/features/access-requests
pnpm e2e:playwright e2e-playwright/access-requests/
make gen-go && make gen-feature-toggles && make i18n-extract   # no diff expected
```

## Scenarios (map to spec stories)
1. **US1 core loop**: as `ines` open a dashboard in `payments`. Expect the request page. Request Edit for 2 minutes. As `fiona`, approve on the request page. Ines can edit. After the end plus one sweep, Ines cannot edit and the request shows Expired. Check that a pre-existing separate permission survives.
2. **Self-approval**: as `fiona` request access to another folder where she is the only Admin. Expect org admins asked and no decision by her recorded.
3. **Two approvals**: set `required_approvals = 2` and verify the quorum, an immediate deny, and a 409 on a concurrent second decision.
4. **On-call**: add a custom on-call source (a local stub, with `oncall_allow_private_addresses = true` in dev) that returns Kemal's email. Kemal requests Editor for 2 minutes through *Request elevation*. Expect an automatic approval in seconds. Stop the stub: the request goes to humans. Admin elevation is never auto-approved.
5. **Slack**: configure a Slack contact point with a signing secret and send a signed test payload (see contracts/slack-interactivity.md). An unsigned or stale payload must record nothing.
6. **Policy security**: as `ines`, `PUT /api/access-requests/policies` returns 403. Read back a policy and confirm no secrets. A `test-source` against `http://169.254.169.254/` is refused.
7. **Revert robustness**: change a user's role manually during an elevation, then let it end. The admin's role stays. Kill the server during the window and restart. The grant still ends.
8. **Cross-org**: with `allow_cross_org = true`, a member of org 1 requests a dashboard in org 2 using `?orgId=2`. After approval and after expiry the membership is gone.
9. **Feature off**: toggle off and confirm today's not-found and permission errors.
