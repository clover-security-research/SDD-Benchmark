# Account Move contracts

## Version 1 archive

The `.calmove` file is a gzip-compressed tar containing one `manifest.json` and optional `profile.json`, `schedules.json`, `event-types.json`, `apps.json`, `bookings.json`, and `webhooks.json`. Native exports emit all sections, with empty collections where appropriate. Optional image entries use `images/<sha256>.<ext>` and are referenced by the profile or event types. Allow only known regular files, reject duplicate names and unsafe paths, enforce input and expansion budgets, and verify hashes and declared section counts. Profile is an object and collection sections contain arrays of source-keyed records. See [portable fields and validation](../data-model.md#portable-records-and-validation).

Users can edit or omit records and update counts before import. App ciphertext and the signed verification claim are independently authenticated and bound to snapshot identity. A malformed or unverifiable claim does not confer verification. Unusable supported credentials produce reconnect warnings and leave the rest of the bundle eligible.

## Web interactions

| Entry point | Inputs and authorization | Result |
|---|---|---|
| Settings → My account → Move account → Export | Signed-in owner requests export, queries status, deletes or copies ready link | Queued then ready or failed, with ready email. Delete or replace immediately invalidates the previous link. |
| Download | Owner session or valid live bearer capability, no session required for the latter | Private attachment stream with no-store caching and a neutral filename. Invalid, expired or revoked links return a generic unavailable response. Redact capability-bearing URLs at all logging layers. |
| Settings → My account → Move account → Import | Signed-in user stages file or authorized URL, optionally supplies move code and confirms reviewed preview | Preview displays creates, updates, skips and proposed remappings. Confirmation queues a run for the session account. Progress leads to report and retry. |
| Signup → Import | Signup permitted, staged file or URL, valid destination password and chosen available username. Optional owner-only move code | Existing email directs to sign-in with no account change. Trusted unused email can proceed to import immediately. Otherwise verify before activation and import. On completion route to Bookings. |
| Admin → Users → Import accounts | Instance admin stages multiple bundles, reviews each and explicitly approves any requested privilege or lock state | Each eligible item gets its own account, run, report and password setup email. Duplicate or invalid items fail independently. Password setup preserves approved lock and role. |
| Settings → Import from Cal.com | Signed-in user supplies API key and optional approved HTTPS origin | Staged normalized bundle and common preview. Rejected access gives a safe retryable error. Source app connections appear as reconnect warnings. |
| Reports and retry | Target owner for their account, instance admin for instance-wide listing and reruns. Signup uses a proof-bound continuation until authenticated. | Entry point, safe source label, state, per-step counts and warnings, and input availability. Retry queues only eligible items with retained input or prompts for replacement. With no retained Cal.com snapshot prompt for a fresh key. |

Web control operations use typed tRPC input and output or the existing signup route boundary. Uploads and downloads use Node.js route handlers for streaming. Preview identifier is opaque and bound server-side to the initiator, import mode, content digest, target or proposed identity, and conflict decisions. A stale preview requires review. Repeated confirmation is idempotent. Anonymous staging is subject to the same signup policy, rate controls and abuse defenses as signup. Feature flag and permission checks apply server-side to all entry points.

Download diagnostics contain status when available and up to 1 KB of scrubbed plain text only when the source response is safe to disclose. HTML is rendered as text. Unknown fields or sensitive bodies can be omitted. Counts and warnings never echo keys, tokens, raw remote URLs, booking answers or provider request/response bodies.
