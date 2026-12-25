# Application contract

Use authenticated Koa POST RPCs under /api, Zod body schemas, existing policy errors and presenter envelopes. Reject unavailable operations server-side. Keep addresses out of public shares, generic collection lists and unauthorized responses.

| Method | Request and behavior | Response data |
|---|---|---|
| teams.update | Admin sets preferences.inboundEmail boolean. | Team preference and effective availability. |
| inboundEmail.info | collectionId, current reader. | enabled, active address when enabled, canManage. |
| inboundEmail.enable | collectionId, manager or workspace admin. Repeat enable returns current row. | Current address and version UUID. |
| inboundEmail.regenerate / inboundEmail.disable | collectionId and expected address version, same management policy. Reject stale versions with conflict. | Replacement and version or disabled state. |
| inboundEmail.recent | collectionId, optional opaque cursor and limit 1–100, managers/admins only. Include retired addresses. | Newest first by receivedAt and UUID, next cursor, sender, subject, checks, outcome, safe reason and conditional page link. |
| inboundEmail.contributions | documentId, cursor, current authorized page reader. | Sender, actor, date, section locator and protected original action per contribution. |

Resolve slug-capable collection inputs once. Generate a lowercase ASCII slug truncated to fit the mailbox with a hyphen and ten cryptographically random lowercase alphanumerics. Reserve room for a short suffix, retry unique collisions and retain the slug snapshot. Parse exactly one optional plus segment containing a ten-character alphanumeric URL ID or nonempty slug ending in hyphen and that ID. Preserve ID case. Drop malformed variants. A valid but unavailable target yields only the newly created source page in all responses.

Managers see **Email to collection**, eligibility help, copy, regenerate, disable and **Recent messages**. Readers see **Copy email address** and **Send email to this collection** only while active. Hide all address controls when globally disabled. Use keyboard-accessible dialogs and mobile actions. Display Filed, Added to page, Unknown sender, Address turned off, Dropped with reason or Failed, plus pending status. Missing checks display as unavailable. Never return unreadable target IDs, URLs, titles or excerpts.

Show “Sent by <sender> via email” on filed page headers. Expose **View original message** per contribution including appended sections. Authenticated GET /api/inboundEmail.original?id=<contribution UUID> streams message/rfc822 as a download. Protected attachment redirects, thumbnails and range requests must check current destination read permission and stream privately with Cache-Control private, no-store. Return indistinguishable missing responses on denial. No public object or cached bearer URL.

Send one confirmation to the matched account after reloading it and checking destination access. Suppress if access is lost. Include current title, canonical URL, omissions and only a still-readable immediately preceding paragraph for appends. No reply confirmation. Comment, reply and mention mail uses reply+<opaque-root-token>@<domain> while enabled, retaining Message-ID and References. Ignore empty replies without reopening. Forwarded replies credit the current authorized From account.
