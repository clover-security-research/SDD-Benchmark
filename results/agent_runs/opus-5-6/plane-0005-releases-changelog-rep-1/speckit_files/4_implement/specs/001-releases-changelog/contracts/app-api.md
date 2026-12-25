# Contract: In-app API

Used by `apps/web`. Base path `/api/workspaces/<slug>/`. Session sign-in. Views in `apps/api/plane/app/views/release/`, routes in `apps/api/plane/app/urls/release.py`.

**Common rules**

- Every route returns `404` when Releases is off for the workspace.
- Guests get `403`, using `allow_permission([ROLE.ADMIN, ROLE.MEMBER], level="WORKSPACE")`.
- Errors are `{"error": "<text>", "code": "<code>", ...}`.
- Responses are `private, no-store`.
- **Edit** below means the owner, an editor or a workspace admin. **Run** means the owner or an editor.

## Releases

| Method and path | Who | Purpose |
|---|---|---|
| `GET releases/` | Member | List. Filters: `status`, `project`, `owner`, `target_date_after`, `target_date_before`. Paginated. Default order: parsed version descending, unparsed last, then target date |
| `POST releases/` | Member | `{name, version, target_date?}` → `201` |
| `GET releases/options/` | Member | Audiences, whether approval is required, and whether the caller is an approver |
| `GET releases/<id>/` | Member | Release with sections, items, the caller's permissions and warnings |
| `PATCH releases/<id>/` | Edit | `name`, `version`, `target_date`, `audience_ids`, `confirm?` |
| `POST releases/<id>/editors/` | Owner | `{member_id}` |
| `DELETE releases/<id>/editors/<member_id>/` | Owner | |
| `POST releases/<id>/transfer/` | Owner or workspace admin | `{owner_id}` |
| `GET releases/<id>/activities/` | Member | Activity feed |

## Items and sections

| Method and path | Who | Purpose |
|---|---|---|
| `GET releases/<id>/search/?query=` | Edit | Only work items the caller can see |
| `POST releases/<id>/items/` | Edit | `{entries: [...]}` or `{issue_ids: [...]}`, plus `confirm?` |
| `PATCH releases/<id>/items/<item_id>/` | Edit | `section_id`, `sort_order`, `audience_ids`, `confirm?` |
| `DELETE releases/<id>/items/<item_id>/` | Edit | Before publishing only |
| `PUT releases/<id>/items/<item_id>/note/` | Edit | `{note_html}`. Saves on the work item, on the held copy if there is one, and on the published entry if published |
| `POST releases/<id>/items/<item_id>/offered-note/` | Edit | `{action: "accept" \| "dismiss", revision}` |
| `POST releases/<id>/sections/` | Edit | `name`, `intro_html`, `audience_ids` |
| `PATCH, DELETE releases/<id>/sections/<section_id>/` | Edit | Also `sort_order`, `confirm?` |

**Adding items** returns:

```json
{
  "added": [{ "id": "…", "identifier": "WEB-12" }],
  "duplicates": 3,
  "unresolved": ["WEB-99999", "https://…"]
}
```

- Entries are identifiers (`WEB-12`) or work-item links. A link must match Plane's own address and this workspace's slug.
- `unresolved` has one form for unknown, other-workspace, archived and not-permitted entries. All entries go through one lookup, so response time does not depend on the reason. `issue_ids` follow the same rules as `entries`.
- If the caller adds items they can see from projects that are not open to releases, the first response is `409` with code `items_will_be_shared` and the list. Nothing is added until `confirm: true` is sent.
- More than 500 entries: `400`, code `too_many_entries`, nothing added.

**Item rows**: `id`, `identifier`, `title`, `state`, `assignees`, `labels`, `note_html`, `is_draft_note`, `offered_note`, `section_id`, `audience_ids`, `is_limited`. When `is_limited` is true, `state`, `assignees` and `labels` are `null`. An automatic draft uses the title only for every item whose project is not open to releases, limited or not.

## Review and publishing

| Method and path | Who | Body |
|---|---|---|
| `POST releases/<id>/submit/` | Run | `{confirm_drafts?}` |
| `POST releases/<id>/approve/` | Eligible approver | - |
| `POST releases/<id>/send-back/` | Eligible approver | `{comment}` |
| `POST releases/<id>/schedule/` | Run | `{local_time: "2027-03-08T09:00", timezone, confirm_drafts?}`. Also confirms a lapsed schedule |
| `POST releases/<id>/unschedule/` | Run | - |
| `POST releases/<id>/publish/` | Run | `{confirm_drafts?}`. Repeating it returns the published release |
| `POST releases/<id>/archive/` | Owner or workspace admin | - |
| `POST releases/<id>/pending-changes/<change_id>/` | Eligible approver, not the requester | `{action: "confirm" \| "reject"}` |

**`409` responses** (nothing has changed yet):

| `code` | Meaning | How to continue |
|---|---|---|
| `drafts_unconfirmed` | `items` lists automatic drafts | `confirm_drafts: true` |
| `returns_to_review` | The edit cancels the approval and schedule | `confirm: true` |
| `items_will_be_shared` | See above | `confirm: true` |
| `identifiers_in_notes` | `matches` lists the item and text | Reword the note |
| `nothing_to_publish` | No items and no introductions | Add content |
| `approval_needed` | Not approved and not a patch release | Submit for review |
| `invalid_transition` | The status changed meanwhile | Reload |

Schedule errors are `400`: `time_in_past`, `time_does_not_exist` (clock change).

On a published release, an edit that needs confirmation returns `202` with `pending_change`.

## Images and preview

| Method and path | Who | Purpose |
|---|---|---|
| `POST releases/<id>/uploads/` | Edit | `{item_id \| section_id, name, type, size}` → presigned upload and `src` |
| `POST releases/<id>/uploads/<upload_id>/complete/` | Edit | Starts the content check |
| `GET releases/<id>/assets/<asset_id>/` | Member | Redirect to a note image, only if it is used in a note or introduction of this release and belongs to the release or one of its work items |
| `GET releases/<id>/images/` | Edit | Publish log: `source_url`, `status`, `failure_reason`, `http_status` |
| `POST releases/<id>/images/<image_id>/retry/` | Edit | |
| `POST releases/<id>/images/<image_id>/replace/` | Edit | `{upload_id}` |
| `GET releases/<id>/rendered/` | Member | HTML as readers will see it |
| `GET, POST releases/<id>/preview-passes/` | Member | `{expires_in_hours}`, 24 at most. The token is returned once |
| `DELETE releases/<id>/preview-passes/<pass_id>/` | Creator, owner or workspace admin | |

## Work item and project

| Method and path | Who | Purpose |
|---|---|---|
| `GET projects/<project_id>/issues/<issue_id>/release-note/` | Anyone who can see the work item | |
| `PUT projects/<project_id>/issues/<issue_id>/release-note/` | Anyone who can edit the work item | `{note_html}` |
| `GET, PATCH projects/<project_id>/release-settings/` | Read: project member. Write: project admin | `{open_to_releases: true \| false \| null}` |

## Changelog settings (workspace admins only)

| Method and path | Purpose |
|---|---|
| `GET, PATCH changelog/settings/` | Enablement, branding, section map, approval, approvers, feedback project, image hosts. Never returns the secret |
| `GET changelog/settings/activities/` | Recorded settings changes |
| `GET changelog/settings/secret/` | Reveals the signing secret |
| `POST changelog/settings/rotate/` | `{target: "widget_key" \| "identity_secret"}` |
| `GET, POST changelog/audiences/` | `{key, name}`. `key` is accepted only here |
| `PATCH, DELETE changelog/audiences/<id>/` | Deleting one in use: `409`, code `audience_in_use`, with `used_in` |
| `GET changelog/subscribers/` | Paginated |
| `POST changelog/logo/` | Presigned upload |

`available_image_hosts` is returned only on self-managed instances. On Cloud the field is absent and `enabled_image_hosts` is refused.

## Instance admin

Uses the existing `/api/instances/configurations/` with two new keys: `ENABLE_RELEASES` (`"1"` or `"0"`) and `RELEASE_IMAGE_PERMITTED_HOSTS` (comma-separated hostnames, with optional `:port`, or address ranges). Entries that cover a never-allowed address (research R4) are refused when saved, and never-allowed addresses are still blocked when an image is fetched.
