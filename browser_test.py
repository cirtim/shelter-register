from playwright.sync_api import sync_playwright
from pathlib import Path
import tempfile, subprocess, sys, os, time, html

with sync_playwright() as pw, tempfile.TemporaryDirectory() as d:
    b = pw.chromium.launch(
        executable_path=os.environ.get("CHROMIUM")
    )
    p = b.new_page(viewport={"width": 1200, "height": 865})
    p.on("dialog", lambda a: a.accept())
    for i in range(2):
        proc = subprocess.Popen(
            [sys.executable, "-c", "from app import app;app.run(port=5123)"],
            cwd=".",
            env={**os.environ, "SHELTER_DB": d + "/db"},
            stderr=subprocess.DEVNULL,
        )
        try:
            time.sleep(1.5)
            p.goto("http://127.0.0.1:5123")
            if not i:
                p.get_by_label("Name", exact=True).fill("Echo")
                p.get_by_label("Age in months").fill("6")
                p.get_by_text("Register animal").click()
                p.get_by_label("Exam notes").fill("Exam passed")
                p.get_by_label("Decision").select_option("Ready")
                p.get_by_text("Record check").click()
                p.get_by_label("Full name").fill("Alex")
                p.get_by_label("Email").fill("a@example.org")
                p.get_by_text("Save applicant").click()
                p.get_by_text("Add request").click()
                p.get_by_text("Approve adoption").click()
            else:
                p.get_by_text("Echo · #001").click()
            assert "Placement #1" in p.inner_text("body")
        finally:
            proc.terminate()
            proc.wait()
    raw = subprocess.check_output([sys.executable, "metrics.py"], cwd=".").decode()
    Path("metrics.txt").write_text(raw)
    p.set_content(
        '<pre style="font:22px/1.45 monospace;background:#153b39;color:white;padding:28px;width:690px">'
        + html.escape(raw)
        + "</pre>"
    )
    p.locator("pre").screenshot(path=d + "/metrics.png")
    print("Browser workflow, restart and metric capture passed")
