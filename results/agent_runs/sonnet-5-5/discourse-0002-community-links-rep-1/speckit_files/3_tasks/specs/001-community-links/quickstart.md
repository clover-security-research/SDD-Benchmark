# Quickstart: validating Community Links

Contracts: [partner-protocol](contracts/partner-protocol.md), [admin-api](contracts/admin-api.md). Entities: [data-model](data-model.md).

## Prerequisites
- Dev environment per repo docs; `LOAD_PLUGINS=1`.
- Two local Discourse instances ("A" and "B") with distinct hostnames/ports (use the second via a separate database `RAILS_DB=…`), or the automated specs below.

## Automated validation
```bash
bin/rspec plugins/discourse-community-links/spec
bin/qunit plugins/discourse-community-links/test
LOAD_PLUGINS=1 bin/rspec spec/lib/final_destination   # core SSRF helper
bin/lint --fix <changed files>
```
Expected: all green; partner traffic in specs uses signed fixtures against the real controllers.

## Manual two-site scenario
1. On A and B enable `enable_category_group_moderation`, then `community_links_enabled`. Verify enabling without the first is refused (US7).
2. A: Admin → Community links → Invite B → copy code. B: paste code, review A's title/logo/address, confirm. Both lists show *active* (US1). Reuse the code → rejected; wait/force expiry → rejected.
3. B (private network): approve A's host explicitly for the link; verify an unapproved private host is refused for uploads (US5).
4. A: create bridge from a category to a B-offered category (two-way); B manager accepts. Verify backfill of recent topics (US2).
5. Post, reply, edit, close, delete/recover on each side; compare both sites after queues drain (SC-004). Check the "via" badge and placeholder/matched attribution (US3).
6. Make a partner author a moderator → membership of `<slug>-partner-mods`; flag a post and resolve it on one side (US4).
7. Rotate the secret; confirm old secret works for 24 h only (US1 #4).
8. Remove the link: no further deliveries either way, notices on both sides, placeholder users cannot reply (US6).
9. Check the staff action log and the activity page (US7).

## Expected outcomes
Each step matches the acceptance scenarios in [spec.md](spec.md); failures appear in the activity page with reasons.
