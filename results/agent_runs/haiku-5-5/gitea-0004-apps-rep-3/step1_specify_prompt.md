/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/gitea.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD: Gitea Apps — installable integrations with their own identity

| | |
|---|---|
| **Status** | Draft v0.7, in review |
| **Author** | Noor Haddad (Product, Integrations) |
| **Engineering lead** | Tobias Lindqvist (API & Auth) |
| **Design** | Mei-Ling Ortega |
| **Contributors** | Samuel Okafor (Webhooks & Notifications), Ilse Verbeek (Repositories), Rahul Menon (Admin & Storage) |
| **Last updated** | 1 December 2026 |
| **Design-partner review** | 19 January 2027 |
| **Target release** | 1.29 (feature freeze 5 February 2027, release 12 March 2027) |

## 1. Summary

Every team that automates Gitea today does it the same way: someone creates a "machine user", gives it a personal access token with broad scopes, adds it to every team it needs, and pastes the token into a bot, a CI system or a chat integration. The token never expires, belongs to no one, uses a seat, and nobody remembers what it can reach.

**Gitea Apps** replace machine users with a first-class integration model:

- An **app** is registered once on the instance, by any user or organization, with the permissions and events it needs.
- An organization owner **installs** the app on the organization (all repositories, or a selection) after reviewing those permissions.
- The app authenticates with its **private key**, exchanges it for a **short-lived installation token**, and acts as its own **bot account** (`releasedesk[bot]`).
- The app can also act **on behalf of a signed-in user** who authorizes it, for apps with their own web UI.
- The app receives **one webhook stream** for all its installations.

## 2. Background and problem

- 1,140 machine users exist across the 18 self-hosted customers who shared telemetry with us in October 2026; 74% of their tokens have the `all` scope and 61% were last rotated more than a year ago.
- Machine users account for 6–9% of billed seats at our three largest subscription customers.
- 167 forum and issue threads in 2026 ask for "GitHub Apps on Gitea", "bot accounts" or "installation tokens". Integrations that support GitHub Apps (release tooling, dependency bots, chat-ops) cannot support Gitea without a separate PAT-based mode.

What design partners told us (Appendix A):

- "When an engineer leaves, we find out three months later that their bot token was the one deploying production." (head of platform, Halvard Logistics)
- "We want to install a vendor's bot on twelve repositories, not on the whole organization, and see exactly what it can do." (security architect, Corvina Health)
- "Our internal tools team ships a dozen bots. Registering each one by hand takes an afternoon; on GitHub it's one click from a manifest." (developer productivity lead, Tessaract Games)
- "Our engineers use our release portal, not the Gitea UI. The portal should act as the engineer, so the release shows who cut it." (release manager, Halvard Logistics)
- "If a bot misbehaves at 2 a.m., the on-call owner needs one button that stops it." (SRE manager, Ondine Energy)

## 3. Goals

- **G1. Integrations without machine users.** An integration has its own identity, uses no seat and never shares a person's credentials.
- **G2. Owners decide what an app can reach.** An organization owner sees an app's permissions and chooses its repositories before it can do anything in the organization.
- **G3. Short-lived credentials.** The only long-lived secret is the app's private key, held by the app; everything sent with an API request expires within hours.
- **G4. Suspend instantly.** An owner who suspends or uninstalls an app cuts off its access to the organization at once.
- **G5. Build once, install anywhere.** A public app registered on the instance can be installed by any organization on the instance without the developer's involvement.
- **G6. One-click setup.** A developer can register a fully configured app from a manifest in one step.

## 4. Non-goals

- A paid marketplace, billing or app reviews.
- Apps that span several Gitea instances (federation).
- Hosting app code in Gitea. Apps run wherever their developers run them (Actions-based apps are a later PRD).
- Replacing the existing OAuth2 applications. They keep working; Gitea Apps are recommended for new integrations.
- Fine-grained personal access tokens (separate PRD).

## 5. Personas

- **Priya, app developer.** Builds *ReleaseDesk*, a release portal used by several organizations on the instance. Has an ordinary Gitea account. Any user can register apps (Section 12).
- **Marcus, organization owner.** Owner of the `halvard` organization. Installs apps, chooses repositories, suspends apps.
- **Repository admins.** Admins of individual repositories. Can see installed apps on their repository and request an app from the owners.
- **Lena, organization member.** Engineer in `halvard`. Has read access to most repositories through the `engineering` team and write access to the two services her team owns. Uses ReleaseDesk daily.
- **Aditya, site administrator.** Runs the instance. Configures `[apps]` settings, can suspend any app instance-wide.

## 6. Concepts

| Concept | Description |
|---|---|
| **App** | Registered by a user or an organization (the app owner). Has a name, slug, homepage, description, logo, **permissions**, **subscribed events**, webhook URL and secret, callback URL, and visibility: *private* (installable only on the owner's account) or *public* (installable by any organization or user on the instance). |
| **Permissions** | Per category, `none`, `read` or `write`: metadata (always read), contents, issues, pull requests, commit statuses and checks, releases, packages, organization members (read only). Same categories as token scopes, applied per repository. |
| **Bot account** | Created with the app, `<slug>[bot]`, user type Bot. Appears as the author of everything the app does with an installation token. Uses no seat and cannot sign in. |
| **Installation** | An app installed on one account (organization or user). Has a **repository selection**: *All repositories* (including repositories created later) or *Selected repositories*. The selection decides which repositories the installation's tokens can access. |
| **App key** | An RSA key pair generated in app settings. Gitea keeps the public key; the private key is downloaded once. Up to two active keys per app, for rotation. |
| **App JWT** | A short JWT the app signs with its private key, used only to call the `/api/v1/app/...` endpoints. |
| **Installation token** | Issued to the app for one installation, valid one hour, sent as `Authorization: token <t>` on any API or Git-over-HTTP request. Acts as the bot account. |
| **User-to-server token** | Issued when a user authorizes the app through the "Sign in with" flow. Acts on behalf of that user. Valid eight hours, with a refresh token valid 30 days. |
| **Manifest** | A JSON document describing an app, submitted from the developer's website to create the app in one step. |

## 7. User flows

### 7.1 Register an app

1. Priya opens **Settings → Apps → New app** (her account) or **Organization settings → Apps** (an organization she owns).
2. She fills in name, homepage, description, webhook URL and secret, callback URL, permissions, events and visibility, and uploads a logo.
3. Gitea creates the app and its bot account and shows the **App ID** and client credentials. She generates an app key and downloads the private key.

### 7.2 Create an app from a manifest

1. Priya's website shows a **Create on Gitea** button. It POSTs a form with a `manifest` field to `https://<gitea>/user/settings/apps/new-from-manifest` (or the organization equivalent) while Priya is signed in.
2. The manifest carries `name`, `url`, `description`, `logo_url`, `hook_attributes` (`url`, `active`), `redirect_url`, `callback_urls`, `public`, `default_permissions` and `default_events`.
3. Gitea shows a confirmation page with the app as it will be created. Priya clicks **Create app**.
4. Gitea creates the app, generates its first key, and redirects to `redirect_url?code=<code>`. Priya's website exchanges the code (single use, valid 10 minutes) at `POST /api/v1/app-manifests/{code}/conversions` for the App ID, client credentials, webhook secret and private key.

**Logo.** When `logo_url` is set, Gitea downloads the image while preparing the confirmation page, resizes it to 256×256 and stores it in avatar storage, so the app directory never hot-links a third-party host and works on air-gapped instances. Logo links are often CDN or artifact-server links that redirect, so up to five redirects are followed. Tessaract's internal tools team keeps logos on its internal artifact server, and those links must work the same way. The same download runs when an app owner later changes the logo URL in app settings.

**Problems in a manifest.** If a field can't be used, the confirmation page shows the problem next to the field together with what Gitea received, so developers can fix their manifest without a support ticket. For the logo this is the HTTP status, the content type and the first 2 KB of the response.

### 7.3 Install an app

1. Marcus opens the app's page from the **App directory** (public apps) or from a link the developer sends, and clicks **Install**.
2. He picks the account (any organization he owns, or his user account).
3. The install screen lists the app's permissions and events in plain language ("Read and write releases", "Receive push events") and asks for the repository selection.
4. **Install** creates the installation and redirects to the app's callback URL with `installation_id`.

Repository admins see an **Apps** tab in repository settings listing installations that cover the repository. They can **request** an app; owners get a notification and install it.

### 7.4 The app authenticates

1. ReleaseDesk signs an App JWT with its private key: header `alg: RS256` and `kid` set to the key's fingerprint (shown in app settings next to each key); claims `iss` (the App ID), `iat` and `exp` (at most 10 minutes after `iat`).
2. With the JWT it calls `GET /api/v1/app/installations` to list its installations, and `POST /api/v1/app/installations/{installation_id}/access_tokens` to get an installation token.
3. It uses the installation token like any other token, until it expires, and then requests a new one.

### 7.5 Acting for a user

1. Lena opens ReleaseDesk and clicks **Sign in with Gitea**. On first use she approves "ReleaseDesk wants to act on your behalf".
2. ReleaseDesk receives a user-to-server token for Lena and lists the `halvard` repositories she can see.
3. Lena picks `halvard/billing-api` and clicks **Cut release**. ReleaseDesk creates the tag and the release through the API with Lena's token. The release shows **Lena** as author with a **via ReleaseDesk** badge.

### 7.6 Changing an app

App owners can change permissions, events, webhook settings and visibility at any time in app settings, as their integration grows. When permissions or events change, the owners of every installation receive a notification (in-app and email) listing what changed, and the installation page marks the changed lines as **Updated**.

### 7.7 Suspend and uninstall

- **Suspend** (installation page, owners): the app stops receiving events for the account and its tokens stop working for the account. **Unsuspend** restores it.
- **Uninstall** removes the installation.
- Site admins can suspend an app instance-wide from **Site administration → Apps**.

## 8. Functional requirements

### Registration and keys

- **FR-1.** Any user can register apps under their account; organization owners can register apps under the organization. Limit: 100 apps per owner.
- **FR-2.** Generating an app key returns the private key once, in PEM, and stores the public key and its SHA-256 fingerprint. At most two active keys per app; deleting a key takes effect immediately.
- **FR-3.** App slugs are unique on the instance; the bot account name is `<slug>[bot]`.

### App JWT and installation tokens

- **FR-4.** `/api/v1/app/...` endpoints accept only an App JWT. The JWT's `iss` claim identifies the app the request is made for; `GET /app/installations` returns that app's installations and the token endpoint issues tokens for them.
- **FR-5.** An installation token's permissions are computed when it is issued, from the app's permissions and the installation's repository selection. Changes an app owner makes therefore apply from the next token, and an app that drops a permission never carries it for more than an hour.
- **FR-6.** The token request body may narrow the token: `repositories` (names within the selection) and `permissions` (at most the computed ones).
- **FR-7.** Installation tokens expire one hour after issue. Tokens already issued stay valid until they expire, so a job running at the moment an installation is suspended finishes cleanly.
- **FR-8.** Installation tokens work on every surface a personal token works on: REST API, Git over HTTP, LFS and the package registry, limited to the repositories and permissions of FR-5/FR-6.

### Acting for a user

- **FR-9.** User-to-server tokens are issued through the existing OAuth2 authorization-code flow, using the app's client credentials and callback URL.
- **FR-10.** A user-to-server token reaches the repositories that are both in an installation of the app and readable by the user. On those repositories it carries the installation's permissions, so what an app can do in an organization is defined in one place, the installation, which owners review.
- **FR-11.** Content created with a user-to-server token (commits through the API, issues, comments, releases, reviews) shows the user as author with a "via <app>" badge.

### Events

- **FR-12.** An app subscribes to events once for all its installations: push, create/delete, pull request, pull request review, issues, issue comment, release, commit status, check run, repository, member.
- **FR-13.** Payloads have the same shape as repository webhook payloads, plus an `installation` object (`id`, `account`). Deliveries are signed with the app's webhook secret (`X-Gitea-Signature`, HMAC-SHA256) and appear in a **Recent deliveries** list in app settings, with redelivery.
- **FR-14.** Installation lifecycle events (`installation.created`, `installation.deleted`, `installation.suspended`, `installation_repositories.added/removed`) are always delivered.

### Branch protection and checks

- **FR-15.** Bot accounts of apps installed on the repository's owner can be added to branch-protection push, merge and bypass allowlists like any user, so release and merge bots can do their job.
- **FR-16.** Apps with *commit statuses and checks: write* can post statuses and check runs; those can be required status checks.

## 9. System design

### 9.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `models/apps` | New | Apps, keys, installations, selected repositories, tokens, user authorizations. |
| `services/apps` | New | Registration, manifest conversion, installation lifecycle, token issue. |
| `services/auth` method `AppJWT` | New | Only on the `/api/v1/app/...` route group. |
| `services/auth` method `AppToken` | New | Added to the API, Git-HTTP, LFS and packages auth groups, next to `OAuth2` and `DeployToken`. Resolves an installation token to the bot user with the token's repository list and permissions attached (like `DeployToken` attaches its key). |
| OAuth2 provider | Reused | User-to-server tokens are OAuth2 grants with an `app_id`, so the existing token endpoint, refresh and revocation work unchanged. |
| Webhook delivery | Reused | App deliveries are hook tasks with `app_id` set, delivered by the existing queue with the existing `[webhook]` client and retry policy. |
| Avatar storage | Reused | App logos are stored like repository avatars. |
| Audit | Reused | New `app.*` and `app_installation.*` actions in `services/audit`. |

### 9.2 App JWT verification

`AppJWT` parses the token header and reads `kid`. Fingerprints are unique on the instance, so the key is one indexed read on `app_key.fingerprint`, however many keys an app has, and an app in the middle of a rotation can sign with either key. The signature is checked with that public key, then `exp` and `iat` (60 seconds of clock skew allowed). The app is then loaded from `iss`, and the request runs for that app.

### 9.3 Permission checks for installation tokens

The `AppToken` method attaches the token's repository list and permission map to the request. API handlers already call `GetUserRepoPermission`; for an app bot it returns the token's permission for that repository's units (or no access if the repository is not in the token's list), exactly like the deploy-key pseudo-user path in `access_model`. Token scope categories map 1:1 to app permission categories.

For a user-to-server token, `GetUserRepoPermission` receives the user and the app: the repository must be readable by the user and covered by an installation of the app, and the unit permissions are the installation's (FR-10).

### 9.4 Event delivery

The apps notifier implements `services/notify`. When an event fires, it loads the active installations on the repository's owner whose app subscribes to the event — one indexed query on `(account_id, event)` through the `app_installation_event` view — and enqueues one hook task per installation. Delivery is identical to repository webhooks after that, so redelivery, history and retries need no new code.

### 9.5 Manifest conversion

Manifest conversion runs in the web request that renders the confirmation page: parse, validate fields, download the logo (Section 7.2), render. On **Create app** the stored logo is attached to the new app. Logo downloads time out after 10 seconds and accept up to 1 MB.

## 10. Data model

| Table | Columns |
|---|---|
| `app` | `id`, `owner_id`, `slug` (unique), `name`, `description`, `homepage_url`, `logo` (storage path), `webhook_url`, `webhook_secret` (encrypted), `webhook_active`, `callback_urls` (JSON), `public`, `permissions` (JSON map category→mode), `events` (JSON list), `bot_user_id`, `oauth2_application_id`, `created_unix`, `updated_unix` |
| `app_key` | `id`, `app_id` (index), `fingerprint` (unique), `public_key` (PEM), `created_unix`, `last_used_unix` |
| `app_installation` | `id`, `app_id` (index), `account_id` (index), `repository_selection` (`all` / `selected`), `installed_by`, `suspended_unix`, `suspended_by`, `created_unix` |
| `app_installation_repo` | `installation_id`, `repo_id` (unique pair) |
| `app_installation_token` | `id`, `installation_id`, `token_hash` (unique), `token_last_eight`, `repo_ids` (JSON), `permissions` (JSON), `expires_unix` |
| `app_manifest_code` | `code_hash`, `app_id`, `expires_unix`, `used` |
| `app_user_authorization` | `app_id`, `user_id`, `oauth2_grant_id`, `created_unix` |

`app_installation_event` is a view joining `app_installation` and `app.events` for the notifier.

## 11. API

| Method & path | Auth | Purpose |
|---|---|---|
| `GET /api/v1/app` | App JWT | The authenticated app |
| `GET /api/v1/app/installations` | App JWT | Installations of the app |
| `GET /api/v1/app/installations/{id}` | App JWT | One installation |
| `POST /api/v1/app/installations/{id}/access_tokens` | App JWT | Issue installation token (FR-5, FR-6) |
| `POST /api/v1/app-manifests/{code}/conversions` | none (code) | Manifest conversion result |
| `GET /api/v1/installation/repositories` | Installation token | Repositories the token can access |
| `DELETE /api/v1/installation/token` | Installation token | Revoke the current token |
| `GET/POST/PATCH/DELETE /api/v1/user/apps`, `/orgs/{org}/apps` | User | Manage owned apps |
| `GET/PUT/DELETE /api/v1/orgs/{org}/installations[/{id}]`, `.../repositories/{repo_id}`, `.../suspended` | Org owner | Manage installations |

Swagger is updated with the new endpoints.

## 12. Permissions and sharing

| Action | Who |
|---|---|
| Register an app under a user account | That user (any user, when `[apps] ALLOW_USER_APPS = true`, the default) |
| Register an app under an organization | Organization owners |
| Edit an app, manage keys, view deliveries | App owner (the user, or owners of the owning organization) |
| Install a public app on an organization | Owners of that organization |
| Install a private app | Only on the app owner's own account |
| Change repository selection, suspend, uninstall | Owners of the installation's account |
| Request an app for a repository | Repository admins |
| Suspend an app instance-wide | Site admins |
| Add an app's bot to branch-protection allowlists | Repository admins (FR-15) |

## 13. Rollout and configuration

New `[apps]` section, instance configuration only:

| Setting | Default | Meaning |
|---|---|---|
| `ENABLED` | `true` | Turns Gitea Apps on |
| `ALLOW_USER_APPS` | `true` | Whether ordinary users can register apps |
| `INSTALLATION_TOKEN_LIFETIME` | `1h` | Maximum `1h` |
| `USER_TOKEN_LIFETIME` | `8h` | |
| `MAX_APPS_PER_OWNER` | `100` | |
| `LOGO_MAX_SIZE` | `1MB` | |

Milestones: data model and registration (M1, 18 December 2026), installation and tokens (M2, 15 January 2027), events and manifests (M3, 29 January 2027), user-to-server and admin UI (M4, 5 February 2027). Beta behind `ENABLED` for design partners from M2.

## 14. Metrics and logging

- Audit actions: `app.create`, `app.update` (with changed fields), `app.delete`, `app.key.create/delete`, `app_installation.create/delete/suspend/unsuspend`, `app_installation.repositories.update`, `app_installation.token.create` (installation, repository count, permissions).
- Metrics: apps registered, active installations, tokens issued per hour, delivery success rate, machine users deactivated after a matching app was installed (target: 30% of design-partner machine users by June 2027).

## 15. Open questions

1. Should the App directory show install counts publicly, or only to site admins?
2. Do we want an "Apps" filter in the user list for site admins, or a separate admin page only?
3. Should check runs ship in 1.29 or follow in 1.30 with annotations?
4. Naming: "bot account" or "app account" in the UI?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Halvard Logistics | Logistics, 2,300 engineers, self-hosted | Retire machine users; release portal acting as the engineer | Ingrid Solberg, head of platform |
| Corvina Health | Healthcare, regulated, self-hosted | Install vendor bots on selected repositories only | Dr. Felix Amari, security architect |
| Tessaract Games | Games studio, 400 engineers | One-click internal bots from manifests | Yuna Park, developer productivity lead |
| Ondine Energy | Utilities, 900 engineers | One button to stop a misbehaving bot | Callum Reyes, SRE manager |
</prd>
