# Quickstart: Validating Message Review

Prerequisites: provisioned dev environment (`./tools/provision`), `MESSAGE_REVIEW_ENABLED = True` (dev default).

## Automated
```bash
./tools/test-backend zerver.tests.test_message_review zerver.tests.test_message_review_links \
  zerver.tests.test_message_review_classifier zerver.tests.test_openapi zerver.tests.test_event_system
./tools/test-js-with-node message_review
./tools/lint
```

## Manual scenarios (dev server: `./tools/run-dev`)
1. **Hold & approve (US1)**: as Iago set `#general` policy "new members"; as a new user (e.g. Cordelia with recent `date_joined`) post; confirm only sender and reviewers see it ("Waiting for review"), nothing in search/unread for others; approve as Iago and confirm delivery with original timestamp.
2. **Sender flow (US2)**: edit twice, withdraw a second message, claim as reviewer and watch label flip to "In review"; exceed 20 pending.
3. **Queue (US3)**: two reviewers, three channels; claim/hand-off/bulk (51 items refused); expiry via `./manage.py` cron helper in a test.
4. **Email (US4)**: `/emails` dev page for digest; open link with no session — verify no state change on GET, change only on confirm; replay as second reviewer ("Already approved by…"); tamper with token.
5. **Trust (US5)**: approve & trust with no skip group → group "<channel> trusted senders" created; next post delivered; hidden for shared groups.
6. **Config (US6)** and **Classifier (US7)**: run a local stub classifier; confirm blocked until allowed in dev Smokescreen config; test button output limited to 2,000 chars.
7. **Notifications (US8)**: badge live-updates; push payload contains only counts/channel names.
8. **Flag/default off (SC-009)**: with policy off, behaviour identical; with flag off, endpoints refuse non-off policy.

UI checks follow `.claude/rules/ui-testing.md` (themes, narrow widths, RTL/long text) using the visual-test skill.
