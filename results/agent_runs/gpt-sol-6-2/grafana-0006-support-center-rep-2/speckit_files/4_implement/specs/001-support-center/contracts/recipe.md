# Signed diagnostic recipe contract

The version-one JSON envelope has `payload` and `signature` members. Sign the UTF-8 RFC 8785 canonical encoding of the payload using Ed25519. Both the signature and raw publisher key use unpadded base64url. The signature decodes to 64 bytes and the key to 32 bytes. Validate the entire envelope with strict types, reject duplicate or unknown properties and reject input that cannot be canonicalized. The payload includes:

| Field | Validation |
| --- | --- |
| version | Integer 1 |
| publisherId | First 16 lowercase hex characters of SHA-256 of the raw public key |
| scope | org or instance |
| orgId | Positive current org ID for org scope, zero for instance |
| expiresAt | RFC 3339 UTC timestamp strictly after validation time |
| steps | Nonempty array of supported instructions |

Supported steps use a `type` discriminator.

| Type | Arguments and effect |
| --- | --- |
| logging | Existing logger name, supported level and integer durationMinutes from 1 to 1440. Reject duplicate or overlapping effective overrides. Org context can affect explicitly eligible logger paths only |
| endpoints | Approved HTTP(S) URLs within the configured endpoint limit. Selects connectivity automatically and requires a bundle step |
| collectors | Allowed collector IDs to add to defaults. Requires a bundle step |
| bundle | At most one, with a nonnegative integer delaySeconds and boolean share. The due time must be before recipe expiry. Share requests require current permission and enabled sharing at apply time, then full eligibility again at pickup |

Publisher lookup uses the requested scope and live trust data. Verification produces a plain-language preview with the publisher name and resolved steps. Apply takes the same envelope and repeats signature, trust, deadline, scope, permission and step validation before creating any state. Stop ends overrides while scheduled bundle collection continues. Publication errors and share eligibility errors appear on the run card.
