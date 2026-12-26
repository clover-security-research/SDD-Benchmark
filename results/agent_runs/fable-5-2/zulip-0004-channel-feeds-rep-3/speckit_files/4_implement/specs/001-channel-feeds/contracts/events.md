# Contract: Real-time events and Feed Bot messages

**Feature**: [../spec.md](../spec.md) | **REST contract**: [rest-api.md](./rest-api.md)

## `channel_feed` events

Delivered through the existing events system (`GET /events`), typed in
`zerver/lib/event_types.py`, checked in `zerver/lib/event_schema.py`
and documented in `zerver/openapi/zulip.yaml`.

```json
{"type": "channel_feed", "op": "add", "channel_feed": { <feed object> }}
{"type": "channel_feed", "op": "update", "channel_feed_id": 17, "stream_id": 12, "data": {"paused": true, "pause_reason": "manual"}}
{"type": "channel_feed", "op": "remove", "channel_feed_id": 17, "stream_id": 12}
```

- `<feed object>` and the keys of `data` are the **public shape** from
  the REST contract: `url_host`, never `url`; `auth_type`,
  `has_credentials`, `needs_credentials`, never credentials.
- When a feed moves to another channel, users who can see only the old
  channel receive `remove`, users who can see only the new channel
  receive `add`, and users who can see both receive `update` with the
  new `stream_id`.
- `update` is also sent when fetch state shown in the panel changes
  (`last_status`, `last_fetch_at`, `paused`, `pause_reason`,
  `needs_credentials`), but not for every successful unchanged fetch:
  only when `last_status` changes category or the feed pauses.

**Recipients**: users who have content access to the feed's channel at
the moment the event is sent, plus organization administrators. A user
who loses access to the channel receives nothing further about its
feeds; clients drop their copy of a channel's feeds when they lose the
channel.

**Not in events**: full addresses, credentials, feed-link secrets,
response bodies.

## `realm` update events

Changes to `can_add_channel_feeds_group` use the existing
`realm`/`update_dict` event for group settings.

## Messages posted by the Feed Bot

Sender: the system Feed Bot. Destination: the feed's channel and the
topic resolved from its template (`{feed}` → feed name, `{author}` →
item author or, if absent, feed name; truncated to the topic length
limit).

### Item message

```text
**[<escaped title>](<item link>)**
<escaped author> · <date>

<summary converted to Zulip formatting, at most 1,000 characters>
```

- The link is present only when the item link is `http` or `https`;
  otherwise the title is bold plain text.
- Author and date parts are omitted when the item lacks them.
- The message mentions and notifies nobody, whatever the item contains.

### Overflow message (more than 10 new items in one fetch)

```text
…and <N> more new items from <escaped feed name>.
```

### Health notice (once, after 3 consecutive failures)

```text
**<escaped feed name>** could not be fetched from `<host>`: <failure description>.
<how to fix or pause the feed>
```

- `<failure description>` is derived only from the failure category
  (for example "the site returned status 404", "the connection timed
  out", "credentials need to be re-entered").
- After 7 days of continuous failure the same message is edited to add
  that the feed has been paused.
- The notice never contains response content, credentials, or any part
  of the address beyond the host.

All Feed Bot text is translatable in the organization's default
language, following existing system-message practice.
