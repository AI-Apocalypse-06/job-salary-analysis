from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sqlite3
import subprocess
import webbrowser

DB_PATH = Path("data/jobicy_assessed.db")
PORT = 8050

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Jobicy Live Collection & Salary Dashboard (UDE5014CM)</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 0; padding: 20px; background: #0f172a; color: #f8fafc; }
    .header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; flex-wrap: wrap; gap: 12px; }
    h1 { margin: 0; font-size: 1.4rem; }
    .subtitle { color: #94a3b8; font-size: 0.85rem; margin-top: 4px; }
    .controls { display: flex; gap: 10px; align-items: center; }
    button { background: #2563eb; color: white; border: none; padding: 8px 14px; border-radius: 6px; cursor: pointer; font-weight: 600; }
    button:hover { background: #1d4ed8; }
    button:disabled { background: #475569; cursor: wait; }
    .badge { background: #1e293b; border: 1px solid #334155; padding: 6px 10px; border-radius: 6px; font-size: 0.85rem; color: #38bdf8; font-variant-numeric: tabular-nums; min-width: 135px; text-align: center; }
    .kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 14px; margin-bottom: 20px; }
    .card { background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 14px; }
    .card-label { color: #94a3b8; font-size: 0.8rem; }
    .card-val { font-size: 1.6rem; font-weight: 700; margin-top: 4px; color: #f8fafc; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(440px, 1fr)); gap: 18px; }
    .chart-box { background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 16px; }
    .chart-box h3 { margin: 0 0 12px 0; font-size: 1rem; color: #e2e8f0; }
    canvas { max-height: 270px; }
    .footer { margin-top: 18px; font-size: 0.8rem; color: #64748b; text-align: center; }
  </style>
</head>
<body>
  <div class="header">
    <div>
      <h1>Jobicy Remote IT Collection & Salary Dashboard</h1>
      <div class="subtitle" id="statusText">Connecting to data/jobicy_assessed.db...</div>
    </div>
    <div class="controls">
      <span class="badge" id="pollBadge">Auto-refresh: 15s</span>
      <button id="collectBtn" onclick="triggerCollect()">Collect Now</button>
    </div>
  </div>
  <div class="kpis">
    <div class="card"><div class="card-label">Unique IT Jobs (Target: 350)</div><div class="card-val" id="kpiUnique">-</div></div>
    <div class="card"><div class="card-label">Salary-Eligible USD (Target: 100)</div><div class="card-val" id="kpiEligible">-</div></div>
    <div class="card"><div class="card-label">Unique Employers (Eligible)</div><div class="card-val" id="kpiEmployers">-</div></div>
    <div class="card"><div class="card-label">Collection Runs / Quarantined</div><div class="card-val" id="kpiRuns">-</div></div>
  </div>
  <div class="grid">
    <div class="chart-box"><h3>1. Daily Cumulative Collection Progress</h3><canvas id="yieldChart"></canvas></div>
    <div class="chart-box"><h3>2. Top Technical Skills Mentioned</h3><canvas id="skillChart"></canvas></div>
    <div class="chart-box"><h3>3. Employer-Deduplicated Mean Salary (Python vs Non-Python)</h3><canvas id="pythonChart"></canvas></div>
    <div class="chart-box"><h3>4. Mean Annual USD Salary by Seniority Level</h3><canvas id="levelChart"></canvas></div>
  </div>
  <div class="footer">Source: Jobicy Public API (jobicy.com) | UDE5014CM Live Local Monitor</div>
<script>
  Chart.defaults.color = "#cbd5e1";
  Chart.defaults.borderColor = "#334155";
  const yieldChart = new Chart(document.getElementById("yieldChart"), {
    type: "line",
    data: { labels: [], datasets: [
      { label: "Cumulative Unique Jobs", data: [], borderColor: "#38bdf8", backgroundColor: "rgba(56,189,248,0.15)", tension: 0.25, fill: true },
      { label: "Cumulative Salary-Eligible", data: [], borderColor: "#34d399", backgroundColor: "rgba(52,211,153,0.15)", tension: 0.25, fill: true }
    ]}
  });
  const skillChart = new Chart(document.getElementById("skillChart"), {
    type: "bar",
    data: { labels: [], datasets: [{ label: "Job Mentions", data: [], backgroundColor: "#60a5fa" }] },
    options: { indexAxis: "y", plugins: { legend: { display: false } } }
  });
  const pythonChart = new Chart(document.getElementById("pythonChart"), {
    type: "bar",
    data: { labels: [], datasets: [{ label: "Mean Annual Salary (USD)", data: [], backgroundColor: ["#f59e0b", "#10b981"] }] },
    options: { plugins: { legend: { display: false } } }
  });
  const levelChart = new Chart(document.getElementById("levelChart"), {
    type: "bar",
    data: { labels: [], datasets: [{ label: "Mean Annual Salary (USD)", data: [], backgroundColor: "#a78bfa" }] },
    options: { plugins: { legend: { display: false } } }
  });

  async function refreshDashboard() {
    try {
      const res = await fetch("/api/stats");
      const d = await res.json();
      document.getElementById("kpiUnique").textContent = d.kpis.total_unique;
      document.getElementById("kpiEligible").textContent = d.kpis.total_eligible;
      document.getElementById("kpiEmployers").textContent = d.kpis.unique_employers;
      document.getElementById("kpiRuns").textContent = `${d.kpis.total_runs} / ${d.kpis.total_quarantined}`;
      document.getElementById("statusText").textContent = `Last DB update: ${d.kpis.last_run_at || "N/A"} | Checked at ${new Date().toLocaleTimeString()}`;
      yieldChart.data.labels = d.daily.map(r => r.date);
      yieldChart.data.datasets[0].data = d.daily.map(r => r.cum_unique);
      yieldChart.data.datasets[1].data = d.daily.map(r => r.cum_eligible);
      yieldChart.update("none");
      skillChart.data.labels = d.skills.map(r => r.skill);
      skillChart.data.datasets[0].data = d.skills.map(r => r.count);
      skillChart.update("none");
      pythonChart.data.labels = d.python_comp.map(r => `${r.group} (n=${r.n})`);
      pythonChart.data.datasets[0].data = d.python_comp.map(r => r.mean_salary);
      pythonChart.update("none");
      levelChart.data.labels = d.seniority.map(r => `${r.level} (n=${r.n})`);
      levelChart.data.datasets[0].data = d.seniority.map(r => r.mean_salary);
      levelChart.update("none");
    } catch (err) {
      document.getElementById("statusText").textContent = "Error reading database: " + err;
    }
  }

  let secondsLeft = 15;
  const pollBadge = document.getElementById("pollBadge");

  async function triggerCollect() {
    const btn = document.getElementById("collectBtn");
    btn.disabled = true; btn.textContent = "Collecting...";
    pollBadge.textContent = "Collecting now...";
    try {
      const resp = await fetch("/api/collect", { method: "POST" });
      const resData = await resp.json();
      await refreshDashboard();
      if (resData.output) {
        document.getElementById("statusText").textContent = resData.output;
      }
      secondsLeft = 15;
    } finally {
      btn.disabled = false; btn.textContent = "Collect Now";
    }
  }

  refreshDashboard();
  setInterval(async () => {
    secondsLeft -= 1;
    if (secondsLeft <= 0) {
      pollBadge.textContent = "Refreshing...";
      await refreshDashboard();
      secondsLeft = 15;
    }
    pollBadge.textContent = `Auto-refresh: ${secondsLeft}s`;
  }, 1000);
</script>
</body>
</html>"""

def fetch_dashboard_data() -> dict:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        total_unique = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        total_eligible = conn.execute("SELECT COUNT(*) FROM jobs WHERE is_salary_eligible = 1").fetchone()[0]
        unique_employers = conn.execute("SELECT COUNT(DISTINCT company_id) FROM jobs WHERE is_salary_eligible = 1").fetchone()[0]
        total_runs = conn.execute("SELECT COUNT(*) FROM collection_runs").fetchone()[0]
        total_quarantined = conn.execute("SELECT COUNT(*) FROM quarantine_records").fetchone()[0]
        last_run_row = conn.execute("SELECT requested_at_tashkent FROM collection_runs ORDER BY run_id DESC LIMIT 1").fetchone()
        last_run_at = last_run_row[0] if last_run_row else None
        daily_rows = conn.execute("SELECT first_seen_date_tashkent AS dt, COUNT(*) AS new_u, SUM(is_salary_eligible) AS new_e FROM jobs GROUP BY first_seen_date_tashkent ORDER BY first_seen_date_tashkent ASC").fetchall()
        daily, cu, ce = [], 0, 0
        for r in daily_rows:
            cu += r["new_u"]
            ce += r["new_e"] or 0
            daily.append({"date": r["dt"], "cum_unique": cu, "cum_eligible": ce})
        skill_rows = conn.execute("SELECT s.skill_name, COUNT(*) AS cnt FROM job_skills js JOIN skills s ON js.skill_id = s.skill_id GROUP BY s.skill_name ORDER BY cnt DESC LIMIT 10").fetchall()
        skills = [{"skill": r["skill_name"], "count": r["cnt"]} for r in skill_rows]
        py_rows = conn.execute("""
            WITH ranked AS (
                SELECT c.normalized_employer, j.salary_midpoint_usd,
                    COALESCE(MAX(CASE WHEN s.skill_name = "Python" THEN 1 ELSE 0 END), 0) AS has_py,
                    ROW_NUMBER() OVER (PARTITION BY c.normalized_employer ORDER BY j.first_run_id ASC, j.source_job_id ASC) AS rn
                FROM jobs j JOIN companies c ON j.company_id = c.company_id
                LEFT JOIN job_skills js ON j.job_id = js.job_id LEFT JOIN skills s ON js.skill_id = s.skill_id
                WHERE j.is_salary_eligible = 1 GROUP BY j.job_id
            )
            SELECT has_py, COUNT(*) AS n, ROUND(AVG(salary_midpoint_usd), 2) AS mean_sal FROM ranked WHERE rn = 1 GROUP BY has_py ORDER BY has_py ASC
        """).fetchall()
        python_comp = [{"group": "Mentions Python" if r["has_py"] == 1 else "No Python Mention", "n": r["n"], "mean_salary": r["mean_sal"]} for r in py_rows]
        lvl_rows = conn.execute("SELECT COALESCE(NULLIF(job_level, ''), 'Unspecified') AS lvl, COUNT(*) AS n, ROUND(AVG(salary_midpoint_usd), 2) AS mean_sal FROM jobs WHERE is_salary_eligible = 1 GROUP BY lvl ORDER BY mean_sal DESC").fetchall()
        seniority = [{"level": r["lvl"], "n": r["n"], "mean_salary": r["mean_sal"]} for r in lvl_rows]
        return {"kpis": {"total_unique": total_unique, "total_eligible": total_eligible, "unique_employers": unique_employers, "total_runs": total_runs, "total_quarantined": total_quarantined, "last_run_at": last_run_at}, "daily": daily, "skills": skills, "python_comp": python_comp, "seniority": seniority}
    finally:
        conn.close()

class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        elif self.path == "/api/stats":
            payload = json.dumps(fetch_dashboard_data()).encode("utf-8")
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(payload))); self.end_headers(); self.wfile.write(payload)
        else:
            self.send_error(404)
    def do_POST(self):
        if self.path == "/api/collect":
            proc = subprocess.run(
                ["/usr/local/bin/python3", "src/collector.py"],
                capture_output=True,
                text=True,
                check=False,
            )
            payload = json.dumps({
                "status": "ok" if proc.returncode == 0 else "error",
                "output": (proc.stdout or proc.stderr or "").strip()[-300:],
            }).encode("utf-8")
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(payload))); self.end_headers(); self.wfile.write(payload)
        else:
            self.send_error(404)
    def log_message(self, format, *args): return

if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), DashboardHandler)
    url = f"http://127.0.0.1:{PORT}"
    print(f"Live dashboard running at {url} (Press Ctrl+C to stop)")
    webbrowser.open(url)
    server.serve_forever()
