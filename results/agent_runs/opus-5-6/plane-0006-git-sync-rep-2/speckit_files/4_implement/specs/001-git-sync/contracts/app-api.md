# Contract: App API

Session-authenticated, JSON, prefix `/api/workspaces/<slug>/`. Views in `apps/api/plane/app/views/git/`, routes in `app/urls/git.py`.

## Rules for every endpoint

- **Roles** are checked with `allow_permission`. "WS" is a workspace role, "PR" a project role. As elsewhere in Plane, a workspace admin who belongs to a project counts as its admin.
- **Scope**: every ID in the path or body is looked up *within* the workspace and project in the path. A miss is `404`.
- **Feature off**: `403 {"error_code": "GIT_SYNC_DISABLED"}`.
- **Secrets**: accepted in requests, never returned. Responses carry `has_credentials` and `has_webhook_secret`.
- **Errors**: `{"error": "<message>", "error_code": "<CODE>"}`. Provider text appears only in `excerpt` fields, masked, and is shown as plain text.
- **Lists** use the existing cursor pagination.

## Connections

| Method and path | Role | Purpose |
|---|---|---|
| `GET git/connections/` | WS Admin, Member | List. Personal connections: own in full; others' only for admins, without repository data |
| `POST git/connections/` | WS Admin | Create |
| `GET git/connections/<id>/` | as list | |
| `PATCH git/connections/<id>/` | WS Admin | Edit; replace credentials |
| `DELETE git/connections/<id>/` | WS Admin; owner if personal | Remove (FR-013) |
| `POST git/connections/test/` | WS Admin | Test unsaved values |
| `POST git/connections/<id>/test/` | WS Admin; owner if personal | Test the saved connection, no overrides |
| `POST git/connections/<id>/rotate-webhook-secret/` | WS Admin | GitLab: returns the new secret once. GHES: body carries the new secret, nothing is returned |
| `GET git/connections/<id>/repositories/?search=&cursor=` | see below | Browse |
| `PUT git/connections/<id>/repository-access/` | WS Admin | `{repository_access, repositories: [external_id]}` |

Admins cannot edit, test, browse or share someone else's personal connection: `403`.

**Create**

```json
{
  "provider": "gitlab",
  "base_url": "https://git.halvorsen.local",
  "auth_type": "gitlab_group_token",
  "account_path": "platform",
  "access_token": "…",
  "ca_bundle": "-----BEGIN CERTIFICATE-----…",
  "accept_insecure_http": false,
  "repository_access": "selected",
  "repositories": ["1042"]
}
```

- GHES: `auth_type: "github_app"` with `app_id`, `private_key`, `webhook_secret`, `installation_external_id`.
- github.com: `{"provider": "github", "pending_authorization": "<id>", "installation_external_id": "…", "repository_access": …}`. The installation must be in the server-side list for that authorization, user and workspace, otherwise `403 INSTALLATION_NOT_ADMINISTERED`.
- `repository_access` is required.

`201` returns the connection, plus once only: `webhook: {url, secret, mode, instructions}`. For GHES, `secret` is omitted because the admin supplied it.

**Connection**

```json
{
  "id": "…", "provider": "gitlab", "kind": "workspace", "name": "Platform",
  "base_url": "https://git.halvorsen.local", "account_name": "platform",
  "connected_by": "<user id>", "status": "active", "status_reason": "",
  "repository_access": "selected", "has_credentials": true, "has_webhook_secret": true,
  "has_ca_bundle": true, "webhook_mode": "project", "last_delivery_at": null
}
```

**Changing the server**: `PATCH` with a different `base_url` and no new credentials → `400 CREDENTIALS_REQUIRED`; nothing is sent.

**Test result** — always `200`; the outcome is in the body:

```json
{
  "ok": false,
  "checks": [
    {"name": "version", "status_code": 200, "duration_ms": 41, "diagnosis": "success", "excerpt": "…"},
    {"name": "account", "status_code": 401, "duration_ms": 38, "diagnosis": "wrong_token", "excerpt": "…"}
  ]
}
```

`diagnosis`: `success`, `wrong_token`, `wrong_path`, `sign_in_redirect`, `proxy_error`, `certificate_error`, `unreachable`, `destination_not_permitted`, `unexpected_response`. With `destination_not_permitted` nothing was sent and `status_code` is `null`. Limit: 10 tests per minute per user.

**Browse** — who may call it:
- WS Admin, for workspace connections: everything reachable.
- Project admins use the link picker below instead.
- Owner only, for personal connections.

Returns `{results: [{external_id, full_name, visibility, default_branch}], truncated: false}`; `truncated` is true at 5,000.

## Authorization flows

| Method and path | Role | Purpose |
|---|---|---|
| `POST git/authorizations/` | see below | `{provider, purpose}` → `{authorize_url}` |
| `GET git/authorizations/<id>/` | the user who started it | Installations found (`workspace_install`) or repositories to share (`personal_share`) |
| `GET /api/git/oauth/<provider>/callback/` | session | Provider callback; redirects to a fixed settings page |

`purpose`: `workspace_install` (WS Admin), `personal_connect` and `personal_share` (WS Admin, Member).

The state is random, single-use, expires in 10 minutes and is tied to session, user, workspace, provider and purpose. The callback checks all of them and the user's **current** role. PKCE is used. The redirect target is built by the server; result codes such as `?git_status=connected` carry no secrets.

## Personal sharing

| Method and path | Role | Purpose |
|---|---|---|
| `GET git/connections/<id>/shared-repositories/` | owner | |
| `POST git/connections/<id>/shared-repositories/` | owner | `{external_id, consent: true}`. Without consent: `400 CONSENT_REQUIRED` |
| `DELETE git/connections/<id>/shared-repositories/<external_id>/` | owner | Immediate |

## Repository links

Prefix `projects/<project_id>/git/`.

| Method and path | Role | Purpose |
|---|---|---|
| `GET available-repositories/?search=` | PR Admin | Linkable repositories: `{connection_id, external_id, full_name, visibility, shared_by}` |
| `GET links/` | PR Admin, Member | |
| `POST links/` | PR Admin | Create one or more |
| `GET` / `PATCH` / `DELETE links/<link_id>/` | PR Admin (`GET` also Member) | |
| `POST links/<link_id>/confirm/` | PR Admin | Activate a migrated link |
| `GET` / `PATCH settings/` | PR Admin | `{show_unlinked_references}` |

**Create**: `{"links": [{"connection_id": "…", "external_id": "1042", "state_mappings": {"pr_opened": "<state id>", "pr_merged": "<state id>"}}]}`

Checks (FR-023): connection in this workspace and usable; repository allowed or shared; repository fetched from the provider now. All names and visibility come from that response; extra fields in the request are ignored. Each state must belong to the project.
Errors: `REPOSITORY_NOT_AVAILABLE`, `CONNECTION_NOT_USABLE`, `ALREADY_LINKED` (409), `INVALID_STATE`.

**Public details**: `{"allow_public_details": true, "confirm_audience": "public"}`. `confirm_audience` must equal the repository's current visibility, otherwise `409 CONFIRMATION_REQUIRED` with the visibility.

A link has `status`: `active`, `unconfirmed`, `needs_attention`, plus `status_reason`.

## Work item

Prefix `projects/<project_id>/issues/<issue_id>/`. Visibility is that of the item, including `issue_hidden_from_guest`.

| Method and path | Role | Purpose |
|---|---|---|
| `GET development/` | anyone who can view the item | Panel |
| `GET git/branch/?link_id=` | PR Admin, Member | Suggested name and whether confirmation is needed |
| `POST git/branch/` | PR Admin, Member | Create |
| `GET git/draft-pr/?link_id=&branch=` | PR Admin, Member | Suggested text |
| `POST git/draft-pr/` | PR Admin, Member | Open |

**Panel**

```json
{
  "branches": [{"name": "web-123-fix-login-redirect", "repository": "acme/web", "url": "…", "is_deleted": false}],
  "pull_requests": [{
    "number": 482, "label": "!482", "title": "Fix login redirect (WEB-123)", "repository": "acme/web",
    "state": "open", "is_draft": true, "ci_status": "success", "is_outside_contributor": false,
    "author": {"username": "ana", "member_id": "<user id or null>"}, "url": "…", "is_closing": false
  }],
  "commits": [{"sha": "1a2b3c4", "headline": "…", "author_name": "…", "url": "…", "committed_at": "…"}],
  "can_create": true
}
```

At most 20 commits, newest first. Drafts are left out if every link of that repository to this project hides them.

**Create branch**: `{"link_id": "…", "name": "…", "confirmed": true}`. For private repositories `name` and `confirmed` may be omitted. Otherwise a missing `confirmed` gives `409 CONFIRMATION_REQUIRED` with `{name, visibility}`. The name must be a valid Git ref and start with the item's identifier.

**Open draft PR**: `{"link_id", "branch", "title", "description", "confirmed"}`, same rule. The title must contain the identifier.

Errors: `BRANCH_EXISTS`, `NO_COMMITS`, `DRAFTS_NOT_SUPPORTED`, `PROVIDER_REJECTED` (with `excerpt`), `PROVIDER_UNREACHABLE`, `INVALID_BRANCH_NAME`, `INVALID_TITLE`, `PULL_REQUEST_EXISTS` (409).

## Workspace administration

| Method and path | Role | Purpose |
|---|---|---|
| `GET` / `PATCH git/settings/` | WS Admin | `{is_comment_enabled, default_state_mappings}`; `GET` triggers the legacy migration once |
| `GET git/accounts/?status=` | WS Admin | Provider accounts with suggestions |
| `POST git/accounts/bulk-map/` | WS Admin | `{mappings: [{account_id, member_id \| null}]}`; each member must be an active workspace member |
| `GET git/sync-log/?direction=inbound\|outbound&status=&connection=&repository=` | WS Admin | Payloads and excerpts are only in the detail |
| `GET git/sync-log/<id>/?direction=` | WS Admin | |
| `POST git/sync-log/<id>/replay/` | WS Admin | Inbound only → `202` |
| `GET projects/<project_id>/git/sync-log/` and `…/<id>/` | PR Admin | Own links' repositories, since linking; bodies with item details withheld |

## Instance administration (god-mode)

`/api/instances/`, `InstanceAdminPermission`.

- Existing `configurations/` gains the keys below. Those marked ⚿ are write-only: `GET` returns `{"key", "value": "", "is_set": true}`, and an empty `PATCH` value means unchanged.
  `GIT_SYNC_GITHUB_APP_ID`, `GIT_SYNC_GITHUB_APP_SLUG`, `GIT_SYNC_GITHUB_CLIENT_ID`, `GIT_SYNC_GITHUB_CLIENT_SECRET` ⚿, `GIT_SYNC_GITHUB_PRIVATE_KEY` ⚿, `GIT_SYNC_GITHUB_WEBHOOK_SECRET` ⚿, `GIT_SYNC_GITLAB_HOST`, `GIT_SYNC_GITLAB_CLIENT_ID`, `GIT_SYNC_GITLAB_CLIENT_SECRET` ⚿, `GIT_SYNC_ALLOWED_HOSTS`
- `GET` / `PATCH workspaces/<workspace_id>/git-sync/` → `{is_enabled: true | false | null}`
