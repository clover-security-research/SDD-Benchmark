# Quickstart — Access Requests & Just-in-Time Access

Use this guide on the implemented backend and frontend together. Use the Go version in `go.mod`, Node in `.nvmrc`, the pnpm version in `package.json`, and a disposable Grafana database. For email checks, run an SMTP test inbox listening on localhost:1025. Use a test Slack workspace with a bot contact point and a separate incoming-webhook contact point. Use test provider credentials or the controlled responses in the backend integration suite.

## Start Grafana

1. In `conf/custom.ini`, add `accessRequests = true` to `[feature_toggles]`. In `[access_requests]`, set `enabled = true`. Keep `max_duration = 8h`, `expiry_check_interval = 60s`, `cross_org_requests = true` and `schedule_cache_ttl = 30s`. In `[smtp]`, set `enabled = true` and `host = localhost:1025`.
2. From the repo root, run `pnpm install --frozen-lockfile` followed by `pnpm start` in a login shell. Run `make run` in a second terminal. Confirm startup with `curl -fsS http://localhost:3000/api/health`. Sign in as a local org admin.
3. In Administration → Users and access → Access requests, enable requests locally. Create a Payments folder with a dashboard, two child folders, a data source and a Payments team. Use two distinct reviewers and a signed-in requester with role None. Set the Payments policy to four hours by default, two approvals, both reviewers and the test Slack contact point. Remove any ordinary read access the requester already has to these resources. Use separate browser profiles for each actor. Record the dashboard UID, folder UID and owning org ID.

## Exercise a blocked link

1. Open the dashboard link as the requester. Check the default duration, choose View, enter a reason and submit. Leave this tab open. Use the filtered My requests page in another tab to find Pending.
2. Open the request from the first reviewer's inbox. Compare the stored snapshot and allowed fields for both viewers. Change the dashboard title and check that the submission snapshot is stable. Independently revoke a reviewer's right to restricted inventory and reload their card to check redaction. Check each eligible reviewer's in-app notification and individual email, and the single initial Slack message.
3. Approve as the first reviewer from a verified Slack button. Open their email link and sign in as the same reviewer. A second attempt leaves one vote and no usable grant. Approve as the second reviewer from the authenticated email page. The card shows both actors and origins in time order, Slack shows the decision and duration, and the requester receives email and in-app updates. Their original tab opens the dashboard automatically. Confirm the normal dashboard endpoint allows View and an ordinary edit remains forbidden.
4. Repeat with a first approval followed by a denial. Expect Denied with zero new grants. Try a webhook-only contact point: its link must require sign-in. A requester who is also a home admin receives no reviewer notification and cannot vote. Disable the only two named approvers, exercise org-admin fallback and leave only one eligible person under a two-vote policy. Check the unavailable-approval state.
5. Open restricted folder and data source links. Check the offered levels, visible path and summary; inspect the response as well as the page for private inventory, connection and destination fields. Submit via the HTTP contract and compare the result with the UI. A nonmember of the owning org may submit an unambiguous cross-org resource request only when enabled. Check membership before approval, None after approval and None after expiry. Disable cross-org requests and repeat preview and submission. Repeat with a missing target and identical UIDs lacking an explicit owner. [Request and integration contracts](contracts/access-requests.md)

## Exercise the remaining workflows

| Scenario | Action and expected result |
| --- | --- |
| Inheritance and limits | Set a parent policy, preview both children, override one and preview again. Check that the sibling still inherits the parent. Try zero duration, a duration just above the effective maximum, a disallowed level, a mismatched home and a permanent resource request through the API. Each must fail without creating a request. |
| End, extend and overlap | Approve a term of 15 minutes or less. Use the activation reminder to request an extension. Confirm the original deadline holds until fresh approval, then advances by the approved term on the same grant. Start another overlapping grant and add a separate direct right. Revoke one grant, expire the other and read the target after each transition. Each independent entitlement survives. Repeat revocation during pending extension and inspect both histories. |
| Restart and disable | Start a timed grant, disable locally and restart the backend across its deadline. Check that admission is closed and overdue access disappears on recovery. Repeat with the instance disabled. To check the normal interval bound separately, leave the server running and verify expiry within one sweep. |
| Team membership | Offer timed Member on the team page, then explicitly allow permanent Member. An approved permanent request gives ordinary membership with no end time. Repeat with an existing independently managed membership and confirm it survives revocation. |
| Incident elevation | Start as a Viewer. Have an org admin delegate Editor at Payments and configure an authorized rota. From the dashboard menu request two hours of Editor. A verified current match records On-call schedule and enables an ordinary Editor action on the next request. An off-duty or unverifiable user stays pending. An unauthorized local policy edit, disabled org elevation or a role above the delegation yields no elevation. Independently change the base role during an active grant and check cleanup preserves it. |
| Schedule test | Test IRM, PagerDuty, both Opsgenie regions and an operator-permitted custom rota through policy settings. Use the same test destination and email selection for preview and decision. Change the policy, then simulate a timeout and an unlisted destination. Check policy-scoped cache isolation, human fallback and that samples, logs and history omit secret values. |
| Operational evidence | Inspect the accessrequests logger, the Enterprise audit sink where available and the configured metrics endpoint. Exercise creation, votes, application, reversion, policy edits and provider failure. Check totals by kind/state, decision latency by channel, active-grant count and errors by source. Measure on-call submit-to-first-successful-ordinary-action across repeated runs for the under-one-minute median. |

## Run the planned regression suites

From the repo root after implementation:

```bash
go test ./pkg/services/accessrequests/...
pnpm exec jest --no-watch public/app/features/access-requests
GRAFANA_URL=http://localhost:3000 pnpm e2e:playwright --project=various e2e-playwright/various-suite/access-requests.spec.ts
```

The Playwright override targets the feature-enabled server and notification fixtures configured above. Use a unique fixture namespace per run. For SQL matrix coverage, with the repository's Docker development services available, run `make test-go-integration-postgres` and `make test-go-integration-mysql`. Use controlled time in Go tests for reminder boundaries, races with expiry, cache lifetime and delivery retries. Exercise simultaneous final votes on separate DB connections and validate ordinary rights from a second Grafana instance after apply and revert. Check the [state transitions and invariants](data-model.md) for each outcome.

Capture quarterly access-help ticket counts and partner standing-org-Admin counts from the same cohorts used for the launch baseline. Compare after the measurement windows in [the specification](spec.md). Local acceptance runs establish functional behavior and timing only.

## Verification measurements

Three eligible dashboard-originated requests used a local HTTPS rota returning the requester's verified email. Elapsed wall time from submission to the first successful ordinary dashboard save was 0.360, 0.107 and 0.145 seconds (median 0.145 seconds). With a three-second grant and a one-second sweep, the first denied save was observed 4.335 seconds after submission, including polling and HTTP overhead. The corresponding committed lifecycle events were 3.804 seconds apart, within one sweep of the deadline. Two Grafana processes sharing the database returned 403, 200 and 403 on the receiving node before approval, after application and after revocation. A cross-org request created membership at None on approval and retained that baseline after expiry.

For SC-002, freeze the design-partner support queues and access-help ticket definition at launch. Count distinct tickets for the first full quarter after GA and compare with 785 per quarter (3,140 across the preceding four quarters). A count of 392 or fewer meets the 50% target. For SC-003, snapshot distinct users with standing org Admin for the same partner cohort before launch and at the end of Q3 2027. Exclude time-limited elevation at both dates and compare the end count divided by the baseline with 0.70. Report changes in cohort coverage alongside both measures.

The multi-session browser run observed the original dashboard tab receive a successful dashboard DTO and display the requested dashboard title after approval. The reviewer received the request in their notification feed. The next ordinary dashboard read after revocation was denied. Component coverage also exercises a newer client receiving 404 from an older server's preview route. Controlled-time integration tests restart the worker with admission disabled and confirm that cleanup restores the standing assignment.
