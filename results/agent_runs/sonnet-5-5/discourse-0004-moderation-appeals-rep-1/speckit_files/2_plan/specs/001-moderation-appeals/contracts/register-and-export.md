# Contract: Public register, export and admin totals

## Public register
`GET /dsa/appeals-register` (HTML shell) and `GET /dsa/appeals-register.json?year=&outcome=&page=`
- Anonymous access; 404 when `dsa_appeals_register_enabled` is off (or appeals/reporting off).
- Row fields only: `reference, decision_date, decision_type, community_rule, appealed (bool), outcome (null|upheld|overturned|modified), days_to_decision (null until decided)`.
- Covers all years; `year` and `outcome` filters; paginated; no usernames, emails, content, or party/reviewer data. Chat and non-appealable decisions excluded.

## Admin export and totals
- `GET /admin/dsa/appeals/export.csv?year=` admin only (403 otherwise); same columns as the register, streamed.
- `GET /admin/dsa/appeals/totals.json?year=` → per decision type: `filed`, `overturned_share`, `median_days_to_decision`; plus overall.

## Settings (admin only)
`dsa_appeals_enabled`, `dsa_appeals_group`, `dsa_appeals_category_moderators`, `dsa_appeal_window_days` (≥180), `dsa_appeals_register_enabled`, `dsa_dispute_settlement_links` (list, empty by default; shown on case page when non-empty).
