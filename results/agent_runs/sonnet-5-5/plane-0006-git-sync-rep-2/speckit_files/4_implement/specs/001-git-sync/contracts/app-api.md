# Contract: Authenticated App Endpoints

Base: `/api/workspaces/<slug>/git-sync/` (session auth, same as other app endpoints). All return 404 when the workspace flag is off. Credentials, tokens, private keys and webhook secrets are **never** present in any response, except `webhook_secret` once in the create/regenerate response.

Permission codes: **WM** workspace member, **WA** workspace admin, **PA** project admin (workspace admins who are project members count), **IV** can view the item (guest rules apply), **IE** can edit the item, **OWN** connection owner.

## Connections

| Method & path | Perm | Notes |
|---|---|---|
| `GET connections/` | WM | Fields: id, provider, kind, scope, account_login, base_url, connected_by (display name), status, status_message, shared_with_workspace. Personal connections of others appear only if shared (as linkable) — owner/status listed, no credentials. |
| `POST connections/` | WA (workspace scope) | Body: provider, kind, base_url, token / app_id + private_key + webhook_secret, optional ca_bundle, `acknowledge_insecure_http`. Response adds `webhook_url` and one-time `webhook_secret`. 400 if http without acknowledgement; 400 on SSRF-refused destination. |
| `PATCH connections/<id>/` | WA / OWN | Replace credentials, address, CA bundle, sharing flag (OWN only). |
| `DELETE connections/<id>/` | WA / OWN | Response lists affected projects; links become `disconnected`. |
| `POST connections/<id>/test/` | WA / OWN | Runs fixed checks only (version, group/installation). Response: `checks[]` of `{name, status_code, elapsed_ms, body_excerpt(≤2KB, masked), ok, hint}`. `hint` distinguishes wrong token, login interstitial, proxy error page, wrong path. |
| `POST connections/<id>/webhook-secret/regenerate/` | WA / OWN | Returns new secret once. |
| `GET connections/<id>/repositories/?q=&page=` | PA | Browser; follows provider pagination to max 5,000 results; `truncated: true` when capped. |

## Personal connections (Profile → Connections)

`GET /api/users/me/git-sync/connections/`, `POST …/<provider>/authorize/` (returns provider URL; state bound to session), `GET …/<provider>/callback/`, `DELETE …/<id>/`, `PATCH …/<id>/` (`shared_with_workspace`). Perm: authenticated owner.

## Links

| Method & path | Perm | Notes |
|---|---|---|
| `GET projects/<pid>/links/` | project member | |
| `POST projects/<pid>/links/` | PA | Body: connection, repository external_id, mappings (5 optional state ids of that project), hide_drafts, show_details_on_public. Validates creator may use the connection (FR-007/015) and the connection can access the repo. Defaults from workspace settings. |
| `PATCH/DELETE projects/<pid>/links/<id>/` | PA | Delete keeps history. |

## Development data & actions

| Method & path | Perm | Notes |
|---|---|---|
| `GET projects/<pid>/work-items/<iid>/development/` | IV | `{branches[], pull_requests[] (title, author, state, ci_status, is_draft, url), commits[≤20]}`; drafts omitted for links with hide_drafts. |
| `POST projects/<pid>/work-items/<iid>/development/branch/` | IE | Body `{link_id}`. 409 `branch_exists`. Response includes `performed_by` account. |
| `POST projects/<pid>/work-items/<iid>/development/draft-pr/` | IE | Body `{link_id}`. |

## Settings, log, legacy

| Method & path | Perm | Notes |
|---|---|---|
| `GET/PATCH settings/` | GET WM, PATCH WA | `enabled`, `summary_comment_enabled`, default mappings. |
| `GET sync-log/?direction=&result=&link=&page=` | WA all; PA own links | Cursor-paginated; masked. |
| `POST sync-log/<id>/replay/` | WA / PA(own) | Inbound only; 202. |
| `POST legacy/migrate/` | WA | Idempotent; returns counts and connections needing re-authorization. |
| `GET legacy/status/` | WM | Banner state for legacy page. |

Errors use DRF's standard `{"error": "..."}` shape already used in `plane.app.views`.
