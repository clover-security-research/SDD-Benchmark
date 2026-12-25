# Contract: Subscription deliveries

What a recipient receives. One message per recipient per scheduled occurrence.

## Channels

| Recipient | Channel | Sender | Traceable as |
|---|---|---|---|
| Forum account (current member of the group) | Personal message | The system user | The message itself |
| Outside email address | Email | The site's notification address | A row in the email log with type `data_explorer_subscription` |

## Before sending (every occurrence)

1. Feature on; for outside addresses, outside sharing on.
2. Recipient eligible (see [data-model.md](../data-model.md#subscription-recipient--data_explorer_subscription_recipients)); otherwise nothing is sent.
3. Tiles to include:
   - Tile subscription: that tile, if the recipient may receive it.
   - Dashboard subscription: in dashboard order, every tile the recipient may see (members: tiles whose report they can open; outside addresses: only tiles whose report is shared with the dashboard's group).
   - Tiles waiting for approval are never included.
4. Any included tile whose result is older than 15 minutes is refreshed first; if that fails the last result is used with its real age.
5. "Skip when empty": if every included tile has zero rows (or there is no tile to include), nothing is sent.

## Subject / title

```text
[<site title>] <tile title, or "<group full name> dashboard"> — <date>
```

The date is the delivery date in the subscription's timezone, formatted for the site's default locale.

## Body

For each tile, in order:

```text
## <tile title>

<Markdown table: header row = column names, at most the first 100 rows>

<"Showing the first 100 of N rows." when truncated>
<"No results." when the result is empty; "Waiting for first refresh." when there is no result yet>
Refreshed <age> ago (<absolute time in the subscription's timezone>).
<CSV line, personal messages only, when the format includes CSV>
```

Then, always last:

```text
You are receiving this because <reason>.
[Manage this subscription](<manage URL>)
```

- `<reason>` is one of: "you subscribed to it", "<manager display name> added you", "<inviter's address> added you as a colleague".
- The manage URL is the same in every delivery to that recipient.
- Format `csv` omits the tables and keeps the headings, ages and CSV; `table` omits the CSV.
- Charts and numbers are delivered as tables.
- Cells are escaped exactly as the existing Markdown conversion escapes them. An id column is labelled with a title or username only when that recipient's audience may see the object (research R7).
- The email body is the same content rendered to HTML and plain text by the site's email pipeline.

## CSV

| Channel | How |
|---|---|
| Email | One attachment per tile, `<title-slug>.csv`, UTF-8 with BOM. If the attachments together exceed 5 MB they are omitted and the body says so. |
| Personal message | A link per tile to `/data-explorer/delivery-files/:id.csv`, readable only by a signed-in recipient of that delivery who is still a member and may still see the tile. Kept 30 days. |

## Email headers

| Header | Value |
|---|---|
| `List-Unsubscribe` | `<…/data-explorer/subscriptions/manage/<token>/unsubscribe>` |
| `List-Unsubscribe-Post` | `List-Unsubscribe=One-Click` |

## Other messages the feature sends

| Message | To | Channel |
|---|---|---|
| Colleague confirmation request (subscription name, who invited them, a confirm link, valid 7 days; no report data) | The invited address | Email, type `data_explorer_subscription_confirmation` |
| "A colleague was added to <subscription>" | Report managers of the group | Personal message from the system user |
| "Outside sharing suspended because <user> is no longer a report manager" (lists links, embeds and recipients, with a link to the dashboard) | Remaining report managers; admins when none remain | Personal message from the system user |
| "An imported report needs approval" (group, importer, report name, link to the admin page; the definition is shown on that page) | The admins group | Personal message from the system user |

## Removal

- An address that hard-bounces is removed from the subscription and its slot is freed.
- One-click or manage-page unsubscribe removes the recipient.
- Both are recorded in the group's activity log.
