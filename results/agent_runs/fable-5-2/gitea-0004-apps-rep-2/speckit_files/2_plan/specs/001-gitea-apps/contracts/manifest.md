# Contract: App manifest flow

## Steps

```text
1. developer site ──▶ GET  {gitea}/user/settings/apps/new?manifest=<base64url JSON>&state=<opaque>
                      GET  {gitea}/org/{org}/settings/apps/new?manifest=…&state=…
   (or a form POST of fields `manifest` (JSON text) and `state` to the same path; answered with a
    redirect to the GET form)
2. Gitea shows the confirmation page to the signed-in user. Nothing is created.
3. user clicks "Create app" ──▶ same-origin POST; Gitea creates the app and its first key
4. Gitea ──▶ 303 to  <redirect_url>?code=<code>&state=<state>
5. developer site ──▶ POST {gitea}/api/v1/app-manifests/<code>/conversions   (see rest-api.md)
```

- Step 1 by POST is accepted from any origin, ignores the session, and refuses manifests larger than 4 KiB. Step 1 by GET requires sign-in; an anonymous visitor is sent to sign-in and returns to the same address.
- For an organization the signed-in user must be an owner of it; otherwise the page is not found (US8 scenario 7).
- When user app registration is disabled, the user path answers as the registration page does (not available); the organization path still works for owners.
- Step 3 is protected against cross-site submission like every other form on the instance and re-validates everything it receives.
- The code is single use and valid for 10 minutes. If it is never exchanged the app exists without a usable key and the owner generates one in app settings.

## Manifest

```json
{
  "name": "ReleaseDesk",
  "url": "https://releasedesk.example",
  "description": "Cuts releases",
  "logo_url": "https://releasedesk.example/logo.png",
  "hook_attributes": { "url": "https://releasedesk.example/hook", "active": true },
  "redirect_url": "https://releasedesk.example/gitea/created",
  "callback_urls": ["https://releasedesk.example/callback"],
  "public": true,
  "default_permissions": { "releases": "write", "contents": "read" },
  "default_events": ["push", "release"]
}
```

| Field | Required | Rule |
|---|---|---|
| `name` | yes | 1 to 64 characters; the derived slug must be free and not reserved |
| `url` | yes | `http` or `https` |
| `description` | no | plain text |
| `logo_url` | no | `http` or `https`; fetched as described below |
| `hook_attributes.url` | if `active` or any event is given | `http` or `https` |
| `hook_attributes.active` | no | default `true` when a URL is given |
| `redirect_url` | yes | `http` or `https`; receives the code |
| `callback_urls` | yes | at least one, each `http` or `https` |
| `public` | no | default `false` |
| `default_permissions` | no | categories and levels of [permissions.md](permissions.md); `metadata: read` is added |
| `default_events` | no | subscribable events; each needs read in its category |

Unknown fields are ignored. A manifest that is not valid base64url or JSON gives an error page and no confirmation form.

## Confirmation page

Shows, for the user to check:

- the owning account;
- name and resulting bot name, homepage, description, logo, visibility;
- permissions and events in the same wording as the install screen;
- webhook address and whether it is on, callback addresses;
- **the host of `redirect_url`**, as "The app's credentials will be sent to <host>".

Problems are listed next to the affected field together with the value Gitea received, rendered as text. While any problem remains, **Create app** is disabled and the POST is refused.

## Logo fetch

| Rule | Value |
|---|---|
| Destinations | every request, including each redirect, must be allowed by the instance's outgoing-request rules (`[security] EGRESS_MODE`, `ALLOWED_HOST_LIST`), judged on the address connected to |
| Redirects | at most 5, `http`/`https` only |
| Time | 10 seconds overall |
| Size | `[apps] MAX_LOGO_SIZE` (default 1 MiB) |
| Formats | PNG, JPEG, GIF, WebP |
| Result | decoded, cropped square, scaled to 256×256, re-encoded as PNG, stored by Gitea on creation |

What the page shows when the fetch fails:

| Case | Shown |
|---|---|
| destination not allowed (first request or a redirect) | "This address is not allowed." Nothing else |
| no response (DNS, connection, timeout) | the reason in general terms ("could not connect", "timed out") |
| response with a status other than 200 | the reason, the HTTP status, the `Content-Type` |
| too large | the reason and the limit |
| not a supported image | the reason, the HTTP status, the `Content-Type` |

No part of a response body is ever shown or logged at a level visible to users. A failed logo is a problem on the `logo_url` field like any other.

The same fetch and the same messages apply to a logo address entered in app settings.
