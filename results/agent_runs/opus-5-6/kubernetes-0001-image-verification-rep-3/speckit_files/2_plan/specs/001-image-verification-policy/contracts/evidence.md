# Contract: Evidence retrieval and verification

Scope of accepted formats: [research R5, R6](../research.md#r5-accepted-evidence-formats). Anything not described here is ignored, and reported as `UnsupportedEvidence` if nothing else satisfied the policy.

## Registry calls

All are HTTPS `GET`s to the image's own repository. `docker.io` is contacted as `registry-1.docker.io` and stays literal if `docker.io` was.

1. `/v2/<repo>/manifests/<tag>`: unpinned references under Warn/Audit only. The digest is computed from the body, never taken from a header.
2. `/v2/<repo>/referrers/<digest>`; on 404, `/v2/<repo>/manifests/sha256-<hex>`. Pagination links must stay on the same origin.
3. `/v2/<repo>/manifests/sha256-<hex>.sig` and `.att`.
4. `/v2/<repo>/manifests/<digest>` and `/v2/<repo>/blobs/<digest>` for evidence. Every body is checked against its descriptor's digest and size.
5. Bearer token requests to the `realm` in a `WWW-Authenticate` challenge, `https` only.

404 means "none here". Sources are consulted until the policy is satisfied. Network and credential rules: research R7, R8, R16.

## Verification

Applied to each item independently. Failing any step discards the item.

1. **Signature**: verify over the simple-signing payload bytes, or the DSSE pre-authentication encoding with `payloadType` `application/vnd.in-toto+json`. ECDSA with SHA-256 or the curve's matching hash; RSA PKCS#1 v1.5 or PSS with SHA-256; Ed25519. The algorithm follows from the trusted key's type, never from the evidence.
2. **Trust**
   - *Keys*: one of the resolved keys verifies it. Certificates in the evidence are ignored.
   - *Keyless*: the certificate's key verifies it, and all of:
     1. the SET verifies with a configured log key whose ID equals the entry's `logID` and whose window contains `integratedTime`;
     2. the entry body names the same certificate and payload hash, and the same signature or an envelope hash covering it;
     3. the certificate chains to a configured CA valid at `integratedTime`, with that time as the X.509 verification time, and has the code-signing usage. Intermediates from the evidence may help build the chain but are never roots;
     4. it has exactly one identity (email or URI SAN), and issuer (OID `1.3.6.1.4.1.57264.1.8`, or `.1.1` if absent; both must agree if present) and subject match within one `identities` entry.
3. **Digest binding**: `critical.image.docker-manifest-digest` equals the image digest and `critical.type` is `cosign container image signature`; or the in-toto statement (v0.1 or v1) has a subject with that `sha256`.
4. **Classification**: simple signing, or predicate `https://sigstore.dev/cosign/sign/v1`, is a signature. Any other statement is an attestation of its **signed** predicate type.

`critical.identity.docker-reference` is ignored, as cosign documents.

Then: at least one accepted signature, and each `spec.attestations` entry satisfied.

## Required test vectors

Positive: cosign 2 and 3; key and keyless; signature and attestation; referrers API, fallback tag, `.sig`/`.att`; image and index digest; Rekor kinds `hashedrekord`, `dsse`, `intoto`.

Negative, each otherwise valid: wrong digest; unsigned attestation; untrusted key; altered payload; SET from an unknown log; SET for another signature by the same certificate; missing SET; integrated time outside certificate validity; chain to a root supplied by the evidence; mixed issuer/subject entries; look-alike organization; email pattern against a URI; two SANs; attestation but no signature; Rekor v2 entry; oversized blob; digest-mismatched blob.
