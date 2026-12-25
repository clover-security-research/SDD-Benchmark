# Support Center validation after implementation

Use a disposable checkout with repository-pinned Go and Node, GCC, pnpm, SQLite and an HTTPS reverse proxy with bearer paths excluded from access logs. Prepare two orgs with distinct data sources and private sentinel values, one Admin each, a server admin, Editor, Viewer and an independently assigned reader. Save a legacy bundle URL and creation request before upgrading.

## Run

From repository root run each long-lived process in its own terminal.

```bash
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=supportCenter make run
pnpm start
```

Open the configured HTTPS origin forwarding to localhost:3000. Use local admin/admin on a fresh development DB and complete initial setup. For HA use two Grafana processes on separate ports with the same database, secret key, public root and settings. Alternate requests between them. Repeat with MySQL and PostgreSQL.

```bash
go test ./pkg/services/supportbundles/...
go test -run TestIntegration ./pkg/services/supportbundles/...
pnpm exec jest --no-watch --runInBand public/app/features/support-bundles
```

## Acceptance checks

1. Start once without the feature flag in 13.4. Verify Help, original POST and authorized download. Enable it and verify Server admin → Support shows the existing UID at org 0 and all collector choices. Replay the old request. Confirm org Admins cannot access instance records. Exercise each [operation](contracts/support-center.md) with foreign IDs and insufficient roles. Reader can view and download only. Repeat with support, org support and sharing independently disabled.
2. In Administration → Support create a default bundle, then select one source and add a working endpoint and a failing proxy. Verify progress, newest-first rows, builder identity, last 2,000 lines or fewer, per-target failures, HAR redirect entries and inert text. Inspect extracted files, preview and copied cURL for credential and foreign sentinel absence. Reject invalid scheme and eleven URLs. Exercise timeouts, denied redirects, missing certificates and archive write failure. Failed builds expose no partial bytes.
3. Generate over 25 MB of compressed safe fixture evidence. Race four grants across replicas and expect three. In a signed-out browser preview and download once. Only that link increments. Revoke while open and retry each request. Verify sibling access, then deletion. With a controlled test clock check ordinary 72h expiry, extension and fixed 168h link deadline despite downloads. Repeat with public_keys configured and expect authenticated encrypted download only.
4. Use a test Ed25519 publisher and signed fixtures following the contract. Register in one org. Verify rejection elsewhere, for changed payloads, expired signatures, removed keys and unknown steps. Apply two four-hour logger changes and one delayed shared bundle. Verify both replicas, one result in original org, one-time URL and restoration using controlled time. Repeat with Stop now, conflicting logger, process restart, worker failover, permission removal and sharing disabled before issuance. Check [state transitions](data-model.md) and absence of duplicate grants.
5. Check event counts, anonymous attribution, bounded metrics and absence of bearer paths in logs and traces. Time 100 builds with two sources and two endpoints answering within two seconds. Require 95 under one minute. Record independent creation and sharing by at least nine of ten admins and successful first-bundle diagnosis in nine of ten staged incidents. Compare participating case timestamps for 90 days after GA against the 2.6-day baseline, targeting median receipt under one day.

## Implementation validation on 2026-12-25

- Built the OSS server and the isolated shared viewer. Ran Wire, flag generation, translation extraction, TypeScript checking, focused ESLint, Go tests and the navigation and evidence Jest suites. The local server used a temporary home with plugin sources copied without pnpm dependency symlinks because plugin discovery rejects paths outside each plugin directory.
- Ran the SQL record, scope, chunk and link integration test against SQLite, PostgreSQL 16 and MySQL 8.4. Tested a compressed 26 MiB random fixture using SQLite. Two local servers sharing SQLite admitted three of four concurrent link requests. Deletion was visible on the other server.
- Exercised the org Admin, Editor, Viewer and Grafana Admin cases with two organizations. Verified foreign bundle access and source selection were denied. Two core Graphite health checks against a local fixture returned HTTP 200 with separate HAR entries. An unavailable plugin yielded an explicit capture failure. The external plugin return protocol has a round-trip unit test. Coverage for uninstrumented third-party transports remains a release gap.
- Verified anonymous manifest, member, download, count and revoke against a live server. Checked that the bearer did not occur in the server log. Verified preview, Apply, replay rejection, Stop, delayed link delivery and local key removal with an ephemeral Ed25519 publisher.
- The local tests do not establish production ingress redaction, independent Enterprise role assignments, full MySQL/PostgreSQL failover, the 100-build performance target, or participant outcomes. Keep those acceptance checks open.

## Rollout and decisions

Use the existing registered bundle background service for polling. Deploy the additive schema on every replica before enabling the flag. Keep the shared page in a separate first-party Rspack entry so opening a link never initializes the authenticated app or analytics. Public grants require an HTTPS root. Configured publishers use whitespace-separated name:base64 pairs. No verified Grafana Labs Support public key was provided in the repository. Provision it through release verification before enabling default trust. Do not ship a generated test key.

| Date | Release work |
| --- | --- |
| 2027-02-23 | After the remaining acceptance checks, change the 13.5 preview default for Cloud and self-managed installations, regenerate feature toggles and verify the deployment settings. |
| 2027-04-20 | Remove the toggle for 13.6 GA, regenerate artifacts and start SC-05 measurement. |
| 2027-07-19 | Review the 90-day median time to bundle receipt against the 2.6-day baseline and the under-one-day target. |

Rollback check passed on SQLite. With the flag disabled, the center API returned 404 and the original server download URL served identical bytes for a new instance bundle. A legacy collectors-only POST returned 201. After enabling the flag, the server adapter served that KV archive byte-for-byte unchanged. Both compatibility checks used the same database.

The release build can set the base64 raw Ed25519 public key using Go linker variable `github.com/grafana/grafana/pkg/services/supportbundles/supportbundlesimpl.grafanaLabsSupportPublicKey`. An absent value leaves built-in trust disabled. Verify the release fingerprint independently before setting it.
