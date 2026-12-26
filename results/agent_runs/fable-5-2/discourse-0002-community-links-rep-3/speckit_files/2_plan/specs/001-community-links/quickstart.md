# Quickstart: validating Community Links

How to prove the feature works end to end. Interfaces: [contracts/site-to-site.md](./contracts/site-to-site.md), [contracts/local-api.md](./contracts/local-api.md). Entities: [data-model.md](./data-model.md).

## Prerequisites

- A working Discourse development environment for this repository (PostgreSQL, Redis, `bundle install`, `pnpm install`).
- Plugin present at `plugins/discourse-community-links` and migrated: `bin/rake db:migrate` (and `RAILS_ENV=test bin/rake db:migrate`).
- For the manual two-site run: two sites that can reach each other over HTTPS with valid certificates (two development machines behind TLS-terminating tunnels, or two staging sites). Private-network pairs additionally need `DISCOURSE_COMMUNITY_LINKS_ALLOW_PRIVATE_NETWORK_PARTNERS=true` on both.

## Automated checks

```bash
bin/rspec plugins/discourse-community-links/spec                    # everything
bin/rspec plugins/discourse-community-links/spec/lib/partner_http_spec.rb   # outbound safety table (SC-006)
bin/rspec plugins/discourse-community-links/spec/requests/inbound    # acceptance rules (SC-004, SC-005, SC-007)
bin/rspec plugins/discourse-community-links/spec/integration         # two sites in one process
bin/rspec plugins/discourse-community-links/spec/system              # admin, bridge and match UI
bin/qunit plugins/discourse-community-links/test/javascripts
bin/lint --fix --recent
```

Expected: all green. The table-driven specs enumerate every refusal case, so "100%" in SC-005/SC-006 means every row passes.

## Manual scenarios (two sites, A and B)

On both: enable `enable_category_group_moderation`, then `community_links_enabled`.

1. **Link (US1)** — On A: Admin → Plugins → Community links → *Invite a community*; enter B's address, name and handle; copy the code (shown once; reload and confirm it is gone). On B: *Accept an invitation*; enter A's address and the code; check title/logo/address; confirm. **Expect**: both lists show the link as active within a few seconds; the secret appears nowhere in the UI, network responses or logs. Re-use the code → refused, A unchanged.
2. **Bridge (US2)** — On A, as a category group moderator: category settings → Community links → pick the link, a partner category, direction two-way; read the confirmation; propose. On B, as that category's moderator: accept. **Expect**: up to 30 recent topics appear on each side; admins on both get a notice; a user who does not moderate the category gets `403` from the same endpoints.
3. **Conversation (US3)** — Create a topic on A; reply on B; edit the first post on A. **Expect**: same posts, order and text on both within 10 s; author on B is `<username>.<handle>` with the partner badge; a whisper and a small-action post on A never reach B.
4. **Scope** — Move the topic on A to a staff-only category. **Expect**: mover is told sharing stopped; replies on either side no longer cross; moving it back resumes.
5. **Attachments (US4)** — Reply on A with an image and a file. **Expect**: B shows local copies. Stop A; they still load on B. Oversized or disallowed file → post arrives with the original link and an entry on B's activity page.
6. **Identity (US5)** — Use the same verified email on A and B. Post from A. **Expect**: on B the post is under the partner identity and the local user gets one prompt; after confirming, past and new posts are under the local account with the "via" badge; declining never re-prompts.
7. **Moderation (US6)** — Close and pin the topic on B as B's category moderator; flag a mirrored post on A and resolve it on B. **Expect**: status matches on A with the partner moderator named in the staff log; review items exist on both and settle together; no user penalty crosses.
8. **Pause / rotate / remove (US7)** — Pause, post on both, resume → held changes arrive. Rotate the secret (default, then immediate). Remove the link on A, post on both. **Expect**: nothing crosses after removal; both sites show "This conversation was shared with … until <date>"; the partner-moderators group no longer moderates the category.
9. **Oversight (US8)** — **Expect**: link list, activity page and staff action log reflect everything done above.

## Negative probes (run against B with a valid link to A)

Use the signing spec helper (or a small script holding A's link secret in a test environment) to send requests B must refuse with `{"status":"refused"}` and no local change:

- a delivery naming a topic on B that was never mirrored on that bridge, a topic on another bridge, and a personal message;
- a delivery for a paused bridge, a removed link, and one with `occurred_at` 8 days old or in the future;
- a replayed delivery id;
- `post.edited` for a post written on B;
- an upload URL on a host not accepted for the link; an accepted host that redirects to `http://169.254.169.254/`; an announced host resolving to `10.0.0.5` without admin approval;
- an author marked `moderator: true` acting on an unmirrored topic; an author with a `match` value for a local admin who has not confirmed.
