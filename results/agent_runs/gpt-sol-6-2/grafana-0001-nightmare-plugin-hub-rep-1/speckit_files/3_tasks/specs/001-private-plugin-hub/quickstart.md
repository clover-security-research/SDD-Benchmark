# Plugin Hub Validation Quickstart

Run after implementation. Use the Node, pnpm and Go versions pinned in the repository, a qualifying Enterprise build, two accounts and two stacks in the first account. Seed separate author, curator, stack admin and account admin identities. Configure a registered fixture artifact store, test signing keys, a public listing and a protected account credential. Enable `pluginHub` for the eligible deployment. Keep one stack opted out initially.

From the repository root, install dependencies with `pnpm install --frozen-lockfile`. For local development run `make run` and `pnpm start` in separate terminals with the eligible product wiring. Use `go test ./pkg/services/pluginhub/...` and `pnpm exec jest --no-watch public/app/features/plugins/admin` for the planned service and UI coverage. Run the implemented Hub Playwright scenarios using `pnpm e2e:playwright <hub-test-file>` against the eligible fixture environment.

| Scenario | Action and expected result |
|---|---|
| Review and access | Submit a signed release as author and approve as curator. Confirm manifest and permission/file deltas on a second submission, duplicate rejection, denial of author-only approval and isolation from the second account. |
| Catalog and fleet | Install an eligible public release manually. Approve a new private plugin and confirm only the opted-in stack installs automatically. Set cap to one and fan out across both stacks to confirm queued visibility and per-target outcomes. Restart a worker during rollout and verify recovery without duplicate activations. |
| Verification and offline | Use fixture releases with invalid signature, changed content, disallowed redirect or asset destination, or incorrect origin. Confirm rejection before activation. Import trusted public keys in offline mode, install from the internal store and verify zero outbound plugin-content or telemetry requests. |
| Template and retry | Preview safe values and credential presence, install and test connectivity. Induce missing credential access and a retryable interruption. Verify redacted responses and logs, no duplicate managed data source and retention of the previous trusted version. |
| Pins and trust | Pin one deployment, approve a newer same-major release and confirm only the unpinned deployment updates. Clear the pin and confirm catch-up. Verify an approved major version requires explicit selection and revoked releases are flagged. Rotate keys with overlap and confirm a retired or revoked signer fails subsequent verification. |
| Gates and audit | Disable the toggle and repeat with an ineligible deployment. Confirm Hub absence and continued local plugin behavior. In an eligible deployment verify actor, version and target details in audit records, and check telemetry aggregates and release acceptance against the specification. |

See [interface contract](contracts/plugin-hub.md) and [data model](data-model.md) for expected access and state transitions.
