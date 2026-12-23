# Quickstart: Embedded Conversations Validation

This guide is for validating an implementation in a local Discourse checkout. It does not configure production hosts or perform external deployment. Use a disposable test instance and synthetic reader accounts.

## Prerequisites

- A working Discourse development environment with database, Redis, Sidekiq, and frontend dependencies installed.
- The Embedded Conversations site setting enabled on the local instance.
- A registered embeddable host using a test publisher origin, a category, an assigned group, and a generated host signing key.
- A test article URL mapped to a topic, plus one public category and one group-restricted category.
- A local assertion signer that follows [the reader assertion contract](contracts/reader-assertion.md). Use only synthetic email addresses and profile values.

The data boundaries and expected relationships are described in [data-model.md](data-model.md). Public and authenticated request behavior is described in [the runtime contract](contracts/embed-runtime.md).

## Focused automated validation

Run the focused server-side and browser suites after implementation:

```bash
bin/rspec spec/requests/embed_controller_spec.rb
bin/rspec spec/requests/admin/embeddable_hosts_controller_spec.rb
bin/rspec spec/models/embeddable_host_spec.rb spec/models/topic_embed_spec.rb
bin/rspec spec/requests/embedded_conversations spec/system/embedded_conversations
bin/qunit frontend/discourse/tests/unit/services/embed-auth-flow-test.js
```

The new request/system directories should cover the session exchange, account linking, host team authorization, moderation, feeds, activity, and CSV paths. If a focused suite is split into individual files during implementation, run those files directly as well.

## End-to-end scenarios

### 1. Existing reader identity and comment round trip

1. Create a synthetic forum user whose email is verified and a host reader assertion with the same verified email.
2. Load the test article embed from the registered publisher origin and send the assertion using the exact-origin message contract.
3. Confirm the embed shows the forum username/avatar and that no email appears in the browser response or host management view.
4. Submit a comment, refresh the conversation, edit it, then delete it within the normal forum limits.
5. Open the full discussion and confirm the top-level handoff lands on the same forum account.

**Expected**: One `(host, external subject)` link exists; all posts are ordinary Discourse posts owned by that user; native limits and history apply.

### 2. New identity, invalid assertions, and key rotation

1. Sign a valid assertion for a new synthetic reader and confirm an account is created with the host-verified email confirmed.
2. Present expired, malformed, unverified-email, wrong-audience, unknown-key, and over-age assertions; confirm none authenticate or write.
3. Rotate the host key. Confirm the new value is shown only in the rotation response, the prior key works for one hour, and it fails after the overlap.
4. Confirm a runtime token issued before rotation remains usable through its expiry, subject to current host settings.

**Expected**: Stable host identity is never relinked when a later assertion changes email; anonymous public reads remain available where permitted.

### 3. Category privacy and host-team moderation

1. Load a public article anonymously and confirm comments display with the configured sign-in path.
2. Load a restricted article as an unauthorized reader; inspect markup, JSON, and network responses for comment or author leakage.
3. Join the assigned host group and verify the member can manage that host and moderate its mapped topics. Remove the member and repeat.
4. Place an unrelated topic in the same category and verify the host team cannot read or moderate it through UI or direct request.
5. Change category/team assignments and verify access follows current relationships without affecting another host sharing a category/group.

**Expected**: Category visibility is rechecked on subsequent loads; the teaser includes the allowed count and “Members can join this conversation”; management rights follow group membership; unrelated category topics stay protected.

### 4. Feed polling and intranet bounds

1. Point a host at a controlled RSS, Atom, then sitemap fixture containing a new article and a changed article.
2. Trigger a scheduled poll and confirm the new article gets a conversation and the changed entry updates its existing one.
3. Confirm the host view reports the latest time/status/count and a response excerpt no longer than 2,000 characters.
4. Test a response over 5 MB, more than 100 new entries, malformed XML, an out-of-host article URL, and a redirect to an unrelated private address.
5. Repeat with the exact configured internal feed/article origins and the intranet option enabled, then test an unconfigured internal destination.

**Expected**: Oversized, malformed, over-limit, out-of-host, and unrelated private destinations are not imported; only the explicit host-scoped intranet resources can be fetched.

### 5. Activity and privacy-safe report

1. Add comments from multiple synthetic readers on several host articles and generate signed-in view/full-discussion events over a controlled 30-day window.
2. Open host activity and download reports for periods containing and excluding those comments.
3. Inspect CSV headers and rows, and inspect action history for the download.

**Expected**: Activity shows per-article counts, distinct active readers, signed-in readers, and the open-discussion proportion. CSV contains one row per commenter and public profile/count/timestamp fields only; email and IP are absent.

## Browser checks

- Test the embed in current browsers with third-party cookies blocked; assertion login and comment writes should still work through the in-memory bearer flow.
- Test the default off state and ensure existing embeds retain their prior behavior.
- Check responsive host-team screens, focus/keyboard use, translated UI labels, and stale composer feedback after commenting is disabled.
- Check that all feed and activity response data is escaped and that personal responses are marked private/no-store.

## Execution record

Focused RSpec, QUnit, and `bin/lint --fix` commands were attempted for the implementation. They could not start because this checkout has no Ruby executable (`/usr/bin/env: ruby: No such file or directory`), which also prevents the repository's QUnit and lint wrappers from running. `pnpm build` and `pnpm lint:types` were attempted, but the available Node 22.20.0 is below the repository requirement (`^22.22.0`), and the missing dependencies leave `rolldown` and `tsc` unavailable. The iframe system test and browser acceptance tests therefore remain unexecuted here. `node --check frontend/discourse/scripts/js/embed-application.js` and `git diff --check` pass. Run the focused commands above in a normal Discourse development environment before release.
