# Contract: Pages, Routes and Jobs

## New pages

| Path | Access | Behaviour |
|---|---|---|
| `/settings/my-account/assistants` | Signed in | My assistants, pending invitations, People I assist, Join with a code, Assistant activity |
| `/assistant-inbox` | Active delegation | Requests and Calendar tabs. Without a delegation shows no booking data |
| `/assistant-invite/[token]` | Public | Shows principal and level. Accept needs sign-in and a press. Offers sign-in or sign-up, returning here; if sign-up is disabled, says to ask the admin |
| `/assistant-action/[token]` | Public | See below |
| `/assistant-access-ended` | Signed in | Clears the acting claim, explains, links to own bookings |
| `/settings/admin/assistant-access` | Admin | Instance settings |

Both token pages send `Cache-Control: no-store`, `Referrer-Policy: no-referrer` and `noindex`, and load no
third-party scripts.

## Action links

**GET `/assistant-action/[token]`** never changes anything. It shows the principal, event type, time and one button
for the link's own action. If the link no longer works it says so, and shows the booking's status only if the
delegation is still active.

**POST `/api/assistant-action/[token]`**, no session:

| Result | Status |
|---|---|
| Done | 200 `{ status }` |
| Already decided, cancelled or started | 409 `{ currentStatus }` |
| Unknown token, delegation ended, or feature off | 410, identical in all cases |

The token is the only credential. The action and booking come from the stored link, never the request. No session
is created.

## Changed routes

| Route | Change |
|---|---|
| `POST /api/cancel` | Ignores `cancelledBy` unless it is an attendee on the booking. Signed-in assistants with a delegation are attributed |
| `POST /api/book/event`, `/recurring-event` | Same rule for `rescheduledBy` |
| `GET /api/link` | Unchanged |

Request schemas do not change, so existing callers keep working.

## Jobs

| Job | Trigger | Authentication |
|---|---|---|
| `GET /api/cron/assistant-digest` | Every 15 minutes (`vercel.json` and a workflow file) | `CRON_API_KEY` or `CRON_SECRET`, as in existing jobs |
| `assistantChatDelivery` task | Existing `/api/tasks/cron` | Payload is `{ deliveryId, attempt }` only |

The digest job also expires invitations, reconciles locked accounts and deletes old links, throttles and events.
