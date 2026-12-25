# Validate Alert Response Actions

Run these checks on a build containing the feature. Use an isolated Grafana organization, an Editor, a folder Viewer, a user without folder access, two independent approvers and an HTTP job recorder reachable through the organization's approved destinations. The recorder must capture target and attempt count, return a job ID, and allow selecting 400, 503 and delayed responses. Use disposable credential values. For notification checks configure test Slack, Teams, HTML email and webhook receivers.

## Start a single node

From the repository root with the pinned Go, Node and pnpm versions, run in separate terminals:

```bash
GF_FEATURE_TOGGLES_ENABLE=alertingResponseActions make run
```

```bash
pnpm install --frozen-lockfile
pnpm start
```

Open Grafana at localhost:3000. Create a folder, a Grafana-managed rule that can fire independently for two worker labels, and the reader/approver grants described in the [contract](contracts/response-actions.md). Create a reusable HTTP restart action using the worker label in its request and a secure header. Test against sample data and a real instance. Both must show the expected target, response and test marker. Invalid required inputs must leave the recorder count unchanged.

## Exercise three replicas

Use Docker Compose and a locally built image. From the repository root:

```bash
make build-docker-full TAG_SUFFIX= DOCKER_BUILD_ARGS=--load
cd devenv/docker/ha-test-unified-alerting
override=$(mktemp)
{
  echo 'services:'
  for replica in grafana1 grafana2 grafana3; do
    cat <<YAML
  ${replica}:
    image: grafana/grafana:dev
    environment:
      GF_FEATURE_TOGGLES_ENABLE: alertingResponseActions
      GF_UNIFIED_ALERTING_HA_PEERS: grafana1:9094,grafana2:9094,grafana3:9094
      GF_SERVER_ROOT_URL: http://localhost:3010
YAML
  done
} > "$override"
docker compose -f docker-compose.yaml -f "$override" up -d db grafana1 grafana2 grafana3
```

Use ports 3010, 3020 and 3030 to address the replicas separately. Use a reachable Grafana root URL when testing links from a phone. Configure the same controlled rule and job destination in the shared organization. For cleanup, use `docker compose -f docker-compose.yaml -f "$override" down` in the same shell.

| Exercise | Observable pass condition |
|---|---|
| Attach automatic restart. Fire both workers, allow several repeated evaluations, resolve, and fire both again. | Four logical runs and four launches with the correct worker on a healthy recorder. Enable run on resolve and repeat one recovery to see exactly one additional recovery run. |
| Configure two 503 replies followed by success, then a 400 and a lost reply in separate incidents. | Transient automatic failure shows up to three attempts on one run, 400 ends after one, lost reply is visible as an uncertain delivery. Each later episode has a distinct run. |
| Group both workers in one notification. Preview/open every default link without confirming. Confirm acknowledge and each silence as a logged-out responder. Try a template-generated 8h regional matcher and comment. | Zero changes on GET. Each confirmation matches the displayed target, duration and comment. Timeline attribution and supported chat thread feedback match. Verify both Slack transports, Teams, email, webhook keys and inert template previews. |
| Alter a link parameter, disable org buttons and delete a test rule in separate cases. | Confirmation refuses each invalid operation. Re-enabling buttons on a live rule restores availability. |
| Attach a manual rollback. Run from notification after login. Repeat for quorum 1, 2 and 3 with enough distinct eligible reviewers. Send simultaneous final decisions through separate replicas. | No dispatch before quorum. The requester and Viewer cannot vote. A repeat from another client says “Already approved by you”. Exactly one launch follows quorum. In fresh runs, reject or advance a controlled clock two hours, then vote. Neither run launches. Test requests obey the same rules. |
| Return a 400 explaining an empty optional target and echo a disposable secure header in the response. Open the timeline, rule Runs tab and library Runs as the Viewer. | All show the same requester, target and 400. Filters and exports respect folder access. Curl has a local credential substitution. Inspect API, preview, logs and exports for zero occurrences of the credential. The unrelated user cannot fetch a guessed run UID. |
| Round-trip the action and attachments through file provisioning, ruler and App SDK APIs, and the companion provider when available. Read and update a pre-feature rule. | UIDs, typed bindings, trigger and resolve flags survive. Existing rules with no attachments still evaluate. Secure fields read back as indicators. |
| Set a small org cap and retention, exercise two orgs, then disable instance execution. | Each org observes its own shared cap. Expired history disappears while active work survives. Disabling suppresses use. Metrics, usage aggregates and a single terminal log summary agree with recorded runs. |

## Automated and preview checks

Run the backend domain tests and SQL matrix after implementation. Use deterministic time for deadlines and backoff. Include restart between claim and send, restart after dispatch intent, out-of-order evaluation, cross-org target validation, redirect policy, changed approver membership and echoed secret truncation boundaries.

```bash
go test ./pkg/services/ngalert/responseactions/... ./pkg/services/ngalert/accesscontrol/...
make test-go-integration-postgres
pnpm exec jest --no-watch --runInBand public/app/features/alerting/unified
```

Run SQL integration cases on MySQL and SQLite as well. Use RTL/MSW for confirmed public flows and permission-filtered UI states. At preview, observe four design-partner responders without coaching and record completion and their explanations. Pass SC-005 when at least three complete their team's scenario and correctly identify what ran or which decision remains.

### Companion provider round trip

Use `pkg/services/provisioning/alerting/testdata/response_actions.yaml` as the reference for `grafana_alerting_response_action` and the `grafana_rule_group.response_actions` block. On the provider's disposable Grafana 13.3 preview instance:

1. Create the action and rule group with the provider. Read both via the Grafana API and compare the UIDs, request settings, mode and recovery flag to the fixture.
2. Import both resources into fresh provider state. The next plan should have no changes. Verify Grafana reads return only a presence indicator for the protected authorization header.
3. Update the rule through a client that omits the attachment field. Refresh provider state and verify the attachment survives. Explicitly detach it with an empty list, refresh again, then delete the action.
4. Record the tested provider revision, Grafana revision and results here. The companion provider and its maintainers are external to this checkout. Provider validation is pending.

### Local acceptance evidence

The preview ran on three Grafana processes sharing MySQL, with separate HTTP job and notification recorders. A sample submitted through one replica produced one recorded POST and a successful result on another. Two workers each fired, recovered and fired again, producing six distinct automatic launches. Two concurrent reviewers on separate replicas released one protected test. The shared webhook notification contained both workers and distinct per-instance controls. Anonymous confirmation and repeat confirmation succeeded for acknowledgement and all three default silence durations. A request from an older provisioning client preserved attachments on omission and detached them on an explicit empty list.

The receiver transport tests check the grouped Slack bot, Slack incoming webhook, Teams, email and webhook payloads. Live external delivery and the four unaided partner exercises still require participants and their contact points.

The action SQL suites passed against SQLite, PostgreSQL and MySQL. The live checks also exercised the built-in annotation, scoped API request, silence and pause operations. TypeScript checking, Wire generation, OpenAPI validation and both App SDK rule-version snapshots passed. Of 414 unified-alerting Jest suites, 409 passed on the first full run. The five remaining suites passed on targeted reruns after preserving omitted fields in the rule form and supplying the test feature-flag provider.

On the rebuilt three-replica image, the configured review contact point received authenticated approval and rejection links for a protected sample. Two distinct signed-in reviewers confirmed the same approval link. The first left the run pending and the second released one successful attempt.
