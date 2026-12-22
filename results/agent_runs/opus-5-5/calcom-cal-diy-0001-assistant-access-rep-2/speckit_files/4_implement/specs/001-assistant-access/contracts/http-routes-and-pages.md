# Contract: Pages, HTTP routes, cron and emails

## New pages (App Router, `apps/web/app/(use-page-wrapper)/...`)

Each `page.tsx` performs its own checks (flag, session, and the acting-as state where relevant), following the repository rule "permission checks in page.tsx, never layout.tsx". View components live in `apps/web/modules/assistant-access/`.

| Route | Who | Behaviour |
|-------|-----|-----------|
| `/settings/my-account/assistants` | any signed-in user (not while acting) | Two sections. The first is "My assistants" (principal), with an invite form, active, awaiting-approval and pending lists, and a link to activity. The second is "People I assist", with per-principal preferences, Leave, and "Join with a code" (FR-015, FR-016). It returns 404 when the flag is off. |
| `/settings/my-account/assistants/activity` | principal | Assistant activity for the last 90 days (FR-041). |
| `/assistant-invite/[token]` | anyone | Signed-out visitors are redirected to `/auth/login?callbackUrl=/assistant-invite/<token>` (FR-009). Signed-in users see a preview with a "Join" button, and the outcome: active or awaiting approval. Expired invitations show "expired" and unknown ones "not available". When the flag is off the page shows "not available". The page and its `previewInvitation` response send `Referrer-Policy: no-referrer`. |
| `/assistant-inbox` | users with ≥1 ACTIVE delegation as assistant | The inbox list with filters and inline actions (FR-019 to FR-022). A per-principal Calendar tab (week view) opens at `/assistant-inbox/calendar/[principalId]` (FR-029). Without a delegation, the page redirects to `/bookings/upcoming`, so the page refuses such users (Story 2, scenario 1). |
| `/assistant/decide/[bookingUid]?action=accept\|decline` | an assistant meeting FR-020 | The confirmation step for chat and digest links (FR-038). Signed-out visitors go to login and return here afterwards. A booking that has already been handled shows its current status. |
| `/settings/admin/assistant-access` | instance admin | Maximum level, cap and internal chat-host allowlist (FR-003, FR-004). The admin layout already restricts this area to ADMIN, and the page re-checks the role. |

## Navigation and shell changes

- Sidebar (`apps/web/modules/shell/navigation/Navigation.tsx`): an "Assistant inbox" item is shown when `flag && hasActivePrincipals`. When acting, items outside the level are hidden (FR-025), and "Apps" and "More" are hidden at every level.
- User dropdown (`apps/web/modules/shell/user-dropdown/UserDropdown.tsx`): an "Act as" submenu lists exactly the active principals (FR-023, Story 4, scenario 1), plus "Switch back" while acting.
- Banner (`apps/web/modules/shell/banners/LayoutBanner.tsx` plus a new `ActingAsBanner.tsx`): "Acting as {name} · {level} · Switch back", always visible while acting.
- Settings nav (`SettingsLayoutAppDirClient.tsx`): an "Assistants" entry under my-account.

## Existing routes changed

| Route | Change |
|-------|--------|
| `apps/web/app/api/cancel/route.ts` | Uses `resolveActingAsForRoute({ area: "bookings" })` and passes the acting context to `handleCancelBooking` for attribution. |
| `apps/web/pages/api/book/event.ts` (reschedule) and `apps/web/lib/reschedule/[uid]/getServerSideProps.ts` | An assistant passing the FR-020 check (or acting as the principal at the bookings level) is treated as host. `rescheduledBy` is the assistant's email, and the audit context is assistant. |
| `apps/web/app/api/availability/calendar/route.ts` | Uses the acting-aware path at the `event_types` area (conflict calendars at Full). |
| `apps/web/proxy.ts` | The matcher is extended. When `cal.acting-as` is present, any page path outside the union allowlist redirects to `/bookings/upcoming`. No database access. |
| `apps/web/app/api/verify-booking-token/route.ts` | **Unchanged.** Chat and digest never link here (FR-038). |

## Cron

| Route | Schedule (`apps/web/vercel.json`) | Auth | Work |
|-------|-------------------------------|------|------|
| `apps/web/app/api/cron/assistant-digest/route.ts` | `*/15 * * * *` | `CRON_API_KEY` / `Bearer CRON_SECRET` (existing pattern) | 1. Enqueue an `assistantDigest` task for assistants at local `[07:00, 07:15)`, with `referenceUid = digest:<assistantId>:<localDate>`. 2. Sweep expired invitations (→ EXPIRED) and join codes older than 24 h (→ NULL). 3. Prune `AssistantAccessEvent` rows older than 180 days. |

Self-hosters without Vercel cron must call this route from an external scheduler, the same as the existing cron routes. The quickstart documents this.

## Tasker tasks (legacy DB tasker, `packages/features/tasker/tasks/`)

| Type | Payload | Handler |
|------|---------|---------|
| `assistantChatDelivery` | `{ delegationId, bookingUid, event, attempt }` | `assistant-access/chatDelivery.ts`. Re-checks eligibility, then calls `safeOutboundPost`. On failure with `attempt < 4`, it enqueues the next attempt at +1, +3 or +6 minutes. Every attempt records its status. |
| `assistantDigest` | `{ assistantId, localDate }` | `assistant-access/digest.ts`. Re-checks eligibility, builds the per-principal items, and sends `AssistantDigestEmail` if there is anything to report. |

## Emails (`packages/emails`)

| Class / template | To | Trigger | Key content |
|------------------|----|---------|-------------|
| `AssistantInvitationEmail` | invited email | invite, resend, reject-rotation | Principal name, level, label, link `/assistant-invite/<token>`, expiry date. **No join code** (FR-006). |
| `AssistantActivatedEmail` | principal | → ACTIVE | "<Assistant> is now your assistant (<Level>)" (FR-014) |
| `AssistantRemovedEmail` | assistant | principal removes | Principal name (FR-018) |
| `AssistantLeftEmail` | principal | assistant leaves | Assistant name (FR-018) |
| `AssistantDigestEmail` | assistant | digest task | Per principal: pending requests (with Accept/Decline linking to `/assistant/decide/...`, and Reschedule/Cancel linking to the existing manage pages) and today's bookings (FR-037, FR-039) |

Existing attendee and organizer templates gain the optional "on behalf of" line when `calEvent.actedOnBehalfOf` is set (FR-022). All strings are translation keys in `packages/i18n/locales/en/common.json`, and the recipient's locale is used (FR-040, FR-043).
