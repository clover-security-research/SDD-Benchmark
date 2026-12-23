# Channel Feeds Validation Guide

Use this guide after implementation. It covers the beta feed-in and feed-link flows, then the GA OPML transfer flow. See [the data model](data-model.md) and [HTTP contract](contracts/channel-feeds-http.md) for record and response details.

## Prerequisites

- A provisioned Zulip development environment with PostgreSQL and RabbitMQ running.
- The implementation migrations applied and the new channel-feed worker running.
- For credential-storage scenarios, a test/development encryption key configured through the instance secrets configuration. Do not put a real source credential in shell history or test fixtures.
- For company-network scenarios, an isolated test network and the dedicated company-network transport configured. Do not aim tests at arbitrary internal production services.
- Backend HTTP requests to sample feed sources mocked in automated tests. Manual live-source checks may use a controlled public feed.

## Beta scenario: preview, create and poll a channel feed

1. Start Zulip locally with `./tools/run-dev` and sign in as a user allowed to add feeds.
2. Open a channel's feed settings and preview an RSS, Atom or JSON Feed URL. Confirm the preview shows exactly the newest three items with the selected topic template.
3. Save the feed without a custom name/topic. Confirm both defaults use the source title and only three messages are posted on the initial baseline.
4. Trigger a later poll or wait one configured interval after a new source item is available. Confirm the new item is posted once, in the configured topic, under Feed Bot.
5. Use a fixture with more than ten new items. Confirm the poll posts at most ten individual item messages plus one summary and records all observed identities.
6. Edit the URL, topic or interval and poll again. Confirm the same feed and creator remain, previously seen items are not posted again, and the feed panel shows host, topic, status, creator and interval.

Expected result: source activity appears in the target channel within one poll interval without blocking the interactive request path or attributing messages to the configuring user.

## Beta scenario: authentication, failure handling and network boundary

1. Preview and save a test feed requiring Basic authentication and another requiring a header token. Confirm credentials are accepted on create/update and later API/list/UI responses show only that authentication is configured.
2. Inspect audit records, application logs, rendered HTML and error responses for the test fixture's credential strings; confirm none are present.
3. Run the same create/update attempt with credential encryption unavailable. Confirm the operation fails with a clear explanation while an unauthenticated feed can still be created and fetched.
4. Return controlled HTTP errors for three polls. Confirm one notice is posted with bounded, redacted detail. Continue the failure timeline through seven days and confirm the feed pauses and the existing notice is updated.
5. Mock redirects including a permanent redirect and a redirect to a disallowed destination. Confirm the permanent destination is saved only after validation, every hop is checked, and the disallowed target is never requested.
6. Preview an internal destination through the normal transport and through the explicitly configured company-network transport. Confirm only an administrator-marked feed can use the latter and the channel panel displays its building marker.

## Beta scenario: personal and public feed links

1. From a channel topic and a personal view menu, create feed links. Add each Atom and JSON Feed link to a reader or request it without a Zulip session.
2. Confirm each response includes no more than 50 newest messages, timestamps, sender identity/avatar, rendered content and message permalinks. Confirm the document is valid Atom 1.0 or JSON Feed 1.1.
3. Edit and delete messages in a linked view. Reload the URL and confirm the edit is reflected and the deleted message is absent.
4. Rename/move a topic and rename/archive/unarchive a channel. Confirm the saved links continue to resolve to the intended view. Unsubscribe the owner and confirm the link follows the spec's bearer-link behavior.
5. Reset the owner's feed links and retry old URLs. Confirm no private view content is returned. Deactivate an owner with a live link and confirm the same result.
6. Create a public link only for a web-public channel/topic. Confirm it works without a user-specific token and rejects a non-public view or a channel no longer available to spectators.

## GA scenario: OPML transfer

1. As an organization owner/admin, export the feed list and inspect that the result is OPML 2.0 with name, address, channel, topic, interval and non-secret auth configuration only.
2. Upload the file to a second test organization and inspect the mapping preview. Match same-named channels and select a fallback for unmatched channels.
3. Complete import. Confirm each feed targets the selected channel and imported credentialed feeds wait for fresh credentials before fetching.
4. Repeat export/import as a non-admin and confirm both operations are denied. Submit malformed XML and invalid URLs and confirm preview reports errors without creating feeds.

## Automated validation commands

Run once the implementation files exist:

```bash
./tools/test-backend zerver.tests.test_channel_feeds
./tools/test-backend zerver.tests.test_message_fetch
./tools/test-js-with-node
./tools/lint zerver/models/channel_feeds.py zerver/actions/channel_feeds.py zerver/lib/channel_feeds zerver/views/channel_feeds.py zerver/worker/channel_feeds.py web/src/channel_feeds.ts
```

The feature tests should mock outbound HTTP and cover RSS/Atom/JSON parsing, identity fallback, initial baseline behavior, concurrent/retried polls, fetch bounds, credential secrecy, permissions, audit data, link revocation/deactivation, web-public restrictions, serialized formats, and OPML mapping. The message-fetch suite guards against weakening existing anonymous-message access. The manual UI pass should also inspect narrow and wide layouts, keyboard access, and screen-reader labels for dialogs and menu actions.
