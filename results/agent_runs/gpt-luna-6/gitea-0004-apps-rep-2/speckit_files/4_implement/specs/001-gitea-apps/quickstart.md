# Quickstart: Validate Gitea Apps

This guide describes the validation run for the planned feature. It assumes the app UI, API routes, and focused test files have been implemented.

## Prerequisites

- A development Gitea checkout with Go and frontend dependencies installed.
- A local Gitea instance using SQLite, the default Apps-enabled and user-registration settings, and one user plus one organization with at least two repositories.
- A second user who can administer one repository but does not own its organization.
- The generated private key for an app and an app-signed JWT whose expiry is no more than ten minutes.

Start the development instance with:

    make build
    ./gitea web

Use the local base URL, for example http://localhost:3000. No external database service is required for the SQLite scenarios.

## Validate registration and key disclosure

1. Sign in as a user and create a public app under the user account. Set its name, callback URL, webhook endpoint, permissions, and event subscriptions.
2. Confirm the app receives a unique slug and a bot user that cannot sign in. Confirm the bot is not counted as an individual user.
3. Save the private key from the creation response. Reload the app settings and confirm only the key fingerprint is visible.
4. Create two active keys and verify another creation is rejected. Revoke one key and verify it can no longer authenticate.
5. Repeat registration under an organization as an organization owner. Confirm a non-owner cannot edit the app.

Expected result: the app and bot are separate from the registering human; raw private key material appears only at creation, and ownership checks follow the account.

## Validate manifest review and one-time exchange

1. Submit a valid manifest from a signed-in developer site and confirm Gitea shows a review page without creating an app.
2. Use an invalid callback and an invalid logo response in separate previews. Verify each problem is shown against the relevant field and the logo response includes available status, content type, and a bounded response excerpt.
3. Confirm the valid preview and follow the redirect to the registered callback.
4. Exchange the returned code once using POST /api/v1/apps/manifest/exchange. Exchange the same code again and verify no credentials are returned.
5. Verify an exchange code older than ten minutes is rejected.

Expected result: confirmation creates one app and its first key; the code is single-use and the initial private key is returned once.

## Validate installation access and narrowing

1. As an organization owner, install the public app and select one repository. Review the permission and event summary before confirming.
2. As a repository administrator who is not an organization owner, request the app for the second repository. Verify the request notifies organization owners but does not grant access.
3. Set the values for the local app, installation, and selected repository:

    export GITEA_URL=http://localhost:3000
    export APP_JWT='replace-with-app-signed-jwt'
    export INSTALLATION_ID=1
    export REPOSITORY_ID=123
    export ORG='your-org'
    export ALLOWED_REPO='selected-repo'
    export DENIED_REPO='unselected-repo'

4. With the app JWT, list installations and create an installation credential:

    curl --fail-with-body -H "Authorization: Bearer $APP_JWT" \
      -H "Content-Type: application/json" \
      -d "{\"repository_ids\":[$REPOSITORY_ID],\"permissions\":{\"contents\":\"read\"}}" \
      "$GITEA_URL/api/v1/app/installations/$INSTALLATION_ID/access_tokens"

5. Use the issued credential against an allowed repository operation and a disallowed repository operation:

    export INSTALLATION_TOKEN='replace-with-issued-token'
    curl --fail-with-body -H "Authorization: Bearer $INSTALLATION_TOKEN" \
      "$GITEA_URL/api/v1/repos/$ORG/$ALLOWED_REPO/contents/README.md"
    curl -i -H "Authorization: Bearer $INSTALLATION_TOKEN" \
      "$GITEA_URL/api/v1/repos/$ORG/$DENIED_REPO/contents/README.md"

6. Request a repository or permission outside the installation grant and verify issuance fails. Verify the credential expires within one hour and explicit revocation rejects it immediately.
7. Change the app permissions and repository selection. Confirm new credentials use the new grant and existing credentials retain their recorded grant only for the remaining lifetime.
8. Create a new repository after installing with all-repository coverage and verify a subsequent credential includes it.

Expected result: permissions and repository coverage are independently checked, requests outside the grant fail, and all-repository installations cover later repositories.

## Validate user authorization and attribution

1. Use the existing OAuth authorization page to authorize the app as a signed-in user.
2. Use the user token on a repository that is both readable by the user and covered by an active installation; verify the operation succeeds within app permissions.
3. Repeat against a repository outside the intersection or an app permission and verify it fails.
4. Create supported content and confirm the activity names the user and identifies the app. Refresh before the 30-day limit and confirm a token past that limit cannot be renewed.

Expected result: user authorization never grants access beyond the user, installation, or app permission intersection.

## Validate events, suspension, and check runs

1. Trigger a subscribed repository event and inspect its signed delivery and delivery history.
2. Request redelivery and confirm the saved event payload is sent again with a recorded attempt.
3. Suspend one installation. Verify its next API request fails and pending/new deliveries are not sent, while another installation of the same app remains active. Restore the installation and verify access resumes.
4. Publish a check run with check write permission, select the check as required for a protected branch, and confirm a matching successful run satisfies the rule. Repeat without check write permission and verify the write is rejected.

Expected result: lifecycle controls apply per installation, delivery history is attributable, and check-writing permission is enforced.

## Automated validation commands

Run the focused tests added with implementation:

    go test -run '^TestApp' ./models/app/
    go test -run '^Test(App|Manifest)' ./services/app/
    make test-integration#TestApp
    GITEA_TEST_E2E_FLAGS='tests/e2e/apps.test.e2e.ts' make test-e2e

Use the focused e2e run for registration, manifest confirmation, and owner installation review. Run the app integration tests for selected repository access, check run lifecycle, and one-time manifest exchange. Validate the new XORM schema with:

    make test-migration

Run `make generate-swagger` after changing the API contract annotations.
