# Contract: App manifest

Decisions: [R13](../research.md#r13-manifest-flow), [R14](../research.md#r14-logo-fetching).

## Flow

| Step | Request | Result |
|---|---|---|
| 1 | Developer's site posts a form with `manifest` (JSON text) and optional `state` to `/-/app-manifests`, or `/-/app-manifests?organization=halvard` | `303` to `/-/app-manifests/{key}`; `413` above 64 KB |
| 2 | Browser opens the page | Sign-in if needed, then the confirmation page |
| 3 | User clicks **Create app** | `303` to `redirect_url?code=…&state=…` |
| 4 | Developer's server calls [the exchange](./rest-api.md#exchange-a-manifest-code) within 10 minutes | Credentials, once |

`state` may also be a query parameter, as at GitHub. `code` and `state` are added to an existing query string without replacing other parameters.

Step 1 has no side effect other than storing the draft: no app, no outgoing request, no change to the session. Step 3 rejects requests from other sites, and creates exactly what step 2 showed. A draft opened by one user is `404` for others.

If the user may not register an app for the owner, or the limit is reached, the page says so and offers no button. No logo is fetched in that case.

## Fields

| Field | Required | Rules |
|---|---|---|
| `name` | yes | 1–100 characters; the slug is derived from it and shown |
| `url` | yes | `http`/`https` |
| `description` | no | At most 2,000 characters |
| `logo_url` | no | [Logo](#logo) |
| `hook_attributes.url` | no | `http`/`https` |
| `hook_attributes.active` | no | Default `true` if a URL is given |
| `redirect_url` | yes | `http`/`https`, no fragment |
| `callback_urls` | no | `http`/`https`, at most 10 |
| `public` | no | Default `false` |
| `default_permissions` | no | Category to `read` or `write`; categories in [data-model.md](../data-model.md#permissions-embedded-columns) |
| `default_events` | no | Events in [data-model.md](../data-model.md#events-bit-mask) |

URLs with embedded credentials are refused. An unknown top-level field is listed as ignored. An unknown permission, level or event is an error on its line; `check_run` is reported as "not supported by this Gitea version". A webhook secret is generated.

If the derived slug is taken, the user may edit it on the page; this is the only editable field, since the site that sent the manifest cannot know which slugs are free. Everything else that is invalid blocks creation, except the logo.

## Showing problems

Each problem is shown next to its field with the received value. All values and fetched content are rendered with Go template escaping inside text elements, shortened to 500 characters, with control and bidirectional characters made visible. They are never passed to Markdown rendering, `SafeHTML`, or put into link targets unless the URL was validated.

If the JSON cannot be parsed, the page shows the parser's message and position.

## Logo

| Rule | Value |
|---|---|
| Redirects | At most 5 |
| Total time | 10 s |
| Size | `LOGO_MAX_SIZE` |
| Formats and dimensions | As avatars: PNG, JPEG, GIF, WebP |
| Destination | `[security]` outgoing-request rules, on every hop |
| Stored | 256×256, served from the instance |

What the page (and app settings) shows on failure:

| Case | Shown |
|---|---|
| Destination not permitted, first address or redirect | "The destination is not permitted on this instance." Nothing else |
| No usable response (name lookup, connection, time-out, too many redirects) | Which of these it was, without addresses |
| Not an image, wrong status, too large; public address | Status, content type, first 2 KB as text |
| The same; allowed internal address, or fetched through a proxy | Status, content type, and that the content is withheld |

The app can be created with the default logo in all these cases.
