# Contract: App API (session-authenticated)

Prefix `/api/workspaces/{slug}/git-sync/` (written `…/`) unless a full path is given. JSON in and out. Roles are checked with `allow_permission` or `ProjectAdminPermission`; *project admin* includes a workspace admin who is a member of the project, as elsewhere in Plane. When the feature is off for the workspace, all endpoints except `settings/` return 404.

No response ever contains a token, private key or webhook secret, except the `webhook_secret` returned once on create and regenerate.

## Settings and connections

| Method and path | Who | Purpose |
|---|---|---|
| GET `…/settings/` | Workspace member, not guest | `is_enabled`, `pr_comments_enabled`, available providers, migration status |
| PATCH `…/settings/` | Workspace admin | `pr_comments_enabled` only |
| GET `…/connections/` | Workspace member, not guest | Workspace and personal connections: provider, kind, account, base URL, owner, status |
| POST `…/connections/` | Workspace admin | Create a GHES or GitLab connection, or finish a github.com one |
| GET `…/connections/{id}/` | Workspace admin, or the owner | Detail with scope, webhook mode, affected links |
| PATCH `…/connections/{id}/` | Workspace admin (workspace kind); owner (personal) | Credentials, CA bundle, base URL, scope |
| DELETE `…/connections/{id}/` | Workspace admin, or the owner | 202; cleanup follows |
| POST `…/connections/test/` | Workspace admin | Test unsaved settings |
| POST `…/connections/{id}/test/` | Workspace admin (workspace kind); owner (personal) | Test stored credentials at the stored base URL; accepts no overrides |
| POST `…/connections/{id}/webhook-secret/` | Workspace admin; owner | Regenerate; returned once |
| GET, PUT `…/connections/{id}/grants/` | Workspace admin (workspace kind); owner (personal) | Selected or shared repositories |

**Create** (GitLab shown; GHES sends `app_id`, `private_key`, `webhook_secret`; github.com sends `pending_id` and `installation_id`):

```json
{
  "provider": "gitlab",
  "base_url": "https://gitlab.halvorsen.internal:8443",
  "token": "…",
  "group_path": "platform",
  "ca_bundle": "-----BEGIN CERTIFICATE-----…",
  "repository_scope": "selected"
}
```

`repository_scope` is required; there is no default. The 201 response adds `webhook_url`, `webhook_secret`, `webhook_mode`, `manual_instructions` and `warnings` (such as `INSECURE_HTTP`).

**Base URL change**: a PATCH with `base_url` but without new credentials returns 400 `CREDENTIALS_REQUIRED`.

**Test** (10 per minute per user):

```json
{
  "ok": false,
  "checks": [
    { "name": "version", "status": 200, "duration_ms": 84, "body": "{\"version\":\"17.8.1\"…", "error": null },
    { "name": "group", "status": 302, "duration_ms": 31, "body": "", "error": "REDIRECT_TO_OTHER_HOST" }
  ]
}
```

`body` is at most 2 KB, masked, and rendered as text. Checks are fixed per provider; the caller cannot choose a path.

**Grants**: GET lists the chosen repositories. `GET …/grants/?available=true&search=&cursor=` searches everything the connection reaches, for whoever manages it. PUT `{ "provider_repository_ids": ["…"] }` replaces the choice; details come from the provider.

**Settings** also return `legacy_migration`: null, or `status`, `verified_at` and `counts` (`expected`, `copied`).

## Private hosts

| Method and path | Who |
|---|---|
| POST `…/private-hosts/{id}/approve/` | Workspace admin who is also an instance admin |
| GET `/api/instances/git-sync/private-hosts/` | Instance admin |
| PATCH `/api/instances/git-sync/private-hosts/{id}/` (`status`, `networks`) | Instance admin |
| PATCH `/api/instances/git-sync/workspaces/{id}/` (`is_enabled`) | Instance admin |

Testing or saving an unapproved private host returns 403 `PRIVATE_HOST_NOT_APPROVED` with the request id and `can_approve`, and sends nothing to the host. A never-allowed address returns 400 `ADDRESS_NOT_ALLOWED` and creates no request. The approval endpoints do not exist on Plane Cloud (404).

## Authorization flows

| Method and path | Who |
|---|---|
| POST `…/authorize/` (`provider`, `flow`: `installation`, `personal`, `personal_repositories`) | Workspace admin for `installation`; otherwise member, not guest |
| GET `/api/git-sync/oauth/callback/` | The user and session that started the flow |
| GET `…/authorize/pending/{pending_id}/` | The same user; lists installations they administer |

`authorize/` also accepts `connection_id`, to authorize an existing connection again, and `public_only` for `personal_repositories` on GitHub. The pending answer holds `installations`, `connection_id` and `install_url`; create may send `connection_id` to attach to an existing connection.

`authorize/` returns `{ "url": "…" }`. The callback always redirects to a fixed Plane settings page with a result code; it accepts no redirect target.

## Repositories and links

Project prefix: `/api/workspaces/{slug}/projects/{project_id}/git-sync/` (written `P/`).

| Method and path | Who |
|---|---|
| GET `P/connections/{id}/repositories/?search=&cursor=` | Project admin; only repositories offered to them |
| GET, POST `P/links/` | Project admin |
| PATCH, DELETE `P/links/{id}/` | Project admin |
| GET, PATCH `P/settings/` (`show_draft_prs`) | Project admin |

Repository listing returns `results`, `next_cursor` and `is_incomplete` (over 5,000). For another member's personal connection, only shared repositories are listed.

**Create link**: `{ "connection_id": "…", "provider_repository_id": "…" }`. All repository details come from the provider. An unknown connection, another workspace's connection, a repository not offered and an unreachable repository all return the same 404 `REPOSITORY_NOT_AVAILABLE`. A duplicate returns 409 `ALREADY_LINKED`.

**Update link**: `state_mappings` (trigger to state id or null), `automation_enabled`, `comments_enabled`, `public_details_enabled`, `outside_contributor_automation`. The connection may be replaced under the create rules. Turning on `public_details_enabled` needs `"acknowledge_public_details": true`.

**Link response** includes `status` (`active`, `needs_connection`) and `broken_mappings`.

## Work items

Item prefix: `/api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/development/` (written `I/`).

| Method and path | Who |
|---|---|
| GET `I/` | Anyone who can view the item; a restricted guest gets the same 403 as for the item |
| POST `I/branches/` (`link_id`, `confirmed_text`) | Anyone who can edit the item |
| POST `I/pull-requests/` (`link_id`, `branch_id`, `confirmed_text`) | Anyone who can edit the item |

```json
{
  "branches": [{ "id": "…", "name": "web-123-fix-login-redirect", "url": "https://…", "repository": "brightloom/app" }],
  "pull_requests": [{
    "id": "…", "number": 482, "title": "Fix login redirect (WEB-123)", "state": "open", "is_draft": false,
    "ci_status": "success", "author": { "login": "ana-r", "is_outside_contributor": false },
    "ignored_reference_count": 0, "url": "https://…", "repository": "brightloom/app"
  }],
  "commits": [{ "id": "…", "sha": "9f2c…", "message": "…", "author_name": "…", "url": "https://…" }],
  "can_create": true,
  "links": [{ "id": "…", "repository": "brightloom/app" }]
}
```

Each entry of `links` also has `provider` and `is_private`, and each commit `committed_at` and `repository`.

`url` is null unless it is http(s) and on the connection's own host. `can_create` and `links` are empty for viewers who cannot edit. Commits are limited to the 20 most recent.

Action errors: 409 `CONFIRMATION_REQUIRED` with `text`; 409 `BRANCH_EXISTS` with the branch; 422 `DRAFTS_NOT_SUPPORTED`; 409 `NEEDS_CONNECTION`; 404 `LINK_NOT_FOUND` and `BRANCH_NOT_FOUND`; 400 `INVALID_BRANCH`; 409 `EMPTY_REPOSITORY`, `PULL_REQUEST_EXISTS` and `ITEM_NOT_AVAILABLE`. `link_id` must be a link of the item's project, and `branch_id` must reference the item in that repository.

## Account matches, log, migration

| Method and path | Who |
|---|---|
| GET `…/account-matches/` (confirmed and suggested) | Workspace admin |
| PUT `…/account-matches/` (list of `account_id`, `member_id` or null; at most 500) | Workspace admin; members must be active in the workspace |
| GET `…/deliveries/`, `…/deliveries/{id}/`, `…/api-calls/`, `…/api-calls/{id}/` | Workspace admin |
| GET `P/deliveries/`, `P/deliveries/{id}/`, `P/api-calls/`, `P/api-calls/{id}/` | Project admin |
| POST `…/deliveries/{id}/replay/` | Workspace admin |
| POST `…/legacy-migration/` | Workspace admin; safe to repeat |

- `account-matches/` is paginated and takes `search`. Log lists are paginated and take `status` (for calls: `succeeded`, `failed`).
- `legacy-migration/` returns `{ "legacy_migration": … }`, as in settings.
- Workspace views omit entries with `private_to` set to someone else.
- Project views contain only deliveries and calls for repositories linked to that project through the same connection, with that project's outcomes only. Bodies of `comment` calls are withheld, because they can describe items in other projects.
