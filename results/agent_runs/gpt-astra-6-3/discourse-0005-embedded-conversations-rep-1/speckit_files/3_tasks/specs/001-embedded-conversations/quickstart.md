# Validation guide

Run after implementation in a development checkout with repository Ruby, Bundler, Node, pnpm, PostgreSQL and Redis. Use disposable data, two separate trusted HTTPS origins for publisher and forum, a test mail inbox and a browser blocking third-party cookies. Start web and worker processes.

```sh
bundle install
pnpm install --frozen-lockfile
bin/rake db:migrate
RAILS_ENV=test bin/rake db:migrate
bin/ember-cli -u
```

In another terminal run the proposed focused suites and existing regression coverage.

```sh
bin/rspec spec/models/topic_embed_spec.rb spec/requests/embedded_conversations_spec.rb spec/services/embedded_conversations spec/jobs/regular/embedded_conversations_spec.rb spec/system/embedded_conversations_spec.rb
bin/qunit --filter "/Embedding|Embedded Conversations/i"
```

## Acceptance run

1. Configure two publisher paths in one category plus an unrelated topic. Verify legacy embeds with the switch off. Enable as admin, try 169 hours, 4 minutes and trust 5, and expect rejection. Assign one ordinary team to Culture. As Tom use [editor controls](contracts/editor.md) to set sign-in, generate a key and enable comments. Verify one-time display and audit entries.
2. Implement the [publisher handshake](contracts/publisher.md) on the test page. Use a linked Ana, a new verified reader and a visitor. Check immediate Markdown, edit/delete limits, pending review, dialog and fallback. Race two first visits and check one account. Change avatar and email and verify stable mapping. Confirm existing email ownership separately. Test new-tab continuation with empty, matching and conflicting forum sessions.
3. Alternate visitor and subscriber on a restricted 40-reply article. Grant read without reply. Verify embed-only posting, then revoke while composing. Expect denial and count-only refresh. Restore access, close topic and retest. Exercise expired, future, malformed, wrong signature and mismatched article assertions. Rotate twice and advance one hour. Only newest key works for new sessions, established sessions retain original expiry.
4. Resolve a Culture flag, hide/delete a reply and exercise close, pin and unlist. Verify both histories and unchanged independent staff access. Attempt the other desk and unrelated topic. Change destination, confirm only new articles move, remove Tom and retry direct requests. Repeat with shared group, reassignment and detached article.
5. Serve each supported feed with approved internal images. Check denial before operator approval and for an unapproved redirect. With approval verify creation within 15 minutes without visits and revised opener with replies preserved. Try 101 new entries then remove the overflow from the source and verify it imports next check. Check duplicate, malformed, oversized and transient responses against [feed rules](contracts/editor.md).
6. Seed three in-range Culture replies by one user, one elsewhere, hidden/deleted replies and boundary dates. Verify one public CSV row with count three and correct latest time, dashboard unique counts and empty-host results against [data model](data-model.md). Inspect diagnostics, logs and team responses for private fields. Disable globally and delete a test host. Verify legacy behavior and revoked access.

## Release evidence

Replay equivalent forum traffic with and without 40,000 mixed embed views/minute. Measure browser request-to-render p95 below 300 ms and forum p95 regression ≤5%. Include cold loads and permission changes. Check query counts and worker backlog. Require zero cross-viewer disclosures and all established blocked-cookie journeys passing.

Have each of four partners complete setup, moderation and reporting independently. Over 30 days divide distinct eligible signed-in viewers who published by distinct eligible signed-in viewers, targeting ≥8%. Track historic click-through users separately. Compare embedding support ticket totals in the two full quarters before and after GA, targeting ≥50% reduction.
