# Quickstart: Message Review Validation

This guide defines the focused checks to run after implementation. It is not a substitute for the full acceptance scenarios in [spec.md](spec.md); the model and operation details are in [data-model.md](data-model.md) and [contracts/review-api.md](contracts/review-api.md).

## Prerequisites

- Provisioned Zulip development environment and database.
- A test organization with a channel, sender, channel administrator, reviewer group, skip-review group, and organization administrator.
- A responsive browser session and the development email log at `/emails`.
- For classifier checks, a test HTTP endpoint capable of returning each supported verdict, delaying, and returning a connection/server error.

Start or update the local environment using the repository's normal setup workflow:

```bash
./tools/provision
./tools/run-dev
```

## Focused automated checks

Run the feature backend tests, frontend unit suite, and event/API schema checks after they are added:

```bash
./tools/test-backend zerver.tests.test_message_review
./tools/test-js-with-node
./tools/check-schemas
```

Run the relevant browser e2e suite with the repository's e2e runner once the feature suite is added. Run focused lint on changed Python, TypeScript/JavaScript, templates, and OpenAPI files.

## End-to-end scenarios

1. **Policy and privacy**: Send to a channel with review off, then enable each policy and send as guest, new member, trusted sender, administrator/moderator, bot owner, and ordinary member. Confirm delivery/hold results. Confirm the send response preserves required fields and carries the held status/review ID. Confirm a client without the review capability receives a clear error. Before approval, verify a non-reviewer cannot retrieve text or attachments through channel history, message retrieval (including the reserved ID), search, unread state, event stream, or direct attachment URL.
2. **Sender lifecycle**: Submit a held item and confirm the sender sees the pending timeline row at the original conversation position. Edit content, topic, and attachments; withdraw; restore the content into compose; verify reviewers see the latest revision and non-reviewers do not.
3. **Review queue**: Create items on multiple channels. Confirm oldest-first ordering and all required metadata; claim, let a claim lapse, hand off outside the normal group, resolve, and release as organization administrator. Bulk approve/reject selections of 50 and 51 items and check per-item results.
4. **Approval and notifications**: Approve the latest edited version and confirm it appears once as a regular sender-authored message at the original time. Confirm mention/alert notifications are deferred until approval. Confirm rejection and withdrawal never fan out to channel members.
5. **Email links**: Keep a sender offline for 15 minutes and verify one sender email. Verify reviewer digest batching and the 10-minute minimum. Open an action link without login, confirm the selected action by POST, then revisit it and verify final-state display. Race two actions and confirm only the first resolution wins. Verify link scanners issuing GET cannot mutate state.
6. **Classifier**: Test endpoint success and readable error reporting. Exercise approve/reject/review, 10-second timeout, one retry after 30 seconds, and stale response after an edit. Confirm classifier credentials and unrelated organization data are not returned or logged.
7. **Retention and limits**: Verify the 20th pending submission succeeds and the 21st is rejected under concurrent sends. Expire an unresolved item at 14 days, preserve rejected content for 30 days, then verify cleanup removes content/attachments while retaining non-content audit data.
8. **Responsive UI**: Verify the queue, item actions, settings, and sender row at 1920px, 1280px, tablet, and 480px. Check empty/large queues, long translated labels, RTL layout, keyboard navigation, screen-reader labels, permissions, dark/light themes where colors are used, and live updates.

Expected result: all acceptance behavior matches the spec; unauthorized users cannot retrieve held text or attachments through any ordinary or review-specific path; approved content enters the normal message system exactly once; all resolution paths leave an auditable outcome.
