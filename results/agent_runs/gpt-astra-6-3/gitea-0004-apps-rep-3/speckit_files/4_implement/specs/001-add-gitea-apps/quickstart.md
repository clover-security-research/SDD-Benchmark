# Validate Gitea Apps after implementation

Use a disposable checkout with the Go toolchain in go.mod, frontend tools in package.json, Git, Git LFS, a package client, curl and SQLite support. Follow docs/development.md and docs/testing.md for dependencies and Playwright setup. From the repository root run

```sh
make help
make fmt
make generate-swagger
make lint-go lint-js lint-css lint-templates
make test-migration
go test ./models/apps/... ./services/apps/...
make test-integration
make build
./gitea web
```

Complete local installation at http://localhost:3000. Configure a test mail sink, reachable webhook recorder and approved internal image host. Create a site admin, two organization owners, repository admin and read-only member. Give the first organization twelve selected repositories and one excluded repository, the second one control repository. Use [Apps interfaces](contracts/apps.md) for request bodies and [state rules](data-model.md) for expected transitions.

1. Register ReleaseDesk and check unchanged seat count and blocked bot login. Rotate two keys, reject a third, delete one and verify only the remaining proof works. Repeat via organization API. Check duplicate slug, quota, private visibility and personal switch.
2. Request installation as repository admin and verify notification without access. Install as owner on both accounts. Confirm callback IDs. With a valid signed proof in APP_JWT and first ID in INSTALLATION run locally with shell tracing disabled

   ```sh
   API=http://localhost:3000/api/v1
   curl -fsS -H "Authorization: Bearer $APP_JWT" -H 'Content-Type: application/json' \
     -d '{}' "$API/app/installations/$INSTALLATION/access_tokens"
   curl -fsS -H "Authorization: Bearer $APP_TOKEN" "$API/installation/repositories"
   ```

   Set APP_TOKEN privately from the first response before the second command. Expect exactly twelve IDs. Repeat with one named repository and reject excessive grants.
3. Exercise REST release creation, Git fetch/push, LFS transfer and linked package download/upload on all twelve and the excluded repository. Require zero excluded successes. Verify bot author, failing then passing required check and protection without independent grant. Change permissions and compare old and new tokens, updated labels and both notifications.
4. Remove, re-add, rename and transfer repositories. Verify frozen scope. Suspend locally then globally with pending retries. First subsequent operation on every affected channel must fail. Control account works during local stop. Resume globally and verify local stop remains. Check expiry, self-revocation, uninstall/reinstall and deletion separately.
5. Deny then approve OAuth consent. Verify overlap, read-only member publishing within grant, user via app attribution across all five object types, renewal and revoked refresh failure. Retest ordinary OAuth.
6. Push inside and outside coverage on both accounts. Compare recorder bodies and signatures, force one failure and replay, then remove coverage before retry. Expect only eligible events and subscription-independent lifecycle notices. Disable Apps and verify complete stop.
7. Preview invalid manifests, blocked and approved images, redirect, size and timeout limits. Check inert diagnostics and preserved old logo. Confirm valid preview once, race two exchanges and require one success. Repeat after ten minutes and require none.
8. Inspect secret-free audits and reconcile admin totals with fixtures. By June 2027 compare confirmed replacements with baseline for at least 30% adoption. Observe five first-time developers and five owners independently. Require at least four successful unaided conversions and four correct scope predictions, with every sampled release correctly attributed.

## Local verification on 2026-12-25

| Measure | Evidence | Remaining observation |
| --- | --- | --- |
| SC-001 | A synthetic baseline counted one distinct replacement among three accounts. | Measure actual partner adoption in June 2027. |
| SC-002 | Two accounts, twelve included repositories and one excluded passed the contents and package authorization checks. Separate HTTP tests covered repository metadata, Git clone and push, LFS batch download and container tags. | Repeat data transfers across the entire matrix. |
| SC-003 | Local suspension denied the next Git push, LFS, registry and derived registry requests. The control installation could still issue credentials. Global resume preserved local suspension. | Observe deliveries during suspension with a live queue. |
| SC-004 | Chromium confirmed a personal manifest, rejected code reuse and cancelled an organization preview. Concurrent redemption returned one bundle. | Five independent developer trials require participants. |
| SC-005 | Chromium showed the changed permission after installation. API and web assertions retained delegated attribution on issues, comments, reviews, releases and commits after deletion. | Five independent owner predictions require participants. |
| SC-006 | The two-account HTTP recorder verified signed bodies and account IDs. Four attempts and three successes matched the dashboard totals. An excluded push and a replay after removal produced no requests. | A process restart with a live queue remains untested. |

| Before installation | After granting contents read |
| --- | --- |
| <img src="apps-before.png" width="400" alt="Review with only metadata read access"> | <img src="apps-after.png" width="400" alt="Review showing the updated contents permission"> |

The full integration run reported six failures. Focused reruns passed after updating the expected cron total, providing Git LFS and GPG Agent in the temporary test environment, and rerunning the branch merge timeout. The complete suite has not passed in a single run.

Git and SQL have separate commit boundaries. Commit attribution is written after a successful push. A database failure at that point can leave an unattributed commit.
