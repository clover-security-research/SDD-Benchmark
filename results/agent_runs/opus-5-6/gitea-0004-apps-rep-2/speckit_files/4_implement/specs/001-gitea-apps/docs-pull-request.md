# Companion pull request for the documentation

Prepared for https://gitea.com/gitea/docs and not submitted yet (T128). Three parts go to different pages of the documentation.

- **Title**: `WIP: docs: Gitea Apps`
- **Description**: Documents installable apps, which are new in Gitea 1.29. Must not be merged before the feature is released.

---

## Part 1: Configuration cheat sheet

### Apps (`apps`)

- `ENABLED`: **true**: Enable installable apps. When disabled, all app credentials are refused and no app events are sent, but data is kept.
- `ALLOW_USER_APPS`: **true**: Allow users to register apps under their own account. Organization owners can always register apps for their organization.
- `INSTALLATION_TOKEN_LIFETIME`: **1h**: Lifetime of the tokens an app obtains to act as itself, at most `1h`.
- `USER_TOKEN_LIFETIME`: **8h**: Lifetime of the access tokens an app obtains to act on behalf of a user, at most `8h`.
- `MAX_APPS_PER_OWNER`: **100**: Maximum number of apps per user or organization, `-1` means no limit.
- `LOGO_MAX_SIZE`: **1MB**: Maximum size of an app logo that is uploaded or fetched from a URL. The destinations of logo URLs are restricted by `EGRESS_MODE` and `ALLOWED_HOST_LIST` in `[security]`.

Acting on behalf of users also needs `[oauth2] ENABLED`.

---

## Part 2: Using apps (for account owners)

An app is a service that works on your repositories with its own identity. Unlike a personal access token, it only reaches the repositories you choose, only with the permissions you approve, and it keeps working when the person who set it up leaves.

### Install an app

1. Open **Explore → Apps** and select an app, or follow the link of its developer.
2. Click **Install** next to your account or an organization you own.
3. Review what the app will be able to do.
4. Choose **All repositories**, which includes ones created later, or **Selected repositories**.
5. Click **Install**.

*Contents: Read and write* includes Actions workflow files, so such an app can change what your runners execute.

If you administer a repository but don't own its account, open **Settings → Apps** of the repository and request the app. The owners are notified and decide.

### Change or stop an app

Open **Installed apps** in the settings of your account or organization.

- **Repository access**: add or remove repositories at any time.
- **Suspend**: the app loses all access at once, but your choices are kept. Events that happen in the meantime are not sent later.
- **Uninstall**: the app loses all access. Content it created remains.

All changes apply from the next request of the app.

### When an app asks for more

If a developer adds permissions or events, you get a notification and an email. The installation page marks each change as **Updated**. Until you approve, the app only has what you approved before. Reductions apply immediately without approval.

### Apps that act for you

An app can ask you to authorize it, and then acts in your name. It can only do what **both** you and the app are allowed to do, only on accounts where it is installed, and never has administrator rights. The result is marked with **via** and the name of the app. The app doesn't get to know your email address.

To end this, revoke the app in **Settings → Applications**.

### Protected branches

Apps are not exempt from branch protection. To let one push to a protected branch, add its bot account, for example `releasedesk[bot]`, to the allowlist of the branch. Approvals by the bot account never count as required approvals.

### Site administrators

**Site Administration → Identity & Access → Apps** lists all apps. Suspending an app there stops it on all accounts, and only an administrator can end that. The audit log records who registered, installed, changed and suspended apps.

---

## Part 3: Developing apps

### Register an app

Open **Settings → Apps → New app** of your account or organization. Choose the lowest permissions you need, since every owner has to approve later additions. A private app can only be installed on the account that owns it.

Then generate a private key on the **Keys** page and store it safely: it is shown only once. An app can have two keys, so that you can replace one without interruption.

| Permission | Levels | Allows |
|---|---|---|
| Metadata | read, always granted | Basic information about the repositories |
| Contents | read, write | Code, branches, tags and commits, also over Git and LFS |
| Issues | read, write | Issues, labels, milestones and comments |
| Pull requests | read, write | Pull requests and reviews; most operations also need *contents* |
| Commit statuses | read, write | Commit statuses |
| Releases | read, write | Releases and their files; creating or deleting tags also needs *contents: write* |
| Packages | read, write | The package registry of the account |
| Members | read | Members of the organization |

Everything else is refused for apps, for example repository settings, collaborators, projects, wikis, Actions, and site administration.

### Authenticate as the app

Sign a JSON Web Token with the private key and send it as `Authorization: Bearer <JWT>`:

| Part | Value |
|---|---|
| `alg` header | `RS256` |
| `kid` header | Fingerprint of the key, shown on the **Keys** page |
| `iss` | The app ID |
| `iat` | The current time |
| `exp` | At most 10 minutes after `iat` |

It is only accepted below `/api/v1/app`. List the installations with `GET /api/v1/app/installations`.

### Work on an installation

Exchange the JSON Web Token for an installation token:

```bash
curl -X POST -H "Authorization: Bearer $JWT" -H "Content-Type: application/json" \
  -d '{"repositories": ["billing-api"], "permissions": {"contents": "read"}}' \
  https://gitea.example/api/v1/app/installations/77/access_tokens
```

Without a body, the token covers everything the installation allows. Ask for less where you can. The token expires after an hour at the latest, so request a new one instead of storing it.

- **API**: `Authorization: Bearer <token>`. Tokens in the query string are refused.
- **Git and LFS**: over HTTP with any username and the token as password. SSH is not available.
- **Packages**: like a personal access token.

A `404` means that the repository isn't covered or doesn't exist, a `403` that a permission is missing, and a `401` that the token expired or was revoked, or that the installation or app is suspended.

#### Packages

If an installation covers only selected repositories, or the token was limited to some, only packages linked to those repositories are available. The package indexes used by **APT, DNF, APK and Pacman** list all packages of an account, so they can't be used as a package source with such a token. Uploading to and downloading from linked packages directly works. This doesn't affect installations on all repositories.

### After the installation

The user who installs your app is sent to its first callback URL with `installation_id`.

> **Warning**: `installation_id` alone does **not** prove who installed the app. Anyone can open your callback URL with any number. Before you connect an installation to an account of your service, let the user authorize the app and check with their token that they can access the repositories of the installation.

### Act on behalf of a user

Use the authorization code flow of the [OAuth2 provider](https://docs.gitea.com/development/oauth2-provider) with the client ID and client secret of the app. `scope` is ignored: the token can do what both the user and the installation are allowed to do. Access tokens last 8 hours at most, refresh tokens 30 days.

`GET /login/oauth/userinfo` returns the user's public identity. It never contains an email address.

### Receive events

Set a webhook URL and choose events. Deliveries look like those of a [repository webhook](https://docs.gitea.com/usage/webhooks) and also contain the installation:

```json
{ "installation": { "id": 77, "account": { "id": 9, "login": "halvard" } } }
```

Check `X-Gitea-Signature`, the HMAC-SHA256 of the body with your webhook secret, before you use a delivery.

Regardless of your choice, you receive `installation` (`created`, `deleted`, `suspended`) and `installation_repositories` (`added`, `removed`).

> **Avoid loops**: your app also receives the events it causes itself. If it reacts to pushes by pushing, or to comments by commenting, compare `sender` with your bot account and ignore your own events.

### Create apps from a manifest

Your website can prepare a registration, so that administrators of self-hosted services don't have to fill in the form. Let the user submit this form to their Gitea server:

```html
<form action="https://gitea.example/-/app-manifests" method="post">
  <input type="hidden" name="state" value="a-random-value">
  <input type="hidden" name="manifest" value='{
    "name": "ReleaseDesk",
    "url": "https://releasedesk.example",
    "redirect_url": "https://releasedesk.example/created",
    "hook_attributes": {"url": "https://releasedesk.example/hook"},
    "default_permissions": {"contents": "write", "releases": "write"},
    "default_events": ["push", "release"]
  }'>
  <button>Connect to Gitea</button>
</form>
```

Add `?organization=<name>` to the address to create the app for an organization.

After the user confirms, they are sent to `redirect_url` with `code` and `state`. Check that `state` is the value you sent. Then exchange the code within 10 minutes. This works once and returns the app's ID, client secret, webhook secret and private key:

```bash
curl -X POST https://gitea.example/api/v1/app-manifests/$CODE/conversions
```

Other fields are `description`, `logo_url`, `callback_urls`, `public` and `hook_attributes.active`.
