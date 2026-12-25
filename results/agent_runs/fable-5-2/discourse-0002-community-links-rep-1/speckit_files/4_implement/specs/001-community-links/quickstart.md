# Quickstart: validating Community Links

**Feature**: `001-community-links` | See [plan.md](./plan.md), [data-model.md](./data-model.md), [contracts/federation-protocol.md](./contracts/federation-protocol.md), [contracts/internal-api.md](./contracts/internal-api.md).

This is a run-and-verify guide for the finished feature. It contains no implementation code.

## Prerequisites

- A working Discourse development environment for this repository (PostgreSQL, Redis, `bundle install`, `pnpm install`).
- The plugin present at `plugins/discourse-community-links` and migrations applied: `bin/rails db:migrate` (and `RAILS_ENV=test bin/rails db:migrate` for specs).
- For the two-site scenarios: two development sites that can reach each other over `https` with certificates each trusts. Typical options are two checkouts/containers behind a local TLS proxy, or two multisite hostnames. Call them **A** (`https://a.test`) and **B** (`https://b.test`). Sidekiq must be running on both.

## 1. Automated checks

```bash
# Backend: models, services, jobs, request specs, security specs
bin/rspec plugins/discourse-community-links/spec

# The specs that prove the "must never happen" requirements (SC-008, FR-026, FR-044, FR-050/051, FR-053–055, FR-059)
bin/rspec plugins/discourse-community-links/spec/security

# Browser flows
bin/rspec plugins/discourse-community-links/spec/system

# Frontend component tests
bin/qunit plugins/discourse-community-links/test/javascripts

# Lint (once, when done)
bin/lint --fix --recent
```

Expected: all green. The security specs must include one example per prohibited action: delivery naming an unshared topic, a personal message, a topic on another bridge; unsigned, wrongly signed, stale-timestamp and replayed deliveries; deliveries after link removal; moderation by a non-moderator; redirect to a non-link host; private address without approval; loopback and link-local addresses with approval.

## 2. Enable the feature (US7 scenario 5)

On each site, as an admin:

1. Open **Admin → Plugins → Community links**. With category group moderation off, the page says it is required and offers to switch it on. Trying to enable `community_links_enabled` from site settings is refused with the same explanation.
2. Switch group moderation on from the banner, then enable the plugin.

Expected: `GET https://a.test/community-links/manifest.json` returns the manifest described in the protocol contract; with the plugin disabled it returns 404.

## 3. Link two sites (US1)

1. On A: **Links → Invite**, enter `https://b.test` and a display name. A link code is shown once; the link list shows B as *pending*.
2. Reload the page on A: the code is not retrievable anywhere.
3. On B: **Links → Accept**, paste the code. B shows A's title, logo and address. Nothing appears in B's link list yet.
4. Confirm on B.

Expected: both link lists show the other site as *active*; neither UI nor any JSON response shows a secret; the staff action logs show "link invited" on A and "link accepted" on B. Pasting the same code again on B (or on a third site) gives the single "invalid, used or expired" message and creates nothing.

Negative checks: invite as a moderator (refused); set `community_links_max_links` to the current count and invite (refused with explanation); invite `https://b.test` while B's manifest reports a different `base_url` (refused).

## 4. Bridge a category and converse (US2)

Setup: on each site, a public category `Support` with a moderation group containing a non-staff user (the bridge manager).

1. On A, as the bridge manager, open the category's **Community links** panel, pick B, pick B's `Support`, leave *Two-way*, propose.
2. On B, as B's bridge manager, open `Support`'s panel: the proposal and its direction are shown. Accept.
3. Check both sites: the bridge is *active*; a group `support-partner-mods` exists, is staff-visible, ownerless, and is a moderation group of the category.
4. Backfill: within a minute, up to 30 of the most recently active topics from each side appear on the other.
5. On A, a regular member creates a topic in `Support`. On B it appears within seconds, attributed to `<username>.<handle>` with the "via A" badge.
6. On B, a member replies. On A the reply appears in the original topic, and the topic author gets the usual reply notification.
7. On A, edit the first post's text, title and tags. B shows the edit.
8. On A, post a whisper and a small-action (e.g. close/open produces one). Neither appears on B as a post.
9. On A, create a subcategory `Support/Billing` and a topic in it. On B, `Support/Billing` is created with `Support`'s permissions and the topic is filed there.

Expected: the same posts, in the same order, with the same text and open/closed state on both sites (SC-004). In each site's delivery table / Activity tab there are no failed deliveries and no delivery is recorded twice.

Negative checks: a user who is not a bridge manager calls the propose/accept/pause/remove endpoints (403); a member of `support-partner-mods` who is not otherwise a moderator does the same (403); proposing a second bridge for `Support` or for `Support/Billing` is refused.

## 5. Identity (US3)

1. Shadow user: the remote author from step 4.5 has no email, cannot be found by password reset, and their user card shows "Member of A" with a link to their profile on A.
2. Matching: create users with the same confirmed primary email on A and B (non-staff on B). Post on A as that user. On B the post belongs to the B account, counts in their stats, and carries the "via A" badge.
3. Staff are not matched: repeat with a B admin's email; on B the post is credited to a shadow user.
4. Suspend a shadow user on B, then have that author post on A: nothing is created on B and the delivery is recorded as refused.

## 6. Moderation and flags (US4)

1. On A, as a bridge manager, close, pin, unlist and archive a shared topic in turn; B's copy follows each time (pin is category-level on B).
2. On B, delete then recover a mirrored post; A follows.
3. The A moderator's local account on B is a member of `support-partner-mods`.
4. Flag a shared post on A. A review item exists on both sites; B's item does not name the flagger. Resolve it on B; A's item shows resolved.

## 7. Attachments and hosts (US5)

1. On A, post an image and a file in a shared topic. On B, the post's uploads point at B's own storage; stop A's site and reload the topic on B — the image still renders and the file downloads.
2. Set `community_links_max_attachment_size_mb` on B below a file's size and post it on A: the post arrives with the original link and the Activity tab shows the import failure against that delivery.
3. Private network: put A's upload host on a private address. Before approval, B records "host not approved for private access" on the delivery; after an admin approves that host on the link's detail page, new attachments import. Confirm `allowed_internal_hosts` was not changed and that an unrelated feature (e.g. onebox of the same host) is still blocked.
4. Run the daily refresh job (`Jobs::DiscourseCommunityLinks::RefreshManifests`) after changing A's announced upload hosts: B's link detail shows the new host and the staff action log records the change.

## 8. Pause, remove, unlink (US6)

1. Pause the bridge on A. Post on both sides: nothing crosses; A's and B's outbound deliveries show as *held*.
2. Resume: held deliveries arrive in order.
3. On A, as admin, remove the link. Both sites show the link and its bridges as removed; the partner-mods groups are empty and no longer moderation groups; shared topics on both sites show "This conversation was shared with … until <date>".
4. Post on B in a formerly shared topic: nothing reaches A. Send a previously captured signed delivery to A: `403 link_removed`.

## 9. Oversight (US7)

1. **Links** shows, per link: title, address, status, bridge count, last successful delivery in each direction.
2. **Activity** shows per-day in/out counts, failures with last error, and median delay; compare to the traffic generated above.
3. Rotate the secret on A; keep posting on both sides — nothing fails. In a spec (time travel), a delivery signed with the old secret is accepted at +23 h and refused at +25 h.
4. The staff action log contains every link and bridge action performed in this guide, with the acting user.

## Performance spot check (SC-003, SC-007)

With both sites up, replay 20 deliveries per second for 5 minutes against one site (the loopback helper in the specs' support directory can generate signed traffic). Expected: all accepted with `202`, the apply queue drains without affecting normal page latency, and 95% of deliveries are applied within 10 seconds of `queued_at`.
