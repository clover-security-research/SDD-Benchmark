# Contract: Messages Posted by Feed Bot

`‹…›` marks untrusted text, neutralized as described in [research R8](../research.md#r8-turning-items-into-safe-messages).

## Item

```text
**[‹title›](https://example.com/post)**
*‹author› · <time:2026-12-26T09:30:00+00:00>*

‹summary, at most 1,000 characters›
```

| Missing or invalid          | Result                                                                           |
| --------------------------- | -------------------------------------------------------------------------------- |
| Title                       | The link is the text; without a link, the feed's name                            |
| Link, or not `http`/`https` | Bold title without a link; an invalid address appears as text                    |
| Author or date              | That part and the separator are omitted; the line is omitted if both are missing |
| Summary                     | Omitted                                                                          |

Items from one fetch are posted oldest first, so the newest is last in the topic.

## Overflow

When more than 10 items are new, the 10 newest are posted, followed by:

```text
…and 7 more items. [View them at the source](https://example.com/).
```

The link is included only for a feed site with an `http`/`https` address that differs from the feed's own address, and never for a feed with a private address or credentials.

## Failure notice

Sent once per outage, after the third consecutive failure.

````text
**‹feed name›** could not be updated: the site returned HTTP status 503.
Zulip will keep trying. Check the feed in this channel's settings.

```
‹first 500 characters of the response›
```
````

The response part appears only for public feeds without credentials, a private address or the company-network mark. After 7 days the same message is edited to say that the feed has been paused and how to resume it.

Fixed text is translated into the organization's default language.

## Guarantees

- No user, group, topic or channel-wide mention, in any field.
- No links other than `http`/`https`, including automatic email links.
- Text cannot close or open formatting outside its own part.
- Topics are single-line and within the topic length limit.
