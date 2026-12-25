# Validate Plugin Hub after implementation

Use the repository-pinned Node, pnpm and Go versions. From the repository root install dependencies and run focused suites against the planned paths.

```sh
pnpm install --frozen-lockfile
go test ./pkg/services/pluginhub/... ./pkg/plugins/manager/...
go test -run TestIntegration ./pkg/services/pluginhub/...
pnpm exec jest --no-watch public/app/features/plugins/admin/hub
```

Repeat integration coverage with PostgreSQL and MySQL using the repository database matrix. Run `make run` and `pnpm start` in separate terminals. Open http://localhost:3000. Use an entitled preview build or the planned integration harness with test-only account, signer, distributor and stack adapters. Stock OSS should deny Hub access. Enable pluginHub and the account switch. Prepare account A with participating stacks A1 and A2 on different roots and excluded A3, plus unrelated account B. Assign separate member, submitter, curator, stack installer and account admin principals. Use a queryable test data source, disposable credential marker and signed public and private fixtures.

Follow the [API and UI contract](contracts/hub.md) and inspect [durable state](data-model.md) after each scenario.

1. Toggle entitlement, flag and account switch independently. Verify hidden routes, denied direct actions, stopped workers and unchanged local plugins. Attempt cross-account IDs and cached reads. Expect no disclosure or mutations.
2. Submit private 1.0.0, inspect first-release evidence and deny author approval. Approve as curator. Submit 1.1.0 with file, permission and template changes and verify the diff. Reject conflicting bytes and failed signing. Review a public release separately. Disconnect listings and verify private browsing and installation still work.
3. Confirm each source once on an authorized stack, open a dashboard and query. Repeat with a mismatched root, unsigned internal copy despite local allowance, modified archive, missing asset, extra file, escaping path and disallowed redirect. Assert zero backend starts or frontend imports for rejected builds and no contact with rejected destinations. Sign and review the legacy build and repeat successfully.
4. Take A2 offline before approving a fresh templated plugin. Verify immediate query on A1, outstanding A2 and unchanged A3. Recover and retry twice. Expect one installation and connection per participant. Check previews before and after, exports, logs, audit and telemetry for absence of the marker. Missing required credentials must report incomplete.
5. Pin A1 and approve a higher minor alongside a newer submission and a major. Advance the worker clock. Only A2 takes the minor. Unpin and verify catch-up and preserved settings. Test explicit major installation. Race pin edits, revocation and key retirement with staging. Restart and verify blocked loads, affected flags and trusted rollback after failed replacement.
6. Queue six targets across two workers. Assert at most five concurrent installs, recovery after worker loss and one effect for duplicate requests. Inspect individual and account audit scope. Repeat isolated with local trust and sources and an outbound request recorder. Expect zero external requests including refresh and telemetry.

## Preview and GA evidence

Use synthetic clocks and durable cohorts to check median time to last eligible participant below 10 minutes and p90 eligible unpinned adoption below 48 hours. Include outstanding ages from approval. Exclude conflicting pins and major upgrades. Check dashboard counts against SQL and ensure labels contain no identifiers. At day 90 measure private publishers over all Enterprise accounts against 50%, and compare adopters' unsigned allowance before adoption and 90 days later for a decline. Keep isolated measurements local. Observe at least 9 of 10 admins completing an unaided query without credential re-entry. Require zero unverified executions, unauthorized deployments or credential disclosures across trials.
