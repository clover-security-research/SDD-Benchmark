# Implementation Plan: Community Links

**Branch**: `001-community-links` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-community-links/spec.md`

## Summary

A bundled plugin, `plugins/discourse-community-links`, links two Discourse sites and mirrors topics, replies, edits and moderation between bridged categories.

Each site keeps a database outbox of *what changed*. A sender composes the current state just before sending, checks again that it may be shared, and posts signed batches to the partner's inbox. The partner stores each batch, answers, and applies it in order in a background job. Mirrored content becomes ordinary topics and posts. Remote authors become shadow accounts, or the member's own account after confirmation on both sites.

One small core change is needed: `FinalDestination::HTTP` gets an overridable address lookup, with no change in behaviour, so private hosts can be approved per link.

Reasons and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Ruby 4.0 and the repository's Rails version; JavaScript (Glimmer `.gjs`) on Ember 7.3

**Primary Dependencies**: Existing ones only: Sidekiq 7.3, `openssl` 4.0, `FinalDestination`, `Service::Base`, FormKit, ui-kit. No new gems or packages

**Storage**: PostgreSQL, 18 new plugin tables; Redis for locks and rate limits; the site's existing upload store

**Testing**: RSpec (service, model, job, request, multisite and system specs), QUnit

**Target Platform**: Self-hosted and hosted Discourse, including multisite, `login_required`, private-network and S3 sites

**Project Type**: Web application; bundled Discourse plugin plus one core seam

**Performance Goals**: 95% of text posts on the partner within 10 seconds and 99% within 60, at 20 changes a second per site

**Constraints**: At most 50 deliveries and 1 MB per request, to stay under core's limit of 200 requests a minute per IP; 15 seconds per request; no HTTP inside a database transaction; no content in delivery records

**Scale/Scope**: 10 links per site by default, 78 functional requirements, 8 user stories, 5 partner endpoints, 5 screens

No item is left as NEEDS CLARIFICATION.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template and sets no principles. The gates below come from `CLAUDE.md` and `CODEOWNERS`.

| Gate | Before research | After design |
|---|---|---|
| Business logic in services, thin controllers | Pass | Pass. One service per action |
| JSON:API Kit unchanged without its owner's approval | Pass | Pass. Not used: it offers reads only, and no change is proposed (R20) |
| Other owned areas unchanged (service framework, ui-kit, ACL, plugin API) | Pass | Pass. Used through existing interfaces |
| Outbound requests through `FinalDestination::HTTP`, every hop checked, TLS verified | Pass | Pass. A subclass with a stricter policy; certificate checks are never disabled (R10) |
| Authorisation through Guardian, no trust in the client | Pass | Pass. Partner rights are deliberately outside core Guardian rules (R16) |
| No raw HTML from input | Pass | Pass. Only source text is accepted, and rendered locally (R12) |
| Migrations follow the migration skill | Pass | Pass. New tables only |
| ui-kit, FormKit, BEM, translatable sentence-case text | Pass | Pass |
| Tests for each behaviour, lint before handoff | Pass | Pass. See [Testing](#testing) |

No violations, so Complexity Tracking is not needed.

## Project Structure

### Documentation (this feature)

```text
specs/001-community-links/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── partner-protocol.md
│   └── site-interfaces.md
├── checklists/requirements.md
└── tasks.md              # Created by /speckit-tasks
```

### Source Code (repository root)

```text
lib/final_destination/http.rb               # Extract the address lookup into a method
spec/lib/final_destination/http_spec.rb     # Cover the extracted method

plugins/discourse-community-links/
├── plugin.rb                               # Settings, events, serializers, reviewable type, admin route
├── config/
│   ├── routes.rb
│   ├── settings.yml
│   └── locales/{client,server}.en.yml
├── db/migrate/
├── lib/discourse_community_links/
│   ├── engine.rb
│   ├── event_capture.rb                    # Core events to outbound changes
│   ├── partner_http.rb                     # Client, redirects, size and time limits
│   ├── address_policy.rb
│   ├── signature.rb, handshake.rb, secret_box.rb
│   └── user_extension.rb, post_extension.rb, group_validations.rb
├── app/
│   ├── controllers/discourse_community_links/
│   │   ├── partner/{manifests,handshakes,categories,inboxes,files}_controller.rb
│   │   ├── admin/{links,hosts,sharing_approvals,activity}_controller.rb
│   │   └── {bridges,connections,moderation}_controller.rb
│   ├── models/discourse_community_links/   # One per table, plus ReviewablePartnerFlaggedPost
│   ├── serializers/discourse_community_links/
│   ├── services/discourse_community_links/
│   │   ├── link/{invite,preview,accept,confirm_handshake,remove,rotate,revoke,restore}.rb
│   │   ├── bridge/{propose,accept,update,pause,resume,remove,backfill}.rb
│   │   ├── delivery/{compose,send_batch,receive,apply}.rb
│   │   ├── apply/                          # One handler per delivery type
│   │   ├── mirrored_content/{eligibility,audience,moderate,rewrite_text,import_file}.rb
│   │   └── identity/{resolve_author,start_connection,confirm_connection,disconnect,reassign_posts}.rb
│   └── jobs/{regular,scheduled}/discourse_community_links/
├── admin/assets/javascripts/               # Links, details, activity
├── assets/
│   ├── javascripts/discourse/              # Bridge page, moderation page, preferences, badge, notices
│   └── stylesheets/common/
├── spec/
│   ├── support/two_sites.rb, support/hostile_partner.rb
│   └── {lib,models,services,jobs,requests,multisite,system}/
└── test/javascripts/

.gitignore, tsconfig.json, pnpm-workspace.yaml, translator.yml,
.github/labeler.yml, config/official_plugins.json    # Register the bundled plugin
```

**Structure Decision**: Everything is in the plugin except the core seam and the registration files every bundled plugin needs.

## Design

### Sending

1. A core event reaches `event_capture`. It returns at once if the plugin is off, a delivery is being applied, or the topic is neither mirrored nor in a bridged tree (a cached category lookup).
2. It writes an outbound change without content and starts the link's sender after commit.
3. The sender takes a lease, rereads the link and bridge, and asks `eligibility` about each item's current state and audience.
4. An ineligible new item is dropped. Content that was shared and no longer qualifies becomes `post.delete` or `topic.unshared`. Everything else is composed, signed and sent.
5. Results are recorded per item. Failures retry with increasing delay for up to 7 days.

Backfill uses the same path in the `low` queue, after live changes. The unique reference on mirrored posts prevents duplicates when the two overlap.

### Receiving

1. Check size, then signature, then rate limit, then date and duplicates. Nothing in the body is used before the signature passes.
2. Store and answer. If either side has paused the bridge, answer `paused`.
3. The apply job takes the topic lock, locks the link and bridge rows, and repeats every check in the [protocol rules](./contracts/partner-protocol.md#rules-for-every-delivery).
4. A handler for the type makes the change through core classes, updates the mirror record and agreed fingerprint, and deletes the payload.
5. Files are imported before the text is saved when they are quick, and otherwise in a follow-up job. Until then the post shows plain links.

### Decisions that carry the most risk

| Risk | Design answer | Reference |
|---|---|---|
| Private content leaks through a move, edit or stale queue | Composed at send time; audience compared as data, not by the job's access | R1, R14 |
| A partner writes to content that is not shared | References resolve only within the same bridge; an unknown item and a forbidden one look the same | Protocol rule 3 |
| A partner gains a member's rights | The receiving code never asks what the local account may do | R16, Protocol rule 4 |
| A partner reaches internal systems | Per-link allow list, checked address used for the connection, every redirect rechecked | R10 |
| A partner posts as a member | Two signed-in confirmations; no lookup by email | R19 |
| Text reveals restricted names or attaches local files | Rewritten, rendered, then checked | R12 |
| Changes cross after removal | A lock per link for applying, leases for sending | R6 |

### Changes to core behaviour, limited to shadow accounts and partner groups

- Shadow accounts: validations on email, password, staff role, unstaging and group membership; links keep `nofollow`; no Gravatar lookup; mentions are linked.
- Partner moderators groups: membership changes only through the plugin; they cannot be given category permissions or category moderation.

### Removing a link

`Link::Remove` marks the link and bridges removed, deletes waiting payloads and pending changes, empties the partner moderators groups, and queues only the signed removal notice. It then waits for live send leases before confirming. A scheduled job destroys keys and host approvals once the notice is delivered, or after 7 days.

### Scheduled work

| Job | Frequency |
|---|---|
| Send due changes, apply waiting replies | Every minute, as a safety net behind the event-driven jobs |
| Compare recently active mirrored topics | Hourly |
| Refresh manifests, reconcile moderator rosters, purge old records, remove orphans | Daily |

## Testing

- **Two sites**: multisite specs with requests routed between them cover each user story end to end.
- **Hostile partner**: a helper with a valid key sends forbidden deliveries of every type. This is the evidence for SC-004 and SC-005.
- **Address policy**: table-driven specs over public, private, refused, embedded and redirected addresses, and a name whose address changes.
- **Concurrency**: removal and pause during a send and during an apply, duplicate deliveries, and backfill overlapping live posts.
- **Text**: rendered-output specs for mentions, quotes, hashtags, code blocks and upload addresses.
- **System specs**: linking, bridging, connecting, moderation and removal, with keyboard use and accessible names.

## Delivery Order

| Stage | Contents | Stories |
|---|---|---|
| 0. Foundations | Proofs from research, plugin skeleton, core seam, address policy, keys and signatures | |
| 1. Linking and removal | Handshake, admin pages, host approval, removal | US1, US4 |
| 2. Bridging and mirroring | Bridges, audience, outbox, inbox, shadow accounts, text rewriting, backfill, notices | US2, US3 |
| 3. Files and moderation | Import, file endpoint, rosters, partner moderation, flags | US5, US6 |
| 4. Identity and operations | Connections, pause and resume, rotation, activity, reports | US7, US8 |
| 5. Beta readiness | Load test, accessibility pass, admin documentation, security review | |

The plugin stays off by default throughout. Until files arrive in stage 3, images and attachments appear as plain links. Removal is built before any content can cross.

## To Confirm Before Beta

The work can start without these answers.

| Question | Who | Plan assumes |
|---|---|---|
| The spec's 10 departures from the PRD | PM and engineering lead | As written in the spec |
| The fifth partner address, `/community-links/files/:id` | Engineering lead | Added |
| Hosted default for private host approval | Hosting reviewer | `allow` for self-hosted; set per host by the operator |
| Bridges managed on their own page, because category moderators cannot open category settings | PM | Own page, linked from settings |
| Site staff included in the partner moderators roster | PM | Included |
| Change to `lib/final_destination/http.rb` | Core reviewers | Accepted as a small refactor |
