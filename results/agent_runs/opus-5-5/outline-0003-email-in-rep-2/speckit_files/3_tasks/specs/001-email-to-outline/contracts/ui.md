# Contract: User Interface

**Feature**: `001-email-to-outline` | Research: R21 | API: [api.md](./api.md)

All visibility is driven by server policies; the client never infers permissions. UI strings use US English, full sentences, smart quotes, and are extracted automatically (no manual translation entries).

| Surface | File(s) | Visible when | Behaviour |
|---|---|---|---|
| Collection menu → **Copy email address** | `app/actions/definitions/collections.tsx`, `app/menus/CollectionMenu.tsx` | `readEmailAddress` and an active address exists | Copies `address`, toast "Email address copied" |
| Collection menu → **Email to collection…** | same + `app/components/CollectionEmailDialog.tsx` | `manageEmailAddress` | Opens dialog |
| Email to collection dialog | `app/components/CollectionEmailDialog.tsx` | `manageEmailAddress` | Off: explanation + **Turn on email**. On: address with copy button, text "Anyone who can see this collection can send email here.", **Regenerate address** (confirmation: "The current address will stop working immediately."), **Turn off email**, tab/section **Recent messages** |
| Recent messages | `app/components/CollectionEmailDialog/RecentMessages.tsx` using `app/components/Table.tsx` | `manageEmailAddress` | Columns: Time, Sender, Subject, Outcome, Mail checks (SPF/DKIM/DMARC badges), Page link. Paginated via `InboundMessagesStore.fetchPage` |
| Overview footer "Send email to this collection" | `app/scenes/Collection/components/Overview.tsx` | `readEmailAddress` and an active address exists | Address + copy button |
| Document meta "Sent by <name> via email" | `app/components/DocumentMeta.tsx` | Document has a `created` email source | Name links to the user |
| Document menu **View original message** | `app/menus/DocumentMenu.tsx` / `app/actions/definitions/documents.tsx` | `readEmailSources` and ≥ 1 source with `hasOriginal` | One source → download via `documents.email_original`; several → submenu by date and subject |
| Confirmation page | `app/scenes/EmailConfirm.tsx`, route `/email/confirm/:id` in `app/routes/authenticated.tsx` | Signed in | Shows subject, time, target; **Add to Outline** button calls `inboundMessages.confirm`; states: confirmed, expired/used, not available |
| Settings → General → Features → **Email to Outline** | `app/scenes/Settings/Details.tsx` | `manageEmailIn` on team | Switch saving `TeamPreference.EmailIn` |

**Stores and models** (MobX, `app/stores/`, `app/models/`): `CollectionEmailAddress` + `CollectionEmailAddressesStore` (`fetchForCollection`, `create`, `regenerate`, `delete`, keyed by `collectionId` in an `observable.map`), `InboundMessage` + `InboundMessagesStore` (paginated, per collection), `DocumentEmailSource` loaded with `KeyedCoalescedFetch` per document id.

**Accessibility**: dialog uses existing `Dialog` primitives with labelled buttons; copy buttons have `aria-label`; outcome badges include text, not color only; the table uses semantic header cells.
