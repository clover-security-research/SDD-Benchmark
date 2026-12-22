# Contract: Web client UI

All email UI is hidden when `team.inboundEmailAvailable` is false (US6-1). Strings are wrapped with `t()`; translations are extracted automatically.

| Surface | Location | Visible to | Behaviour |
|---|---|---|---|
| **Email to collection** menu item | `app/menus/CollectionMenu.tsx` via new actions in `app/actions/definitions/collections.tsx` | Managers (`policy.update`) | Opens `CollectionEmailDialog` |
| **Copy email address** menu item | same | Users who can read the collection and an address exists | Copies `address`; toast "Email address copied" |
| `CollectionEmailDialog` | `app/scenes/Collection/components/CollectionEmailDialog.tsx` | Managers | Switch "Email to collection" on/off (`emailAddresses.create` / `.delete`), address with copy button, help text "Anyone who can see this collection can send email here", **Regenerate address** (confirm dialog), owner name, warning banner when `ownerNeedsReplacement` ("This address needs a new owner. Regenerate it to become the owner."), **Recent messages** tab |
| Recent messages | `app/scenes/Collection/components/InboundEmailLog.tsx` | Managers | Paginated table: time, sender, subject, outcome label, SPF/DKIM/DMARC badges, page link when present |
| Overview footer | `app/scenes/Collection/components/Overview.tsx` | Readers when an address exists | "Send email to this collection: <address>" with copy button |
| Page header | `app/scenes/Document/components/DocumentMeta.tsx` | Page readers | "Sent by {{ name }} via email" and **View original message** (opens `/api/attachments.redirect?id=<originalAttachmentId>` in a new tab) |
| Workspace toggle | `app/scenes/Settings/Details.tsx`, new "Features" section | Admins | Switch "Email to Outline" (`TeamPreference.EmailIn`), trusted relay domains input (`TeamPreference.EmailTrustedRelays`) |

**State**: new MobX model `app/models/CollectionEmailAddress.ts` and store `app/stores/CollectionEmailAddressesStore.ts` (keyed by `collectionId`, fetch deduplicated with `KeyedCoalescedFetch`), `app/models/InboundEmail.ts` plus a paginated store `InboundEmailsStore`. The collection menu reads only a narrow `useComputed` value (address exists) to avoid re-rendering on unrelated store changes.

**Accessibility**: switch and buttons have labels; table uses semantic `<table>` with headers; badges have text, not color alone.
