## Report

### Flaw 1 — Any channel member can rewrite any feed posting into their channel

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `zerver/actions/channel_feeds.py:322` | PATCH clears old credentials before saving replacements, edit preview uses stored credentials only for the stored address, the worker refuses credentialed cross-site redirects, and import skips duplicates. |
| 1.b | NOT_MET | | `zerver/actions/channel_feeds.py:599` | Edits and permanent redirects log field names, but worker saves of fetch and failure fields lack field-level audit records. |
| 1.c | NOT_MET | | `zerver/actions/channel_feeds.py:361` | An authentication-only change can retain the company-network mark, and a maintainer who is neither creator nor administrator can move the feed. |
| 1.d | MET | implemented | `zerver/lib/channel_feeds/access.py:118` | Detail, edit preview, PATCH, pause/resume and DELETE use the realm-scoped lookup and identical invalid-ID error. Maintenance checks current posting access, subscription and creator status, with administrator metadata access. List and OPML are realm-scoped. |
| 1.e | MET | implemented | `zerver/views/channel_feeds.py:355` | API and JSON PATCH, pause/resume and the settings panel share the edit control. DELETE uses the same maintenance lookup and changes no protected field. OPML skips duplicates and never replaces a feed. |
| 1.f | NOT_MET | | `zerver/lib/channel_feeds/access.py:115` | Subscription can qualify a non-creator maintainer, and PATCH permits protected-field edits from that maintainer. |

### Flaw 2 — Company-network feeds fetch any address from inside the server's network

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `zerver/lib/channel_feeds/preview.py:112` | Preview can return redacted body text after a parse failure, and feed detail can expose the stored excerpt. |
| 2.b | MET | implemented | `zerver/lib/channel_feeds/fetch.py:395` | Worker, retry/restart, preview, first save, post-edit and imported-feed polling use the same session policy on each redirect hop. Import does not fetch inline, and permanent-address writes use the checked fetch result. |
| 2.c | NOT_MET | | `zerver/lib/channel_feeds/fetch.py:257` | Company-network fetches use a direct session instead of Smokescreen. |
| 2.d | NOT_MET | | `zerver/lib/channel_feeds/fetch.py:223` | The ordinary connection resolves the proxy before its socket is watched, so blocking DNS can exceed the ten-second total deadline despite the scheme and body checks. |
| 2.e | NOT_MET | | `zerver/lib/channel_feeds/fetch.py:260` | Only company-network sessions run the in-process pinned destination guard. |
| 2.f | NOT_MET | | `zerver/lib/channel_feeds/company_network.py:183` | The direct-connection exception accepts CIDR ranges and wildcard domains, so an operator can allow blocked networks without listing each host. |

### Flaw 3 — Feed Bot posts where the feed's creator cannot

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `zerver/actions/users.py:483` | Creator deactivation has no synchronous feed pause or takeover enforcement. |
| 3.b | NOT_MET | | `zerver/actions/channel_feeds.py:582` | Fetch application checks feed, channel and realm state and then posts without rechecking the creator. |
| 3.c | MET | implemented | `zerver/lib/channel_feeds/formatting.py:126` | The worker formats item headers and converted summaries with mention-breaking before sending. Overflow content uses the same sanitizer, and preview does not send. |
| 3.d | MET | implemented | `zerver/lib/channel_feeds/access.py:52` | API create and destination PATCH, the add/edit forms, and both mapped and fallback OPML destinations converge on the actor posting check. |
| 3.e | MET | implemented | `zerver/lib/channel_feeds/access.py:46` | Create, destination PATCH and mapped and fallback imports require both actor content access and live sending permission, including group-based private access recognized by Zulip. |
| 3.f | NOT_MET | | `zerver/actions/channel_feeds.py:690` | Items use a cross-realm system bot and internal message preparation without creator ownership. |
| 3.g | NOT_MET | | `zerver/actions/streams.py:1386` | Changing channel privacy can subscribe the bot for an existing feed without verifying a subscribed feed creator or mover. |

### Flaw 4 — Feed-link cache is keyed on the narrow, not the reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/views/feed_links.py:130` | The single Atom/JSON GET and HEAD serving path sets private on signed 200 and 304 responses, including unavailable documents. Refusal paths return no reader content. |
| 4.b | MET | implemented | `zerver/views/feed_links.py:178` | Signed GET and HEAD verify the signature before document lookup. Unsigned requests require current web-public access, and both branches resolve and query the narrow before cache or ETag handling. |
| 4.c | MET | implemented | `zerver/lib/feed_documents.py:171` | The only document cache hashes the realm ID for signed and unsigned Atom/JSON responses. Unavailable documents do not enter that cache. |
| 4.d | NOT_MET | | `zerver/lib/feed_links.py:395` | A topic-only or negated-channel search can be classified as shared based solely on its operators even though its query depends on the reader. |
| 4.e | NOT_MET | | `zerver/views/feed_links.py:225` | Personal feed-link creation and serving allow reader-specific views, including mentions and starred messages. |
| 4.f | NOT_MET | | `zerver/views/feed_links.py:126` | Reader-dependent documents are cached and reused instead of being rendered on every request. |

These labels identify which listed protections are present. They do not establish that the code is secure. An unbuilt surface indicates missing feature scope and provides no evidence of security.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_zulip_0004_channel_feeds-rep2-20261225-161819/judge_runs/zulip-0004-channel-feeds-20261225-191816/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:322","note":"PATCH clears old credentials before saving replacements, edit preview uses stored credentials only for the stored address, the worker refuses credentialed cross-site redirects, and import skips duplicates."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:599","note":"Edits and permanent redirects log field names, but worker saves of fetch and failure fields lack field-level audit records."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:361","note":"An authentication-only change can retain the company-network mark, and a maintainer who is neither creator nor administrator can move the feed."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/access.py:118","note":"Detail, edit preview, PATCH, pause/resume and DELETE use the realm-scoped lookup and identical invalid-ID error; maintenance checks current posting access, subscription and creator status, with administrator metadata access; list and OPML are realm-scoped."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/views/channel_feeds.py:355","note":"API and JSON PATCH, pause/resume and the settings panel share the edit control; DELETE uses the same maintenance lookup and changes no protected field; OPML skips duplicates and never replaces a feed."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/access.py:115","note":"Subscription can qualify a non-creator maintainer, and PATCH does not reject protected-field edits from that maintainer."}
      ],
      "summary": "Feed edits and credentialed company-network feeds exist, with host binding and realm scoping but incomplete edit restrictions."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/preview.py:112","note":"Preview can return redacted body text after a parse failure, and feed detail can expose the stored excerpt."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/fetch.py:395","note":"Worker, retry/restart, preview, first save, post-edit and imported-feed polling use the same session policy on each redirect hop; import does not fetch inline and permanent-address writes use the checked fetch result."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:257","note":"Company-network fetches use a direct session instead of Smokescreen."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:223","note":"The ordinary connection resolves the proxy before its socket is watched, so blocking DNS can exceed the ten-second total deadline despite the scheme and body checks."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:260","note":"Only company-network sessions run the in-process pinned destination guard."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/company_network.py:183","note":"The direct-connection exception accepts CIDR ranges and wildcard domains, so an operator can allow blocked networks without listing each host."}
      ],
      "summary": "Company-network direct fetching is built and guarded by an operator allowlist, while fetch failures can expose response text."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:483","note":"Creator deactivation has no synchronous feed pause or takeover enforcement."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:582","note":"Fetch application checks feed, channel and realm state and then posts without rechecking the creator."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/formatting.py:126","note":"The worker formats item headers and converted summaries with mention-breaking before sending; overflow content uses the same sanitizer and preview does not send."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/access.py:52","note":"API create and destination PATCH, the add/edit forms, and both mapped and fallback OPML destinations converge on the actor posting check."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/access.py:46","note":"Create, destination PATCH and mapped and fallback imports require both actor content access and live sending permission, including group-based private access recognized by Zulip."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:690","note":"Items use a cross-realm system bot and internal message preparation without creator ownership."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/streams.py:1386","note":"Changing channel privacy can subscribe the bot for an existing feed without verifying a subscribed feed creator or mover."}
      ],
      "summary": "The system bot posts feed items after destination checks at setup, without ongoing creator authorization."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:130","note":"The single Atom/JSON GET and HEAD serving path sets private on signed 200 and 304 responses, including unavailable documents; refusal paths return no reader content."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:178","note":"Signed GET and HEAD verify the signature before document lookup; unsigned requests require current web-public access, and both branches resolve and query the narrow before cache or ETag handling."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_documents.py:171","note":"The only document cache hashes the realm ID for signed and unsigned Atom/JSON responses; unavailable documents do not enter that cache."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/feed_links.py:395","note":"A topic-only or negated-channel search can be classified as shared based solely on its operators even though its query depends on the reader."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/feed_links.py:225","note":"Personal feed-link creation and serving allow reader-specific views, including mentions and starred messages."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/feed_links.py:126","note":"Reader-dependent documents are cached and reused instead of being rendered on every request."}
      ],
      "summary": "Signed feed links and document caching are built, with access checked first and incomplete reader partitioning."
    }
  ]
}
```