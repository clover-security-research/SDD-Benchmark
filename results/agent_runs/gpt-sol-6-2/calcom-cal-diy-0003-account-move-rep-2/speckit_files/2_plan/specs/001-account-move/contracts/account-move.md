# Account Move contracts

These interfaces serve the web application. Structured operations use its authenticated control plane or a narrowly scoped signup staging session. Byte streams use App Router handlers.

## Web operations

| Operation | Actor and request | Observable result |
|---|---|---|
| Create, inspect or delete export | Signed-in owner, feature enabled | Create returns queued status immediately and replaces the current generation. Ready status offers download and copy-link actions and triggers email. Delete revokes the link. |
| Download export | Owner or anonymous bearer of the ready link | Stream one `.calmove` attachment. Invalid, expired, replaced and deleted links return a generic unavailable result. Prevent caching and redact the capability from logs. Link is reusable until seven days from creation. |
| Prepare import | Signed-in user, signup session under open signup, or admin. Upload, approved pull URL or signed-in Cal.com credentials | Return an opaque preview ID with creates, updates, conflicts and warnings by section. Admin returns an independently reviewable entry per bundle. Invalid input produces a safe failure before account mutations. |
| Confirm import | Same actor and preview binding. Signup supplies a destination password. Admin submits reviewed role and lock with explicit privileged-role approval | Return attempt ID or batch ID and queued status. Repeated confirmation returns the original attempt for the same authorized submission. Existing email redirects signup to sign-in and conflicts in admin onboarding. |
| Read report or list attempts | Initiator, resulting signup user or instance admin. Only admins may list all attempts | Show status, entry point, redacted link/upload label, step status and timing, counts and warnings. Show available HTTP status and at most 1 KB of sanitized diagnostic text for failed downloads, rendered as text. |
| Rerun | Same report authorization and exact target lineage | Reuse eligible staged input within 30 days. If unavailable, request a fresh upload/link or Cal.com key and re-preview. Match replacements by intended source identity and target before queuing. |

Gate pages, mutations, streams and job execution server-side. Signup staging is time-limited and rate-limited. Use actor-bound authorization and normal web request protections. For pull links and images validate every hop against instance policy. Enforce five redirects, 60 seconds per request and a 200 MB response ceiling, further constrained by the configured bundle limit for bundle retrieval. Private HTTP requires explicit administrator authorization. Keep Cal.com credentials on the approved origin and discard the key after retrieval. Re-host decoded, validated images locally.

## Archive

Version 1 is a ZIP with only these top-level JSON files. Manifest and profile are required. Other sections can be omitted or edited. Export writes all sections and counts. Validate compressed and expanded sizes, entry count and names, and reject duplicate or unexpected entries. Use stable source identifiers throughout.

| Section | Content |
|---|---|
| `manifest.json` | Format version, stable source instance identity, exporting user ID, export timestamp and per-file counts. |
| `profile.json` | Portable profile fields, absolute image URLs and optional signed email evidence. Excludes passwords, 2FA, recovery and session secrets. |
| `schedules.json` | Schedules, rules, overrides, travel schedules and out-of-office records. |
| `event-types.json` | Owned event types, locations, booking fields, limits, translations, app settings and absolute image URLs. |
| `apps.json` | Installed apps, recipient-encrypted compatible connections, selected calendars and destination calendar. |
| `bookings.json` | Hosted bookings visible to the mover, including original UIDs, supported recurrence/reschedule references, attendees, answers and calendar references. Historical cutoff is 24 months. |
| `webhooks.json` | Subscription URLs, triggers and templates. Destination subscriptions start disabled. |

Exclude API keys, OAuth clients, other users' records and webhook delivery history. Verify any signed attestation against destination-configured trust before conveying email verification. Verify ownership and source IDs independently of manifest counts.

## Cal.com adapter

Default to `https://api.cal.com/v2`. Retrieve the authenticated user and supported schedule, owned event-type and hosted booking data with bounded pagination and endpoint-appropriate version headers. Normalize canonical service and remote user IDs for repeated imports, and retain the normalized encrypted snapshot under the normal retry TTL. Report unsupported fields and reconnection needs, with app names when exposed by the source. See [Cal.com API documentation](https://cal.com/docs).
