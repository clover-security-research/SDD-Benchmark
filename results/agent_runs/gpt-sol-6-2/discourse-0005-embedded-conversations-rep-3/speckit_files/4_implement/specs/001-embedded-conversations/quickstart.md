# Quickstart validation

Use a development Discourse install with PostgreSQL, Redis, the checkout's Ruby and Node versions, Bundler, pnpm and a browser with third-party cookies disabled. Run these commands from the repository root after implementing the plan.

```sh
bundle install
pnpm install --frozen-lockfile
bin/rake db:migrate
bin/rails server
```

Run a local background worker and scheduler using the development install's normal Sidekiq setup. Serve a publisher fixture from a separate HTTPS origin, using local certificates trusted by the browser and application. Prepare two hosts sharing one category, an ordinary topic, a restricted category, an admin, two independent editor groups, a verified existing reader, a new reader, and a signed-in nonmember. For private-feed validation use a self-hosted test instance and operator-approved local feed, article and image fixtures.

Run the existing regressions and extend them alongside the implementation.

```sh
bin/rspec spec/requests/embed_controller_spec.rb spec/models/topic_embed_spec.rb
bin/rspec spec/requests/admin/embedding_controller_spec.rb spec/requests/reviewables_controller_spec.rb
bin/rspec spec/system/topic_embed_spec.rb
bin/qunit --filter "Embedding"
```

| Scenario | Steps and expected results |
| --- | --- |
| Flag and public embed | Open the legacy article with the flag off. Enable the flag, enable commenting for one host, and load signed out. Existing URL and styling options still work. Test callback precedence and the URL fallback. |
| Reader flow | Supply valid credentials for the existing and new readers. Confirm existing profile reuse, one new confirmed account, stable repeat linking after publisher-side email changes, Markdown reply, immediate ordered refresh, edit and delete. Check avatar creation and eligible change. Use **Open full discussion** to arrive in a new tab signed in as that reader. |
| Access | Reopen restricted articles as eligible member, nonmember and visitor. Confirm count-only redaction for the latter two. Add and remove membership, then reload and repeat direct write authorization checks. Confirm read access permits the embedded reply exception in a reply-restricted category. Confirm closing the topic or disabling commenting blocks the corresponding writes. |
| Credentials | Check missing, expired, malformed and wrong-host credentials, article substitution, account-link conflicts, privileged account prior linking, and one-use continuation. Rotate twice and verify only the immediate predecessor works during its hour. Existing scoped sessions respect original expiry. |
| Delegation | Update host configuration as editor, admin and unrelated user. Verify category selector and server validation, key disclosure, audit records, and future-import destination. Flag replies on both hosts and the ordinary topic. Verify queue, counts and direct actions remain host-scoped after team membership or assignment is removed. |
| Feed | Publish new and changed entries in each supported format. With default cadence confirm the next check imports new entries within 15 minutes and updates the same opener. Exercise overlap, duplicate entries, off-host entries, caps and failures. Verify that approved private assets import, unapproved destinations are denied, and diagnostics are bounded and safe. |
| Reporting | Seed multiple hosts and dates. Check article counts, distinct commenters, signed-in readers and successful continuations. Validate CSV columns, date bounds, host scope, and absence of private fields in views, downloads and logs. |
| Load | Replay 40,000 article views per minute with anonymous and authenticated traffic and a representative article mix. Measure p95 for the comment page and count anonymous full renders per article per minute across workers. Target under 300 ms and at most one aggregate full anonymous render per unchanged article per minute at steady state. Check concurrent readers receive their own content. |

Use the [reader contract](contracts/reader.md) and [host operations contract](contracts/host-operations.md) for request inputs and expected output. Record partner completion for SC-004 and SC-005, the SC-001 beta conversion cohort, and SC-002 support volumes for the specified pre-beta and post-GA quarters.

## Working-tree validation

`git diff --check` passed. The local environment could not launch `bin/lint` because Ruby is unavailable on PATH. Rails acceptance, schema regeneration, cross-origin browser tests and load measurements remain pending.
