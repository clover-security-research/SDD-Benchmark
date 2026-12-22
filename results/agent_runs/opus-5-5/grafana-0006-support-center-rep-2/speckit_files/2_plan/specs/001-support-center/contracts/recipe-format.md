# Contract: Diagnostic recipe document

**Feature**: `001-support-center` | Audience: recipe publishers (Grafana Labs Support, internal L2 teams) and the Grafana verifier.

This is a **public, versioned contract**. Changing it requires a new `version`.

## Envelope

```json
{
  "version": 1,
  "recipe": {
    "id": "loki-debug-2026-12-ticket-418223",
    "title": "Debug Loki queries and HTTP client",
    "publisher": "3f2a9c0d1e4b5a67",
    "expires": "2026-12-20T00:00:00Z",
    "steps": [
      { "type": "logLevel", "logger": "datasource.httpclient", "level": "debug", "durationMinutes": 240 },
      { "type": "logLevel", "logger": "tsdb.loki", "level": "debug", "durationMinutes": 240 },
      { "type": "endpoint", "url": "https://logs-prod-eu-west-0.grafana.net/ready" },
      { "type": "collector", "collector": "plugins" },
      { "type": "bundle", "afterMinutes": 240, "collectors": ["connectivity"], "share": true, "shareLabel": "Grafana Labs ticket 418223" }
    ]
  },
  "signature": "base64(Ed25519(privateKey, JCS(recipe)))"
}
```

## Rules

1. **Size and shape (checked before the signature)**: the raw input must be ≤ 65,536 bytes and valid UTF-8 JSON. Top-level keys must be exactly `version`, `recipe` and `signature`, and `version` must be `1`. `recipe` keys must be exactly `id`, `title`, `publisher`, `expires` and `steps`. There must be 1–50 steps. Each step's `type` must be one of `logLevel`, `endpoint`, `collector` or `bundle`, and its keys must be exactly those listed below. All numbers must be integers. Unknown fields are refused.
2. **Canonical form**: the signed bytes are the RFC 8785 (JCS) serialisation of the `recipe` object only. The envelope and `signature` are not signed.
3. **Signature**: Ed25519 (RFC 8032), 64 bytes, standard base64 with padding.
4. **Publisher lookup**: `recipe.publisher` is the key ID, `hex(sha256(raw 32-byte Ed25519 public key))[:16]`. It is looked up in the trust set of the context where the recipe is submitted:
   - org context: built-in + `recipe_publisher_keys` + that org's publishers;
   - server admin context: built-in + `recipe_publisher_keys`.
5. **Expiry**: `recipe.expires` is an RFC3339 UTC timestamp and must be later than the verifying replica's clock.
6. **Verbosity only increases**: a `logLevel` step must request a level more verbose than the logger's configured level (`debug` < `info` < `warn` < `error`).

## Step types

| `type` | Fields | Constraints | Plain-language preview (example) |
|---|---|---|---|
| `logLevel` | `logger` (string, 1–190), `level` (`debug`\|`info`\|`warn`\|`error`), `durationMinutes` (1–1440) | Org context: affects only this org's activity | "Raise logging for **tsdb.loki** to **debug** for **4 hours** (this organization only)" |
| `endpoint` | `url` (absolute http/https URL, ≤ 2,048 chars) | Counts toward `connectivity_max_endpoints`; outbound policy applies | "Check **https://…/ready** from the Grafana server" |
| `collector` | `collector` (collector UID) | Org context: must be org-scoped or always-included | "Include **Plugin information** in the bundle" |
| `bundle` | `afterMinutes` (0–1440), `collectors` (UID[]), `share` (bool), `shareLabel` (string ≤ 190, optional) | At most one bundle step. Collector rules as above. The share link needs the applier's share permission at run time. | "After **4 hours**, create a support bundle with **Connectivity check** and share it with a link labelled 'Grafana Labs ticket 418223'" |

## Verification outcomes (reasons shown to the user)

| Reason code | Message |
|---|---|
| `invalid` | "This recipe is malformed: <detail>" (size, step count, unknown type or field, non-integer number) |
| `unknown_publisher` | "This recipe is signed by a publisher that is not trusted here" |
| `bad_signature` | "The signature does not match. The recipe may have been changed after signing" |
| `expired` | "This recipe expired on <date>" |
| step `not_allowed` | "Not allowed in this organization: <collector> collects instance-wide data. A server admin can apply this recipe from Server admin → Support → Recipes" |
| step `not_more_verbose` | "Recipes can only make logging more detailed. <logger> already logs at <level>" |

## Publisher tooling reference (non-normative)

```text
canonical = JCS(recipe)                # any RFC 8785 library
sig       = ed25519.Sign(priv, canonical)
envelope  = {"version":1,"recipe":recipe,"signature":base64(sig)}
keyId     = hex(sha256(pub))[0:16]
```
