# Contract: Public appeals register

- `GET /appeals/register` (HTML shell) and `GET /appeals/register.json?year=&outcome=&page=` — anonymous, anon-cached; 404 when `dsa_appeals_register_enabled` or appeals are off.
- Row: `{reference, decision_date, decision_type, community_rule, appealed, outcome, days_to_decision}`. Not-appealable (chat) decisions show `appealed: false` with a not-appealable marker. No usernames, content, ids of people.
- Filters: `year` (all years available via `years` list in payload), `outcome` (upheld, overturned, modified, pending, not_appealed).
- CSV export (admin) mirrors these columns exactly.
