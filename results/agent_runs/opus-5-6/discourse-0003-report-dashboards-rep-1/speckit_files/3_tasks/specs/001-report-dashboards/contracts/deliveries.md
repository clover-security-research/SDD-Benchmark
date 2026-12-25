# Contract: Deliveries and jobs

## Message content

Subject or PM title: `[<site title>] <dashboard or tile title> — <date>`. The date is the occurrence's local date in the recipient's locale (site default for email-only). The dashboard title is "`<group full name or name>` dashboard".

For each eligible tile, in dashboard order:

1. Title.
2. Table of up to 100 rows, if the format includes a table. A line says when there are more. Number and chart tiles are tables too.
3. "Refreshed …" with the stored time, and "couldn't refresh" when the last attempt failed.
4. One CSV attachment per tile, if the format includes CSV.

Then: tiles left out because they have no result yet (title only, if the recipient is eligible for them), the reason for receipt, and **Manage this subscription**.

- Ineligible tiles are left out without mention.
- Nothing is sent when no tile is eligible, or when *Skip when empty* is on and every eligible tile has zero rows. A tile without a result is not treated as empty; if no tile has a result, nothing is sent.
- PMs have one recipient. Emails have one `To` address, no `Cc` or `Bcc`, and name no other recipient.
- The invitation email says that a recipient of the report suggested them, and gives the title and schedule. It names nobody and contains no report data.

Email types in the email log: `report_dashboard_delivery` and `report_dashboard_invitation`.

## Eligibility order in the delivery job

1. Claim the delivery row; stop if it is not `pending`.
2. Feature on, recipient `active`, not more than 6 hours late.
3. Refresh tiles older than 15 minutes.
4. Load the recipient, subscription and tiles again and apply `deliverable?`. This happens after the refresh, immediately before building the message (FR-024).
5. Build and send. Record `sent` with the post or email log id.

If `disable_emails` blocks the message, the delivery is recorded as `skipped` with `email_disabled`.

## Jobs

| Job | When | Work |
|---|---|---|
| `Jobs::EnqueueReportTileRefreshes` | Every 5 minutes | Claims due tiles within the cap |
| `Jobs::RefreshReportTile` | On demand | Low priority when scheduled, normal for new tiles, **Refresh now** and report edits |
| `Jobs::EnqueueReportDeliveries` | Every minute | Records due deliveries; re-enqueues lost ones |
| `Jobs::SendReportDelivery` | On demand | The steps above |
| `Jobs::SendReportInvitation` | On demand | Checks the invitation is still open, then sends |
| `Jobs::CleanUpReportDashboards` | Daily | See [cleanup](../data-model.md#cleanup) |

All stop at once when the feature is off. Job arguments are ids only, never secrets or results.

## Schedule calculation

| Frequency | Local dates |
|---|---|
| `daily` | Every day |
| `weekdays` | Monday to Friday, in any locale |
| `weekly` | The chosen weekday |
| `monthly` | The 1st |

- A new or resumed recipient's first delivery is the next occurrence after now.
- Skipped local time: first valid instant after the gap. Repeated local time: first occurrence.
- After a change of time, the next occurrence is after now and on a local date without a delivery row.

## Group log actions

`report_tile_created`, `report_tile_removed`, `report_subscription_created`, `report_subscription_removed`, `report_subscription_changed_by_recipient`, `report_share_link_created`, `report_share_link_revoked`, `report_embed_enabled`, `report_embed_disabled`, `report_manager_added`, `report_manager_removed`, `report_dashboard_imported`, `report_import_approved`, `report_import_rejected`.
