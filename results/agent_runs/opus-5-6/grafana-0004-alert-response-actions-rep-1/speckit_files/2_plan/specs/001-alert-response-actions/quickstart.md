# Quickstart: Validating Alert Response Actions

How to prove the feature works end to end. Request formats are in [contracts/](./contracts/) and tables in [data-model.md](./data-model.md).

## Prerequisites

- Go and Node versions from `go.mod` and `.nvmrc`; `pnpm install --frozen-lockfile`.
- Docker, for the multi-replica and database scenarios.
- For scenarios marked **[library]**, a Grafana build that includes the [alerting library change](./contracts/alerting-library.md).

`conf/custom.ini`:

```ini
[feature_toggles]
alertingResponseActions = true

[unified_alerting.response_actions]
enabled = true
# Only for local testing: the receiver below runs on this machine.
allowed_destinations = 127.0.0.1
```

Start the backend with `make run`, the frontend with `pnpm start`, and an HTTP receiver on `127.0.0.1:8080` that logs method, headers and body.

Create three users: an Editor, a Viewer and a second Admin.

## Automated checks

```bash
# Backend: unit tests and the database matrix
go test ./pkg/services/ngalert/actions/... ./pkg/services/ngalert/schedule/... ./pkg/services/ngalert/accesscontrol/...
make devenv sources=postgres_tests,mysql_tests
go test -run 'TestIntegration.*(ResponseAction|ActionRun|ActionEpisode)' ./pkg/services/ngalert/... ./pkg/tests/api/alerting/...
make test-go-integration-postgres
make test-go-integration-mysql

# Frontend
pnpm exec jest --no-watch public/app/features/alerting/unified/response-actions
pnpm typecheck && pnpm lint

# End to end
pnpm e2e:playwright e2e-playwright/alerting-suite/response-actions.spec.ts

# Generated files are up to date
make gen-go gen-feature-toggles gen-apps swagger-gen && git diff --exit-code
```

These must include:

| Test | Proves |
|---|---|
| Three observers share one database; 1,000 episodes with shuffled and delayed ticks, restarts and injected database errors produce 1,000 runs | SC-001 |
| Many goroutines approve one run at once, on each database | SC-006 |
| Every field of a valid link is altered, removed, duplicated or added | SC-005 |
| A planted secret, in all its encodings, is searched for in every table, API response, export and log line | SC-007 |
| Each endpoint and write path is called as each role | SC-008 |
| Blocked workers do not change evaluation timing (`testing/synctest`) | SC-010 |

## Scenario 1: automatic run (Story 1)

1. As Editor, create an HTTP action that posts `{"limit": "{{ .Labels.host }}"}` to the receiver, with a secure `Authorization` header.
2. Test it with sample data, then against a real instance.
3. Attach it in Automatic mode to a rule that uses the TestData data source and returns two hosts.
4. Let the rule fire for at least five evaluations.

**Expected**: one request per host, with the right host. One run per instance on the **Runs** tab. The header shows as set but its value appears nowhere. Resolving and firing again gives one new run per host. Restarting Grafana while firing gives none.

Then change the action's host without entering the header again. **Expected**: saving and testing are both refused.

## Scenario 2: three replicas (SC-001)

Run three replicas on one shared database using `devenv/docker/ha-test-unified-alerting` (see its README). Add the settings above to its Grafana configuration, and use its `webhook-listener.go` as the receiver. Repeat scenario 1 and stop one replica while a run is in progress.

**Expected**: one request per episode. A run whose replica stopped becomes `failed` with "outcome unknown" within about two minutes and is not sent again.

## Scenario 3: response links (Story 2) **[library]**

1. Route the rule to Slack, Teams, email and a webhook contact point.
2. In a private browser window, press **Silence 4h** and confirm.
3. Confirm the same link again.
4. As org admin, turn response links off and open an older link.

**Expected**: the page shows alert, matchers and duration before anything happens. Exactly one matching silence is created. The second confirmation reports the existing silence. After links are off, confirmation is refused.

Also check that fetching the link with `curl` changes nothing, and that Grafana's logs with `router_logging = true` contain no token.

Without the library change, use a test that signs a link from the shared vectors against `POST /links/describe` and `/links/confirm`.

## Scenario 4: manual run (Story 3)

Attach an action in Manual mode, fire the rule, and start it from **Run action** as Editor.

**Expected**: a confirmation, then the result. As Viewer there is no button, and a direct `POST /runs` returns `403`. Sending the same `confirmationId` twice gives one run.

## Scenario 5: approval (Story 4)

1. As Admin, require approval with quorum 2.
2. As Editor, request a run. As the same user, try to approve it.
3. Approve twice as the first Admin, then once as the second.

**Expected**: the requester is refused with a reason. The repeat shows "Already approved by you". The request is sent once, after the second approver.

Also check: an Editor cannot remove approval or change the URL; a basic-auth request to approve is refused; editing the action's body while a run waits does not change what is sent; replacing the credential makes the run fail.

## Scenario 6: history (Story 5)

Open a failed run as Viewer. **Expected**: request, response, approvals and error are visible, with secrets masked. A receiver that echoes the header back shows it masked. **Copy as curl** works in a shell when a label is `$(touch /tmp/pwned)'; echo`, and no file is created. A Viewer without access to the folder cannot see the run.

## Scenario 7: Grafana actions (Story 6)

Run each built-in action, delete its author, and run again. **Expected**: still works. As Editor, creating a Grafana API action is refused. As org admin, a request to `/api/admin/users` or one without a granted permission fails and is recorded.

## Scenario 8: as code and operations (Story 7)

1. Provision an action and rule from YAML (see [configuration](./contracts/configuration.md#file-provisioning)).
2. Update the rule through the ruler, provisioning and Kubernetes APIs without the new field, then with `[]`.
3. Add the receiver's address to `denied_destinations`; then use a public address that redirects to `169.254.169.254`.
4. Turn the toggle off.

**Expected**: attachments survive step 2 until `[]` removes them. Both requests in step 3 are blocked with a reason. With the toggle off, nothing runs, old links are refused, notifications and evaluation work as before, and turning it on again shows the same data.

## Load check (SC-002, SC-010)

Attach an action to 60 firing instances, pointing at a receiver that never answers. Compare `grafana_alerting_rule_evaluation_duration_seconds`, missed evaluations and notification latency with the toggle on and off. **Expected**: no meaningful difference. With a healthy receiver, the 95th percentile of `grafana_alerting_response_action_start_delay_seconds` is below 10 seconds.
