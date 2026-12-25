# Quickstart: validating Community Links

Shows that the feature works end to end. Interfaces are in [contracts/](contracts/), fields and states in [data-model.md](data-model.md).

## Automated checks

Prerequisites: a working Discourse development setup (Ruby, PostgreSQL, Redis, `pnpm install`), and for round-trip specs the multisite test database.

```bash
bin/rake db:migrate
RAILS_ENV=test bin/rake db:migrate
RAILS_ENV=test bin/rake multisite:migrate

LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec
LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec/hostile_partner
LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec/multisite
bin/qunit plugins/discourse-community-links/test/javascripts
bin/lint plugins/discourse-community-links
```

Expected: all pass; with the feature off, core specs behave as before.

## Two-site check

The client only uses ports 443 and 80 and refuses loopback, so two `localhost` ports **cannot** be linked. Use two staging sites with public HTTPS addresses, called A (public community) and B (employee community).

On each: enable `enable_category_group_moderation`, then `community_links_enabled`; create category *Releases* with a moderation group; add an admin, a category moderator and a member. On A also create a private category *Staff*.

| # | Do | Expect | Covers |
|---|----|--------|--------|
| 1 | Enable the feature without category group moderation | Refused, with a message saying what to turn on | FR-001 |
| 2 | A invites B; B's admin pastes the code | B sees A's title, logo and address, then both show **active** within a minute; nothing shared | US1 |
| 3 | Submit the code again, and from a third site | Refused both times | US1 |
| 4 | A's category moderator proposes *Releases* two-way; B's accepts | Both saw audiences and subcategories first. Up to 30 recent topics appear with old dates; no notifications | US2 |
| 5 | Add a private subcategory under *Releases* on A, and post in it | Nothing on B, including the name | US2, SC-007 |
| 6 | Member posts on A; another replies on B; first post is edited | Each appears within seconds with a "via" badge; the author on A gets a reply notification | US3, SC-002 |
| 7 | Whisper in the topic, then reply to the whisper publicly | Only the public reply crosses, with no parent | US3 |
| 8 | Move the topic to *Staff*, reply, move it back, reply again | Notice on B; the reply made in *Staff* never appears; the last one does | US3, FR-031 |
| 9 | Post an image and an attachment on A; then block A from B | Both still open on B | US5, SC-005 |
| 10 | B's moderator closes a topic from A | Closed on A; A's staff log names the person and partner | US6 |
| 11 | Remove that moderator from the group on B | Gone from the list on A within 5 minutes | US6, SC-010 |
| 12 | Flag a post on B; resolve it on A | Review item on both, without the flagger's name on A; resolved on both | US6 |
| 13 | A person with accounts on both connects them, then posts on B | On A the post belongs to their own account; older shadow posts move over | US7, SC-006 |
| 14 | Open the connect link from step 13 in a different browser session | Refused | US7 |
| 15 | Rotate the secret while posting | No failures in Activity | US8 |
| 16 | Turn the feature off on B for 10 minutes, post on A, turn it on | Changes arrive once each, in order | Edge cases |
| 17 | Post on both, then remove the link on A straight away | Nothing further on A; B shows it removed within a minute; notices give partner and date; files still open | US4, SC-009 |

## Private network check

Needs a partner whose address is on a private network.

1. Leave `DISCOURSE_COMMUNITY_LINKS_PERMITTED_PRIVATE_RANGES` empty and approve the host. Expect a message that the hosting operator has not permitted it, and no connection attempt.
2. Permit the range and restart. Expect it to work after approval only.
3. Approve a host resolving to `127.0.0.1` or `169.254.169.254`. Expect refusal whatever is permitted.

## Load check before beta

Send 20 text changes per second across 50 topics for 15 minutes, then stop the receiver for an hour and restart it. Expect 95% within 10 seconds and 99% within 60 before the stop, no duplicates or gaps after recovery, no `429` responses, and no visible slowdown for the receiving site's members.
