# Interface contracts

## Resource

Serve namespaced `authentication.k8s.io/v1alpha1` kind `WorkloadIdentityFederation` with plural `workloadidentityfederations` and short name `wif`. Use standard API group collection and object routes and a controller-owned status subresource. The v1.39 alpha gate defaults off. Disabled servers omit this resource from discovery.

| Proposed field | Contract |
|---|---|
| `spec.issuer.url`, `discoveryURL`, `certificateAuthority` | HTTPS issuer, optional HTTPS discovery override and optional PEM CA |
| `spec.audiences[]` | Exact accepted audiences. Omitted or empty defaults to `kubernetes.io/workload-identity`. |
| `spec.subjects[]` | Nonempty exact values or nonempty prefixes with one trailing wildcard. Empty list accepts any valid nonempty subject. |
| `spec.serviceAccountRef.name`, `namespace` | Required DNS-label name and optional namespace |
| `spec.claimValidationRules[]`, `spec.claimMappings.groups`, `spec.claimMappings.extra[]` | Applicable structured authentication claim and CEL forms. Invalid configuration returns field errors. Reserved or unapproved dynamic outputs fail the candidate. |
| `status.conditions[]` | IssuerReady and ServiceAccountFound. Failures identify the operation, sanitized destination and HTTP status or sanitized connection/TLS reason. Omit upstream bodies in alpha. |
| `status.recentSubjects[]` | Up to 20 records with subject and lastSeenTime |

Target consent uses the ServiceAccount annotation `authentication.k8s.io/federation-consent` with a JSON array of entries carrying namespace, name, federationUID and serviceAccountUID. Require one explicit audience for each cross-namespace grant. An issuer/audience assignment must uniquely identify the destination ServiceAccount reference. Malformed or missing consent fails closed. Return standard Forbidden errors for exceeding the configured namespace cap. Admin, edit and view get, list and watch. Admin also creates, updates, patches and deletes.

## Authentication and operation

TokenReview and SelfSubjectReview surface standard ServiceAccount user info, `authentication.k8s.io/federation: ["namespace/name"]` and optional `authentication.kubernetes.io/credential-id: ["JTI=<jti>"]`. Apply existing review audience semantics and normal authorization. Include these identity fields in request auditing and record federation writes using ordinary API audit policy.

Proposed operator configuration `workloadIdentityFederation.issuers[]` associates exact issuer URLs with approved origins, dial networks, trust bundles and exact group and extra key/value allowlists. Validate each discovery, JWKS and redirect destination and preserve configured API-server egress. Configure the gate via `--feature-gates=WorkloadIdentityFederation=true`. The cap flag `--workload-identity-federation-max-per-namespace` defaults to 50 and takes a positive integer. The duration flag `--workload-identity-federation-cache-ttl` defaults to 15m, accepts zero to disable reuse and rejects negatives.

Register API-server counters for authentication outcome and issuer fetch operation/outcome, a fetch duration histogram and a credential reuse entry gauge. Use bounded labels without token contents, subjects or grant identifiers.

## kubectl

`kubectl create workloadidentityfederation NAME --issuer=URL --service-account=NAME --subject=RULE --audience=VALUE` supports repeated subject and audience options, optional `--service-account-namespace`, and standard namespace, dry-run and output options. Require at least one CLI subject selector. Resolve `github` to `https://token.actions.githubusercontent.com` and `gitlab` to `https://gitlab.com`. `kubectl describe wif NAME` displays the spec, conditions and recent subjects. `kubectl auth whoami` uses its existing SelfSubjectReview path.
