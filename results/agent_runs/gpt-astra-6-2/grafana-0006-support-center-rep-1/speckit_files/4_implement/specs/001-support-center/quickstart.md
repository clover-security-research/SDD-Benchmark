# Support Center validation quickstart

Run these scenarios on the implemented feature in a disposable Grafana environment. Use the toolchains pinned in go.mod, .nvmrc and package.json, GCC, curl, jq and two browser profiles. Start with SQLite. For HA, point two Grafana processes with different instance identities and ports at one PostgreSQL or MySQL database and the same configuration.

## Start Grafana

From the repository root, install frontend dependencies and start the frontend in one terminal and backend in another.

```sh
pnpm install --frozen-lockfile
pnpm start
```

```sh
GF_FEATURE_TOGGLES_ENABLE=supportCenter GF_SUPPORT_BUNDLES_ENABLED=true make run
```

Open localhost:3000. Prepare organizations A and B, each with its own admin and data sources. Give A two responsive HTTP-backed data sources and two reachable HTTP test endpoints permitted by the instance outbound policy. Record which requests return which status. Add one Editor, one Viewer and, for Enterprise, one team with delegated bundle reader access. Put identifiable synthetic tenant markers in each organization and dummy credential markers in the evidence fixtures.

## Collect and inspect

1. As A's admin choose Administration → Support → New bundle. Keep defaults, enter both test endpoints, submit and time until complete. Expect a new first row within 60 seconds and one summary entry per target. Inspect basic.json for the building replica, formatted logs for that replica, and HAR for timing, TLS when applicable and bounded body samples. Repeat with a failing source, an explicit empty source list and a non-HTTP check. Each attempted target has an outcome even when measurements are unavailable.
2. Open a HAR detail, copy its cURL text and inspect the quoting and missing-credential markers. Inspect all archive members for B's markers and the seeded credentials. Expect neither. Confirm restricted settings are masked with nine asterisks and captured markup displays as text.
3. Submit an ineligible collector and an over-limit endpoint list. Both fail before a job is enqueued. With controlled endpoint fixtures exercise a denied redirect, eleven redirects and a chain lasting over 15 seconds. Expect bounded per-target failures alongside remaining successful checks.
4. Switch organization and try the recorded bundle, file, revoke and delete URLs as B. Expect no access. As the delegated reader, check read-only controls and direct mutation denial. Editor and Viewer receive no default access.
5. Under Server admin → Support, check the full collector picker and all-scope list. For compatibility seed a completed archive in the pre-upgrade version, retain its download URL and checksum, then upgrade its database. Check instance scope, orgId 0 and identical downloaded bytes. Exercise unchanged automation with server-admin credentials:

```sh
base=http://localhost:3000
curl -fsS -u "$ADMIN_AUTH" -H 'Content-Type: application/json' \
  -d '{"collectors":["settings"]}' "$base/api/support-bundles" | jq '{uid,state,scope,orgId}'
curl -fsS -u "$ADMIN_AUTH" "$base/api/support-bundles" | jq '.[0]'
```

Set ADMIN_AUTH to the disposable administrator's username and password separated by a colon. The POST returns 201, pending, instance and 0. The original download route serves the completed archive. Repeat with supportCenter off to validate existing automation.

## Hand off a large bundle

Use an unencrypted archive generated from enough distinct sanitized fixture data to exceed 25 MB compressed. Create two labeled links. Open one in a signed-out browser and view the summary and a HAR entry. Verify its count stays zero until archive download, then increases to one with a timestamp. Revoke one grant on replica A and retry its page, file and download URLs on replica B; the other grant still works. Race two new link requests with two active grants and verify only one succeeds. Delete the parent and retry all URLs.

Use a short configured share_link_ttl to exercise fixed expiry, and controlled-clock integration tests to cross the 72-hour base retention and seven-day link boundary. Downloads leave the deadline unchanged. Toggle share_links_enabled off on all serving replicas and verify both issue and access fail. Repeat collection with age public_keys configured; verify authorized download decrypts for the recipient, while file preview and link creation are unavailable.

## Apply a recipe and validate recovery

Use a test-only Ed25519 keypair and signed fixture matching [the recipe contract](contracts/recipes.md). Set expiresAt in the future and trust its public key under Kestrel L2 in A only. Paste and upload the same envelope. Confirm preview shows the publisher and all effects before changing levels. Try an altered, expired and B-only signed document, and remove trust between preview and apply. Each refusal leaves zero step effects.

Apply the four-hour fixture. Verify effective logging on both replicas with attributable A and B events. Advance the test clock four hours; check baseline levels, exactly one resulting bundle and exactly one working link. Repeat with overlapping levels, Stop now and a worker restart at the scheduled deadline. Confirm restoration on live replicas, default levels on the restarted process, the independently scheduled bundle still due, and no duplicated archive or link. Check anonymous download auditing, sanitized info events and metric deltas on /metrics against [the plan](plan.md).

## Run automated checks

```sh
go test ./pkg/services/supportbundles/... ./pkg/infra/log/... ./pkg/infra/httpclient/...
pnpm exec jest --no-watch --runInBand public/app/features/support-bundles
make test-go-integration-postgres
make test-go-integration-mysql
```

Provision each database matrix environment using the repository's devenv targets before its integration run. Cover expiry, concurrent claims, overlapping overrides and scheduled completion with controlled clocks. Run the browser flows on both SQLite and the two-replica deployment. Compare the signed-out file and attachment responses with the [HTTP contract](contracts/api.md).
