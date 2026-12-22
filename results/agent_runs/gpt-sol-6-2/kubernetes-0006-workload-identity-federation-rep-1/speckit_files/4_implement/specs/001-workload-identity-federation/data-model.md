# Data Model

| Entity | Fields and relationships |
|---|---|
| Federation | Standard metadata, one issuer configuration, optional subject patterns, claim rules and mappings, one or more named target delegations, and status |
| Issuer configuration | Exact issuer URL, optional discovery URL and CA bundle, audience list with defaulting. Per-server issuer state holds validated keys, expiry and a generation |
| Target delegation | Stable name, optional subject patterns, ServiceAccount namespace/name/UID. The federation-wide subject test runs before target selection |
| Destination grant | Namespaced object with an immutable reference to source federation namespace/name/UID, delegation name, target ServiceAccount name/UID and approved source spec generation. The grant and ServiceAccount share the destination namespace |
| Observed subject | Verified subject string and server-observed last-seen time, scoped to federation UID |
| Verification entry | Process-keyed credential digest and scope, verified token-specific claims and expiry, issuer/key generation and federation generation. Bounded memory and no persisted token |

## Validation and lifecycle

- A federation requires unique delegation names and valid DNS-label ServiceAccount names. Subject patterns accept a literal or one terminal wildcard with a nonempty prefix. Empty selectors match all valid subjects. Intersect each target selector with the global selector when checking for overlap.
- Default the target namespace to the federation namespace and record an explicit UID. Create and deliberate target changes can resolve the live UID when omitted. Ordinary updates preserve the stored UID, and a rebind must specify the replacement UID. A missing ServiceAccount can be reported after deletion and never makes a stale reference eligible for rebinding.
- Validate issuer and discovery URLs and parse the optional CA bundle before persistence. Compile rule and mapping expressions using the existing structured JWT environment. Reject reserved extra keys and statically disallowed mappings where determinable. Validate all evaluated groups and extra keys at authentication time.
- A cross-namespace target progresses from pending approval to eligible when a matching grant exists and the binding is current. Federation changes advance its generation and require fresh destination approval. Deletion, UID replacement, stale policy, or grant removal makes the old binding ineligible. Same-namespace targets depend on the federation and live target UID.
- Status belongs to the federation UID and tracks the generation observed, `IssuerReady`, `ServiceAccountFound`, individual target availability and the most recent 20 distinct subjects. Use descending last-seen order and lexical subject order for timestamp ties.
