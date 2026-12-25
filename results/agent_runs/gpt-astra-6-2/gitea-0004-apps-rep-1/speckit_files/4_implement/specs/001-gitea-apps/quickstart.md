# Quickstart: validate Gitea Apps

Run these scenarios against a disposable instance built from the implemented feature. The expected results below are acceptance criteria. See the [interface contracts](contracts/interfaces.md) for request fields and the [data model](data-model.md) for credential and installation lifetimes.

## Start the instance

Install the tools in [build setup](../../docs/build-setup.md), plus Git LFS, curl and jq. Use a webhook receiver that records raw requests, a developer callback that receives the manifest code and installation ID, an SMTP capture service, and a logo host permitted by the instance outbound policy. Use distinct callback and event URLs.

```sh
make help
make build
./gitea web
```

Complete the local installer with SQLite. In the instance configuration enable the LFS server, package registry and test mailer. Allow the specific receiver and logo destinations in the instance egress policy. Restart after configuration changes. Keep Apps at its defaults for the first pass.

Create a developer (Priya), an organization owner (Marcus), an engineer (Lena) and a site administrator (Aditya). In Marcus's private organization `acme`, initialize `service-a`, `service-b` and `service-c` with a commit. Give Lena write access to A and read access to B. Put one LFS file in A and publish a generic package linked to A with a known downloadable file. Repeat with another account and private repository to provide a control installation.

### Instance configuration

Set these options in the `[apps]` section of the instance configuration.

| Option | Default | Effect |
| --- | --- | --- |
| `ENABLED` | `true` | Enable registration, app authentication and event delivery. |
| `ALLOW_USER_APPS` | `true` | Allow personal accounts to register apps. |
| `INSTALLATION_TOKEN_LIFETIME` | `1h` | Set the validity of newly issued installation tokens, up to one hour. |
| `USER_TOKEN_LIFETIME` | `8h` | Set the validity of delegated user access tokens. |
| `MAX_APPS_PER_OWNER` | `100` | Limit registrations per personal account or organization. |
| `LOGO_MAX_SIZE` | `1MB` | Limit downloaded logo bytes before resizing. |

## Register, install and publish

1. Record the initial instance seat count. As Priya, register public app ReleaseDesk. Request contents and releases write, packages read, statuses/checks write and push events. Enable its receiver and configure the callbacks. Generate a key. Download the PEM once and compare its fingerprint to the active key in settings. Verify the seat count still matches its initial value.
2. As Marcus, open the app from the directory. Review the permission and event descriptions, select only A and B and confirm. Take the installation ID from the registered callback. Install the same app on the control account.
3. With a JWT library, sign a fresh RS256 assertion using the downloaded key, the fingerprint in `kid`, the app ID in `iss`, current epoch seconds in `iat` and an expiry five minutes later. In a shell set `ASSERTION` to the signed assertion and `INSTALLATION_ID` to Marcus's installation. Run:

```sh
BASE=http://localhost:3000
API="$BASE/api/v1"
TOKEN=$(curl -fsS -X POST -H "Authorization: Bearer $ASSERTION" \
  -H 'Content-Type: application/json' -d '{}' \
  "$API/app/installations/$INSTALLATION_ID/access_tokens" | jq -er '.token')
curl -fsS -H "Authorization: Bearer $TOKEN" "$API/installation/repositories"
curl -fsS -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"tag_name":"v1-bot","name":"Bot release"}' "$API/repos/acme/service-a/releases"
```

The repository list contains A and B. The release author is `releasedesk[bot]`. Reading C and creating an issue on A both fail. Mint a token narrowed to A and verify B is inaccessible. Add C to the installation and verify only a newly issued, sufficiently broad token reaches it. Remove C and retry that token immediately. Rotate to a second key, verify both work, then delete the first. An assertion signed with the deleted key fails on the next mint. The installation stays usable and the seat count stays at its baseline.

## Verify the incident controls

Obtain tokens for both installations. Run each probe below on its own selected repository to establish success. Set `ORG`, `REPO`, `OID` and `PACKAGE_PATH` for each fixture. Use the stored LFS object's actual OID and a generic package path such as `generic/widget/1.0.0/widget.txt`.

```sh
BOT='releasedesk[bot]'
curl -fsS -o /dev/null -H "Authorization: Bearer $TOKEN" "$API/repos/$ORG/$REPO"
curl -fsS -o /dev/null -u "$BOT:$TOKEN" \
  "$BASE/$ORG/$REPO.git/info/refs?service=git-upload-pack"
curl -fsS -o /dev/null -u "$BOT:$TOKEN" "$BASE/$ORG/$REPO.git/info/lfs/objects/$OID/probe"
curl -fsS -o /dev/null -u "$BOT:$TOKEN" "$BASE/api/packages/$ORG/$PACKAGE_PATH"
```

Suspend the Acme installation. Start new requests using both credentials on their respective resources. All four Acme probes must fail without returning protected data. All four control probes still succeed. Token issuance for Acme fails. After resuming, repeat with the old and a fresh token. Only the fresh one succeeds. Test current-token revocation separately. Instance-wide suspension must stop both installations. After lifting it, uninstall Acme and confirm reinstalling gives a new ID and cannot restore the old token.

## Consent and attribution

As Lena, decline ReleaseDesk's OAuth2 authorization request and confirm the callback receives no usable grant. Repeat and consent. Exchange the authorization code at the OAuth2 token endpoint. With this token call GET /api/v1/user/installations/{id}/repositories to list reachable repositories and repeat the release request with a new tag. A succeeds under Lena's name with “via ReleaseDesk”. B lists successfully but rejects the release. Ask a reviewer to identify the human and automated authors from the two releases. Revoke Lena's authorization and verify both the access token and refresh flow stop working.

## Manifest, notifications and checks

1. From the developer callback site, submit a second app's manifest. Use an invalid field and check inline feedback with masked secrets. A blocked logo destination yields a policy error with no response body. Retry with an approved internal logo. Inspect the preview's locally served 256 × 256 image. Confirm once and redeem the returned code within ten minutes. The response includes the initial credentials. A second exchange fails.
2. Push as an engineer to selected and unselected private repositories. In Recent deliveries verify that only the selected push appears, with installation ID and account. Verify the signature over the raw body with a standard HMAC-SHA256 library and the configured secret. Make the receiver fail once, restore it and redeliver. Check both outcomes. Remove the repository before another redelivery and verify no ordinary payload reaches the receiver. Confirm lifecycle notices still identify the removed selection or installation.
3. Add an issue-write permission and issue subscription. Marcus receives an in-app notice and email with changed lines marked “Updated”. Before approval, new tokens cannot write issues and no issue events arrive. Approve, mint a fresh token and repeat. The write and delivery now succeed.
4. Require an app check on a protected branch. Open a pull request, publish a failing check run against its head SHA, then update it to passing. Merge becomes available only after the required result passes. Add the bot to a protected-branch allowlist and confirm a contents-read token still cannot push.
5. In site administration, compare app and installation totals, hourly token issuance, and delivery successes against the recorded operations. Inspect audit records for the affected IDs, changed fields, selection counts and permissions. Secret values must be absent. Disable Apps and restart. Verify all app probes and deliveries stop while a pre-existing ordinary OAuth2 client's authorization flow still succeeds.

## Regression and partner validation

From the repository root run the standard checks after implementation:

```sh
make generate-swagger swagger-validate
make test-backend
make test-integration
make test-migration
make test-e2e
```

In integration tests use a controlled clock for expiry and a receiver that signals completed deliveries. Cover removal and transfer, all-repository additions, selection changes during queued retries, LFS batch-to-object authorization, and unlinked package access. Compare responses before and after each transition on private data. Run migrations and integration coverage across the supported databases as described in the [testing guide](../../docs/testing.md).

During partner review repeat manifest registration and have the owner select twelve of thirteen private repositories unassisted. Confirm the thirteenth remains inaccessible. Record each partner's baseline machine users and confirmed app replacements. By June 2027 divide distinct deactivated, partner-confirmed replacements by the baseline and compare with the 30% target.

### Local validation on 24 December 2026

On a disposable instance, one installation request selected twelve of thirteen private Acme repositories. The thirteenth stayed inaccessible. The walkthrough verified the bot-authored release, stable individual account count, signing-key rotation and token revocation. Authenticated requests exercised Git discovery, LFS object download, linked package download and the OCI token exchange. Revocation also invalidated the derived OCI credential. After restarting a copy of the instance with Apps disabled, the REST, Git, LFS, linked package and derived registry probes all failed authentication. An ordinary OAuth client registered before the restart completed consent, exchanged its code and read the consenting user profile.

Chromium, Firefox and WebKit each passed the owner-review callback and release-attribution scenarios. Across 36 app audit events, metadata used only the expected identifiers, changed fields, selection count and permissions. No signing key or app access token appeared in the inspected records.

The walkthrough used fixture accounts. Partner confirmation and a measured machine-user baseline for the June 2027 target are outstanding.
