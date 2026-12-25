# Validate Gitea Apps

Run this guide after implementation on a disposable instance. Use the API schemas and permission names in [the interface contract](contracts/interfaces.md) and the grant lifetimes in [the data model](data-model.md).

## Start an instance

From the repository root, install the toolchains listed in [build setup](../../docs/build-setup.md), Git LFS, curl and jq. Build and launch the local server.

```sh
make help
make build
./gitea web
```

Open the address printed by the server, complete setup with SQLite and create an administrator. Use separate browser profiles for Priya (app owner), Marcus (owner of the team organization), Lena (engineer) and the administrator. Create a second organization under a different owner. In the team organization create twelve private repositories named release-01 through release-12, each with an initial commit, plus an unselected private repository. Give Lena write access to release-01 and read access to release-02. Prepare a callback and webhook receiver under your control that records requests, and a test inbox for owner notifications.

## Register and install

1. As Priya, register a public app named ReleaseDesk with callbacks, an active receiver, a webhook secret, write permissions for contents, releases, and statuses/checks, plus a push subscription. Record the App ID and client credentials. Check the bot name, confirm it consumes no seat, and confirm its interactive login is denied.
2. Download two keys, record each fingerprint and verify that creating a third is refused. Use a JWT library to sign an RS256 App JWT with each key. Use the matching fingerprint as `kid`, the App ID as `iss`, current Unix time as `iat` and five minutes later as `exp`. Both tokens should read app identity. Delete one key and repeat with the same tokens. Only the retained key succeeds.
3. Have a repository admin request the app. Verify the request grants no access. As Marcus follow the notice, inspect the permissions and events, and confirm the twelve-repository selection. Record the installation ID from the callback. Install separately on the second organization and record its ID.

## Issue a token and verify the boundary

Set `API` to the instance API root (for example `http://localhost:3000/api/v1`), `INSTALL_ID` to Marcus's installation ID, `ORG` to the team organization name, and `APP_JWT` to a current JWT from the retained key. Run in a shell with tracing disabled.

```sh
TOKEN=$(curl -fsS -X POST "$API/app/installations/$INSTALL_ID/access_tokens" \
  -H "Authorization: Bearer $APP_JWT" -H 'Content-Type: application/json' \
  -d '{"repositories":["release-01"],"permissions":{"releases":"write","contents":"write"}}' | jq -er .token)
curl -fsS -H "Authorization: token $TOKEN" "$API/installation/repositories"
curl -fsS -X POST -H "Authorization: token $TOKEN" -H 'Content-Type: application/json' \
  -d '{"tag_name":"apps-trial-1","name":"Apps trial"}' "$API/repos/$ORG/release-01/releases"
curl -sS -o /dev/null -w '%{http_code}\n' -H "Authorization: token $TOKEN" "$API/repos/$ORG/release-02"
```

Expect only release-01 in the listing, a release authored by releasedesk[bot], and denial on release-02. Repeat issuance without narrowing and check all twelve repositories and the unselected thirteenth. Request one valid and one unselected repository in the same issuance call and expect rejection of the entire request. An explicitly empty repository list should yield zero reachable repositories.

Suspend Marcus's installation. Repeat the protected call on release-01 with the old token and verify denial. A separate token for the second installation should still work there. Resume Marcus's installation, verify the old token stays unusable, then issue a fresh token. Remove release-01 and verify the fresh token immediately loses access there. Transfer another selected repository and repeat the check. For an all-repositories installation, create a new repository and compare listings before and after issuing a fresh token. Revoke a working token with `DELETE /installation/token` and repeat its prior read.

Exercise Git over HTTP and Git LFS on selected and unselected private repositories using the installation token as the HTTP password. Fetch a repository and an LFS object on the selected repository, then repeat on the unselected one. Test push with read-only and write grants. For a supported package registry, repeat the same download/upload pair with packages read/write and a package linked to a selected repository. Verify denial when no authorized resource can be established.

## Verify the other workflows

| Trial | Action and expected outcome |
| --- | --- |
| Delegation | As Lena approve the app through OAuth2 authorization code consent. Receive the code at the registered callback and exchange it at the token endpoint, refresh the access token, and create a tag and release on release-01 after restoring coverage. Lena appears with “via ReleaseDesk”. The same call on release-02 is denied. Revoke consent and retry access and refresh. Bot access should still work. |
| Webhooks and merge rules | Push to a selected and unselected repository. Verify one ordinary delivery, its installation/account, and its HMAC-SHA256 signature over the received bytes. Inspect its outcome and redeliver from app settings. Remove coverage and repeat redelivery, expecting denial. Require an app check on a protected branch, publish a failed then successful check for the PR head, and observe merge eligibility with all other requirements satisfied. Verify a different app's identically named check cannot satisfy the rule. |
| Manifest | From the vendor site, submit a manifest with a permitted logo redirect. Check the preview, abandon it and verify no registration. Repeat and confirm. Exchange the redirect code twice and expect only one credential bundle. Concurrent exchanges should have one winner; a separate code older than ten minutes should fail. Verify the rendered avatar remains available when its source goes offline. Check field-local inert diagnostics with an invalid image and a blocked destination. |
| Approval changes | Increase permissions and add an event. Verify both installation owners receive a field diff in-app and by email. Check the “Updated” lines and compare newly issued grants before and after one owner approves. The other installation retains its previous approval. |
| Cutoffs | Suspend the app as site admin. Verify both installations reject prior tokens and ordinary deliveries, including retries. Attempt local resume while site suspension is active. Lift site suspension, then test uninstall with the receiver enabled and check the deletion lifecycle event and removal from repo settings. Disable the receiver and confirm no further deliveries. |
| Instance policy and reporting | With Apps disabled, check registration, access and ordinary delivery all stop and an existing OAuth2 client can still authorize. Restore Apps and turn off personal registration. Try both manual and manifest registration as a user and an organization owner. Check audit records contain changed fields and issuance counts without secrets. Compare aggregate counts to the registrations, installations, token issues and outcomes in the trial. For adoption, count only partner-confirmed baseline machine users deactivated after their replacement was installed. |

## Automated checks

Run the applicable suites from the repository root. The two named integration tests also exercise existing OAuth2 behavior. Consult [the test guide](../../docs/testing.md) for the other supported databases and e2e prerequisites.

```sh
make generate-swagger swagger-validate
make test-migration
make test-integration#TestOAuth2Application
make test-integration#TestAuthOAuth2Flows
GITEA_TEST_DATABASE=sqlite make test-integration
make test-e2e
```

Check that the generated Swagger lists the management and credential operations in the contract. Use a controlled clock in automated expiry tests and wait on recorded delivery outcomes in webhook tests.
