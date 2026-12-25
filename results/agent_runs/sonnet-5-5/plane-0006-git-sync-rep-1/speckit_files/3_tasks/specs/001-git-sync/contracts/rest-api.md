# Contract: Session-authenticated app API

Base: `/api/workspaces/<slug>/git-sync/…` (Django `plane/app/urls/git_sync.py`). JSON in/out. All endpoints return 404
when the workspace flag is off. Credentials, private keys, tokens and webhook secrets are **never** present in any response
except `webhook_secret` in the single create/regenerate response.

| Method & path | Role | Purpose | FR |
|---|---|---|---|
| `GET connections/` | workspace member | List connections (own personal + workspace + others' personal, flagged `usable`) | 007, 010 |
| `POST connections/` | workspace admin (personal: any member for own) | Create GHES/GitLab/github.com-installation connection | 001, 002, 006, 009 |
| `GET/PATCH/DELETE connections/<id>/` | workspace admin / owner | View, edit, remove | 009, 006 |
| `POST connections/test/` | workspace admin / owner | Test unsaved params; returns checks | 004 |
| `POST connections/<id>/test/` | workspace admin / owner | Test saved connection | 004 |
| `POST connections/<id>/regenerate-webhook-secret/` | workspace admin / owner | New secret shown once | 005 |
| `POST connections/<id>/share/` `{shared:boolean}` | owner | Share personal | 010 |
| `GET connections/<id>/repositories/?search=&cursor=` | project admin+ (usable) | Repository browser, cap 5,000 + `truncated` | 011, 040 |
| `GET projects/<pid>/git-sync/links/` | project member | List links | 011 |
| `POST projects/<pid>/git-sync/links/` | project admin | Create link | 011, 012 |
| `PATCH/DELETE projects/<pid>/git-sync/links/<id>/` | project admin | Edit mappings/hide_drafts; unlink | 013, 024 |
| `GET issues/<issue_id>/development/` (under `workspaces/<slug>/projects/<pid>/`) | anyone who can see the item | Panel data: branches, PRs, last 20 commits | 021 |
| `POST …/issues/<issue_id>/development/branch/` `{link_id}` | member who can edit | Create branch | 035 |
| `POST …/issues/<issue_id>/development/pull-request/` `{link_id, branch}` | member who can edit | Open draft PR | 035 |
| `GET log/?direction=&connection=&cursor=` | workspace admin (all) / project admin (own links) | Sync log | 037, 038 |
| `POST log/deliveries/<id>/replay/` | as above | Replay | 018 |
| `GET/PATCH settings/` | admin (GET: member) | `enabled`, `summary_comment_enabled`, `default_mappings` | 034, 024, 043 |
| `POST migrate-legacy/` | workspace admin | Idempotent legacy migration (also called on first settings visit) | 044 |

Personal connections for the profile page are the same `connections/` resource with `kind=personal` and
`GET connections/?mine=1`; OAuth start/callback: `GET /auth/git-sync/<provider>/authorize/` and `/callback/` (instance-level
OAuth app config, FR-043).

## Shapes

```jsonc
// Connection (response)
{ "id": "uuid", "provider": "gitlab", "kind": "workspace", "base_url": "https://git.example.com",
  "account_name": "acme", "connected_by": {"id": "uuid", "display_name": "Ana"}, "status": "active",
  "status_detail": "", "shared_with_workspace": false, "insecure_transport": false,
  "webhook_url": "https://plane.example/api/git-sync/webhooks/<id>/",
  "webhook_registration_status": "manual_required", "usable": true, "last_synced_at": null }
// POST create request (secrets accepted, never echoed)
{ "provider": "gitlab", "base_url": "...", "token": "...", "ca_bundle": "-----BEGIN CERTIFICATE-----…" }
// POST create response = Connection + { "webhook_secret": "<shown once>" }
// Test connection response
{ "ok": false, "checks": [ { "name": "version", "status": 302, "elapsed_ms": 41,
   "body_excerpt": "<first 2048 bytes>", "message": "Redirected to SSO page" },
   { "name": "group", "status": 401, "elapsed_ms": 37, "body_excerpt": "…" } ] }
// Link
{ "id": "uuid", "project": "uuid", "repository": {"id":"uuid","full_name":"acme/web","default_branch":"main",
  "visibility":"private","html_url":"…"}, "connection": "uuid",
  "mappings": {"branch_created": null, "pr_opened": "<state-id>", "pr_ready": null, "pr_merged": "<state-id>", "pr_closed": null},
  "hide_drafts": false }
// Development
{ "branches": [{"name","url","repository"}],
  "pull_requests": [{"number","title","author","state","is_draft","ci_status","url","repository"}],
  "commits": [{"sha","message","author","url"}] }          // commits: newest 20
```

## Errors
`400` validation (incl. destination blocked: `{"error":"destination_blocked","detail":"…"}`), `401/403` per DRF, `404`
hidden/disabled/not found (indistinguishable for guest-hidden items), `409` duplicate link or existing branch,
`502` provider failure with `{"error":"provider_error","provider_status":…,"detail":"<human message>"}`, `429` rate limited.
Error bodies and logs never include credentials (SC-005).
