# Documentation for Gitea Apps

Text for a companion pull request in the documentation repository. Publishing it needs a maintainer.

## Configuration: `[app]`

- `ENABLED`: **true**: Enables Gitea Apps. Turning it off stops all app credentials and events without deleting any data.
- `ALLOW_USER_APPS`: **true**: Allow users to register apps under their own account. Organization owners can always register apps under their organizations.
- `INSTALLATION_TOKEN_LIFETIME`: **1h**: Lifetime of installation tokens, at most 1h.
- `USER_TOKEN_LIFETIME`: **8h**: Lifetime of the tokens apps use to act for a user, at most 8h.
- `MAX_APPS_PER_OWNER`: **100**: Maximum number of apps a user or organization can register.
- `LOGO_MAX_FILE_SIZE`: **1048576**: Maximum size of app logos in bytes.

App webhooks and logo downloads follow `[security] ALLOWED_HOST_LIST`. Add internal servers there if apps run on them.

## Usage: Gitea Apps

An app is an integration with its own bot account and permissions. Unlike a machine user, it only reaches the repositories where an owner has installed it, and it uses tokens that expire after an hour.

### Register an app

Open **Settings > Apps > Register App** in your account or organization. Request only the permissions the app needs: owners see them before they install the app, and have to approve everything you add later. The name in URLs also names the bot account, `<name>[bot]`. It can't be changed, and isn't available again after the app is deleted.

Register apps that a team depends on under an organization, because an app can't be transferred to another owner.

Client secret, webhook secret and private keys are shown only once.

### Authenticate as the app

Generate a private key on the page of the app and sign a JWT with it:

- header: `alg` is `RS256`, `kid` is the ID of the key
- claims: `iss` is the App ID, `iat` the current time, `exp` at most 10 minutes later

The JWT is only accepted for requests about the app itself, for example `GET /api/v1/app/installations`.

To replace a key, generate a second one, switch the app to it and delete the first one. Deleting a key also ends all installation tokens obtained with it.

### Get an installation token

```bash
curl -X POST -H "Authorization: Bearer $JWT" https://gitea.example.com/api/v1/app/installations/$INSTALLATION_ID/access_tokens
```

Send `repositories` and `permissions` in the body to get a token that can do less. The token works for:

- the API: `Authorization: Bearer <token>`
- Git over HTTPS and LFS: `https://x-access-token:<token>@gitea.example.com/owner/repo.git`
- package registries: `x-access-token` as user, the token as password

A token stops working when it expires, or as soon as the installation is suspended or removed. Request a new one when the API answers with 401.

Packages that are not linked to a repository, and publishing new packages, need an installation on all repositories.

### After the installation

Users are sent to the first callback URL of the app with `installation_id` in the query. Anybody can open this URL with any number, so don't trust it. Check the installation with `GET /api/v1/app/installations/{id}`, and let the user authorize the app and compare with `GET /api/v1/user/installations` before you connect an installation to a user of your service.

### Act for a user

Use the client ID and client secret with the [OAuth2 provider](https://docs.gitea.com/development/oauth2-provider). The redirect URL must be exactly one of the callback URLs, and scopes are ignored. The token can do what both the user and the app are allowed to do, only on accounts where the app is installed. What the app does with it is shown as "via" the app.

Every refresh token works once. If one is used again, the authorization ends and the user has to authorize the app again.

### Receive events

Events of all installations are sent to the webhook URL of the app. They look like [webhooks](https://docs.gitea.com/usage/webhooks) of a repository and have an additional `installation` object. Verify `X-Gitea-Signature` with the webhook secret.

The events `installation` (`created`, `deleted`, `suspended`, `unsuspended`, `permissions_approved`) and `installation_repositories` (`added`, `removed`) are always sent. Failed deliveries are not repeated automatically, use **Recent Deliveries** to send them again.

### Create an app from a manifest

A website can register an app for its users. Submit a form with a JSON `manifest` and an optional `state` to `https://gitea.example.com/-/apps/manifest`, or add `?organization=<name>` for an organization:

```json
{
  "name": "Release Desk",
  "url": "https://releasedesk.example.com",
  "redirect_url": "https://releasedesk.example.com/created",
  "callback_urls": ["https://releasedesk.example.com/installed"],
  "public": false,
  "hook_attributes": {"url": "https://releasedesk.example.com/events"},
  "default_permissions": {"contents": "read", "releases": "write"},
  "default_events": ["push"]
}
```

After the user has confirmed, they return to `redirect_url` with a `code` and your `state`. Exchange the code within 10 minutes with `POST /api/v1/app-manifests/{code}/conversions` for the App ID, private key and secrets. It works once.

### Install and manage apps

Choose an app in the [app directory](https://gitea.example.com/-/apps) and select the repositories it may access. Manage it under **Settings > Installed Apps**:

- **Suspend** ends all access immediately. Existing tokens don't work again after you unsuspend the app.
- When an app requests more, all owners are notified. It keeps its current permissions until an owner approves the change.
- Repository administrators see the apps of a repository in its settings, and can request others from the owners.

Bot accounts can be added to the allowlists of protected branches. The app still needs the permission to write contents, and also pull requests to merge. Reviews by apps don't count as required approvals.

### Administration

Site administrators see all apps under **Site Administration > Apps** and can suspend an app on the whole instance. The metrics `gitea_apps`, `gitea_app_installations`, `gitea_app_tokens_issued_total` and `gitea_app_deliveries_total` show how apps are used.
