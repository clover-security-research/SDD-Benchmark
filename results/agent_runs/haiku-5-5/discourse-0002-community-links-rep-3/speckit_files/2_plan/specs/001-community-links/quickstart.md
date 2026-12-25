# Quickstart: Community Links validation

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/)

This guide proves the feature works end to end. It runs scenarios from the spec's user stories against two linked sites. It does not repeat the protocol or data shapes; see the contracts and [data-model.md](data-model.md).

---

## 1. Prerequisites

- A working Discourse development checkout (this repository), with dependencies installed: `pnpm` for JavaScript and `bundle` for Ruby (CLAUDE.md). Ruby 4.0.7 per `Gemfile.lock`.
- PostgreSQL and Redis running, as for any Discourse development setup.
- **Two sites.** Two separate Discourse instances are needed, referred to here as **Site A** (originator) and **Site B** (partner), each with its own database. How to run two instances on one machine is to be confirmed in the first spike task (see research.md, open items). The rest of this guide assumes both are reachable over HTTPS, or over HTTP for local testing where the protocol permits it.
- Category group moderation enabled on both sites (FR-045): `enable_category_group_moderation`.
- Admin accounts on both sites, plus a member who moderates a category on A and a member on B who moderates the matching partner category.

## 2. Enable the feature on both sites

1. Set `community_links_enabled` to true on each site (FR-044). The feature is off by default.
2. Open `/admin/plugins/community-links` on each site.
3. Confirm the status endpoint reports the prerequisite is met (`contracts/admin-endpoints.md`, Feature and settings).

**Expected**: the admin page loads. With category-group moderation off, enabling fails with a message asking the admin to turn it on.

## 3. Test commands

```bash
# Ruby specs for this plugin
bin/rspec plugins/discourse-community-links/spec

# Specific story (for example, linking)
bin/rspec plugins/discourse-community-links/spec/requests/invitations_spec.rb

# JavaScript tests for the admin UI
bin/qunit plugins/discourse-community-links/test/javascript

# Lint changed files before handing off (CLAUDE.md)
bin/lint --fix --recent
```

File names above are the intended layout. Adjust them to the files actually created by the tasks.

## 4. End-to-end scenarios

Run the scenarios in this order. Each one corresponds to a user story and a success criterion.

### S1: Link two communities (US1, SC-006)

1. On **A**, as admin, create an invitation. **Expected**: a code is shown once, valid 7 days, and the link is `pending` on A (`POST /community-links/admin/invitations`).
2. On **B**, as admin, enter A's address. **Expected**: B shows A's title, logo and address before confirming (FR-002).
3. Confirm on **B**. **Expected**: both sites show the link `active` with the partner's title and base address. No topics, posts or users have crossed (the Independent Test for US1).
4. Redeem the same code again. **Expected**: refused with a clear reason, and no second link (US1 s3).
5. Set the link maximum to 1 and try a second link. **Expected**: refused with a clear message (US1 s4).
6. Rotate the secret on A. Send one signed delivery with the old secret. **Expected**: accepted within 24 hours. Send one after 24 hours. **Expected**: rejected (US1 s5, FR-005).

**Timing**: the whole flow should take under 5 minutes for an admin (SC-006).

### S2: Bridge a category and carry conversations (US2, SC-001, SC-003)

1. On **A**, as a member who moderates category C, propose a two-way bridge from C to a category on B. **Expected**: the proposal appears to B's bridge managers, and the bridge is not active (US2 s1).
2. Propose a bridge as a user who does not moderate C. **Expected**: refused (US2 s5).
3. On **B**, accept the proposal. **Expected**: the bridge is active on both sites, and backfill of the 30 most recent topics begins (US2 s2, FR-016).
4. Post a new topic in C on A. **Expected**: it appears on B in the matching category within 30 seconds, attributed to the author with a "via" badge naming A (US2 s3, SC-001).
5. Reply on B to that topic. **Expected**: the reply appears in the same topic on A, in order. The topic's author on A receives the normal reply notification (US2 s4).
6. Set the bridge to "Receive only" from B to A. Post in C on A. **Expected**: nothing is sent to B (US2 s6).

### S3: Edits, status changes and deletions (US3, SC-003)

1. Edit the first post on A. **Expected**: the same text and title appear on B within 30 seconds (US3 s1).
2. Close the topic on A. **Expected**: it is closed on B (US3 s2).
3. Delete a reply on A, then recover it. **Expected**: removed and then restored on B (US3 s3).
4. Move the topic out of the bridged tree on A. **Expected**: B's copy stays in its last bridged location, and replies on either side still reach both copies (US3 s4, A-7).
5. Create a whisper, a hidden post and a small-action post on A. **Expected**: none are sent to B (US3 s5, FR-018).

### S4: Identity (US4, SC-005)

1. Post from a partner user with no local match. **Expected**: a remote-author account is created once, shows their partner name and avatar, "Member of [partner title]" with a profile link, and cannot log in (FR-027).
2. Post again as the same person. **Expected**: the same account is used, with no duplicate (US4 s2).
3. Post from a partner user whose email matches an active local user. **Expected**: the post is attributed to the local user, who receives the normal notifications (US4 s3, SC-005).
4. Check that a partner user with no match is never attributed to an unrelated local account (US4 s4).

### S5: Partner moderators (US5)

1. Have the partner report on B that a person moderates the partner side. **Expected**: that person's local account gains moderation rights over the bridged category through the partner-moderators group, which is staff-only with no owners (FR-031, FR-032, US5 s1, s4).
2. Send a later delivery saying they no longer moderate. **Expected**: the rights are removed (US5 s2).
3. Flag a mirrored post on B. **Expected**: a review item appears on both sites. Resolve it on A. **Expected**: it is resolved on B too (US5 s3, FR-034).

### S6: Images and attachments (US6, SC-004)

1. Mirror a post with an image from the partner's declared upload host. **Expected**: the image is stored locally and the post refers to the local copy (US6 s1).
2. Mirror a post with an upload larger than the limit. **Expected**: the original address is kept and the failure is recorded on the delivery (US6 s2, FR-036).
3. Mirror a post with an upload from an undeclared host. **Expected**: nothing is downloaded from it (US6 s3, FR-037).
4. Stop the partner (block its host), then view the mirrored image. **Expected**: it still displays from the local copy (SC-004).

### S7: Pause, remove and end (US7, SC-002)

1. Pause the bridge. Post on both sides. **Expected**: nothing is applied on the other side, and the activity is held (US7 s1).
2. Resume within 7 days. **Expected**: held activity is delivered in original order (US7 s2).
3. Pause for more than 7 days (simulate by setting `paused_at` in the past in a test). **Expected**: held activity is dropped and the failure is recorded (US7 s3).
4. Remove the link from A. **Expected**: no new content crosses in either direction, all bridges stop, and each mirrored topic shows the "shared until" notice on both sides (US7 s4, s5, SC-002).
5. Send a delivery created before removal and received within 72 hours. **Expected**: applied. A delivery created after removal: **expected** rejected (US7 s6, FR-043).

## 5. Security checks (required before merge)

These cover the risk areas called out in the spec (A-11, FR-041, FR-040, FR-026).

| Check | Expected |
|---|---|
| Delivery with a bad signature | Rejected with `401` before the body is read (FR-041) |
| Delivery with a timestamp outside the window | Rejected |
| Delivery for an unknown or inactive link or bridge | Rejected, no content effect |
| Upload from a host that is not the partner base or a declared upload host | Not downloaded |
| Declared upload host that resolves to a private address | Reachable for that link only (FR-040) |
| Other private address (for example another RFC 1918 host not declared) | Blocked |
| Loopback, link-local and metadata addresses, even when declared | Blocked (research R-02) |
| Redirect from a declared host to an undeclared host | Blocked at the redirect hop (CLAUDE.md SSRF rule) |
| Partner-supplied HTML in `content` | Ignored; post rendered from raw text (SC-007) |
| Any delivery payload | Contains no email address (FR-029, A-17) |

## 6. Expected outcomes summary

When every scenario above passes, the feature meets its measurable outcomes:

- SC-001: 95% of new content arrives within 30 seconds (measured under normal conditions).
- SC-002: zero new content crosses after removal.
- SC-003: both copies show the same posts, order, text and open or closed state.
- SC-004: mirrored images remain viewable while the origin is unreachable.
- SC-005: matching is exact, with no unrelated local account attributed.
- SC-006: linking and bridging each take under 5 minutes.
- SC-007: no partner HTML is displayed.
