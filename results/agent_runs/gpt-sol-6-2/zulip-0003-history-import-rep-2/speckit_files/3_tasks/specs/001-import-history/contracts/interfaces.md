# History Import Interfaces

## Web surfaces

**Organization settings → Import history** shows eligible users realm-local rows with source, creator, decision actor, scheduled time, status and progress. The setup form switches between upload and HTTPS link, accepts source-specific write-only credentials, and presents the completed preview and per-channel exclusions. Owners control the permission group.

**Browser review** uses an authenticated realm-local deep link such as `/history-imports/{id}/`. It displays the current revision, planned changes and conflicts, completion results and actions allowed for the viewer. Owner decision controls work on mobile widths and require a mutation request. Reuse settings table and banner conventions, translations and keyboard navigation.

## Proposed JSON API

Use typed Zulip endpoints under `/api/v1/realm/history_imports` with the standard success/error envelope. The web client uses the same view and action validation. All times are timezone-aware and serialized as UTC Unix timestamps. Reads are paginated for lists and large preview or failure details.

| Request | Inputs | Result and guards |
| --- | --- | --- |
| GET collection | Pagination | Realm-local rows for owners and current group members. |
| POST collection | Source, multipart archive or HTTPS location, source-specific write-only credentials | Creates setup record and queues preview. Owners and group members. |
| GET item | Import ID, optional details page | Summary, latest preview revision, permissions, decision, schedule, phase counts and sanitized result. |
| PATCH item | Expected revision plus exclusions, requested time, or replacement archive location | Owners and current manager creators. Exclusions return to preview and invalidate approval. Verified same-content refresh and schedule changes retain approval. Different content requires explicit replacement and fresh preview and approval. |
| POST item /submit | Expected revision, preview revision, optional requested time | Owners and current manager creators. Requires ready, conflict-free preview. Missing time means immediate after approval. |
| POST item /decision | Expected revision, preview revision, approve or decline | Current owners only. First valid decision wins. |
| POST item /cancel | Expected revision | Owner before execution, or current manager creator before approval. |
| PATCH /api/v1/realm | Import permission group | Owner only for this field. Existing realm setting validation and serialization. |

Use stable error codes for disabled/unauthorized access, stale revisions, invalid input or transition, conflicts, and unavailable archive. Missing and cross-realm item IDs use the same response. Recheck permission for every read and write, including progress retrieval. Poll detail while work is active. Public event payloads, cached responses and notification links carry no sensitive preview data or secrets.

## Notifications and storage

- Creator receives preview-ready DM with a review link. Manager submissions send every owner counts, a compact effects summary and the realm-local review link. Decisions remain visible in the record.
- Completion DMs to the creator and every owner include counts for channel creations/merges, account creations/matches, messages and files, and unavailable files. Paginate long failure lists in the linked record and split DM output within message limits. Use sanitized labels rather than signed/private URLs.
- Linked archive providers must support selective reads against an immutable identity as described in [research](../research.md). Credentials are scoped to approved source-service requests. Private storage needs deployment-approved access. Returned attachments use ordinary Zulip upload links.
