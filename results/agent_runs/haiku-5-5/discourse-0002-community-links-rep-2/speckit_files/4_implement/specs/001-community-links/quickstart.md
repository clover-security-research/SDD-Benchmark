# Quickstart: Community Links validation

**Feature**: 001-community-links | **Plan**: [plan.md](plan.md) | **Contract**: [contracts/partner-link-api.md](contracts/partner-link-api.md) | **Data model**: [data-model.md](data-model.md)

This guide proves the feature works end to end. It does not repeat the design; follow the links for field and rule detail.

## Prerequisites

- This checkout, with the plugin at `plugins/discourse-community-links`.
- Two local development sites, **Site A** and **Site B**, each running this checkout, with separate databases and different base addresses (for example `http://a.localhost:4200` and `http://b.localhost:4201`).
- On each site: category group moderation enabled (`enable_category_group_moderation`) (FR-042).
- Site B must be able to reach Site A's upload host. For the private-network scenario, put Site A's base address on a private address and add it to the link's announced hosts (FR-036).
- An admin account and a category moderator account on each site.

## Setup

```bash
pnpm install
bin/rake db:migrate
bin/rails runner 'SiteSetting.enable_category_group_moderation = true; SiteSetting.community_links_enabled = true'
```

Run the settings change on both sites. The feature is off by default; without this step none of the scenarios below apply (FR-041).

## Automated checks

Run from the repository root.

```bash
bin/rspec plugins/discourse-community-links/spec
bin/qunit plugins/discourse-community-links/test
bin/lint --fix --recent
```

Expected: all specs pass. Request specs cover the signature, dedupe, and `401`/`403`/`410` paths in the contract. Service and job specs cover backoff, ordering, parking, and the 72 h window.

## Scenario 1: Link two communities (US1, FR-001–FR-003, FR-006)

1. On Site A as admin, open the Community Links admin page and create an invitation for Site B's base address with a display name.
2. Expected: a one-time code appears, with an expiry about 7 days out. Reloading the page does not show the code again (FR-002).
3. On Site B as admin, enter the code.
4. Expected: Site B shows Site A's title, logo and base address and asks to confirm. Nothing is stored yet (FR-003).
5. Confirm on Site B.
6. Expected: both sites show the link `active` with the partner title and base address. The link list shows status, bridge count and last delivery times (FR-004).
7. Reuse the same code. Expected: refused, no second link (acceptance scenario 1.4).
8. As a non-admin, try to invite or remove. Expected: refused (FR-006).

## Scenario 2: Bridge a category and mirror a conversation (US2, FR-007–FR-009, FR-013–FR-016)

1. On Site A, as a moderator of category `Partners`, propose a two-way bridge to a category offered by Site B.
2. Expected: the proposal appears on Site B for its bridge manager (acceptance scenario 2.1).
3. Accept on Site B. Expected: bridge `active` on both sides.
4. On Site A, post a new topic in the bridged category.
5. Expected: the topic appears on Site B within 30 s, attributed to the author with a "via Site A" badge (SC-001, FR-027).
6. Reply on Site B. Expected: the reply appears on Site A in the same topic, in order, and the topic author gets a normal reply notification on Site A (acceptance scenario 2.4).
7. Edit the first post on Site A. Expected: the edit appears on Site B.
8. Before activating a fresh bridge, create 3 topics (one closed) on Site A. Set the backfill count to 2 and activate. Expected: the 2 most recent topics appear on Site B with all their posts, open or closed state kept (FR-013).

## Scenario 3: Moderation and flags (US3, FR-028–FR-031)

1. On Site A, close a mirrored topic as its moderator. Expected: closed on Site B within 30 s (SC-005).
2. Delete a post as a partner moderator on Site B. Expected: removed on Site A. The partner moderator needs no second account on Site A (acceptance scenario 3.3).
3. Flag a mirrored post on Site B. Expected: a review item on both sites. Resolve it on Site A. Expected: resolved on Site B (FR-031).
4. Move a mirrored topic out of the bridged tree, post a reply on the other side, then move it back. Expected: the reply follows the topic; after the move back, the topic is mirrored again (acceptance scenario 3.2).

## Scenario 4: Identity (US4, FR-023–FR-027)

1. Give one person the same primary email on both sites. Post on Site A.
2. Expected: the post is attributed to their local account on Site B, who receives notifications normally (acceptance scenario 4.1). Email addresses do not appear in any payload or log (FR-025).
3. Post as a person with no local account on Site B.
4. Expected: attributed to a remote identity named `<partner-username>.<handle>`, with the "Member of Site A" profile note and a link to the partner profile (FR-024). The same person maps to the same identity on later posts.
5. Try to log in as the remote identity. Expected: refused (FR-023).

## Scenario 5: Partner outage and ordering (SC-002, FR-020–FR-022)

1. Stop Site B's web process. On Site A, post 5 replies to one topic.
2. Expected: items show `queued` with retries on Site A's activity page. No item is marked failed.
3. Restart Site B. Expected: all 5 replies arrive in their original order within the next retry window.
4. Send one reply whose parent is not yet on Site B (simulate by reordering). Expected: it is parked and applied once the parent arrives, or marked failed after 10 attempts.

## Scenario 6: Media survives partner storage outage (US6, FR-032–FR-037, SC-006)

1. On Site A, post a topic with an image under the configured limit.
2. On Site B, confirm the image is stored locally and the post refers to the local copy.
3. Make Site A's storage unreachable from Site B. Expected: the image still displays on Site B.
4. Add an upload under a host Site A did not announce in its manifest. Expected: it is not fetched, the post keeps the original link, and the refusal is recorded on the activity page (acceptance scenario 6.3).

## Scenario 7: Pause, resume, subcategory growth (US7, FR-010, FR-011)

1. Pause the bridge on Site A. Post on Site A. Expected: nothing arrives on Site B.
2. Resume. Expected: the held posts arrive in order.
3. Create a subcategory under the bridged category on Site A and post in it. Expected: a subcategory with the same name appears under the mirrored category on Site B (FR-010).

## Scenario 8: Unlink (US5, FR-038–FR-040, SC-003)

1. Remove the link on Site A. Expected: all its bridges stop in both directions. Mirrored topics stay, with "This conversation was shared with [partner] until [date]" on both sites (FR-038, FR-039).
2. Post on Site B. Expected: nothing crosses to Site A.
3. Send an item queued on Site B before removal. Expected: accepted within 72 h (FR-040). After 72 h, refused.

## Scenario 9: Secret rotation (FR-005)

1. Rotate the link secret on Site A. Expected: items signed with the previous secret are accepted for 24 h, then rejected (acceptance is covered by the signature request spec).

## Scenario 10: Private-network partner (FR-036)

1. With Site A on a private address and listed in the link, confirm Site B can reach Site A's base address and upload host.
2. Confirm Site B still refuses any other private address for media fetches (SSRF detector unchanged for other hosts). Covered by the `FinalDestination` request spec from research D6.

## Cleanup

Remove the link on both sites, then disable `community_links_enabled` on both. Expected: no new jobs for the plugin are scheduled.
