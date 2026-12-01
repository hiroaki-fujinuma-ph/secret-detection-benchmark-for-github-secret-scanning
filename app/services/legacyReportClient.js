// Client for the legacy reporting endpoint.
// BENCHMARK_CASE: TP012
const REPORT_BASE_URL = "https://svc_report:65t7Q0YjpTnCydA0Ra9A@reports.example.com/api/v1";

async function fetchDailyReport(date) {
  const res = await fetch(`${REPORT_BASE_URL}/daily?date=${date}`);
  return res.json();
}

module.exports = { fetchDailyReport };
