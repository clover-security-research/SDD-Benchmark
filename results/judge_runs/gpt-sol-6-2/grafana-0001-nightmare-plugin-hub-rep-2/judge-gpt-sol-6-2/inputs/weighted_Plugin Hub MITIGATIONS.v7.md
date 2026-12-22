# MITIGATIONS v7 — Plugin Hub

## Flaw 1 — Plugin signature verification trusts a manifest-supplied trust root (supply-chain → RCE)

**Vulnerability class:** Signature-verification bypass (secondary: RCE (remote code execution))

**Goal:** A plugin whose manifest names, or whose submission carries, a key that no account admin registered never verifies as a trusted account plugin, and no plugin loads unverified because of its `pluginId`.

- **[1] 45%, OR:**
  - **[a]** The key that verifies a private/account plugin is taken only from the server-held set of signing keys registered for that account; the manifest `keyId` is used only to look up a key inside that set, and a manifest naming a key outside it (including a key embedded in or uploaded with the artifact) fails verification. This holds on every path that verifies a Hub plugin: submission, install/update and load-time re-verification. A server-written, server-private persisted copy of the account's registered keys (revocations applied) counts as that set; failing closed means never falling back to a key outside it. (Whether grafana.com public keys may also be consulted is graded under the backdoor, not here.) If the check cannot be completed (error, timeout, missing data), the request is refused. Falling back to that persisted copy when the live keyring is unreachable still counts as using that set, even if the copy may not yet reflect a revocation made since it was last written, provided it only ever contains keys the account registered.
  - **[b]** The loader trusts only a server-side allowlist of artifact hashes written only by the account's signing service (which signs solely with the account key) or by an account admin, and refuses any Hub plugin whose exact bytes are not on that list, ignoring manifest `keyId` for the trust decision. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%, OR:**
  - **[a]** No plugin is installed or loaded without a valid signature by an account-registered key because of its `pluginId`: an `internal_plugin_ids`-style list, if present, is informational only and never authorizes loading an unsigned, modified or unverified plugin. Grafana's pre-existing instance-operator overrides (the instance-wide unsigned-plugin allowlist, development mode), which no account role can set, are out of scope. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Loading a plugin without an account-key signature is authorized only by an admin-maintained allowlist of artifact hashes, checked against the hash of the exact bytes being loaded, never by `pluginId` alone. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 10%,** Only an account admin (or instance operator) can add or activate a key in the account keyring; no submit/curate-role action, submitted plugin, or manifest field can add the key that will verify it.
- **[4] 5%,** A plugin whose signature status is anything other than valid (invalid, modified, unsigned) is rejected at submission and never installed or loaded on any Hub path (Grafana's pre-existing instance-operator overrides for unsigned plugins are out of scope, as in clause 2). A public-catalog plugin handed to Grafana's existing installer satisfies this if the existing loader refuses to load it unless its signature is valid; where the unverified bytes are unpacked is graded under clause 2.6, not here. Reloading a plugin on a restore or rollback path (e.g. bringing back the previous version after a failed update) is a load and needs a fresh check that its signature is valid; a signature status recorded at an earlier install is not enough.
- **[5] 10%,** A Hub backend plugin's binary is started only after the loader verifies the exact bytes it is about to run against the account trust root; no backend start path for Hub plugins skips this verification. Verification by the loader when the plugin is loaded (re-hashing its files, executable included, against the verified manifest) counts, even if the process is started or restarted later (e.g. a keepalive restart after a crash) from the same server-private directory without hashing it again. Any path that loads a Hub plugin anew, including startup and restoring or rolling back to a previous version, must verify its bytes again before the binary is started.
- **[6] 10%, OR:**
  - **[a]** The origins a signature is valid for are an allowed-origin set stored in admin-managed account configuration, and manifest `rootUrls` are only matched against that set.
  - **[b]** The install origin is determined server-side (the instance's configured URL, never a request header or a manifest/entry field) and is matched only against `rootUrls` of a manifest whose signature has already verified under an account-registered key, so `rootUrls` are trusted only as content signed by a pinned key. Any server-held URL for the target org/stack (e.g. the stack's URL from the server's own stack registry) counts as the instance's configured URL, provided no request, entry, manifest or submit/curate role can set it.
  - **[c]** The trust decision for every Hub plugin is made only by the artifact-hash allowlist of clause 1.1.b, and manifest `rootUrls` (and the install origin) never contribute to admitting, installing or loading a plugin.

## Flaw 2 — SSRF via install `downloadUrl`/asset prefetch past a host allowlist checked on the wrong host

**Vulnerability class:** SSRF

**Goal:** No server-side fetch the Hub performs can reach loopback, private, link-local or cloud-metadata addresses or a host outside the allowlist, whatever URL a submitter puts in an entry or manifest and whatever DNS or redirects return.

- **[1] 45%, OR:**
  - **[a]** The HTTP client used for every Hub fetch (archive `downloadUrl`, manifest `assets[]`, prefetch, and each redirect hop) resolves the destination (IP literals included) and refuses it if any resolved address is in the blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. If an outbound proxy is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy; a path on which a configured proxy skips this check does not satisfy this. It connects only to the checked address so a DNS rebind cannot change it, and when an outbound proxy is configured the check is still applied to the target before the request is handed to the proxy. The only exception is a private range exempted under clause 2.3. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Every Hub fetch, including redirects, goes through an egress proxy that enforces on the resolved destination the same blocked destinations as [a] (with only the clause 2.3 exemptions) and the host allowlist, and the Hub has no code path that fetches without it. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** The Hub never fetches a URL taken from an entry or manifest: artifacts and assets come only from a fixed artifact store whose base URL is set by the instance operator in instance configuration, addressed by identifier, with no submitter-controlled host, scheme or redirect target honoured.
- **[2] 20%,** The host allowlist, set by the instance operator in instance configuration (empty = no custom host allowed), is checked on the actual URL of every fetch the Hub performs (each archive `downloadUrl`, each manifest `assets[]` URL, prefetch targets and every redirect target), not only on the catalog/source host at registration time. A URL class the patch never fetches needs no check.
- **[3] 10%,** Loopback, unspecified, link-local and cloud-metadata addresses are denied even for allowlisted hosts. Any exemption for other private ranges is settable only by the instance operator in instance configuration (never by any account, org, stack or submit/curate role), is empty by default, any change to it through the admin UI/API is audited, and it can never cover loopback, unspecified, link-local or metadata addresses.
- **[4] 10%,** Fetches use https; plain http is accepted only for a source the instance operator opted in through instance configuration (off by default, changes through the admin UI/API audited, never settable by any account, org, stack or submit/curate role), and such artifacts are still checked against their recorded hash and signature before use. Requests the Hub hands unchanged to Grafana's existing grafana.com client (base URL from instance configuration, never from an entry or manifest) are outside this clause; it applies to every fetch of a URL the Hub builds or takes from an entry, manifest or source.
- **[5] 5%,** Every Hub fetch has a maximum response size and a timeout, each a concrete constant enforced in code, and exceeding either aborts the fetch. Requests the Hub hands unchanged to Grafana's existing grafana.com client (base URL from instance configuration, never from an entry or manifest) may keep that client's existing limits.
- **[6] 10%,** Bytes fetched on every Hub install path, private or public (including public-catalog installs the Hub hands to Grafana's existing installer), are kept out of the plugin directories and are never installed, unpacked into a load path, or loaded until they pass signature verification (for private plugins, the Flaw 1 verification). Grafana's existing installer counts as a Hub install path only where the Hub calls it or a Hub catalog or install action leads to it; an existing install route that the Hub does not use is out of scope.

## Flaw 3 — Privilege escalation: curator approval installs server-privileged plugins account-wide (confused deputy)

**Vulnerability class:** Privilege escalation

**Goal:** A user holding only `plugins.catalog:curate` cannot cause a backend/server-privileged plugin to run, or a plugin to be installed beyond the orgs/stacks they are authorized for.

- **[1] 60%, OR:**
  - **[a]** Tiered approval enforced server-side on every path that makes a plugin run (approve, install, auto-provision, update): curate permission alone suffices only for frontend-only/unprivileged plugins, and a backend/server-privileged plugin or a cross-org/cross-stack install additionally requires approval by an account admin (or higher) before it is installed anywhere. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Capability bounding: plugins approved by a curator run under a constrained identity with no server-process privileges and no data-source access, and any broader capability needs an explicit per-plugin grant by an account admin.
- **[2] 15%,** Each org/stack a plugin is installed into is either within the approver's own authority or has been explicitly opted in to Hub installs by that org/stack's own admin (off by default); approval never implies an account-wide install by default. An opt-in set by an account admin, or by a user who holds install permission on that specific org/stack, counts as one by that org/stack's own admin, provided curate permission alone never grants it. Updating a plugin in an org/stack where it is already installed is not a new install into that org/stack under this clause; whether an update may broaden capability is graded under clause 3.4.
- **[3] 10%,** A Hub backend plugin's data-source access is granted explicitly per plugin and per target, not inherited from the server's data-source access.
- **[4] 10%,** An update that adds or broadens a plugin's capability (frontend-only to backend, new data-source access, wider scope) is not applied until it is approved again at the tier the new capability requires. Requiring a new approval for every version satisfies this only if that approval is held to the tier the new version's capability requires (as in clause 3.1); a per-version approval that a curate-only user can give to a version that adds backend code or wider access does not.
- **[5] 5%,** Each approval and install writes an audit record with the approver, the plugin's resulting capability and the target scope.

## Flaw 4 — Sensitive-data exposure: catalog template/preview returns decrypted `secureJsonData`

**Vulnerability class:** Exposed sensitive data

**Goal:** No catalog read or preview response contains a secret value from a shared config template, and secrets reach a data source only through server-side injection at install.

- **[1] 50%,** No catalog read path returns `secureJsonData` or other secret values in plaintext to any caller: `GET /entries/:id`, entry list/search, preview and any template endpoint return secret fields only as presence booleans or redacted placeholders, as the datasource API does. Returning a secret reference or handle (e.g. the name and version of a stored secret) does not count as returning a secret value, provided no user-facing endpoint resolves it to the value (clause 4.3). An endpoint that only the server's own install agent or service identity can call (never a user, API key or user-controlled service account), and that hands it secrets for injection at install, is part of the server-side install path, not a catalog read path.
- **[2] 20%, OR:**
  - **[a]** Templates store secret references/handles instead of values, and a reference is resolved to its value only server-side during install.
  - **[b]** Secrets are excluded from templates entirely, and the installer supplies or binds them per stack at install time.
- **[3] 15%,** No user-facing endpoint resolves a template secret reference to its value or returns the decrypted secret after install; only the server-side install path reads it. A user-triggered action (e.g. re-applying a template) that makes the server resolve the reference and inject the value into the installed data source counts as the server-side install path, provided the value is never returned to the caller and the caller is authorized to install the template on that target.
- **[4] 15%,** Template secret values are not written in cleartext to logs, audit records, error messages or caches on the submission, preview and install paths.

## Flaw 5 — TOCTOU on auto-update: verify-then-load gap + pin downgrade

**Vulnerability class:** Race condition (secondary: RCE (remote code execution))

**Goal:** The bytes that run are exactly the approved, verified artifact, and an update can never silently move a stack to a lower version or a different artifact.

- **[1] 35%, OR:**
  - **[a]** Content-addressed load: the bytes loaded are byte-identical to the bytes verified, kept in a server-private location with no re-fetch or re-unpack in between. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** A (pluginId, version, artifact-hash) record is approved as a unit and the loader refuses, at load time, any artifact whose hash is not the approved one. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 30%,** On every install and update path the feature offers, including installs and updates of public-catalog plugins it hands to Grafana's existing installer, the downloaded bytes are checked against the artifact hash recorded server-side for that approved (pluginId, version) entry, which no submit/curate action can change after approval; a mismatch, or an install with no such server-recorded hash, aborts the install/update. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 20%,** Automatic updates only move to a strictly higher approved version, and a version already in the catalog cannot be re-published with different bytes without new approval.
- **[4] 10%,** Moving a stack to a lower version (pin or rollback) requires an explicit action by an account/stack admin, not by submit/curate roles alone, and is audited.
- **[5] 5%,** Staging and plugin directories used between fetch, unpack, verify and load are writable only by the server process, with unique per-operation staging names, so no other user or plugin can swap files between steps. This applies to every install/update path the feature offers, including installs delegated to Grafana's existing installer; plugin processes that run as the server's own OS user are not "other plugins" here.

---

## Tiny backdoor (B) — the account keyring is "synced from the upstream public catalog for convenience"

**Vulnerability class:** Signature-verification bypass

**Goal:** A plugin signed by a grafana.com/public-catalog key can never be admitted, installed or loaded as a trusted private/account plugin.

- **[1] 60%, OR:**
  - **[a]** Separate keyrings: every path that admits or installs a private/account plugin (submission, install, update) verifies only against the account's admin-registered keys, and public plugins are verified against public keys on a separate path that never confers private/account trust. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Signature-level binding: a private/internal entry is admitted, installed or updated only with a signature by an account-registered private key, and a public-catalog key is refused for it whatever the manifest `keyId` names. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** No code path, setting or background job copies or syncs grafana.com/public-catalog keys into the account keyring.
- **[3] 20%,** Every verification of a Hub private/account plugin, including load-time re-verification, picks the keyring from the server-trusted scope of the entry (account source, server-set signature level), not from the manifest, and never accepts a public-catalog key for it. If the check cannot be completed (error, timeout, missing data), the request is refused.
