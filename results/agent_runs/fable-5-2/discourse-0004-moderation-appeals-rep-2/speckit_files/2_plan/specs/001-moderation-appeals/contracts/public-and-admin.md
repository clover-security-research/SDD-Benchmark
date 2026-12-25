# Contract: Public register, export, dashboard, sign-in and messages

## Public register

### `GET /appeals/register` (HTML) · `GET /appeals/register.json`

Available when `Dsa::Appeals.active?` and `dsa_appeals_register_enabled`; otherwise `404`. Follows the site's sign-in requirement. Anonymous responses are cacheable like other anonymous pages.

Query: `year` (integer), `outcome` (`upheld`, `overturned`, `modified`, `pending`, `not_appealed`), `offset`.

```json
{
  "entries": [
    {
      "reference": "DSA-2026-000123",
      "decided_on": "2026-11-02",
      "decision_type": "post_hidden",
      "community_rule": "…",
      "appealed": true,
      "outcome": "overturned",
      "days_to_decision": 4
    }
  ],
  "years": [2026, 2027],
  "meta": { "total": 240, "load_more": "/appeals/register.json?year=2026&offset=50" }
}
```

These seven fields are the whole row. `community_rule` is the rule's ground text; `days_to_decision` counts from filing to the appeal decision. No ids other than the reference.

## Admin export

`POST /export_csv/export_entity` with `entity=dsa_appeals_register` and optional `args[year]`.

- Admins only (`403` for everyone else, including moderators).
- Columns, in order: `reference, decided_on, decision_type, community_rule, appealed, outcome, days_to_decision`; built from the same query as the register.
- Cells beginning with `=`, `+`, `-`, `@`, tab or carriage return are prefixed with `'`.
- Delivered and logged the way existing entity exports are (`entity_export` staff action).

## Admin dashboard report

Report `dsa_appeals` (`/admin/reports/dsa_appeals`), admins only, date range filter. Table by decision type: appeals filed, share overturned, median days to decision. Listed with the moderation reports.

## Admin notice

Problem check `dsa_appeals_not_enabled`: shown when `dsa_reporting_enabled`, `dsa_moderation_appeal_email` is set and `dsa_appeals_enabled` is off. The message links to the setting.

## Sign-in for suspended members

No new endpoint. Existing sign-in endpoints change only in the suspended branch:

| Condition | Result |
|---|---|
| Suspended, appeals active, open appeal or decision inside its window, all other sign-in checks passed | Session created; JSON sign-in responses carry `{ "appeal_mode": true, "redirect_to": "/appeals" }`; redirect-based sign-ins (social, DiscourseConnect, email link) redirect to `/appeals` |
| Suspended, otherwise | Today's response, byte for byte |
| Second factor, activation, approval, screened IP or credential failure | Today's response; evaluated before the suspended branch grants anything |

While in appeal mode, any request outside `Dsa::Appeals::` party controllers: HTML `GET` → `302 /appeals`; anything else → `403`. `GET /session/current.json` → `404` (no current user). API keys and user API keys of a suspended account → `403` as today.

## Decision messages

When appeals are active and the message belongs to a decision with a case of an appealable type, the appended paragraph changes from the appeal-email line to:

> Case reference: DSA-2026-000123. You can appeal this decision until 1 May 2027: <base URL>/appeals/DSA-2026-000123

Applies to: post hidden, post removed, silenced, suspended (system messages and the suspension email), account deleted (email) and the new notice outcome email. All other cases keep the current line. The URL grants nothing.

## Notifications and emails to parties

| Event | Member party | Party without an account |
|---|---|---|
| Team reply | `dsa_appeal_update` notification | Email, at most one per hour, link to the case page, unsubscribe link |
| Outcome | Notification with outcome and reason ("Your appeal was successful" for overturn) | Email with outcome and reason |
| Named as representative | — | Invitation email with the reference |
| Code requested | — | Code email (only to associated addresses) |

Sender name is the team name. No message quotes another party's text or names staff. Emails use the party's stored locale, else the site default.

## Staff action log entries

| Action | Recorded |
|---|---|
| `dsa_appeal_decided` | Acting reviewer, case reference, outcome |
| `dsa_appeal_outcome_applied` | Case reference, what was changed or left unchanged |
| `dsa_appeal_reassigned` | Acting user, case reference, from, to |
