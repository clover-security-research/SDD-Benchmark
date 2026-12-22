# Contract: Digest Email

This contract covers the digest emails produced by `apps/api/plane/bgtasks/dashboard_digest_task.py` with the template `apps/api/templates/emails/dashboards/digest.html` (plus a plain-text alternative).

## Envelope

| Header | Value |
|---|---|
| From | `"{digest_sender_name or instance EMAIL_FROM display name}" <{instance EMAIL_FROM address}>`. Only the display name changes (FR-034) |
| To | exactly **one** recipient per message (FR-031) |
| Subject | `Digest.subject` (CR/LF rejected on save) |
| List-Unsubscribe | `<https://{web/space host}/dashboards/unsubscribe/{token}>, <https://{api host}/api/public/dashboard-digests/unsubscribe/{token}/>` |
| List-Unsubscribe-Post | `List-Unsubscribe=One-Click` |
| Auto-Submitted | `auto-generated` |

## Body

The body is built from one snapshot per send. The snapshot uses the owner's view and the saved filters (FR-029). A preview uses the requester's view instead.

The HTML body contains, in order:

1. The dashboard name and the date range of the saved filters, as a human-readable string.
2. For each widget, in layout order (top-to-bottom, then left-to-right):
   - **Plane-data chart widgets**: an inline PNG (`cid:widget-{n}`, matplotlib, light theme) followed by key numbers as text (total, plus the top 5 groups with values).
   - **Number**: the value as large text, with no image needed.
   - **Table**:
     - Member recipients see "N work items – see attached `{title}.csv`".
     - External recipients see "N work items" only. No titles, ids or attachment.
   - **External**: value + unit, a sparkline PNG if enabled, and "Data may be out of date" if stale. Error details are never included.
3. A footer containing:
   - "You receive this because {owner display name} added you to this digest."
   - The personal unsubscribe link.
   - A link to open the dashboard in Plane. It is shown to member recipients only; external recipients see no app link.

## Attachments

| Recipient kind | Attachments |
|---|---|
| member | one CSV per Table widget: `ID,Title,State,Assignees,Due date`, formula-sanitised, rows from the snapshot (owner's view) |
| external | none |

## Content prohibitions (tested)

- External messages never contain work-item titles, work-item identifiers or other recipients' addresses.
- No message contains another recipient's unsubscribe token.
- No message contains external-source URLs, header names or values, JSON paths, or error excerpts.

## Logging

Each send writes one `DashboardDigestSend` row with:

- `trigger` = `scheduled | manual | preview`
- `recipient_count` = messages handed to SMTP
- `status`

Each recipient's `last_delivery_status` and `last_error` are updated (FR-042, research R-21).
