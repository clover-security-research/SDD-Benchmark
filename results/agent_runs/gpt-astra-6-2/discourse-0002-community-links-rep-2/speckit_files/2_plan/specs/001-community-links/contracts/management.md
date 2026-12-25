# Local management and member contract

Mount the plugin engine at `/community-links`. Management JSON accepts a signed-in local session, strong parameters and CSRF protection on mutations. The admin area lists links with state, display title, base address, bridge count and last successful inbound/outbound delivery. Detail shows the 30-day daily series and latest failures. Credentials and invitation material are excluded from list and detail responses.

| Operation under engine mount | Authorization and result |
| --- | --- |
| POST /invites | Admin supplies base address and display name. Return 201 with the invitation code once. Count pending and active links atomically. |
| POST /pairings/preview, POST /pairings | Admin submits invitation, sees verified address, title and logo, then confirms the preview. Return identified preview (200), then local link (201). Show pending until reciprocal confirmation completes. |
| POST /links/:id/rotation, DELETE /links/:id | Admin only. Return 204 once durably recorded. Display pending partner acknowledgement when relevant. |
| GET /links, GET /links/:id | Admin only. Return paginated summaries or detail. |
| GET /categories/:id/community-offers, POST /categories/:id/community-offers | Local category manager lists eligible peers/roots or explicitly offers a restricted root to a specific link. |
| POST /categories/:id/bridges | Local manager proposes named remote root, direction and backfill count. Return 201 with pending bridge. |
| PUT /bridges/:id/accept, /pause, /resume, DELETE /bridges/:id | Check manager privileges for this bridge’s local root each time. Return 204 for accepted transition. Present direction from the viewer’s side and explain descendant coverage before consent. |

Use 400 for malformed input, 403 for insufficient authority, 404 for invisible or unknown resources, 409 for conflicting state, 422 for invalid settings. Pending actions survive UI reloads. Keep administrative actions attributable in the staff action log with IDs and sanitized summaries. Exclude plaintext email, fingerprints, secrets and invitation codes from logs.

Members see normal topic and profile pages. Each mirrored post names its partner via a translated “via [partner name]” label. Shadow cards link to the partner profile, shared topics link to the original, and ended topics retain the partner name and end date. Check Guardian visibility before exposing any local copy, uploaded file, category offer or review item.
