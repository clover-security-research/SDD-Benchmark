# Community Links Validation Quickstart

Run these checks after implementation on two independently configured Discourse development sites with separate databases, Redis namespaces, upload stores, workers and canonical origins. Use the repository's supported Ruby, Node and pnpm versions, PostgreSQL and Redis. Give each site its own admin, category manager, ordinary member and private category group. Configure reciprocal connectivity and locally authorize the test origins.

## Start each site

From each configured checkout run the normal development bootstrap. Use distinct ports and matching site URLs, and ensure jobs execute on both sites.

```sh
bundle install
pnpm install
bin/rake db:create db:migrate
bin/rake admin:create
bin/dev
```

Enable category group moderation and Community Links in each site's admin UI. In one run, attempt to enable Community Links first and verify that the prerequisite prompt appears and participation stays disabled.

## End-to-end scenarios

1. **Link.** Invite the intended partner, preview verified metadata and confirm from its admin account. Verify active state on both sites. Repeat with expired, used and wrong-site invitations and an ordinary member. Rotate credentials and use automated clock control to check valid overlap and rejection after 24 hours.
2. **Bridge and converse.** Seed more than 30 eligible topics with nested categories and excluded content. Confirm audience on both sites and check backfill count, eligibility and inheritance. Exercise zero backfill and both directions of a one-way agreement. Post concurrently, reply across sites, edit content and move a tracked topic out and back. Check one association, stable links and reply relationships, native search and notifications, and identical eligible ordering after deliberately delayed and duplicate deliveries.
3. **Identity and uploads.** Exercise a verified current match, an ambiguous or stale match and a shadow username collision. Check badges, local credit and blocked shadow authentication. Import a permitted file, stop the source and verify local authorized access and denied direct access for an unauthorized reader. Verify oversized and failed imports retain the original reference and produce Activity errors. Exercise an unapproved announced origin and a redirect outside approved policy.
4. **Moderation.** Exercise close, pin, unlist, archive, delete and recovery, then race two authorized resolutions of one two-way flag. Check convergence. Pause or revoke partner eligibility and verify delegated access ends. Verify local rules for unrelated and out-of-scope topics.
5. **Pause and remove.** Hold outbound work during pause, resume within the retention window and check catch-up. Expire older work with a test clock. Remove a link with queued and durably received but unapplied changes while the peer is offline. Verify zero post-removal effects locally, removal notice on reconnect, preserved content and no duplicated delivery counts. Inspect staff logs and 30-day Activity.
6. **Load and rollout.** Use a two-site load harness at 20 eligible changes/sec per receiver and measure sender-to-visible latency. Require at least 95% within 10 seconds and verify final ordering. In beta, record unaided first-attempt proposal or acceptance success against the 90% target. After GA compare 90-day adoption, Northwind reply share and support tickets against SC-005.

## Automated checks

Use the planned plugin RSpec suite for authorization, concurrency, retention and native behavior. Run relevant system scenarios with the repository system runner and frontend tests through QUnit as they are added.

```sh
bin/rspec plugins/discourse-community-links/spec
bin/system_rspec plugins/discourse-community-links/spec/system
bin/qunit --filter "Community Links"
```

Use the [interface contracts](contracts/interfaces.md) for the expected request and UI outcomes and the [data model](data-model.md) for state transitions.

The two-site load spec expects a pre-approved, bidirectional bridge between two
isolated test sites. Set `COMMUNITY_LINKS_TWO_SITE=1` and, for each of
`COMMUNITY_LINKS_ALPHA` and `COMMUNITY_LINKS_BETA`, provide the `_URL`,
`_API_KEY`, `_API_USERNAME`, and `_CATEGORY_ID` variables. Use disposable
categories and test credentials. The run writes topics and replies on both
sites. It checks application latency and final reply order.

## Rollout evidence

| Milestone | Evidence |
| --- | --- |
| 2027-02-08 beta | Pending a design-partner run. Record unaided first-attempt success against SC-004. |
| 2027-03-22 GA | Pending release validation for Discourse 3.7 hosted Business and Enterprise and self-hosted deployments. |
| 90 days after GA | Pending adoption, reply-share and support-ticket data for SC-005. |

## Implementation validation

The isolated PostgreSQL and Redis run passed 33 focused RSpec examples and
three QUnit examples. The browser run compiled the plugin assets. The
two-site development run established a real signed invitation and bilateral
category approval. The receiver rejected the opening topic, so that run
could not measure the visibility target or demonstrate converged reply order.

Verified mailbox matching, renewable moderation delegation and origin-arbitrated
flags remain open. The current implementation uses staged shadow attribution.
The unfinished task markers track these gaps, remaining capture and recovery
work, and acceptance coverage.
