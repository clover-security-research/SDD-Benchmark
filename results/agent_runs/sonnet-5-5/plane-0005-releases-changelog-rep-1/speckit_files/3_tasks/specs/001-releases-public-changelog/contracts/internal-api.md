# Contract: Authenticated API (`plane/app`, session auth)

Base: `/api/workspaces/<slug>/`. Guests → 403; feature off → 404. "Owner/Editor/Admin" per release role. Errors use existing DRF `{"error": "..."}`.

## Releases
| Method & path | Who | Notes |
|---|---|---|
| `GET releases/` | Member/Admin | filters `status, project, owner, target_date_from/to`; sort parsed version desc then target date; paginated (existing paginator) |
| `POST releases/` | Member/Admin | `{name, version, target_date}` → 201, caller = owner, `draft` |
| `GET/PATCH releases/<id>/` | Member/Admin read; Owner/Editor/Admin write | name/version editable anytime; A5 enforced → 400 |
| `POST releases/<id>/archive/` | Owner/Admin | |
| `POST releases/<id>/transfer-owner/` | Owner | `{user_id}` eligible Member/Admin |
| `GET/POST/DELETE releases/<id>/editors/` | Owner | |
| `GET releases/<id>/activity/` | Member/Admin | feed |
| `GET releases/<id>/publish-log/` | Owner/Editor/Admin | |

## Items
| `GET releases/<id>/items/` | fixed projection: identifier, title, state, assignees, labels, release_note, draft_note (+`is_draft`), section, order |
| `POST releases/<id>/items/` | `{issue_ids:[...]}` picker (projects the user belongs to) |
| `POST releases/<id>/items/paste/` | `{text}` ≤ 500 entries → `{added:[], duplicates:[], unresolved:[{entry, reason}]}`; 400 with nothing added at 501 |
| `DELETE releases/<id>/items/<issue_id>/` | until published |
| `PATCH releases/<id>/items/<issue_id>/` | `{section_id, sort_order, audiences}` |
| `PATCH releases/<id>/items/<issue_id>/note/` | `{release_note_html}` ≤ 2000 chars; updates only that field (+ activity) |

## Sections
`GET/POST releases/<id>/sections/`, `PATCH/DELETE .../sections/<sid>/` (`intro`, `name`, `sort_order`, `audiences`).

## Workflow
`POST releases/<id>/{submit,approve,send-back,schedule,unschedule,publish}/`
- `send-back` `{comment}` required; `schedule` `{publish_at (ISO), timezone (IANA)}`; invalid transition → 409 `{error, code}`; owner approving own → 403.

## Work item
`PATCH .../projects/<pid>/issues/<id>/` gains `release_note`; `release_note` returned on issue detail/peek serializers.

## Settings (Admin only for writes; Members read non-secret)
`GET/PATCH changelog-settings/` · `POST changelog-settings/regenerate-widget-key/` · `POST changelog-settings/regenerate-identity-secret/` · `GET/POST/DELETE changelog-audiences/` · `GET/PUT changelog-settings/approvers/`.
Secrets are returned only to Admins; identity secret returned only on regeneration/explicit reveal.

## Image upload for notes
Reuses existing asset upload endpoints with new entity type `RELEASE_NOTE_IMAGE`.

# CI subset (`plane/api`, API key)
`POST /api/v1/workspaces/<slug>/releases/` and `POST /api/v1/workspaces/<slug>/releases/<id>/items/` (`{identifiers:["WEB-12"]}`); same service layer and permission checks as above, as the key's owner.
