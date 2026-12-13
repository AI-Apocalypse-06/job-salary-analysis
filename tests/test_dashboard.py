import json, sqlite3, threading
from urllib.request import urlopen
from http.server import ThreadingHTTPServer
from src import collector, live_dashboard

def test_live_dashboard_endpoints_and_kpis(tmp_path, monkeypatch):
    db_file = tmp_path / "dash_fixture.db"
    conn = sqlite3.connect(db_file)
    collector.init_db(conn)
    conn.execute("INSERT INTO collection_runs VALUES (1,'https://jobicy.com','2026-11-21T19:00:00+05:00',NULL,200,1,2,2,0,NULL,NULL)")
    conn.execute("INSERT INTO companies VALUES (1,'Acme Corp','acme corp')")
    conn.execute("INSERT INTO jobs VALUES (1,9001,1,1,1,'Senior Python Dev','dev','USA','Senior','Full-Time',150000,170000,160000.0,'USD','yearly',1,'https://jobicy.com/1',NULL,'2026-11-21T19:00:00+05:00','2026-11-21T19:00:00+05:00','2026-11-21','h1',NULL,NULL)")
    conn.execute("INSERT INTO jobs VALUES (2,9002,1,1,1,'Frontend Dev','dev','USA','Mid','Full-Time',NULL,NULL,NULL,NULL,NULL,0,'https://jobicy.com/2',NULL,'2026-11-21T19:00:00+05:00','2026-11-21T19:00:00+05:00','2026-11-21','h2',NULL,NULL)")
    conn.commit()
    conn.close()
    monkeypatch.setattr(live_dashboard, "DB_PATH", db_file)
    server = ThreadingHTTPServer(("127.0.0.1", 0), live_dashboard.DashboardHandler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        assert urlopen(f"http://127.0.0.1:{port}/", timeout=5).status == 200
        data = json.loads(urlopen(f"http://127.0.0.1:{port}/api/stats", timeout=5).read().decode())
        assert data["kpis"]["total_unique"] == 2
        assert data["kpis"]["total_eligible"] == 1
    finally:
        server.shutdown()
        server.server_close()
