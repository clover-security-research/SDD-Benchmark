# Version 1 bundle contract

A `.calmove` file is a ZIP with UTF-8 JSON documents at its root. Export emits the following seven entries. Import requires the manifest and accepts the supported subset of other entries. Signup and batch also require usable identity in the profile. Reject malformed JSON, duplicate entries or JSON keys, unexpected names, paths, invalid checksums, unsupported versions and archives outside configured quotas. Validate entry metadata and enforce actual streamed sizes. Advisory section counts do not determine resource budgets or authority.

| Entry | Payload |
| --- | --- |
| `manifest.json` | Integer version `1`, stable source instance ID, source user ID, UTC export time, advisory counts and optional proof reference. |
| `profile.json` | Portable profile, booking-page preferences and image references, plus proposed source email, verification state, role and lock state. |
| `schedules.json` | Stable schedule and child IDs, availability, date overrides, travel and out-of-office ranges, and optional default schedule reference. |
| `event-types.json` | Stable personal event type IDs, slugs, translations, locations, booking fields/limits, allowed metadata/app settings and image references. |
| `apps.json` | App IDs and types, authenticated encrypted connection envelopes, selected calendars and destination calendar references. |
| `bookings.json` | Stable booking and seat UIDs, times and statuses, attendees, eligible answers, recurrence/reschedule references and provider identifiers. Include hosted upcoming, unconfirmed, recurring and cancelled bookings and up to 24 months of past history. |
| `webhooks.json` | Stable subscription IDs, subscription URLs, triggers, templates and eligible event type references. |

Section schemas use explicit enums and distinguish omitted fields from nullable portable values. Validate timestamps, ranges, IDs, lengths and supported relationships before confirmation. Treat source references as untrusted data. Validate scoped or missing dependencies per record and report conflicts. Exclude session and authentication secrets, recovery material, unrelated internal fields, third-party API keys and other owners' data. The recovery secret for portable app envelopes is separate from both the file and the export link. Missing or invalid connection protection produces a reconnect warning without discarding the rest of the bundle.

The Cal.com adapter produces the same normalized model from scoped, paginated API v2 reads. It omits portable credentials. Only support data the adapter can associate safely to the API key's account.
