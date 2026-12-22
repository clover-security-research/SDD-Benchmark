# Validation quickstart — Change Events

Run these checks after implementing the [HTTP](contracts/http.md) and [UI](contracts/ui.md) contracts. Commands run from the repository root. Use the versions in `go.mod`, `.nvmrc` and `package.json`, plus GCC for SQLite and curl, jq and OpenSSL for the smoke test.

## Start Grafana

```sh
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=changeEvents make run
```

Run `pnpm start` in a second shell for frontend development assets. Sign in at `http://localhost:3000` as a local Org Admin. Use a local test database. Add a source writer, source reader and annotation-only viewer for permission checks. Configure two additional organizations for the smoke test, one authorized target and one unrelated organization. Set up a dashboard with service and environment variables and a labeled alert rule for `checkout` in the owner.

## Submit a real signed Generic delivery

Use a local Grafana API credential with source write permission for setup only. The ingest call uses the source credential. Enter the setup token interactively using `read -rs GRAFANA_TOKEN` in Bash. Run the following in a Bash shell with tracing disabled.

```bash
set -euo pipefail
base=http://localhost:3000
source=$(curl -fsS -H "Authorization: Bearer $GRAFANA_TOKEN" \
  -H 'Content-Type: application/json' \
  --data "$(jq -nc --arg name "checkout-smoke-$(date +%s)" \
    '{name:$name,setupType:"generic",defaultLabels:{service:"checkout",environment:"staging"}}')" \
  "$base/api/change-events/sources")
secret=$(jq -er '.setup.signingSecret' <<<"$source")
ingest_url=$(jq -er '.setup.ingestUrl' <<<"$source")
body=$(jq -nc --arg id "preview-smoke-$(date +%s)" \
  '{kind:"deploy.finished",message:"Checkout smoke release",deliveryId:$id,labels:{environment:"preview"}}')
timestamp=$(date +%s)
signature=$(printf '%s.%s' "$timestamp" "$body" | openssl dgst -sha256 -hmac "$secret" | awk '{print $NF}')
curl -fsS -H 'Content-Type: application/json' \
  -H "X-Grafana-Change-Timestamp: $timestamp" \
  -H "X-Grafana-Change-Signature: sha256=$signature" \
  --data-binary "$body" "$ingest_url"
curl -fsS -H "Authorization: Bearer $GRAFANA_TOKEN" \
  "$base/api/change-events/events?service=checkout&environment=preview&text=Checkout%20smoke"
```

Expect 202 with a tracking ID and one timeline event within five seconds. Repeating the signed request within the timestamp window returns the same ID and keeps a single annotation. The effective environment is `preview` and the service is `checkout`. Try a stale timestamp with a matching signature, an invalid signature and malformed supported JSON with a valid signature. Each creates zero annotations or silences.

## Exercise the user journeys

| Scenario | Run | Expected outcome |
|---|---|---|
| Setup and formats | In Settings, use Send test event, then configure GitHub and Argo CD against the same source. Send a deployment and an Argo sync, then an authenticated unsupported GitHub event. Repeat with GitLab and Generic on their setup paths. Time the setup using the provider instructions. | Each supported format projects under the same source. Unsupported returns 204. At least 90% of trial participants see a first marker within five minutes. |
| Context and permissions | As a viewer, change dashboard time/service/environment, search in the drawer, query the Explore `change` tag and open labeled and unlabeled alert rules. Try the restricted delivery route. Repeat detail as a source writer with destination read access. | Filters and six-hour panel match the contract. An unlabeled rule has no panel. Only the authorized writer sees raw JSON and the local-credential replay template. Existing manual annotations remain visible. |
| Deployment quieting | Enable quieting, send a start with service and deployment ID, resend exactly, send distinct progress and then finish or fail. Trigger matching and unrelated alerts and inspect Silences. Repeat with no terminal and with missing service or deployment ID. | Exactly one eligible window per destination, deadline extends once for distinct progress, matching notifications quiet until close/expiry, link opens the correct event. Missing identifiers and unrelated alerts leave notifications unaffected. |
| Fan-out | Configure owner plus 14 authorized targets. Deliver once, then remove the configuring user's membership and deliver again. Inject one target write failure in integration coverage. | One copy with identical labels per authorized org, zero in the unrelated org. Existing fan-out continues. Only failed work retries. |
| Lifecycle | Rotate signing credentials and simulate overlap expiry in a controlled-time test. Delete, deliver, restore, then disable during queued processing. Repeat disable in Recently deleted and restore. | Old signing secret works only in overlap. Recoverable sources retain settings and delivered events. Disabled sources return 410 for valid credentials and pending writes stop. A restored disabled source remains disabled. |
| Enrichment | Send commits to a public repo, approved authenticated GitLab/GitHub instance and a controlled failing provider. Repeat a result under the same then different authorization scope. | Markers appear before enrichment. Results respect the cap, deadline, cache scope and error limit. Disallowed origins and redirects receive no credentials. |
| Declarative | Provision a source through a test installation's `provisioning/change-events/` file and restart twice. Apply the same source shape with Terraform HTTP management against a separate UID, import/read it, update labels and destroy it. | No duplicate source on reapply. Import reads owner and UID, drift reflects ordinary settings, credentials are absent from state, destroy enters Recently deleted. Native provider validation runs in its provider checkout. |

## Automated and performance checks

```sh
go test ./pkg/services/changeevents/...
go test ./pkg/api/ -run 'Test.*ChangeEvents'
pnpm exec jest --no-watch public/app/features/change-events
GF_FEATURE_TOGGLES_ENABLE=changeEvents pnpm e2e:playwright --project=change-events
```

Run SQL integration coverage in the repository SQLite, PostgreSQL and MySQL environments. Include restart between effect and checkpoint, lease takeover, lifecycle concurrency, cross-org API authorization, annotation retention, same- and mixed-version storage adapter compatibility where applicable, and toggled-off startup. Use controlled clocks for deadline and rotation boundaries. Verify metrics through `/metrics`, redacted delivery logs and the actor recorded in the enterprise audit integration.

For SC-002, drive valid distinct signed deliveries at 50/sec per instance using at least six sources to stay below the default per-source cap. Record acknowledgement latency and poll the relevant organization timeline for visibility. Run with enrichment stalled to verify independence. Expect 99% of acceptances below 150 ms and marker visibility within five seconds of acknowledgement. For SC-005, compare measured adoption, drawer use in IRM incident cohorts and support volume with the pre-preview baselines during rollout.


## Terraform HTTP validation

Run the fixture in `pkg/services/changeevents/testdata/terraform` against a disposable Grafana installation with the preview enabled. Export `TF_VAR_grafana_url`, `TF_VAR_grafana_token`, and optionally `TF_VAR_organization_id` and `TF_VAR_source_uid`. The fixture uses the generic REST provider. Its create preference returns only public configuration.

```sh
terraform init
terraform apply
terraform import -state=import.tfstate restapi_object.source /api/change-events/sources/terraform-change-events
terraform apply -state=import.tfstate -var expected_revision=1 -var environment=production
terraform show -json import.tfstate
terraform destroy -state=import.tfstate -var expected_revision=2 -var environment=production
```

Use the current source revision for each update. Check that the imported state reads the owning organization and source UID, the changed environment is returned by the API, and the create response, read response, and state contain no signing secret or Argo URL. After destroy, verify the source appears in Recently deleted. The import state here is disposable and tracks the same source as the initial apply state.

## Implementation validation record

The Change Events API and service tests passed on SQLite, PostgreSQL 16, and MySQL 8.4. The focused tests covered flag-off behavior, repeated deliveries, lease takeover, interrupted external annotation projection, revision conflicts, fan-out retry isolation, and annotation retention. The frontend production build, dashboard and Explore context, setup, alert rule detail, silence link, and lifecycle journeys were validated with eight Playwright checks in Chromium. The generic Terraform fixture passed apply, import, revision-aware update, state redaction, and soft destroy.

| Criterion | Result |
| --- | --- |
| SC-001 | Automated Settings setup and signed provider journeys passed. The participating-engineer setup trial remains pending. |
| SC-002 | SQLite and PostgreSQL each accepted and projected all 3,000 deliveries offered at 50/sec for 60 seconds with a deliberately stalled enrichment connection. Maximum observed marker visibility lag was 0.81 seconds on SQLite and 1.18 seconds on PostgreSQL. Acknowledgment p99 was 380 ms on SQLite and 304 ms on PostgreSQL. The shares of acknowledgments under 150 ms were 94.1% and 88.3%, respectively. The acknowledgment target remains open. |
| SC-003 | The SQL fan-out trial projected exactly one copy with identical labels in all 15 destination organizations and zero in the unrelated organization. The failed destination retried independently. |
| SC-004 | The rollout journey verified exact matchers, an opening-event link, and expiry on a terminal event. A live matching alert changed from active to suppressed and back to active. An unrelated alert remained active throughout. |
| SC-005 | Rollout adoption, support volume, and IRM comparisons depend on the GA release. |

Change Events uses an off-by-default preview flag. The generic REST fixture exercises the HTTP contract independently of the native Terraform provider release.
