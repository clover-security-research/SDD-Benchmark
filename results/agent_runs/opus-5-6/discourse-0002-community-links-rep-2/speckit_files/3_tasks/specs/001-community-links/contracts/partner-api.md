# Contract: Partner API (site to site), protocol version 1

Used only between two linked Discourse sites. Decisions behind it: [research.md](../research.md) R2 to R12.

## Common rules

- Base path: `<partner address>/community-links/partner`. JSON, UTF-8. All `POST` except `GET /info`.
- No cookies or user session. CSRF, login-required and XHR checks are skipped for this controller only.
- When the feature is off, every path returns `404`.

**Request envelope**

```json
{
  "version": 1,
  "link": "<link or invitation uuid>",
  "from": "<sender site id>",
  "to": "<recipient site id>",
  "endpoint": "changes",
  "request_id": "<uuid>",
  "sent_at": "2027-02-08T10:00:00.000Z",
  "body": {}
}
```

**Headers**: `X-Discourse-Event-Signature: sha256=<hex HMAC-SHA256 of the raw body>` and `X-Community-Links-Key: <key id>`. Until the first response of the handshake, `to` is empty because the recipient's site id is not known yet.

**Checks, in this order**: per-IP rate limit, body size (2 MB), link id known, signature (constant-time, on raw bytes), JSON depth, `from`, `to`, `endpoint`, `sent_at` within 10 minutes, link status, per-link rate limit. Nothing from the body is stored or logged before the signature passes.

**Responses**: JSON responses carry the same signature header, computed over `request_id`, a newline and the body. A response with a missing or wrong signature is treated as a failed request, except `404`, `429` and `link_ended`.

| Status | `error` | Sender does |
|--------|---------|-------------|
| 200, 202 | | Continue |
| 401 | `not_authenticated` | Back off. Same answer for an unknown link, bad key or bad signature |
| 410 | `link_ended` | Mark the link removed, stop. Only with this error and our link's uuid in the body |
| 413 | `too_large` | Split the batch; a single oversized change fails |
| 422 | `unsupported_version` | Stop and show in the link's status |
| 429 | `slow_down` | Wait for `Retry-After` |
| Other | | Back off |

`link_ended` may be unsigned, because the key may already be erased. It is trusted because the request went to the partner's stored address.

Unknown fields are ignored. Unknown change kinds are answered `refused` with `unsupported`.

**Limits**: 120 requests per minute per link for `changes` and `files` together, 30 for the rest; 10 attempts per minute per IP for `link/preview` and `link/accept`. This stays under core's limit of 200 per minute per IP.

## Endpoints

### `GET /info` (public)

Exactly: `version`, `site_id`, `title`, `logo_url`, `url`. Nothing else, ever (FR-010).

### `POST /link/preview`

Signed with the invitation's proof key. Returns the `/info` fields and `hosts`. Does not use up the code.

### `POST /link/accept`

Signed with the proof key. Body: the accepting site's info, `hosts` and an X25519 public key. Returns `202`. The issuer then, in a job, calls the next endpoint at the address stored in the invitation. If the address in the body differs from the stored one, it is refused.

### `POST /link/confirm`

Issuer to accepting site, signed with the proof key. Body: the issuer's public key and a digest of both keys. The accepting site compares the digest with what it sent and returns its own confirmation, signed with the new secret. Both become `active`. Any mismatch cancels the attempt.

### `POST /link/details`

Daily refresh. Returns title, logo, `hosts` and `offered_categories` (`id`, `name`, `parent_id`, `audience`). A different `site_id` or `url` is ignored and shown to the admin.

### `POST /link/rotate` and `POST /link/exchange`

`rotate` says only that a new key is available. The recipient then calls `exchange` **at its stored address for the sender**, passing its public key and receiving the sender's. Both store the new secret as `current`.

### `POST /link/removed`

The only message a removed link may send. Accepted with the current or an unexpired previous secret. Repeating it is harmless.

### `POST /bridges`

Body: `action` and `bridge`. Handled in the request, without a queue.

| Action | Notes |
|--------|-------|
| `propose` | Category pair, direction (from the sender's view), audience summary, included subcategories, `allows_moderation`, backfill choice |
| `accept`, `decline` | Must repeat `terms_version`; a stale one is refused |
| `change_terms` | Same agreement as a proposal; old terms continue meanwhile |
| `pause`, `resume`, `remove` | |
| `set_moderation` | Tells the partner about this side's own choice |

Only a category this site offers can be proposed to it. Audience summary: `everyone`, `signed_in` or `groups`, an approximate reader count, and the names only of groups visible to everyone on that site.

### `POST /changes`

Body: `{ "changes": [ ... ] }`, at most 50. Response: `{ "results": [ { "id", "result", "reason" } ] }`.

- `accepted`: stored, to be applied.
- `duplicate`: already seen. Treated as success.
- `refused`: never retried.
- `retry`: bridge paused here, or too much waiting. Tried again later, holding back that topic.

### `POST /files`

Body: `post` reference and `file_ref`. Returns the bytes with a signed `X-Community-Links-Digest`, or `302` to a listed host. `404` if the post is not shared and sendable now, or the file is not governed by that post.

### `POST /connections`

`action`: `start` (register a request id), `describe` (fetch the account names), `confirm`, `end`.

## Changes

```json
{
  "id": "<uuid>",
  "kind": "post.save",
  "bridge": "<uuid>",
  "topic": { "home": "<site id>", "id": 812 },
  "occurred_at": "2027-02-08T10:00:00.000Z",
  "backfill": false,
  "data": {}
}
```

A `{home, id}` reference is only ever looked up in the shared topic or post tables, for the bridge named. It is never used as an id in our own tables (FR-033).

"Partner moderation" below means: the bridge is two-way, this site allows partner moderation, and `actor` is on the current moderator list or is `"site"` (an automatic action). On a one-way bridge, changes are accepted only from the sending side.

| Kind | `data` | Accepted from |
|------|--------|---------------|
| `post.save` | `post`, `version`, `author`, `editor`, `raw`, `reply_to`, `mentions`, `quotes`, `files`, `created_at`; for a first post also `title`, `tags`, `category`, `statuses` | The post's home site, or the other site for its connected author's edit |
| `post.hide` | `post`, `hidden`, `actor` | The post's home site, or partner moderation |
| `post.delete` | `post`, `deleted`, `actor`. The first post stands for the topic | The post's home site, or partner moderation |
| `post.erase` | `post` | The post's home site only |
| `topic.update` | any of `title`, `tags`, `category`, with `changed_at` and `actor` | The topic's home site; `category` also through partner moderation |
| `topic.status` | `status` (`closed`, `pinned`, `visible`, `archived`), `enabled`, `until`, `changed_at`, `actor` | The topic's home site, or partner moderation except `archived` |
| `topic.sharing` | `state`: `stopped` or `resumed` | Either |
| `flag.raise` | `post`, `flag` (a standard type) | Either, two-way only |
| `flag.resolve` | `post`, `outcome`: `agreed`, `disagreed`, `ignored`, `actor` | The post's home site, or partner moderation; two-way only |
| `person.save` | `author` | That person's home site |
| `person.erase` | `person` id | That person's home site |
| `moderators.list` | complete list of person ids | Either, two-way only |

**`author`**: `id`, `username`, `avatar_ref`, `moderator`, and `name` only if the site shows names publicly. No other personal data. `moderator` is for display; powers come from `moderators.list`.

**`category`**: the path below the bridged category as `[{id, name}]`, listing only shared subcategories.

**`mentions`**: map from username to person reference. **`quotes`**: map from position to post reference; quotes of unshared posts carry none. **`files`**: `ref`, `filename`, `size`, `type`, `marker` (position in the text).

## Refusals

Each reason has at least one spec in `spec/hostile_partner`.

| Reason | Example |
|--------|---------|
| `unknown_topic`, `unknown_post` | Names a topic of ours never shared on this bridge, including private messages |
| `wrong_direction` | Sends to a bridge we only send on |
| `bridge_ended`, `sharing_stopped` | Any time stated by the partner is irrelevant |
| `not_allowed` | Edits our post, erases our post, acts without being on the moderator list |
| `too_old`, `from_future` | Replay, or a bad clock |
| `category_limit` | 51st subcategory |
| `author_restricted` | Connected member is suspended or silenced here |
| `content_blocked` | Watched word, length or file rule |
| `invalid` | Wrong type, oversized field, unknown author |
| `unsupported` | Unknown kind |

Also covered there, without a refusal reason: text containing our own `upload://` references, group mentions, claimed emails, rendered HTML, a claimed connection for an unconnected member, redirects to private addresses, a name that changes its address between lookup and connection, and our own signed delivery sent back to us.
