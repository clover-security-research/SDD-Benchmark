# Interface Contracts — Releases & Public Changelog

Route names below are proposed relative to the existing API namespace or configured Space base path. Keep IDs opaque and scope them to their workspace on every lookup.

## Authoring and CI

| Request | Contract |
|---|---|
| `GET /api/workspaces/{workspace}/releases/` | Paginated summaries. Filters `status`, `project_id`, `owner_id`, `target_date_from`, `target_date_to`. Numeric version descending first, then target date descending with missing dates last, then ID. |
| `POST /api/workspaces/{workspace}/releases/` | Accept name, version and optional ISO target date. Return 201 and release summary with creator as owner. |
| `GET/PATCH /api/workspaces/{workspace}/releases/{id}/` | Detail includes permissions, lifecycle, sections, item summaries and activity or activity pagination link. Accept name/version corrections at any status with content edit authority. |
| `POST .../{id}/items/` | Accept ordered `references` array with up to 500 strings, or selected work-item IDs checked for project membership. Return a result per input with index, status and item ID when visible. Distinguish added, duplicate, malformed and unresolved. Reject an oversized batch before writes and use the same unresolved response for unknown and foreign references. |
| `DELETE .../{id}/items/{item}/`, `PATCH .../{id}/items/{item}/note/` | Remove attachment before publication or update the shared rich-text note with scoped permission. Note response includes normalized note and updated revision. |
| `PATCH .../{id}/sections/`, `PATCH .../{id}/targeting/` | Update section order, intros, item placement and audience associations with workspace validation. |
| `PUT .../{id}/editors/`, `POST .../{id}/transfer/` | Owner assigns eligible members or transfers to an eligible editor. |
| `POST .../{id}/actions/{action}/` | Submit, approve, return, schedule, cancel schedule, publish or archive. Return requires comment. Schedule requires local date/time, IANA zone and offset when ambiguous. Return updated lifecycle or 202 for a queued publication. |
| `GET/PATCH /api/workspaces/{workspace}/release-settings/` | Admin-managed branding, section rules, approvers, approval toggle, audience management, widget setup, image policy and feedback project. Rotate embed key through a dedicated admin action. |

Mirror create and add-items under `/api/v1/workspaces/{workspace}/releases/` with existing API-token authentication and identical acting-user policies. Work-item detail and peek use the existing work-item update contract extended with a rich-text release note. Validate invalid input with 400, unauthorized actions with 403, missing or foreign entities with 404 and invalid lifecycle transitions with 409.

## Space, RSS and subscriptions

- `/{workspace}/changelog` lists eligible published releases newest first. `/{workspace}/changelog/{slug}` serves the stable version-derived detail. `/{workspace}/changelog/rss.xml` emits RSS 2.0 with at most 50 entries, publication timestamps and full projected public HTML. Use stable GUIDs and canonical URLs. Routes are under the configured Space base path.
- Disabled surfaces and unpublished, archived or wholly targeted public detail requests return 404. Public responses include only public metadata, content, media links and aggregate counts. Protected images use scoped Plane URLs and recheck release visibility before returning media.
- An explicit preview request selects a release by ID, uses the Plane session, requires matching workspace access and displays a Preview ribbon. Return private, no-store responses. Preview never updates reactions, read state or distribution.
- Namespace subscription operations under `/api/public/workspaces/{workspace}/changelog/subscriptions/`. Accept email and give a generic acknowledgement. Confirm using an opaque token valid for 48 hours. Provide a tokenized one-click unsubscribe POST endpoint for email clients and a browser confirmation page that submits to it. Token operations are idempotent. Announcement content uses the public projection and original publication time.

## Widget and reader identity

- The admin setup view exposes the Space loader URL and public embed key. The loader mounts a Space-hosted frame that follows host color scheme. The widget validates the embed key generation before serving cached or personalized requests. Rotation immediately rejects the old key.
- The host backend signs a workspace-bound HS256 assertion using its confidential credential. Required claims are `iss`, `aud`, `workspace_id`, `sub` (customer user ID), `email`, `name`, `audience_keys`, `iat` and `exp`. Validate issuer and audience against the widget configuration, reject expiry or a lifetime greater than 24 hours, and match the workspace against the embed key. Invalid assertions fall back to anonymous visibility. Setup documentation includes Node and Python signing examples.
- Under `/api/public/workspaces/{workspace}/changelog/widget/`, serve up to 20 eligible releases with projected children and stable IDs. A reader-state request reports read IDs and unread count against those entries. Opening sets the entry's read marker. Replace a reaction by reader and entry, and aggregate only within the viewer's projection.
- Anonymous state uses a browser-local random identifier and supports reading and reacting. Identified feedback requires an eligible entry and a configured same-workspace Intake project. Send reader name and email as requester, title the item “Feedback on <release> — <entry>”, and attach a release reference.
- Authenticated preview and identified or browser-local responses use private, no-store caching. Public content caches exclude identity data. Preview mode uses existing Plane session credentials on permitted staging origins.

## Workspace event

Emit `release.published` through the existing webhook envelope with event ID, workspace ID, release ID and actual publication time. The event ID is stable across delivery attempts. Reader content follows the surface projection. Corrections and archiving refresh reader surfaces without enqueueing another publication announcement.
