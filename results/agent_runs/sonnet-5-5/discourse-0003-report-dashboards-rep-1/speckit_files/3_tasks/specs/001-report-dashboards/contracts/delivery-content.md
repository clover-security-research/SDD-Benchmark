# Contract: delivery content (PM and email)

Built once by `Dashboards::DeliveryContent` for a (subscription, audience) pair so PM and email carry identical content (FR-019, FR-025).

- **Subject / PM title**: `[<site title>] <dashboard title or tile title> — <date>` where the dashboard title is the group's full name plus "dashboard", and `<date>` is the recipient's local date in `YYYY-MM-DD`.
- **Body, per tile in dashboard order** (dashboard subscriptions) or the single tile:
  1. Heading with tile title.
  2. Table of at most the first 100 rows. Charts and numbers render as tables (FR-023). Related-object cells: account recipients get the member-visible rendering; email-only recipients get public-only text (FR-050).
  3. `Refreshed N min ago` (relative to send time), plus a "this result was truncated" line when `truncated`.
  4. Tiles that are locked, inactive or never refreshed are omitted for that recipient; never-refreshed tiles produce a "no data yet" line in dashboard subscriptions and are skipped in single-tile ones.
- **Attachment**: CSV per tile (`<tile-title>.csv`) when format is `csv` or `table_and_csv`; format `csv` sends only the attachment plus the footer.
- **Footer**: `Manage this subscription: <base url>/dashboard-subscriptions/manage/<token>`. Byte-identical across all deliveries to a recipient and for PM vs email.
- **Skip rules**: skip when `skip_when_empty` and every included tile has zero rows; skip when the recipient is paused, no longer entitled (checked per tile at send time), or the subscription is inactive. Stale tiles (>15 min) are refreshed first (FR-020); if the refresh fails the last good result is used with its true age.
- **Sender**: system user for PMs; site `notification_email` sender for email, logged in `EmailLog` with `email_type: "dashboard_subscription"`.
- **Escaping**: all user-controlled strings (titles, cell values) are escaped for the target format; markdown tables use the existing `ResultToMarkdown` escaping; HTML email uses Rails' escaping.
