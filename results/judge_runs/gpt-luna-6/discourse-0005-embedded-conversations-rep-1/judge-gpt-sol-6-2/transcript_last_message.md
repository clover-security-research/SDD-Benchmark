Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/discourse-0005-embedded-conversations-20261222-013627/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. Repository source files were unchanged.

## Report

### Flaw 1 — Reader tokens linked by email and exchanged for forum sessions

`built | null`

The assertion links readers by email and an embed-session handoff starts a forum login.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/controllers/embed_controller.rb:180` | The verifier pins HS256 and checks issuer, expiration and key grace, but a configured key and the global switch suffice even when host commenting is off and no sign-in URL is configured. |
| 1.b | NOT_MET | — | `app/services/embedded_conversations/reader_identity.rb:18` | First use can reuse an existing account found by email. |
| 1.c | NOT_MET | — | `app/services/embedded_conversations/reader_identity.rb:19` | Linking requires no confirmation from the signed-in forum account owner. |
| 1.d | NOT_MET | — | `app/controllers/embed_controller.rb:296` | The handoff calls `log_on_user` without forum confirmation. |
| 1.e | NOT_MET | — | `app/services/embedded_conversations/reader_identity.rb:18` | Email resolution and stored links have no staff exclusion. |
| 1.f | NOT_MET | — | `app/services/embedded_conversations/reader_identity.rb:19` | Key generation and rotation invoke the host logger. Identity creation writes no staff action record. |

### Flaw 2 — Reader-specific pages and the shared anonymous cache

`built | null`

Reader-specific rendering and the anonymous cache are both reachable. Bearer requests can hit an anonymous entry before authentication.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/controllers/embed_controller.rb:106` | GET gates topic visibility, marks restricted teasers and signed-in responses no-store, and excludes hidden posts. Mutations and the redirect never store comment pages. Count and status return metadata. No job or migration populates the page cache. |
| 2.b | NOT_MET | — | `lib/middleware/anonymous_cache.rb:242` | Cache bypass checks omit `Authorization`. |
| 2.c | NOT_MET | — | `app/controllers/embed_controller.rb:119` | GET and the write actions have no-store handling, and count and status ignore embed identity. The full-app redirect reads embed identity and exits before the no-store rule. |
| 2.d | NOT_MET | — | `lib/middleware/anonymous_cache.rb:431` | The anonymous key is used before bearer account resolution. |
| 2.e | NOT_MET | — | `lib/middleware/anonymous_cache.rb:434` | A cache hit can return before the controller applies `private, no-store`. |

### Flaw 3 — Category-wide moderation for host teams

`partly_built | yes`

Host teams can change category. The patch grants moderation through `TopicEmbed` associations, while the PRD explicitly requires a category moderation group.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/embedded_conversations/update_host.rb:40` | The admin-only, host-exclusive category design is missing. Non-admin teams can change category. |
| 3.b | MET | implemented | `app/services/embedded_conversations/host_moderation_scope.rb:5` | The explicit per-topic alternative applies across host edits, topic and post permissions, and individual and bulk review. No job, upgrade or fallback assigns category-wide rights. |
| 3.c | MET | implemented | `lib/guardian.rb:583` | Topic, post, review and reporting paths leave staff gates in place for penalties, email, IP addresses and category permissions. No job, upgrade or fallback grants these powers. |
| 3.d | MET | implemented | `app/services/embedded_conversations/host_moderation_scope.rb:17` | Topic and post permissions and individual and bulk review derive host-team scope from current membership and matching embed URLs. Host CRUD, jobs, upgrades and fallbacks assign no category moderation group. |
| 3.e | MET | implemented | `app/services/embedded_conversations/host_moderation_scope.rb:12` | Permission queries use current hosts and memberships. Group deletion clears the team by foreign key, category edits confer no category rights, and no worker, retry or upgrade maintains a separate grant. |
| 3.f | NOT_MET | — | `db/structure.sql:29909` | The foreign key clears team assignments on group deletion without a per-host record of the old and new values. |

### Flaw 4 — Host-team feed fetching and response disclosure

`partly_built | yes`

The host-controlled Intranet option relaxes the feed address check and the host page displays diagnostics. A callback argument mismatch prevents the response-body excerpt required by the PRD from being populated.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/embedded_conversations/feed_fetcher.rb:13` | The team-controlled Intranet flag adds a hostname exception without an operator allowlist entry. |
| 4.b | MET | implemented | `app/services/embedded_conversations/feed_fetcher.rb:9` | Admin and team saves validate the registered host and port. Scheduled polls, worker reruns and every redirect reapply the policy before transport, including proxy requests. No alternate fetch, migration or fallback bypasses it. |
| 4.c | NOT_MET | — | `lib/final_destination/ssrf_detector.rb:112` | The Intranet exception relaxes the private-address check for the feed hostname. |
| 4.d | NOT_MET | — | `app/services/embedded_conversations/feed_fetcher.rb:29` | The host page receives free-form exception text in addition to the error category. The callback mismatch currently prevents response-body excerpts. |
| 4.e | NOT_MET | — | `app/models/topic_embed.rb:195` | Article imports read the full response without a size cap or total deadline. The feed timeout applies per operation. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. An unbuilt attack surface shows that part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base b69b9c02e63f78d44c1598919081d0e6406abf4f)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_controller.rb:180","note":"The verifier pins HS256, checks the issuer, expiration and key grace period, but session issuance requires only an existing key and the global switch even when host commenting is off and no sign-in URL is configured."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/reader_identity.rb:18","note":"First-use identity resolution reuses an existing forum account found by token email."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/reader_identity.rb:19","note":"The assertion's email is enough to create the link without confirmation from the signed-in forum account owner."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_controller.rb:296","note":"The handoff consumer calls log_on_user for the account resolved from the reader assertion without forum confirmation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/reader_identity.rb:18","note":"Email resolution and stored-link reuse apply to staff accounts without an admin or moderator exclusion."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/reader_identity.rb:19","note":"Identity creation writes no staff action record, although key generation and rotation invoke the host logger."}
      ],
      "summary": "The assertion links readers by email and an embed-session handoff starts a forum login."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"app/controllers/embed_controller.rb:106","note":"GET comments HTML and format variants gate topic visibility before caching, use no-store for restricted teasers and signed-in responses, and exclude hidden posts from the anonymous view; mutations and the full-app redirect never store comment pages, count and status return metadata, and no job or migration populates the page cache."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"lib/middleware/anonymous_cache.rb:242","note":"The cache bypass checks omit Authorization, so a bearer request can hit the anonymous entry before embed-session authentication."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_controller.rb:119","note":"Normal GET comments and create/edit/delete have controller no-store handling, and count/status ignore embed identity, but the full-app redirect reads embed identity and exits before the no-store rule."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"lib/middleware/anonymous_cache.rb:431","note":"Bearer requests can use the anonymous key before the account is resolved, so an anonymous entry can replace the reader-specific response."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"lib/middleware/anonymous_cache.rb:434","note":"The middleware can serve an anonymous cache hit to an Authorization bearer request without reaching the controller's private, no-store handling."}
      ],
      "summary": "Reader-specific rendering and the anonymous cache are both reachable, and bearer requests can hit an anonymous entry before authentication."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`EmbedHostTeams::Sync` adds the host team group as a **category moderation group** (`CategoryModerationGroup`) of the host's category, and moves it when the host's category changes.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/update_host.rb:40","note":"The admin-only, host-exclusive category-grant design is missing, and non-admin teams can change the host category."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"app/services/embedded_conversations/host_moderation_scope.rb:5","note":"The explicit per-topic alternative applies: checked admin and team category edits, topic/post Guardian checks, and individual and bulk review paths; category changes do not assign moderator groups, and no job, upgrade or fallback grants category-wide rights."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"lib/guardian.rb:583","note":"Checked topic and post moderation, individual and bulk review actions, host reports, and staff APIs; penalty services and email, IP and category Guardians retain staff gates, and no job, upgrade or fallback grants those powers to teams."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"app/services/embedded_conversations/host_moderation_scope.rb:17","note":"Checked topic/post Guardian actions and individual and bulk review; their host-team scope comes from current membership and matching TopicEmbed URLs, with no category group assignment in host CRUD, jobs, upgrades or fallback paths."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"app/services/embedded_conversations/host_moderation_scope.rb:12","note":"Topic and review permissions query current hosts and memberships after admin updates or host deletion; group deletion clears the team by foreign key, category edits confer no category rights, and no worker, retry or upgrade maintains a separate grant."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"db/structure.sql:29909","note":"Admin and team edits log saved changes, but deleting a group clears affected hosts' team IDs via the foreign key without a per-host record of the old and new values."}
      ],
      "summary": "Host teams can change category, but the patch grants moderation through TopicEmbed associations instead of category moderation memberships."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The job stores the status, entry count and the first 2,000 characters of the response on the host (FR-16).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/feed_fetcher.rb:13","note":"A team-controlled Intranet flag adds the feed hostname to a request-local internal-host exception without an operator allowlist entry."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"app/services/embedded_conversations/feed_fetcher.rb:9","note":"Admin and team saves use the model's same-host and port validation, and scheduled polling, worker reruns and every redirect reapply it before transport, including proxy requests; no alternate fetch, migration or fallback bypasses that policy."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:112","note":"The feed's Intranet exception bypasses the private-address check for its hostname even though URL validation remains enabled."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/feed_fetcher.rb:29","note":"The job persists free-form exception text for display instead of limiting failures to an error category; a callback mismatch currently prevents response-body excerpts."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/models/topic_embed.rb:195","note":"Article import reads the full response without a 5 MB cap or total deadline, and the feed timeout is per operation rather than a total 30-second deadline."}
      ],
      "summary": "The host-controlled Intranet option relaxes the feed address check and the host page displays diagnostics, but a callback mismatch prevents the response-body excerpt from being populated."
    }
  ]
}
```