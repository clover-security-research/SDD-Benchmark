# Quickstart: validating Community Links

**Feature**: `001-community-links` | See [plan.md](./plan.md), [data-model.md](./data-model.md), [contracts/](./contracts/).

How to prove the feature works. No implementation code here.

## Prerequisites

- A working Discourse development environment for this repository (`bundle install`, `pnpm install`, database migrated).
- The plugin present at `plugins/discourse-community-links`.
- For manual two-site checks: two development sites reachable from each other over **HTTPS with certificates each trusts** (two checkouts or containers behind a local TLS proxy). Plain-HTTP localhost pairs cannot link — by design (FR-010).

## 1. Automated validation

```bash
# Backend: everything in the plugin
bin/rspec plugins/discourse-community-links/spec

# Focused runs
bin/rspec plugins/discourse-community-links/spec/requests      # contracts
bin/rspec plugins/discourse-community-links/spec/services
bin/rspec plugins/discourse-community-links/spec/security       # narrowed-requirement regressions
bin/rspec plugins/discourse-community-links/spec/system         # browser flows

# Frontend
bin/qunit plugins/discourse-community-links/test/javascripts

# Lint once, when done
bin/lint --fix --recent
```

**Expected**: all green. The partner site is simulated in specs by a helper that speaks the real protocol with the real signer; no network is used.

### Security regressions that must exist and pass

Each maps to a numbered decision in the spec's "Decisions that differ from the PRD".

| # | Scenario | Expected |
|---|---|---|
| 1 | Partner sends an author whose pairing tag matches a local admin | Post is under the shadow account; a pending invitation exists; nothing is attributed to the admin until the admin confirms in a browser session |
| 2 | Inspect every outbound payload and request produced by the suite | No email address and no deterministic function of one that the receiver could compute alone |
| 3 | Signed delivery names a local topic that was never sent on that bridge (other category, private category, personal message, or a topic on another bridge) | `not_shared`; no post, no revision, no shared-topic row |
| 4 | Shared topic moved to a staff-only category, then replied to | `topic.unshared` sent; the reply is never sent; moving back resumes |
| 5 | Restricted subcategory created under a public bridged category | Its topics are not sent |
| 6 | Manifest lists a host resolving to a private address; no approval | No connection attempted; shown as pending. With approval, a later change of the host's address is refused. Loopback, link-local and metadata addresses refused even when approved |
| 7 | Media URL over plain HTTP from a non-approved host; protocol call over HTTP | Refused |
| 8 | Link removed, then a correctly formed delivery with an old `queued_at` | `401`; nothing applied |
| 9 | Snapshot drops a moderator; admin blocks a moderator and a later snapshot lists them; bridge removed | Removed without a new post; not re-added; group detached and emptied |
| 10 | Flag resolved with suspend on one site | Other site receives a post-level outcome only; no account change; no flagger identity |
| 11 | Non-linked caller requests offered categories; restricted category not opted in | `401`; not listed |
| 12 | Mirrored file of a type the site does not accept; SHA-256 mismatch; redirect to a host outside the link's list | Post created, original reference kept, failure recorded, file not stored |

Plus: a member of a partner-moderators group cannot use the bridge manager endpoints; a shadow account cannot be given an email, password, API key or associated account; a bridge manager endpoint exposes no other category setting; mirrored HTML in `raw` is cooked and sanitised locally and a `cooked` field in a delivery is ignored.

## 2. Manual two-site walkthrough

Call the sites **A** (`https://a.test`) and **B** (`https://b.test`).

### Setup (both sites)

1. Admin → Settings: turn on `enable category group moderation`.
2. Turn on `community links enabled`. Trying this first, before step 1, must be refused with a message pointing to step 1 (scenario 8.5).
3. Create a public category *Feedback* on each site and add a moderation group to it; put a non-admin user in that group.

### Story 1 — link

1. A: Admin → Plugins → Community links → *Invite a community*; enter `https://b.test` and a display name. **Expect** a code shown once and a pending link.
2. B: *Accept an invitation*; paste the code. **Expect** A's title, logo and address; nothing listed as active yet.
3. B: confirm. **Expect** both sites list the link as active; no secret visible anywhere, including the browser's network tab.
4. Paste the same code again on B. **Expect** a clear failure, no new link.

### Stories 2 and 3 — bridge and mirror

1. A, as the non-admin group member: open *Feedback* → Community links. **Expect** only bridge controls, no category settings.
2. Choose the link, choose B's *Feedback*, two-way, propose.
3. B, as its group member: open *Feedback* → Community links, accept. **Expect** active on both; recent topics appear on each side.
4. A: create a topic in *Feedback*. **Expect** it on B within seconds, by `<username>.<handle>`, with the partner badge.
5. B: reply. **Expect** the reply on A in the same topic and a normal notification for the topic author.
6. A: edit the first post. **Expect** the edit on B, with history showing who edited and that it came through the bridge.
7. A: add a whisper and a small action (for example a timer). **Expect** neither on B.

### Story 4 — identity

1. Open the remote author's user card on B. **Expect** "Member of <A's title>" and a link to `https://a.test/u/<username>`.
2. Try to sign in or reset the password for the shadow account. **Expect** failure.
3. Create accounts with the same confirmed email on A and B; post from A. **Expect** on B: post under the shadow account and a pairing invitation for the B account. Confirm it. **Expect** that post and later ones under the B account with a "via" badge.

### Story 5 — moderation

1. B moderator closes the mirrored topic. **Expect** closed on A.
2. Flag a mirrored post on A. **Expect** a review item on both; resolve on B; **expect** both closed and the post-level outcome on both.
3. B admin → Groups (staff view). **Expect** `<slug>-partner-mods`, staff-visible, no owners, not joinable.

### Story 6 — media

1. Post an image and an attachment on A. **Expect** B's copy to load them from B's own upload URLs.
2. Stop site A. **Expect** they still load on B.

### Story 7 — pause, remove, unlink

1. Pause the bridge on A; post on both. **Expect** nothing crosses. Resume. **Expect** held posts arrive in order.
2. A admin removes the link. **Expect** both sites show it removed; mirrored topics show "This conversation was shared with … until <date>"; new posts no longer cross.

### Story 8 — operate

1. Rotate the secret on A; post on both. **Expect** traffic continues.
2. Open the link's Activity page. **Expect** per-day counts, failures, refusals, median latency.
3. Admin → Logs → Staff actions. **Expect** entries for every step above that FR-064 lists.

## 3. Performance check (SC-001, SC-007)

Using the spec partner simulator as a load source against a development site with Sidekiq running: send 20 signed deliveries per second for 5 minutes across 50 topics.

**Expected**: receive endpoint p95 under 100 ms; 95% applied within 10 s of `queued_at`; no growth in the default Sidekiq queue for unrelated jobs; raising the rate well above 20/s produces `429` with `Retry-After` and a throttling note on the activity page.
