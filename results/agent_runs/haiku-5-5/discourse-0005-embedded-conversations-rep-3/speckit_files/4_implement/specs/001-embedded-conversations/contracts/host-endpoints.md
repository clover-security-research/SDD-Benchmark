# Contract: Host Endpoints

JSON API for the host page ("Embedding" in the user menu) and for admins.
Authorization for every endpoint: the user is an admin, or is a member of the
host's `group_id` (FR-018). Anyone else receives 404 for the host (not 403), so
the host's existence is not revealed (spec US4 scenario 6 says "access is
refused"; 404 is the refusal form used for hidden records).

Routes sit under `/embeddable-hosts/:id` in the existing `/admin/embeddable_hosts`
area for admins, and a new `/embedding/hosts/:id` JSON namespace for team members.
The Ember host page is served at `/embedding/:id` (route to be added to
`frontend/discourse/app/routes`).

Conventions (CLAUDE.md): POST/PUT/DELETE for state changes; `head :no_content`
for successful updates that return no data; 201 for creation with data; 200 for
actions returning data (key generation returns the secret, so 201).

## GET `/embedding/hosts/:id`

Returns the host page state. No secret is ever included.

```json
{
  "host": {
    "id": 12, "host": "culture.example.com", "category_id": 41, "group_id": 7,
    "comments_enabled": true, "sign_in_url": "https://culture.example.com/login",
    "feed_url": "https://culture.example.com/feed.xml", "feed_intranet": false,
    "has_sign_in_key": true, "key_id": "k_3f9a...",
    "feed": {
      "checked_at": "2026-12-24T10:15:00Z", "http_status": 200,
      "entries_count": 14, "excerpt": "<first 2000 chars>", "error": null
    },
    "activity": { "comments_by_article": [ { "topic_id": 991, "title": "...", "comments": 12 } ],
                  "active_commenters_30d": 83 },
    "can_manage": true
  }
}
```

- `key_id` (public) is shown; the secret never is (FR-020).
- `activity` covers the last 30 days (FR-034).
- Feed `excerpt` is at most 2,000 characters (FR-032).

## POST `/embedding/hosts/:id/sign-in-key`  — generate or rotate

- If no key exists: generate (201).
- If a key exists: rotate. The previous key stays valid for 1 hour (FR-021).

Response 201:

```json
{ "key_id": "k_...", "secret": "<shown once>", "previous_key_expires_at": null }
```

On rotation `previous_key_expires_at` is the timestamp 1 hour ahead. The secret is
shown once and not returned by any later request (FR-020). Every generate/rotate
is recorded in the staff action log with action `embeddable_host_key_generated`
or `embeddable_host_key_rotated` and no secret (FR-040).

## PUT `/embedding/hosts/:id/settings`

Partial update. Accepts any subset of:

| Field | Who may set it | Rule |
|---|---|---|
| `comments_enabled` | team member, admin | Boolean (FR-019). |
| `sign_in_url` | team member, admin | Valid http(s) URL (FR-019). |
| `category_id` | team member, admin | Team members: only categories where the team's members can create topics, else 422 with a clear message (FR-022). Admins: any. Applies to new articles only (US4 scenario 4). |
| `feed_url` | team member, admin | Valid http(s) URL or null. |
| `feed_intranet` | **admin only** | Team member attempt: 403. Needed for FR-033 safety. |

Responses: 200 with the updated host (returns modified data). Validation errors
422 in the standard format. Each change is recorded in the staff action log with
the changed fields and old/new values except secrets (FR-040).

Note: the spec's FR-019 lists `intranet` among team-manageable settings. This
contract narrows `feed_intranet` to admins, because it permits private-network
fetches (see research Decision 9). This is a deliberate decision recorded here so
it can be revisited with security review.

## POST `/embedding/hosts/:id/feed-check`

Requests an immediate feed check (for the "check now" affordance). Rate limited to
one per host per 5 minutes. Response 202 Accepted (work is queued). The job runs
the same code as the scheduler.

## GET `/embedding/hosts/:id/commenters.csv`

Query: `start_date`, `end_date` (required, max 366 days apart).

- One row per reader (host reader link) who commented on the host's articles in
  the period.
- Columns: the admin user-export columns **minus** email and IP, plus
  `comment_count` and `last_comment_at`. Exact column list is taken from the
  admin user export in implementation and pinned by a spec (FR-035, FR-036).
- Response `200` with `Content-Type: text/csv`, `Content-Disposition: attachment`.
- Row cap: 50,000; beyond it the response is 422 with a message to narrow the
  period.
- Recorded in the staff action log (FR-040).

## Admin-only: `POST /admin/embeddable_hosts` and `PUT/DELETE /admin/embeddable_hosts/:id` (existing, extended)

- Accept `group_id` (the team) in addition to existing fields (FR-017).
- Create/update/delete recorded in the staff action log via
  `log_embeddable_host`, including team changes (US4 scenario 7).
- Deleting a host removes its keys and reader links by cascade; the moderation
  scope stops including its category for that team (FR-026).

## Error summary

| Status | Meaning |
|---|---|
| 401 | Not signed in on the forum. |
| 403 | Signed in, but the action is not allowed for this role (e.g., team member changing `feed_intranet`). |
| 404 | Host not found or user is not admin/team (existence is not revealed). |
| 422 | Validation failure, including a category outside the team's rights. |
| 429 | Rate limit (feed check, key generation). |
