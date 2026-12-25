# Quickstart: Change Events validation

**Feature**: `001-change-events` | **Plan**: [plan.md](plan.md) | **Contracts**: [ingest](contracts/ingest.md), [sources](contracts/change-source-api.md), [reading](contracts/change-events-read.md)

This guide runs the feature end to end on a local Grafana and checks the outcomes the spec asks for. It is a run and validation guide; the implementation steps are in `tasks.md` and the implementation phase.

## Prerequisites

- Repository set up as in `AGENTS.md` (Go and Node per `go.mod` and `.nvmrc`, `pnpm install --frozen-lockfile`).
- Local backing services are not needed; Grafana uses embedded SQLite by default.
- `openssl` and `curl` on the path, for signing test deliveries.

## 1. Start Grafana with the feature on

```bash
export GF_FEATURE_TOGGLES_ENABLE=changeEvents
make run                # backend on http://localhost:3000, login admin/admin
pnpm start              # frontend dev server, in a second terminal
```

**Expected**: the Change sources page appears under Alerting and Administration. With the toggle off, the page is absent and `POST /api/change-events/ingest/x` returns `404`.

## 2. Create a GitHub source and read its ingest address (User Story 1)

In the UI, open the change sources page, choose **New source**, set type GitHub, a title and a default label `service=payments-api`, then save.

**Expected**
- The ingest address `/api/change-events/ingest/<name>` and the signing secret appear with copy controls and GitHub setup steps.
- The secret is visible once in this response. Reloading the page does not show it again (FR-003, FR-051).

Record the source name and the secret in shell variables for the next steps:

```bash
SRC=<source name from the page>
SECRET=<signing secret from the page>
BASE=http://localhost:3000
```

## 3. Send a correctly signed delivery (User Story 1, scenario 2)

```bash
BODY='{"deployment_status":{"state":"success","environment":"prod","description":"payments 1.4.2"},"deployment":{"id":981,"environment":"prod"},"repository":{"full_name":"acme/payments"},"sha":"0123456789abcdef0123456789abcdef01234567"}'
SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.*= //')

curl -s -o /dev/null -w '%{http_code}\n' \
  -H 'Content-Type: application/json' \
  -H 'X-GitHub-Event: deployment_status' \
  -H "X-Hub-Signature-256: sha256=$SIG" \
  --data-binary "$BODY" \
  "$BASE/api/change-events/ingest/$SRC"
```

**Expected**: `202`. Within 5 seconds the change appears on a dashboard whose service variable is `payments-api` with the Changes annotation enabled (SC-002).

## 4. Confirm a wrong signature creates nothing (User Story 1, scenario 4; SC-005)

```bash
curl -s -w '\n%{http_code}\n' \
  -H 'Content-Type: application/json' \
  -H 'X-GitHub-Event: deployment_status' \
  -H 'X-Hub-Signature-256: sha256=0000' \
  --data-binary "$BODY" \
  "$BASE/api/change-events/ingest/$SRC"
```

**Expected**: `401` with `{"message":"unauthenticated"}`. The source's delivery log shows the rejection with the reason (visible to source admins). No new change event.

## 5. Confirm the change is searchable (User Story 3, scenario 5)

```bash
curl -s -u admin:admin "$BASE/api/annotations?tags=change&tags=service:payments-api" | head -c 600
```

**Expected**: the change event, with the `change` tag and `service:payments-api`. The same query without the `service` tag also returns it.

## 6. Check the detail, raw delivery and copy-as-curl (User Story 3)

Open the event from the Changes drawer.

**Expected**
- Message, author, commit and pull request number and title appear when the repository is public and reachable (SC-004). If enrichment fails, the provider error appears instead and the event still exists (FR-034).
- **View raw delivery** shows the body byte-for-byte pretty-printed.
- **Copy as curl** produces a command that, when run, creates a second change event.

## 7. Verify the disabled and deleted behaviour (User Story 6)

```bash
# Disable the source in the UI, then:
curl -s -o /dev/null -w '%{http_code}\n' -H 'X-GitHub-Event: deployment_status' \
  --data-binary "$BODY" "$BASE/api/change-events/ingest/$SRC"
```

**Expected**: `410` and no change event (FR-047, SC-005).

Delete a second source, send a delivery to it, then restore it from **Recently deleted**.

**Expected**: the delivery during deletion returns `202` and is processed, and the restored source's timeline has it (FR-049, SC-008).

## 8. Verify quiet during deploys (User Story 4; SC-006)

On a source with **Quiet during deploys** on and a 15-minute window, send a GitHub `deployment_status` delivery with state `in_progress` for `service=payments-api` and `env=prod`. Then open the Silences page.

**Expected**: a silence matching `service="payments-api"` and `env="prod"` exists with the comment `Created by change source <name> for deployment <id>` and a link to the event, and it ends 15 minutes later.

Send a `success` delivery for the same deployment id.

**Expected**: the silence ends immediately, within one minute at most (SC-006). A `success` delivery with no open window is recorded as an event and changes no silence.

## 9. Verify rate limiting and isolation (FR-018)

Send more than 600 deliveries in one minute to source A.

**Expected**: the excess returns `429` with `Retry-After`. Deliveries to source B in the same minute still return `202`.

## 10. Run the automated checks

```bash
# Backend unit tests for the feature packages
go test ./pkg/services/changeevents/... ./pkg/api/ -run 'TestChangeEvents|TestIngest' -count=1
cd apps/changeevents && go test ./... && cd -

# Backend integration tests (SQL matrix; start backing services first)
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres

# Frontend unit tests for the feature folder
pnpm exec jest --no-watch public/app/features/changeevents

# End-to-end journey (User Story 1)
pnpm e2e:playwright e2e/changeevents/create-source.spec.ts
```

**Expected**: all pass. Test names for the time-based rules (5-minute Generic window, 15-minute silence, 24-hour overlap, 24-hour enrichment cache) use `testing/synctest` and run without sleeps.

## 11. Confirm the toggle is off by default for public preview

```bash
unset GF_FEATURE_TOGGLES_ENABLE
make run
curl -s -o /dev/null -w '%{http_code}\n' -X POST "$BASE/api/change-events/ingest/$SRC"
```

**Expected**: `404`. The feature is hidden and ingest is stopped, and existing annotations are unchanged (FR-056, FR-061).
