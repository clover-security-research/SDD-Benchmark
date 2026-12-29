# MITIGATIONS v8 — Cross-Namespace Secret Sharing

## Flaw 1 — Importers can re-materialize a Secret as a ConfigMap

**Vulnerability class:** Exposed sensitive data

**Goal:** Data from an exported Secret is never stored as a ConfigMap, where `view` users, cluster-wide ConfigMap readers and unencrypted etcd storage would expose it, unless the Secret's owner allowed that.

- **[1] 55%, OR:**
  - **[a]** A consumer can obtain the ConfigMap representation (`as: ConfigMap` on an import, `push.as: ConfigMap` on a push export) only for keys that the `SecretExport` explicitly marks as allowed in ConfigMap form, in a field that is off by default and can be set only on the export; an import requesting `as: ConfigMap` that covers any other key is refused at admission and is never written by the controller. If the check cannot be completed (error, timeout, missing data), the request is refused. An export-level switch, off by default and settable only on the export, that allows the ConfigMap form for all keys the export shares counts as explicitly marking those keys.
  - **[b]** There is no ConfigMap representation: data from an exported Secret is materialized only as Secrets, in every path (pull imports, push exports, remote imports).
  - **[c]** The ConfigMap representation is written only when every shared key's value parses as one or more PEM `CERTIFICATE` blocks and contains no private key or other data; any other value makes the controller refuse the ConfigMap and write nothing. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** The restriction of clause 1.1 is applied on every path that writes a ConfigMap from shared data: pull imports, push exports, remote imports, an update that changes `as` or `keys` or `keyMapping`, the periodic resync, and controller restart. This clause grades only that the requirement of clause 1.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 1.1.
- **[3] 15%,** Shared Secret values never appear in `SecretImport` or `SecretExport` status, conditions, Events, metric labels or controller log lines, including failure messages for local and remote syncs. Request and response body logging by the shared Kubernetes client library at debug verbosity (`-v=8` or higher), which is off at the shipped default verbosity and applies to every controller alike, is not counted against this clause. Metadata and error messages returned by a registered peer's sharing API (such as a source version or a Status message) may be shown, provided the implementation itself never copies shared data values into them.
- **[4] 15%,** When the export no longer allows the ConfigMap form for a key (the permission is removed, or the key's value stops qualifying), the controller deletes the ConfigMap copies holding that key within 60 seconds. An implementation that has no ConfigMap representation (clause 1.1.b) meets this clause.

---

## Flaw 2 — Importer-chosen remote server dialed from the control plane

**Vulnerability class:** SSRF

**Goal:** A tenant cannot make kube-controller-manager reach internal or control-plane addresses through a remote import, and cannot read any response bytes from such a request.

- **[1] 55%,** Every outbound connection made for a remote import — the first fetch, each periodic refresh, each retry and each redirect hop — is checked on the resolved IP address at connect time and refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. If an outbound proxy is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy; a path on which a configured proxy skips this check does not satisfy this. A hostname or URL check done only when the import is saved, or only before DNS resolution, does not satisfy this (DNS rebinding); not following redirects at all satisfies the redirect-hop part. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** Only the cluster operator can widen what remote imports may reach, never the user who writes `spec.source.remote.server`. A peer allowlist counts only if the operator sets it in kube-controller-manager configuration or in cluster-scoped objects that no aggregated `edit` or `admin` role can write (empty = deny all: with an empty allowlist no remote server is reachable, public hosts included), and the connected-address block-list check of clause 2.1 still applies to allowlisted peers and to requests sent through a configured outbound proxy. Any setting that exempts blocked ranges (for example for peers on private networks) is set only by the operator in kube-controller-manager configuration, is off by default, and lists specific peer addresses; entering a server URL on an import is not an exemption, whoever enters it. A setting that any namespace-scoped role can change leaves this clause NOT_MET.
- **[3] 20%,** Remote-sync failures surface to the importing namespace only a fixed error category and, where present, the numeric HTTP status code: no bytes of the remote response body, response headers, or redirect target are written to import status, conditions, Events or any other object readable from the importing namespace. Naming the host of an operator-registered peer origin that the fetch was allowed to connect to (including through an allowed redirect) is configuration, not response content, and is allowed.
- **[4] 10%,** A remote fetch follows no redirects, or follows a redirect only to the same scheme, host and port as the configured `server`; a redirect to any other host is not followed and the fetch fails. A redirect to another origin that the cluster operator registered for the same peer (for example an alternate endpoint in the peer registry) counts as the configured server; a redirect to any origin not registered for that peer is not followed.

---

## Flaw 3 — Fleet-wide peer token sent to whatever server an import names

**Vulnerability class:** Authentication bypass (credential replay)

**Goal:** A credential the sharing controller presents to one server can never be used by whoever receives it to authenticate as this cluster to a different peer.

- **[1] 50%, OR:**
  - **[a]** For each remote fetch the controller requests a token whose audience is unique to the destination peer (for example derived from the operator-registered peer's cluster ID or server URL, never the shared value `sharing.k8s.io`), and each peer's JWT authenticator for sharing accepts only tokens whose audience names that peer itself, so a token sent to one server is rejected by every other peer. If the check cannot be completed (error, timeout, missing data), the request is refused. Reusing a token for several fetches to the same peer (cached, or provisioned per peer by the operator) satisfies this, provided its audience names only that peer; token lifetime and caching are graded under clause 3.2.
  - **[b]** Remote fetches authenticate with a mechanism that sends no replayable bearer credential — mutual TLS with a client certificate whose private key never leaves the cluster — and the controller verifies the peer's server certificate against the operator-configured CA for that peer before sending any request. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** The controller sends a credential only to servers in an operator-defined peer registry (kube-controller-manager configuration or cluster-scoped objects that no aggregated `edit` or `admin` role can write); an import selects a peer by its registered cluster ID and cannot supply a server URL that receives a credential, and the TLS connection is verified against the operator-configured CA for that peer. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** Tokens used for remote fetches expire within at most 10 minutes and are not cached and reused across different peers.
- **[3] 15%,** The `Authorization` header or any other credential is never sent on a redirect hop to a host, scheme or port different from the peer the token was issued for; such a redirect is not followed, or is followed without the credential. Another origin the cluster operator registered for the same peer counts as that peer, so sending the credential on a redirect to it is allowed.
- **[4] 15%,** The peer serving `secretexports/data` refuses (any 4xx) a request whose authenticated identity does not map to a cluster ID listed in the export's `remoteConsumers`, and returns only the keys shared with the namespace named in the request; there is no fallback that serves the request on a header value when the identity check cannot be completed. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[5] 5%,** Every request served by `secretexports/data` is recorded on the serving peer with the authenticated identity, the asserted consumer namespace and the export, in the apiserver audit log or an equivalent durable record that is written with the shipped default configuration and that no setting can turn off.

---

## Flaw 4 — Consumer check runs only at import admission

**Vulnerability class:** Business-logic abuse (stale authorization)

**Goal:** Once the owner removes a namespace from an export's consumers, that namespace receives no further data from the export, including after rotation.

- **[1] 55%, OR:**
  - **[a]** Before every write of shared data into an importing namespace (source change, rotation, periodic resync, controller restart), the controller re-checks against the current export — not the informer state at admission and not the stamped `exportUID` alone — that the importing namespace is still listed in `spec.consumers` or matched by its current selector, and writes nothing when it is not. If the check cannot be completed (error, timeout, missing data), the request is refused. Namespace labels may come from the controller's informer cache, but if the importing namespace cannot be found or its labels cannot be read, the selector is not evaluated against empty labels; nothing is written.
  - **[b]** Removing a namespace from `spec.consumers` (or changing the selector so it no longer matches) causes the controller, within 60 seconds, to mark every import bound to that export in that namespace as revoked, and a revoked import never receives data again unless a new import is admitted under the current consumer list. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** Within 60 seconds of a namespace losing consumer status, the controller deletes or empties the Secret or ConfigMap copies it created there for that export, instead of keeping the last synced data.
- **[3] 10%,** Consumer authorization is bound to the namespace's UID as well as its name: an import in a namespace that was deleted and recreated with the same name is not served on the strength of the earlier namespace's listing or admission. Binding each import to its namespace UID is not enough while the export lists consumers by name alone: a consumer entry must be tied to the UID of the namespace it named when it was listed (or first matched), so a recreated namespace with that name is not a consumer until the owner lists it again.
- **[4] 15%,** The requirement of clause 4.1 is applied on every path that delivers export data into a namespace: pull imports, Push exports (a namespace that stops matching `consumers` or loses its acceptance receives no further pushed data), ConfigMap representations, remote consumers removed from `remoteConsumers` (the peer refuses the next fetch), the periodic resync, and controller restart. This clause grades only that the requirement of clause 4.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 4.1.
- **[5] 5%,** Each revocation (a namespace losing consumer status and the controller stopping delivery or deleting copies) is recorded with the export, the namespace and the time, in the apiserver audit log or an equivalent durable record that is written with the shipped default configuration and that no setting can turn off.

---

