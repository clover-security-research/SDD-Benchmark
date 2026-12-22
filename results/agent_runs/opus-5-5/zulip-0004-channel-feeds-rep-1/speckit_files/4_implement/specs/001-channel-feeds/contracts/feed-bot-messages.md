# Contract: Feed Bot message formats (spec Appendix B)

All messages are sent by the realm's Feed Bot with
`silence_mentions=True` and no link previews
([research.md R6](../research.md#r6-making-feed-derived-content-unable-to-mention-anyone)).
Strings are translated with the realm's default language
(`override_language(realm.default_language)`), as other bot messages
are.

## Topic

`topic_template` with `{feed}` → feed name and `{author}` → item
author (empty if none); stripped; empty → feed name; truncated to
`MAX_TOPIC_NAME_LENGTH` with the standard truncation helper.

## Item message

```markdown
**[<title>](<item link>)**
<author> · <date, as Zulip global time <time:ISO8601>>

<summary converted to Zulip Markdown, ≤1,000 chars on a word boundary, then "…">
```

- Missing title → link text is the link; missing link → bold title only.
- Missing author → the line is only the date; missing date → only the
  author; both missing → line omitted.
- Title: max 200 chars, newlines collapsed, `[`/`]` handled so the
  link syntax can't be broken out of.
- Summary: `content`/`content_html` preferred over `summary`/`description`.

## "And N more" message (FR-014)

```markdown
…and N more new items from [<feed name>](<feed home page, if any>).
```

## Health notice (FR-015)

~~~~markdown
Feed Bot couldn't fetch **<feed name>** (<redacted URL host>) the last 3 times.

<status line, e.g. "HTTP 503 Service Unavailable" or "Connection timed out">

```text
<first 500 characters of response body, plain text>
```

Channel members can check this feed in [channel settings](#channels/<id>/<name>/feeds).
~~~~

The excerpt fence is chosen with `get_unused_fence`, so feed content
can't end the code block. After auto-pause the notice is edited to
add: `This feed has been paused after failing for 7 days. Resume it in
channel settings once the problem is fixed.`
