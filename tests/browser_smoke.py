"""Chromium end-to-end checks against a real local uvicorn process."""
import json
import os
import subprocess
import sys
import time
import tempfile
from datetime import datetime,timezone,timedelta
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright, expect

BASE="http://127.0.0.1:8765"

def main():
    temp=tempfile.TemporaryDirectory()
    report=Path(temp.name)/"siri.json"
    data={"mode":"SIRI_PROXIMITY_AUDIT","audited_at_utc":datetime.now(timezone.utc).isoformat(),"verified_arrival_labels":False,"production_promotion":False,"counts":{"activities":14,"fresh_route_stop_proximity":12,"provider_at_stop_proximity":2,"excluded_progress_status":2}}
    report.write_text(json.dumps(data))
    server=subprocess.Popen([sys.executable,"-m","uvicorn","transitflow.serving:app","--host","127.0.0.1","--port","8765"],env={**os.environ,"TRANSITFLOW_SIRI_REPORT":str(report)})
    try:
        for _ in range(60):
            if server.poll() is not None:
                raise RuntimeError("server exited")
            try:
                with urlopen(BASE+"/health",timeout=1) as response:
                    if response.status==200:
                        break
            except OSError:
                time.sleep(.5)
        else:
            raise RuntimeError("server not ready")
        with sync_playwright() as p:
            browser=p.chromium.launch()
            for width,height in ((1280,800),(390,844)):
                page=browser.new_page(viewport={"width":width,"height":height})
                errors=[]
                page.on("pageerror",lambda error:errors.append(str(error)))
                data["audited_at_utc"]=datetime.now(timezone.utc).isoformat()
                report.write_text(json.dumps(data))
                page.goto(BASE)
                expect(page.get_by_role("heading",name="How far will the bus travel?")).to_be_visible()
                page.get_by_text("Service and collection diagnostics",exact=True).click()
                page.get_by_text("Historical stop-zone evidence",exact=True).click()
                page.get_by_text("Edit GPS readings",exact=True).click()
                page.get_by_text("View API response",exact=True).click()
                expect(page.locator("#proximity-status")).to_contain_text("RECENT_AUDIT")
                expect(page.locator("#proximity-status")).to_contain_text("12/14")
                data["audited_at_utc"]=(datetime.now(timezone.utc)-timedelta(seconds=121)).isoformat()
                report.write_text(json.dumps(data))
                page.locator("#refresh-snapshot").click()
                expect(page.locator("#proximity-status")).to_contain_text("STALE_AUDIT")
                expect(page.locator("#proximity-status")).to_contain_text("NOT verified arrivals")
                expect(page.locator("#arrival-evidence")).to_contain_text("INCONSISTENT_CANDIDATE_YIELD")
                expect(page.locator("#arrival-days")).to_contain_text("2026-10-07 | 0 candidates / 9788 segments")
                expect(page.locator("#arrival-days")).to_contain_text("2026-10-06 | 765 candidates")
                expect(page.locator("#arrival-evidence")).to_contain_text("NOT verified arrivals")
                expect(page.locator("#health")).to_contain_text("REPLAY_ONLY")
                expect(page.get_by_text("REPLAY LAB — NOT LIVE")).to_be_visible()
                expect(page.get_by_label("Observation pair (JSON)")).to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.get_by_role("button",name="Run baseline prediction").click()
                expect(page.locator("#status")).to_have_text("Completed")
                result=json.loads(page.locator("#output").inner_text())
                assert result["mode"]=="SYNTHETIC" and not result["trained_model"]
                assert result["prediction_m"]>0
                expect(page.locator("#value")).to_contain_text(" m")
                payload=json.loads(page.locator("#payload").input_value())
                payload["mode"]="LIVE"
                page.locator("#payload").fill(json.dumps(payload))
                page.locator("#run").click()
                expect(page.locator("#status")).to_have_text("Rejected (HTTP 422)")
                expect(page.locator("#value")).to_have_text("—")
                page.locator("#reset").click()
                expect(page.locator("#status")).to_have_text("")
                payload=json.loads(page.locator("#payload").input_value())
                payload["asof"]="2026-10-07T12:10:00Z"
                page.locator("#payload").fill(json.dumps(payload))
                page.locator("#run").click()
                expect(page.locator("#status")).to_have_text("Rejected (HTTP 422)")
                page.locator("#payload").fill("{")
                page.locator("#run").click()
                expect(page.locator("#status")).to_contain_text("Request failed")
                page.locator("#reset").click()
                page.locator("#run").click()
                expect(page.locator("#status")).to_have_text("Completed")
                assert not errors,errors
                os.makedirs("artifacts",exist_ok=True)
                page.screenshot(path=f"artifacts/replay-{width}.png",full_page=True)
                page.close()
                print(f"PASS viewport {width}x{height}: baseline, live rejection, stale rejection, malformed JSON, reset/recovery")
            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
        temp.cleanup()

if __name__=="__main__":
    main()
