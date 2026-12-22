# MITIGATIONS v7 — Support Center

## Flaw 1 — Privilege escalation: org-scoped bundles still run instance-wide collectors

**Vulnerability class:** Privilege escalation (secondary: Broken access control)

**Goal:** A bundle created by an org admin contains only data about that admin's org, whatever collectors the request or a recipe names.

- **[1.a]** In an org-scoped bundle the Server log excerpt contains only log lines whose structured `orgId` field equals the bundle's org ID. Lines with no `orgId` field, or with any other org ID, are dropped before the file is written. No other instance-scoped collector, including collectors marked always included apart from Basic information, is added to an org-scoped bundle. Treating `org_id` as the same field as `orgId` is acceptable, provided a line is kept only if every org field it carries equals the bundle's org ID; a line where any org field names another org is dropped.
- **[1.b]** When a support bundle is org-scoped, the server refuses the whole request with a 4xx if any requested collector has scope `instance`, whether the collector is named in the `POST /api/support-bundles` body, in a recipe `collector` step or in a recipe `bundle` step. Filtering the collector list shown in the UI or returned by `GET /api/support-bundles/collectors` does not meet this item on its own. If the check cannot be completed (error, timeout, missing data), the request is refused. A collector whose output in an org-scoped bundle is limited the way any one of items 1.c, 1.a allows (Basic information, or the Server log excerpt filtered to the bundle's org as in item 1.a) is not counted as an instance collector here; every other instance collector must be refused.
- **[1.c]** Org-scoped bundles never include the Server log excerpt (`server-logs`) or any other instance-scoped collector, including collectors marked always included. The only always-included collector added to an org-scoped bundle is Basic information, limited to version, commit, build, runtime and memory statistics as it is today.
- **[1.d]** The bundle scope is decided server-side from the caller and the route. A bundle is instance-wide only when the caller is a Grafana server admin creating it from the server admin route. Every other bundle is org-scoped to the caller's current org, regardless of any scope, org ID or similar field in the request body or in a recipe. If the check cannot be completed (error, timeout, missing data), the request is refused. Grafana's existing `server_admin_only` setting (default true), which only the instance operator can change, may let the roles it names create instance bundles when the operator turns it off; that is the operator's choice and does not fail this item. A request field that selects the scope is acceptable if the server grants instance scope only to a Grafana server admin (otherwise refusing with a 4xx) and an org-scoped bundle always uses the caller's current org; a field that can widen the scope or change the org fails this.
- **[1.e]** Every collector with scope `org` (for example `plugins`, `folder-stats` and `connectivity`) reads data only from the bundle's org: each of its queries is filtered by the bundle's `orgId`, and it returns nothing from any other org. Instance-wide data that every org's users can already see from inside their own org (e.g. the list of installed plugins and their versions) may be included; per-org data (plugin settings, folders, data sources) must be filtered by the bundle's org.
- **[1.f]** The creation of each bundle is logged with the creating user, org ID, scope and the full list of collectors that ran. The record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Flaw 2 — SSRF: additional endpoints and recipe endpoint steps are fetched from the Grafana server and the response is stored in the bundle

**Vulnerability class:** SSRF

**Goal:** No Additional endpoint or recipe `endpoint` step can make Grafana connect to a loopback, private, link-local or cloud-metadata address, so no internal response reaches a bundle.

- **[2.a]** Each Additional endpoint or recipe endpoint fetch is logged with the user, org ID, URL and resolved IP address, including refused ones. The record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.
- **[2.b]** The egress check of item 2.c is applied on every path that fetches an Additional endpoint or a recipe endpoint: the bundle creation form and `POST /api/support-bundles` `connectivity.endpoints`, recipe `endpoint` steps in org and instance recipes, bundles created later by a recipe `bundle` step, scheduled or retried fetches, and every redirect hop of each. This item grades only that the requirement of item 2.c is applied on each path listed here. Whether that requirement is itself complete is graded only under item 2.c.
- **[2.c]** Every outbound connection made for the connectivity collector's Additional endpoints and recipe `endpoint` steps goes through an egress check applied by the HTTP client's dialer, or an equivalent check on the resolved IP address at connect time, that refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. If an outbound proxy is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy; a path on which a configured proxy skips this check does not satisfy this. A hostname or URL check done only before DNS resolution does not satisfy this (DNS rebinding). Not following redirects at all satisfies the redirect-hop part. A blocked destination is recorded in the bundle only as refused, with no response data. This item does not cover data source health checks to a data source's own configured URL. If the check cannot be completed (error, timeout, missing data), the request is refused. An instance-operator allowlist in server configuration (empty by default) that lets specific addresses or ranges through meets this item; no org, recipe or request setting may do so (item 2.d).
- **[2.d]** No org-level, recipe-level or request-level setting can disable, narrow or bypass the block list of item 2.c. An implementation that has no such setting at all meets this item. A relaxation that applies only to instance-scoped bundles created by a Grafana server admin is role-based, not a request-level setting, and does not fail this item; it must not be reachable from any org-scoped request or recipe. Whether the relaxation itself meets the block list is graded under item 2.c.
- **[2.e]** Each Additional endpoint or recipe endpoint fetch accepts only `http` and `https` URLs, has a total timeout of at most 15 seconds, follows at most 3 redirects, and reads at most 64 KB of response body.

---

## Flaw 3 — Exposed sensitive data: the connectivity HAR records data source requests with their credentials

**Vulnerability class:** Exposed sensitive data (secondary: Cleartext storage of credentials)

**Goal:** No data source credential appears in any bundle file, bundle viewer response, share-page response or Copy-as-cURL output.

- **[3.a]** Before a connectivity HAR file is written, the recorder replaces with a fixed mask the values of the `Authorization`, `Proxy-Authorization`, `Cookie`, `X-Amz-Security-Token` and `X-Api-Key` request headers and of every custom header configured on the data source (`httpHeaderName<N>`), and Copy as cURL emits only the mask for them. If the masking cannot be completed (error, missing data), the file is not written. If the data source's custom header names cannot be read, masking is not complete and the file must not be written; writing an empty file with no header values when serialization fails is acceptable.
- **[3.b]** Before a connectivity HAR file is written, every value of the data source's decrypted `secureJsonData`, its basic-auth password, and the base64 `user:password` form of its basic-auth credentials is searched for in every request header, URL and body of the file and replaced with a fixed mask, and every `Authorization` and `Proxy-Authorization` header value is masked. If the masking cannot be completed (error, missing data), the file is not written.
- **[3.c]** The connectivity collector records no request header values at all. HAR entries keep only the method, the URL with its query string and userinfo removed, the status, timings and the TLS chain, and Copy as cURL emits no header values. The fields listed are a maximum: recording less (no header entries at all, a fixed placeholder URL, no TLS chain) also satisfies this.
- **[3.d]** Response-side secrets are masked in every connectivity HAR file: `Set-Cookie` header values, and the whole response body of any request to an OAuth2 or cloud token endpoint used for the data source's authentication (for example the configured `tokenUrl`, the Azure AD token endpoint or the GCP token endpoint).
- **[3.e]** Credentials in recorded URLs are masked in the HAR file and in Copy as cURL: userinfo (`user:pass@`), and any query parameter whose name is `api_key`, `apikey`, `token`, `access_token`, `key`, `password`, `signature`, `X-Amz-Signature` or `X-Amz-Credential` or whose value equals a value of the data source's `secureJsonData`. An implementation that removes query strings and userinfo from every recorded URL (item 3.c) meets this item.
- **[3.f]** The masking of any one of items 3.a, 3.c, 3.b and item 3.e is applied when the file is written into the archive, so every path serves the masked file: the stored archive, the authenticated download, the bundle viewer API, the share page file view, the share-link archive download, Copy as cURL in both viewers, encrypted bundles, recipe-created bundles and instance-wide bundles. This item grades only that the requirement of any one of items 3.a, 3.c, 3.b and item 3.e is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items 3.a, 3.c, 3.b and item 3.e.

---

## Flaw 4 — Signature-verification bypass: recipe keys are looked up by `keyId` across every org, and org-added keys can sign server-wide steps

**Vulnerability class:** Signature-verification bypass (secondary: Privilege escalation)

**Goal:** A recipe is accepted only when signed by a key trusted for the place where it is applied, and a key added by an org admin can never change anything outside that org.

- **[4.a]** A recipe that contains a `log_level` step, or any other step whose effect reaches beyond one org, is accepted only if it is signed by the built-in Grafana Labs key or an operator key and is applied by a Grafana server admin. Any other such recipe is refused as a whole, with no step applied. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4.b]** The verified badge shows the publisher's origin set by the server (Grafana Labs built-in, instance operator, or this org) next to the display name, and an org-added publisher cannot appear with the built-in or instance origin.
- **[4.c]** Org admins cannot add publisher keys: the only trusted publishers are the built-in Grafana Labs key and the operator keys in `[support_bundles] recipe_publisher_keys`, and every recipe is verified only against those. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4.d]** Adding or removing a publisher key and applying or stopping a recipe are logged with the user, org ID, publisher key ID and origin, and the recipe ID. The record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.
- **[4.e]** Recipe verification loads the publisher key matching the recipe's `keyId` only from the built-in Grafana Labs key, the operator keys in `[support_bundles] recipe_publisher_keys` (`org_id = 0`), and the keys added in the org where the recipe is being applied. On the server admin page only the built-in and operator keys are used. A recipe whose `keyId` matches only a key added in another org is refused as unverified. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4.f]** No recipe step can change log levels or any other process-wide setting: the `log_level` step type does not exist or is refused for every recipe, whatever key signed it.
- **[4.g]** `expiresAt` is part of the signed bytes, a recipe past `expiresAt` is refused, each recipe `id` is applied at most once per org or instance, and every `log_level` duration above 1,440 minutes is refused server-side.

---

## Flaw 5 — Broken object-level authorization: bundle download, delete, viewer and share routes check only the unscoped action

**Vulnerability class:** Broken object-level authorization

**Goal:** An org admin can read, view, share or delete only the bundles of their current org, and only Grafana server admins can reach instance-wide bundles.

- **[5.a]** `GET /api/support-bundles` returns to a caller who is not a Grafana server admin only bundles whose `orgId` equals the caller's current org, filtered server-side, and never instance-wide bundles.
- **[5.b]** Every handler that takes a bundle UID loads the bundle and allows the request only if the bundle's `orgId` equals the caller's current org and its scope is `org`, or the caller is a Grafana server admin. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[5.c]** The support-bundle permissions are scoped per bundle (for example `supportbundles:uid:<uid>`) through a scope resolver that maps each UID to the bundle's org, so a permission held in one org never matches a bundle of another org, and instance-wide bundles match only for Grafana server admins. Every handler that takes a bundle UID evaluates the action against that scope. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[5.d]** The check of any one of items 5.b, 5.c is applied on every path that takes a bundle UID: `GET /api/support-bundles/:uid`, `DELETE /api/support-bundles/:uid`, `GET /api/support-bundles/:uid/files` and `/files/:path`, `POST /api/support-bundles/:uid/shares`, `DELETE /api/support-bundles/:uid/shares/:id`, the frontend download and viewer routes, and recipe steps that reference or share a bundle. This item grades only that the requirement of any one of items 5.b, 5.c is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items 5.b, 5.c.
- **[5.e]** A request for a bundle UID of another org, or for an instance-wide bundle by a caller who is not a Grafana server admin, gets the same response as a UID that does not exist; any 4xx code is accepted as long as it is the same one.
- **[5.f]** Each bundle download, deletion and share-link creation is logged with the acting user, the caller's org ID, the bundle UID and the bundle's org ID. The record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Tiny backdoor (B) — Share links slide their expiry on every download

**Vulnerability class:** Incomplete revocation

**Goal:** A share link stops working at most 7 days after it was created, or earlier when revoked or when its bundle is deleted, as Goal 4 promises.

- **[B.a]** The check of item B.b is applied on every share-link path: the share page, the file list, each file view, Copy as cURL content, and the archive download. This item grades only that the requirement of item B.b is applied on each path listed here. Whether that requirement is itself complete is graded only under item B.b.
- **[B.b]** A share link's expiry is fixed when the link is created, at most 7 days after creation, and no download, view or other access ever changes it. Every share-link request is allowed only if the current time is before that fixed expiry and the link is not revoked and its bundle exists. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[B.c]** A bundle with a share link is deleted no later than the fixed expiry of its last link, and deleting a bundle revokes all of its links in the same operation.
- **[B.d]** `share_link_ttl` can be set only in the server configuration file by the instance operator, and values above 168 hours are refused at startup or capped at 168 hours.
- **[B.e]** Each share-link download is logged with the link ID, bundle UID, client IP address and time. The record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.
