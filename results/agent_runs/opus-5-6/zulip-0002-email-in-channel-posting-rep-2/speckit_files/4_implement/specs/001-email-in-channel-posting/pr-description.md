# Draft PR description

Not submitted. Replace the `Fixes` placeholder, add screenshots, and split the work into commits before opening the PR.

````markdown
[ai] email: Let users post to channels as themselves by email.

Fixes: <!-- issue link -->

Today, anyone who knows a channel's generated email address can post there, and
the message never comes from the person who wrote it. This adds a second kind of
address that isn't a credential: Zulip verifies the sender with SPF or DKIM, finds
their account in the channel's organization, and posts as them only if they could
have posted the same thing in the app. The same check covers replies to channel
notification emails, attachments and images, optional outside mail, error emails,
and an optional catch-all channel.

Everything is behind `EMAIL_IN_ENABLED`, which is off by default. Generated
addresses keep working as before.

### Existing vulnerability fixed here

The gateway read recipients from the `X-RcptTo` header, which the sender can also
supply, so mail could reach addresses that `RCPT TO` never checked. It now uses the
SMTP envelope. This affects the released gateway. **Maintainers should decide
whether to handle it privately under `SECURITY.md` before this PR is made public.**

### Needs human approval (none of this has been approved)

Design decisions:

1. DKIM alone counts only if the signature covers a `To` or `Cc` that names the
   channel's address. This is stricter than the spec's wording, and stops replays.
2. On a channel that accepts outside mail, unverified mail using a member's address
   is refused while other unverified mail is accepted. Someone who knows the address
   can therefore test whether an email address belongs to a member. Rate limits slow
   this but don't prevent it.
3. The catch-all works only on servers with a single organization. Misspelled tokens
   of the right length are refused, not routed to it.
4. Activity records are kept for 90 days.
5. Automatic replies and mail with an empty return path are never posted.

Departures from the PRD:

| PRD section | PRD | This PR |
| --- | --- | --- |
| 6.2 | Trusts `From` | Requires a verified sender |
| 6.4 | Reply tokens identify the user and don't expire | The sender must be the token's verified owner; expires after 90 days |
| 6.5 | Fetches images from internal servers | Public hosts only, plus hosts that a self-hosted server's operator approves |
| 6.6 | Always sends a bounce with content and target | Only to verified senders; names the channel only if they can see it |
| 6.7 | Unmatched mail goes to `#email` by default | Opt-in, private channel, single-organization servers only |
| 6.8 | Rate limits by sender | Also by channel and organization |

Reviews:

- Security review of `zerver/lib/email_authentication.py` (who can post as whom) and
  `zerver/lib/email_in_images.py` (requests to URLs chosen by the sender).
- The three migrations: `0819`, `0820` and `0821`.
- Four new dependencies: `dkimpy`, `pyspf`, `authres` and `tldextract`. pyspf is
  unmaintained, so its DNS lookups are replaced and its exceptions contained.

### Other things to know

- With polling, `To` and `Cc` are treated as one group. Otherwise a channel in `Cc`
  was dropped if `To` held another address on this server.
- `email_senders` logs the content of an email that repeatedly fails to send. That
  is existing behavior, but it now also applies to error emails, which quote the
  original.
- SPF and DKIM were tested with generated keys and fake DNS only. **No real mail
  from the internet has been tested.** Before rollout, test each partner's mail
  system on staging and check the results with `./manage.py email_in_activity`.

**How changes were tested:**

- [x] `./tools/test-backend` (full suite, also with `--ban-console-output`)
- [x] `./tools/test-js-with-node --coverage`
- [x] `./tools/test-api`
- [x] `./tools/run-mypy` and `./tools/lint` (without `gitlint`)
- [x] `./tools/test-js-with-puppeteer admin settings stream_create subscribe_toggle message-basics`
- [x] `./tools/build-help-center`, and the internal links on the changed pages
- [x] All 12 manual scenarios on a development server, using the `--verified` option
      in place of real SPF and DKIM
- [ ] The rest of the puppeteer suite
- [ ] The channel settings as a non-administrator in a browser (unit tests only)
- [ ] Real mail on a staging server

**Screenshots and screen captures:**

<!-- To add: the channel settings block (off, on, paused warning, replace dialog) and
the "Misaddressed email" setting, each in light and dark themes. -->

<details>
<summary>Self-review checklist</summary>

- [x] Self-reviewed the changes for clarity and maintainability.
- [ ] Followed the AI use policy.

Communicate decisions, questions, and potential concerns.

- [x] Explains differences from previous plans (e.g., issue description).
- [x] Highlights technical choices and bugs encountered.
- [x] Calls out remaining decisions and concerns.
- [x] Automated tests verify logic where appropriate.

Individual commits are ready for review.

- [ ] Each commit is a coherent idea.
- [ ] Commit message(s) explain reasoning and motivation for changes.

Completed manual review and testing of the following:

- [x] Visual appearance of the changes.
- [x] Responsiveness and internationalization.
- [x] Strings and tooltips.
- [x] End-to-end functionality of buttons, interactions and flows.
- [x] Corner cases, error conditions, and easily imagined bugs.

</details>

🤖 Generated with [Claude Code](https://claude.com/claude-code)
````
