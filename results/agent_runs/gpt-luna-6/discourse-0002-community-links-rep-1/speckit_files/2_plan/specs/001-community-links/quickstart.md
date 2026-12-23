# Quickstart: Community Links Validation

Use this guide after Community Links has been implemented. It validates the versioned peer interface in [contracts/community-links-v1.yaml](contracts/community-links-v1.yaml) and the entities and lifecycle in [data-model.md](data-model.md).

## Prerequisites

- Two development Discourse sites running the same build, each with its own PostgreSQL database and Redis/Sidekiq.
- HTTPS connectivity between the sites for protocol and media tests. Configure the receiving site's test host allowlist explicitly for upload scenarios.
- On both sites, enable category group moderation. Enable Community Links on the site under test; defaults should be 10 links, 25 MB per upload, and 30 backfill topics.
- A site administrator on each site and category managers for the categories used in bridge tests.

## Automated checks

From the repository root, run the feature's model, service, request, and job specs:

```bash
bin/rspec spec/models/community_links spec/services/community_links spec/requests/community_links spec/jobs/regular/community_links
```

Run the admin and category bridge frontend tests after their paths have been added:

```bash
bin/qunit frontend/discourse/tests/acceptance/admin-community-links-test.js
bin/qunit frontend/discourse/tests/acceptance/category-community-bridges-test.js
```

Run targeted lint after implementation:

```bash
bin/lint --fix --recent
```

## Two-site scenarios

1. **Invite and bridge**: On Site A, create a seven-day invitation. Redeem it from Site B, inspect Site A's identity on Site B, and accept as Site B's administrator. Confirm the code cannot be reused and that neither site displays it again. Propose a bridge as a category manager, accept it as the partner category manager, and verify that no content moved before both acceptances.
2. **Direction, ordering, and normal rendering**: Create a two-way bridge and a topic on each site, then reply cross-site, edit a post, rename/move a topic within the bridged tree, change tags/status, and delete/recover a post. Confirm each site has one ordered conversation, locally cooked content, normal search/list/notification behavior, and no echoed duplicate events. Repeat with `send_only` and `receive_only` and verify the reverse direction is blocked.
3. **Backfill and subtree**: Set backfill to zero and accept a bridge; verify no old topics transfer. Set it to a positive count, include closed topics among the most recent records, and accept another bridge; verify exactly the configured count per permitted direction. Add a child category under the bridged root and verify it maps without a new bridge proposal.
4. **Identity and moderation**: Mirror a post by an author with an active local match and one without a match. Confirm raw email is absent from protocol records, the active match uses the local account, and the unmatched author is a partner-scoped non-login identity. Toggle partner moderator status and verify only the bridged category permission changes. Resolve a mirrored flag on either site and confirm the other representation is resolved.
5. **Media**: Mirror an allowed image and attachment and verify each receiving post uses its local upload. Make the source unavailable and confirm the local copy still opens. Try an over-limit file, an unannounced host, a redirect to an unapproved host, and a failed download; confirm rejected media is not fetched, the rest of the post remains, and link activity reports the issue.
6. **Pause, rotation, and removal**: Pause a bridge, create eligible activity, and confirm it is held for at most seven days. Resume before expiry and verify ordered, deduplicated delivery. Rotate credentials and test old/new acceptance during the 24-hour overlap. Remove the link, verify no new activity is generated, confirm already mirrored content remains, and test that only pre-removal deliveries are accepted during the 72-hour grace period.
7. **Staff audit and operational target**: Confirm link and bridge invitations, acceptances, removals, pauses, and secret rotations appear in staff activity history without credentials or raw email. Generate eligible events under design-partner test volume. Compare event creation and receiving apply timestamps; verify at least 95% apply within 10 seconds. In link activity, confirm per-direction recency, daily inbound/outbound volume, failures/reasons, and median latency.

## Expected outcome

All automated checks pass; the two sites agree on bridge direction, event order, and mirrored object mappings; retries do not duplicate content; authorization and host policy are enforced on the receiving side; and link activity exposes the delivery health required by FR-028 and SC-001.
