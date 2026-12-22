# Support Center Validation Quickstart

Run these checks after implementing the [plan](plan.md). Use the Node, pnpm, and Go versions pinned by the checkout. Install frontend dependencies with `pnpm install --frozen-lockfile`. Enable `supportCenter` through the Grafana feature toggle configuration and enable org bundles and sharing under `[support_bundles]`. Start Grafana with `make run` and the frontend with `pnpm start` in separate terminals. The default local Grafana URL is `http://localhost:3000`.

## Local fixture

Create two organizations with separate admins, an Editor, a Viewer, a delegated reader and a server admin. Configure healthy and failing data sources, two operator-approved HTTP fixtures including one TLS endpoint, an unapproved redirect target and a plugin whose health transport cannot be captured. Seed distinct fake secrets and org-tagged log messages, and retain a legacy bundle UID for compatibility testing. Establish a baseline logging level and create disposable Ed25519 publisher fixtures for accepted, foreign-scope, tampered, and expired recipes.

Set `approved_endpoints` to the space-separated exact fixture URLs (including redirect destinations) and `approved_endpoint_networks` to the space-separated CIDRs that cover their resolved addresses. For a TLS fixture, install its issuing CA into the test host's trust store before starting Grafana. An HTTP forward proxy can be used for HTTPS fixtures when it allows CONNECT to their approved IP addresses.

Register the test publisher using its base64-encoded 32-byte Ed25519 public key. For a version 1 recipe, sign the canonical JSON object containing `version`, `publisherFingerprint`, `expiresAt` and `steps`. Use RFC 3339 for the expiry and the lowercase hex prefix of SHA-256 of the decoded public key for the fingerprint. The registered logger is `supportbundle.service`.

| Step type | Fields |
| --- | --- |
| `logger` | `logger`, `level`, `durationMinutes` |
| `endpoint` | `url` |
| `collector` | `collector` |
| `bundle` | `delayMinutes`, `share` |

Use the field `type` on every step. Submit the signed object as `recipe` and its base64 signature as `signature`.

## Run the checks

1. As an org admin, open Administration → Support and create a default bundle. Verify newest-first metadata, required files, the connectivity table and per-target failure details. Select a subset and verify checks only for those sources. Verify the unapproved redirect is blocked and unsupported capture yields a result with unavailable HAR. Run the pilot fixture repeatedly and check that at least 95% finish within 60 seconds.
2. Switch orgs and test direct bundle, archive, file, collector, share and recipe requests with foreign IDs. Expect denied or unavailable results and no other-org records. Verify Editor and Viewer defaults, delegated read-only access and the server-admin-only setting. As a server admin, verify the full picker and the unchanged legacy download URL. Search authorized archives, file responses and cURL output for seeded secrets and foreign log markers, expecting zero matches.
3. Create three links and attempt a fourth, including concurrent requests from separate browsers. Open an active link in a signed-out browser with Grafana anonymous login disabled. Inspect files and download. Confirm the usage count and timestamp advance without changing expiry. Revoke, expire and delete test links or bundles and retry their page, file and archive URLs. Confirm 72-hour ordinary retention and retention through the latest active link. Repeat with archive encryption enabled and verify download-only behavior.
4. Register an org publisher and preview a valid signed recipe. Apply twice and verify one active run. Verify a conflicting logger change is rejected. Verify expiry restores prior levels. Apply a second run and stop before collection to verify cancellation and restoration. Test publisher removal between preview and apply, foreign trust, tampering, unsupported steps and expiry. Run a scheduled collection requesting a share with sharing disabled and with encryption enabled, verifying authorized downloads and the status explanation.
5. Repeat sharing, logging and scheduled collection against two replicas sharing PostgreSQL or MySQL using one database configuration and distinct HTTP ports. Alternate requests between replicas. Restart the worker during an active override and during a claimed collection. Verify unexpired overrides resume, stopped or expired overrides do not, and one bundle completes for each successful scheduled run. Verify both replicas deny subsequent access after revocation. Inspect operational logs and metrics for the events and dimensions described in the plan.
6. In the preview pilot, record unaided completion of create, inspect, and share. Target at least 90% completion, successful download in every active-link acceptance case, and median ticket bundle turnaround of one day or less.

## Automated checks

```bash
go test -short ./pkg/services/supportbundles/... ./pkg/infra/log/...
go test -run TestIntegration ./pkg/services/supportbundles/...
pnpm exec jest --no-watch --runInBand public/app/features/support-bundles
```

Run the SQL integration cases with the SQLite, PostgreSQL, and MySQL test configurations. Run the support workflow with `GF_FEATURE_TOGGLES_ENABLE=supportCenter pnpm e2e:playwright e2e-playwright/support-center.spec.ts --project=support-center` and `GRAFANA_URL` unset for the standard test harness. Use an explicit target for the two-replica environment. Follow the [data model](data-model.md) and [interface contract](contracts/support-center.md) for expected state transitions and response behavior.
