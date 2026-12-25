# Contract: Digest email and unsubscribe

**Feature**: `001-workspace-dashboards` | **Sender**: `dashboard_digest_task` (Celery) | **Template dir**: `apps/api/templates/emails/dashboards/`

## Message structure

One email per recipient (FR-030). Recipients never see each other's address.

| Part | Content |
|---|---|
| `From` | `"{digest_sender_name or workspace name}" <configured sender address>` (spec Assumptions) |
| `To` | one recipient |
| `Subject` | the digest subject (≤ 255 characters) |
| `text/plain` body | dashboard name, `as_of` time, one line per widget with its numbers (for example "Open items: 412"), a link to the dashboard for members (not for external recipients), the unsubscribe URL |
| `text/html` body | same content, plus one light-theme PNG per Plane-data widget (Number, Bar, Line, Pie/Donut). Table widgets show their row count and say "CSV attached" |
| Attachments | one CSV per Table widget, named `{dashboard-slug}-{table-title-slug}-{YYYYMMDD}.csv` |

**Picture rules (FR-028)**
- Light theme always, regardless of owner theme (spec Assumptions).
- Each image has alt text equal to the widget title and its key number.
- Images are inline `cid:` attachments, not remote links, so they render without network access from the recipient's client.

**CSV rules (FR-015, FR-029)**
- Columns: `id`, `title`, `state`, `assignee`, `due_date`.
- Built from the owner's view, so it may list work items from projects the external recipient cannot open. This is the risk recorded in research.md R-9 and it is kept as the spec requires. The fallback (drop CSVs for external recipients) is one function in `csv_export.py`.

**Snapshot rule (FR-029)**: All recipients of one scheduled send receive the same snapshot, computed once per digest run.

## Unsubscribe link

- Format: `https://{space-host}/digests/unsubscribe/{token}`
- Token: `django.core.signing` value, salt `dashboards.digest.unsubscribe`, payload `{digest_id, recipient_id}`. It carries no email address.
- `GET` shows a confirmation page. `POST` sets `DashboardDigestRecipient.unsubscribed_at` on that recipient row only (FR-032; SC-011).
- Response to an invalid or foreign token: generic "link not valid" page, with no information about the digest.
- The link is present in every digest email, including those to external recipients (FR-032).
- An unsubscribed recipient is skipped by later sends of that digest only. Other recipients and other digests are unaffected (US4 scenario 8).

## Sending rules

| Trigger | When | Recorded as |
|---|---|---|
| `scheduled` | `next_run_at` ≤ now, checked every minute | `DashboardDigestDelivery.trigger = scheduled` |
| `manual` | owner or editor presses Send now | `trigger = manual`, `triggered_by` set |

- Scheduled sends must reach recipients within 2 minutes of `next_run_at` (FR-030, SC-004).
- A bounced or refused recipient does not stop others. Refusal sets `bounced_at` and increments `failed_count` (US4 edge case).
- Daylight-saving rules: the digest is sent once, at the first instant at or after the scheduled local time that exists on that day (spec edge case). A repeated local time is sent once.
- Digest count per dashboard ≤ 5; external recipients per digest ≤ 20 (checked at save time).

## Send-now preview

An editor who adds themselves as a recipient receives the same email as everyone else, including their unsubscribe link (FR-031).

## Example (plain text part)

```text
Subject: Weekly EMEA Ops status

EMEA Ops
As of 2026-12-28 08:00 Europe/Warsaw

Open items: 412
By state: Todo 120 · In progress 53 · Done 239
Overdue (table): 37 rows — see attached CSV

Unsubscribe from this digest: https://space.example.com/digests/unsubscribe/<token>
```

## Failure behaviors

| Case | Behavior |
|---|---|
| Recipient mailbox refuses | Recorded against the delivery; others still sent; owner sees it in deliveries (contracts/app-api.md) |
| Rendering a PNG fails | Send continues with the text summary and a note "chart image unavailable"; the failure is logged and counted in metrics |
| Dashboard deleted before send | Digest stopped; no email sent (FR-010) |
| Owner removed from workspace | Digest continues under the admin to whom ownership passed (spec Assumptions) |
