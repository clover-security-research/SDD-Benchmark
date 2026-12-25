# Contract: Digest email and unsubscribe

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

## Sending

- Task: `plane/bgtasks/dashboard_digest_task.py`.
  - `dispatch_due_dashboard_digests()`: runs every minute from Celery beat. Selects active digests with `next_run_at <= now`, enqueues `send_dashboard_digest(digest_id, trigger="scheduled")`, and advances `next_run_at` in the digest's timezone.
  - `send_dashboard_digest(digest_id, trigger)`: builds the owner-view snapshot (D12), renders the email once, then sends one `EmailMultiAlternatives` per recipient so each gets an individual unsubscribe link (FR-028).
- Target: within 2 minutes of the scheduled time for 99% of sends (FR-029, SC-003).
- Manual send: `POST .../send-now/` enqueues the same task with `trigger="manual"` (FR-027, US3-4).
- Recipients: active workspace members (removed members skipped) and external addresses (max 20). Owner-view numbers are the same for every recipient (FR-026).
- Log: one `DashboardDigestSend` row per send with `digest_id`, `trigger`, and `recipient_count` (FR-042). Status is `partial` when some recipients fail.
- A bounced external address does not stop the others and is not removed automatically (Assumption 15).
- Owner unavailable (Assumption 8): the send is skipped, and workspace admins get a notification.

## Content

Subject: the digest subject, prefixed with the workspace digest sender name when set.

Body (HTML and plain-text alternative):

1. Dashboard name, description, and the send time in the digest timezone.
2. For each widget, in layout order:
   - A picture of the widget, rendered in the **light theme** (Assumption 2).
   - The headline numbers inline as text (for accessibility and clients that block images).
   - For Table widgets, a note that a CSV is attached.
   - For External metric widgets, the last good value and unit, with a warning line when the last fetch failed. The excerpt is never included (FR-023).
3. A link to open the dashboard for members (signed in). External recipients see the link text but it opens the public page only if public access is on.
4. Footer: the recipient-specific unsubscribe link.

Attachments: one CSV per Table widget, named `{dashboard-slug}-{widget-title-slug}.csv`. Contents: work items behind the table, including titles and assignee names (FR-021, Assumption 13). This is the one place where titles reach external recipients, and it is a privacy review item.

## Unsubscribe

- URL: `https://{app-host}/api/dashboards/digests/unsubscribe/{unsubscribe_token}/`.
- Method: `GET` shows a confirmation page; `POST` performs the unsubscribe. Both work without sign-in (FR-028).
- Effect: sets `DashboardDigestRecipient.unsubscribed_at` for that one recipient on that one digest. Other recipients and digests are unaffected (US3-5, Assumption 14).
- Response is the same for valid and unknown tokens, so tokens cannot be probed.
- Member recipients use the same link; signing in is not needed.

## Limits

- Up to 5 digests per dashboard, 20 external addresses per digest (FR-024).
- Digest send history retained for 90 days (Assumption 21).
