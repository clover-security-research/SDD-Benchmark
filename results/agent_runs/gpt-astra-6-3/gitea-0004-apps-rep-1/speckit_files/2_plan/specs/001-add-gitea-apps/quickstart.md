# Validate Gitea Apps after implementation

Use a disposable checkout with the toolchain from go.mod, repository Node and pnpm versions, Git LFS, Playwright browsers and SQLite. Follow [testing](../../docs/testing.md) for database and browser setup. Run from the repository root after implementing the proposed TestGiteaApps integration suite.

```bash
make help
make build
make test-migration
go test ./models/apps ./services/apps
make test-integration#TestGiteaApps
make generate-swagger
make swagger-validate
make swagger-check
GITEA_TEST_E2E_FLAGS='tests/e2e/gitea-apps.test.ts' make test-e2e
./gitea web
```

The feature-specific tests above are planned additions. Repeat migration and integration checks on PostgreSQL, MySQL and MSSQL in CI. Require unchanged legacy OAuth and webhook tests. Use [contract](contracts/apps.md) for inputs and [state rules](data-model.md) for expected transitions.

## Exercise the running instance

Complete local installation. Create two organizations with separate owners, a repository admin without ownership, an engineer with mixed rights and a developer. Seed thirteen repositories in A and one in B. Configure a permitted test receiver for callbacks, signed webhooks and manifests, plus mail capture. Use the interactive API reference for management calls.

1. Register public ReleaseDesk. Verify one bot, unchanged seat count and failed interactive bot login. Generate two keys, reject a third, delete one and compare both proofs. Test invalid time bounds, foreign installations and proof-only repository access. Race two creates at the last quota slot and verify one complete registration.
2. Request installation as repository admin and check owner notification without access. Install on twelve named repositories in A and all in B. Verify callback IDs, future additions in B and exclusion of the thirteenth in A. Check private direct links with a different owner.
3. Mint a token narrowed to one release repository. Publish there and verify bot authorship. Reject another repository and expanded scope. Post a successful required check with a suitable token and verify an unrelated branch restriction still blocks merge. Test expiry and self-revocation.
4. With working REST, Git HTTP, LFS and linked package requests in both accounts, pause delivery workers, queue pushes and suspend A. Retry each request immediately, including existing delegated and secondary credentials. Require denial in A and continued success in B. Drain workers and replay. Only lifecycle notices may leave for A. Apply and lift a site hold and verify A stays suspended. Resume A, remove a repository, transfer another and test empty selection. Reinstall and reject every former installation token.
5. Decline then accept OAuth consent. Verify a writable release credits the engineer via ReleaseDesk, readable-only writes fail and uninstalled repositories are absent. Inspect all attribution surfaces. Revoke and reject both access and refresh. Verify historical labels after deletion.
6. Compare captured push bodies and signatures for both accounts. Expect one first success per eligible event and none outside scope. Fail one delivery and redeliver while eligible. Edit levels and events and verify both notification channels and Updated removals.
7. Preview a manifest with an approved internal logo. Try six redirects, timeout, oversized and invalid content and verify safe diagnostics and unchanged prior logo. Confirm a valid preview once. Race exchanges and expect exactly one success. Advance the test clock ten minutes on a separate claim and expect rejection.
8. Disable personal registration, then all Apps. Confirm organization creation survives the first switch and all app access and sends stop on the second. Inspect audit entries for required fields and absent secrets.

## Acceptance evidence

Record first-request denials and delivery counts for every two-account run (SC-03/06). Require correct attribution and unchanged seats in every release trial (SC-04). Independently observe ten owners selecting twelve repositories and explaining writes, and ten developers confirming manifests without retyping or help. Require at least nine successes per group (SC-02/05).

Compare admin reports with live registrations, effective active installations, issuance events per UTC hour and successful attempts divided by completed attempts, excluding withheld work. Verify non-admins cannot obtain aggregate installation counts. By 30 June 2027 divide distinct matched baseline machines deactivated after installation by all baseline machines for participating partners. Require at least 30% (SC-01). Report an empty baseline as unavailable.
