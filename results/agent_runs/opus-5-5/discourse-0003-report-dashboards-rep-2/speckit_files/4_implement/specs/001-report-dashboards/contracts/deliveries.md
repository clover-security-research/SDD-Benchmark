# Contract: Subscription Deliveries

## Channels

| Recipient | Channel | Sender | Trace (FR-047) | Related-object filtering (FR-015) |
|---|---|---|---|---|
| Account (`user_id`) | PM | `Discourse.system_user` | PM topic, `DashboardDelivery.topic_id` | `recipient.guardian` |
| Email-only (`email`) | Email via `DashboardMailer` + `Email::Sender` (`email_type: data_explorer_dashboard_delivery`) | site notification email | `EmailLog`, `DashboardDelivery.email_log_id` | anonymous `Guardian.new` |

## Content (both channels)

- **Subject / PM title**: `[<site title>] <dashboard or tile title> — <date>`. A dashboard subscription uses "<group full name or name> dashboard". The date is `YYYY-MM-DD` in the recipient's effective timezone.
- **Body** (one section per tile, in dashboard order for dashboard subscriptions):
  - `## <tile title>`, then "Refreshed N min ago". If the last refresh failed, the note reads "Last refresh failed. Showing results from N min ago."
  - A table with at most 100 rows. When more exist, it ends with "Showing 100 of N rows." Bar and line charts are rendered as tables (clarification 2). A Number tile is rendered as a one-cell table.
  - Tiles that are not `ok` are omitted from the body with no detail. A tile still waiting for its first refresh is replaced by the note "<title>: waiting for first refresh" (edge case).
- **CSV**: included when the format is `csv` or `table_and_csv`, as one file per tile, `<tile-slug>-<date>.csv`, with all stored rows. A PM attaches it as an upload (`UploadCreator`, `type: "csv_export"`). An email attaches it inline.
- **Format `csv` only**: the body lists tile titles and refresh ages without tables.
- **Footer**: "You're receiving this because you're subscribed to <title>." followed by **Manage this subscription** → `<base_url>/data-explorer/subscriptions/manage/<key>`. The URL is identical in every delivery to this recipient (FR-023).
- **Escaping**: table cells go through `ResultToMarkdown.escape_cell` for PMs and ERB escaping for email HTML. The email text part is plain text.

## Confirmation email (email-only recipients)

- Subject: `[<site title>] Confirm you want to receive "<title>"`.
- Body: who added the address (the manager's username, or "a colleague"), the subscription title and schedule, and a **Review and confirm** link to the manage page. It contains **no report data** (FR-018).
- It is sent once per recipient and is not re-sent automatically.

## Decision order per due recipient

1. The feature is off, so nothing is sent and the job exits.
2. The recipient is paused or unconfirmed, so it is not selected.
3. The recipient is ineligible (see data-model.md "Delivery eligibility"). The delivery is recorded as `skipped` with a reason.
4. Tiles are resolved with `TileAuthority`. Tiles that are `ok` and whose stored result is older than 15 minutes are refreshed inline first (FR-020).
5. When `skip_when_empty` is on and every included tile has 0 rows, the delivery is recorded as `skipped/empty` (US2-3).
6. Otherwise the delivery is sent and recorded as `sent`, and `last_delivered_at` is set.

`next_delivery_at` has already been advanced before step 3, so failures are never retried into duplicate sends.
