# Contract: Messages, Notifications and Events

## Decision messages

The appeal paragraph, added at delivery (research R4):

> To appeal this decision, open **[Appeal this decision]({base_url}/appeals/DSA-2027-000412)** by 31 August 2027.
> Case reference: DSA-2027-000412. Case key: 7K2QF-9XW4M. Anyone with this key can join the case for you, so share it only with someone you want to represent you.

| Message | Today | Change |
|---|---|---|
| Post hidden, hidden again | System message | New paragraph; sent as system user |
| Post removed, and for responders | System message | Same. Responders get it only for their own recorded decision |
| Silenced | Message created inside the transaction | Sent after commit |
| Suspended | Email | New paragraph |
| Account deleted | Email sent inside the transaction | Sent after commit |
| Queued post rejected with revision | System message | New paragraph; sent as system user if a case exists |
| Any other recorded decision | None | Generic decision message (R5) |
| Notice outcome | None | New email to the submitter |

A notice outcome email for action taken against someone else's content links to the case but does not invite the submitter to file (FR-020).

The email-address line remains for chat decisions, unrecorded restrictions, and all decisions while appeals are off.

## Party notifications

| Event | Member | No account, or suspended |
|---|---|---|
| Reply | Notification and email (at most hourly) | Email (at most hourly), no reply text |
| Appeal filed by the other side, after which they may take part | Notification | Email |
| Representative joined | Notification and email | Email |
| Outcome | Notification and email | Email |
| Outcome took effect later than announced | Notification and email | Email |

Suspended members also get the notification in appeal mode. The author of content left up by "no action" gets nothing (FR-021).

Notification data: `{ "appeal_reference", "appeal_event", "appeal_path" }`. No staff names or IDs. Emails come from the site's address, with no reply-by-email address.

## Reviewer notifications

`appeal_review` notifications go to: the eligible team when a case is filed or rerouted; the assignee on a party reply; the appeals group on a recommendation; the team on failed application; admins when no one is eligible.

## Internal events

| `DiscourseEvent` | Arguments | When |
|---|---|---|
| `:appeal_filed` | `appeal` | After commit |
| `:appeal_decided` | `appeal` | After commit |
| `:appeal_outcome_applied` | `appeal` | After the change commits |

None is sent to outgoing webhooks. `:notification_created` skips both new notification types when emitting webhooks.
