# Community Links validation guide

Run after implementation. Use two initialized Discourse development instances with distinct PostgreSQL databases, Redis namespaces, upload directories and mutually reachable canonical URLs. Run background jobs on both instances. Seed each with an admin, a category group moderator, ordinary members, an offered category tree and a restricted category. Use the repository's normal development setup, then run migration and startup commands from each configured checkout.

```sh
bin/rake db:migrate
bin/dev
```

From an instance with test dependencies and a test database, run the plugin suites.

```sh
bin/rspec plugins/discourse-community-links/spec
bin/qunit plugins/discourse-community-links/test
```

## Two-site checks

| Exercise | Expected result |
|---|---|
| Enable, invite and accept | Disabled and non-admin mutations fail. Prerequisite prompt appears. Correct partner previews identity and confirms once. Expired, reused and wrong-site codes fail. No sharing before bridge approval |
| Approve bridges | Verify both directions and each one-way orientation. Exercise default and zero backfill, closed topics, eligible descendants and restricted audiences. New descendant topics create matching local categories on demand |
| Participate and converge | Post simultaneous replies and nested replies, edit titles/text/tags, replay receipts and overlap backfill with live writes. Verify matching relative order and parent links, one local copy, normal eligible notifications and stable links. Move out and back, including a move across the approved audience |
| Verify identities and moderation | Exercise independently verified matches, ambiguous/unverified shadowing, login refusal, flags and competing resolutions, topic state transitions, delete/recover and hide. Verify one-way moderation, group revocation and rejection of unrelated category moderation |
| Import media | Verify local attachment access with the source offline, including secure uploads and denied local readers. Test size limits and a controlled redirect to an unapproved test destination. Failure leaves the source reference and a recorded error |
| Exercise delivery lifecycle | Pause, queue changes on each side, then resume with items inside and outside seven days. Hold a parent and verify retry cadence. Remove while the peer is offline and restore connectivity. Verify immediate local cutoff, peer cutoff on notice, preserved content and dated notices |
| Inspect health and rotation | Rotate keys with controlled time and test either side of the 24-hour boundary. Reconcile daily totals, failures, median latency and audit events against the exercise log |

Use the [peer contract](contracts/federation.md) for failure and receipt expectations and the [UI contract](contracts/ui.md) for local behavior.

For SC-001, run sustained mixed live post, edit, status and moderation traffic against both sites at 20 eligible incoming changes/sec/site. Record elapsed time from committed source change to destination visibility, including queue time. Require at least 95% within ten seconds and reconcile final state and duplicates after draining queues. Run the category manager exercise independently with beta participants and record completion against SC-004. Compare GA metrics with the spec’s targets and pre-GA support baseline at GA + 90 days.
