# Quickstart: Validating Embedded Conversations

Shows that the feature works end to end. Formats are in [contracts/](./contracts/), and states are in [data-model.md](./data-model.md).

## Prerequisites

- A working development environment (see `docs/developer-guides/docs/02-development-environments/`) with `bundle install` and `pnpm install` done.
- Two local origins: the forum at `http://localhost:4200` and a static host page at `http://127.0.0.1:8000`.
- Mail capture, to read confirmation emails.

## Setup

```bash
bin/rails db:migrate
RAILS_ENV=test bin/rails db:migrate
```

1. Turn on `embed_conversations_enabled`.
2. Create group `culture-desk` with one non-staff member, closed to self-joining.
3. In **Admin > Embedding**, add host `127.0.0.1:8000` with `culture-desk` as its team.
4. As the team member, open **Embedding** in the user menu, generate a key and turn on commenting.
5. Serve a page that uses the options in [embed-messages.md](./contracts/embed-messages.md), with a token signed by one of the published examples.

## Automated checks

```bash
bin/rspec spec/lib/embed_conversations spec/services/embed_conversations
bin/rspec spec/requests/embed_controller_spec.rb spec/requests/embed_conversations_controller_spec.rb \
  spec/requests/embed_accounts_controller_spec.rb spec/requests/embedding_hosts_controller_spec.rb
bin/rspec spec/lib/guardian spec/models/reviewable_spec.rb spec/lib/new_post_manager_spec.rb
bin/rspec spec/system/embed_conversations_spec.rb spec/system/embedding_host_page_spec.rb
bin/qunit --filter "embedding"
bin/lint --recent
```

## Scenarios

| # | Do this | Expect | Covers |
|---|---|---|---|
| 1 | Open the page with a token for a new email and comment | "Commenting as **username**", an account notice, and the comment in the embed and the topic | US1 |
| 2 | Alter, expire or remove the token; use another host's key | Visitor view each time, with no reason given | FR-002 |
| 3 | Sign a token with an admin's email | Confirmation prompt with no account details, and no session | SC-006 |
| 4 | Confirm by emailed link, then reuse the link | Linked once; the second use is refused | FR-007 |
| 5 | Frame the confirmation page from the host page | The browser refuses to show it | R10 |
| 6 | Load a restricted article as member, visitor and non-member, in every order within a minute | Only the member receives comments | SC-005 |
| 7 | Comment while naming another host's topic, a private message or a closed topic | Refused; nothing revealed | FR-019 |
| 8 | Rotate the key, then revoke immediately | Old tokens work for an hour after rotation, and stop at once after revocation | FR-032 |
| 9 | Flag a comment on an article and on an ordinary topic in the same category | The team sees and can handle only the first | US5 |
| 10 | Point a feed at an unapproved internal address, and at a public one that redirects to it | No request reaches it, and no content is shown | FR-041 |
| 11 | Download the commenter list with a member named `=1+1` | Six columns, with that cell as text | FR-046 |
| 12 | Repeat 1 and 6 in Safari and Firefox with third-party cookies blocked | Same results, with no prompt | SC-002 |
| 13 | Turn the setting off | Embeds match the behaviour before the feature; new addresses return 404 | FR-049 |

## Load check (SC-004)

In a production-like environment, request one article's visitor page at 670 requests per second for 5 minutes, using many different `Referer` query strings.

Expect a 95th percentile under 300 ms and about one fragment preparation per minute per variant. Repeat for a restricted article.
