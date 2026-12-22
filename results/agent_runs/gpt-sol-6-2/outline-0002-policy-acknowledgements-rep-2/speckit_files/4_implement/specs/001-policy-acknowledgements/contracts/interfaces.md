# Policy acknowledgement interfaces

## Authenticated Koa RPC

Proposed names use Outline's RPC convention under `/api`. Validate with route schemas, canonicalize UUIDs after slug resolution, and use shared commands for application and assistant paths. All list and report endpoints support bounded pagination.

| Operation | Input and result | Authority |
|---|---|---|
| `policyAcknowledgements.preview`, `.create` | Root, include descendants, users/groups/Everyone, due date, optional message, typed-name setting. Preview returns unique count and blockers. Create returns request and round identifiers. | Document editor or workspace admin with applicable document access and authority for each required read grant |
| `.update`, `.restart`, `.close`, `.withdraw` | Request and expected current round. Update accepts audience, due date and message. Restart accepts deadline and returns new round. | Request owner or workspace admin with current lifecycle permission |
| `.list`, `.info` | To confirm and permitted history views. Details provide coverage, deadline, message, owner, aggregate and caller's own per-document outcome. | Recipient or authorized reader; historical access follows report policy |
| `.review`, `.confirm` | Request/round/document; review returns exact text and version ID. Confirm accepts reviewed version and conditional typed name, returns immutable receipt. | Current eligible recipient with current document read |
| `.nudge` | Request/round and optional eligible recipient selection. Returns queued and skipped counts. | Owner or admin |
| `.briefingCandidates`, `.recordBriefing`, `.importBriefing` | Request/round, covered documents and selected version IDs. Candidate query scopes to managed groups. Recording takes people and optional local briefing date. CSV accepts email and optional briefing date with row number and outcome per row. | Active assigned manager of a selected group, or an active assigned manager of any workspace group for Everyone, intersected with current eligible group members |
| `.report` | Request, round and status/group/method filters. Returns paginated recipient rows, per-document outcomes and available historical rounds. | Current document editors and workspace admins per report policy; admins can access retained workspace history when a policy is gone |
| `.export`, `.exportInfo`, `.exportDownload` | Select request and round, obtain operation ID, poll status or follow ready notification, download private ZIP after authorization. | Owner or workspace admin with current report authorization |

Manager rows report recorded, already recorded, unrecognized, invalid date, or ineligible without exposing out-of-scope account details. Validate email case-insensitively within the workspace. Reject over-limit sheets before writing rows. Report rows include recorded time, method, recorder, typed name and device metadata where applicable. Report access to withdrawn requests uses restricted workspace audit history. A generic file operation route must enforce equivalent authorization or exclude policy exports.

Use existing validation and authorization error conventions. Return a conflict for overlapping coverage or stale round/version, with refreshed review information only to authorized callers. Duplicate confirmation returns the original receipt while the round and caller remain eligible. User identities come from session or link, with no client-supplied identity override for self-confirmation.

## Signed-out email review

GET exchanges a purpose-limited link for a scoped review session and renders text for the authorized document or existing receipt. Confirmation requires a same-origin CSRF-protected POST with document, reviewed version and conditional typed name. Revalidate signature/session, recipient generation, active round, feature setting, current eligibility and document access. Failed checks disclose no text. Review and receipt use safe rendering, mobile layout and private no-store responses. Email includes the deadline, optional message, a 600-character root excerpt at most, the normal Open policy link and the signed-out Acknowledge link.

## Web, assistant and realtime

Document banners and To confirm show personal status and next document for the caller. Authorized readers see count of fully confirmed people over currently eligible recipients. Use permission-filtered realtime invalidations carrying request identifiers only, followed by role-scoped refresh. MCP list, review/details and self-confirm tools use authenticated identity, the same version and name requirements, and read/write scopes as appropriate. Workspace Settings → Features updates the team's preference through admin authorization.

## Evidence ZIP

`acknowledgements.csv` has one row per historical recipient of the chosen round, including outstanding people, with name, email, status, acknowledgement time, method, recorder, typed name and version references. Packs add per-document rows in a second CSV. Individual versions carry title, version and last update metadata. A single represented version uses `policy.pdf`. Multiple versions or documents use stable labeled PDF filenames and a manifest mapping version references to filenames and metadata. A downloaded archive opens locally and requires no Outline account.
