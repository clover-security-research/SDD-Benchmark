# Quickstart: Change Events validation

**Feature**: `001-change-events` | **Plan**: [plan.md](./plan.md) | **Contracts**: [ingest](./contracts/ingest.md), [management API](./contracts/management-api.md), [reading changes](./contracts/reading-changes.md) | **Data model**: [data-model.md](./data-model.md)

This guide runs the feature end to end on a local Grafana. It is a validation guide: each scenario says what to run and what should happen. Implementation detail lives in `tasks.md` and the implementation phase.

## Prerequisites

- Repository checked out with the feature branch.
- Go and Node versions as pinned in `go.mod` and `.nvmrc`.
- A local Grafana: `make run` (backend, `localhost:3000`, `admin`/`admin`) and `pnpm start` (frontend dev server).
- The feature toggle enabled for the local instance: `grafana.changeEvents=true` in `conf/custom.ini` under `[feature_toggles]`, or through the environment variable form documented in `contribute/feature-toggles.md`.
- Regenerated code after registering the toggle and changing service wiring: `make gen-feature-toggles` and `make gen-go`.
- Optional, for enrichment scenarios: a GitHub personal access token with read access to one repository, and a reachable repository.

## Setup commands

```bash
# Regenerate after changes (run once, and after each change to registry or wiring)
make gen-feature-toggles
make gen-go

# Start services
make run          # backend with hot reload
pnpm start        # frontend dev server (separate terminal)

# Set shell variables used in the scenarios below
export GRAFANA=http://localhost:3000
export AUTH=admin:admin
```

## Test commands

```bash
# Backend unit tests for the new packages
go test ./pkg/services/changeevents/...
go test ./pkg/api/ -run ChangeSources

# Backend integration tests for the SQL matrix (SQLite runs by default)
make test-go-integration

# Frontend unit tests for the new feature folder
pnpm exec jest --no-watch public/app/features/changes

# Lint and types
make lint-go
pnpm lint
pnpm typecheck
```

## Scenario 1: Create a GitHub source (US1, FR-001, FR-002)

1. Sign in as Org Admin. Open Connections, then Change sources, then New.
2. Choose type GitHub, name it `payments pipeline`, and save.
3. Expect: an ingest URL containing the source's uid, a signing secret shown with a copy action, and GitHub setup instructions.

API equivalent:

```bash
curl -sS -u "$AUTH" -X POST "$GRAFANA/api/change-sources" \
  -H 'Content-Type: application/json' \
  -d '{"name":"payments pipeline","type":"github","defaultLabels":{"service":"payments-api","environment":"prod"}}'
```

Expect `201` with `signingSecret` present in this one response only. A subsequent `GET` must not include it (FR-005, FR-006).

## Scenario 2: Test event through the real ingest path (US1.2)

```bash
curl -sS -u "$AUTH" -X POST "$GRAFANA/api/change-sources/$UID/test-event"
```

Expect `202` with an annotation `id`. Open the change timeline on a dashboard with `$service = payments-api`. The test event appears.

## Scenario 3: Signed GitHub delivery accepted, bad signature rejected (US1.3, US1.4, FR-011, FR-015)

```bash
BODY='{"action":"created","deployment":{"id":1001,"sha":"abc1234","ref":"main","environment":"prod"},"repository":{"full_name":"acme/payments","html_url":"https://github.com/acme/payments"}}'
SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | cut -d' ' -f2)

# Valid signature: expect 202
curl -sS -X POST "$GRAFANA/api/change-sources/ingest/$UID" \
  -H 'Content-Type: application/json' -H 'X-GitHub-Event: deployment' \
  -H "X-Hub-Signature-256: sha256=$SIG" --data-binary "$BODY" -w '\n%{http_code}\n'

# Wrong signature: expect 401 and no new annotation
curl -sS -X POST "$GRAFANA/api/change-sources/ingest/$UID" \
  -H 'Content-Type: application/json' -H 'X-GitHub-Event: deployment' \
  -H 'X-Hub-Signature-256: sha256=deadbeef' --data-binary "$BODY" -w '\n%{http_code}\n'
```

Expect the first to return `202` and the second `401`. Only one change annotation is written.

## Scenario 4: Format recognition and unmapped events (US2, FR-009, FR-010)

| Send | Header or body | Expected format | Expected result |
| --- | --- | --- | --- |
| GitHub deployment | `X-GitHub-Event: deployment` | `github` | `202`, annotation written |
| GitHub star | `X-GitHub-Event: star` | `github` | `202`, `{"ignored":true}`, nothing written |
| GitLab deployment | `X-Gitlab-Event: Deployment Hook` and matching `X-Gitlab-Token` | `gitlab` | `202`, annotation written |
| Argo CD | `User-Agent: argocd-notifications/...` | `argocd` | `202`, annotation written, no signature needed |
| Generic | Timestamp and signature headers | `generic` | `202`, annotation written |

The unmapped star delivery must not cause a `4xx` or `5xx`, because the sending tool would disable its webhook.

## Scenario 5: Disable, rotate, delete and restore (US7, US8)

```bash
# Disable: expect the ingest URL to return 410
curl -sS -u "$AUTH" -X POST "$GRAFANA/api/change-sources/$UID/disable"
curl -sS -X POST "$GRAFANA/api/change-sources/ingest/$UID" -w '\n%{http_code}\n'   # expect 410

# Re-enable, then rotate
curl -sS -u "$AUTH" -X POST "$GRAFANA/api/change-sources/$UID/enable"
curl -sS -u "$AUTH" -X POST "$GRAFANA/api/change-sources/$UID/rotate-secret"      # new secret shown once

# A delivery signed with the old secret is still accepted within 24 hours (expect 202)
# After 24 hours it is rejected (expect 401). Use a time-controlled test instead of waiting.

# Delete then restore; a delivery sent while deleted is still processed
curl -sS -u "$AUTH" -X DELETE "$GRAFANA/api/change-sources/$UID"
curl -sS -u "$AUTH" "$GRAFANA/api/change-sources?state=deleted"
curl -sS -u "$AUTH" -X POST "$GRAFANA/api/change-sources/$UID/restore"
```

## Scenario 6: Quiet mode silences and expires (US5, FR-046 to FR-051)

1. Enable quiet mode on the source with a 15-minute window.
2. Send a deploy-started event for deployment `d1` with service and environment labels.
3. Open the Silences page for the organization. Expect a silence matching the service and environment labels, excluding internal change labels, with the comment `Created by change source payments pipeline for deployment d1`.
4. Send a deploy-finished event for `d1`. Expect the silence to be expired immediately.
5. Send a deploy-started event for `d2`, wait less than the window, send another deploy-started for `d2`, and confirm the window end moved forward.
6. Send a deploy-started event with no service label. Expect no silence created (FR-047).

Timing checks are covered by `testing/synctest` tests. Do not rely on manual waiting for correctness.

## Scenario 7: Multi-organization fan-out (US6, FR-042 to FR-044)

1. Create a second organization and add `admin` to it.
2. On the source, add the second organization under "Also post to".
3. Send one delivery.
4. Expect the change in both organizations with the same labels.
5. Remove the admin from the second organization, send another delivery, and confirm that the first organization still receives it and the failed target is reported.

## Scenario 8: Dashboard markers and Changes drawer (US3, US4, FR-028, FR-029)

1. Create a dashboard with a `service` variable. Confirm the built-in Changes annotation is switched on.
2. Create changes for `payments-api` and `checkout`.
3. Set `$service = payments-api`. Only the `payments-api` marker appears.
4. Change the time range. Markers outside the range disappear.
5. Open the Changes drawer. Filter by text. Expect the list to narrow.
6. Sign in as a Viewer with annotation read. Expect markers, no raw delivery action (FR-034).

## Scenario 9: Enrichment success and failure (US4.1, US4.2, FR-035 to FR-039)

- Success: send a GitHub delivery for a commit in a repository the token can read. Open the detail. Expect commit title, author, pull request number and title, additions and deletions.
- Failure: use a token without read scope. Open the detail. Expect the first 2 KB of the provider's error response.
- Untrusted host: send a delivery whose repository URL points to a host not listed in `trustedEnrichmentHosts`. Expect no request carrying the token to that host and a recorded enrichment error.
- Private address: send a delivery pointing to a loopback address. Expect enrichment blocked unless the administrator allowed private addresses.

## Scenario 10: Raw delivery and copy as curl (US4.4, FR-033)

1. Open a change event as an Org Admin. Choose "View raw delivery". Expect the exact body, formatted as JSON.
2. Choose "Copy as curl". Expect a command that contains the ingest URL and no signing secret and no enrichment token.
3. Open the same event as a Viewer. Expect neither action.

## Scenario 11: Provisioning and limits (US9, FR-053, FR-059)

- Place a provisioning file defining a source for the organization it names, restart, and confirm the source exists with the stated settings.
- Set the per-organization limit to 1, create a second source, and expect the "source limit" error.

## Scenario 12: Feature toggle off (FR-055)

1. Disable `grafana.changeEvents` and restart.
2. Expect the ingest route to return `404`, the management routes to be absent, and no Changes annotation or drawer action to appear.
3. Existing annotations remain visible.

## Expected outcomes summary

| Scenario | Pass condition |
| --- | --- |
| 1 to 2 | Source created, test event visible in the timeline |
| 3 | Valid signature `202`, invalid `401`, one annotation written |
| 4 | Each format recognized, unmapped event `202` and nothing written |
| 5 | `410` after disable, rotation shows secret once, restore keeps history |
| 6 | Silence created with labels and comment, expired on finish, extended on repeat start |
| 7 | Change in every target org; a failing org does not block others |
| 8 | Only matching service markers in range; Viewer sees markers only |
| 9 | Enrichment shown on success, reason shown on failure, tokens never sent to untrusted hosts |
| 10 | Raw body shown to readers only; copied command has no secrets |
| 11 | Provisioned source present; limit enforced |
| 12 | Toggle off hides everything new, existing annotations remain |
