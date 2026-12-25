# Validate Plugin Hub after implementation

## Prerequisites and startup

Use the repository-pinned Go and Node toolchains, pnpm and a C compiler. The interactive walkthrough requires an entitled Enterprise/Cloud test deployment, or the planned integration harness with test-only account directory, signer, artifact store, audit sink and licensing adapters. An OSS server alone should exercise the disabled behavior.

From the repository root, install frontend dependencies with `pnpm install --frozen-lockfile`. Start the wired backend with `make run` and frontend with `pnpm start` in separate terminals. Enable the server feature toggle in the test deployment, enable Hub as the entitled account admin and enroll three stacks in account A and one in account B. Give A two opted-in stacks and one manual-only stack. Create separate member, submitter, curator and target-installer sessions. Record the expected target org on each stack.

Seed a local artifact host with two minor versions and one later major of a test panel, a legacy unsigned build, and a data-source plugin whose test endpoint accepts a disposable credential. For connected tests use a signed public panel on Grafana distribution. Use local fixtures for transport failures and air-gapped runs.

## Automated checks

The first two commands describe the planned Hub service package. Implement the acceptance fixtures alongside it. Run the SQL-backed cases in the repository's SQLite, PostgreSQL and MySQL integration jobs.

```bash
go test -short ./pkg/services/pluginhub/...
go test -run TestIntegration ./pkg/services/pluginhub/...
go test ./pkg/plugins/manager/signature/... ./pkg/services/pluginsintegration/pipeline/...
pnpm exec jest --no-watch public/app/features/plugins/admin
```

## End-to-end checks

1. **Review and authorization.** Submit the first private build with the author session. Inspect its files, permissions, source and first-release indicator. Attempt approval directly as the author and installation as the target admin before approval. Both actions must be denied. Approve as curator, then submit the next minor and compare evidence and decision history. A changed archive at the same URL must fail verification; editing template settings, credentials or permissions requires a fresh review.
2. **Fleet and account isolation.** Observe first-release installation on both opted-in stacks. Manually install on the third stack and add the public panel there. Open each installed panel through normal Grafana workflows. From B, repeat catalog detail, install and asset reads using A's known IDs. Expect no private metadata, bytes or target changes. Exercise disabled and unentitled accounts and verify ordinary local plugins still load.
3. **One-action data source.** Submit and approve a template with the fixture URL and disposable credential. As a member inspect the redacted preview. As target installer click Install once and query the fixture from a dashboard. Confirm the configured UID exists once and normal query permissions apply. Inspect list/detail, data-source reads, errors, browser traffic after submission, logs, audit and telemetry for the sentinel credential. Expect zero occurrences. Attempt to retarget the managed connection and verify the credential stays bound to the approved destination.
4. **Updates and recovery.** Pin one stack to its approved panel. Approve the next minor and observe the unpinned installation advance. Unpin and trigger reconciliation. A new major requires a manual selection. Inject verification and activation failures and restart between staged and active states. The previous eligible version must still serve and the failed target must be identifiable. Retry twice and verify a single installation and managed source. Revoke during a paused rollout and check queued work and subsequent loads are denied even with a pin.
5. **Trust and content.** Sign the legacy internal build with the account service and repeat review. Check unsigned, wrong-account, untrusted signer, wrong-root, altered-file and unlisted-file fixtures on fresh install, cache hit and restart. Test archive and asset redirects to a recording disallowed host; its request count must remain zero. Include path-escape and linked-file fixtures and check that only verified files appear in the plugin generation. Rotate with overlap, withdraw the old key and confirm a new load under that key fails.
6. **Offline and operator outcomes.** Disable outbound connectivity, enable only the local artifact store and import a trusted public-key update locally. Browse, review, provision and query a local plugin with zero external requests, including browser assets and telemetry. Set concurrency to one, queue multiple targets, leave one pending and verify the dashboard shows its elapsed age. Check approval-to-last-success timing, update lag, pin coverage, matched adoption cohorts and per-target actor/outcome records against fixture timestamps. Validate day-90 measures with a controlled clock.

Expected response fields and target state transitions are defined in the [HTTP and worker contracts](contracts/hub.md) and [data model](data-model.md).
