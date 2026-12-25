# Quickstart: validating Support Desk

Prerequisites: dev environment per repo docs; a group with an incoming email address; MailHog/`mail-receiver` dev mail or the receiver specs; admin account.

## Setup
1. Enable the plugin: `support_desk_enabled` site setting (default off).
2. As admin, create a desk from the group (agent group, lead group, prefix `SD`) via Admin → Support desk or `POST /support-desk/desks`.
3. Run the suites: `bin/rspec plugins/discourse-support-desk/spec`, `bin/rspec spec/lib/email/receiver_spec.rb spec/lib/final_destination`, `bin/qunit plugins/discourse-support-desk/test`, then `bin/lint --fix` on changed files.

## Scenarios (map to spec stories)
| # | Run | Expect |
|---|---|---|
| 1 | Feed an email fixture to the desk address, then a reply fixture without `In-Reply-To` but subject `Re: [SD-1]` | Ticket SD-1 (new/normal), acknowledgement subject `[SD-1]`; reply joins SD-1 (Story 1) |
| 2 | Unknown sender mails subject `SD-1` | New ticket flagged as referencing SD-1; no disclosure (SC-006) |
| 3 | Agent reply with `#status solved` with passing, then failing, authentication results | Passing: agent post, solved, timeline actor. Failing: ordinary message, command inert (Story 2) |
| 4 | Request portal link for an address with and without tickets; follow link via GET then POST | Identical responses; token consumed only on POST; no forum session cookie (Story 3) |
| 5 | Two portal users request the list repeatedly | Each sees only own tickets; response headers `private, no-store` |
| 6 | Requester CCs a colleague | One participant, one "added" email, public replies only (Story 4) |
| 7 | Apply one macro through composer, `#macro`, API, SLA rule; apply twice | Identical outcomes, no duplicates; group target off the permitted list is refused (Story 5) |
| 8 | Post a note and a reply; export transcript as agent and as requester | Agent PDF has both and INTERNAL banner; requester refused (Story 6) |
| 9 | Email a trusted-host link; a link to a private host unapproved, then approved | Attached / "pending approval" note then fetched; redirect to metadata refused (Story 7) |
| 10 | Solve a ticket containing notes | Solved email with `SD-1-transcript.pdf` (public only), one-click rating recorded once (Story 8) |
| 11 | Bulk-convert 20 conversations twice | 20 tickets in creation order, no duplicates, numbers not reused (Story 9) |
| 12 | Disable the plugin and replay existing receiver specs | Behaviour unchanged (SC-010) |

## Performance check
Run the portal load script (`plugins/discourse-support-desk/script/portal_load.rb`, created in implementation) with 5,200 requests over 20 minutes in bursts; confirm p95 < 300 ms and that no response contains another user's reference.
