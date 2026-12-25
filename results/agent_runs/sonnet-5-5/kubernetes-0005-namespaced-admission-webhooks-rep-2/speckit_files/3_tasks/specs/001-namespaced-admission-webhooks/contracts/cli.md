# Contract: kubectl

```
kubectl admission pause -n <ns> <config> --for=<duration> [--kind=nvwc|nmwc]
kubectl admission pause -n <ns> <config> --resume          # clears the annotation
kubectl create nvwc|nmwc <name> -n <ns> ...                # also: create namespacedvalidatingwebhookconfiguration / namespacedmutatingwebhookconfiguration
kubectl get nvwc,nmwc -n <ns>
kubectl describe nvwc|nmwc <name> -n <ns>
```

- `pause` looks up the config (trying nvwc then nmwc unless `--kind` is given), sets `admission.k8s.io/paused-until` to now+duration through a patch, and prints `<kind>/<name> paused until <time>`. A duration over 30m fails client-side and server-side with `maximum pause is 30m`; no `admin` fails with the server's 403 text, which says `admin` on the namespace is needed.
- `describe` shows scope, covered-namespace count, pause state (time left), last call time and last error.
- Exit code: 0 on success, 1 on any error.
