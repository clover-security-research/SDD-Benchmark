# Contract: Authenticated workspace API (session auth)

Base: `/api/workspaces/{slug}/`. Roles: Guest → `404` on everything here. Non-owner/editor/admin mutations → `403`. Feature off → `404`.

| Method & path | Purpose | Who |
|---|---|---|
| `GET releases/` | List; filters `status, project, owner, target_date_from/to`; order parsed version desc, target date | Member/Admin |
| `POST releases/` | Create `{name, version, target_date}` → `draft`, caller is owner | Member/Admin |
| `GET/PATCH releases/{id}/` | Read / edit name, version, target_date, audiences | owner, editors, admin |
| `POST releases/{id}/archive/` | Archive (removes public content) | owner, admin |
| `GET/POST/DELETE releases/{id}/editors/` | Manage editors; Guests rejected `400` | owner (admin) |
| `POST releases/{id}/transfer-owner/` | `{user}` | owner, admin |
| `GET releases/{id}/items/` | Items with identifier, title, state, assignees, labels, note, `note_is_draft` | owner, editors, admin |
| `POST releases/{id}/items/` | Add by picker `{issue_ids[]}` (caller's projects only) | owner, editors, admin |
| `POST releases/{id}/items/paste/` | `{text}` → `{added, already_present, unknown[]}`; `400` if > 500 entries (nothing imported) | owner, editors, admin |
| `DELETE releases/{id}/items/{item}/` | Only before publish | owner, editors, admin |
| `PATCH releases/{id}/items/{item}/` | section, order, audiences | owner, editors, admin |
| `PATCH releases/{id}/items/{item}/note/` | `{release_note_html}` ≤ 2,000 chars; writes Issue, issue activity attributed to caller | owner, editors, admin |
| `GET/POST/PATCH/DELETE releases/{id}/sections/` | Section CRUD, intro, order, audiences | owner, editors, admin |
| `POST releases/{id}/submit/` | `draft→in_review` | owner, editors |
| `POST releases/{id}/approve/` | `in_review→approved`; `403` if caller is owner | approvers |
| `POST releases/{id}/send-back/` | `{comment}` required → `draft` | approvers |
| `POST releases/{id}/publish/` | Now. `409 {code}` if ineligible / already published (idempotent success if already `published`) | owner, editors |
| `POST releases/{id}/schedule/` | `{scheduled_at, timezone}`; returns resolved instant + local display; `400` if past | owner, editors |
| `POST releases/{id}/unschedule/` | → `approved` (`draft` for patch) | owner, editors |
| `GET releases/{id}/activity/` | Paginated feed | owner, editors, admin |
| `GET releases/{id}/publish-log/` | Image/email/webhook failures (no remote content) | owner, editors, admin |
| `GET releases/{id}/preflight/` | Unreviewed drafts (FR-017), empty release, eligibility | owner, editors |
| `GET changelog/preview/…` | Same shapes as public endpoints for unpublished releases, `Cache-Control: private, no-store` | Member/Admin |
| `GET/PATCH changelog/settings/` | enabled, branding, approval, section map, feedback project, image hosts, approvers | admin |
| `POST changelog/settings/regenerate-widget-key/` | New key; old invalid at once | admin |
| `POST changelog/settings/regenerate-secret/` | New signing secret, returned once | admin |
| `GET/POST/PATCH/DELETE changelog/audiences/` | Audience CRUD; duplicate key → `400` | admin |

Work-item field: `release_note_html` is added to existing issue detail/peek/update serializers (`/api/workspaces/{slug}/projects/{pid}/issues/{id}/`).

Error shape follows existing DRF `{"error": "..."}`; ineligible transitions return `409` with `{"error", "code"}` where `code ∈ {approval_required, empty_release, not_in_review, self_approval, past_schedule, already_published}`.
