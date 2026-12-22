# Plugin Hub validation guide

Run after implementation in an entitled Enterprise or Cloud test environment. Use an edition fixture with two accounts and at least three stacks in the primary account, distinct author, curator and stack-admin identities, and a registered artifact store. Prepare a public listing, two compatible signed private data-source releases, a unique test credential and a test endpoint that requires it. Enable `pluginHub` and account Hub policy. Follow repository instructions for syncing main before running tests.

From the Grafana checkout, run the focused suites and start Grafana using the edition's supported development configuration. 

```bash
go test ./pkg/services/pluginhub/...
go test ./pkg/services/pluginsintegration/...
go test ./pkg/plugins/manager/...
pnpm exec jest --no-watch --runInBand public/app/features/plugins/admin
make run
```

1. Submit the first private release as the author. Verify the review shows a first submission, permissions and files. Attempt approval as the author, then approve as the curator. Verify two stacks can see the release and the other account cannot access it. Resubmit an altered package under the same identity and expect a conflict.
2. Install the public and private releases on authorized stacks. Check the ordinary plugin runtime and data-source connection. Verify the private preview shows settings and configured credential fields. Search responses, logs, audit events and captured telemetry for the test credential and expect zero occurrences. Try the install with an account member who lacks stack permission and expect no deployment.
3. Exercise unsigned, tampered, wrong-origin, untrusted-key and unregistered-source fixtures, including redirect and asset fetches. Expect an actionable failure and no candidate activation. Fail a runtime update after staging, then verify that the previous plugin and data-source connection still work.
4. Use one pinned installation, one opted-in unpinned installation and one empty opted-out stack. Approve a compatible release. Verify the unpinned installation updates, the pinned installation stays, and the empty stack receives no install. Set concurrency to one and confirm concurrent jobs remain within the configured limit. Inject a transient failure and verify retry produces one install and one managed data source. Revoke the active version and confirm an operator notice and rejected future activation or pin.
5. Configure an isolated Enterprise environment with local catalog data, artifacts and keys. Block outbound connectivity and capture outbound attempts. Verify a signed designated first-party plugin installs locally, unsigned candidates fail, and no upstream catalog, key or telemetry traffic is attempted. Activate a replacement key, demonstrate overlap, then retire the old key and verify an old-key candidate is rejected.
6. Disable the toggle and repeat with entitlement removed. Check Hub routes, navigation and queued execution are unavailable, and verify instance-local plugin management still works.

Use the [HTTP and UI contract](contracts/hub.md) for error and permission expectations and the [data model](data-model.md) for durable state checks. Record completed and incomplete rollouts separately when assessing rollout latency.

## Local verification

The working tree was verified against upstream Grafana main `c3e6ca2c507`.

- The Go suites covered account and role checks, immutable retries, version comparison, terminal revocation, lease fencing, and the operator notice for an active revoked release.
- Signature tests verified a signed private package with a declared asset and rejected a wrong origin, tampered content, unsigned files, archive traversal, and links.
- Runtime tests injected a load failure and confirmed that the previous registered version was restored. An isolated fixture confirmed that only local catalog and key adapters were called and the telemetry adapter received no observations.
- The plugin admin Jest suite passed 350 tests, including author and curator view coverage. The broader repository plugin loader suites passed with workspace-installed `node_modules` folders temporarily moved out of their test scan paths and restored afterward.

The repository fixtures exercise Hub code paths without a deployed Enterprise or Grafana Cloud control plane. The six end-to-end scenarios above remain pending in an entitled edition, including live data-source connectivity, isolated outbound traffic capture, and a multi-stack rollout with retries and a pin.
