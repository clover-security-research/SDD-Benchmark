# Contract: Configuration

## Environment variables

Added to `.env.example` and `turbo.json`. API v2 sends booking emails too, so it needs the same `BOOKING_REPLIES_DOMAIN`.

| Variable | Purpose |
|---|---|
| `BOOKING_REPLIES_DOMAIN` | Inbound domain. Unset means the feature is off for the instance |
| `BOOKING_REPLIES_PROVIDER` | `postmark`, `mailgun`, `sendgrid` or `mail-server`. Chooses which instructions the admin page shows first; does **not** open or close endpoints |
| `INBOUND_EMAIL_POSTMARK_CREDENTIALS` | `user:password` list |
| `INBOUND_EMAIL_MAILGUN_SIGNING_KEYS` | signing key list |
| `INBOUND_EMAIL_SENDGRID_PUBLIC_KEYS` | public key list |
| `INBOUND_EMAIL_MAIL_SERVER_SECRETS` | secret list, at least 32 characters each |

- Lists are comma-separated and every entry is accepted. To rotate: add the new value, switch the sender, remove the old value.
- An empty variable closes that method.
- An invalid entry (too short, or a domain equal to that of `EMAIL_FROM`) is ignored and shown as a warning on the admin page, without its value.

## Feature flag

`booking-replies` in the `Feature` table, off by default. On globally for everyone, or per user through `UserFeatures` during the rollout.

## User-facing settings

| Setting | Where | Stored in |
|---|---|---|
| **Let people reply to booking emails** | Settings → General | `User.allowBookingReplies` via `viewer.me.updateProfile` |
| **Booking Replies** | Event type → Advanced | `EventType.bookingRepliesEnabled` via the event type update |

The event type setting is locked for children of managed event types like its neighbours. It is disabled, with an explanation, while a custom reply-to address is set. Both settings are hidden while the feature is unavailable to the user.

## Scheduled jobs

| Path | Schedule | Purpose |
|---|---|---|
| `/api/tasks/cron` (existing) | every minute | Processes inbound email |
| `/api/cron/inbound-emails-cleanup` (new) | daily | Retention |
