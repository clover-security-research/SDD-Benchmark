# Support Center Quickstart Validation

This guide validates the Support Center after implementation. Use a disposable Grafana instance and test organizations; do not point endpoint probes at systems outside the test environment.

## Prerequisites

- A local Grafana checkout with the feature implemented and SQL migrations registered.
- The repository's pinned Go and Node/pnpm toolchains, plus GCC for SQLite builds.
- A single-server Grafana instance using the default SQLite database; repeat HA scenarios with two Grafana nodes sharing the same database and shared KV backend.
- One Grafana administrator, two organization administrators in separate organizations, and one user without Support Center permissions.
- A controlled HTTP test endpoint that can return text, HTML, redirects, TLS, and a slow response; a datasource with a health check; and a test Ed25519 key pair accepted only in the test environment.

## Start and enable the preview

Enable the `supportCenter` feature toggle for the instance. Leave archive encryption unset for viewer/share scenarios. Keep `support_bundles.enabled` enabled and set `share_links_enabled=true` for sharing scenarios; set it to false to verify the operator kill switch. Use `log_lines=2000` unless validating a custom excerpt limit. Start Grafana and the frontend using the repository's normal development workflow:

```bash
make run
```

For frontend development, in another terminal:

```bash
pnpm start
```

Use the Grafana UI at `http://localhost:3000`; sign in with the local test administrator credentials.

## Validate organization bundle lifecycle

1. Sign in as organization administrator A and open Support Center.
2. Confirm the collector list contains only organization-scoped collectors; default selections match the spec, and basic information plus recent server logs are always included.
3. Add one valid test endpoint and create a bundle. Confirm it completes, lists org scope and org A, and shows bundle state, creator, size, expiry, and sharing status.
4. Inspect the files and connectivity summary. Verify every exchange is bounded to 64 KB, failed checks do not prevent other results, text is inert, and Copy as cURL has no credential values.
5. Repeat as organization administrator B and verify A's bundle is neither listed nor downloadable. Attempt direct access using A's UID as B; expect a uniform not-found/denied response without metadata leakage.
6. Confirm the established request shape `{ "collectors": [...] }` still creates a bundle for an authorized legacy server-admin client.

## Validate network and redaction behavior

1. Probe a controlled public test endpoint and verify its status, DNS result, resolved address, latency, and TLS expiry where relevant.
2. Submit loopback, private, link-local, non-HTTP(S), and redirect-to-private targets. Expect user-supplied endpoint checks to be refused or recorded as blocked without making a connection to the destination; unrelated collectors still finish.
3. Run the configured datasource health check against the test datasource, including an internal test address if applicable. Confirm that this path uses datasource configuration, while captured request/response data is redacted and bounded.
4. Put synthetic `password`, `secret`, `token`, and `key` values in test settings, headers, cookies, URL userinfo, and sensitive query parameters. Search the archive, viewer, logs, and Copy as cURL output; none may contain the synthetic values.

## Validate shares and encryption

1. Create a share for a completed, unencrypted bundle. Capture the URL once, open it in a signed-out browser, inspect a text file, and download the archive.
2. Confirm the owner can see label, creation time, expiry, download count, and last-download time but cannot retrieve the raw token again. Confirm each successful archive download renews expiry by seven days.
3. Create three active links and try a fourth; expect refusal. Revoke one and confirm the revoked URL no longer works. Also verify disabled sharing, expired links, and bundle deletion all deny access.
4. Configure an age recipient, create an encrypted bundle, and verify authenticated archive download succeeds while viewer and anonymous share operations are unavailable.

## Validate signed recipes and recovery

1. Add a test publisher key in organization A. Preview and apply a correctly signed, unexpired recipe; confirm publisher identity and plain-language steps appear before applying.
2. Try invalid signature, expired recipe, unknown publisher, unknown step, unsupported log level, endpoint outside the allowed policy, and duration over 24 hours. Each must fail before side effects.
3. Apply a recipe with a temporary log-level change and scheduled bundle. Confirm the countdown, stop early, and verify the prior level is restored. Apply again and allow expiry; verify automatic restoration.
4. Restart Grafana during a valid override and verify the previous level is restored or the still-valid override is reconciled according to its durable expiry. Restart during a scheduled recipe and verify one run and one bundle are produced.
5. With two HA nodes, submit one scheduled run and confirm only one worker claims it. Remove a publisher in organization A and confirm the key is not trusted in organization B.

## Automated checks

Run focused backend and frontend checks from the repository root:

```bash
go test ./pkg/services/supportbundles/...
pnpm exec jest --no-watch public/app/features/support-bundles
```

Also run the affected SQL migration tests, access-control/API integration tests, feature-toggle generation checks, and repository Go/frontend lint or type-check commands selected by the implementation changes. Expected result: the focused checks pass, migrations work on supported SQL backends, and the manual scenarios above meet their stated access, lifecycle, redaction, and recovery outcomes.

See [the HTTP contract](contracts/support-center.openapi.yaml) for request/response surfaces and [the data model](data-model.md) for persistence and validation rules.
