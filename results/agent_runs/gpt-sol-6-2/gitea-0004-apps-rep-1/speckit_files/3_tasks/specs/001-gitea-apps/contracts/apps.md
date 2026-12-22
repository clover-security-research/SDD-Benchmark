# Gitea Apps interfaces

API paths below are relative to `/api/v1`. Use existing Gitea JSON error and pagination conventions, including `X-Total-Count` on lists. Dates are RFC 3339. IDs are numeric. Mutations require the credential and ownership shown below.

| Interface | Credential | Success |
| --- | --- | --- |
| `GET, POST /user/apps`, `GET, POST /orgs/{org}/apps` | Signed-in account owner or owner API credential | 200 list or 201 app with client ID and newly created client secret |
| `GET, PATCH, DELETE /user/apps/{id}` and organization equivalent | Same owner | 200 app or 204 delete |
| `GET, POST /user/apps/{id}/keys`, `DELETE /user/apps/{id}/keys/{fingerprint}` and organization equivalents | Same owner | 200 fingerprint list, 201 one-time PEM and fingerprint, or 204 |
| `GET /orgs/{org}/installations`, `GET, PATCH, DELETE /orgs/{org}/installations/{id}` | Organization owner | 200 list/detail/update or 204 delete. PATCH accepts repository selection, suspension state or approval revision |
| `GET /app`, `GET /app/installations`, `GET /app/installations/{id}` | App assertion | 200 app identity, installation list or installation detail owned by that app |
| `POST /app/installations/{id}/access_tokens` | App assertion | 201 with token, expiry, effective permissions, repository selection and IDs |
| `GET /installation/repositories`, `DELETE /installation/token` | Installation token | 200 current covered repository page or 204 revoke |
| `POST /app-manifests/{code}/conversions` | Conversion code | 201 with app ID, slug, client ID/secret, webhook secret and PEM |
| `GET, POST /repos/{owner}/{repo}/check-runs`, `GET, PATCH /repos/{owner}/{repo}/check-runs/{id}` | Authorized repository credential, owning app with check write for mutation | 200 list/detail/update or 201 create |

App records expose owner, bot identity, requested permissions and events, visibility, homepage, description, local logo URL, webhook configuration and callback URLs to authorized owners. General reads omit secrets. Installation records expose account, app, state, selection, approved grant and pending revision. Token issuance accepts optional `repository_ids` and `permissions`. Omission uses the corresponding current grant, and invalid or excessive scope fails as a whole. Invalid or revoked credentials receive 401. Out-of-scope operations receive 403 or the resource's existing privacy-preserving 404. Duplicate registrations and stale approvals return a conflict. Invalid input has field-level errors where supported.

App assertions use Bearer on app identity endpoints. Verify the signature, issuer, key, issue and expiry times with up to 60 seconds of clock skew, while enforcing a ten-minute maximum assertion lifetime. Use Bearer installation credentials on REST and the appropriate token-aware authentication for Git HTTP, LFS and registry challenges. OAuth uses the existing authorization-code and token routes with exact registered redirect matching and existing consent and revocation UI. Delegated author records display “via app name.”

## Browser flows

- Personal and organization Apps settings show owned apps and installations. App registration and key creation disclose credentials at creation. Public directory and app pages allow eligible account owners to install. A private app allows installation on its owner account.
- Install review displays plain-language permissions/events and all or selected repositories. On success redirect the browser to the install callback with `installation_id`. Update review highlights changed lines as Updated. Owners receive email and in-app notices. Repository Apps settings show covering installations and let repository admins notify account owners with an app request.
- App manifest submission stages a review for an eligible signed-in owner. Confirm via a Gitea form. Redirect with `code` and optional submitted `state`. Field diagnostics retain safe input, and logo errors may show status and content type. Cancel creates no app.
- Site administration → Apps shows counts and global suspend/restore. App settings expose Recent deliveries and authorized redelivery.

## Webhook payloads

Keep the event-specific Gitea payload and standard Gitea signature and delivery headers. Add `installation` with `id` and `account`. Ordinary families are push, create, delete, pull request, pull request review, issues, issue comment, release, status, check run, repository and member. Installation lifecycle deliveries include created, deleted and suspended actions, and repository selection deliveries include added/removed repositories. Disabled apps at the instance feature level and disabled webhook destinations suppress sends. Ordinary delivery requires active app and installation plus current subscription and coverage.
