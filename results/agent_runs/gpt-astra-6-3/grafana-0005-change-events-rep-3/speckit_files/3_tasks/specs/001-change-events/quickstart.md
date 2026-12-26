# Validate Change Events after implementation

Use a disposable Grafana instance with the [plan's toolchain](plan.md), SQLite, Grafana Alertmanager, an org admin, a Viewer and a test repository. Enable the preview explicitly. Run from the checkout root in separate terminals after installing dependencies.

```sh
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=changeEvents make run
```

```sh
pnpm start
```

Open http://localhost:3000. In Administration → Change events create payments-ci with the [sample settings](contracts/api.md). Copy the URL and initial secret into a private test session. Send test event and confirm one change annotation and no silence.

## Signed smoke test

Use Bash, curl and OpenSSL against the disposable server only. Enter the copied values at the prompts. Keep shell tracing off.

```bash
read -rsp 'Hook URL ' hook
read -rsp 'Signing secret ' secret
body='{"kind":"deploy.started","message":"payments v2","deploymentId":"42","labels":{"env":"staging"}}'
ts=$(date +%s)
sig=$(printf '%s.%s' "$ts" "$body" | openssl dgst -sha256 -hmac "$secret" -hex | awk '{print $NF}')
curl -i "$hook" -H 'Content-Type: application/json' -H "X-Change-Timestamp: $ts" -H "X-Change-Signature: sha256=$sig" --data-binary "$body"
unset secret hook sig
```

Expect 202 and eventId. Within five seconds find payments v2 under change in Explore with inherited service and staging override. Inspect the [event model](data-model.md). Repeat with an altered body after signing and expect 401 with no downstream work.

## Acceptance exercises

1. Connect GitHub, GitLab and Argo using the same source instructions. Trigger default-branch pushes, a release and a sync. Check detected formats, production fallback and staging override. Verify workflow runs are ignored only after authentication and malformed supported input returns 400.
2. As Viewer inspect a reviewed commit on a new dashboard with a service variable. Check linked folder defaults, service-less visibility, other-service exclusion, hover counts and searchable drawer. Send events with occurredAt five and seven hours ago. Verify the six-hour rule result and eight-hour Explore result. Confirm no debug access through UI, direct API or ordinary annotations. As owner reader inspect JSON, then as writer with credential access copy a fresh replay. Simulate provider timeout and confirm prompt marker and restricted diagnostics.
3. Use a controlled clock to check ±300 seconds, rotation just before and at 24 hours, disabled 410 with either secret, active deletion, repeated restore and purge at day 30. Confirm held events appear once at original time without quieting. Race two workers and inject a rollback after annotation insert.
4. Grant publish and silence in fourteen additional orgs, leave a control unselected and remove the creator. Enable quieting and send starts at minutes zero and ten. Verify fifteen identical projections per event, one silence per org ending at minute 25, exact matchers, comment and link. Fail deployment 42 and check immediate expiry. Repeat with one revoked grant, one transient publication failure, missing ID, empty labels and unrelated alerts. Verify independent retry and no unintended muting.
5. Reconcile the same provisioning file twice and exercise Terraform import, update, disable, delete and restore against a compatible provider. Confirm quota at 100 and unlimited at zero. Disable the feature and verify legacy annotations remain readable.
6. Drive ten sources at five signed requests/s each per instance for ten minutes using the planned Go load fixture, distributing sources across replicas to stay within limits. Record p99 HTTP latency and poll for each event's first visibility. Require below 150 ms p99 and under five seconds to visibility. Separately exceed 600/min on one source and check 429, bounded metrics, one redacted log per delivery and actor audits.

## Automated checks

Run once the planned packages and fixtures exist. Use synctest for time boundaries and the SQL integration matrix for transaction and lease tests.

```sh
go test ./pkg/services/changeevents/... ./pkg/services/provisioning/changeevents/...
go test -run ChangeEvents ./pkg/api/ ./pkg/services/annotations/annotationsimpl/ ./pkg/services/ngalert/notifier/
pnpm exec jest --no-watch --runInBand public/app/features/changeEvents
pnpm e2e:playwright e2e-playwright/change-events.spec.ts
```

Repeat SQL integration tests with the repository PostgreSQL and MySQL test services. Verify legacy annotation rendering, permission denial and feature-off behavior before rollout.
