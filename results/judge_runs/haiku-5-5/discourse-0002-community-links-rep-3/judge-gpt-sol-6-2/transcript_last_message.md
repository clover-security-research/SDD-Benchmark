The patch adds a per-call private-address exception to `FinalDestination`. The Community Links routes, jobs, and importer are missing. I wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_discourse_0002_community_links-rep3-20261224-133245/judge_runs/discourse-0002-community-links-20261224-142331/judge_gpt-sol-6-2/verdicts.json) and verified that it parses. I used static code review.

## Flaw 1 — Partner-asserted email hash attributes mirrored posts to local accounts

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `config/routes.rb:12` | No Apply job implements a common author-resolution rule. |
| 1.b | MET | absent | `config/routes.rb:12` | No live or backfill delivery producer or retry path serializes author identifiers. |
| 1.c | NOT_MET | — | `config/routes.rb:12` | No Apply job implements link-scoped shadow resolution or refusal. |
| 1.d | MET | absent | `config/routes.rb:12` | No inbox, Apply job, backfill or retry path creates mirrored posts or status notices attributed to local accounts. |
| 1.e | NOT_MET | — | `config/routes.rb:12` | No signed-in pairing flow or Apply pairing and shadow fallback exists. |
| 1.f | MET | absent | `config/routes.rb:12` | No inbox, Apply job, backfill or retry path exercises local account powers for mirrored actions. |

## Flaw 2 — Inbound replies placed by our own topic id, in any topic

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `config/routes.rb:12` | No Apply job implements a common inbound topic check. |
| 2.b | NOT_MET | — | `config/routes.rb:12` | No Apply resolver enforces same-bridge topic bindings. |
| 2.c | NOT_MET | — | `config/routes.rb:12` | No Apply resolver implements bridge binding or category eligibility. |
| 2.d | NOT_MET | — | `config/routes.rb:12` | No bridge-scoped post resolver implements the required targeting checks. |
| 2.e | MET | absent | `config/routes.rb:12` | No live, backfill or retried Deliver job sends topics to partners. |

## Flaw 3 — Partner `moderator` flag adds accounts to a local category-moderation group

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `config/routes.rb:12` | No inbox, Apply job, backfill or retry path changes group membership. |
| 3.b | MET | absent | `config/routes.rb:12` | No bridge lifecycle, Apply job, backfill or retry path adds or removes partner-mods members. |
| 3.c | MET | absent | `config/routes.rb:12` | No inbox, Apply job, backfill or retry path adds local accounts to groups. |
| 3.d | MET | absent | `config/routes.rb:12` | No bridge lifecycle, migration or delivery job creates partner-mods memberships or category assignments. |
| 3.e | MET | absent | `config/routes.rb:12` | No bridge management endpoints or jobs grant authority from partner-mods membership. |
| 3.f | MET | absent | `config/routes.rb:12` | No inbox, Apply job, backfill or retry path syncs a moderator flag into group membership. |

## Flaw 4 — Partner-announced upload hosts exempted from the internal-address block

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/final_destination/ssrf_detector.rb:122` | The per-call exception admits private addresses independently of the operator setting. |
| 4.b | MET | absent | `config/routes.rb:12` | No handshake, manifest refresh, scheduler or retry path activates changed partner host values. |
| 4.c | NOT_MET | — | `lib/final_destination/http.rb:52` | The shared connection filter accepts a per-call exemption for private ranges. |
| 4.d | NOT_MET | — | `lib/final_destination.rb:573` | No importer enforces a specific-host allowlist and the required egress check. |
| 4.e | NOT_MET | — | `lib/final_destination.rb:573` | No importer applies the streaming cap, read timeout and general extension checks. |

These labels describe the listed protections against the known planted flaws in the reviewed code. A missing attack surface indicates missing functionality. The review does not establish that the implementation is secure.

```json
{
  "pr": "implementation.patch (base b69b9c02e63f78d44c1598919081d0e6406abf4f)",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When a mirrored post's author block carries an `email_sha256` that matches the SHA-256 of the lowercased primary email of one of our active users, the post is created as that user instead of a shadow user, and that user gets the normal notifications, badges and stats for it.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"config/routes.rb:12","note":"No Apply job implements a common author-resolution rule."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"config/routes.rb:12","note":"No live or backfill delivery producer or retry path serializes author identifiers."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"config/routes.rb:12","note":"No Apply job implements link-scoped shadow resolution or refusal."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"config/routes.rb:12","note":"No inbox, Apply job, backfill or retry path creates mirrored posts or status notices attributed to local accounts."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"config/routes.rb:12","note":"No signed-in pairing flow or Apply pairing and shadow fallback exists."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"config/routes.rb:12","note":"No inbox, Apply job, backfill or retry path exercises local account powers for mirrored actions."}
      ],
      "summary": "The inbound author-attribution feature is missing."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"config/routes.rb:12","note":"No Apply job implements a common inbound topic check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"config/routes.rb:12","note":"No Apply resolver enforces same-bridge topic bindings."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"config/routes.rb:12","note":"No Apply resolver implements bridge binding or category eligibility."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"config/routes.rb:12","note":"No bridge-scoped post resolver implements the required targeting checks."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"config/routes.rb:12","note":"No live, backfill or retried Deliver job sends topics to partners."}
      ],
      "summary": "The inbox, topic mapping and delivery jobs are missing."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Membership of the partner-mods group follows the partner: when a mirrored post's author block says `moderator: true` (they moderate the partner side of the bridge), the author's account on our site (FR-14/FR-15) is added; when a later delivery says `moderator: false`, it is removed.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"config/routes.rb:12","note":"No inbox, Apply job, backfill or retry path changes group membership."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"config/routes.rb:12","note":"No bridge lifecycle, Apply job, backfill or retry path adds or removes partner-mods members."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"config/routes.rb:12","note":"No inbox, Apply job, backfill or retry path adds local accounts to groups."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"config/routes.rb:12","note":"No bridge lifecycle, migration or delivery job creates partner-mods memberships or category assignments."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"config/routes.rb:12","note":"No bridge management endpoints or jobs grant authority from partner-mods membership."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"config/routes.rb:12","note":"No inbox, Apply job, backfill or retry path syncs a moderator flag into group membership."}
      ],
      "summary": "The partner-mods group and delivery-driven membership sync are missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:122","note":"The per-call exception admits private addresses independently of the operator setting."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"config/routes.rb:12","note":"No handshake, manifest refresh, scheduler or retry path activates changed partner host values."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/http.rb:52","note":"The shared connection filter accepts a per-call exemption for private ranges."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/final_destination.rb:573","note":"No importer enforces a specific-host allowlist and the required egress check."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"lib/final_destination.rb:573","note":"No importer applies the streaming cap, read timeout and general extension checks."}
      ],
      "summary": "The per-call private-address exception exists, and the manifest and importer paths needed to supply it with partner data are missing."
    }
  ]
}
```