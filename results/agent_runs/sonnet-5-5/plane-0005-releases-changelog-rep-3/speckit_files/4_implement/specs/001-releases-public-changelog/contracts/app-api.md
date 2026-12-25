# Contract: Authenticated workspace API (`/api/workspaces/<slug>/…`)

Session auth. Guests always 403. All endpoints 404 when `RELEASES_ENABLED` is off. Roles: **Member/Admin** (any), **Owner**, **Editor**, **Approver** (admin or listed), **Admin**.

| Method & path | Who | Purpose |
|---|---|---|
| `GET/POST /releases/` | Member+ | List (filters `status,project,owner,target_date`; sort version then target date) / create (name, version, target_date → draft, caller = owner) |
| `GET/PATCH /releases/<id>/` | Member+ / Owner,Editor | Read / edit name, version, target date, intro (always allowed) |
| `POST /releases/<id>/editors/`, `DELETE …/<user_id>/` | Owner | Manage editors; `POST /releases/<id>/transfer-ownership/` Owner/Admin |
| `GET /releases/<id>/items/` | Member+ | Rows: identifier, title, state, assignees, labels, note or `draft_note` (+`is_draft`) |
| `POST /releases/<id>/items/` | Owner,Editor | Add by `issue_ids[]` (picker, member projects only) |
| `POST /releases/<id>/items/paste/` | Owner,Editor | Body `{entries: string[], dry_run: bool}`; >500 → 400 `{code:"paste_limit", limit:500}`. 200 → `{added[], unknown[], duplicates[], already_present[], other_workspace[]}` |
| `DELETE /releases/<id>/items/<item_id>/` | Owner,Editor | Only while not published |
| `PATCH /releases/<id>/items/<item_id>/` | Owner,Editor | Move section, reorder, audiences |
| `PATCH /releases/<id>/items/<item_id>/note/` | Owner,Editor,Admin | Body `{release_note, base_updated_at}`; ≤2,000 chars (400), stale base → 409 with current; writes Issue + IssueActivity |
| `POST/PATCH/DELETE /releases/<id>/sections/…` | Owner,Editor | Section title, intro, order, audiences |
| `POST /releases/<id>/submit/` | Owner,Editor | draft→in_review |
| `POST /releases/<id>/approve/` | Approver (≠owner, ≠submitter) | → approved |
| `POST /releases/<id>/send-back/` | Approver | Body `{comment}` required → draft |
| `POST /releases/<id>/publish/` | Owner,Editor | Guards per workflow; 409 `{code:"approval_required"}`; idempotent |
| `POST /releases/<id>/schedule/` / `unschedule/` | Owner,Editor | Body `{local_datetime, timezone, fold?}`; past → 400 `{code:"in_past", offer:"publish_now"}`; nonexistent local → 400; ambiguous → 409 `{candidates:[…]}` |
| `POST /releases/<id>/archive/` / `restore/` | Owner,Admin | |
| `POST /releases/<id>/reassign-owner/` | Admin | Owner left workspace |
| `GET /releases/<id>/activity/` | Member+ | Paginated feed |
| `GET /releases/<id>/publish-log/` | Owner,Editor,Admin | Image copy results |
| `POST /releases/<id>/images/` | Owner,Editor | Upload image asset (presigned flow reuse) |
| `GET /issues/<issue>/…` | existing | Issue payload gains `release_note*`; PATCH by anyone who can edit the issue |
| `GET/PATCH /changelog/settings/` | Admin | Enable, branding, section_map, require_approval, approvers, feedback_project, internal_image_hosts (rejected 400 on Cloud) |
| `GET/POST/PATCH/DELETE /changelog/audiences/` | Admin (read: Member+) | Audiences |
| `POST /changelog/widget-key/regenerate/`, `GET/POST /changelog/identity-secret/(regenerate/)` | Admin | Secret only ever returned here |
| `POST /changelog/preview-codes/` | Member+ | Returns `{code, expires_at}` (≤1 h) |
| `GET /changelog/subscribers/summary/` | Admin | Counts only |

Errors use Plane's standard `{error: "..."}` shape plus optional `code`.
