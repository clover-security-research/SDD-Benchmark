# Contract: Operator and user configuration

**Feature**: `001-booking-replies` | Requirements: FR-033 to FR-038, FR-040

## Environment variables

Each is added to `.env.example` (with a comment), `turbo.json` `globalEnv` and `packages/types/environment.d.ts`. All are server-side only; none has a `NEXT_PUBLIC_` form.

| Variable | Required | Meaning |
|---|---|---|
| `BOOKING_REPLY_DOMAIN` | to use the feature | Domain whose mail is routed to the instance, for example `reply.example.com`. Unset: the feature is off and booking emails are unchanged. |
| `BOOKING_REPLY_LOCAL_PART` | no | Local part before `+`. Default `reply`. Letters, digits, `.`, `-`, `_`; at most 20 characters. |
| `BOOKING_REPLY_PROVIDER` | no | `postmark`, `mailgun`, `sendgrid` or `smtp`. Selects the instructions on the admin page. Does not switch any path on or off. |
| `BOOKING_REPLY_POSTMARK_SECRET` | per path | Password for HTTP Basic on the Postmark path. |
| `BOOKING_REPLY_SENDGRID_SECRET` | per path | Password for HTTP Basic on the SendGrid path. |
| `BOOKING_REPLY_MAILGUN_SIGNING_KEY` | per path | Mailgun HTTP webhook signing key. |
| `BOOKING_REPLY_SMTP_SECRET` | per path | Shared secret of the hand-off script. |
| `BOOKING_REPLY_SMTP_AUTHSERV_ID` | for commands on the own-server path | The authserv-id the operator's mail server writes into `Authentication-Results`. Unset: messages on this path work, commands always take the one-click route. |

A credential shorter than 32 characters counts as not set. A path without a credential refuses every delivery.

## Release switch

Feature flag `booking-replies` in the `Feature` table, seeded `enabled = false`, toggled at Settings → Admin → Features like the other flags.

## Settings

| Where | Label | Field | Default |
|---|---|---|---|
| Settings → General | Let people reply to booking emails | `User.allowBookingReplies` | on |
| Event type → Advanced | Booking Replies | `EventType.bookingRepliesEnabled` | on |

Booking Replies applies to a booking only when the domain is set, the flag is on and both settings are on. The event type toggle follows the managed-event-type locking rules like its neighbours.

## Admin page

Path `/settings/admin/booking-replies`, sidebar entry under Admin. The page checks for the instance admin role in its own `page.tsx` and redirects others; its data comes from `viewer.admin.bookingReplies.overview` ([trpc.md](./trpc.md)).

Shows: reply domain and example address; current provider; for each of the four paths its endpoint URL and whether a credential is set (yes or no); setup steps for the current provider; state of the release switch; the newest 50 inbound emails; 30-day counts.

## New i18n keys

All in `packages/i18n/locales/en/common.json`: the two setting labels and descriptions, the custom reply-to hint, Conversation panel strings, relay and notice texts (see [email.md](./email.md)), admin page strings and provider instructions.
