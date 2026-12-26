# Contract: Web-app API (session-authenticated)

Base path: `/api/` (Django `plane.app.urls`). Authentication: existing session cookie + CSRF, as for every other app endpoint. All bodies are JSON.

## Conventions for every endpoint in this file

- **Feature switch** — when Git Sync is off for the workspace, every endpoint answers `404 {"error": "Git Sync is not enabled for this workspace."}` (FR-052).
- **Scope** — every object id in a path or body is resolved inside the URL's workspace (and project, where present). An id from another workspace or project answers `404`, never `403`, so existence is not disclosed.
- **Permission failure** — `403 {"error": "You don't have the required permissions."}` (existing wording).
- **Secrets** — no response in this file ever contains a token, private key, OAuth authorization, CA bundle or stored webhook secret. The only exception is `webhook_secret` in the *create* and *regenerate-secret* responses (FR-006).
- **Errors** — `{"error": "<human message>", "code": "<stable_code>"}`. Messages are fixed strings; provider response bodies are never echoed outside the masked test result.
- **Roles** — "workspace admin" = active `WorkspaceMember` role 20; "workspace member" = role ≥ 15; "project admin" = active `ProjectMember` role 20 (a workspace admin must also be a project member); "can edit" = active `ProjectMember` role ≥ 15.

Stable error codes used below: `destination_not_allowed`, `destination_needs_approval`, `insecure_http_not_acknowledged`, `insecure_http_not_available`, `credentials_required`, `invalid_ca_bundle`, `redirect_to_other_host`, `provider_unreachable`, `provider_auth_failed`, `provider_refused`, `rate_limited`, `connection_not_usable`, `repository_not_accessible`, `insufficient_repository_rights`, `already_linked`, `state_not_in_project`, `public_disclosure_not_acknowledged`, `delegated_use_not_acknowledged`, `account_already_connected`, `authorization_state_invalid`, `branch_exists`, `no_branch_for_item`.

---

## 1. Workspace connections

### Connection object (read shape)

```json
{
  "id": "uuid",
  "kind": "workspace",
  "provider": "gitlab_self_managed",
  "base_url": "https://git.example.com",
  "account_login": "platform",
  "account_type": "group",
  "owner": null,
  "connected_by": { "id": "uuid", "display_name": "Ada" },
  "status": "active",
  "status_reason": "",
  "webhook_url": "https://plane.example.com/api/git-sync/webhooks/c/…/",
  "webhook_registered": true,
  "has_ca_bundle": false,
  "allow_insecure_http": false,
  "last_synced_at": "2027-01-10T10:00:00Z",
  "created_at": "…"
}
```

`webhook_url` is included only for workspace admins (workspace connections) or the owner (personal connections).

| Method & path | Who | Purpose |
|---------------|-----|---------|
| `GET workspaces/<slug>/git-sync/` | workspace member | Bootstrap: `{ "enabled", "summary_comment_enabled", "default_automation", "providers": [{provider, available}], "legacy": {"pending": bool}, "can_manage": bool }` |
| `PATCH workspaces/<slug>/git-sync/` | workspace admin | Update `summary_comment_enabled`, `default_automation` |
| `GET workspaces/<slug>/git-sync/connections/` | workspace member (guests refused) | List workspace connections and, for personal connections of others, only `id, kind, provider, account_login, owner, status` (FR-009, FR-013) |
| `POST workspaces/<slug>/git-sync/connections/` | workspace admin | Create (token-based providers and GHES) |
| `GET workspaces/<slug>/git-sync/connections/<id>/` | workspace member | Retrieve |
| `PATCH workspaces/<slug>/git-sync/connections/<id>/` | workspace admin | Edit |
| `DELETE workspaces/<slug>/git-sync/connections/<id>/` | workspace admin | Remove; wipes credentials and secret, removes provider webhook where possible, marks links `needs_connection` (FR-010). `204` |
| `POST workspaces/<slug>/git-sync/connections/test/` | workspace admin | Test unsaved settings |
| `POST workspaces/<slug>/git-sync/connections/<id>/test/` | workspace admin | Test with stored credentials |
| `POST workspaces/<slug>/git-sync/connections/<id>/regenerate-secret/` | workspace admin | New webhook secret, returned once; re-registers the provider webhook where Plane registered it |
| `POST workspaces/<slug>/git-sync/connections/github/install/` | workspace admin | Start github.com app installation → `{ "redirect_url" }` |
| `GET git-sync/connections/github/callback/` | signed-in initiator | Complete installation (see §2 for state rules); redirects to the settings page |

### Create — `POST …/connections/`

```json
{
  "provider": "gitlab_self_managed",
  "base_url": "https://git.example.com",
  "credentials": { "token": "…" },
  "ca_bundle": "-----BEGIN CERTIFICATE-----…",
  "acknowledge_insecure_http": false
}
```

GHES credentials: `{ "app_id", "private_key", "webhook_secret", "installation_id" }` (the installation is verified as in research R-6).

- `201` → connection object + `"webhook_secret": "…"` (shown once; for GHES the entered secret is not echoed).
- `400 destination_needs_approval` — the base URL resolves to an internal address on self-managed Plane; message names the reason and says an instance administrator can approve the host or network in the instance admin UI. No request was made (FR-003).
- `400 destination_not_allowed` — same on Plane Cloud, or the address is the Plane deployment itself.
- `400 insecure_http_not_acknowledged` / `insecure_http_not_available` (Cloud) (FR-002).
- `400 invalid_ca_bundle`, `400 provider_auth_failed`, `400 provider_unreachable`, `409 account_already_connected`.
- A connection is saved only if its test passes.

### Edit — `PATCH …/connections/<id>/`

Editable: `base_url`, `credentials`, `ca_bundle` (empty string clears), `acknowledge_insecure_http`, `status` (`disabled` ↔ re-enable).
Changing `base_url` or the provider account without `credentials` in the same request → `400 credentials_required`; stored credentials are never sent to the new address (FR-007).

### Test — `POST …/connections/test/` and `…/<id>/test/`

Request for the unsaved form is the create body. Throttled per user (10/min).

```json
{
  "ok": true,
  "checks": [
    {
      "name": "version",
      "method": "GET",
      "url": "https://git.example.com/api/v4/version",
      "status": 200,
      "elapsed_ms": 84,
      "response_excerpt": "{\"version\":\"17.6.1\"…"
    },
    { "name": "account", "method": "GET", "url": "…/api/v4/groups/…", "status": 200, "elapsed_ms": 120, "response_excerpt": "…" }
  ]
}
```

`response_excerpt` is at most 2 KB and is masked (FR-005, FR-047). When the destination policy refuses, the response is the `400` above and `checks` is absent — no call was made.

---

## 2. Personal connections

| Method & path | Who | Purpose |
|---------------|-----|---------|
| `GET workspaces/<slug>/git-sync/personal-connections/` | workspace member | The caller's own personal connections (full read shape) |
| `POST workspaces/<slug>/git-sync/personal-connections/authorize/` | workspace member | Body `{ "provider": "github" \| "gitlab" }` → `{ "redirect_url" }` |
| `GET git-sync/personal-connections/callback/?code=&state=` | the signed-in user who started it | Completes; redirects to Profile → Connections with `?result=connected\|failed` |
| `POST workspaces/<slug>/git-sync/personal-connections/<id>/test/` | owner | As §1 test |
| `DELETE workspaces/<slug>/git-sync/personal-connections/<id>/` | owner | Destroys the authorization; links through it become `needs_connection`. `204` |

**Callback rules (FR-012)** — completion succeeds only if all hold: the request has an authenticated session; `state` matches the value stored in that session; the server-side record for `state` exists, has not been used, is under 10 minutes old and belongs to the same user; the provider account is not already attached to another user in the workspace. Otherwise the user is redirected with `result=failed` (code `authorization_state_invalid` or `account_already_connected`) and nothing is stored. Each `state` is consumed on first use, successful or not.

Any request by another user to `…/personal-connections/<id>/…` answers `404`.

---

## 3. Repository browser and links

| Method & path | Who | Purpose |
|---------------|-----|---------|
| `GET workspaces/<slug>/git-sync/connections/<id>/repositories/?search=&cursor=` | workspace connection: admin of ≥ 1 project in the workspace (FR-016); personal connection: owner only (FR-013) | Search the connection's repositories. Listing stops at 5,000 |
| `GET workspaces/<slug>/projects/<project_id>/git-sync/links/` | project member (role ≥ 15) | List the project's links |
| `POST workspaces/<slug>/projects/<project_id>/git-sync/links/` | project admin | Create |
| `GET/PATCH/DELETE workspaces/<slug>/projects/<project_id>/git-sync/links/<id>/` | read: project member; write: project admin | Retrieve / update automation and comment setting / unlink (`204`) |

Repository browser item: `{ "provider_repository_id", "full_path", "default_branch", "visibility", "web_url", "can_link": bool }`.

### Create link

```json
{
  "connection_id": "uuid",
  "provider_repository_id": "12345",
  "automation": {
    "branch_created": null,
    "pr_opened": "state-uuid",
    "pr_ready": null,
    "pr_merged": "state-uuid",
    "pr_closed": null
  },
  "acknowledge_delegated_use": false
}
```

Server behaviour (FR-015, FR-017): the connection must be in this workspace and usable by the caller; the repository is fetched from the provider by id **through that connection** and its rights checked; all descriptive fields come from the provider's answer.

- `201` → link object: `{ id, project, connection: {id, kind, provider, account_login}, repository: {full_path, default_branch, visibility, web_url}, status, automation, summary_comment, created_by, created_at }`. For a public repository `summary_comment` is `"off"`.
- `404` — connection not in this workspace, or a personal connection the caller does not own.
- `400 repository_not_accessible` / `insufficient_repository_rights` / `connection_not_usable` / `state_not_in_project`.
- `400 delegated_use_not_acknowledged` — personal connection without `acknowledge_delegated_use: true`.
- `409 already_linked`.

### Update link — `PATCH`

`{ "automation": {…}, "summary_comment": "on" | "off", "acknowledge_public_disclosure": true }`

Setting `summary_comment: "on"` on a link whose repository is public (or is `paused_public`) without `acknowledge_public_disclosure: true` → `400 public_disclosure_not_acknowledged` (FR-041). The connection and repository of a link cannot be changed.

---

## 4. Development panel

`GET workspaces/<slug>/projects/<project_id>/issues/<issue_id>/git-sync/development/`

Who: anyone who can view the work item — the same checks as the issue's other sub-resources, including `issue_hidden_from_guest` (FR-030). A user who cannot view the item gets the same answer the issue-detail endpoint gives them.

```json
{
  "branches": [
    { "id": "uuid", "name": "web-123-fix-login-redirect", "repository": "acme/web", "web_url": "https://…", "author_login": "ada" }
  ],
  "pull_requests": [
    {
      "id": "uuid", "number": 42, "title": "Fix login redirect (WEB-123)", "repository": "acme/web",
      "author_login": "ada", "state": "open", "is_draft": true, "ci_status": "pending",
      "is_closing": true, "web_url": "https://…", "updated_at": "…"
    }
  ],
  "commits": [
    { "id": "uuid", "sha": "9fceb02", "message_title": "WEB-123 handle redirect", "repository": "acme/web", "author_login": "ada", "web_url": "https://…", "committed_at": "…" }
  ],
  "actions": {
    "can_create_branch": true,
    "can_open_draft_pr": true,
    "links": [ { "id": "uuid", "repository": "acme/web", "default_branch": "main" } ]
  }
}
```

- `commits`: the 20 most recent. No e-mail addresses anywhere (FR-029).
- `web_url` is `null` unless it is an `http(s)` URL on the repository's provider web host.
- All strings are plain text; clients must render them as text.
- `actions.links` lists only active links of the item's own project and is empty for users who cannot edit.

---

## 5. Actions

| Method & path | Body | Result |
|---------------|------|--------|
| `POST workspaces/<slug>/projects/<project_id>/issues/<issue_id>/git-sync/branches/` | `{ "link_id": "uuid" }` | `201 { "branch": {…as in §4} }` |
| `POST workspaces/<slug>/projects/<project_id>/issues/<issue_id>/git-sync/pull-requests/` | `{ "link_id": "uuid", "branch": "name"? }` | `201 { "pull_request": {…} }` |

Who: users who can edit the item (active project role ≥ 15); guests are refused (FR-043, FR-044). `link_id` must be an active link of the item's own project, else `404` (FR-045). `link_id` may be omitted when the project has exactly one active link. Errors: `409 branch_exists`, `400 no_branch_for_item`, `400 connection_not_usable`, `502 provider_refused`, `429 rate_limited`. On any error nothing is created in Plane. On success the item's activity records the triggering user.

---

## 6. Sync log

| Method & path | Who | Purpose |
|---------------|-----|---------|
| `GET workspaces/<slug>/git-sync/logs/?direction=&connection=&repository=&result=&cursor=` | workspace admin: all entries; project admin: entries for repositories linked to projects they administer; others: `403` | Paginated, newest first, last 30 days |
| `GET workspaces/<slug>/git-sync/logs/<id>/` | same | One entry |
| `POST workspaces/<slug>/git-sync/deliveries/<id>/replay/` | workspace admin only | `202`; reprocess under current links and permissions (FR-025) |

Entry shape:

```json
{
  "id": "uuid", "direction": "outbound", "created_at": "…",
  "connection": { "id": "uuid", "provider": "gitlab", "account_login": "platform" },
  "repository": "acme/web",
  "inbound": null,
  "outbound": {
    "method": "POST", "url": "https://gitlab.com/api/v4/projects/1/merge_requests/2/notes",
    "request_headers": { "PRIVATE-TOKEN": "***", "User-Agent": "Plane-Git-Sync" },
    "response_status": 201, "response_headers": { "RateLimit-Remaining": "1998" },
    "duration_ms": 143, "response_excerpt": "…"
  },
  "content_withheld": false
}
```

Inbound entries carry `{ "event_type", "delivery_id", "result", "error_code", "payload" }`.

For a project admin, when the entry's repository is also linked to a project they do not administer, `payload`, headers and `response_excerpt` are omitted and `content_withheld` is `true` (FR-048). Masked values are stored masked; there is no parameter that reveals them (FR-047).

---

## 7. Legacy migration

| Method & path | Who | Purpose |
|---------------|-----|---------|
| `POST workspaces/<slug>/git-sync/legacy-migration/` | workspace admin only | Idempotent. `200 { "status", "migrated_connections", "migrated_links", "needs_reauth" }`. Running it again returns the stored result and creates nothing (FR-055) |

Non-admins receive `403`; the web client calls it only for admins and only when the bootstrap response has `legacy.pending: true`.

---

## 8. Changes to existing responses

- Issue activity objects gain `source` (`"git_sync"` or `null`) and `source_data` (`{ "kind", "web_url", "title", "provider_login" }` or `null`) (FR-037). `web_url` follows the same host rule as §4.
- The workspace object the web app already loads gains `git_sync_enabled: bool`.
