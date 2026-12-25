# Quickstart: Community Links Validation

**Feature**: `001-community-links` | **Plan**: [plan.md](./plan.md) | **Contracts**: [partner-protocol](./contracts/partner-protocol.md), [admin-api](./contracts/admin-api.md)

This guide proves the feature works end to end between two sites. It is a run guide, not an implementation guide. Implementation detail lives in `tasks.md` and the plan.

## Prerequisites

- Two local Discourse development instances, **site A** and **site B**, on different ports or hostnames that both resolve from the other. Each must be reachable at its base address from the other.
- Both sites with category group moderation enabled (`enable_category_group_moderation`), because the plugin cannot be enabled without it (FR-049).
- The plugin checked out at `plugins/discourse-community-links`, with migrations applied on both sites.
- A site administrator account on each site and a category on each site that a moderator group manages.
- For the private-network scenario: a partner address that resolves only to a private IP, listed in the test environment's allowed hosts only for that link (not in the global allowlist, FR-038).

## Setup commands

```bash
# Run from the repository root
bin/rake db:migrate
RAILS_ENV=development bin/rails runner 'SiteSetting.community_links_enabled = true'
```

Run the above on each site. Confirm the switch is off before running the setup, and on after, to see the effect of the master switch (FR-048).

## Automated checks

```bash
bin/rspec plugins/discourse-community-links/spec
bin/rspec spec/lib/final_destination                 # scoped allowance (R-02)
bin/qunit plugins/discourse-community-links/test
bin/lint --fix --recent                              # once, before handing off
```

Expected: all specs and tests pass. The SSRF specs must show that a private address is reachable only for the link's own host and announced file hosts, and that a different private host is still refused.

## Scenario 1: Link two communities (User Story 1)

1. On **A**, as administrator, invite site **B** with display name "Site B". Expected: a code is shown once; link is `pending`; code expires in 7 days.
2. On **B**, as administrator, paste the code. Expected: preview shows A's title, logo and address and asks for confirmation. Nothing is stored yet.
3. On **B**, confirm. Expected: both sites show the link as `active` with the partner title and address. No secret is shown anywhere.
4. Reuse the same code on **B**. Expected: refused with "already used"; no second link.
5. Create a second invite, let it expire (or set the expiry in the test environment), and try to accept. Expected: refused with "expired".
6. Set the limit to 1 (`community_links_max_links`), then try a second invite. Expected: refused, and the message names the limit.
7. As a non-administrator, try to invite or remove. Expected: `403`.

## Scenario 2: Bridge a category (User Story 2)

1. On **A**, as a bridge manager of "Support", open the category's bridge panel. Choose site B, pick "Support" from B's publicly visible categories, keep `two_way`, and propose. Expected: the bridge shows as `proposed` on both sides; nothing is copied yet.
2. Try to propose from a user who is not a bridge manager. Expected: refused.
3. On **B**, as a bridge manager of the partner category, accept. Expected: both sides `active`; the 30 most recent topics with all posts appear on the other side in the chosen direction, including closed topics.
4. Set `community_links_backfill_topic_count` to `0`, create another bridge, accept it. Expected: no initial copy; live changes still mirror.
5. Create a subcategory under the bridged category on A. Post in it. Expected: B creates the matching subcategory on first use.
6. Propose a second bridge that would cover an already-mirrored topic. Expected: that topic is not mirrored through the second bridge.

## Scenario 3: One conversation in two places (User Story 3)

1. On **A**, post a new topic in the bridged category. Expected: it appears on **B** within 30 seconds, with a remote-author badge naming A's community.
2. On **B**, reply. Expected: the reply appears in the same topic on **A**; the original author gets the normal reply notification.
3. On **A**, edit the first post (title, body, tags). Expected: the edit appears on **B**.
4. On **A**, close, pin, unlist and archive the topic in turn. Expected: the same state on **B**.
5. On **A**, delete a post, then recover it. Expected: the same on **B**.
6. On **A**, move the topic to another category inside the bridged tree, then reply from **B**. Expected: the reply lands in the same topic, wherever it now sits.
7. On **A**, move the topic out of the bridged tree. Expected: the conversation stays one conversation; no new copy is created on either side.
8. On **A**, create a whisper, a hidden post and a small-action post; send a private message. Expected: none of them reach **B**.
9. Check the order and content of posts on both sites. Expected: identical (SC-002).

## Scenario 4: Identity (User Story 4)

1. Post from a user who has no account on **B**. Expected: B shows a remote-author profile with name and avatar, a "Member of [partner title]" card linking home, and no password login.
2. Try to log in as that remote author on **B**. Expected: refused.
3. Post again from the same person. Expected: the same profile is reused; no duplicate.
4. Create a user on **B** with the same primary email as a user on **A**. Post from the A user. Expected: B credits the post to the existing B account, with the badge, and no remote-author profile is created.
5. Use a different primary email on B. Expected: a remote-author profile is used.
6. Check logs and the activity page for the email address and the fingerprint. Expected: neither appears.

## Scenario 5: Partner moderators (User Story 5)

1. On **A**, as a moderator of the bridged category, close a mirrored topic. Expected: closed on **B** too, and the action appears in B's staff action log with the partner context.
2. Delete a spam post on A. Expected: deleted on B; recoverable from either side.
3. Flag a post on **B**. Expected: a review item appears on both sites.
4. Resolve the review item on **A**. Expected: resolved on **B**.
5. Mark a partner user as a moderator on A and post. Expected: the matching local account on B gets moderation rights for that category only. Unmark them and post. Expected: rights removed.

## Scenario 6: Images and attachments (User Story 6)

1. On **A**, post a topic with an image and an attachment under 25 MB. Expected: both display on **B**, and the post refers to B's local copy.
2. Post a file over the limit. Expected: the post still arrives, the original link is kept, and the failure is listed on the activity page.
3. Post a file linked from a host that is neither A's address nor an announced file host. Expected: it is not fetched.
4. Make **A** unreachable (stop its server). Expected: the copied images still display on **B** (SC-004).
5. Change A's announced file host, and post a file from the new host. Expected: it is fetched without re-creating the link.

## Scenario 7: Pause, unlink, stop (User Story 7)

1. Pause the bridge. Make changes on both sites. Expected: nothing crosses.
2. Resume. Expected: queued changes arrive in order.
3. Pause for more than 7 days (simulate with a past `paused_at`), resume. Expected: changes older than 7 days are dropped and the administrator is told.
4. Remove the link on **A**. Expected: all bridges stop; no new changes cross; B is told through a signed notice and marks its bridges removed.
5. On **B**, view mirrored topics. Expected: readable; read-only for remote authors; notice names the partner and the removal date.
6. Send a delivery queued before removal, within 72 hours. Expected: applied. Send one queued after removal. Expected: refused.

## Scenario 8: Admin visibility (User Story 8)

1. Open the link list. Expected: partner title, address, status, bridge count and last delivery in each direction. No secret.
2. Rotate the secret. Expected: deliveries signed with the old secret are accepted for 24 hours; new ones are accepted immediately.
3. Cause a delivery failure (stop B briefly). Open the activity page. Expected: the failure, its reason, deliveries per day and median delivery time.
4. Check the staff action log. Expected: an entry for each invite, accept, remove, rotate, propose, accept bridge, pause and remove bridge.

## Security checks

These must pass before beta (research R-02, R-03, R-13).

1. Send a delivery with a bad signature. Expected: `401`, nothing applied.
2. Send a delivery for an unknown link or inactive bridge. Expected: `403` or `404`, nothing applied (SC-005).
3. Send the same delivery twice. Expected: second is `duplicate`, nothing applied twice (FR-040).
4. Send a body with a valid signature but a timestamp 10 minutes old. Expected: `401`.
5. Send a post whose file URL points at a private address not in the link's allowance. Expected: not fetched.
6. Make a partner redirect to a private address. Expected: each redirect hop is refused unless allowed for that link.
7. Confirm no outbound request is made with TLS verification disabled.

## Troubleshooting

| Symptom | Check |
|---------|-------|
| Bridge cannot be proposed | `enable_category_group_moderation` on? Category public? User a bridge manager? Link `active`? |
| Deliveries stay `queued` | Bridge `paused`? Sidekiq running? Partner reachable? Activity page `last_error`. |
| Reply held | Parent post not yet delivered. Held replies retry 10 times, 30 seconds apart (FR-042). |
| File not copied | Host announced in partner profile? Size under limit? Profile re-read daily (FR-054); trigger a manual profile refresh in the test environment. |
| Private partner unreachable | Link's own allowance in place? The global `allowed_internal_hosts` setting is not the mechanism (R-02). |

## Results

**Status: not run.** The two-site validation (scenarios 1 to 8) was not run. This sandbox has no Ruby, Postgres, Redis or second Discourse site, so no scenario has a pass or fail result. The automated checks above were not run either, and the suites they name do not exist yet (decision D1 in `tasks.md`).

Scenarios that can be checked by reading the code (this does not replace running them):
- Scenario 1 steps 1 to 7 and security check 1: the handshake services, the admin and handshake controllers, and the refusal messages in `server.en.yml`.
- Scenario 3 step 8 and scenario 4 step 6: the `sendable_post?` check in `Payload::Snapshot` (whispers, hidden, small-action and private messages), and the fingerprint and token filters in `plugin.rb` and the `Link` filter attributes.
- Scenario 6 step 3 and security check 5: `Media::Allowlist` and the `host_not_allowed` reason in `Media::Fetch`.
- Scenario 7 step 6: the grace rule in `app/jobs/regular/community_links_apply_inbound.rb` (decision D86).
- Scenario 8 step 2 and security checks 1 and 4: `lib/community_links/signing.rb` (the previous-secret window, the 5-minute skew and the constant-time comparison) and `BaseController`.
- Security check 3: duplicate detection in `Delivery::Receive`.

To run the validation, each site needs:
- a development Discourse with Ruby, Postgres, Redis and Sidekiq, the plugin migrated, and `community_links_enabled` on;
- `enable_category_group_moderation` on, and an administrator and a bridge manager on each site;
- for scenario 6 steps 4 and 5 and security checks 5 and 6, a partner host that resolves to a private address and is allowed only for that link (the core change in T025, which needs security review first);
- the ability to stop site A's server (scenario 6 step 4) and to set `paused_at` in the past (scenario 7 step 3).

Known gaps the run would expose, found while reading for T130: a remote author or matched user cannot reply to a closed, archived or slow-mode mirrored topic (decision D120), and the plugin directory is not allowlisted in `.gitignore` (decision D124).
