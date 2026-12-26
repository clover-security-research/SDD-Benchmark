# Quickstart: Validating Support Desk

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

A run guide for proving the feature works end to end once it is built. Contracts and data shapes are in [contracts/](./contracts/) and [data-model.md](./data-model.md); they are not repeated here.

None of these commands were run while planning: the planning environment had no Ruby runtime. Treat the commands as the intended procedure, to be corrected during implementation if a path differs.

## Prerequisites

- A working Discourse development environment for this checkout (Ruby per `Gemfile`, PostgreSQL, Redis, `pnpm`).
- `bundle install` after the PDF gem is added to the root `Gemfile`; `pnpm install`.
- `bin/rails db:migrate` (creates the `support_desk_*` tables).
- Local mail capture as usually configured for development.

## One-time setup in a development site

1. Sign in as an admin.
2. Create two groups: `support` (agents) and `support-leads` (leads). Give `support` an incoming email address, for example `support@example.com` (group settings, Email). Add one agent to `support` who is **not** in the site's whisper groups, and one lead to `support-leads`.
3. Create two more groups, `beta-testers` and `partners`.
4. Site settings:
   - `support_desk_enabled`: on.
   - `email_in_authserv_id`: the identifier your test mail will carry, for example `mx.example.com`. Without this, agent email is always held (see scenario 4).
   - `enable_staged_users`: on (default).
5. Admin, Plugins, Support Desk: create a desk on `support` with lead group `support-leads`, prefix `SD`, grantable groups `beta-testers` and `partners`.

### Feeding test email

Inbound mail can be injected from a Rails console with the existing receiver, using a raw message string:

```ruby
Email::Receiver.new(raw_message).process!
```

Fixture messages for each scenario belong in `plugins/discourse-support-desk/spec/fixtures/emails/`. A "verified" message carries `Authentication-Results: mx.example.com; dmarc=pass`; an unverified one omits the header.

## Automated checks

```bash
# Plugin backend
bin/rspec plugins/discourse-support-desk/spec

# The two core changes
bin/rspec spec/lib/email/receiver_spec.rb spec/lib/file_helper_spec.rb

# Plugin frontend
bin/qunit plugins/discourse-support-desk/test/javascripts

# System specs only
bin/rspec plugins/discourse-support-desk/spec/system

# Lint, once, on changed files
bin/lint --fix --recent
```

Notes from the implementation run:

- In the test environment plugins are only loaded with `LOAD_PLUGINS=1`: prefix the plugin `bin/rspec` commands and `RAILS_ENV=test bin/rake db:migrate` with it. The two core specs pass with and without it.
- The system specs run against the prebuilt frontend; `bin/qunit --standalone plugins/discourse-support-desk/test/javascripts` rebuilds it after a JavaScript change.
- Until the plugin directory is committed, `bin/lint` and `bin/rake db:dump_structure` treat it as an external plugin (both read `git ls-tree HEAD`): `bin/lint` then formats its Ruby files without the repository's `.streerc` and fails on its JavaScript. Before the first commit, run the linters from the repository root instead (`bundle exec stree write`, `bundle exec rubocop`, `pnpm pprettier`, `pnpm eslint`, `pnpm stylelint` on the plugin's files).
- Scenarios 1 to 10 are also covered by `spec/integration/feature_off_spec.rb`, `spec/integration/permissions_matrix_spec.rb`, `spec/integration/user_removal_spec.rb` and the three files in `spec/system/`.

Expected: all green. The suites that carry the release-blocking guarantees:

| Suite | Proves |
|---|---|
| `spec/integration/customer_output_leak_spec.rb` | SC-004: a marked note, notice and note attachment appear in no portal page or JSON, no customer email, no customer transcript |
| `spec/requests/discourse_support_desk/portal/isolation_spec.rb` | SC-005, FR-051, FR-053: two portal sessions with the logged-out cache enabled never see each other's data; no response opts into the cache; not-found responses are identical |
| `spec/requests/discourse_support_desk/portal/session_spec.rb` | FR-046, FR-047: link not consumed by `GET`; single use; no forum session or last-seen update |
| `spec/lib/discourse_support_desk/inbound/*_spec.rb` | FR-011 to FR-021: threading, classification, commands, participants |
| `spec/services/discourse_support_desk/macros/apply_spec.rb` | SC-008, FR-028 to FR-031: identical results across the four paths; grant limits |
| `spec/jobs/regular/discourse_support_desk/fetch_linked_file_spec.rb` | FR-036 to FR-043: host policy, redirects, internal hosts, limits, retries |
| `spec/lib/discourse_support_desk/transcript_spec.rb` | FR-057: audience selection; no request parameter widens it |

## Manual scenarios

Each maps to a user story's independent test. Run them in order; later ones reuse the ticket from earlier ones.

### 1. Email becomes a ticket and stays in one thread (Story 1)

1. Inject a verified message from `jo@customer.test` to `support@example.com`, subject "Printer will not power on".
2. **Expect**: ticket `SD-1` (status New, priority Normal), requester is a staged user, an acknowledgement in the mail capture whose subject starts with `[SD-1]`.
3. Inject a reply from the same address with no `In-Reply-To`/`References` and subject `re: sd 1 any news?`.
4. **Expect**: the reply is on `SD-1`; no `SD-2`.
5. Inject a message from `stranger@other.test` with subject `SD-1`.
6. **Expect**: a new ticket `SD-2`; its acknowledgement says nothing about `SD-1`; agents see a notice on `SD-2` naming `SD-1`.
7. Inject an out-of-office auto-reply to `SD-1`.
8. **Expect**: recorded for agents; status, SLA due time and participants unchanged; no mail sent.

### 2. Agent works the ticket in Discourse (Story 2)

1. As the agent who is not a whisperer, open the `SD-1` topic.
2. **Expect**: the ticket panel with status, priority, assignee, SLA due time, requester, participants, linked files.
3. Post a reply. **Expect**: one email to the requester with `[SD-1]` in the subject; status becomes Open.
4. Add an internal note containing `NOTE-MARKER`. **Expect**: visible to the agent and the lead; no email sent.
5. Open any other topic that has a whisper. **Expect**: the agent still cannot see whispers there.
6. Export the transcript. **Expect**: a PDF with the reply and the note, oldest first, with authors and times.
7. As a user outside both groups, request `/support-desk/tickets/SD-1.json` and the transcript address. **Expect**: `404`.

### 3. Requester portal (Story 3)

1. In a private browser window open `/support`, enter `jo@customer.test`. **Expect**: the neutral confirmation page and one sign-in email.
2. Enter `nobody@nowhere.test`. **Expect**: the identical page; no email.
3. Fetch the sign-in link with `curl` (a `GET`), then open it in the browser. **Expect**: still usable; a "Sign in" button.
4. Press "Sign in". **Expect**: the ticket list showing `SD-1` only. Using the link again fails.
5. Open `SD-1`. **Expect**: the public replies; no `NOTE-MARKER` anywhere in the page source or in `/support/tickets/SD-1.json`.
6. Request `/support/tickets/SD-2` and `/support/tickets/SD-999`. **Expect**: byte-identical `404` responses.
7. In the same browser open the forum home page. **Expect**: logged out; the user's "last seen" in admin is unchanged.
8. Inspect any portal response headers. **Expect**: `Cache-Control: no-store, private`.
9. Reply from the portal and mark the ticket solved. **Expect**: the reply is posted as the requester; status Solved.

### 4. Agent works by email (Story 4)

1. Inject a verified reply to `SD-1` from the agent's address with first line `#status pending` and a body.
2. **Expect**: reply posted as the agent without the command line; status Pending; the event shows the agent and "email".
3. Inject a verified agent reply starting with `#noet` and a body.
4. **Expect**: nothing sent to the requester; the body is an internal note; the agent receives a "not understood" email.
5. Inject the same kind of reply **without** the `Authentication-Results` header.
6. **Expect**: nothing posted, no command run, nothing sent to the requester; the message appears under the desk's held mail.
7. Inject a message from `jo@customer.test` whose first line is `#status solved`.
8. **Expect**: posted as ordinary text; status unchanged by the command.

### 5. Macros (Story 5)

1. As an agent, create a macro "Grant beta" with reply text using all four placeholders and actions: set status Solved, add tag, add requester to `beta-testers`.
2. **Expect**: the group picker offers only `beta-testers` and `partners`.
3. Apply it from the composer on one ticket, by `#macro Grant beta` on a second, through `POST …/macro-applications.json` with an API key on a third, and through an SLA rule on a fourth (shorten the rule's period in a console for the test).
4. **Expect**: the four tickets end with the same status, tags, assignee, notes and group membership; each timeline shows the application and who or what triggered it; the group's history shows the additions.
5. As admin remove `beta-testers` from the desk's grantable groups and apply the macro again. **Expect**: that action is skipped with an agent-only notice; the rest run.

### 6. Participants (Story 6)

1. Inject a verified reply from the requester with `sam@customer.test` in CC.
2. **Expect**: Sam is an active participant and receives exactly one "You've been added to [SD-N]" email with the public replies and no note text.
3. Inject an unverified reply from the requester with `eve@other.test` in CC.
4. **Expect**: Eve is pending in the panel, receives nothing, and cannot get a portal sign-in link. Approving her in the panel sends the email.
5. As the requester in the portal, remove Sam. **Expect**: Sam's next portal request for the ticket is the common `404`, although Sam's session is still valid.

### 7. Solved email, transcript and rating (Story 7)

1. Solve a ticket that has an internal note.
2. **Expect**: the requester and each participant get one solved email with `SD-N-transcript.pdf`; the PDF text contains no `NOTE-MARKER`; the agent export of the same ticket still does.
3. Open the "Good" link. **Expect**: nothing recorded yet; press submit; the rating appears on the ticket.
4. Reply by email within the reopen window. **Expect**: status Open.
5. Set the ticket Closed and reply again. **Expect**: a new ticket linked to the old one; the old rating link no longer works.

### 8. Linked files (Story 8)

1. Add a host you control to the desk's trusted file hosts and serve a small file over HTTPS.
2. Inject a customer email containing that link and a link on an unlisted host.
3. **Expect**: the first file appears on that reply in the agent view and the portal; the original link is still in the text; nothing was requested from the unlisted host.
4. Make the trusted host redirect to `https://127.0.0.1/…` or to a host resolving to a private address. **Expect**: no fetch; an agent-only notice; retries at 5 and 30 minutes, then none.
5. Send an agent email containing a trusted link. **Expect**: nothing fetched.
6. Send one email with eight trusted links. **Expect**: five fetched; three listed in a notice.

### 9. Desk administration (Story 9)

1. As an agent who is not a lead, `PUT` a desk setting. **Expect**: `403`.
2. As a lead, try to change the lead group or grantable groups. **Expect**: `403`. Try to change the prefix. **Expect**: refused, because the desk has tickets.
3. As a lead, change the auto-close period. **Expect**: the change with old and new values is visible to admins on the desk's audit page and in the staff action log.
4. Create ordinary conversations in the group inbox, then run the bulk conversion. **Expect**: each becomes a ticket, numbered in order of creation; messages outside that inbox are untouched.
5. Open the dashboard as a lead and as a plain agent. **Expect**: the lead sees desk-wide figures; the agent sees only their own satisfaction results.

### 10. Feature switch

1. Turn `support_desk_enabled` off.
2. **Expect**: `/support`, `/support/my` and `/support-desk/…` return `404`; an email to the desk address creates an ordinary group inbox conversation with no acknowledgement; the tables still hold their data. Turning it on again restores everything.

## Load check for SC-003

With a seeded desk (about 1,400 tickets across as many requesters), drive roughly 5,200 portal page views over 20 minutes from distinct sessions against a production-mode instance, while an agent session browses ticket lists.

**Expect**: 95% of portal pages under 300 ms server time; agent pages unaffected; zero responses containing another session's ticket references. Record how many portal requests were answered as signed-out because of load shedding (research R13); that number should be zero at this load and is the figure to bring to the confirmation of that risk.
