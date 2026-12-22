# Contract: Public register, CSV export and dashboard

All row data comes from a single query object, `Dsa::AppealsRegisterQuery`, so the register and the export have identical rows (US7).

## Row shape

| Field | JSON key | CSV header | Source |
|---|---|---|---|
| Reference | `reference` | `reference` | `statement.case_reference` |
| Decision date | `decided_at` (ISO date) | `decision_date` | `statement.created_at::date` |
| Decision type | `decision_type` | `decision_type` | enum key (`post_hidden`, …); localised label in UI |
| Community rule | `community_rule` | `community_rule` | `payload->>'incompatible_content_ground'` or null |
| Appealed | `appealed` (bool) | `appealed` | case exists and `status <> not_appealed` |
| Outcome | `outcome` | `outcome` | `upheld|overturned|modified|null` |
| Days to decision | `days_to_decision` (int) | `days_to_decision` | `ceil((decided_at - filed_at)/1 day)` or null |

The register is **forbidden** from containing usernames, emails, post content, topic titles, URLs or links to content (FR-043). A serializer spec asserts the exact key set.

Only statements with a `case_reference` are listed. Order is `created_at DESC`.

## GET `/appeals/register` (HTML) · `/appeals/register.json`

Controller `DsaAppealsRegisterController#index`. It is anonymous and skips the login-required and profile-required redirects. It returns 404 unless `dsa_reporting_enabled && dsa_appeals_enabled && dsa_appeals_register_enabled`.

Query: `year` (integer, default all years), `outcome` (`upheld|overturned|modified|not_appealed|pending`), `page` (50 per page).

```json
{
  "rows": [ { "reference": "DSA-2027-000042", "decided_at": "2027-02-10", "decision_type": "suspended", "community_rule": "Be respectful", "appealed": true, "outcome": "overturned", "days_to_decision": 3 } ],
  "years": [2027, 2026],
  "meta": { "total": 120, "page": 0, "per_page": 50 }
}
```

`years` lists every year that has a statement, for the filter (spec open question 1: all years).

## CSV export (FR-044)

- Entity: `dsa_appeals_register` in `Jobs::ExportCsvFile` (`dsa_appeals_register_export`, with `HEADER_ATTRS_FOR["dsa_appeals_register"]` set to the CSV headers above).
- Trigger: the existing `POST /export_csv/export_entity.json` with `{ entity: "dsa_appeals_register", args: { year: 2027 } }`.
- Permission: `Guardian#can_export_entity?` allows this entity for **admins only**. Others get 403.
- Delivery: the existing export flow, which sends a system PM with a download link to the admin.
- UI: an "Export transparency CSV" button with a year select on the admin appeals settings page and on the register page when the viewer is an admin.

## Dashboard report (FR-045)

- `Reports::DsaAppeals` concern providing `report_dsa_appeals(report)`, registered on `Report`.
- `type: "dsa_appeals"`, `modes: [:table]`, filters by the report's date range on `filed_at`.
- Columns: decision type (localised), appeals filed, % overturned (overturned / decided), median days to decision (`percentile_cont(0.5) WITHIN GROUP (ORDER BY decided_at - filed_at)`).
- Added to the `moderation_and_security` list in `frontend/discourse/admin/components/admin-reports.gjs`, and shown on the moderation dashboard only when appeals are enabled.
