# Implementation Plan: Community Links

**Branch**: `001-community-links` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-community-links/spec.md`

## Summary

Two Discourse sites link through a one-time code. Category managers on each side then agree to bridge a pair of categories, and topics, replies, edits, moderation and files flow between them.

The feature is a bundled plugin, `plugins/discourse-community-links`, off by default. Local changes go into a PostgreSQL outbox that records what changed but not the content. A sender builds the content from current data just before each attempt, so anything hidden, deleted or made private while waiting is never sent. Partners exchange signed batches; the receiver stores them, then applies them topic by topic.

Four single points of control carry the safety requirements:

| Control | Question it answers | Used by |
|---------|---------------------|---------|
| `Shareability` | May this topic or post cross this bridge now? | Every send, file request and accepted change |
| `LinkGate` | Are the link and bridge flowing at this moment? | Every send and apply |
| `Outbound::Client` | May this link contact this address? | Every outbound request |
| `BridgeAuthority` and partner-moderator checks | May this person do this? | Every bridge action and moderation action |

## Technical Context

**Language/Version**: Ruby 4.0.7, Rails 8.1; JavaScript (Glimmer `.gjs`), Node 22.22+ or 24.13+

**Primary Dependencies**: Existing only: Sidekiq 7.3, MessageBus, `FinalDestination::HTTP`, `openssl` 4.0.2, `ActiveSupport::MessageEncryptor`, FormKit, ui-kit. No new gems or npm packages

**Storage**: PostgreSQL (19 new tables); Redis for locks, worker slots and rate limits only; the site's normal upload store

**Testing**: RSpec (including multisite for two-site tests), system specs, QUnit

**Target Platform**: Existing Discourse servers, single-site and multisite; local or S3 uploads

**Project Type**: Web application plugin

**Performance Goals**: 95% of changes visible within 10 s; 20 incoming changes per second per site for 30 minutes

**Constraints**: Nothing leaves after removal; no private content in queues or logs; no request to an unapproved private address; at most 4 apply workers per link and 6 per site

**Scale/Scope**: Up to 10 links by default (100 maximum); 73 functional requirements; 8 user stories; 9 screens

No unknowns remain. One item needs a spike first: raw X25519 and Ed25519 key support in the locked OpenSSL gem ([research.md](research.md) R2, which also names the fallback).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and sets no rules. The gates below come from the repository's `CLAUDE.md`.

| Gate | Before research | After design |
|------|-----------------|--------------|
| Restricted code is untouched (JSON:API Kit, `CODEOWNERS` areas) | Pass | Pass. The two core changes are in unrestricted files. No Kit or ACL changes |
| Business logic in `Service::Base` services | Pass | Pass. Every user action is a service; protocol and apply classes are plain Ruby in `lib/` |
| Authorisation through Guardian | Pass | Pass. Guardian extensions call `super`; no category-wide power is added |
| Outbound safety: TLS verified, `FinalDestination::HTTP`, every hop validated | Pass | Pass with one justified exception; see Complexity Tracking |
| Zero-downtime migrations made with generators | Pass | Pass. New tables only |
| ui-kit, FormKit, BEM, translated sentence-case text | Pass | Pass |
| Core comments describe mechanisms, not plugins | Pass | Pass |
| Tests for each behaviour | Pass | Pass |
| Correct HTTP codes | Pass | Pass. Site API uses 201, 204 and 409; partner API uses 202 and 410 |

## Project Structure

### Documentation (this feature)

```text
specs/001-community-links/
├── spec.md
├── plan.md                     # This file
├── research.md                 # Findings, decisions, open interpretations
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── partner-protocol.md     # Site to site
│   └── site-http.md            # Browser to site, screens, settings
├── checklists/requirements.md
└── tasks.md                    # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/discourse-community-links/
├── plugin.rb                         # Registration, event hooks, patches
├── package.json, tsconfig.json, README.md
├── config/
│   ├── routes.rb, settings.yml
│   └── locales/{client,server}.en.yml
├── db/migrate/
├── app/
│   ├── controllers/discourse_community_links/
│   │   ├── admin/                    # links, invitations, acceptances, hosts, activity
│   │   ├── partner/                  # handshake, rotations, catalog, deliveries, files
│   │   └── bridges, bridge_moderators, category_offers, connections
│   ├── models/discourse_community_links/
│   ├── serializers/discourse_community_links/
│   ├── services/discourse_community_links/
│   │   ├── link/                     # invite, accept, cancel, remove, rotate, revoke, approve_host
│   │   ├── bridge/                   # review, propose, accept, decline, change_terms, pause, resume, remove
│   │   ├── connection/               # start, approve, complete, end
│   │   └── moderator/                # block, unblock
│   └── jobs/
│       ├── regular/                  # connect, send, apply, backfill, copy file, end link
│       └── scheduled/                # retry sweep, daily refresh and reconcile, cleanup, stats
├── lib/discourse_community_links/
│   ├── engine.rb, guardian_extensions.rb, bridge_authority.rb
│   ├── audience.rb, shareability.rb, link_gate.rb
│   ├── crypto/                       # link code, key exchange, signatures, sealed storage
│   ├── outbound/                     # client, address policy, partner api
│   ├── outgoing/                     # recorder, snapshot builder, reference encoder
│   ├── incoming/                     # verifier, applier, content rules, posting guardian,
│   │   └── handlers/                 #   author resolver, reference resolver; one handler per type
│   ├── identity/                     # shadow accounts and their protection
│   ├── media/                        # shared files, copier
│   └── patches/                      # one small module per patched core class
├── admin/assets/javascripts/         # Links, details, invite, accept, activity
├── assets/
│   ├── javascripts/discourse/        # Bridge screen, connections, badge, notice, prompt
│   └── stylesheets/
├── spec/
│   ├── models/ services/ requests/ jobs/ lib/ system/ fabricators/
│   ├── two_sites/                    # Both ends, real signed requests
│   ├── hostile_partner/              # Valid keys, malicious behaviour
│   └── support/
└── test/javascripts/

# Core changes
app/models/reviewable.rb              # Modifier to widen viewable_by
app/services/post_alerter.rb          # Modifier to filter mention targets
spec/models/reviewable_spec.rb, spec/services/post_alerter_spec.rb

# Registration of a bundled plugin
.gitignore, .github/labeler.yml, config/official_plugins.json,
pnpm-workspace.yaml, pnpm-lock.yaml, tsconfig.json, translator.yml
```

**Structure Decision**: One bundled plugin using the layout of `discourse-workflows`, plus two generic core modifiers. Partner-facing controllers share a separate base class that verifies the signature before reading the body, so they cannot be confused with controllers for signed-in users.

## Design Overview

### Sending

```text
post/topic event ─▶ Recorder ─▶ outbox row (no content) ─▶ Send job, about 1 s later
                                                              │
      partner ◀── signed batch ◀── Snapshot ◀── Shareability ◀── LinkGate
```

- The recorder skips the exact operation being applied from the partner, and later system edits.
- If an item is no longer shareable, its row is cancelled. A withdrawal without content is sent if the partner may already have it.

### Receiving

```text
request ─▶ size ─▶ sender ─▶ time ─▶ signature ─▶ rate ─▶ schema ─▶ inbox ─▶ 202
                                                                       │
 done ◀── handler ◀── content rules ◀── actor allowed ◀── shared record ◀── LinkGate
```

- An unknown reference answers `not_shared` and changes nothing.
- A missing parent waits 10 × 30 s without blocking other posts in the topic, then is listed as failed. It is applied if the parent arrives later.

### Core behaviour being extended

| Core class | Extension |
|------------|-----------|
| `Guardian` | Partner-moderator powers on shared items; limits on shadow accounts |
| `PostRevisor` | Refuse moves outside the bridged tree by partner moderators |
| `User`, `Auth::DefaultCurrentUserProvider` | Shadows cannot be unstaged or logged in |
| `GroupUser`, `CategoryModerationGroup` | Validation for shadows and partner groups |
| `ReviewableScoreSerializer` | Hide reporter details from partner moderators |
| `Jobs::CleanUpUnusedStagedUsers` | Keep shadows still in use |

Each patch has its own spec, which also checks that behaviour is unchanged when the plugin is off.

## Delivery Order

Each step can be demonstrated alone and stays behind `community_links_enabled`.

| Step | Contents | Stories | Requirements |
|------|----------|---------|--------------|
| 0. Foundation | Crypto spike, plugin skeleton, settings, tables, `Audience`, `Shareability`, `LinkGate`, outbound client, signed partner endpoints, two-site and hostile-partner test support | All | FR-024, 037–039, 057–060, 068 |
| 1. Link | Handshake, admin list, host approval, removal | US1, US4 | FR-001–007, 010, 065–066 |
| 2. Bridge | Authority, offers, review, terms, pause, subcategories, partner-moderator list (exchange only, no local powers) | US2 | FR-011–020, 069 |
| 3. Conversation | Shadows, outbox, inbox, content rules, references, conflicts, order, backfill, badge, notice | US3, US4 | FR-021–036, 040–045, 047, 051, 067 |
| **Beta 8 Feb 2027: must include** | Steps 0–3, basic staff logs and failure list, security review of these steps | US1–US4 | FR-071 (part) |
| 4. Files | Signed files, copier, placeholders | US5 | FR-061–064 |
| 5. Moderation | Partner moderators, mirrored actions, flags | US6 | FR-052–056 |
| 6. Accounts | Connection flow, prompts, suspension rules | US7 | FR-046, 048–050 |
| 7. Operations | Rotation, revocation, activity page, reconciliation, reports, load test | US8 | FR-008–009, 070–073 |
| **GA 22 Mar 2027** | Steps 4–7, accessibility check, full security review | All | All |

From step 3, moderators' changes made on their own site cross and are checked against the exchanged list. Step 5 adds flags, blocking, and powers for partner moderators who sign in here. Until step 4, attachments show a link to the original post.

## Test Strategy

| Layer | Covers |
|-------|--------|
| Unit | Audience comparison, shareability table, address policy, signatures, content rules, reference encoding |
| Service and request | Every permission and state change; refusals identical for missing, private and unshared items |
| Two sites | Each acceptance scenario and edge case, crossed edits, lost answers, retries, partner downtime |
| Hostile partner | Forged authors, guessed references, replay, wrong bridge or direction, false moderators, redirects, DNS changes, oversized data |
| System | Admin linking, bridge review, connection flow, badge and notice, keyboard use |
| Load | SC-002 and SC-006 on two staging sites |

Two guard specs protect against future core changes: one fails if `PostValidator` gains a rule missing from our table, and one fails if a group-moderator alias appears that we have not classified.

## Risks

| Risk | Mitigation |
|------|------------|
| Core changes alter patched methods | Few, small patches; `super` first; guard specs; core modifiers where possible |
| A missed shareability case leaks private content | One class decides, uncertain means no, checked at send time; dedicated leak tests |
| Address checks are bypassed by a new code path | A spec fails if plugin code uses another HTTP client |
| Apply speed is below 20 per second | Measure at the end of step 3; worker limits are constants that can be tuned |
| Beta scope is large for the date | Steps 4–7 are separate; do not reduce steps 0–3, which carry the safety rules |

## Decisions Needing Review

Work can start without these answers, but they affect visible behaviour:

1. The 12 PRD changes listed in the spec, particularly the account-connection step.
2. The seven interpretations in [research.md](research.md) section 3. Q1 (edits to wiki posts) and Q2 (staff count as partner moderators) matter most.
3. PRD §§7–9 were not available and should be compared with the contracts.
4. The spec says "3.7 release", but this repository is at `2026.12.0-latest`.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Own address check instead of `FinalDestination#validate_uri` and its lookup; HTTP allowed for approved private hosts | FR-057 and FR-059 need approval by link, host and range, and sometimes non-standard ports. TLS checking is never weakened | Core's `allowed_internal_hosts` is site-wide, ignores ranges, and accepts any address the host resolves to |
| Two core modifiers | Review-queue access and mention targets cannot be extended today | Copying those methods into the plugin would hide future security fixes |
| Prepends on core classes | Per-topic moderation and unusable shadow accounts have no plugin API | Category moderation groups give whole-category power, which FR-052 forbids |
| Custom signing and key exchange | FR-004 and FR-008 forbid sending the secret, or deriving the new one from the old | A shared secret in the code or a plain HMAC rotation fails those rules. Only standard primitives are used |
| 19 tables | Each holds a different record with its own uniqueness rule or lifetime | Custom fields and `PluginStore` cannot enforce "shared on this bridge" or duplicate checks |
