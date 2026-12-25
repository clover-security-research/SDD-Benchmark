# Quickstart: validating Embedded Conversations

Prerequisites: dev environment per repo docs; `bin/rails db:migrate` after the migrations land; `bin/rails s`.

1. **Enable**: in a Rails console or Admin > Settings set `embed_conversations_enabled` true.
2. **Create a host** in Admin > Embedding (e.g. `localhost:4000`), choose a category and a non-automatic group as team; add a member to the group.
3. **As the team member** open user menu > Embedding > the host; generate a key (copy the secret), turn Commenting on, set a sign-in URL and a feed URL.
4. **Mint a token** with the samples from the developer guide (`docs/developer-guides/docs/` reader-token page). Claims are in [contracts/reader-token.md](./contracts/reader-token.md).
5. **Load the embed** (`/embed/comments?embed_url=...`) in a page on the host domain passing the token; confirm comment box, posting, immediate refresh (US1), restricted category behaviour (US2), Open full discussion (US4).
6. **Moderation and privacy**: as a team member flag/hide/close a host article's comment; confirm refusal on a same-category non-host topic (US5); check no email/IP in host-page, report and CSV (US8).
7. **Feed**: point at a feed fixture, run `Jobs::PollEmbeddableHostFeeds.new.execute({})` in the console, check topics and the status panel (US6); intranet case per US7 (admin toggle).

Automated validation (expected: all green):

```bash
bin/rspec spec/models/embeddable_host_spec.rb spec/lib/embed_readers spec/lib/embed_feed \
  spec/services/embeddable_host spec/requests/embed_controller_spec.rb \
  spec/requests/embedding_hosts_controller_spec.rb spec/jobs/poll_embeddable_host_feeds_spec.rb
bin/rspec spec/system/embedding_host_page_spec.rb
bin/qunit frontend/discourse/tests/unit/models/embedding-test.js
bin/lint --fix <changed files>
```

Key assertions: restricted article responses carry `Cache-Control: private, no-store` and no comment text for outsiders; invalid/expired/wrong-host tokens create nothing; staff-email tokens yield the visitor view; handoff refuses staff/suspended/2FA.
