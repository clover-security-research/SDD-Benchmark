# Quickstart: Embedded Conversations Validation

## Prerequisites

- A development Discourse site with database, Redis, and Sidekiq available.
- The feature enabled by an administrator in site settings.
- One embeddable host with a destination category, a host team group, and a generated reader key available to a server-side test/integration harness.
- A host article URL mapped to a topic in that category; for restricted-access scenarios, configure the category's normal group read restriction.
- A test reader identity with a stable host reader ID and a verified email. Keep the host signing key on the host backend and out of browser code.

## Focused automated validation

Run the existing embed, host, and import regression coverage together with the feature coverage added during implementation:

```bash
bin/rspec \
  spec/requests/embed_controller_spec.rb \
  spec/models/embeddable_host_spec.rb \
  spec/models/topic_embed_spec.rb \
  spec/requests/admin/embeddable_hosts_controller_spec.rb \
  spec/requests/embedded_conversations \
  spec/services/embedded_conversations \
  spec/jobs/scheduled/embedded_conversations
```

Run the embed interface tests added with the frontend implementation:

```bash
bin/qunit frontend/discourse/tests/acceptance/embedded-conversations-test.js
```

The new feature test locations above are expected to be introduced during implementation. Request/service/job tests should cover signature expiry and host binding, repeat linking and concurrent first use, key rotation/session survival, permission filtering and safe counts, post validations, feed caps/updates, intranet redirect checks, team-scoped moderation, report aggregation, and export redaction.

## End-to-end scenarios

1. **Reader identity and comment**: As a signed-in host reader with a valid host assertion, load the article iframe. Confirm the mapped forum username appears, submit Markdown, and confirm the post appears immediately under that identity. Open the full discussion and confirm the same user is signed in.
2. **Anonymous and invalid credential**: Load without an assertion and with an expired/wrong-host assertion. In both cases confirm the embed remains readable where category rules permit, writing is unavailable, and the host sign-in action is shown.
3. **Restricted category**: Compare an authorized reader with an unauthorized visitor. The authorized reader sees posts and may comment when enabled. The visitor sees only the permitted count and members-only notice. Change membership and reload; content access follows the new membership.
4. **Host team operations**: As an assigned group member, change host sign-in URL, commenting, feed, intranet state, and an allowed destination category. Verify an unassigned user cannot view or modify that host, and a team member cannot select a category where the group cannot create topics. Confirm key rotation reveals the new key once and accepts the previous key for one hour while existing embed sessions continue.
5. **Moderation**: Flag a host article comment and handle it as an assigned team member. Verify hide/delete/close/pin/unlist actions apply to that host's article conversation only; remove or change the team assignment and confirm effective access updates.
6. **Feed and reporting**: Configure RSS/Atom or a last-modified sitemap, run the scheduled check, and confirm a new eligible article imports and an updated entry revises its opening post without changing topic identity. Confirm oversized/invalid feeds fail within bounds and show a sanitized latest status. Check 30-day activity and export a period; verify no email or IP is present and that the export is logged.

## Expected outcome

All documented scenarios pass with the global setting enabled. With it disabled, the existing embed behavior remains unchanged. Restricted post content and identities never appear to unauthorized readers, host team pages/exports contain no email or IP, feed checks stay within configured limits, and ordinary forum post/moderation protections remain active.

