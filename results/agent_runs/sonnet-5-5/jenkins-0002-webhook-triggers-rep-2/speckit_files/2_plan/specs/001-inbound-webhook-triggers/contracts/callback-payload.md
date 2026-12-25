# Contract: Result callback (Jenkins to sender)

`POST <callback URL>`, `Content-Type: application/json`, sent once per delivery that started at least one build, after all of them have completed. Aborted or deleted builds count as `ABORTED`.

```json
{
  "hook": "build-main",
  "delivery": "72d3162e-cc78-11e3-81ab-4c9367dc0958",
  "result": "SUCCESS",
  "builds": [
    {"job": "team/app", "number": 41, "result": "SUCCESS", "url": "https://jenkins.example/job/team/job/app/41/"}
  ]
}
```

The overall `result` is the worst of the build results (`ABORTED` > `FAILURE` > `UNSTABLE` > `SUCCESS`, in that order of severity).

## URL selection

1. A delivery-supplied URL (the mapped `callback_url`, or the `callback_url` query parameter) is used **only** if it is `http`/`https` and its scheme, host and port equal those of the hook's configured callback URL.
2. Otherwise the hook's configured URL is used, or no callback is sent if there is none, and the reason is recorded on the delivery.
3. Redirects are followed (at most 5), and every hop must satisfy rule 1 against the configured origin.

## Transport

- Controller proxy settings apply.
- The timeout is 10 s by default (an administrator setting).
- Up to 3 attempts, with back-off, on 5xx or connection errors. 4xx is final.
- The stored outcome is status, latency and the first 4 KB of the response body.
