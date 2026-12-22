# Quickstart & validation guide: Community Links

**Feature**: `001-community-links` | **Plan**: [plan.md](./plan.md)

How to prove the feature works, automatically (CI) and manually (two local sites). Contracts: [protocol-v1.md](./contracts/protocol-v1.md), [admin-api.md](./contracts/admin-api.md), [ui-contract.md](./contracts/ui-contract.md). Entities: [data-model.md](./data-model.md).

## Prerequisites

- Discourse dev environment (Ruby 4.0, PostgreSQL 18, Redis, `pnpm install`, `bundle install`).
- Plugin present at `plugins/discourse-community-links`; migrations run: `bin/rake db:migrate` and `RAILS_ENV=test bin/rake db:migrate`.

## 1. Automated validation

```bash
# Core SSRF scoped policy
bin/rspec spec/lib/final_destination/ssrf_detector_spec.rb

# Whole plugin (models, services, requests, jobs, integration, system)
bin/rspec plugins/discourse-community-links/spec

# Frontend
bin/qunit plugins/discourse-community-links/test/javascripts

# Lint changed files before hand-off
bin/lint --fix --recent
```

Two-site behaviour is exercised in `spec/integration` using `spec/support/partner_site_helper.rb`, which stubs the partner's HTTP endpoints (WebMock) and signs/verifies with the shared secret, so each scenario runs against one database.

Expected: all green. Scenario → spec mapping the suite must contain:

| Scenario (spec ref) | Expected outcome |
|---|---|
| Invite/accept, code once, 7-day expiry, reuse, tamper, address mismatch (US1, FR-001..004) | Link active on both sides; refused codes store nothing; invitation consumed on first claim |
| Non-admin (incl. category moderator) on admin link endpoints (US1-6, FR-007) | `403`/`404` |
| Secret rotation overlap (US1-5, FR-006) | Previous-secret signature accepted at +23 h, rejected at +25 h (`freeze_time`) |
| Bridge propose/accept, direction enforcement (US2-1, US2-4, FR-009..011) | Nothing mirrored before accept; `send_only` side rejects incoming content |
| Topic + reply both ways, badge, notifications (US2-2/3, FR-020, FR-029) | Same posts/order; reply notification to local topic author |
| Backfill N incl. closed, excl. deleted (US2-5, FR-015) | Exactly N topics delivered |
| Subcategory creation and limits (US2-6, FR-012) | Created with root permissions; beyond nesting → filed in root |
| Whisper/hidden/small-action/PM/restricted subcategory never sent (US2-8, FR-017) | No outgoing delivery row |
| Edits, status, moves in/out of tree (US3, FR-016, FR-018) | Partner copy matches; left topic closed + notice; rejoin catches up |
| Out-of-order and missing-parent (US3-5, FR-025) | Applied in sequence; parent missing → 10 retries then `failed` |
| Shadow creation/reuse/collision; confirmed match; suspended matched user (US4, FR-027/028) | One shadow per author; attribution switches only after confirm |
| Partner moderation & flags (US5, FR-030..032) | Actions mirrored; review items on both sides resolved together; matched users only suggested |
| Uploads: allowed host, disallowed host, too large, redirect to disallowed/private, approved private host (US6, FR-033..036) | Local copies or original link + warning |
| SSRF: loopback, `169.254.169.254`, link-local never reachable even if "approved" (FR-035) | Fetch refused |
| Pause/resume with 7-day hold; remove bridge; remove link → every later delivery `410` (US7, FR-014, FR-037, SC-005) | As stated |
| Scope security: deliveries targeting private category, PM, unrelated topic, other bridge's topic (FR-019, SC-006) | `rejected`, no content changed |
| Activity page aggregates and staff log entries (US8, FR-040/041) | Counts/median match fixtures |

## 2. Manual two-site validation

Run two dev instances with different databases and ports (HTTP on private loopback is **not** reachable by design; use two hosts on a private network or HTTPS tunnels):

```bash
# Site A (separate database and Redis DB per site)
DISCOURSE_DEV_DB=discourse_a DISCOURSE_REDIS_DB=1 bin/dev
# Site B (second checkout, different ports, reachable at a non-loopback address)
DISCOURSE_DEV_DB=discourse_b DISCOURSE_REDIS_DB=2 UNICORN_PORT=4000 bin/dev
# Sidekiq for each
DISCOURSE_DEV_DB=discourse_a DISCOURSE_REDIS_DB=1 bundle exec sidekiq
DISCOURSE_DEV_DB=discourse_b DISCOURSE_REDIS_DB=2 bundle exec sidekiq
```

On both: Admin › Settings → enable `enable_category_group_moderation`, then `community_links_enabled`. If the sites talk over a private network, approve the partner host when inviting/accepting (requires `community_links_allow_private_hosts`).

1. **Link** — A: Admin › Plugins › Community links › Invite (partner address = B, display name, handle `sb`). Copy code. B: Accept, paste, verify preview (title/logo/address of A), confirm. Expect both lists to show **Active**; staff action logs show invite/accept. Paste the same code again on B → refused.
2. **Bridge** — A: enable "Let category moderators manage bridges" on the link. B: in category *Support* settings, turn on "Allow partners to propose bridges". A (as a moderator of *Help*): category settings › Community links › bridge with B's *Support*, two-way. B: accept proposal. Expect up to 30 recent topics backfilled each way.
3. **Mirror** — Create a topic in *Help* on A with an image; within ~10 s it appears in *Support* on B with "via <A title>" badge and a locally served image. Reply on B → reply appears in A's topic; A's topic author is notified.
4. **Sync** — Edit, close, pin, unlist; move to a subcategory (B creates matching subcategory); move out of *Help* → B shows "no longer shared" notice; move back → resumes.
5. **Identity** — Create user with the same email on both sites; post on A → B user gets "is this you?" notification; confirm → post attributed to B's local account.
6. **Moderation** — Flag a mirrored post on A → review items on both; resolve on B → A's item resolved with "Resolved on <B> by <user>".
7. **Pause/remove** — Pause bridge, post on both, nothing crosses; resume → held changes arrive. Remove link on A → B shows link removed, topics show "shared until <date>"; any further request from B is answered `410`.
8. **Activity** — Admin › link › Activity shows counts, failures and median latency.

## 3. Performance smoke (SC-002, SC-004)

```bash
bin/rspec plugins/discourse-community-links/spec/integration/inbox_throughput_spec.rb
```

Posts 1,200 signed deliveries over 60 s to the inbox (request-level) and asserts p95 controller time < 50 ms and queue drained by apply jobs within the run. Latency SLO is observed on the activity page's median and via the `community_links_delivery_latency` log line per delivery.
