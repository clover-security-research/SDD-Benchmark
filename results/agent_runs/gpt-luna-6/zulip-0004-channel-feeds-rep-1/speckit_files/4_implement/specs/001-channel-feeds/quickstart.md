# Channel Feeds: Quickstart Validation

This guide validates the channel-feed management flow and the two external
reader formats after implementation. It assumes a provisioned Zulip
development environment with the channel-feed feature enabled.

## Prerequisites

- A local Zulip development database and worker environment.
- An organization with one owner/admin and at least two members.
- One public channel, one private channel, and one topic in each.
- A supported sample source for RSS, Atom, and JSON Feed, including a
  credential-protected source for the auth path.
- A browser and an Atom/JSON Feed reader or a command-line HTTP client.

Start the development environment from the repository root:

```bash
./tools/run-dev
```

## Backend validation

Run the focused backend modules once implementation adds them:

```bash
./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_view_feeds
```

Expected outcomes:

- RSS, Atom, and JSON Feed previews show three newest formatted entries.
- Parse failures include the HTTP status and no more than 2,000 response-body
  characters; fetch failure notices contain no more than 500 characters.
- Creating a feed posts only three initial entries, and the next simulated
  fetch posts only unseen items, at most ten individually plus one summary.
- Editing destination, URL, topic, interval, or credentials preserves the
  feed identity and prevents reposting seen items.
- Feed management permissions allow the creator, channel subscribers, and
  organization administrators as specified, while the realm group setting
  controls creation. A non-admin cannot enable company-network fetching.
- Credential values do not appear in list/get responses, logs, audit entries,
  or export data. Redirect count, destination checks, and response limits are
  enforced.
- Personal reader links return only their saved view, stop working after
  reset/deactivation, and continue to resolve after rename/archive/unarchive
  and subscription changes. Public links return content only while the
  channel/topic remains web-public.
- Both serializers return at most 50 current messages. Edits are visible and
  deleted messages are absent on the next response.

## Browser flow: add and maintain a channel feed

1. Sign in as a user allowed to create feeds and open channel settings.
2. Preview a supported source and verify the three entries and destination
   topic formatting.
3. Save it with the default interval; verify the three newest entries appear
   as messages and older source entries do not arrive on a later poll.
4. Add a new source entry and allow one interval plus up to one minute for the
   scheduled fetch. Verify the new message appears in the configured topic.
5. Sign in as another channel subscriber. Pause, resume, edit, and delete the
   feed; verify the feed list's state and that an edit does not repost history.
6. As an owner/admin, mark a test source as company-network, verify the marker
   in the feed list, then remove the designation and verify it is no longer
   shown.

## Reader flow: public and personal views

1. In the channel or topic view menu, copy a public reader link for a
   web-public channel/topic. Open its Atom and JSON Feed URLs without a Zulip
   session and verify message, sender/avatar, timestamp, and message links.
2. Copy a personal link for a topic and for a private view. Open each in a
   reader without signing in; verify each returns only its saved view.
3. Rename/move the topic, archive and unarchive the channel, and change the
   owner's subscriptions. Verify the personal URL still resolves to its saved
   view.
4. Edit and delete a message. Fetch the reader URL again and verify the edit
   appears and the deleted message is absent.
5. Reset the owner's feed links and retry an old personal URL. Verify no
   private message content is returned. Deactivate a separate test owner and
   verify that owner's personal URL also stops working.
6. Change a web-public channel to private and fetch its public URL again.
   Verify the endpoint denies the request and does not return cached private
   content.

## General-availability OPML flow

1. Export feed definitions as an organization administrator and inspect the
   OPML for names, URLs, channel/topic, interval, and non-secret auth metadata.
2. Confirm no password, token, custom-header value, or encrypted credential
   appears in the file.
3. Import it into a test organization. Map matching channel names, choose a
   fallback channel for unmatched names, and verify invalid and duplicate
   entries are reported without duplicate posts.
4. Re-enter any required secret and verify polling succeeds afterward.

## Performance validation

With a representative test dataset of hundreds of feeds and hundreds of
reader links, measure p95 response time for popular view feeds and ordinary
message activity concurrently. Target p95 under two seconds for feed requests
and confirm polling queue delay does not exceed the configured interval plus
one minute.
