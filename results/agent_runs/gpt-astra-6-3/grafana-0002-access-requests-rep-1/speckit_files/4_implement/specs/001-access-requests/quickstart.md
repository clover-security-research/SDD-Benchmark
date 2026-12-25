# Validate access requests after implementation

Use a disposable checkout with Go and Node versions from [the plan](plan.md), pnpm, GCC, SQLite and local SMTP capture. Use test tenants for Slack and schedule providers. Configure an operator-approved test destination. Never use production credentials.

## Start and test

Run from the repository root. Start the frontend in another terminal with `pnpm start`.

```bash
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=accessRequests GF_ACCESS_REQUESTS_ENABLED=true make run
```

Open http://localhost:3000 and sign in as the local administrator. Create two organizations, a parent and child folder, a restricted dashboard, team and test data source. Use separate browser profiles for a None user, Viewer, two independent folder admins and an instance user outside the owning org. Enable requests under Administration → Users and access → Access requests.

```bash
go test -short ./pkg/services/accessrequests/... ./pkg/api -run AccessRequest
go test ./pkg/services/accessrequests/... -run TestIntegration
pnpm exec jest --no-watch --runInBand public/app/features/accessRequests
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
make test-go-integration-mysql
```

Exercise the browser journeys below in Playwright and manually with delivery sandboxes. Compare [HTTP results](contracts/access-requests.md) with [state transitions](data-model.md).

## Acceptance runs

1. Open the restricted link signed out, then sign in as None. Request Edit for four hours with a reason. Check routing, redacted snapshot and notices. Approve as folder admin. Confirm automatic navigation and save a dashboard edit. Repeat for the nonmember and verify None membership appears only on activation. Disable cross-org and expect refusal. Check folder and data source cards, including real Query enforcement.
2. Require two votes on the parent. Approve in Slack and retry as the same user via email. Expect one vote. Finish from the second owner's inbox. Check actor, channel, duration, notices and one grant. Repeat with denial, concurrent final actions, replay and both Slack destination types. Unverified actions require sign-in. Ensure requester votes never count and unrelated accounts cannot read list entries or details.
3. Elevate Viewer to Editor for two minutes. Confirm one immediate reminder. Extend by two minutes and verify access past the initial deadline and Viewer restoration by the revised deadline plus 60 seconds. Repeat with pending extension at expiry, overlapping grants and independent permanent changes before revoke. Check another replica with an existing session. Simulate failed writes and removals, restart workers and verify compensation, visible retry and eventual cleanup.
4. Authorize folder elevation and its schedule at org level. Request two hours of Editor from the dashboard menu. Verify the current responder gets usable access within a minute with On-call schedule attribution. Exercise all provider fixtures, stale, ambiguous, unavailable and off-duty results. Expect human review on uncertainty. Verify redacted source test, denied destinations and cache isolation after edits and across orgs.
5. Override the child to one vote and confirm siblings still require two. Move or delete a pending target and expect cancellation. Configure permanent Member on one team only. Verify no reminder and successful revoke. Disable elevation then intake during pending review. Verify blocked activation, preserved history and ongoing cleanup. Check event history, Enterprise audit and bounded metrics even when delivery fails.

## Outcome checks

Measure SC-001 from submission to effective access for eligible responders including human fallback. Require median under 60 seconds. For SC-005 record every deadline and actual end under normal operation, with zero late beyond one interval, lost independent changes or self-votes. For SC-004 observe ten unaided blocked-link trials and require at least nine successful submissions with correct reviewer and deadline explanations. Track SC-002 from Cloud support records in the first full GA quarter (at most 392 tickets against 3,140 annually). Compare the same design partners' standing Admin counts at rollout and September 30, 2027 for SC-003 (at least 30% reduction).

## Collection and rollout record

These are planned measurements. No production outcomes are inferred from local tests.

| Criterion | Responsible team | Collection date | Evidence |
|---|---|---|---|
| SC-001 | Access management engineering | 2027-02-10 | Median elapsed time between submission and verified use in the preview cohort |
| SC-002 | Cloud support operations | 2027-10-01 | July through September 2027 request-related ticket count |
| SC-003 | Identity product management | 2027-09-30 | Paired standing Admin counts for the rollout cohort |
| SC-004 | Grafana UX research | 2027-02-09 | Ten observed submissions from a blocked resource |
| SC-005 | Access management engineering | 2027-02-09 | Reversal times, independent assignment survival and self-vote checks across replicas |

Deploy the additive migration and backend on all replicas before deploying the frontend. Keep intake disabled until real permission checks, provider sandboxes and recovery tests pass. To roll back, disable intake in organization settings, retain the backend and workers, and review every active grant in the inbox. Revoke permanent memberships individually and confirm the resulting team and organization memberships against independent assignments before removing any worker. Retain history and the encryption key.

### Local verification on 2026-12-24

The OSS backend was built and exercised on an isolated SQLite instance. A signed-in requester returned to a restricted dashboard after approval and lost Edit access after revocation. The browser journey also covered Editor extension, duplicate vote rejection, two distinct reviewers, permanent team membership, removal and policy reset. A separate API run disabled organization intake while an Edit grant was active. Preview returned 404, the running worker expired the grant, and the dashboard returned 403 before the status page was queried. SQL integration tests also exercised revocation of permanent membership with intake disabled on SQLite, PostgreSQL and MySQL.

These checks used one Grafana process. Multi-replica deployment, external team storage, real Slack, SMTP and on-call provider sandboxes still need verification.
