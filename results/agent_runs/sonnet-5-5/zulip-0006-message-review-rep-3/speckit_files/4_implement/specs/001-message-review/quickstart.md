# Quickstart: validating Message Review

Prerequisites: provisioned dev environment (`./tools/provision`), dev server via `./tools/run-dev`. Contracts: `contracts/`; entities: `data-model.md`.

## 1. Automated checks

```bash
./tools/test-backend zerver.tests.test_message_review \
  zerver.tests.test_message_review_email zerver.tests.test_message_review_classifier \
  zerver.tests.test_message_send zerver.tests.test_streams zerver.tests.test_events
./tools/test-js-with-node          # includes message_review* node tests
./tools/lint                       # includes mypy and tsc
./tools/test-migrations
```

Expected: all pass; policy-off regression (SC-008) covered by unchanged `test_message_send`.

## 2. Manual scenarios (dev server, users `hamlet`, `cordelia`, `iago`, `othello`)

1. **Hold/approve/reject (US1)**: In Denmark → Permissions → Review, set policy "new members" (age `hamlet` below the threshold in the shell). Send as `hamlet`; confirm "Waiting for review" label, nothing for `cordelia` in feed, unread, search, inbox. Approve as `iago`; confirm delivery with original time. Repeat and reject with a reason.
2. **Edit/withdraw (US2)**: edit twice and check live queue update; resolve with a stale version and see the re-confirm prompt; withdraw and check restore-to-compose.
3. **Queue (US3)**: two reviewers claim exclusivity; advance time 30 min (test helper) for lapse; hand-off with note; bulk-resolve 50.
4. **Trust (US4)**: Approve & trust as a reviewer without group permission; next message delivers immediately.
5. **Email (US5)**: `/emails` dev view; open links signed out; GET alone changes nothing; sender link cannot approve.
6. **Classifier (US6)**: run a stub (`tools/` test server or the unit-test HTTP mock) returning each verdict, 500, timeout; use Test button.
7. **Mentions (US8)**: mention a user and alert word in a held message; verify no notifications before approval, all after.
8. **Policies/edges**: guests, everyone (admins/moderators/skip group exempt), off, bot with owner, DM unaffected, pending cap of 20.

## 3. UI checks

Follow `.claude/rules/ui-testing.md` and `.claude/skills/visual-test/SKILL.md`: light/dark, narrow widths, RTL/long names, all label states.
