# Change Events validation guide

Run this guide on a disposable instance after the backend and frontend changes are available. The HTTP shapes are defined in [contracts/](contracts/) and the lifecycle rules in [data-model.md](data-model.md).

## Start Grafana

Use the Go version in `go.mod`, GCC for SQLite, Node from `.nvmrc`, the repository's pnpm version, Bash, curl, jq and Python 3. From the repository root, start the backend in one terminal and the frontend in another.

```bash
GF_FEATURE_TOGGLES_ENABLE=changeEvents make run
```

```bash
pnpm install --frozen-lockfile
pnpm start
```

Visit `http://localhost:3000`. Sign in as a local org admin and create an org viewer with permission to read org annotations. In Administration → Change events, create `payments-ci` with default labels `service=payments` and `env=prod`. Choose GitHub instructions and use **Send test event**. Expect a real marker, the source UID in its tags and the sample's actual delivery format. Exercise the copy controls for the ingest URL and signing secret. In a private Bash session enter the copied values when prompted.

```bash
read -rsp 'Ingest URL: ' INGEST_URL && echo
read -rsp 'Signing secret: ' CHANGE_SECRET && echo
export CHANGE_SECRET
deliver() {
  local body="$1" stamp sig
  stamp=$(date +%s)
  sig=$(printf '%s.%s' "$stamp" "$body" | python3 -c 'import hashlib,hmac,os,sys; print(hmac.new(os.environ["CHANGE_SECRET"].encode(),sys.stdin.buffer.read(),hashlib.sha256).hexdigest())')
  curl -sS -H 'Content-Type: application/json' \
    -H "X-Grafana-Signature: t=$stamp,v1=$sig" \
    --data-binary "$body" -w '\nHTTP %{http_code}\n' "$INGEST_URL"
}
deliver '{"kind":"custom","message":"Payments release smoke","labels":{"env":"stage"}}'
```

Expect HTTP 202 with an event ID. Within five seconds, use a dashboard drawer set to the last 15 minutes or run the following as the viewer (curl prompts for the local viewer password). The event should have the source's service, the delivery's environment, the raw body and format Generic.

```bash
curl -fsS -u viewer --get http://localhost:3000/api/change-events \
  --data-urlencode 'service=payments' --data-urlencode 'env=stage' \
  --data-urlencode 'q=Payments release smoke' | jq '.items'
```

## Acceptance walkthroughs

1. **Mixed providers.** Use the setup instructions on the same source to connect a disposable GitHub or GitLab repository and Argo CD application. Use an address reachable from each test publisher over HTTPS. Push to the default branch and start a sync. Check for a config change and deployment start with the same source and distinct formats. Send a release hook, a non-default-branch push and an unsupported hook from a configured publisher. Only the release adds a marker. Repeat a supported Generic request with an invalid signature and verify rejection and unchanged counts for events, enrichment and silences.
2. **Investigation.** Link one dashboard/folder and create a new dashboard with a service variable. Confirm both show Changes automatically. Enable Changes manually on an existing unlinked dashboard. Seed two services and two environments, plus a source-wide event from a source without a service default. Use a default-branch commit associated with a pull or merge request on an authorized, readable repository. As the viewer, select service, environment and time range, narrow by text, and read author, title, review number and diff counts from the matching marker. Inspect its raw JSON. Explore's drawer and Annotations query tagged `change` should agree for the same filters, with graph markers opt-in. A service alert rule should show its last six hours. Check that the viewer cannot retrieve source secrets or credential-bearing replay commands. As an authorized source reader in the owner org, use **Copy as curl** and confirm the replay reaches ingest.
3. **Quiet during deploys.** With the option off, send a start and check that only the marker appears. Enable it with a short window. Run the following calls individually while observing Alerting → Silences and matching and unrelated firing test alerts. After the second start, the same local silence has a later end. Finish expires it immediately. Check its event link and creator text. Repeat with a failure, and again with no completion, allowing the window to expire. Missing deployment IDs, empty matchers and orphan completions leave existing windows alone. Use the Go tests with a controlled clock for boundary times.

   ```bash
   deliver '{"kind":"deploy.started","message":"Wave 1","deploymentId":"roll-17"}'
   deliver '{"kind":"deploy.started","message":"Wave 2","deploymentId":"roll-17"}'
   deliver '{"kind":"deploy.finished","message":"Available","deploymentId":"roll-17"}'
   ```

4. **Shared source.** Give the configuring user membership in 14 target orgs. Authorize incoming events and silences in each target as its admin. Keep a fifteenth target unlisted. Remove the configuring user's memberships and send a new start. Expect one matching annotation and one independent window in the owner and each approved org, and neither in the control. Remove one grant, send another wave and verify only the remaining targets extend. An event-only grant should create a marker without a silence.
5. **Recovery and revocation.** Delete an enabled source. Send a start and finish during retention and note the event IDs. Verify neither is published or affects paging. Restore from Recently deleted, check UID, URL, secret and settings, and verify both events appear at their original times without opening a silence. Disable the source, deliver again and expect 410. Delete and restore it while disabled and repeat the check. Exercise expiry and purge, secret rotation's 24-hour overlap and Generic's five-minute timestamp boundary in clock-controlled Go tests.
6. **Operations and management.** Apply the provisioning example from the contracts, restart twice and confirm a single stable UID. Exercise the same fields via the management API and, with a compatible provider build, import and re-apply the Terraform resource. Verify org reader/writer boundaries, duplicate names and configured quotas. Disable enrichment and confirm markers still publish. With a test provider returning errors, confirm the marker remains readable, diagnostics are bounded and response text renders inertly. Check delivery result logs for one record per request and no credential material, and inspect enterprise audit attribution if running an enterprise build.

## Sustained load

Use a disposable instance and k6. Create ten sources on the target instance. Prepare an owner-readable JSON file outside the checkout containing an array of ten objects with `ingestUrl` and `signingSecret`. Set `CHANGE_LOAD_SOURCES` to its absolute path. Save the following as a temporary k6 script and run `k6 run /path/to/change-load.js`. Each request has a unique message. Rotation through ten sources averages 300 deliveries per source per minute under the default 600 limit.

```js
import http from 'k6/http';
import crypto from 'k6/crypto';
import exec from 'k6/execution';
import { check } from 'k6';

const sources = JSON.parse(open(__ENV.CHANGE_LOAD_SOURCES));
export const options = {
  systemTags: ['name', 'status', 'method', 'scenario', 'check', 'expected_response'],
  scenarios: { ingest: { executor: 'constant-arrival-rate', rate: 50, timeUnit: '1s',
    duration: '2m', preAllocatedVUs: 100, maxVUs: 100 } },
  thresholds: { http_req_duration: ['p(99)<150'], checks: ['rate==1'], dropped_iterations: ['count==0'] },
};
export default function () {
  const i = exec.scenario.iterationInTest;
  if (i >= 6000) return;
  const source = sources[i % sources.length];
  const body = JSON.stringify({ kind: 'custom', message: 'load-' + i });
  const t = Math.floor(Date.now() / 1000);
  const signature = crypto.hmac('sha256', source.signingSecret, t + '.' + body, 'hex');
  const res = http.post(source.ingestUrl, body, { headers: {
    'Content-Type': 'application/json', 'X-Grafana-Signature': 't=' + t + ',v1=' + signature,
  }, tags: { name: 'change ingest' } });
  check(res, { accepted: r => r.status === 202 && !!r.json('eventId') });
}
```

Expect 6,000 accepted responses, zero dropped iterations and p99 below 150 ms. Scrape the planned processing-lag metric during the run and check that every receipt-to-publication observation is below five seconds, including at drain. Verify all accepted IDs yield one local marker each and that queued work drains after a worker restart. Remove the temporary credential file and test sources after validation. Repeat per instance for HA and check aggregate counts across replicas.

## Regression commands

From the root, run targeted service and frontend tests once their packages exist. For the SQL backend matrix use the repository targets with Docker available.

```bash
go test ./pkg/services/changeevents/...
pnpm exec jest --no-watch -i public/app/features/change-events
make test-go-integration-postgres
make test-go-integration-mysql
```

Also check a pre-existing hand-built annotation on the same dashboard with the feature enabled and disabled. It should preserve its visibility, tags and time in both cases.

## GA reporting

Aggregate the source-count usage report by reporting instance. Divide active instances with at least one configured source by active reporting instances in the same period (target 25%). Compare the count of support tickets classified as deploy-markers against the preceding period of equal length (target 50% reduction). For the IRM measure, join drawer-open interactions to the incident session and count distinct incidents with at least one drawer open, divided by tracked incidents (target 30%). These are release evaluation targets.

## Implementation validation

A single Grafana process accepted two deployment starts and a finish from a signed Generic webhook. Alertmanager returned one active silence with the exact service matcher after each start and an expired silence after the finish. A manual annotation kept its original timestamp, text and tags across restarts with the feature disabled and enabled. The source management API returned 404 while disabled and 200 when re-enabled.

On SQLite with WAL, the first two-minute run after separating Alertmanager reconciliation from the worker transaction accepted all 5,995 requests sent, dropped six iterations and measured 435 ms p99. All 5,995 accepted IDs had one owner annotation after restart. Maximum receipt-to-annotation lag was 879 ms. These results miss the latency and arrival-rate gates.

The separately maintained Grafana Terraform provider at revision `4c78d3c` contained neither change-source resources nor calls to the source API. Its create/import/refresh and grant acceptance tests require a provider build implementing those resources.

An authenticated browser created a source, sent a test delivery, opened the resulting event and displayed its raw JSON. After a restart with the flag disabled, an already active Alertmanager silence retained its exact expiration. Explore also rendered with the Grafana 12.4 frontend and the feature backend. Pairing the new frontend assets directly with the 12.4 backend exposed an existing build-format incompatibility: that backend expects a Swagger manifest entry and a classic JavaScript runtime, while this branch emits ES modules.

The new production UI rendered Explore against a backend binary built from the immediate pre-feature revision. The browser reported no page errors. The SQLite, MySQL and PostgreSQL feature integration tests passed, including source quota contention, credential overlap, recipient isolation, concurrent receipt and restore, and purge at expiry.

The HTTP routing walkthrough delivered a GitHub sample to the owner and fourteen approved organizations, excluded the control organization, and continued publication to the other recipients after one grant was revoked. A second walkthrough enriched a public GitHub merge commit with author, title, review number, additions and deletions. The raw endpoint returned the exact signed bytes and the replay command embedded the same payload. A delivery accepted during soft deletion became visible after restore.

With local SQLite writers serialized, the two-minute k6 run accepted all 6,000 requests at 50/s. It measured 16.46 ms p99 and zero dropped iterations. After restarting the process, the database contained 6,000 distinct delivery IDs, 6,000 owner projections and 6,000 distinct annotation IDs. Maximum publication lag was 2,554 ms. The fixture used SQLite WAL on tmpfs, a 16-connection limit, four idle connections, `GOMAXPROCS=4` for Grafana, and 100 preallocated k6 VUs.

A repeat with the routed metadata search change and the same load settings accepted 6,000 of 6,000 requests with zero dropped iterations and 86.79 ms p99. After restart, all 6,000 delivery IDs had distinct owner annotations and the maximum publication lag was 3,022 ms.
