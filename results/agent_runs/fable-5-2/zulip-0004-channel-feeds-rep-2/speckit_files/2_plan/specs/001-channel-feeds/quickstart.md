# Quickstart: validating Channel Feeds

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

How to check that the feature works end to end once it is implemented. The
commands for the feature's own pieces (management command, test modules) use
the names proposed in the plan and do not exist yet.

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`).
- `./tools/run-dev` running; log in as Iago (administrator), Hamlet (member)
  and Polonius (guest) in the development organization.
- A feed you control. The simplest is a static file served locally, for
  example `python3 -m http.server 9999` in a directory holding `feed.xml`.
  A local address is refused for ordinary feeds by design; for scenarios 1–4
  use a public test feed, or the test suite's mocked responses.
- The development proxy is not Smokescreen, so the direct transport and its
  in-process destination checks are what run here (research R-2).

## Automated checks

Run from the repository root; each takes minutes, so run them in the
background.

```bash
./tools/lint
./tools/test-backend zerver.tests.test_channel_feeds
./tools/test-backend zerver.tests.test_channel_feed_fetch
./tools/test-backend zerver.tests.test_feed_links
./tools/test-backend zerver.tests.test_events zerver.tests.test_openapi
./tools/test-backend zerver.tests.test_message_fetch
./tools/test-js-with-node
./tools/test-migrations
./tools/test-api
```

Expected: all pass; backend coverage for the new modules is complete.
`test_message_fetch` must pass unchanged after the preparatory refactor of
the message fetch view.

## Manual scenarios

### 1. Add a feed (User Story 1)

1. As Hamlet, open a channel's menu, choose **Add feed**, paste the feed
   address, click **Preview**.
   Expected: three newest items, rendered as messages.
2. Save. Expected: exactly three messages from **Feed Bot** in the topic.
3. Add an item to the source and run one scheduler pass:
   `./manage.py enqueue_channel_feed_fetches --once` (with queue workers
   running). Expected: one new message; running it again posts nothing.
4. Preview an address that returns an HTML page. Expected: HTTP status and
   an excerpt shown as plain text; nothing in it is rendered or clickable.
5. As Polonius (guest), or as Hamlet for a channel where only administrators
   may post: the channel is not in the picker, and
   `POST /json/channel_feeds` for it is refused.

### 2. Health (User Story 2)

1. Make the source return 500 and run three scheduler passes.
   Expected: one notice from Feed Bot after the third; none after the fourth.
2. Restore the source; run a pass. Expected: failure count back to zero.
3. Deactivate the feed's creator. Expected: the feed keeps posting and still
   shows the creator.
4. Put an item in the source whose title is `@**all** /poll x`.
   Expected: posted as literal text; nobody is notified; no widget.

### 3. Feed links (User Story 3)

1. As Hamlet, in a private channel topic, choose **Copy feed link**.
   Expected: a warning that anyone with the link can read the view, and a
   link of the form in [contracts/feed-links.md](./contracts/feed-links.md).
2. `curl -i '<link>'` with no cookies. Expected: 200, Atom, newest messages.
   Change `.atom` to `.json`. Expected: the same messages as JSON Feed.
3. Repeat with `-H 'If-None-Match: <etag>'`. Expected: 304.
4. Change one character of `sig`, then change `u`. Expected: the same 404
   both times, identical to `curl` of a link for a user ID that does not
   exist.
5. As Iago, unsubscribe Hamlet from the channel. `curl` the original link
   immediately. Expected: 200 and a valid feed with no entries.
6. As Hamlet, copy the link for **Mentions**; as Iago, do the same. Request
   both within a minute. Expected: each contains only its own user's
   mentions.
7. As Hamlet, **Reset my feed links**. Expected: the old links return 404; a
   newly copied link works.
8. In a web-public channel, **Copy feed link** also offers a public link.
   `curl` it: 200. Make the channel not web-public: 404 on the next request.
9. Check `var/log/` after these requests. Expected: no `sig=` value anywhere.

### 4. Maintain (User Story 4)

1. As Othello (a subscriber who did not create the feed), open the channel's
   feeds panel: pause, change topic, resume. Expected: each takes effect; no
   item is reposted.
2. As Iago, give the feed Basic credentials. As Othello, change the address
   without entering credentials. Expected: saved credentials are removed and
   the form says the feed now has no authentication.
3. As Polonius: the panel shows the feeds with host only and no edit
   controls; `PATCH` is refused.
4. With two browser windows, change a feed in one. Expected: the other
   updates without reload; a non-administrator's window never receives the
   full address.

### 5. Company network (User Story 5)

1. Default settings: preview `http://127.0.0.1:9999/feed.xml` as Iago.
   Expected: refused; no company-network option offered.
2. Set `CHANNEL_FEEDS_COMPANY_NETWORK_ENABLED = True` in
   `zproject/dev_settings.py`, restart, and give the development
   organization the self-hosted plan type. Preview an address on a private
   (non-loopback) address as Iago: the option is offered and the preview
   succeeds with it ticked. As Hamlet: not offered, and refused through the
   API.
3. With the option on, preview `http://127.0.0.1:…`, `http://169.254.169.254/`
   and the server's own host name. Expected: refused in every case.
4. Make the internal feed redirect to another host. Expected: fetch fails;
   stored address unchanged.

### 6. Controls (User Story 6)

1. As Iago, set **Who can add feeds** to administrators. Expected: Hamlet
   has no **Add feed**; the API refuses; existing feeds keep running.
2. Set `CHANNEL_FEEDS_ENABLED = False` and restart. Expected: no feed
   options in any menu; a scheduler pass fetches nothing; every feed link
   returns the same 404.
3. Remove `channel_feed_credentials_key` from the development secrets file
   and restart. Expected: saving a feed with authentication is refused with
   an explanation; feeds without authentication still work.

### 7. OPML (User Story 7, GA)

1. As Iago, **Export OPML**. Expected: every feed listed; search the file
   for any saved password, token or header name: none present.
2. Import the file into a second organization with channels of the same
   names. Expected: feeds created; those with authentication are paused and
   marked as needing credentials; none is a company-network feed.
3. Import an OPML file containing a DTD with entity definitions.
   Expected: refused; nothing created.

## Visual checks

For every UI change, follow `.claude/rules/ui-testing.md` and the
`visual-test` skill: light and dark themes, narrow widths, long feed names
and hosts, a translated language, and the empty, loading and error states of
the feeds panel and the add/edit form.
