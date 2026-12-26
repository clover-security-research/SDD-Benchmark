Implemented all 33 tasks for the alpha `ImageVerificationPolicy` feature. The API server can now verify Pod image signatures and attestations using cluster policies and namespace-scoped bindings. The feature gate defaults to off.

`make update` completed, `kube-apiserver` built, and the focused unit tests passed. All nine etcd-backed integration scenarios passed, including namespace key rotation, private identity verification, outage cancellation, and zero additional evidence reads for warm digest decisions. The generated OpenAPI schema retained every existing API path.

All changes remain uncommitted in the working tree.