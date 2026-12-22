# Validation Quickstart — Private Plugin Hub

Run these checks once implementation lands. Use licensed Enterprise with its Hub adapter and a Cloud integration environment for product parity. Use a disposable test account, a second account for isolation checks, and at least two stacks with distinct Grafana URLs. Prepare separate author, curator, stack installer, account admin and member identities. Use fixture build keys and credentials. Configure a registered artifact host with valid signed data-source and app fixtures, two same-major releases, a higher-major release and an unsigned legacy fixture.

Use repository-pinned Go, Node and pnpm. Provide the license and deployment credentials through the normal protected environment configuration. From the repository root, merge current upstream main into the implementation branch per AGENTS.md before running tests.

```sh
pnpm install --frozen-lockfile
make gen-feature-toggles
make gen-go
go test ./pkg/services/pluginhub/... ./pkg/plugins/manager/... ./pkg/services/pluginsintegration/...
pnpm exec jest --no-watch public/app/features/plugins
make run
```

In a separate terminal run `pnpm start` for frontend development assets. Enable `pluginHub` in the local test deployment feature configuration and enable the fixture account through the Hub settings page. Use the generated UI and the [API contract](contracts/hub.md) for the following checks.

| Scenario | Steps and expected outcome |
|---|---|
| Feature gate and scope | Disable the flag, remove entitlement and try an unlicensed Enterprise account in separate runs. Hub is unavailable and local plugin controls continue to work. Verify cross-account IDs cannot expose catalogs, templates, keys, jobs or target stacks |
| Review and provenance | Sign and submit the first fixture as the author. Verify a pending version and no review baseline. Try duplicate submission and author-only approval. Approve as curator and inspect approver attribution. Repeat with a second release and verify the diff. Browse with a normal member and disambiguate public and private entries with matching IDs |
| Install and template | Install on a manual stack and opt in another stack before approval. Verify the opted-in stack receives the release and the manual stack changes only on explicit install. Query via the installed data source and exercise the installed app. Reopen details and inspect network responses and audit records for credential presence only |
| Queue and retry | Set the account limit to one and use two opted-in stacks. Hold the first test delivery and check that the other stays queued. Release the delivery, induce a fixture-source outage for one stack, and verify the other outcome independently. Restore the source and repeat retry requests. Verify one installation and one Hub-owned data source per target |
| Pins and continuity | Pin one stack and approve a same-major update. Only the unpinned stack advances. Approve a higher major and verify neither advances automatically. Try a tampered artifact or a mismatched fixture URL during an eligible update. Verify the existing plugin and data source continue working and the failed attempt has its own status |
| Rotate and isolate | Rotate the signing key and verify an old release remains installable while its signing key is trusted. Retire that key and revoke a version; verify failed new installs and pins while the existing running version remains visible. Verify the unsigned fixture fails and its account-signed build can enter review. Switch to an isolated deployment with external egress denied, import a verified offline public trust bundle and use the internal source to prefetch/install. Check outbound request capture and usage reports for no Hub export or external trust/catalog contact |
| Reporting and GA acceptance | Inspect connected reporting for publications, approvals, installs, update lag and pin coverage. Measure approval to completion on the full eligible stack set with incomplete rollouts identified, p90 update lag, and first-attempt catalog-to-data-source completion. Capture the 90-day publication/adoption and unsigned-setting baselines described in the spec |

Run the database integration suite for SQL store and concurrency changes across SQLite, PostgreSQL and MySQL using the repository's test targets. Use deterministic concurrency tests for leases, eligibility changes and recovery, plus an end-to-end browser journey covering review through a working data source.
