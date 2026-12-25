# Contract: Feed Bot Messages and OPML

## Item message

```text
**[Title](https://example.com/item)**
*Author · <time:2026-12-25T09:00:00Z>*

Summary, at most 1,000 characters…
```

- No web link: the title is bold without a link.
- No title: the first 80 characters of the summary, otherwise the feed name.
- No author or date: that part is omitted; the line is omitted if both are missing.
- One message per item, sent by the Feed Bot in the feed's topic.

## Topic

Replace `{feed}` and `{author}`, collapse whitespace, remove control characters, then apply `truncate_topic`. A missing author becomes the feed name. An empty result becomes the feed name, except when the template itself is empty and the channel allows it. If the channel's topic policy has since changed to general chat only, or to forbid it, use the only valid choice rather than failing. Feed text cannot create the "resolved" prefix.

## Other messages

- **And N more**: `{N} more items were found in {feed name} and were not posted.`
- **Failure notice** after 3 failures: feed name, and HTTP status or a description from the error code. For a feed with no credentials, a non-private address and no company-network mark: up to 500 characters of the response in a fenced block. Otherwise: "The response is not shown because this feed uses private settings." The site is given as host only.
- **After 7 days**: the same message is edited to add that the feed was paused and how to resume it.

Feed names are written by users, but are shown in these messages through the same escaping as feed text.

## OPML 2.0

```xml
<opml version="2.0" xmlns:zulip="https://zulip.com/opml">
  <head><title>Channel feeds</title></head>
  <body>
    <outline type="rss" text="Blog" title="Blog" xmlUrl="https://example.com/feed.xml"
      zulip:channel="engineering" zulip:topic="{feed}" zulip:interval="15"
      zulip:auth="none" zulip:companyNetwork="false" zulip:needs=""/>
    <outline type="rss" text="Jenkins" title="Jenkins" xmlUrl="https://ci.example.com/"
      zulip:channel="builds" zulip:topic="CI" zulip:interval="5"
      zulip:auth="header" zulip:companyNetwork="true" zulip:needs="address credentials"/>
  </body>
</opml>
```

- `zulip:needs` lists `address`, `credentials` or both. A private address is reduced to scheme and host.
- Import accepts nested outlines from other readers and uses any outline with an `xmlUrl`. Missing Zulip attributes get the defaults for a new feed.
- An entry with `zulip:needs`, or an authentication type other than none, is created paused as needing secrets. `companyNetwork` and any user information in an address are ignored and reported.
- A channel name that matches one the importer cannot use is reported exactly like an unmatched name.
