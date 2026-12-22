# Interface contracts

## Authenticated Outline RPC

Use Koa schemas, existing request context, policies and presenters. Routes below are proposed RPC names under `/api/`. Resolve slug-capable IDs to canonical UUIDs before persistence. Return standard Outline validation, authorization and not-found errors. Paginate roster and picker reads with stable ordering. Treat out-of-scope IDs as inaccessible.

| RPC | Input | Response and authorization |
| --- | --- | --- |
| `policyAcknowledgements.previewAudience` | Root, pack flag, audience rules | Editor or admin gets distinct eligible count and sharing blockers for proposed coverage. |
| `policyAcknowledgements.create`, `update` | Root and options on create, request ID plus audience, date or message changes on update | Authorized management projection. Reject conflicting open request, invalid audience size or missing sharing authority. |
| `policyAcknowledgements.list`, `info` | Pending cursor or request/covered document ID | Eligible reader sees due date, message, aggregate totals, own statuses, next chapter and scoped displayed version. Ordinary document readers with read access can see aggregate banner data only. |
| `policyAcknowledgements.confirm` | Request, round, covered document, displayed version reference and conditional trimmed name | Authenticated assigned recipient only. Returns the stored response summary and personal progress, including the first response for an eligible retry. |
| `policyAcknowledgements.report` | Request, optional round, cursor and status, group or method filters | Owner-authorized editor or workspace admin sees round state and recipient evidence, including chapter details and pending additions. Default to latest round with historical round summaries. |
| `policyAcknowledgements.attendees`, `recordAttendance` | Request, round, selected chapter IDs, picker user IDs or CSV | Eligible group manager sees only managed eligible users. Result gives recorded and skipped counts plus per-row reasons. Scoped document authorization and version reference apply to each selected chapter. |
| `policyAcknowledgements.nudge`, `reask`, `close`, `withdraw` | Request and applicable recipient selection or due date | Authorized management actions. Nudge reports queued and skipped counts. Reask returns new round. Close and withdraw return terminal status. |
| `policyAcknowledgements.export` | Request and authorized current or historical round IDs | Returns queued export ID. Email links to an authenticated download endpoint that reauthorizes the requester before access. |

CSV accepts an email header and optional date header with up to 2,000 data rows. Use ISO calendar dates and default blank dates to workspace-local today. Report row number, outcome and reason for unknown, unauthorized, invalid or already recorded rows. Accept valid rows independently and preserve first responses on concurrent imports.

## Signed-out email

`GET /policy-acknowledgements/invitation/:token` serves only covered text and own progress after checking token digest, generation, expiry, feature, lifecycle, workspace status and eligibility. A completed assignment can revisit its confirmed versions while the token is valid. Invalid links render a generic inactive page without document metadata or text. POST on the same capability route accepts the selected covered document, displayed version reference, form nonce and name where required. Server-derived IP and user agent are recorded only for self-service. Render confirmation only after an explicit submission. Protect the page from caching, referrer disclosure and capability logging. Never grant general application access through the token.

## Application, notifications and assistant

Add request actions to eligible documents, banners with own progress and aggregate totals, a To confirm list, owner reporting and attendance entry, and an admin Features setting. Reader live events contain safe invalidations or aggregate counts scoped by current read rights. Private roster queries are authorized separately. Notify using existing inbox and chat settings while sending required acknowledgement emails independently. Messages contain a due date, optional owner message, original-language excerpt capped at 600 characters, and Open policy and Acknowledge links. Assistant list, inspect and confirm actions reuse the same actor, scopes, displayed-version checks and conditional typed name as RPC, with explicit confirmation required for mutation.

## ZIP, audit and telemetry

The archive contains `acknowledgements.csv` with round and chapter mapping, names, emails, statuses, response times, method, recorder, typed name and stable version-to-file mapping. Include document title and last-updated date per included version. For a single document include `policy.pdf` for the export-time version and version-specific PDFs when needed. Use stable chapter directories with their own `policy.pdf` for packs. For an unavailable chapter label the preserved fallback explicitly in the mapping. Escape spreadsheet formulas and sanitize entry paths. Use existing audit events for admin-visible lifecycle, response method, recording and export events. Derive the five FR-016 metrics from counts and timestamps without sending policy text or recipient evidence to analytics.
