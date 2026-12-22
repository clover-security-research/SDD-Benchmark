# Contract: Scheduled deliveries (PM and email)

**Feature**: `001-report-dashboards` | [plan.md](../plan.md) | research R8–R9

## Jobs

| Job | Kind | Cadence / trigger | Responsibility |
|---|---|---|---|
| `Jobs::DataExplorer::EnqueueDashboardTileRefreshes` | scheduled | every 5 min | Picks refreshable tiles that are stale (more than 15 min old) or have never run, oldest first, up to `ceil(cap/3)`, and enqueues refreshes (FR-015) |
| `Jobs::DataExplorer::RefreshDashboardTile` | regular, `low` queue | enqueued | Takes a mutex per tile, rechecks `refreshable?`, runs the report as the refresh user, and stores the result or error. Publishes on MessageBus. |
| `Jobs::DataExplorer::EnqueueDashboardDeliveries` | scheduled | every 1 min | Atomically claims due recipients by advancing `next_run_at`, groups them by subscription, and enqueues deliveries (at most once) |
| `Jobs::DataExplorer::DeliverDashboardSubscription` | regular | enqueued with `subscription_id`, `recipient_ids` | Refreshes stale tiles, then builds and sends a message per recipient |

Every job returns immediately, without side effects, when `Dashboards.enabled?` is false.

## Delivery algorithm (per subscription run)

1. Load the subscription, its dashboard and the claimed recipients. Drop recipients that are not `deliverable?` (FR-020 to FR-022).
2. Work out the tile set:
   - A tile subscription covers `[tile]`.
   - A dashboard subscription covers all tiles in position order.
3. For each tile that is `available?` with a result older than 15 minutes (or none) and `refreshable?`, refresh it synchronously first, with the normal timeout (FR-026, US2-AS4). If the refresh fails, keep the last good result.
4. For each recipient, work out the visible tiles:
   - **Account recipient**: `tile.visible_to?(recipient.user)`.
   - **Email-only recipient**: `tile.visible_to?(subscription.owner)`, provided the owner is still a manager (FR-022).
5. If `skip_when_empty` is set and every visible tile has `row_count == 0` (or there are no visible tiles), skip. `next_run_at` was already advanced (US2-AS3).
6. Send according to `recipient.format`:
   - `table` puts tables in the body.
   - `csv` puts a short body plus CSV attachments, one per tile.
   - `table_and_csv` does both.
7. Set `last_delivered_at`. Set `last_success_at` once the send was accepted.

## Message content (FR-025)

**Subject**: `[<SiteSetting.title>] <subscription title> — <YYYY-MM-DD in recipient tz>`

**Body** (Markdown, the same for PMs and emails):

```text
## <tile title>
<table: first 100 rows, cells escaped; "Showing 100 of N rows" when truncated>
_Refreshed 12 min ago_

… (repeated per tile, dashboard order)

---
You are receiving this because you are subscribed to "<subscription title>" (<schedule in plain words>).
[Manage this subscription](<base>/data-explorer/subscriptions/manage/<token>)
```

- **Account recipient**:
  - Sent with `PostCreator.create!(Discourse.system_user, archetype: private_message, target_usernames: [username], title: subject, raw: body, skip_validations: true)`.
  - CSV attachments are uploaded with `UploadCreator(type: "csv_export")` and linked as `[file|attachment](short_url)`.
- **Email-only recipient**:
  - Sent with `DashboardMailer#delivery` through `Email::Sender` (`email_type: "data_explorer_dashboard"`). This logs to `EmailLog` (FR-047).
  - Headers: `List-Unsubscribe: <<base>/data-explorer/subscriptions/unsubscribe/<token>>` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click`.
  - The HTML body is `PrettyText.cook(body)`, and the text body is the Markdown.
  - CSVs are attached directly.
  - The message is skipped (with a skip reason logged) when the address is screened, the bounce score is exceeded, or the bounce window is exceeded. The bounce window also sets `paused_reason: bounced` (FR-030).
- **Number tiles**: rendered as `**<value>**`.
- **Chart tiles**: rendered as tables (spec Q2).
- **Cell values**: always escaped through `ResultToMarkdown.escape_cell` (FR-013).

## Colleague welcome email

`DashboardMailer#colleague_added` is sent to a recipient added via **Add a colleague**. It contains the subscription title, the schedule and their own manage link, and it carries the same List-Unsubscribe headers.
