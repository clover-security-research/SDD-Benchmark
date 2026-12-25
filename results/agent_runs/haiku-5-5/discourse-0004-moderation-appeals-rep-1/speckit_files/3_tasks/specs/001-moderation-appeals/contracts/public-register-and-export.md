# Contract: Public register, admin export and dashboard

**Feature**: `001-moderation-appeals` | **Plan**: [../plan.md](../plan.md) | **Research**: R13, R14

All three read from one query object, `Dsa::Appeal::RegisterQuery`, so the public register and the admin CSV return the same rows for the same filter (SC-009).

## Public register

### `GET /dsa/appeals/register` (HTML) and `GET /dsa/appeals/register.json`

Anonymous and signed-in visitors. Served from cache like other anonymous pages (FR-040) through `discourse_expires_in`.

Query parameters (all optional):

| Parameter | Values | Behaviour |
|---|---|---|
| `year` | four-digit year | Rows for decisions taken in that year. Default: all years (spec Assumption, PRD open question 1). |
| `outcome` | `uphold`, `overturn`, `modify`, `not_appealed`, `pending` | Rows with that outcome. |

**200** (`register.json`)

```json
{
  "rows": [
    {
      "case_reference": "DSA-2026-000142",
      "decided_at": "2026-11-02",
      "decision_type": "suspended",
      "community_rule": "string",
      "appealed": true,
      "outcome": "overturn",
      "days_to_decision": 3
    }
  ],
  "totals": { "count": 1 }
}
```

- No usernames, no content, no notice-submitter identity (FR-039, spec Assumption).
- `community_rule` is the ground text from the statement, shown only when present.
- `days_to_decision` is whole days from `filed_at` to `decided_at`. It is null for decisions that were not appealed.
- The register is visible to anonymous visitors when `dsa_appeals_register_visibility` is `public`. When it is `staff`, the endpoint returns `404` to non-staff.

**Caching**: the response sets the anonymous cache duration through `discourse_expires_in`. The duration is set in the controller and is not user-specific, so `Cache-Control` and the anonymous cache agree for every visitor.

## Admin CSV export

### `GET /admin/dsa/appeals/export.csv?year=2026`

Admins only (FR-048). `year` is required.

**200** `Content-Type: text/csv`, `Content-Disposition: attachment; filename="dsa-appeals-2026.csv"`.

Columns, in order: `case_reference`, `decided_at`, `decision_type`, `community_rule`, `appealed`, `outcome`, `days_to_decision`. The same rows as the register for the same `year`. A trailing totals row is not included, so the file imports cleanly; the count is in the response header `X-Total-Count`.

**422** when `year` is missing or not a four-digit year.

## Admin dashboard

### `GET /admin/dsa/appeals/dashboard.json`

Admins only (FR-042).

**200**

```json
{
  "by_decision_type": [
    {
      "decision_type": "suspended",
      "filed": 12,
      "percent_overturned": 25.0,
      "median_days_to_decision": 4.5
    }
  ],
  "totals": { "filed": 40, "percent_overturned": 22.5, "median_days_to_decision": 4.0 }
}
```

- `percent_overturned` counts `overturn` outcomes over decided appeals for that type. It is `null` when there are no decided appeals.
- `median_days_to_decision` uses `percentile_cont(0.5)` over `decided_at - filed_at` in days, computed in SQL.

## Verification

- A spec compares the register rows and the CSV rows for each `year` and `outcome` filter (SC-009).
- A spec asserts that no field in the register or CSV contains a username, a notice-submitter email, or any post content (FR-039).
- A request spec asserts that an anonymous request to the register sets the anonymous cache duration (FR-040).
