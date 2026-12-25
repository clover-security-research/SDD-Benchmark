# Quickstart: Validating Embedded Conversations

See [data-model.md](./data-model.md) and [contracts/](./contracts/) for shapes. This guide only says how to check the feature.

## Prerequisites

```bash
bin/rails db:migrate                    # dev and test DBs
bin/rails runner 'SiteSetting.embed_conversations_enabled = true; SiteSetting.enable_category_group_moderation = true'
```

Create an `EmbeddableHost` for `localhost:4200` or a test host. Name a group as its team, generate a key from the host page, and enable commenting.

## Automated checks

```bash
bin/rspec spec/lib/embed_reader_proof_spec.rb spec/services/embed_conversations \
  spec/requests/embed_controller_spec.rb spec/requests/embedding_hosts_controller_spec.rb \
  spec/models/embeddable_host_spec.rb spec/jobs/embed_check_feed_spec.rb
bin/rspec spec/system/embed_conversations_spec.rb
bin/qunit frontend/discourse/tests/acceptance/embedding-host-test.js
bin/lint --fix <changed files>
```

## Manual scenarios

1. **US1**: Sign a proof (sample script) for an existing account's verified email, load a test page with `embed.js` and `readerProof`. Expect "Commenting as <username>". Post a comment and it shows at once. Repeat with a new email and an account is created and reused. Open the full discussion in a new tab and you are signed in.
2. **Invalid proofs**: tamper with the signature or `host`, set `exp` in the past, set `exp - iat` > 24 h, or use a staff email. Expect a visitor view with **Sign in to comment**, and no account change.
3. **US2**: Put the topic in a group-restricted category. Load as a member (comments), an outsider and a visitor (count and teaser only). Check the responses carry no `Cache-Control: public` and that the HTML shell has no comment text.
4. **US3/US4**: As a non-staff team member, open the host page via the user menu, rotate the key (the old key works for 1 hour), change the category, flag a comment and handle it from the review queue. Confirm the old category's grant is removed, but an admin-made grant stays.
5. **US5/US6**: Serve a feed with 3 new entries and 1 foreign link. Confirm 3 topics and the status panel. A private-IP host fails until an admin sets Intranet. A team member cannot set it.
6. **US7**: Download the CSV, confirm columns, and grep for `@` and IP patterns (expect none). Confirm the staff action log entry.
7. **Switch off**: with `embed_conversations_enabled` off, confirm the embed behaves as before.

## Expected outcomes

All specs pass. Success criteria SC-003 and SC-008 are covered by adversarial request specs (cross-host topic, restricted category, staff link, email and IP absence).
