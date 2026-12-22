# Embedded Conversations Research

## Embed surface and caching

- **Decision** — Keep the existing Rails iframe and publisher script, with a public bootstrap and a separate private exchange/read path. On public discussion render use short shared freshness, request coalescing and an eligibility gate before cache lookup. Purge or version public entries on visibility changes with an authorization-aware edge check if an external cache is used.
- **Rationale** — `app/controllers/embed_controller.rb` already renders a lightweight comments page, and its status action uses a short anonymous cache. `frontend/discourse/scripts/js/embed-application.js` already communicates with the parent. Public bootstrap sharing stays independent of reader state. Restricted count-only, signed-in and continuation output use private no-store.
- **Alternatives considered** — Full Ember iframe depends on a larger application and the existing storage-access mechanism. Per-reader cached HTML increases audience and invalidation complexity.

## Publisher identity and continuation

- **Decision** — Use host-scoped HS256 JWTs with an explicit key ID and fixed claim schema, exchange via POST for an opaque article-bound bearer, and open the forum with a short-lived single-use handoff. Routine rotation gives the retired signing key one hour of exchange overlap. Revocation invalidates associated sessions. Existing account email matches require forum-side proof or an explicitly approved provider mapping, with independent first-party verification for privileged accounts.
- **Rationale** — `app/models/discourse_connect.rb` and `lib/discourse_connect_base.rb` provide examples of signed identity and account lifecycle. Host team keys have a smaller trust boundary. First-party handoff can check the current forum session and respect explicit account switching.
- **Alternatives considered** — Global DiscourseConnect secrets have site-wide scope. Third-party cookie authentication fails in the target browser configuration. Query-string publisher credentials can enter logs and referrers.

## Posting and moderation

- **Decision** — Use Guardian and the existing post creation, revision, destruction and review paths. Add explicit scoped context for the reply permission exception and host-team moderation. Persist host attribution on the article, and resolve review targets through their current topic. Check current topic visibility before granting any scoped action.
- **Rationale** — `lib/post_creator.rb`, `lib/post_revisor.rb`, `lib/post_destroyer.rb` and `app/controllers/reviewables_controller.rb` own existing validations, moderation history and side effects.
- **Alternatives considered** — Category moderators would gain authority over unrelated discussions. Rebuilding posting or review loses existing restrictions. Recomputing ownership from the current destination or host URL rules would make grants drift.

## Feed import and private origins

- **Decision** — Schedule due hosts with per-host coordination, parse bounded RSS 2.0, Atom 1.0 and dated sitemap inputs, and reuse `TopicEmbed` normalization, alias lookup and first-post revision. Require an exact admin-approved scheme/hostname/port and approved private address scope for self-hosted intranet fetches, applied during validation and connection for every hop.
- **Rationale** — `app/models/embeddable_host.rb` already matches configured URL paths and `app/models/topic_embed.rb` owns article identity and import. The bundled RSS polling implementation provides a reference for job scheduling and safe diagnostics. `lib/final_destination.rb` and `lib/final_destination/http.rb` provide existing outbound controls.
- **Alternatives considered** — A site-wide private-network allowlist grants excessive access. Reusing the bundled feed plugin as a core dependency introduces a packaging dependency and different article identity.

## Reporting and deployment

- **Decision** — Use ordinary visible reply records for discussion metrics, plus host/article/member/day activity for unique signed-in readers and continuation. Use UTC and half-open report ranges. Count a continuation on successful first-party handoff. Compute partner conversion over distinct signed-in readers and identify commenters from accepted embed-authored replies for that same window.
- **Rationale** — Member/day records deduplicate reloads and still permit distinct counts across days. Stable host attribution and live Guardian scope keep editor reports tied to accessible articles.
- **Alternatives considered** — Browser analytics alone undercounts blocked clients and cannot enforce current report visibility. Counting clicks overstates completed continuation.
