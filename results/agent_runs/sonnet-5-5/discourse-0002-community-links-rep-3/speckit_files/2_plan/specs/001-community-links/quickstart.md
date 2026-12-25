# Quickstart: validating Community Links

## Prerequisites

- Dev environment (`bin/rails`, `bin/rspec`, `bin/qunit` available).
- Plugin enabled: `community_links_enabled` is true, and `enable_category_group_moderation` is on.

## Automated validation

```bash
bin/rspec plugins/discourse-community-links/spec
bin/qunit plugins/discourse-community-links/test
bin/lint --fix plugins/discourse-community-links
```

Expected: all green. The request specs stand up two sites (A and B) with stubbed HTTP between them, so they cover the scenarios below.

## Manual scenarios (two local sites, e.g. via multisite or two dev instances)

1. **Link (US1)**: On A, Admin → Community links → Invite; copy the code. On B, paste it, check the partner details, confirm. Both list the link as active and show no secret. A second use of the same code is refused.
2. **Bridge (US2)**: As a category moderator on A, propose a two-way bridge, then accept on B. The most recent 30 topics are copied.
3. **Mirror (US3)**: Create a topic on A, reply on B, edit on A, close on B, move on A. Both sides stay identical, with "via" badges and no echo.
4. **Identity (US4)**: A remote author appears as `name.handle`. With matching on and verified addresses, a matched non-staff user is credited instead.
5. **Moderation (US5)**: Flag a mirrored post. Review items exist on both sides and resolve together.
6. **Media (US6)**: Mirror an image. Stop the partner. The local copy renders. An unapproved private host is not fetched.
7. **Unlink (US7)**: Remove the link with queued deliveries. Nothing crosses afterwards, and the "shared until" notice shows.
8. **Audit (US8)**: The staff action log shows each admin action, and the activity page shows counts, failures and latency.

Traceability: the scenarios reference [data-model.md](data-model.md), [contracts/partner-protocol.md](contracts/partner-protocol.md) and [contracts/admin-api.md](contracts/admin-api.md).
