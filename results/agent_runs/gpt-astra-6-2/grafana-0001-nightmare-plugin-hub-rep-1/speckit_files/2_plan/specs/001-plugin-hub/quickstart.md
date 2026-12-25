# Plugin Hub validation guide

Run these scenarios against the implemented feature. Use the [API and UI contract](contracts/hub.md) for route inputs and the [data model](data-model.md) for expected transitions.

## Setup

Use the repository-pinned Go and Node versions, GCC and pnpm. From the repository root run:

```sh
pnpm install --frozen-lockfile
make gen-feature-toggles
make gen-go
go test ./pkg/services/pluginhub/... ./pkg/services/pluginsintegration/pluginaccesscontrol/...
pnpm exec jest --no-watch public/app/features/plugins/admin
```

Start the frontend with `pnpm start` and the backend with `make run` in separate terminals. Fleet acceptance requires an entitled Enterprise/Cloud test binding and a registered coordinator with three separately identified target stacks in account A and an isolated account B. Configure a test signer, public and private signed fixtures, a target org, a reachable test data source and an encrypted template credential. Enable pluginHub for A. Assign separate member, submitter, curator, stack installer and account administrator identities. Use an administrator-registered customer-local artifact source for disconnected validation.

## Acceptance run

1. With the toggle off, check existing instance plugin management. Enable Hub and repeat with an unentitled account. Hub actions must be unavailable in both cases. As A's author, sign and submit a private fixture. Check submitted status, then attempt approval, installation and trust administration with that identity. Each is denied.
2. Open the submission as curator. Inspect all files, defaults, permissions and the first-release indicator. Approve it and verify identical revision and approver on two stacks. Submit a revision with changed contents, permissions and template. Check the diff and that approval of its predecessor does not authorize it. Try listing and opening A's release as B.
3. Enroll two stacks using their respective stack administrators. Approve a matching release, inspect the target operations and confirm only those two install. On the third stack preview nonsecret defaults and configured fields, install manually, and issue a successful test query without entering a credential. Repeat the request and verify one installation and data source. Check normal viewer permissions and inspect UI, responses, telemetry and audit logs for absence of the test secret. Remove a required credential in a new fixture and confirm incomplete status.
4. Install a public fixture and request a colliding private identity. Check the public installation remains active. Pin one stack and approve a newer minor followed by a major. Confirm only eligible unpinned installations advance. Unpin and reconcile, then explicitly select the new major as target administrator.
5. Use controlled fixtures with changed archive, missing file, changed cached asset, wrong key/root and redirect to an unregistered test origin. Check failed status before activation and zero requests at the unauthorized origin. Retry after restoring the original reviewed bytes. Check successful stacks and their configuration were preserved. Restart a worker during deployment and check for duplicates.
6. Revoke a pinned revision, restart the target and verify cached code cannot load and the stack reports action required. Rotate keys with overlap, then retire the old key and repeat the reload. In disconnected mode remove the local source. Observe source unavailable and zero external requests, including key refresh, media and telemetry.
7. Check audit scope, actor and outcome for submit, approve, revoke, install, pin, unpin and update, including automatic actors. Compare reported install, pin and lag counts with target records including pending work. Queue more targets than the configured limit and measure peak concurrent leases. Exercise SQL-backed cases with the repository PostgreSQL/MySQL integration targets before release.

Record preview query success, rollout completion and outstanding target ages. The 90-day adoption and unsigned-setting outcomes require post-GA cohort observations.
