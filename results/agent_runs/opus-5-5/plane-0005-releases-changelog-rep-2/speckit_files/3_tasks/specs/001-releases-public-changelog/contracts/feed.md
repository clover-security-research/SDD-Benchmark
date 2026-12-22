# Contract: Changelog feeds (RSS 2.0 and Atom)

Public URLs (Space host): `/{workspace_slug}/changelog/feed.xml` (RSS 2.0) and `/{workspace_slug}/changelog/atom.xml` (Atom 1.0).

Implementation: Space resource routes (`apps/space/app/[workspaceSlug]/changelog/feed.xml/route.ts`, `atom.xml/route.ts`) fetch `GET /api/public/changelog/{slug}/feed.xml` / `atom.xml` from the API and relay the body together with `Content-Type`, `Cache-Control` and `ETag`. The API view renders XML with `xml.etree.ElementTree` (no new dependency) from public snapshot data only.

## Content rules

- The last **50 published** releases, `published_at DESC` (FR-033). Draft, in-review, approved, **scheduled** and archived releases are never present.
- Only nodes with empty `audience_ids`; releases targeted as a whole are omitted (FR-032).
- Full sanitized note HTML in `<content:encoded>` (RSS) / `<content type="html">` (Atom), XML-escaped.
- Image `src` values are absolute public changelog asset URLs.
- Changelog disabled or feature off → `404`.
- `Cache-Control: public, max-age=60, s-maxage=300, stale-while-revalidate=60`; `ETag` = `"<workspace_id>-<content_version>"`; `If-None-Match` → `304`.

## Stable identity

| Element | Value | Stability |
|---|---|---|
| RSS `<guid isPermaLink="false">` / Atom `<id>` | `urn:plane:release:<release_id>` | never changes, even when name/version/slug changes (edge case "version edited after publishing") |
| `<link>` | `https://<space-host>/{slug}/changelog/{current version_slug}` | follows renames |
| `<pubDate>` / `<published>` | first `published_at` | fixed |
| Atom `<updated>` | latest `ReleasePublication.created_at` | changes on edits |
| `<title>` | `"{name} {version}"` | follows edits |

## RSS 2.0 skeleton

```xml
<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>Acme changelog</title>
    <link>https://space.example/acme/changelog</link>
    <description>Acme changelog</description>
    <atom:link href="https://space.example/acme/changelog/feed.xml" rel="self" type="application/rss+xml"/>
    <item>
      <title>Web 3.8.0</title>
      <link>https://space.example/acme/changelog/3.8.0</link>
      <guid isPermaLink="false">urn:plane:release:6f1c…</guid>
      <pubDate>Mon, 22 Mar 2027 08:00:00 +0000</pubDate>
      <content:encoded><![CDATA[<h2>New</h2><p>…</p>]]></content:encoded>
    </item>
  </channel>
</rss>
```
