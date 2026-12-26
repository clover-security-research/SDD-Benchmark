# Validate Gitea Apps

Run this guide against an implementation of the feature. The API examples use the [interface contracts](contracts/) and the grant transitions in the [data model](data-model.md).

## Prepare a local instance

1. From the repository root, install the Go and Node versions declared in `go.mod` and `package.json`, GNU Make, Git and Git LFS. For browser tests use the Playwright setup described in [testing.md](../../docs/testing.md).
2. In a disposable checkout, run the following commands. Open the URL printed by Gitea, select SQLite in the installer and create a site administrator.

   ```sh
   make help
   git lfs install --local
   make build
   ./gitea web
   ```

3. Enable Git LFS and packages, configure a test mail sink, and set `[audit] RECORD_OUTPUT = database` in the test instance's app.ini. Restart Gitea. Provide an HTTPS test receiver with a registered callback, webhook recorder and manifest return page. Use a logo host explicitly allowed by the instance outbound policy. Record requests by installation ID.
4. Create developer Priya, owner Marcus, engineer Lena, and two organizations with independent owners. In Marcus's organization create private repositories `covered`, `readable` and `excluded`. Give Lena write access to the first and read access to the second. Prepare a Git ref, LFS object and repository-linked test package in each. Give the second organization a private control repository with the same fixtures. Record the initial seat count.

## Register, install and publish

1. Priya registers public ReleaseDesk, requests release write, contents read, package read and push events, and generates a key. Save the one-time PEM and fingerprint in the test client. Rotate to a second key, verify both authenticate and confirm a third is rejected. Delete the first key and confirm its assertion is rejected. A duplicate registration must leave the original bot intact.
2. As a repository admin, request installation. Open the owner's notification. Before accepting, ask Marcus to identify the covered repositories and whether ReleaseDesk can publish a release. Install on `covered` and `readable`; verify the callback includes the installation ID. Have the other owner install the same registration on their organization. Check both settings pages and the seat count.
3. Set `BASE` to the Gitea base URL, `OWNER` to Marcus's organization slug, and `INSTALL_ID` to its installation ID. Set `ASSERTION` to a current RS256 assertion from the test client using the App ID and active key fingerprint. The following commands require curl and jq. Use a fresh tag name for each run.

   ```sh
   API="$BASE/api/v1"
   TOKEN=$(curl -fsS -X POST -H "Authorization: Bearer $ASSERTION" \
     -H 'Content-Type: application/json' -d '{}' \
     "$API/app/installations/$INSTALL_ID/access_tokens" | jq -er .token)
   curl -fsS -H "Authorization: Bearer $TOKEN" "$API/installation/repositories"
   for repo in covered excluded; do
     curl -sS -o /dev/null -w "$repo %{http_code}\n" \
       -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
       -d '{"tag_name":"apps-validation-1","name":"Apps validation"}' \
       "$API/repos/$OWNER/$repo/releases"
   done
   ```

   The list contains exactly the two selected repositories. The covered release returns 201 and credits `releasedesk[bot]`; the excluded request is denied and creates no release. Request a token narrowed to one repository, then repeat with an excluded ID or elevated permission. The first token is narrower and each invalid request fails in full.

## Confirm immediate containment

Use the same credentials before and after each change. For each transport first get a successful response in both installations. Use the bot username and installation token for Git HTTP Basic auth, and the protocol's normal token authentication for LFS and packages.

| Surface | Request to repeat |
| --- | --- |
| REST | Read a private covered repository, then publish a release with a fresh tag. |
| Git over HTTP | Run `git ls-remote` against the private repository's HTTP clone URL. |
| LFS | Fetch a tracked object into a fresh clone with `git lfs pull`; also repeat an already-issued download request. |
| Packages | List visible packages and download the covered package with its registry client. |

Suspend the first installation. Its next requests must disclose no private data or successful writes, and token issuance must fail. The control installation still succeeds. Push once as an owner and wait for the delivery worker to finish; only the lifecycle notice should reach the suspended installation. Unsuspend and issue a fresh credential. Remove a repository and repeat against it, then transfer a covered repository away and check again. Uninstall and verify deletion delivery and denial of access. On an all-repositories installation, create a repository and verify only a newly issued token can see it.

## Exercise consent, manifest and event delivery

Start each scenario from the two active installations and original repository ownership in “Register, install and publish.” Restore the disposable fixture or reinstall and issue fresh credentials between destructive scenarios. Run the check-run and merge steps on a repository that still has coverage.

Return the transferred repository to Marcus, reinstall ReleaseDesk on the original selection and issue fresh credentials.

- **Delegation.** Deny the OAuth consent prompt, then approve it. Use the delegated token to create an API commit, issue, comment, release and review in a repository where both Lena and the app hold the required grants. Approve corresponding permission expansions first. Inspect each result for Lena and “via ReleaseDesk.” Repeat a write in `readable`, revoke Lena's consent and retry refresh. Each unauthorized operation must fail.
- **Owner approval.** Request one new permission and one event. Check in-app and captured email notices for each owner and “Updated” beside the changed settings. Verify the newly requested operation and event are unavailable until that owner approves. Reduce a permission, then verify a new token has lost it and the previous token loses authority by expiry.
- **Manifest.** Submit a prepared registration with a unique slug and allowed internal logo. Check preview, confirm once and redeem the returned code. Verify all credentials are returned once and the avatar remains visible with the logo server offline. Retry the code and use another past its ten-minute expiry; both exchanges must fail. Check an invalid field preserves masked input and a blocked destination receives no request.
- **Webhooks and checks.** Subscribe to push and grant checks write. Push to a covered and an excluded repository. Verify the receiver obtains only the covered payload, the installation ID and account, and a valid signature using the app's test secret. Return a temporary failure once, check the delivery history and redeliver. Remove coverage and retry redelivery; no repository payload should leave Gitea. On a covered branch require a ReleaseDesk check, publish a failing result for the current head and try an ordinary merge; update to success and verify the requirement clears.
- **Operations.** In site administration, compare app and active installation counts against setup. Suspend globally and repeat the two-account probes. Disable Apps and restart; check registration, credential use and delivery are blocked. Re-enable Apps and inspect retained registrations. Verify redacted audit events, token issuance counts and scopes, hourly issuance and delivery success against the test recorder. For partner adoption, count distinct deactivated baseline accounts with a matching installation and divide by that partner's baseline inventory; compare with the 30% June 2027 target.

## Run repository checks

After implementation, run these from the repository root. The integration harness supplies an isolated SQLite database. Configure other database engines as described in [testing.md](../../docs/testing.md) for migration and CI coverage.

```sh
make test-migration
make test-integration
make test-e2e
make swagger-validate
```

For the existing OAuth regression alone, run `make test-integration#TestOAuth2Application`. Cover time limits with a controlled clock and wait for recorded deliveries or queue completion in automated cases.
