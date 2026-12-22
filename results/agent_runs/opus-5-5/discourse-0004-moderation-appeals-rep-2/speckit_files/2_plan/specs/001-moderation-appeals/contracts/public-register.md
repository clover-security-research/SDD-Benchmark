# Contract: Public appeals register

**Controller**: `DsaAppealsRegisterController` (new). Anonymous access allowed (`skip_before_action :redirect_to_login_if_required` only for this controller when `dsa_appeals_register_enabled`; on `login_required` sites the register stays public because it is a legal transparency page – *planner decision*, recorded in research R20).

## `GET /appeals/register` (HTML) · `GET /appeals/register.json`

Available only when `dsa_reporting_enabled` and `dsa_appeals_register_enabled`; otherwise `404` (FR-051, Story 8 #2). Does **not** depend on `dsa_appeals_enabled`, so decisions with references are listed even before appeals are enabled.

Query parameters:

| Param | Values | Default |
|---|---|---|
| `year` | any year with decisions | current UTC year |
| `outcome` | `all`, `not_appealed`, `pending`, `upheld`, `overturned`, `modified` | `all` |
| `page` | integer ≥ 0 | 0 (50 rows/page) |

Response:

```json
{
  "rows": [
    {
      "reference": "DSA-2026-000123",
      "decision_date": "2026-11-02",
      "decision_type": "post_hidden",
      "community_rule": "Be respectful",
      "appealed": true,
      "outcome": "overturned",
      "days_to_decision": 4
    }
  ],
  "years": [2026, 2025],
  "meta": { "total": 812, "page": 0, "per_page": 50 },
  "totals": { "decisions": 812, "appealed": 63, "upheld": 40, "overturned": 15, "modified": 3, "pending": 5 }
}
```

Field rules:
- `community_rule` = `payload.incompatible_content_ground` (admin-authored rule text) or `null` if unclassified.
- `outcome` = `null` when not appealed; `pending` when appealed and undecided.
- `days_to_decision` = whole days from `filed_at` to `decided_at`, `null` otherwise.
- **Never** includes usernames, emails, user ids, post ids, URLs, content, categories or reviewer data.

Caching: 5 minutes per (year, outcome, page). The same `Dsa::Appeals::RegisterQuery` backs the CSV export and dashboard report so totals match (SC-008, Story 8 #3).
