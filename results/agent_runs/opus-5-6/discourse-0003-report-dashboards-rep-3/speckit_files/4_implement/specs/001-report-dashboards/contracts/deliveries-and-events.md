# Contract: Messages, jobs, log entries and core hooks

## Deliveries

| Part | Personal message | Email |
|---|---|---|
| Subject | `[Site title] Tile or dashboard title – date` | same |
| Body | Per tile: title, age, up to 100 rows; "Showing 100 of N" | same, HTML and text |
| CSV | One upload per tile | One attachment per tile |
| Reason | "You subscribed" / "X added you" | "A report manager added this address" / "A colleague added this address" |
| Manage link | Sign-in link; real link in the notification email | Real link |
| Logged in | – | `email_logs`, type `data_explorer_dashboard` |

- One message per recipient. No other recipient is named anywhere, including headers.
- The date is in the recipient's timezone. Tiles are in dashboard order and limited to those this recipient may see at the moment of sending.
- Skip when empty applies when every included tile has zero rows. If a tile is included with no result yet, its status is shown and it does not count as empty.
- If the only remaining tiles are not `ready`, nothing is sent and the delivery is recorded as skipped.

Invitation email (type `data_explorer_dashboard_invite`): site title, that a recipient of a scheduled report suggested this address, a confirm link, the 7-day limit, and "ignore this if unexpected". No title, group, result or free text from the inviter.

## Notices to managers

A system personal message to the group's current report managers (admins if there are none), for: automatic stops of links, embeds or outside recipients, grouped per event; a colleague being added; a request being decided. Admins get one when a request is made. Tiles are named by position only.

## Jobs

| Job | Schedule | Arguments |
|---|---|---|
| `ScheduleTileRefreshes` | 1 min | – |
| `RefreshTile` | on demand, `low` | `tile_id`, `trigger` |
| `ScheduleDashboardDeliveries` | 1 min | – |
| `SendDashboardDelivery` | on demand | `delivery_id` |
| `SendDashboardInvite` | on demand | `recipient_id`; the token is generated in the job |
| `ReconcileDashboardAccess` | 10 min, and on re-enable | – |
| `CleanUpDashboardData` | daily | – |

All except `ReconcileDashboardAccess` and `CleanUpDashboardData` do nothing when either setting is off. Arguments never include tokens or addresses.

## Group activity log

Registered with `register_group_history_action`; labels under `group_histories.actions`.

| Value | Action | Value | Action |
|---|---|---|---|
| 1001 | `report_tile_added` | 1010 | `report_embed_enabled` |
| 1002 | `report_tile_removed` | 1011 | `report_embed_disabled` |
| 1003 | `report_subscription_created` | 1012 | `report_embed_reset` |
| 1004 | `report_subscription_removed` | 1013 | `report_dashboard_exported` |
| 1005 | `report_recipient_added` | 1014 | `report_dashboard_imported` |
| 1006 | `report_recipient_removed` | 1015 | `report_manager_added` |
| 1007 | `report_outside_paused` | 1016 | `report_manager_removed` |
| 1008 | `report_share_link_created` | 1017 | `report_outside_confirmed` |
| 1009 | `report_share_link_revoked` | | |

`subject` holds the reference: `tile:12`, `subscription:4`, `tile:12 link:9`, a masked address such as `p•••@e•••.org`, or, for automatic stops, `tile:12 link:9 (report_withdrawn)`. Automatic stops and actions by people without an account are by the system user. `new_value` and `prev_value` are not used, because the serializer redacts them for owners. Titles, report names and tokens are never written.

## Core additions

- `DiscourseEvent.trigger(:user_removed_as_group_owner, user, group)` from `GroupOwnerManager#remove`, after the update.
- `Plugin::Instance#register_group_history_action(name, value)`: raises on a duplicate name or value, or a value below 1001.
- `Email::Sender.new(message, type, user, attachments: [{ filename:, content: }])`: added after rendering, before `:before_email_send`. Without the argument nothing changes.
