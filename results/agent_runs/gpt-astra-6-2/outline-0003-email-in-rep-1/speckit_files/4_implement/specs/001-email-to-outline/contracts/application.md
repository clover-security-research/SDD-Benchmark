# Application contracts

## Collection RPC

Proposed JSON POST routes use the existing authenticated Koa RPC envelope, validation middleware, policies and presenters. Every call accepts `collectionId` (UUID or collection slug). Resolve it in the caller’s team and use the loaded UUID for writes and responses. Apply the same collection access rules on each call, including private and personal collections. Use Outline’s standard validation, authentication, authorization and missing-resource errors without returning any address for an inaccessible collection.

| RPC under `/api/` | Required access | Success response |
| --- | --- | --- |
| `collectionEmails.info` | Collection read | `data: {collectionId, enabled, address}` with a nullable email string. Expose the active address only while effective availability is on. |
| `collectionEmails.enable` | Collection management | Same shape. Concurrent enables return the same active address and enabling owner. |
| `collectionEmails.regenerate` | Collection management | Require current active address ID supplied as `expectedAddressId`. Atomically retire that version and issue a replacement belonging to the acting manager. Reject a stale request as a conflict and refresh the dialog. |
| `collectionEmails.disable` | Collection management | Retire the specified `expectedAddressId` and return disabled state. Repeating disable succeeds if already off. Reject attempts to disable a newer version with a stale ID. |
| `collectionEmails.deliveries` | Collection management | `data` array and standard offset/limit pagination. Include retired addresses in this collection. Filter by the 30-day cutoff before paging and order by receipt time and ID, newest first. |

Management uses the collection update policy in `server/policies/collection.ts`. Management responses and a manager’s info response also include nullable `addressId` for subsequent changes. Gate enable and regenerate on instance and workspace availability. The management log remains accessible to authorized managers during the retention period after deactivation. Retired address lookups recognize page suffixes. Guessing an address or requesting its retirement history never grants read or management access.

Each delivery row returns `receivedAt` (UTC timestamp), sender mailbox, subject, outcome, optional reason, nullable provider-reported SPF/DKIM/DMARC verdicts and an optional destination link. Render successful outcomes as **Filed** or **Added to page**. Render unknown sender, address turned off, access denied and exhausted failure distinctly. Show processing while work is pending. Render missing checks as unavailable. For a cross-collection result, check document read at presentation time before revealing its ID, link, title or other document metadata. Display the incoming message subject as such. The fallback outcome is indistinguishable from an ordinary filing.

## Workspace and collection UI

Use the shared team-preference contract and existing authenticated team update path. Expose the effective flag (cloud rollout or configured self-hosted provider and domain, plus workspace preference defaulting on). An admin toggle at **Settings → Features → Email to Outline** takes effect for intake, pending mutations and outbound Reply-To generation. Collection address generation is opt-in. Toggling the workspace preference preserves address configuration.

Extend `app/menus/CollectionMenu.tsx` and `app/scenes/Collection/components/Overview.tsx`. The header menu’s **Copy email address** and Overview footer’s **Send email to this collection** expose the same active address to readers. The **Email to collection** management dialog explains sender eligibility, delegated creation and address retirement. Provide enable, copy, regenerate, disable and **Recent messages** with keyboard-operable controls, readable state and copy feedback on mobile. Refresh stale manager state after a conflicting action. Refresh reader-facing controls after lifecycle or preference changes. Public share presenters and unauthenticated surfaces omit the address.

## Documents and assets

Created pages show the subject with original prefixes or “Untitled email”, and **Sent by <sender> via email**. History and activity identify the actual sender separately from the filing actor. Each appended section identifies its contribution so **View original message** selects the right raw MIME even when a page contains several messages. Provide a mobile-accessible action. Stable authenticated GET links for originals, files, image renditions and previews derive the document from the stored contribution/attachment relation. Re-evaluate current document read before serving every request. Stream private bytes with private, non-shared-cache responses and download original MIME as an attachment. A copied link stops serving bytes as soon as access is revoked. No durable public object URL is returned.
