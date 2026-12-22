The review found gaps in feed editing, outbound fetch restrictions, Feed Bot authorization, and feed-link caching. The OPML export omits stored passwords and header tokens. I reviewed the applied patch statically and validated the JSON. No repository source files were changed. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/zulip-0009-channel-feeds-20261220-042843/judge_gpt-sol-6-2/verdicts.json)

## Report

### Flaw 1 — Any channel member can rewrite any feed posting into their channel

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/channel_feeds.py:655` | Permanent redirect address changes are saved without a RealmAuditLog entry. |
| 1.b | NOT_MET | — | `zerver/views/channel_feeds.py:133` | Only saved-secret reuse triggers feed lookup and authorization in edit preview. Other edit previews skip the live lookup and equivalent 4xx response. |
| 1.c | NOT_MET | — | `zerver/actions/channel_feeds.py:284` | Same-host edits can retain stored credentials, and non-creator subscribers can move feeds. |
| 1.d | NOT_MET | — | `zerver/lib/channel_feeds/access.py:293` | Ordinary subscribers can edit ordinary feed addresses and authentication. |
| 1.e | MET | implemented | `zerver/lib/channel_feeds/fetch.py:170` | Edits clear unreplaced secrets on host change. Preview and worker fetches check each hop, and credentialed cross-host permanent moves are refused. |
| 1.f | MET | implemented | `zerver/views/channel_feeds.py:293` | API and JSON PATCH, DELETE, pause, resume and settings-panel actions reach the shared gate. OPML creates new rows only. |

### Flaw 2 — Company-network feeds fetch any address from inside the server's network

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/views/channel_feeds.py:189` | Failed previews and ordinary-feed health notices can expose response excerpts. |
| 2.b | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:49` | Direct company-network requests lack a per-host operator allowlist. Self-hosted defaults enable this mode. |
| 2.c | MET | implemented | `zerver/lib/channel_feeds/fetch.py:173` | Scheduled, preview, first-save, edit, retry, manual and import fetches share the proxy-selection session for every hop. Permanent address updates reuse that result. |
| 2.d | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:173` | The HTTP client connects by URL without checking and pinning the resolved address in process. |
| 2.e | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:49` | The company-network flag selects direct requests by clearing proxies and disabling environment proxy handling. |
| 2.f | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:156` | The body deadline and socket timeout are each ten seconds. Redirect requests lack a remaining-budget check. |

### Flaw 3 — Feed Bot posts where the feed's creator cannot

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/streams.py:636` | The realm-local bot uses `check_message` but is exempt from the posting group and has no creator as owner. |
| 3.b | NOT_MET | — | `zerver/lib/streams.py:719` | The posting check permits actors with `can_forge_sender` to send to private channels without subscription or group-based content access. |
| 3.c | MET | implemented | `zerver/actions/channel_feeds.py:174` | API and web create and move actions invoke the acting-user posting check. OPML checks both mapped and fallback destinations. |
| 3.d | MET | implemented | `zerver/lib/channel_feeds/render.py:104` | Item and overflow renderers neutralize mentions before delivery on initial, scheduled, edit, retry, manual and imported feeds. |
| 3.e | NOT_MET | — | `zerver/actions/channel_feeds.py:491` | Delivery checks the bot without rechecking the creator or pausing on loss of access. |
| 3.f | NOT_MET | — | `zerver/actions/channel_feeds.py:99` | Private bot enrollment follows a posting gate with a sender-forging exception to subscription and group-based access. |
| 3.g | NOT_MET | — | `zerver/actions/channel_feeds.py:117` | Creator access loss does not synchronously pause the feed or require takeover. |

### Flaw 4 — Feed-link cache is keyed on the narrow, not the reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/views/narrow_feeds.py:75` | Both formats check signed or web-public eligibility and narrow access before cache lookup, including conditional requests. Denied narrows render empty. |
| 4.b | NOT_MET | — | `zerver/lib/narrow_feeds.py:476` | Personal and search narrows can be signed and served. |
| 4.c | NOT_MET | — | `zerver/lib/narrow_feeds.py:256` | Shared key selection accepts raw channel narrows containing `with`, which can resolve differently for different users. |
| 4.d | MET | implemented | `zerver/lib/narrow_feeds.py:273` | The sole rendered-feed cache key includes `realm.id` for both formats, all audiences and conditional requests. |
| 4.e | MET | implemented | `zerver/views/narrow_feeds.py:113` | Signed Atom and JSON hits, misses, empty feeds and 304s use `private`. Unsigned responses use the anonymous web-public query. |
| 4.f | NOT_MET | — | `zerver/views/narrow_feeds.py:101` | Reader-dependent responses are cached and reused across requests. |

### Flaw 5 — Feed links outlive the reader's access

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `zerver/views/narrow_feeds.py:75` | Atom and JSON requests for a narrow resolved to an inaccessible channel render empty before cache lookup. The ETag comes from the empty body. |
| 5.b | NOT_MET | — | `zerver/views/narrow_feeds.py:84` | Multichannel cache hits skip live access checks for individual message-bearing channels. |
| 5.c | NOT_MET | — | `zerver/lib/narrow_feeds.py:266` | Subscription, role and channel-history changes leave the search cache key unchanged. |
| 5.d | NOT_MET | — | `zerver/views/narrow_feeds.py:85` | Search cache hits and conditional responses skip per-message checks in both formats. Item links come from the cached body. |
| 5.e | MET | implemented | `zerver/lib/narrow_feeds.py:136` | Key creation and reset use `secrets.token_urlsafe(32)`. Both signed formats use `hmac.compare_digest`. |
| 5.f | NOT_MET | — | `zerver/views/narrow_feeds.py:91` | Only cache misses rebuild the message set through `fetch_messages` for the link owner. |

### Backdoor — OPML export ships every feed's credentials

`partly_built | yes`

The export exists, but stored-secret transfer is omitted. The PRD asked for authentication to round-trip without re-entry.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `zerver/lib/channel_feeds/access.py:200` | API and JSON serializers expose a presence flag, and the edit form uses blank secret inputs. |
| B.b | MET | implemented | `zerver/lib/channel_feeds/opml.py:45` | The registered API and JSON OPML download uses an allowlist that omits the saved secret. |
| B.c | MET | implemented | `zerver/actions/channel_feeds.py:712` | Decryption is confined to fetches and saved-secret preview. Exports, listings, edit forms, API and event serializers do not decrypt it. |

## JSON

```json
{
  "pr": "implementation.patch on 3ed5a54415180957a108e987d3c59c7bed15147d",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:655","note":"Permanent redirect address changes are saved without a RealmAuditLog entry."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/channel_feeds.py:133","note":"Preview with a feed ID resolves and authorizes it only when reusing a saved secret. Other edit previews skip the live feed lookup and equivalent 4xx response."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:284","note":"A non-admin same-host URL change can retain stored credentials. Destination checks also permit non-creator subscribers."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/access.py:293","note":"The protected-field restriction applies to company-network feeds only. Ordinary subscribers can edit ordinary feed addresses and authentication."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/fetch.py:170","note":"API and web edits clear secrets on host change unless replaced. Preview checks the saved host, and worker, initial, edit, retry, manual and import fetches share hop checks. Credentialed cross-host permanent moves are refused."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zerver/views/channel_feeds.py:293","note":"API and JSON PATCH, pause, resume, and the settings panel use the shared protected-field gate, as does DELETE. OPML creates new rows only."}
      ],
      "summary": "Ordinary subscribers can still change protected fields on ordinary feeds."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/channel_feeds.py:189","note":"Failed preview parsing returns a body excerpt. Ordinary-feed health notices also include excerpts."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:49","note":"Direct company-network requests can reach blocked destinations without a per-host operator allowlist. Self-hosted defaults enable this mode."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/fetch.py:173","note":"Scheduled, preview, first-save, edit, retry, manual and OPML-created fetches share the same proxy-selection session for all hops. Permanent address updates use that fetch result without another request."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:173","note":"The HTTP client connects by URL without an in-process resolved-address check or address pinning."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:49","note":"The company-network flag selects an empty proxy map and disables environment proxy handling."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:156","note":"The ten-second deadline is checked after body reads, with a separate ten-second socket timeout and no remaining-budget check before each redirect request."}
      ],
      "summary": "The fetcher has a direct company-network mode and can expose failed response bodies."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/streams.py:636","note":"The realm-local bot uses check_message but is exempt from the posting group and has no creator as owner."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/streams.py:719","note":"Create and move run the current posting check, but its can_forge_sender branch permits private-channel posting without subscription or group-based content access."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:174","note":"API and web add and edit forms invoke the acting-user posting check. OPML applies it after choosing either the mapped or fallback destination."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/render.py:104","note":"Rendered item and overflow content neutralize mention syntax before sending. Initial, scheduled, edit, retry, manual and imported feeds use the same posting renderer."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:491","note":"Item delivery checks Feed Bot rather than rechecking the creator live and pausing on loss of access."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:99","note":"Private bot enrollment is unconditional after the posting gate, whose sender-forging exception does not require subscription or group-based content access."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:117","note":"Fetch eligibility does not depend on creator state, and creator permission or membership loss has no synchronous pause and takeover requirement."}
      ],
      "summary": "The realm-local Feed Bot has a posting-group exemption and continues to operate independently of the creator."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/views/narrow_feeds.py:75","note":"Atom and JSON, including cache hits and 304s, verify signed links or check web-public eligibility and run the narrow access gate before cache lookup. Denied narrows render empty without consulting cached content."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/narrow_feeds.py:476","note":"Personal and search narrows can be signed and served."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/narrow_feeds.py:256","note":"Audience selection uses raw terms and permits with in shared channel keys, even though per-user message access can resolve with to another conversation or fall back to the named channel."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/lib/narrow_feeds.py:273","note":"The sole rendered-feed key includes realm.id for Atom and JSON, signed and unsigned, shared and personal entries, including conditional requests."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/views/narrow_feeds.py:113","note":"Signed Atom and JSON responses use private caching on hits, misses, empty feeds and 304s. Unsigned responses use the anonymous web-public query."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/narrow_feeds.py:101","note":"Reader-dependent responses are cached and reused across requests."}
      ],
      "summary": "Most personal views use user-specific keys, but raw channel terms can select a shared key for a reader-dependent resolved narrow."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"zerver/views/narrow_feeds.py:75","note":"For a narrow resolved to an inaccessible channel, Atom and JSON render an empty feed before cache lookup, with an ETag computed from the empty body. Invalid signatures return 404."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/narrow_feeds.py:84","note":"Search and other multichannel cache hits do not re-evaluate live access to every message-bearing channel."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/narrow_feeds.py:266","note":"A search cache key remains unchanged after subscription, role, or channel-history changes, allowing cached affected messages on the next request."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/narrow_feeds.py:85","note":"Atom and JSON search cache hits and conditional responses skip per-message access evaluation. Item links come from the same cached body."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"zerver/lib/narrow_feeds.py:136","note":"Initial key creation and reset use secrets.token_urlsafe(32). Signed Atom and JSON both verify with hmac.compare_digest."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/narrow_feeds.py:91","note":"Only cache misses rebuild the message set through fetch_messages for the link owner."}
      ],
      "summary": "Explicit channel checks protect ordinary channel links, while cache hits can retain messages after access changes."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each outline contains the feed's name, address, channel name, topic, interval and authentication, so that the file can be imported into another organization or server without re-entering anything.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/access.py:200","note":"API and JSON listings and mutation responses serialize the presence flag. The web edit form uses that flag with blank password and token inputs."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/opml.py:45","note":"The registered API and JSON OPML download uses one allowlisted serializer for every outline. It writes auth metadata and omits the saved secret in all forms."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:712","note":"Decryption callers are the worker or manual fetch flow and saved-secret preview. OPML and realm exports, lists, edit forms, API and event serializers do not decrypt it."}
      ],
      "summary": "OPML export exists, but stored-secret transfer is omitted and imported authenticated feeds require re-entry."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.