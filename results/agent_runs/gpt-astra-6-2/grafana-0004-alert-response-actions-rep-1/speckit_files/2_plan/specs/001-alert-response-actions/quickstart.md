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
