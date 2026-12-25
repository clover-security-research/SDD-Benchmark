# Quickstart: Support Center validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [support-center-api.md](./contracts/support-center-api.md), [recipe-format.md](./contracts/recipe-format.md)

This guide runs the feature end to end on a local Grafana and states what each scenario must show. It does not repeat the implementation. Use placeholder values where shown in angle brackets.

## Prerequisites

- Go and Node versions as pinned in `go.mod` and `.nvmrc`. Run frontend commands in a login shell (`bash -lc`) so the pinned Node is used.
- Dependencies installed: `pnpm install --frozen-lockfile`.
- For multi-backend checks: `make devenv sources=postgres_tests,mysql_tests`.

## 1. Enable the feature locally

Add to `conf/custom.ini` (not checked in):

```ini
[feature_toggles]
enable = supportCenter

[support_bundles]
server_admin_only = true
org_bundles_enabled = true
share_links_enabled = true
```

Start the backend and frontend:

```bash
make run            # backend on http://localhost:3000 (admin / admin)
pnpm start          # frontend dev server
```

**Expected**: Grafana starts. Administration → Support appears for org administrators. Server admin → Support is unchanged in layout.

## 2. Scenario: org admin creates and downloads an org bundle (US1)

1. Create a user `orgadmin` with the Admin role in the org. Do not make it a server admin.
2. Sign in as `orgadmin`, open Administration → Support, create a bundle with default collectors.
3. Wait until the bundle shows `complete` (target under 1 minute).
4. Download the archive and list it:

```bash
tar -tzf <downloaded-file>.tar.gz
```

**Expected**: the list contains `basic.json` and the server log excerpt file. It does not contain instance-only files (`settings.json`, `plugins.json`). The bundle's `orgId` equals the org id and `scope` is `org`.

5. Sign in as an Editor and as a Viewer in the same org. Open the org support page.

**Expected**: create, download, share and delete are not available. Direct API calls return `403`.

```bash
curl -s -u <orgadmin>:<password> http://localhost:3000/api/org/support-bundles
```

**Expected**: only bundles of that org, newest first.

## 3. Scenario: server admin compatibility (US2, SC-009)

Use the existing request format, which is the regression check:

```bash
curl -s -u admin:admin -H 'Content-Type: application/json' \
  -d '{"collectors":["basic","settings"]}' \
  http://localhost:3000/api/support-bundles
```

**Expected**: status `201`. Response has the same fields as before plus `orgId: 0` and `scope: "instance"`. A bundle created before the feature was enabled still lists as instance-scoped and downloads at its existing link.

## 4. Scenario: connectivity checks (US3)

1. Add two data sources in the org: one that points at a reachable test endpoint, one at an unreachable host (for example `https://unreachable.invalid`).
2. Create an org bundle with the connectivity collector and three additional endpoints.
3. Open the bundle in the viewer.

**Expected**:
- The summary table lists each data source and endpoint with pass or fail, status, DNS result, address, latency and TLS expiry. The unreachable data source shows fail with a reason.
- Each exchange has a "Copy as cURL" action. The copied command repeats the request, and its credential headers show `*********`. The viewer shows a note that secrets are masked.
- An 11th endpoint is refused with the maximum-of-10 message.
- An endpoint that does not respond within 15 s is recorded as `timeout` without delaying others.

Masking check: create a data source with basic authentication, then search the entire extracted archive for the password. **Expected**: no match.

```bash
mkdir -p <empty-dir> && tar -xzf <bundle>.tar.gz -C <empty-dir>
grep -r -l '<password-value>' <empty-dir> || echo "no secret found"
```

Run the grep only on the extracted directory you created. Do not run it on untrusted archives outside that directory.

## 5. Scenario: server log excerpt (US4)

1. Log a known marker message on the server.
2. Create a bundle and open `serverlog` output.

**Expected**: the excerpt contains the marker and at most `server_log_lines` lines (default 2000). `basic.json` contains the replica identifier.

## 6. Scenario: viewer and share link (US5)

1. Open a completed org bundle in the viewer. Check that JSON and log files show as text, HAR files show as a request list with a detail pane, and the summary shows as a table.
2. Click Share, enter a label, and copy the link. The link is shown once.

```bash
curl -s -u <orgadmin>:<password> -H 'Content-Type: application/json' \
  -d '{"label":"ticket-1234"}' \
  http://localhost:3000/api/org/support-bundles/<uid>/shares
```

3. Open the link in a private window with no account. Read a file, download the archive.

```bash
curl -s -o shared.tar.gz http://localhost:3000/api/support-bundles/shared/<token>/archive
```

4. Try to open `http://localhost:3000/` through the same private window's session.

**Expected**: the shared page offers only the file list, viewer and download. Other Grafana pages are not reachable.

5. Create three links, then a fourth.

**Expected**: the fourth is refused with `409` and the existing three are unchanged.

6. Revoke one link. Delete the bundle.

**Expected**: each revoked or deleted-bundle link returns `404` immediately (SC-008).

7. Stored state check: the database should hold only a fingerprint of the token.

```bash
sqlite3 <grafana-data>/grafana.db \
  "select token_fingerprint from support_bundle_share_link limit 3;"
```

**Expected**: 64-character hex values, not the token itself.

## 7. Scenario: recipe applies and restores log level (US6, SC-005)

Create a test publisher key pair with an Ed25519 tool outside this repository. Add the public key as an org publisher (Administration → Support → Publishers). Sign a recipe per [recipe-format.md](./contracts/recipe-format.md).

1. Paste the signed recipe with a `log_level` step for `debug` and a duration of 2 minutes.

**Expected**: the page shows each step in plain language and `Verified · <display name>`.

2. Apply it, then check the status card and the server log: debug lines from the named logger should appear during the window.

```bash
curl -s -u <orgadmin>:<password> http://localhost:3000/api/org/support-recipes/<id>
```

**Expected**: the status response lists the active override with `remainingSeconds`, and the server log contains debug lines from that logger during the window.

3. Wait for the window to end (2 minutes plus up to 10 s reconciler interval).

**Expected**: debug lines stop. The status card shows the restored state. The level returns to the level before the recipe.

## 8. Scenario: refused recipes (US6-2 to US6-4, SC-006)

Use four variants of a signed recipe:

| Variant | Expected |
|---|---|
| Tampered step after signing | Refused: `signature_invalid`, nothing applied |
| Publisher key not added | Refused: `publisher_untrusted` and the key id is named |
| `expiresAt` in the past | Refused: `expired` |
| `durationMinutes` of 1441 | Refused: `invalid_step`, naming the step |

After each refusal, check that no log level changed and no bundle was scheduled:

```bash
curl -s -u <orgadmin>:<password> http://localhost:3000/api/org/support-recipes
```

**Expected**: the list is empty.

## 9. Scenario: replica consistency (FR-035, FR-051)

On a two-replica setup sharing one database:

1. Apply a recipe through replica A.
2. Check the level on replica B during the window.
3. Download a bundle created on A through B.

**Expected**: replica B applies the same level within 10 s; the download succeeds.

## 10. Scenario: restart restores levels (FR-034)

1. Apply a recipe with a 30-minute debug step.
2. Restart Grafana while the window is active.

**Expected**: after start, every logger is at its configured level, and the override is shown as restored.

## Automated checks

Backend unit tests and integration tests (run for each backend PR):

```bash
go test ./pkg/services/supportbundles/...
go test ./pkg/infra/log/...
make test-go-integration-postgres      # after make devenv sources=postgres_tests
make lint-go
```

Frontend (run for each frontend PR):

```bash
pnpm exec jest --no-watch public/app/features/support-bundles
pnpm typecheck
pnpm lint
pnpm e2e:playwright e2e/<support-center-spec>.spec.ts
```

Timing-sensitive tests (reconciler, expiry, retention) use `testing/synctest`; they must not depend on wall-clock sleeps.

## Done when

- Every scenario above shows its expected result.
- The automated checks pass.
- The open items in [research.md](./research.md#risks-and-open-items) that block a phase are resolved or accepted by the owners named there.
