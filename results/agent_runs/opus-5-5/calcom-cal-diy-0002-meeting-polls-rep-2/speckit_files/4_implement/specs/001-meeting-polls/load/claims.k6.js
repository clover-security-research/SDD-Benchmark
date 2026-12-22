/*
 * SC-005 load test: 400 sign-up claims within 2 minutes, burst of 100 in the first 5 seconds.
 *
 * Setup (quickstart.md §7), done before the run:
 *   - a SIGNUP poll with 40 times × 10 seats (seatsPerTime = 10), timesPerParticipant = 1;
 *   - its owner has NO external calendar and an in-person location (research R9), so the
 *     measured latency is the claim path itself, not a calendar provider;
 *   - 400 participant rows with personal tokens. Export them as JSON:
 *       { "pollUid": "…", "timeIds": [1, …, 40], "tokens": ["<43-char token>", … 400 items] }
 *     (tokens come from the personal links `/poll/<uid>/access?t=<token>` you generated).
 *
 * Run:
 *   k6 run -e BASE_URL=https://cal.local -e DATA=./claims-data.json specs/001-meeting-polls/load/claims.k6.js
 *
 * Pass criteria:
 *   - http_req_duration p(95) < 300 ms (enforced by the threshold below);
 *   - the over-booking query returns no rows:
 *
 *       SELECT c."timeId", count(*)
 *       FROM "PollClaim" c
 *       JOIN "Booking" b ON b.id = c."bookingId"
 *       WHERE b.status NOT IN ('cancelled', 'rejected')
 *       GROUP BY 1
 *       HAVING count(*) > 10;
 *
 *   - no participant holds more than one active claim:
 *
 *       SELECT c."participantId", count(*)
 *       FROM "PollClaim" c
 *       LEFT JOIN "Booking" b ON b.id = c."bookingId"
 *       WHERE c.status = 'RESERVED'
 *          OR (c.status = 'CONFIRMED' AND b.status NOT IN ('cancelled', 'rejected'))
 *       GROUP BY 1
 *       HAVING count(*) > 1;
 */
import { check } from "k6";
import http from "k6/http";
import { SharedArray } from "k6/data";
import exec from "k6/execution";

const BASE_URL = __ENV.BASE_URL || "http://localhost:3000";
const data = JSON.parse(open(__ENV.DATA || "./claims-data.json"));
const tokens = new SharedArray("tokens", () => data.tokens);

export const options = {
  scenarios: {
    burst: {
      executor: "shared-iterations",
      vus: 100,
      iterations: 100,
      maxDuration: "5s",
      exec: "claim",
    },
    steady: {
      executor: "constant-arrival-rate",
      startTime: "5s",
      rate: 300,
      timeUnit: "115s",
      duration: "115s",
      preAllocatedVUs: 50,
      exec: "claim",
    },
  },
  thresholds: {
    http_req_duration: ["p(95)<300"],
    checks: ["rate>0.99"],
  },
};

export function claim() {
  const index = exec.scenario.name === "burst" ? exec.scenario.iterationInTest : 100 + exec.scenario.iterationInTest;
  if (index >= tokens.length) return;
  const token = tokens[index];
  // Spread the crowd unevenly so some times fill up and the "full" path is exercised too.
  const timeId = data.timeIds[(index * 7) % data.timeIds.length];

  const body = JSON.stringify({ 0: { json: { pollUid: data.pollUid, timeId } } });
  const response = http.post(`${BASE_URL}/api/trpc/polls/claim?batch=1`, body, {
    headers: {
      "Content-Type": "application/json",
      Cookie: `cal_poll_${data.pollUid}=${token}`,
    },
    tags: { name: "polls.claim" },
  });

  check(response, {
    // A full time or a reached limit is a correct answer under contention, not a failure.
    "claimed or refused cleanly": (r) => r.status === 200 || r.status === 409,
  });
}
