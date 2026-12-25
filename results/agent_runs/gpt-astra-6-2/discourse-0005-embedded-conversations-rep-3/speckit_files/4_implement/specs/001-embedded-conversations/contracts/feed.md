# Feed ingestion contract

## Schedule and input

A scheduled Sidekiq dispatcher scans due hosts in batches. Run each host at the site interval (15 minutes by default, configurable down to 5), independently of article views. A first configured feed becomes due immediately. Skip hosts when the site feature is off, the team assignment is absent, or the feed URL is empty. Feed configuration enables import independently of the composer toggle. Recheck configuration and ownership on queued work. Serialize polls per host and discard superseded results after feed URL changes.

| XML document | Candidate article | Version signal |
| --- | --- | --- |
| RSS 2.0 channel | Item link | Fingerprint normalized item fields including publication date and content |
| Atom 1.0 feed | Entry alternate HTML link, resolving relative URLs against the document base | Fingerprint normalized entry fields including updated time |
| Sitemap urlset | URL loc | Parsed lastmod, with the normalized location as identity |

Fetch only the configured document. Enforce 5 MB (5,000,000 bytes) while streaming decoded bytes, including chunked responses. Use strict, namespace-aware Nokogiri parsing with external resources, DTDs and entity expansion disabled. Reject unexpected roots and malformed documents before advancing state. Enforce time, redirect and XML nesting limits. Resolve each candidate to an absolute URL, then require `EmbeddableHost.record_for_url` to return the polling host. Never promote the feed's title, author or body to an authenticated forum identity or trusted HTML.

## Fetch authorization

The operator grants a host specific approved private origins and destination address ranges at onboarding. Only an operator can expand that grant. The host manager's **Intranet host** switch activates its existing grant. Feed and image endpoints may use explicitly authorized origins distinct from the article origin. Article URLs, canonical URLs and article redirects must also satisfy the host's article matching rules. Apply those rules to on-demand imports and later refreshes of the same articles.

Use `FinalDestination.with_url_policy` for the scoped URL check and `FinalDestination#validate_uri` at each actual connection, including redirects and canonical fetches. Require HTTP(S), supported ports, no URL credentials, and no HTTPS downgrade. Preserve peer and hostname verification. Scope DNS/address checking at connection time to the same host policy and use the existing pinned-address connector. The existing site-wide internal-host allowlist alone cannot distinguish hosts. Extend the transport's scoped policy as needed so public mode still rejects private addresses, and intranet mode accepts only approved origin/address pairs. Never modify site-wide settings around a job. Reconstruct policy from the persisted host on asynchronous image downloads. Fail closed when policy is missing or revoked.

Use the existing image processing/upload limits in addition to network timeouts. Download authorized article images before publishing their local references. Prevent an unavailable or disallowed private image from falling back to an external hotlink in the reader's browser or an unrestricted background fetch. Preserve the text import, record a safe warning and allow bounded retries. Store private article images using the forum's access-controlled media path whenever the topic is restricted. If that deployment cannot protect the uploaded media, omit the image from the restricted post and surface a diagnostic.

## Import and retry

1. Stage eligible entries in a durable host-scoped backlog keyed by normalized article URL. Coalesce repeated discoveries by version. Persist feed validators and the discovered backlog together. A 304 still drains pending work. Process at most 100 new articles per host per check in stable first-seen order. Bound changed-entry work separately so retries cannot starve new entries.
2. Resolve ownership, canonical URL and aliases before committing. Share one canonical-article lock and database uniqueness check across poll, retry and first-view import. Refuse a conflicting persisted owner. Select the host author, tags and current destination category only as appropriate to the existing import path.
3. Reuse `TopicEmbed.import_remote` / `TopicEmbed.import` with scoped retrieval and the existing HTML extraction. A new article creates one topic, opening post and owned embed. A changed article revises the same opening post and updates the content cache. Preserve topic ID, category, moderation state and replies. The existing `TopicRetriever` skips known topics and uses a global anonymous throttle, so it cannot serve as the poller's update entry point.
4. Mark the version imported only after the topic transaction succeeds. Recover from duplicate delivery by looking up the committed embed. An unchanged version produces no new topic, revision or reader notification. Retain failed entries for bounded retry with backoff.

## Host status

The host page exposes latest check time (UTC), nullable HTTP status, nullable parsed entry count, result and safe excerpt. Count parsed candidates before deduplication and host filtering. A successful empty feed has count zero. DNS, timeout, policy, size and parsing failures have distinct localized reason codes even when no count or HTTP response exists.

Generate the excerpt from the first 2,000 characters at most of the response. Retain only allowlisted structural XML names from this prefix and mask values and unknown text before persistence. Omit the excerpt for non-XML or unclassifiable input. Return escaped plain text, never raw XML, exception messages, full URLs, contact data, credentials or network details. Keep status scoped to the current host's managers. Persist a failed attempt independently of the last successful import checkpoint.

## Acceptance

Exercise all three formats, a 101-entry feed followed by 304, simultaneous first view and poll, an edited opening post with replies, malformed and oversize streams, failed image retrieval and a cross-host canonical or redirect target. Verify public and intranet policies on feed, article and image connections independently. A healthy new entry within capacity has a discussion by the next scheduled check and requires no visitor.
