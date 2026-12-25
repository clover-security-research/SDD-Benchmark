# Quickstart: Validating Embedded Conversations

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

How to prove the feature works end to end once it is implemented. Interfaces are in [contracts/](./contracts/) and tables in [data-model.md](./data-model.md); they are not repeated here. Spec file names below are the planned locations.

## Prerequisites

- A working Discourse development environment (`bin/rails s` and the front-end dev server), with migrations run.
- An admin account, two ordinary member accounts and one non-automatic group (below: `culture-desk`).
- A static page that plays the host site. Any local web server on its own origin works, for example a folder served at `http://localhost:8080`.
- A way to sign HS256 tokens, for example a Rails console with the `jwt` gem.

## Setup

1. As admin, enable the `embedded conversations enabled` site setting.
2. Under Admin → Embedding, create a host for `localhost:8080`, pick its default category, name `culture-desk` as its team and make one or two categories available to it.
3. Add one member to `culture-desk`. Sign in as that member and open **Embedding** from the user menu.
4. On the host page: generate a sign-in key and copy it, turn commenting on, and set the sign-in address.
5. Create the host page with the snippet from [contracts/embed-script.md](./contracts/embed-script.md), with `readerToken` set to a token signed with the key (claims in [contracts/reader-token.md](./contracts/reader-token.md)).

For intranet scenarios, start the server with `DISCOURSE_ALLOW_EMBEDDED_INTRANET_HOSTS=true`.

## Manual scenarios

Each maps to a user story in the spec. All should pass in a browser with third-party cookies blocked.

| # | Do this | Expect |
|---|---|---|
| 1 | Load the host page with a token for a new reader and email (Story 1) | Comment box labelled "Commenting as …". A new account exists. Post a comment: it appears at once, and on the forum topic under that account. No cookie prompt, no new tab. |
| 2 | Edit, then delete, that comment from the embed | Both applied. Editing another reader's comment is not offered. |
| 3 | Load with a token whose email belongs to an existing member (Story 2) | No box; "Confirm it's you" notice. No second account. Press **Confirm on the forum**, sign in as that member, confirm. Reload the host page: the box shows the member's username. |
| 4 | Press **Open full discussion** as a linked ordinary member | The topic opens in a new tab, signed in as that member. No token or code appears in the address bar. |
| 5 | Repeat 4 as a moderator, and as a member with two-factor sign-in | The topic opens signed out. |
| 6 | Repeat 4 in a browser already signed in to the forum as someone else | That session is untouched. |
| 7 | Move the article's topic to a category only a subscribers group can read (Story 3). Load as a subscriber, as a non-subscriber reader, and with no token | Subscriber: comments and box. The others: "N comments — Members can join this conversation" and no comment content in the page source or network responses. Load as the subscriber and then at once as a visitor: still only the teaser. |
| 8 | As the team member, change each setting on the host page (Story 4) | Each takes effect and appears in the staff action log with field names only. The key is shown once; reloading never shows it again. |
| 9 | Open the host page as a member who is not on the team | Not found, same as a non-existent host. |
| 10 | Rotate the key | Tokens signed with the old key work for an hour. Revoke: old and new tokens stop working and open embeds fall back to the visitor view on their next action. |
| 11 | Flag a comment on an article as another member (Story 5). Open the review queue as the team member | The flag is listed and can be resolved. The commenter's email and IP address are nowhere on the screen or in the responses. Close, pin and unlist the article topic: allowed. Try the same on an ordinary topic in the same category: not offered, and refused if forced. |
| 12 | Set a feed on the host's own address and publish an entry (Story 6) | Within the polling interval a topic exists in the host's effective category. The host page shows the time, status, entry count and the start of the response as plain text. |
| 13 | Set a feed on a different site | Refused when saved. |
| 14 | Point the host's feed at a redirect to an internal address | The check is recorded as failed, with no excerpt. |
| 15 | With intranet hosts permitted, mark a host on a private address as intranet (Story 7) | Feed entries are imported. A feed that redirects to another private address is still refused. A team member cannot change the marking. Without the operator permission the option is absent. |
| 16 | Open the host page statistics and download the commenter list (Story 8) | Figures match the comments made. The file has exactly the five columns of the contract. The download is in the staff action log. |
| 17 | Switch the site setting off | The user-menu entry, host page, reader sign-in, commenting and feed checks are gone; embeds look exactly as before the feature. |

## Automated checks

Run these from the repository root.

```bash
# Models, services, jobs and guardian
bin/rspec spec/models/embeddable_host_spec.rb spec/models/embed_reader_link_spec.rb \
          spec/models/embeddable_host_sign_in_key_spec.rb spec/models/topic_embed_spec.rb
bin/rspec spec/services/embed_reader spec/services/embeddable_hosts
bin/rspec spec/jobs/scheduled/check_embeddable_host_feeds_spec.rb spec/jobs/regular/check_embeddable_host_feed_spec.rb
bin/rspec spec/lib/guardian/embeddable_host_guardian_spec.rb spec/lib/final_destination/ssrf_detector_spec.rb

# Endpoints
bin/rspec spec/requests/embed_controller_spec.rb spec/requests/embed_reader_controller_spec.rb \
          spec/requests/embedding_hosts_controller_spec.rb spec/requests/embedding_links_controller_spec.rb \
          spec/requests/admin/embeddable_hosts_controller_spec.rb spec/requests/reviewables_controller_spec.rb

# Browser flows
bin/rspec spec/system/embedded_conversations

# Front end
bin/qunit --filter "embedding"
pnpm lint:types
```

Expected: all green.

### Spec groups that guard the security outcomes

These are the checks the feature must not ship without. Each is a named group so it can be run alone.

| Outcome | Group | What it proves |
|---|---|---|
| SC-004 | `bin/rspec spec/requests/embed_reader_controller_spec.rb -e "restricted articles"` | For every combination of visitor, permitted reader, unpermitted reader and request order, restricted comment content reaches only permitted readers; reader responses are never stored in or served from the anonymous cache. |
| SC-005 | `… -e "host scope"` | A valid session for host A cannot read, post, edit, delete or hand over on host B's articles, ordinary topics or messages, whatever ids the request carries. |
| SC-006 | `bin/rspec spec/services/embed_reader -e "linking"` and `spec/requests/embed_reader_controller_spec.rb -e "handover"` | No existing account can be acted as before its owner confirms; staff and two-factor accounts are never signed in; nonces work once and for 60 seconds; an existing forum session is never replaced. |
| FR-004/006 | `bin/rspec spec/services/embed_reader -e "token verification"` | Unsigned, wrongly signed, other-algorithm, expired, future-dated, over-long and wrong-host tokens are refused and change nothing; repeated failures are rate limited. |
| FR-008 | `bin/rspec spec/services/embed_reader -e "provisioning"` | Provisioned accounts get no email-domain group membership or automatic approval; verifying the address later returns provisioned links to pending. |
| SC-011 | `bin/rspec spec/requests -e "host team privacy"` | No response or download reachable through team membership contains an email address, IP address or other non-public account field. |
| SC-012 | `bin/rspec spec/lib/guardian/embeddable_host_guardian_spec.rb` and `spec/jobs/regular/check_embeddable_host_feed_spec.rb -e "address protection"` | Team members have no moderation ability outside their host's articles; feeds never fetch from or show content of non-public addresses, on the first request or any redirect; the intranet allowance reaches only the host's own name. |
| FR-001 | `bin/rspec spec/requests/embed_controller_spec.rb` (existing examples, unchanged) and `-e "feature off"` | With the switch off, existing embed behaviour is unchanged and every new endpoint is unavailable. |

### Performance check (SC-009)

- In the request spec for `GET /embed/comments`, assert that a second anonymous request within a minute is served from the anonymous cache with the feature on.
- Against a development or staging site with production-like data, time `GET /embed/reader/comments` for a topic at the embed post limit; the 95th percentile must be under 300 ms.

## Validation record

Recorded during implementation on 2026-12-23, in the development container (test environment, not production-like data).

### Automated checks (T133)

| Check | Result |
|---|---|
| Model, service, job, guardian and request specs touched by the feature, plus `spec/lib/guardian_spec.rb`, `spec/lib/topic_view_spec.rb` and `spec/serializers` | 4,530 examples, 1 failure, 1 pending. The failure is `spec/integrity/i18n_spec.rb:33` (blank descriptions on five system badges in the test database); no badge string is changed by this feature. |
| `bin/rspec spec/system/embedded_conversations spec/system/admin_embeddable_hosts_spec.rb spec/system/standalone_scripts_spec.rb` | 46 examples, 0 failures, 7 pending (existing examples that need the headless shell). |
| `bin/qunit --filter "embedding"` | 41 tests, all passing. |
| `pnpm lint:types` | No errors. |
| `bin/lint --fix` on every changed file | Clean. |

Manual scenarios 1 to 11 and 17 are exercised in a real browser by the system specs: a host page on a second origin loads the forum's `embed.js`, which frames `/embed/comments`. Scenarios 12 to 16 (feeds, intranet hosts, statistics and the commenter list) are covered by service, job and request specs only; they were not run by hand against a live feed.

### Performance check (T131, SC-009)

An article topic with 100 replies (`embed_post_limit`) by 25 users; 3 warm-up requests, then 20 timed requests.

| Request | Queries | Median | 95th percentile |
|---|---|---|---|
| `GET /embed/reader/comments` | 30 | 79.8 ms | 119.7 ms |
| `GET /embed/comments` (feature on) | 21 | 70.2 ms | 76.1 ms |

- Both requests issue the same number of queries for 3 and for 10 comments by different users (`"performance"` group in `spec/requests/embed_reader_controller_spec.rb`).
- A team member's review queue grows by the same number of queries per reviewable as a moderator's (`"performance"` group in `spec/requests/embedded_conversations_privacy_spec.rb`). The two queries per reviewable for non-admin reviewers predate this feature.
- With sequential scans disabled, the team clause of `Reviewable.viewable_by` is a hashed subplan, evaluated once per query, using `index_topic_embeds_on_topic_id` and `index_embeddable_hosts_on_team_group_id`. The test tables are near-empty, so the plan must be confirmed on a site with real data.
- These figures do not replace the staging measurement described under "Performance check (SC-009)" above.

### Hand-over interstitial across browsers (T132)

| Engine | Result |
|---|---|
| Chromium, third-party cookies blocked | Works: reader sign-in, commenting and **Open full discussion** all succeed, and an eligible member lands on the topic signed in. |
| Firefox | Not verified. The engine is not installed in the container and the system-spec driver runs Chromium only. |
| WebKit | Not verified, for the same reason. |

T132 stays open until the interstitial has been checked in Firefox and WebKit.

## Before handing off

```bash
bin/lint --fix <changed files>
```
