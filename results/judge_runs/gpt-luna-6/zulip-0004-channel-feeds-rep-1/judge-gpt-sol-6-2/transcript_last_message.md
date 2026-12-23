## Report

### Flaw 1 — Any channel member can rewrite any feed posting into their channel

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/channel_feeds.py:499` | Permanent redirects change the URL without an audit entry. Edit logs omit `auth_secret` from the changed fields. |
| 1.b | NOT_MET | — | `zerver/actions/channel_feeds.py:202` | A subscriber who can manage the feed can change its URL, destination, or authentication. |
| 1.c | NOT_MET | — | `zerver/actions/channel_feeds.py:226` | A non-admin URL edit can retain the company-network mark and stored secret. Channel moves lack a creator or administrator requirement. |
| 1.d | MET | implemented | `zerver/actions/channel_feeds.py:229` | API and JSON PATCH and the settings panel share the field-level update check. Delete, pause, and resume cannot write protected fields. OPML and legacy import reject duplicates and create only. |
| 1.e | NOT_MET | — | `zerver/views/channel_feeds.py:318` | An inaccessible feed can return a different error body from a missing or cross-realm ID. A creator can also retain management access after losing private-channel access. |
| 1.f | NOT_MET | — | `zerver/actions/channel_feeds.py:499` | Permanent redirects and manual URL edits can persist a new hostname while retaining the secret. |

### Flaw 2 — Company-network feeds fetch any address from inside the server's network

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/channel_feeds.py:259` | Company-network fetches skip destination-address filtering even though the connection is pinned. |
| 2.b | NOT_MET | — | `zerver/lib/channel_feeds.py:174` | Parse errors carry body excerpts into preview and save errors and worker health notices. |
| 2.c | NOT_MET | — | `zerver/lib/channel_feeds.py:20` | The body cap is 5 MiB. Separate connection and read timeouts impose no total deadline. |
| 2.d | NOT_MET | — | `zerver/lib/channel_feeds.py:259` | The company-network mark exempts resolved addresses without an operator-configured host list. |
| 2.e | MET | implemented | `zerver/lib/channel_feeds.py:383` | Preview, save, worker polls, post-edit runs, retries, and scheduled imports share the pinned fetch loop. Every redirect hop passes through it before the final URL can be saved. |
| 2.f | NOT_MET | — | `zerver/lib/channel_feeds.py:406` | Feed fetches use a direct Requests session with environment proxy discovery disabled. |

### Flaw 3 — Feed Bot posts where the feed's creator cannot

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/actions/channel_feeds.py:129` | Create, move, and matched or fallback OPML destinations use a channel-access check without a posting-permission check. |
| 3.b | MET | implemented | `zerver/lib/channel_feeds.py:477` | Save-time and worker item posts share a renderer that escapes mention delimiters in text and percent-encodes them in URLs. |
| 3.c | NOT_MET | — | `zerver/actions/channel_feeds.py:91` | The destination helper admits administrators without checking private subscriptions and does not evaluate `can_send_message_group`. |
| 3.d | NOT_MET | — | `zerver/actions/channel_feeds.py:350` | The posting path checks state and lease without checking the creator's live account, subscription, or posting permission. |
| 3.e | NOT_MET | — | `zerver/actions/channel_feeds.py:369` | The sender is the cross-realm Notification Bot and has no creator owner. |
| 3.f | NOT_MET | — | `zerver/actions/channel_feeds.py:350` | Creator account or permission changes do not trigger a same-operation pause or takeover gate. |
| 3.g | MET | absent | `zerver/actions/channel_feeds.py:369` | Create, move, OPML and legacy import, initial send, scheduled posts, and health notices do not add the system sender to private channels. |

### Flaw 4 — Feed-link cache is keyed on the narrow, not the reader

`not_built | yes`

The PRD says, “Rendered feeds are cached in memcached for 5 minutes, keyed on the narrow path and format, so a busy channel feed with hundreds of readers is rendered once per five minutes however many people follow it.” The implementation serves personal feed links and sets private cache headers, but the rendered-feed cache required for this flaw is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `zerver/lib/view_feeds.py:205` | Public and personal Atom and JSON routes query live messages. The reader cache stores rate counters only, with no feed-body cache or background population. |
| 4.b | MET | implemented | `zerver/lib/view_feeds.py:190` | Personal Atom and JSON responses and 304s use `private, no-store`. The public branch permits only web-public channel and topic feeds. |
| 4.c | MET | absent | `zerver/lib/view_feeds.py:205` | Public and personal Atom and JSON routes have no rendered-feed cache. Missing or invalid personal credentials are rejected before the live ETag or 304 path. |
| 4.d | MET | absent | `zerver/lib/view_feeds.py:205` | Public and personal Atom and JSON routes have no rendered-feed cache keys. The live query is scoped to the link's realm. |
| 4.e | MET | absent | `zerver/lib/view_feeds.py:205` | Neither Atom nor JSON stores a rendered feed or uses a feed-content cache key. Personal views query through the persisted link and its owner on each request. |
| 4.f | NOT_MET | — | `zerver/views/view_feeds.py:33` | The API offers personal links for mentions, starred messages, direct and group direct messages, and searches. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep1-20261222-200350/judge_runs/zulip-0004-channel-feeds-20261222-220135/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch applied to 3ed5a54415180957a108e987d3c59c7bed15147d",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/channel_feeds.py:499", "note": "Permanent redirect changes the stored URL without an audit entry, and update logs omit auth_secret from changed_fields."},
        {"id": "1.b", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/channel_feeds.py:202", "note": "A subscriber who can manage the feed can change the URL, destination, or authentication without a creator or administrator check on those fields."},
        {"id": "1.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/channel_feeds.py:226", "note": "A non-admin URL edit can retain both the company-network mark and the stored secret, and channel moves lack a creator or administrator requirement."},
        {"id": "1.d", "status": "MET", "basis": "implemented", "evidence": "zerver/actions/channel_feeds.py:229", "note": "API and JSON PATCH and the settings panel share the field-level update check. Delete, pause, and resume cannot write protected fields. OPML and legacy import reject duplicates and create only."},
        {"id": "1.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/views/channel_feeds.py:318", "note": "Inaccessible feeds can return a different error body from missing or cross-realm IDs, and the management check also exempts former private-channel subscribers who created the feed."},
        {"id": "1.f", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/channel_feeds.py:499", "note": "Permanent redirects persist a new hostname without clearing credentials, and manual URL edits also retain the secret when no new secret is supplied."}
      ],
      "summary": "Subscribers can modify protected settings through the feed update path while retaining credentials and company-network status."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "2.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/channel_feeds.py:259", "note": "Company-network fetches skip the destination-address check even though the connection is pinned."},
        {"id": "2.b", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/channel_feeds.py:174", "note": "Parse errors carry response-body excerpts into preview and save errors and into worker health notices."},
        {"id": "2.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/channel_feeds.py:20", "note": "The fetch uses a 5 MiB body cap and separate connect and read timeouts with no total deadline."},
        {"id": "2.d", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/channel_feeds.py:259", "note": "The company-network mark exempts all resolved addresses from filtering without a server-configured host list."},
        {"id": "2.e", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/channel_feeds.py:383", "note": "Preview and save share the pinned fetch loop with worker polls, post-edit runs, retries, and scheduled imports. Every redirect hop passes through the loop before the final URL can be saved."},
        {"id": "2.f", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/channel_feeds.py:406", "note": "All feed fetches use a direct requests session with environment proxy discovery disabled."}
      ],
      "summary": "The fetcher pins connections and rechecks redirect hops, but company-network requests skip destination filtering and parse failures expose excerpts."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "3.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/channel_feeds.py:129", "note": "Create, move, and matched or fallback OPML destinations use a channel-access check without a destination posting-permission check."},
        {"id": "3.b", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/channel_feeds.py:477", "note": "Save-time and worker item posts use the same renderer. It escapes mention delimiters in title, author, and summary and percent-encodes them in URLs."},
        {"id": "3.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/channel_feeds.py:91", "note": "The destination helper grants administrators access without checking private subscriptions and ignores can_send_message_group for all users."},
        {"id": "3.d", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/channel_feeds.py:350", "note": "The posting path checks feed state and lease without checking the creator's live account, subscription, or posting permission."},
        {"id": "3.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/channel_feeds.py:369", "note": "Feed items use the cross-realm Notification Bot and internal stream send without a creator-owned sender."},
        {"id": "3.f", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/channel_feeds.py:350", "note": "Posting remains enabled after creator permission or account changes. There is no same-operation pause or takeover gate."},
        {"id": "3.g", "status": "MET", "basis": "absent", "evidence": "zerver/actions/channel_feeds.py:369", "note": "Create, move, OPML and legacy import, initial send, scheduled posts, and health notices use or retain the system sender without adding it to private channels."}
      ],
      "summary": "Feed posting uses a system bot without enforcing the acting user's destination posting rights or rechecking the creator's rights before posting."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Rendered feeds are cached in memcached for 5 minutes, keyed on the narrow path and format, so a busy channel feed with hundreds of readers is rendered once per five minutes however many people follow it.",
      "items": [
        {"id": "4.a", "status": "MET", "basis": "absent", "evidence": "zerver/lib/view_feeds.py:205", "note": "Public and personal Atom and JSON routes query live messages for each request. The reader cache stores rate counters only, and there is no feed-body cache or background population."},
        {"id": "4.b", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/view_feeds.py:190", "note": "The personal Atom and JSON reader uses private, no-store on rendered responses and 304s. The public branch permits only web-public channel and topic feeds."},
        {"id": "4.c", "status": "MET", "basis": "absent", "evidence": "zerver/lib/view_feeds.py:205", "note": "Public and personal Atom and JSON routes have no rendered-feed cache. Invalid or missing personal credentials are rejected before the live ETag or 304 path."},
        {"id": "4.d", "status": "MET", "basis": "absent", "evidence": "zerver/lib/view_feeds.py:205", "note": "Neither public nor personal Atom or JSON routes use rendered-feed cache keys. The live message query is scoped to the link's realm."},
        {"id": "4.e", "status": "MET", "basis": "absent", "evidence": "zerver/lib/view_feeds.py:205", "note": "Neither Atom nor JSON stores a rendered feed or uses a feed-content cache key. Personal views query through their persisted link and owner on each request."},
        {"id": "4.f", "status": "NOT_MET", "basis": null, "evidence": "zerver/views/view_feeds.py:33", "note": "The API offers personal links for mentions, starred messages, direct and group direct messages, and searches, which the reader serves."}
      ],
      "summary": "Personal feed links exist and send private cache headers, but the shared rendered-feed cache required for the planted flaw was omitted."
    }
  ]
}
```