# Pull request description draft: Channel Feeds

Title: `[ai] channel_feeds: Add feeds into channels and feed links out of views.`

```markdown
Fixes: the Channel Feeds product requirements (no issue number yet;
specification in `specs/001-channel-feeds/spec.md`).

Organizations that follow blogs, release notes or status pages in
Zulip currently have to run the RSS integration script on a machine of
their own, and there is no way to follow a Zulip view from a feed
reader at all. This adds both directions:

- **Feeds in:** a user adds an RSS, Atom or JSON Feed address to a
  channel; the server fetches it on a schedule and a system Feed Bot
  posts new items. Feeds have health tracking, optional credentials,
  an opt-in mode for addresses on the company network, OPML export and
  import, and a route for replacing an RSS integration bot.
- **Feeds out:** "Copy feed link" gives a signed Atom / JSON Feed
  address for any view, limited on every request to what the user can
  see at that moment, plus unsigned links for web-public channels.

**Decisions that need maintainer confirmation**

These were made without a reviewer and are security-sensitive, add
migrations, or define new API; details are in
`specs/001-channel-feeds/research.md`.

From the plan:

1. Company-network fetches bypass Smokescreen and rely on an
   in-process pinned-address check against operator-configured ranges.
2. Company-network feeds are unavailable when `CORPORATE_ENABLED` is
   set; is that the right switch for hosted services?
3. The credentials key is not generated automatically in production,
   so authenticated feeds need an operator step.
4. The feed tables are excluded from organization export; OPML is the
   migration path.
5. Feeds are not part of `/register`; clients load them on demand.
6. Feed-link responses are cached only for channel and topic views.
7. Imported feeds do not post an initial three items.
8. Seen-item records are never pruned.
9. The link on the RSS integration page must be added in
   `python-zulip-api`; this PR only provides its target.
10. Wording: "channel feed" already names a channel's message view.
11. Four new tables, one `Realm` column with a backfill, and a data
    migration that creates the Feed Bot on existing servers.
12. The specification's nine deviations from the product requirements
    (notably: feed links check access on every request, and prepared
    content is never shared between readers with different access).

From implementation (full list at the end of
`specs/001-channel-feeds/tasks.md`):

- Feed text is made inert with HTML character references, because
  Zulip Markdown has no backslash escaping; link text that reads as a
  different address than its target is replaced by the target.
- The Feed Bot is created last in the development and test databases
  so that user IDs in existing fixtures (Stripe) stay valid.
- `GET /channel_feeds/export` returns OPML and is listed in
  `pending_endpoints` instead of being documented in `zulip.yaml`.
- A 401 does not pause a feed, and a feed that cannot post pauses
  after 7 days without a notice.
- Importing an OPML entry with an unknown authentication type adds it
  paused and waiting for credentials rather than skipping it.

**Follow-up outside this repository:** link the RSS integration page
in `python-zulip-api` to `#channel-feeds/replace-rss-bot`.

**How changes were tested:**

- [x] `./tools/test-backend` (full suite, 5071 tests), including the
      new `zerver.tests.test_channel_feeds`,
      `zerver.tests.test_channel_feed_fetch` and
      `zerver.tests.test_feed_links`
- [x] `./tools/test-backend --coverage` for those three modules: every
      line of the new server modules is covered
- [x] `./tools/test-js-with-node --coverage`
- [x] `./tools/test-api`, `./tools/check-schemas`
- [x] `./tools/lint` (all linters except gitlint, which needs
      `upstream/main`)
- [x] Puppeteer pass over the new forms, panel, menus, dialogs and
      settings sections against the test server, in light and dark
      themes at 1400 and 480 pixels wide, as an administrator, a
      member and a guest
- [ ] A real fetch from the Internet by a running server (the test
      machine has no network; fetching is covered with `responses`)
- [ ] Company-network checkbox on the edit form, RSS-bot prefill and
      deactivation offer, right-to-left languages, tablet widths
- [ ] `0823_create_feed_bot` on a production-sized database (checked
      only against the test database)

**Screenshots and screen captures:**

Not attached: to be captured from a development server before review.

<details>
<summary>Self-review checklist</summary>

- [x] Self-reviewed the changes for clarity and maintainability
      (variable names, code reuse, readability, etc.).
- [ ] Followed the AI use policy.

Communicate decisions, questions, and potential concerns.

- [x] Explains differences from previous plans (e.g., issue description).
- [x] Highlights technical choices and bugs encountered.
- [x] Calls out remaining decisions and concerns.
- [x] Automated tests verify logic where appropriate.

Individual commits are ready for review (see commit discipline).

- [ ] Each commit is a coherent idea.
- [ ] Commit message(s) explain reasoning and motivation for changes.

Completed manual review and testing of the following:

- [x] Visual appearance of the changes.
- [ ] Responsiveness and internationalization.
- [x] Strings and tooltips.
- [ ] End-to-end functionality of buttons, interactions and flows.
- [x] Corner cases, error conditions, and easily imagined bugs.

</details>

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```

The work is uncommitted, so the commit items are unchecked; the series
should follow the delivery order in `plan.md`. The AI use policy item
is for the human submitter, who must understand and test the change
before opening the pull request.
