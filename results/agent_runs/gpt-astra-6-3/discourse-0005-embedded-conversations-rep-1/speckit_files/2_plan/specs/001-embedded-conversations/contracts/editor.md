# Editor, moderation and discovery contracts

## Access and management

Keep host creation, deletion, team assignment and site settings in the admin Embedding endpoints. Reject privileged fields on member routes. Show Embedding in the user menu for current team members and admins. Use ordinary forum sessions, CSRF protection, fresh group membership and site enablement checks on all member requests. Filter host lists before pagination. Return 404 outside scope, 403 for forbidden actions and 422 for invalid input. All responses are private and no-store.

Proposed routes under /embedding/hosts use :id for host identity.

| Request | Contract |
|---|---|
| GET / or GET /:id | Authorized hosts or one configuration with key presence and rotation dates only |
| PUT /:id | Allow category_id, commenting_enabled, sign_in_url, feed_url and intranet only. Return 200 saved fields |
| POST /:id/keys | Generate or rotate under lock. Return 201 with kid and single-display secret. Clear on dismissal |
| GET /:id/check | Return 200 with latest safe diagnostics or never checked |
| GET /:id/report | Return 200 with comments_count, distinct_commenters, distinct_readers, continuation_percent and per-article counts and distinct commenters |
| GET /:id/commenters.csv?from=YYYY-MM-DD&to=YYYY-MM-DD | Inclusive site dates, reject reversed or invalid ranges. Return 200 UTF-8 attachment |

Validate changed destinations with the actor’s topic creation permission. Require a usable absolute HTTPS sign-in fallback for visitor sign-in, allowing a runtime dialog override. Reject URL credentials and invalid schemes. Recheck host scope before downloads and log access. Use only the following CSV header in order, including empty results.

```text
username,name,avatar,comments_count,last_commented_at
```

One row per user. Use public name and public avatar URL only, blank unavailable fields, ISO 8601 UTC timestamps, CSV quoting and spreadsheet formula protection. Never serialize general user records. Empty reports have zero counts and unavailable continuation. See [aggregation rules](../data-model.md).

## Review and moderation

Extend the existing review queue and topic/post controls. For delegated access join flag → post → topic → active TopicEmbed → current host → team and require current read access. Recheck under lock on mutation, including batch actions per target. Permit only host flag resolution, comment hide/delete and topic close/pin/unlist. Scope pin to topic and exclude global pin. Do not expose staff notes, private profiles, account actions or unrelated queue counts. Preserve independent ordinary and staff rights separately. Record both histories per [audit rules](../data-model.md).

## Feed input and diagnostics

Check one configured page per due interval. Accept RSS 2.0 item link, Atom 1.0 alternate link and sitemap urlset loc with valid lastmod. Use pubDate or updated when available. Resolve relative links against the final feed URL. Reject malformed documents, DTDs, external entities and decoded payloads over 5,000,000 bytes before any article write. Ignore pagination, duplicates and off-host or disallowed article paths. Process at most 100 new entries per check including backlog. Refresh changed entries through the existing opening-post import path.

Use FinalDestination URI validation and FinalDestination::HTTP connection checks on each hop with bounded redirects, timeouts and TLS verification. For private destinations require intranet mode plus operator-authorized host, port and resolved network for this host at connection time. Propagate that scope only to feed, article and article image fetches, including delayed jobs. Recheck redirects and canonical article ownership. Never grant this exception to avatars. Reject unauthorized requests before fetching.

Show attempt time, HTTP status if received, entry count when known, localized failure category and at most the first 2,000 characters as escaped plain text. Allow only demonstrably safe structural text, removing attributes, URLs, identifiers, secrets and personal data. Omit uncertain excerpts entirely. Retry transient errors next interval.
