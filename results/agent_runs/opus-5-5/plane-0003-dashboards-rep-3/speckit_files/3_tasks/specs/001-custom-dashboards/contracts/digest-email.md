# Contract: Digest email

**Feature**: `001-custom-dashboards` | Requirements: FR-029–FR-037, SC-006

Sent by Celery task `plane.bgtasks.workspace_dashboard_digest_task.send_digest` using the instance
email configuration (`get_email_configuration()`), template
`apps/api/templates/emails/dashboards/digest.html` (+ plain-text alternative generated with
`generate_plain_text_from_html`).

## Envelope

| Header | Value |
|---|---|
| `From` | `"{digest_sender_name or workspace name} via Plane" <EMAIL_FROM>` (display name sanitised; address never changes) |
| `To` | exactly one recipient per message (no CC/BCC lists — recipients never see each other) |
| `Subject` | digest `subject` (CR/LF stripped) |
| `List-Unsubscribe` | `<{API_BASE}/api/public/dashboard-digests/unsubscribe/{token}/>, <{SPACE_BASE}/dashboards/unsubscribe/{token}>` |
| `List-Unsubscribe-Post` | `List-Unsubscribe=One-Click` |
| `Auto-Submitted` | `auto-generated` |

## Body (`multipart/mixed` → `multipart/alternative` → `multipart/related`)

- Header: dashboard name, snapshot time in the digest timezone, link "Open in Plane" to
  `/{slug}/dashboards/{id}` (recipients without access see the standard not-found page).
- For each widget in layout order (top-to-bottom, left-to-right):
  - Title.
  - Inline PNG (`cid:widget-{n}`), light theme, 1200 px wide at 2× (FR-030).
  - Key numbers as text: Number widgets → value + unit; Bar/Pie → top 5 categories with counts;
    Line → last value; Table → row count; External → value + unit (no URL, no error) (FR-031).
- Footer: "You receive this because {author display name} added you", personal unsubscribe link.

## Attachments

- One CSV per Table widget: `{widget-title-slug}.csv`, the table's configured columns, ≤ 50 rows
  (FR-030). Values are prefixed to neutralise spreadsheet formula injection (`=`, `+`, `-`, `@`,
  tab, CR) using the existing `apps/api/plane/utils/csv_utils.py` helpers.

## Content scope

One snapshot per send, shared by all recipients: owner's scope ∩ author's project memberships,
dashboard saved filters, audience `digest` (FR-031). Recipients never get per-recipient data.

## Send record

One `WorkspaceDashboardDigestSend` per run (`trigger`, `scheduled_for`, `recipient_count`,
`failed_count`, `outcome`) (FR-037).
