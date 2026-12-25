# Contract: Emails and tasks

| Email | Recipient | Trigger | Content notes |
|-------|-----------|---------|---------------|
| Pack purchased | Buyer | Purchase activated (once) | Pack, sessions, expiry, manage link |
| Pack running low | Buyer | `sessionsLeft == 1` first time (`lowNoticeSentAt` set atomically) | Manage link |
| Pack expiring | Buyer | 7 days before `expiresAt`, sessions left, `expiringNoticeSentAt` unset | Manage link |
| Proof code | Address entered | `proof/request` when packs exist | 6-digit code, 10 min |
| Link recovery | Buyer | `recover` | New link |
| Inclusion request | Event type owner | Coordinator adds their event type | Approve or decline link in settings |
| Booking emails | Attendee, organizer | Pack booking | Payment block replaced by "Paid with pack: title, N left". **No manage link.** |

Manage links appear only in buyer-addressed emails (FR-030). Members, guests and organizers never receive them.

## Tasks (tasker, sync fallback)

| Task | Schedule | Behaviour |
|------|----------|-----------|
| `sessionPacks.sendEmail` | On demand | Idempotent per purchase and kind |
| `sessionPacks.reminderScan` | Daily | Marks the once-only column, then enqueues the email |
| `sessionPacks.discardPending` | Hourly | PENDING_PAYMENT older than 24h become DISCARDED |
| `sessionPacks.reconcile` | Daily | Returns orphaned USED redemptions, checks the used count equals USED rows, reconciles Stripe sessions for stuck pendings |
| `sessionPacks.purgeProofs` | Daily | Deletes expired codes |

Email failure never fails a booking or an activation. Failures are logged and retried by the tasker.
