# Web and Reader Contract

## Web

- Channel menu and Organization settings → Channel feeds open a shared editor. Apply the realm creation permission and accessible channel picker. Show defaults, topic placeholders, authentication controls and operator-approved company-network mode for owners and administrators. Preview shows up to three rendered items without posting. Save posts up to three.
- Channel settings → Feeds lists name, source host, topic, creator, latest status and building icon for company-network feeds. Authorized maintainers can preview edits, change settings or destination, pause, resume and delete. Live invalidation refreshes open views through the normal event dispatcher. Preserve write-only values through editing without rendering them in the form.
- **Copy feed link** is available through current message view controls, including the channel/topic menus and generic narrow controls for mentions, starred, direct/group messages and searches. Use the web app's canonical backend operators. Offer Atom and JSON Feed and a public option for eligible channel/topic views. Personal settings → Feeds resets all previous personal links with a clear description of the action.
- At GA add OPML export and import in organization settings with fallback selection and per-entry results. Guide existing RSS bot users through preview, save and validation before stopping their existing process.

## Reader HTTP

GET `/feeds/{opaque_token}` resolves without a session. The issued token fixes realm, authority, format and view. Use HTTPS links with Zulip's realm-host validation and exclude the token from application and infrastructure logs. Return 404 for unknown, altered or revoked links, realm mismatch or public views that cease to qualify. For active personal links with no visible messages, return a valid empty document. Ignore ambient session privileges.

Return Atom 1.0 as `application/atom+xml` or JSON Feed 1.1 as `application/feed+json`. Include up to 50 newest visible messages in deterministic newest-first order with stable realm/message identities, message URL, rendered HTML, sender name/avatar and UTC timestamp. Resolve the live narrow, including public eligibility or personal permissions and generation, before cache lookup and ETag comparison. Honor `If-None-Match` with 304 only when the eligible representation matches. Use private revalidation and server-side reuse for at most five minutes without extending expiry on a hit. Avoid shared intermediary caching of personal content. Render edits under the same item ID and remove deleted items by the next refresh after the reuse window.
