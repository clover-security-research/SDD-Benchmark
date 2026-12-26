# Validate access requests

Use this guide against the implemented feature. Run from the repository root with the Go and Node versions pinned in go.mod and .nvmrc, pnpm, GCC and a disposable Grafana database. Configure a test SMTP inbox. For external-channel cases, use a test Slack workspace with an installed app and an operator-approved deterministic schedule endpoint. Use the [HTTP and UI contract](contracts/http.md) for actions and the [state model](data-model.md) for expected transitions.

## Start the instance

```bash
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=accessRequests make run
```

In a second login shell run `pnpm start` and open `http://localhost:3000`. Sign in as the local administrator. Enable the owning organization's requests under Administration → Users and access → Access requests. Create a Payments folder with a dashboard, a data source and an sre-platform team. Create separate test identities for a role-None requester, two home admins and an unrelated user. Save the dashboard URL and owning org ID. Use separate browser profiles for each actor. Create a second org and a nonmember test user for cross-org cases.

## Acceptance runs

| Run | Actions | Expected observation |
| --- | --- | --- |
| Shared dashboard | Open the denied URL as requester. Choose View for four hours, enter a reason, submit. Open inbox as home admin and approve. | Reviewer sees permitted metadata and the saved summary. Requester receives mail and in-app confirmation, and the open request navigates to the usable dashboard. Verify another private dashboard is still inaccessible. |
| Other targets and disclosure | Repeat from folder and data source links for each offered level, then from team page for Member. Open same record as unrelated user and inspect HTTP bodies as requester. Submit an unknown UID and a mismatched home through the API. | Ordinary target checks enforce exactly the selected level. Private metadata stays absent from restricted payloads. Invalid targets/homes cannot create usable access. |
| Organization boundary | Request from the second org's nonmember using an owning-org link. Approve, then inspect both memberships. Repeat with cross-org disabled and with an ambiguous link. | New owning-org membership has basic role None and only approved access. Original org untouched. Disabled and ambiguous cases produce no grant. |
| Two voters | Set quorum two. Approve via verified Slack, repeat via authenticated email as the same user, then approve via inbox as the second. Repeat with second voter denying. Try an unverifiable Slack click and a requester vote. | Exactly one initial message per destination, one vote per eligible human, one terminal outcome, original message updated and requester notified. Invalid clicks do not decide. |
| Expiry and renewal | Set short duration (e.g. two minutes), approve and use immediate Extend reminder. Approve linked extension before end. In separate runs deny it or let it lapse. Test the four-hour/15-minute boundary with the Go test clock. | Exactly one reminder per end revision. Only approved renewal extends the same active grant. A late renewal needs fresh approval. |
| Provenance and disablement | While grants overlap, independently assign the same level, change a role or add membership. Revoke one grant and disable intake before the other expires. Restart a worker and check access in a separate signed-in session. | Both deadlines and early revocation work with intake off. All independent assignments survive. Grant-only access is gone on next access check after cleanup, by the next expiry check for elapsed grants. |
| Elevation and rota | As org admin delegate Editor for dashboard-routed elevation and configure the schedule. Request as on-call and off-duty users. Repeat with stale result, failed source, Admin beyond delegated ceiling and quorum two. Test source as a home manager. | Authorized single-approval match gives ordinary Editor privileges, median submission-to-usable time below one minute, timeline credits On-call schedule. Other cases remain human-reviewed or reject unauthorized role. Source tests reveal only redacted results. |
| Team permanence | Request Member with finite duration. Repeat with permanent requested before and after enabling it on the team policy. Revoke the permanent grant. | Finite membership ends on schedule. Only explicitly allowed permanent membership has no deadline and it remains revocable. |
| Visibility and telemetry | Inspect requester filters, reviewer inbox, Slack/email notices, metrics, server logs and Enterprise audit sink where available. Remove reviewer authority between votes, cancel a pending request and delete a pending target. | Live permissions govern access and quorum. Cancelled/deleted subjects receive no grant. Counts and timings reflect lifecycle events with bounded labels and credential-free audit entries. |

## Automated validation

Run the proposed feature suites after implementation, with package and spec locations as laid out in the [plan](plan.md).

```bash
go test ./pkg/services/accessrequests/...
pnpm exec jest --no-watch public/app/features/access-requests
pnpm e2e:playwright e2e-playwright/access-requests.spec.ts
```

Run TestIntegration suites on SQLite, PostgreSQL and MySQL using the repository database matrix. Include approve/deny and revoke/expire races, worker restart midway through an authoritative write, a same-level manual edit, stale cache on a second server, and disablement between review and application. Inspect the ordinary target as the requester after each mutation. Test the OSS data source case independently of mocks. Repeat Slack tests for both token and webhook delivery; verify a later Grafana-originated decision edits the original message.

## Rollout measurements

- **SC-001** Record the submission commit time for each eligible on-call request. From a separate requester session poll the ordinary target API until the requested operation succeeds. Record that first success time, sample count, polling interval and timeouts. Calculate the median elapsed seconds across the cohort. The target is below 60 seconds.
- **SC-002** Freeze the access-help ticket query, participating organizations and classification rules before GA. Count matching tickets in the equivalent quarter of the preceding twelve months and the first complete quarter after GA. Report both counts and the percentage reduction against the baseline quarter. Use the measured quarterly count as the denominator. Compare the reduction with the 50% target.
- **SC-003** For each design partner, snapshot standing organization Admin assignments immediately before rollout and at the end of Q3 2027. Exclude active temporary grant contributions at both points. Keep the same organization cohort and count each organization/user pair once. Report starting and ending counts and the change against the 30% reduction target.
- **SC-004** Have a signed-in requester with no prior access start each supported journey from the denied resource page. Record whether they reached usable access without contacting an owner. Repeat cross-org with onboarding enabled and disabled.
- **SC-005** Record direct, inherited, external and overlapping assignments before approval. Check the original resource API from a second authenticated session after revoke and by the next expiry sweep. Compare each result with the surviving assignments. Repeat after an independent same-value write and worker failover.

## Rollout and rollback

Deploy the backend and its additive migrations on every replica before enabling intake. Enable the frontend entry points after the backend is ready. To roll back, disable intake in every participating organization while a cleanup-capable backend is still running. Revoke permanent grants, let finite grants expire or revoke them, and wait for pending applications and cleanup to finish. Check the database before removing the last cleanup-capable replica.

```sql
SELECT status, COUNT(*) FROM access_request_grant GROUP BY status;
SELECT COUNT(*) FROM access_request_contribution;
SELECT COUNT(*) FROM access_request WHERE state = 'applying';
```

Verify zero active grants, zero contributions and zero applying requests. Check ordinary resource access from a separate signed-in session, including independent assignments expected to survive. Keep the additive tables and history through rollback.

The PostgreSQL two-replica acceptance run primed a denial on both replicas, approved on the first and observed a successful dashboard read on the second. After intake was disabled and the first process stopped, the second denied the dashboard read and returned expired history. The drain queries returned one ended grant, zero contributions and zero applying requests.

After the drain, a binary built from the pre-feature revision started on the same PostgreSQL database. Its ordinary dashboard API allowed the administrator and returned 403 for the former grant holder. The access-request settings endpoint returned 404.

On the OSS binary, three separate role-None accounts exercised the Query, Edit and Admin data source levels. Each executed an ordinary query against the approved test data source and was denied the unrelated one. Query could not update the source. Edit and Admin could update it, and only Admin received the UID-scoped permission-management action. A local SMTP inbox received the reviewer link. Opening the request left it pending, and submitting a deliberate authenticated approval recorded the email channel and enabled the dashboard read.

The licensed data source capability check and the installed Slack workspace acceptance run still require their respective deployment credentials. The automated tests cover token and webhook delivery, original-message updates, callback signatures, message binding, verified identity and replay with local provider fixtures.
