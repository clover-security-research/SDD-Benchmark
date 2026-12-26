# Pull Request Draft: Workload Identity Federation

Draft text for the author to check and paste. The headings are those of `.github/PULL_REQUEST_TEMPLATE.md`.

#### What type of PR is this?

/kind feature
/kind api-change

#### What this PR does / why we need it:

Adds the alpha API `WorkloadIdentityFederation` (`authentication.k8s.io/v1alpha1`). With it, a namespace admin lets tokens of an external OIDC issuer, such as a CI system or another cluster, authenticate as a ServiceAccount. Nobody has to restart the API server, copy long-lived tokens, or ask a cluster admin.

- Every token is verified in full on every request. Results are never cached, so expiry, deletion and narrowing take effect at once.
- A ServiceAccount in another namespace has to opt in with the new field `allowedFederations`.
- Mapped groups and extra values need an approval by the operator. Groups beginning with `system:` never pass.
- Issuer documents are fetched in the background, only over HTTPS, and only from public addresses unless the operator permits others.
- `kubectl create workloadidentityfederation` and `kubectl describe` are included.

#### Which issue(s) this PR is related to:

KEP: to be added by the author

#### Special notes for your reviewer:

**Drop the version bump.** The change of `DefaultKubeBinaryVersion` to 1.39 is only here because a gate introduced in 1.39 cannot be enabled in a 1.38 binary. Rebase onto the real bump instead. With the bump alone, `TestEtcdStoragePath` already fails for `clustertrustbundles`, `podcertificaterequests`, `storageversionmigrations` and `devicetaintrules`, because their pinned storage versions and test data are tied to releases. The owners of those APIs have to resolve that.

**API review.** `ServiceAccount.allowedFederations` adds a field to a GA type. It is dropped on write while the gate is off, unless the object already has it.

**Departures from the PRD that need confirmation by SIG Auth.** Reasons are in `spec.md`.

1. No cache keyed by unverified claims, and no cache TTL flag. Each token is verified.
2. ServiceAccounts in other namespaces must opt in.
3. Groups and extra keys need operator approval; group expressions are not supported.
4. No grace period after a ServiceAccount is deleted.
5. The default audience is specific to the cluster and the federation.
6. Exactly one federation must match. The oldest does not win.
7. Subjects are required. `*` must be explicit and is refused for public multi-tenant issuers.
8. The status describes failures without any part of the response body.
9. Redirects and internal destinations are restricted.
10. One federation has one target ServiceAccount, instead of one federation per organization.

**Performance.** With 10,000 federations and 1,000 distinct tokens per second, p99 is 1.4 ms for RS256 and 1.5 ms for ES256. Tokens of other issuers cost 5 µs. See R12 in `research.md`.

**Documentation input.**

- `TokenReview` clients such as kubelets and aggregated API servers cache results on their own schedule, so revocation can take longer there.
- All API servers must use the same policy file.
- Prefer the derived audience. A custom audience can be shared, and then two federations can match the same token, which is rejected.
- Treat write access to federations like permission to create ServiceAccount tokens in that namespace.
- Where an HTTP proxy is needed, each issuer host must be permitted, including public ones, because the API server cannot see the final address.
- Trusting another cluster usually needs a permit for its discovery host and one for the host of its `jwks_uri`.
- A job that uses a brand-new signing key can get `401` until the background refresh finishes. Clients should retry.

#### Does this PR introduce a user-facing change?

```release-note
Added the alpha API WorkloadIdentityFederation (authentication.k8s.io/v1alpha1), which lets tokens of external OIDC issuers authenticate as ServiceAccounts. Enable it with the WorkloadIdentityFederation feature gate and --runtime-config=authentication.k8s.io/v1alpha1=true. Operators configure the cluster audience, permitted issuer destinations and approvals in the file given by --workload-identity-federation-config. ServiceAccounts have a new field allowedFederations, with which they allow federations of other namespaces. Disabling the feature gate keeps stored federations in etcd; they become active again when it is re-enabled, so delete those that must not return.
```

#### AI usage disclosure:

YES. An AI agent (Claude Code) wrote the specification, the plan, the code, the tests and this text. No human has reviewed them yet.

Reminder for the author: you are responsible for all submitted changes. Read `AGENTS.md` and `CONTRIBUTING.md` before submitting.
