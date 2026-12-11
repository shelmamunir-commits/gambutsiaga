import http from 'k6/http';
import { check } from 'k6';

const URL = __ENV.TARGET_URL || 'http://model-service:8001/predict-all?month=9';
const RATE = Number(__ENV.RATE || 50);

export const options = {
  // koneksi baru tiap request, agar replika hasil HPA ikut menerima beban
  noConnectionReuse: true,
  summaryTrendStats: ['avg', 'med', 'p(95)', 'p(99)', 'max'],
  scenarios: {
    beban: {
      executor: 'ramping-arrival-rate',
      startRate: 5,
      timeUnit: '1s',
      preAllocatedVUs: 50,
      maxVUs: 300,
      stages: [
        { duration: __ENV.RAMP || '1m', target: RATE },
        { duration: __ENV.HOLD || '3m', target: RATE },
        { duration: '30s', target: 0 },
      ],
    },
  },
};

export default function () {
  const res = http.get(URL, { timeout: '10s' });
  check(res, { 'status 200': (r) => r.status === 200 });
}

export function handleSummary(data) {
  const m = data.metrics;
  const d = m.http_req_duration.values;
  const out = {
    p50_ms: d.med,
    p95_ms: d['p(95)'],
    p99_ms: d['p(99)'],
    rps: m.http_reqs.values.rate,
    error_rate: m.http_req_failed.values.rate,
    dropped: m.dropped_iterations ? m.dropped_iterations.values.count : 0,
  };
  return { stdout: 'RESULT ' + JSON.stringify(out) + '\n' };
}
