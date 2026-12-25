# Quickstart: Embedded Conversations

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)
**Contracts**: [reader-token](./contracts/reader-token.md),
[embed-endpoints](./contracts/embed-endpoints.md),
[host-endpoints](./contracts/host-endpoints.md)

This guide proves the feature works end to end on a local forum. It is a run and
validation guide; implementation is in `tasks.md`.

## Prerequisites

- A working Discourse development environment (see the repository's developer
  guides). Local hosts are allowed by `EmbeddableHost` validation, so use
  `localhost:<port>` for the host site and the forum.
- Two local origins: the forum (for example `http://localhost:4200`) and a host
  page (for example `http://culture.localhost:8000` or any static server on a
  different port). The host must be registered as an embeddable host.
- Node dependencies installed with `pnpm` and Ruby gems with `bundle`.
- Redis running (used by the one-time handoff code).

## Setup

1. Run the migrations for this feature:

   ```bash
   bin/rake db:migrate
   ```

2. Enable the feature (admin): `embedded_conversations_enabled = true`. Leave the
   token and feed defaults (24 hours, 15 minutes, trust level 0).

3. Create a host (admin, Admin → Customize → Embedding): set the host name and
   category. Then create a group for the host team, add a test member, and set
   that group as the host's team.

4. As the team member, open **Embedding** from the user menu, select the host,
   and generate a sign-in key. Copy it now; it is shown once (FR-020).

5. Turn commenting on and set the sign-in address to the host's sign-in page.

## Run the automated checks

Server specs (run the files for the areas touched):

```bash
bin/rspec spec/requests/embed_controller_spec.rb
bin/rspec spec/models/embeddable_host_spec.rb
bin/rspec spec/lib/embedded_conversations/reader_token_spec.rb
bin/rspec spec/services/embedded_comments/create_spec.rb
bin/rspec spec/jobs/scheduled/poll_embeddable_host_feeds_spec.rb
bin/rspec spec/lib/guardian_spec.rb
```

Frontend tests for the host page and embed script:

```bash
bin/qunit frontend/discourse/tests/integration/components/embedding-host-test.gjs
```

Lint the changed files once implementation is complete:

```bash
bin/lint --fix --recent
```

Expected: all green. The cache regression spec in `embed_controller_spec.rb` must
pass; without it, reader pages could be served to visitors (research Decision 6).

## Validation scenarios

Each scenario maps to a spec user story. Expected outcomes are in the right column.

| # | Scenario | Steps | Expected |
|---|---|---|---|
| V1 | Token signed with current key | Host page signs a token (contract `reader-token.md`) for reader `r-1`, email `ana@example.com`, and posts it to the embed | Comment box shows "Commenting as <username>" (US1 AS1) |
| V2 | Post a comment | Submit a comment in the box | Comment appears at once, no reload, no new tab (US1 AS2, SC-002) |
| V3 | Existing account matched by email | Create a forum user with `ana@example.com` first; then V1 | Comment posted under that account; no second account (US1 AS3) |
| V4 | New account created | Use a new email | Account created, email confirmed, username suggested from the name (US1 AS4) |
| V5 | Visitor | Load the article without a token | Comments visible, "Sign in to comment" links to the host sign-in URL (US1 AS5) |
| V6 | Commenting off | Turn commenting off; reload with a token | No comment box, comments readable (US1 AS6) |
| V7 | Bad tokens | Try unsigned, wrong `kid`, rotated-out key after 1 hour, host mismatch, `alg` not HS256, `exp` too far | Each is a visitor; no account created or linked (FR-002) |
| V8 | Key rotation | Rotate the key; use the old key for 30 minutes, then after 65 minutes | Old key accepted until 1 hour, then rejected; new key accepted immediately (FR-021) |
| V9 | Open full discussion | Comment, then select "Open full discussion" | New tab opens on the topic, signed in as the same account; the code is single-use (US2 AS1) |
| V10 | Handoff expired or used | Reuse the handoff URL, or wait over 60 seconds | Redirect to the topic as a visitor; not logged in (US2 AS2) |
| V11 | Members-only article | Put the topic in a category readable only by group G; load as G member, outside member, visitor | Only the G member sees comments and box; others see "Members can join this conversation" (US3 AS1–3, SC-008) |
| V12 | Cache isolation | Load as a token reader, then as a visitor, on a restricted and an open article | Visitor never receives reader-only content; response to reader is `private, no-store` (research Decision 6) |
| V13 | Team access | As a non-member, open `/embedding/:id` | Access refused (404) (US4 AS6) |
| V14 | Team category rule | As team member, choose a category the team cannot post in | Refused with a clear message (US4 AS5, FR-022) |
| V15 | Team moderation | Flag a comment; as team member, open the review queue; hide and close the topic | Flag listed; actions succeed and appear in staff action log (US5 AS1–2) |
| V16 | Team change | Move the host to another group | Old team loses moderation of the category; new team gains it (US5 AS3, FR-026) |
| V17 | Feed import | Set a feed URL; publish an entry whose link is on the host | Topic created within the next check (≤ 15 minutes) with comments open (US6 AS1) |
| V18 | Feed failure | Break the feed URL | Host page shows time, HTTP status, entries 0, and first 2,000 characters of the response (US6 AS4) |
| V19 | Feed edit | Change the entry title/content in the feed | First post updated; comments kept; no second topic (US6 AS3, FR-030) |
| V20 | Intranet host | Mark host intranet; feed on a private address | Feed checked and articles imported; public access to those articles still refused (US6 AS5, FR-033) |
| V21 | Reporting | Open host page after comments exist; download commenter CSV | Per-article counts and 30-day active commenters shown; CSV has no email or IP column; download logged (US7, SC-009) |
| V22 | Feature off | Turn `embedded_conversations_enabled` off | Embed behaves as before; new endpoints return 404 (FR-038) |

## Troubleshooting

- **Token rejected for a valid-looking token**: check `kid` is current or within
  its 1-hour grace period, and that the token's `host` equals the host record.
- **"Invalid" after restarting a dev server**: `secret_key_base` changed; the
  stored keys cannot be decrypted. Regenerate the host's sign-in key (see
  research Decision 3).
- **Feed shows status 0 and an error**: read the excerpt on the host page first;
  it contains the response body up to 2,000 characters.
