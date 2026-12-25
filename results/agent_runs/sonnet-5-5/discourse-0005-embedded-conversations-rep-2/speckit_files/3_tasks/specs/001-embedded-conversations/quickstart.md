# Quickstart: validating Embedded Conversations

Data details: [data-model.md](data-model.md). Interfaces: [contracts/](contracts/).

## Prerequisites
- Development environment set up. Run `bin/rails db:migrate` (with `LOAD_PLUGINS=0` as usual), then `bin/rails s`.
- In site settings enable `embed_conversations_enabled` and `enable_category_group_moderation`.
- Create a group `desk`, then an embeddable host (admin, **Customize > Embedding**) named for a local test domain, and set the group as its team.

## Automated checks
```bash
bin/rspec spec/models/embeddable_host_spec.rb spec/models/embeddable_host_reader_spec.rb
bin/rspec spec/lib/embed_reader_token_spec.rb spec/services/embed_reader spec/services/embeddable_host
bin/rspec spec/requests/embed_controller_spec.rb spec/requests/embed_reader_controller_spec.rb spec/requests/embedding_hosts_controller_spec.rb
bin/rspec spec/jobs/poll_embeddable_host_feed_spec.rb
bin/qunit frontend/discourse/tests/acceptance/embedding-host-test.js
bin/lint --fix <changed files>
```

## Manual scenarios
1. **Reader comments (US1)**: as a `desk` member, open **Embedding**, generate a key (copy the private key, which is shown once), and turn on commenting. Sign a token (RS256, claims per [reader-token](contracts/reader-token.md)) and load the embed test page with third-party cookies blocked. Expect "Commenting as ...", and a posted comment appears at once. Repeat with a new email: one account is created and reused.
2. **Safety (US1)**: tokens with a staff email, expired, over-long lifetime, wrong host, or HS256 show a visitor view and create no account.
3. **Members-only (US2)**: move the topic to a group-restricted category. A member sees comments. A visitor and a non-member see the count and teaser only. Remove the member and reload.
4. **Team (US3/US4)**: a non-staff `desk` member updates settings and the category, and a non-member gets 403. Flag a comment, see it in the review queue as the member, and hide it. Change the category and confirm moderation rights move.
5. **Feed (US5)**: set a feed URL with three new entries and run `Jobs::PollEmbeddableHostFeed`. Three topics appear. A broken feed shows status and excerpt. A private-address feed on a non-intranet host is refused.
6. **Reporting (US6)**: open the stats and download the CSV. It has the six columns and no email or IP.
7. **Flag off**: with `embed_conversations_enabled` off, embed behaviour and the new routes are absent.
