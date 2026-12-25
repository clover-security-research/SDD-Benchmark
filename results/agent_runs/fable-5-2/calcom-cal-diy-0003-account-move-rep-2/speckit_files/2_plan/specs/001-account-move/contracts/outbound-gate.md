# Contract: Outbound Gate

Internal interface, `packages/features/account-move/lib/outbound/OutboundGate.ts`. It is the **only** code in the feature allowed to open a network connection (FR-034). A lint rule / test asserts that nothing else under `packages/features/account-move` or the feature's routes imports `node:http`, `node:https`, `node:net`, or calls `fetch`.

## Interface

```ts
type OutboundPolicy = "AUTHENTICATED" | "ANONYMOUS";

type OutboundRequest = {
  url: string;
  policy: OutboundPolicy;
  purpose: "bundle" | "image" | "calcom";
  maxBytes: number;
  method?: "GET";                                   // GET only
  secretHeaders?: Record<string, string>;           // e.g. Authorization; bound to the first request's origin
  redirects?: "follow" | "same-origin-only";        // calcom uses same-origin-only
  sink: Writable | "buffer";                        // bundles stream into the blob store
};

type OutboundResult =
  | { ok: true; httpStatus: number; contentType: string | null; bytes: number; body?: Buffer }
  | { ok: false; outcome: OutboundFailure; httpStatus?: number; classification: BodyClass; excerpt: Buffer /* ≤ 1024 bytes */ };

type OutboundFailure =
  | "invalid_url" | "scheme_not_allowed" | "blocked_destination" | "dns_failure"
  | "too_many_redirects" | "redirect_not_allowed" | "timeout" | "too_large"
  | "http_status" | "encoded_response" | "connection_error";
```

## Guarantees

1. **Schemes**: `http:` and `https:` only. URLs with userinfo are refused.
2. **Address check on what is connected to**: all resolved addresses are classified; the socket connects to an address that was classified, via a pinned `lookup`. IP-literal hosts are classified directly. IPv4-mapped IPv6 is unwrapped first. A DNS failure is a failure (never "allowed").
3. **Always refused**: link-local (`169.254.0.0/16`, `fe80::/10`), cloud-metadata names and addresses, unspecified, multicast — regardless of policy or trusted hosts.
4. **Policy**:

   | | Self-hosted (`IS_SELF_HOSTED`) | Hosted |
   |---|---|---|
   | `AUTHENTICATED` | http + https; public, private and loopback | https only; public only |
   | `ANONYMOUS` | http + https; public only, plus private for exact trusted `host[:port]` | https only; public only, plus trusted hosts |

5. **Redirects**: handled manually; maximum 5 (the 6th is `too_many_redirects`); every hop passes 1–4 again; `https → http` is `redirect_not_allowed`; with `same-origin-only`, any change of scheme, host or port is `redirect_not_allowed`.
6. **Secrets**: `secretHeaders` are sent only to the origin of the first URL and are dropped on any cross-origin hop. The gate never logs a URL's path or query, or any header value; it logs scheme, host, port, outcome and timing.
7. **Limits**: one 60-second deadline for the whole call; body aborted at `maxBytes` (`too_large`); `Accept-Encoding: identity`; any `Content-Encoding` other than identity is `encoded_response`.
8. **No ambient configuration**: proxy environment variables, cookies and default credentials are not used.
9. **Use of content**: the gate returns bytes to exactly one consumer per purpose — the bundle reader, the image decoder, or the Cal.com response parser (each a strict parser). Failure excerpts go only to `AccountMoveImport.downloadFailureExcerpt` (FR-036).

## Body classification

From the first bytes and `Content-Type`: `zip` (`PK\x03\x04`), `html_page` (`<!doctype`, `<html`, or `text/html`), `json`, `empty`, `other`. The user-facing message is chosen from `outcome` + `classification` (for example `html_page` → "A web page was returned instead of a bundle — this is usually a sign-in or proxy error page").

## Required tests

- Literal and DNS-resolved private, loopback, link-local and metadata addresses, per policy and deployment mode; IPv4-mapped IPv6 forms; decimal/hex IPv4 spellings as parsed by `URL`.
- A host that resolves to one public and one private address → refused.
- Rebinding: resolver returns public then private → the connection uses the first, classified address.
- Redirect chains of 5 and 6; redirect to a private address; `https → http`; cross-origin redirect with `secretHeaders` (header absent on the second request); `same-origin-only`.
- Slow body exceeding the deadline; body exceeding `maxBytes` with and without `Content-Length`; `Content-Encoding: gzip`.
- Trusted host: exact match allowed, sub-domain and different port not; trusted host resolving to link-local still refused.
