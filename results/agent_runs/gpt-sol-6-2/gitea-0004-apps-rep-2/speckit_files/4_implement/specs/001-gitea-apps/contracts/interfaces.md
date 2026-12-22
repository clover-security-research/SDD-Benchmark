# Gitea Apps interface contracts

## REST v1

Paths below are relative to `/api/v1`. Owner operations require existing user credentials and the corresponding personal or organization ownership check. Organization-scoped operations resolve the organization from the route. List endpoints use `page`, `limit` and `X-Total-Count`.

| Methods and path | Credential | Contract |
| --- | --- | --- |
| GET `/apps`, `/apps/{slug}` | Public discovery | Return public metadata and requested grants. Permit owners to view their private app by slug. |
| GET/POST `/user/apps`, `/orgs/{org}/apps` | Owner | List or create registrations. Create accepts the registration fields from FR-001 and returns the app ID and client credentials. |
| GET/PATCH/DELETE `/{owner-scope}/apps/{id}` | Owner | Read, update or delete owned registration. Scope is `user` or `orgs/{org}`. PATCH fields are optional. |
| GET/POST `/{owner-scope}/apps/{id}/keys`, DELETE `…/keys/{key_id}` | Owner | List public fingerprints, generate one PEM, or revoke the key. |
| GET/POST `/{owner-scope}/installations`, GET/PATCH/DELETE `…/installations/{id}` | Installing owner | List, install, inspect, update selection or suspend/restore, and uninstall. Create takes app ID, repository mode, selected repository IDs and reviewed revision. PATCH may accept a reviewed revision for grant approval. |
| GET `/app`, `/app/installations`, `/app/installations/{id}` | App proof | Return the caller app or only installations belonging to it. |
| POST `/app/installations/{id}/access_tokens` | App proof | Optional `repository_ids` and `permissions`; omission uses the approved scope. Empty explicit repository list grants no repository access. Return token, expiry and effective permissions. |
| GET `/installation/repositories`, DELETE `/installation/token` | Installation token | Paginate currently accessible repositories or revoke the caller's token. |
| POST `/app-manifests/{code}/conversions` | Single-use code | Return app ID, client ID and secret, webhook secret and PEM. Expired, consumed and unknown codes produce the same 404 response. |
| POST `/repos/{owner}/{repo}/check-runs`, PATCH `…/check-runs/{id}` | Scoped app credential | Create/update app-owned basic runs with commit SHA, name, status, conclusion and optional summary/details URL. |

Use Bearer credentials for REST. App proofs carry app ID in `iss`, key ID in `kid`, `iat` and `exp`; require RS256, current app/key binding, a maximum ten-minute proof lifetime and 60-second clock tolerance. An app proof is valid only for app identity and installation management endpoints in its credential class. Use HTTP Basic with the installation token as password for Git HTTPS and LFS and adapt existing registry authentication for package clients without broadening grants. Unmapped operations deny app credentials. Package operations must resolve a repository binding or be denied. First publish requires establishing the authorized binding before the package is exposed. Return 401 for invalid or expired authentication, 403 for insufficient permission on a visible target and 404 for inaccessible resources where existing Gitea routes conceal them. Return field-level validation errors for invalid scope requests and conflicts for stale approvals. Existing successful response conventions apply. Mark credential-bearing responses `Cache-Control: no-store` and redact credential values and conversion codes from logs.

## Browser workflows

- Personal and organization settings expose owned apps, installed apps and owner approval. Public directory entries lead to a permission/event review, account and repository selection, and confirmation. Send the installation ID to the saved installation callback, if configured.
- Repository settings show covering installations and allow repository administrators to notify account owners. Protected-branch settings offer only covering app bots and require the usual branch permissions.
- Site administration lists apps, install counts and suspend/restore actions. Owner settings show changed permission/event rows as “Updated,” current and offered grants, and eligible delivery retries.
- Manifest entry accepts JSON with the fields in FR-015. Preview shows validated fields and the imported local logo. Only owner confirmation creates the app. Redirect to the validated conversion destination with the one-time code. Show safe status and content type in logo field errors when available.
- App-backed OAuth uses the existing authorization and token endpoints. The owner-registered callback must match. Show first-use consent and allow the user to revoke authorization. Access and refresh credentials use the delegated grant. Supported user contributions show “via <app>”.

## Webhooks

Keep the existing event body and add `installation: {id, account: {id, login}}` for Apps deliveries. Use `X-Gitea-Event`, `X-Gitea-Delivery` and `X-Gitea-Signature` with HMAC-SHA256 over the exact body bytes using the configured secret.

Ordinary subscriptions cover push, create, delete, pull request, pull request review, issues, issue comment, release, status, check run, repository and member events. Check event subject permissions and effective subscription before a send or retry. Member events require organization-member read. Installation lifecycle payloads use event `installation` with actions `created`, `deleted`, `suspended` and `installation_repositories` with added/removed repository IDs. These use an enabled app webhook and do not depend on ordinary subscriptions.

## Operator settings and observability

Use an `[apps]` configuration section for feature and user-registration switches (both default on), installation lifetime (default and maximum one hour), user access lifetime (default eight hours), app quota (100 per owner), maximum logo bytes (default 1 MB) and administrator-approved internal logo sources. Feature disablement gates Apps registration, authentication and ordinary delivery while existing OAuth2 clients continue to operate.

Record the app, actor and affected installation as applicable. Audit app changes by field name, key changes by identifier, repository selection changes by repository ID and issuance by installation, repository count and permission levels. Expose current registered-app and active-installation gauges and counters for token issuance and delivery outcomes so operators can calculate hourly issuance and delivery success.
