# Quickstart: Validate Git-Backed Collections

Run this guide after implementation. Use the repository's supported Node version, Yarn, PostgreSQL and Redis. Configure the development environment from `.env.sample`, including reachable attachment storage and an authentication provider. Use a disposable HTTPS Git repository with a push webhook to the test deployment, a manager, an editor, a reader and a public share. Approve the repository API and test image origins in the deployment policy.

```sh
yarn install
yarn db:migrate
yarn dev:watch
```

Seed a repository using Git. Use a preconfigured HTTPS remote with credentials supplied through Git's credential handling and a branch linked to the test deployment.

```sh
mkdir -p docs/guide
printf '# Guide\n' > docs/guide/index.md
printf '# Start\n\nFirst version.\n' > docs/guide/start.md
git add docs
git commit -m 'Seed documentation'
git push origin HEAD
```

1. **Setup.** Enable the beta feature as admin. As manager, test invalid credentials, then valid read/write credentials and save the link. Add a relative image and an approved absolute image to the fixture. Verify nested content, attachments, progress and safe webhook setup. Verify the reader cannot configure the link and the public view shows safe status without secrets.
2. **Push and move.** Open the document in a second browser. Push two successive edits, then move the file with the same OKF resource URL and remove a different tracked file. Verify order, live content, stable document identity/history and archival. Replay a delivery and exercise an unrelated branch, a rejecting webhook credential and an invalid resource reference. Verify no duplicate revisions or out-of-scope mutations.
3. **Publish and conflict.** Publish, edit repeatedly and move from Outline. Inspect `git log` and the resulting OKF files for attribution, current content and batching. Pause the outbound worker after intent capture, push a competing target edit, then resume and verify both versions and the editor notice. Repeat the conflict to exercise unique naming and confirm conflict copies never update the original.
4. **Recover.** Inject a worker crash after a local unit commits or after a successful remote write before receipt persistence. Restart and check that the effects appear once. Exercise an unavailable push range and verify the last good checkpoint, then reconcile through manager retry. Revoke the owner during queued and active work and verify pausing, validated takeover, and retention after unlink. Switch a two-way link with an open editor to From Git only and confirm reads/comments still work while content writes are blocked.
5. **Measure.** Record verified-push-to-visible latency and convergence from first pending changes, self-service import completion, and conflict frequency against SC-001 through SC-004. Repeat native-provider and generic contract checks using controlled fixtures.

Run targeted existing regression tests and the feature's collocated tests using the same `yarn test <path>` convention.

```sh
yarn test server/commands/documentUpdater.test.ts server/commands/documentMover.test.ts
yarn test server/models/decorators/Encrypted.test.ts server/utils/fetch.test.ts
yarn tsc --noEmit
```

See [Outline contracts](contracts/outline.md), [provider contracts](contracts/provider.md), and [data model](data-model.md).

## Local implementation verification

The disposable PostgreSQL and Redis deployment accepted both migrations. The application tests exercised a companion fixture through the HTTP RPC and webhook routes and ran the worker against real persisted models. The scenarios covered authorization and credential redaction, image warnings, initial import, replay, owner suspension and takeover, public sharing, unlink retention, and a document edit racing outbound publication. Three fixture push samples in the local audit database had a median acceptance-to-application time of 57 ms. They bypassed real queue delay and do not establish SC-001 or SC-002.

A separate trusted local HTTPS fixture verified immutable companion reads in 31 ms, exact-ref rejection, receipt recovery after an interrupted response, cross-origin credential stripping, response-size rejection, and purpose-isolated origin approval. GitHub, GitLab, and Gitea read contracts ran against injected provider fixtures. The existing GitHub and GitLab unfurl suites passed.

A full quickstart run against live native providers and browser collaboration sessions remains outstanding. Native provider writes require an exact-ref transport. Initial and reconcile imports currently commit the snapshot as one database transaction. The fixture timings do not measure production latency or beta adoption.
