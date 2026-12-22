# Contract: Routes, UI surfaces, emails and scheduled jobs

## Pages (App Router)

Permission checks are done in `page.tsx`, never in `layout.tsx`. Every page returns `notFound()` when the `session-packs` flag is off.

| URL | File | Access | Content |
|---|---|---|---|
| `/packs` | `apps/web/app/(use-page-wrapper)/(main-nav)/packs/page.tsx` → `apps/web/modules/session-packs/views/packs-listing-view.tsx` | Signed in. With no pack-capable payment app, shows an empty state "A payment app is required" linking to `/apps/categories/payment` (acceptance 1.5), plus the Approvals tab if the user has requests | Tabs: My packs, Approvals. Pack list with sessions, price, sold count and status. Create button |
| `/packs/[id]` | `…/packs/[id]/page.tsx` → `pack-editor-view.tsx` | Owner (service check) | Form for FR-002 fields. **Valid for** picker (search plus a grouped list with an "Awaiting approval" badge). Publish, duplicate, archive and delete actions. Copy-link to the sales page |
| `/packs/[id]/holders` | `…/packs/[id]/holders/page.tsx` → `pack-holders-view.tsx` | Owner | Data table (`packages/features/data-table`) of purchases. Row sheet with members, sessions and history. Actions: add holder, close, adjust sessions (note required), activate flagged |
| `/packs/approvals` | `…/packs/approvals/page.tsx` → `pack-approvals-view.tsx` | Signed in | Requests for the user's event types. Approve, decline or withdraw |
| `/{user}/packs/{slug}` | `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx` → `apps/web/modules/session-packs/views/pack-sales-view.tsx` | Public | FR-007 content. Name and email form, then `startCheckout`, then a redirect to the provider. Shows "This pack is not available" when it is not sellable |
| `/{user}/packs/{slug}/purchased?purchase={uid}` | `…/[slug]/purchased/page.tsx` | Public | Server calls `confirmPurchase`. Shows the confirmation on `ACTIVE`, or "Waiting for payment confirmation" (client polls `confirmPurchase` every 3 s for up to 2 min) on `PENDING_PAYMENT`. Grants nothing by itself (acceptance 1.4) |
| `/{user}/packs/embed` | `[user]/packs/embed/page.tsx` | Public | Compatibility route that renders the existing event-type embed for slug `packs` (R14) |
| `/{user}?tab=packs` | Existing `users-public-view.tsx` | Public | The "Packs" tab appears when the user has ≥ 1 sellable pack (FR-007). It lists pack cards linking to the sales pages. Data is added in `server/lib/[user]/getServerSideProps.ts` |
| `/pack-manage/{code}` | `apps/web/app/(booking-page-wrapper)/pack-manage/[code]/page.tsx` → `pack-manage-view.tsx` | Anyone with the code (rate limited) | FR-013 content. Add or remove members. **Book with this pack** links to the covered event types, carrying a purchase-scoped token (R7, R15). Response sets `Referrer-Policy: no-referrer` and `robots: noindex` |

**Navigation**
- Add an item named `session-packs` (href `/packs`, icon `package`) to `apps/web/modules/shell/navigation/Navigation.tsx`.
- The flag hides it automatically through `useShouldDisplayNavigationItem`.
- It is also hidden unless `sessionPacks.access` reports `canCreatePacks || pendingApprovalCount > 0`.
- The badge shows `pendingApprovalCount`.

## Booker panel

**Component**: `apps/web/modules/bookings/components/SessionPackPanel.tsx`, rendered in `BookEventForm.tsx` above the submit button.

**Hidden when**: the Booker runs inside the platform atom, the flag is off, or `isEventTypeCovered` is false.

| State | UI |
|---|---|
| Not verified | Link "Have a session pack? Use it". Clicking it calls `viewer.auth.sendVerifyEmailCode` and opens `VerifyCodeDialog`. Nothing about packs for that email is shown |
| Verified, no eligible packs | "No packs for this email cover this event." The normal flow continues |
| Verified, eligible packs | List: title, owner name, "{used} of {total} used / {left} left", "valid until {date}", upcoming sessions (booking links only for the verified attendee's own bookings). Checkbox "Use a session from this pack", pre-checked for the earliest expiry. Price is hidden in `event-meta/Details.tsx`. Button label is `book_with_pack`. Recurring count capped at sessions left |
| Unticked | Normal price, payment and button |

**Store additions** (`packages/features/bookings/Booker/store.ts`):

```ts
sessionPack: {
  email: string | null;
  accessToken: string | null; // also mirrored to sessionStorage key "cal.sessionPackToken"
  packs: SessionPackForBookerDto[];
  selectedPurchaseUid: string | null;
};
setSessionPack(partial): void;
```

**Mutation mapping**: `booking-to-mutation-input-mapper.tsx` adds `sessionPack: { purchaseUid, accessToken }` when `selectedPurchaseUid` is set.

**Success page and emails**: covered by [booking-integration.md § 4 and § 6](./booking-integration.md).

## Emails

Every subject and body string is translatable (FR-039).

| Template | Recipient | Trigger | Key content |
|---|---|---|---|
| `SessionPackPurchasedEmail` | Buyer | Activation (checkout or manual) | Pack title, owner, sessions, expiry, covered event types, **Manage pack** link (decrypted from `manageCodeEncrypted` server-side) |
| `SessionPackRunningLowEmail` | Buyer | Remaining sessions first reach 1 (`runningLowNotifiedAt` null) | Title, "1 session left", expiry, link to the sales page to buy again |
| `SessionPackExpiringEmail` | Buyer | Tasker task at `expiresAt − 7 d` when `ACTIVE`, sessions remain and not already sent | Title, sessions left, expiry date |
| `SessionPackCoverageRequestEmail` | Event type host, or team admins | A `PENDING` coverage row is created | Pack owner, pack title, event type, link to `/packs/approvals` |
| Booking emails (existing) | Attendees and organizer | Existing triggers | "Paid with {title} · {n} left" block instead of price (booking-integration § 4) |

## Scheduled jobs

| Job | Mechanism | Schedule | Behaviour |
|---|---|---|---|
| `sessionPackExpiringNotice` | Tasker task (`packages/features/tasker/tasks/sessionPackExpiringNotice.ts`). Payload `{ purchaseUid }` | `scheduledAt = expiresAt − 7 d`, `referenceUid = purchaseUid` | Re-checks the conditions, sends once, then stamps `expiringNotifiedAt` |
| `sessionPackPendingLapse` | Tasker task. Payload `{ purchaseUid }` | `createdAt + 24 h` | Makes one last provider check. If still not paid, `PENDING_PAYMENT` becomes `LAPSED` (audited) |
| Session packs maintenance | `apps/web/app/api/cron/session-packs/route.ts` (`CRON_API_KEY`, `defaultResponderForAppDir`), plus `.github/workflows/cron-session-packs.yml` | Every 5 min | Three sweeps in order, each batched to 500 rows and idempotent: (1) release `RESERVED` past `reservedUntil`; (2) return `USED` redemptions matching the return rule; (3) reconcile `PENDING_PAYMENT` purchases younger than 24 h that have an `externalPaymentId`. Returns counts as JSON |

Payload schemas are Zod-validated and registered in `tasker.ts` `TaskPayloads` and `tasks/index.ts`.
