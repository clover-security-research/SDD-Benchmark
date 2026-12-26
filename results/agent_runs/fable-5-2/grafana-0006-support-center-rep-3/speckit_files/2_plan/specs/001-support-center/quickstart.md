# Quickstart: validating Support Center

**Feature**: `001-support-center` | **Date**: 2026-12-26

How to run the feature locally and prove each user story works. Request and response shapes are in [contracts/http-api.md](./contracts/http-api.md); file formats in [contracts/bundle-files.md](./contracts/bundle-files.md); settings and permissions in [contracts/configuration-and-access.md](./contracts/configuration-and-access.md).

## Prerequisites

- Go and Node.js at the versions pinned in `go.mod` and `.nvmrc`; GCC for SQLite.
- `pnpm install --frozen-lockfile`.
- `jq`, `curl`, `tar`, `openssl` (3.x, for Ed25519).

## Setup

1. Enable the feature in `conf/custom.ini`:

   ```ini
   [feature_toggles]
   grafana.supportCenter = true

   [support_bundles]
   recipe_publisher_keys = Local test:<Base64 public key from step 4>
   ```

2. Start Grafana: `make run` in one terminal, `pnpm start` in another. Sign in at `http://localhost:3000` as `admin` / `admin`.

3. Create the test fixture:
   - a second organization, **Org B** (the default organization is **Org A**);
   - a user `dana`, Admin of Org A only; a user `eli`, Admin of Org B only; a user `vic`, Viewer of Org A;
   - in Org A: one reachable data source (TestData) and one unreachable one (Prometheus at `http://192.0.2.1:9090`);
   - in Org B: one data source of any type.

4. Create a signing key for recipes and note its Base64 public key:

   ```bash
   openssl genpkey -algorithm ed25519 -out /tmp/recipe.key
   openssl pkey -in /tmp/recipe.key -pubout -outform DER | tail -c 32 | base64
   ```

   Put the output into `recipe_publisher_keys` (step 1) and restart Grafana. A recipe is signed as described in [contracts/recipe-format.md](./contracts/recipe-format.md#signing-for-publishers).

Shell variables used below:

```bash
G=http://localhost:3000
SAM="-u admin:admin"   # server admin
DANA="-u dana:<password>"
ELI="-u eli:<password>"
```

## Scenario 1 — Org admin creates a bundle for their own org (US1)

```bash
curl -s $DANA $G/api/support-bundles/collectors | jq '.[].uid'
UID_A=$(curl -s $DANA -H 'Content-Type: application/json' -d '{"collectors":["plugins","folder-stats","connectivity"]}' $G/api/support-bundles | jq -r .uid)
curl -s $DANA $G/api/support-bundles | jq '.[] | {uid,state,scope,orgId}'
curl -s $DANA -o /tmp/a.tar.gz $G/api/support-bundles/$UID_A && tar -tzf /tmp/a.tar.gz
```

Expected:

- the collector list contains only `basic`, `server-log`, `connectivity`, `plugins`, `folder-stats`;
- the bundle is `scope: "org"`, `orgId` of Org A, and reaches `complete` in under a minute;
- the archive has no `settings.json`, `db.md` or user statistics; `plugins.json` and the folder file mention Org A only.

Refusals (each must hold):

```bash
curl -s -o /dev/null -w '%{http_code}\n' $DANA -H 'Content-Type: application/json' -d '{"collectors":["settings"]}' $G/api/support-bundles       # 400
curl -s -o /dev/null -w '%{http_code}\n' $DANA -H 'Content-Type: application/json' -d '{"scope":"instance"}' $G/api/support-bundles              # 403
curl -s -o /dev/null -w '%{http_code}\n' $ELI  $G/api/support-bundles/$UID_A/files                                                               # 404
curl -s -o /dev/null -w '%{http_code}\n' $ELI  -X DELETE $G/api/support-bundles/$UID_A                                                           # 404
curl -s -o /dev/null -w '%{http_code}\n' -u vic:<password> $G/api/support-bundles                                                                # 403
```

In the browser as `dana`: **Administration → Support** lists the bundle; **Server admin → Support** is absent.

## Scenario 2 — Server admin behaviour is unchanged (US2)

```bash
UID_I=$(curl -s $SAM -H 'Content-Type: application/json' -d '{"collectors":["settings","db","plugins"]}' $G/api/support-bundles | jq -r .uid)
curl -s $SAM $G/api/support-bundles | jq '.[] | {uid,scope,orgId}'
curl -s -o /dev/null -w '%{http_code}\n' $DANA $G/api/support-bundles/$UID_I/files   # 404
```

Expected: the body in today's format creates a bundle with `scope: "instance"`, `orgId: 0`; the server admin list shows both bundles; `dana` cannot reach the instance bundle and does not see it in her list.

Regression check with the toggle off: remove the toggle, restart, and run `go test ./pkg/services/supportbundles/...` — the existing tests pass unchanged, and `/org/support` and `/api/support/…` answer 404.

## Scenario 3 — Connectivity check (US3)

```bash
UID_C=$(curl -s $DANA -H 'Content-Type: application/json' \
  -d '{"collectors":["connectivity"],"connectivity":{"endpoints":["https://grafana.com/","http://user:hunter2@example.com/?api_token=tok-4f7d9e21"]}}' \
  $G/api/support-bundles | jq -r .uid)
curl -s $DANA $G/api/support-bundles/$UID_C/files | jq -r '.files[].path'
curl -s $DANA $G/api/support-bundles/$UID_C/files/connectivity/summary.json | jq '.datasources[] | {name,result,captured}, .endpoints[]'
curl -s $DANA $G/api/support-bundles/$UID_C/files/connectivity/endpoints.har | grep -c 'hunter2\|tok-4f7d9e21'   # 0
```

Expected: one `.har` per Org A data source, `endpoints.har`, and `summary.json` with the reachable data source `pass` and the unreachable one `fail` with a reason; no credential text anywhere in the bundle.

Destination rules — each is refused with 400 and a message naming the entry, and Grafana sends nothing:

```bash
for u in 'http://127.0.0.1:3000/metrics' 'http://169.254.169.254/latest/meta-data/' 'http://[::1]:3000/' 'ftp://example.com/' 'http://0.0.0.0/'; do
  curl -s $DANA -H 'Content-Type: application/json' -d "{\"collectors\":[\"connectivity\"],\"connectivity\":{\"endpoints\":[\"$u\"]}}" $G/api/support-bundles | jq -c .
done
```

Also: eleven endpoints → 400; a data source UID from Org B in `datasourceUids` → 400. A redirect to a refused address is covered by the automated prober tests (it needs a redirecting server).

## Scenario 4 — Log excerpt and viewer (US4)

```bash
curl -s $SAM  $G/api/support-bundles/$UID_I/files/server.log | wc -l          # up to 2000
curl -s $DANA $G/api/support-bundles/$UID_A/files/server.log | head -1        # "# Filtered excerpt: …"
curl -s $DANA $G/api/support-bundles/$UID_A/files/server.log | grep -c 'orgId=2'   # 0 (Org B's id)
curl -sI $DANA $G/api/support-bundles/$UID_A/files/basic.json | grep -i 'content-type\|nosniff\|content-security-policy\|content-disposition'
```

In the browser as `dana`, open the bundle: the file list appears; `basic.json` and `server.log` open as text; a `.har` opens as a request list with a detail pane and **Copy as cURL** (placeholders where credentials were masked); `connectivity/summary.json` opens as a table.

Encrypted bundles: set `public_keys` to an `age` recipient, restart, create a bundle — **View** and **Share** are unavailable with an explanation, `…/files` answers 409, Download works.

## Scenario 5 — Share links (US5)

```bash
LINK=$(curl -s $DANA -H 'Content-Type: application/json' -d '{"label":"ticket 48213"}' $G/api/support-bundles/$UID_A/shares | jq -r .url)
TOKEN=${LINK##*/}
curl -s $G/api/support/shared/$TOKEN | jq '.files | length'                         # no credentials sent
curl -s -o /tmp/shared.tar.gz $G/api/support/shared/$TOKEN/download
curl -s $DANA $G/api/support-bundles/$UID_A/shares | jq '.[] | {label,downloadCount}'   # 1; no url field
```

Open `$LINK` in a private browser window: the viewer and **Download archive** work with no sign-in and no navigation.

Then:

- create links until three are active; the fourth answers 409;
- revoke one (`DELETE …/shares/<uid>`) and request it again — `404` with the "not available" body, immediately;
- compare the bodies for a revoked token and for a random 43-character token: identical;
- `grep "$TOKEN" data/log/grafana.log` finds nothing; the path is logged as `/support/shared/<redacted>`;
- eleven requests with random tokens within a minute → `429`;
- set `share_links_enabled = false`, restart: the remaining links answer 404;
- expiry after seven days regardless of use, and retention of a bundle until its last link ends, are covered by the automated tests with a fake clock.

## Scenario 6 — Diagnostic recipe (US6)

Sign a recipe with one `log_level` step (`logger: "tsdb.loki"`, `level: "debug"`, `durationMinutes: 5`) and a `bundle` step (`afterMinutes: 1`, `share: true`), save the envelope as `/tmp/recipe.json`.

```bash
BODY=$(jq -n --slurpfile r /tmp/recipe.json '{scope:"org",recipe:$r[0]}')
curl -s $DANA -H 'Content-Type: application/json' -d "$BODY" $G/api/support/recipes/verify | jq '{publisher,steps}'
RUN=$(curl -s $DANA -H 'Content-Type: application/json' -d "$BODY" $G/api/support/recipes/apply | jq -r .uid)
curl -s $DANA $G/api/support/recipes/runs/$RUN | jq '{state,steps,bundleUid,share}'
```

Expected:

- verify shows `origin: "instance"` and "Local test";
- within about 15 seconds of Apply, debug lines from `tsdb.loki` appear in the server log with no restart;
- after a minute the run has a `bundleUid` for an org-scoped bundle of Org A, and `share.state` is `ready`;
- `POST …/runs/$RUN/stop` returns the logger to its configured level within about 15 seconds;
- applying the same recipe while it runs → 409.

Refusals (verify and apply both): change one character of `recipe` → `bad-signature`; sign with a different key → `unknown-publisher`; `expiresAt` in the past → `expired`; a `profile` step → `unsupported-step`; a `log_level` step with `level: "error"` on a logger configured at `info` → accepted but has no effect (it would be less verbose).

In the browser, **Administration → Support → Recipes** shows the steps as sentences, **Verified · Local test**, the status card with a countdown and **Stop now**.

## Scenario 7 — An org's own publisher (US7)

Create a second key pair as in Setup step 4.

```bash
curl -s $DANA -H 'Content-Type: application/json' -d '{"displayName":"Kestrel L2","publicKey":"<Base64 key 2>"}' $G/api/support/publishers | jq .
curl -s $DANA $G/api/support/publishers | jq '.[] | {origin,displayName,editable}'
curl -s $ELI  $G/api/support/publishers | jq '.[] | select(.origin=="org")'   # nothing
```

With a recipe signed by key 2 containing only a `bundle` step:

- verify as `dana` in Org A → accepted, `origin: "org"`, shown as added by this organization;
- verify as `eli` in Org B → `unknown-publisher`;
- verify as the server admin with `scope: "instance"` → `unknown-publisher`;
- add a `log_level` step, sign again, verify as `dana` → `log-level-needs-instance-publisher`;
- add a publisher named `Grafana Labs Support` or `Local test` → 409;
- remove the publisher, verify again → `unknown-publisher`.

## Automated checks

```bash
# Backend
go test ./pkg/infra/log/...
go test ./pkg/infra/httpclient/harcapture/...
go test ./pkg/services/supportbundles/...
go test -run 'TestIntegration' ./pkg/services/supportbundles/...      # SQL stores; use the database matrix in CI
go test -run 'TestFeatureToggle' ./pkg/services/featuremgmt/...
make lint-go

# Frontend
pnpm exec jest --no-watch public/app/features/support-bundles
pnpm typecheck && pnpm lint
pnpm e2e:playwright e2e-playwright/support-center-suite/support-center.spec.ts
```

The tests that carry the feature's guarantees:

| Guarantee | Test |
|-----------|------|
| No cross-org access (SC-005) | isolation matrix over every route in `supportbundlesimpl/api_isolation_test.go` |
| No usable credential in a bundle (SC-006) | redaction fixtures per authentication method in `redact/` and `connectivity/` |
| Links end on time (SC-007) | `sharelinks/` tests with `testing/synctest` |
| Levels return to configured (SC-009) | `pkg/infra/log` override tests and `recipes/` reconcile tests |
| Bad recipes are refused (SC-010) | `recipes/verify_test.go` table |
| No regression (SC-011) | existing `supportbundlesimpl` and `bundleregistry` tests, unchanged |
