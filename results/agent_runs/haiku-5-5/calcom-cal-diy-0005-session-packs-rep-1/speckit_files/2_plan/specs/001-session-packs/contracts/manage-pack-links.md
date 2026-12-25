# Contract: Manage pack links and emails

**Feature**: 001-session-packs

## Manage link

- URL: `/packs/manage/{token}` on the web app. Route file: `apps/web/app/(use-page-wrapper)/packs/manage/[token]/page.tsx`.
- Token: at least 32 random bytes, base64url. Only its SHA-256 hash is stored (R-8).
- The permission check lives in `page.tsx`, not `layout.tsx` (CLAUDE.md). The page resolves the token through `publicViewer.sessionPacks.manageByToken`. An invalid token renders not-found.
- Not indexed: `robots` meta set to `noindex`.
- The token appears only in the "Pack purchased" email, sent to the buyer (FR-013). It is never included in pack-running-low or pack-expiring emails sent to anyone other than the buyer, and never in member-facing content (FR-031).

## Emails

| Email | Recipient | Trigger | Contains manage link | Notes |
|---|---|---|---|---|
| Pack purchased | Buyer | Purchase becomes ACTIVE | Yes | Pack title, session count, expiry, manage link |
| Pack running low | Buyer | Balance reaches 1 | Yes | Sent once per purchase (FR-036) |
| Pack expiring | Buyer | 7 days before expiry, sessions remain | Yes | Sent once per purchase (FR-036) |
| Booking confirmation (existing) | Client | Pack booking created | Yes, via "Paid with pack" block linking to manage page | FR-020, FR-037 |

Members receive no pack emails in this release (FR-031). Booking confirmation to a member uses the existing booking email, with the "Paid with pack" block linking to the buyer's manage page only if the member is the buyer. For members the block shows the pack title and balance without a link.

Email templates live in `packages/emails/src/templates/`. Strings go in `packages/i18n/locales/en/common.json`.
