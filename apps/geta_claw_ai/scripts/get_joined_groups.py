import os
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')
import json
import time
from playwright.sync_api import sync_playwright

def get_joined_groups():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    log_file_path = os.path.join(script_dir, "joined_log.txt")
    output_file = os.path.join(script_dir, "joined_groups.json")

    with open(log_file_path, "a", encoding="utf-8") as lf:
        lf.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] === STARTING FETCH JOINED GROUPS ===\n")
        
    import requests
    cdp_host = os.getenv("CDP_HOST", "127.0.0.1:9222")
    host_part = cdp_host.split(":")[0]
    port_part = "9222"
    if ":" in cdp_host:
        port_part = cdp_host.split(":")[1]
    
    ws_url = None
    try:
        res = requests.get(f"http://{host_part}:{port_part}/json/version", timeout=2)
        if res.status_code == 200:
            ws_url = res.json().get("webSocketDebuggerUrl")
    except Exception as e:
        with open(log_file_path, "a", encoding="utf-8") as lf:
            lf.write(f"Cannot connect to CDP: {e}\n")
        
    if not ws_url:
        with open(log_file_path, "a", encoding="utf-8") as lf:
            lf.write("No WebSocket URL found. Exiting.\n")
        return

    try:
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(ws_url)
            context = browser.contexts[0] if browser.contexts else browser.new_context()
            page = context.new_page()
            
            with open(log_file_path, "a", encoding="utf-8") as lf:
                lf.write("Navigating to https://www.facebook.com/groups/joins/\n")
                
            page.goto("https://www.facebook.com/groups/joins/")
            time.sleep(5)
            
            # Scroll to load
            for _ in range(3):
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                time.sleep(2)
                
            groups = []
            anchors = page.locator('a[href*="/groups/"]')
            count = anchors.count()
            
            for i in range(count):
                try:
                    href = anchors.nth(i).get_attribute("href")
                    name = anchors.nth(i).inner_text().strip()
                    if not name:
                        name = anchors.nth(i).get_attribute("aria-label")
                    
                    if href and name:
                        if "facebook.com" not in href:
                            href = "https://www.facebook.com" + href
                        if "?" in href:
                            href = href.split("?")[0]
                            
                        # Basic filter
                        if "/groups/feed" in href or "/groups/discover" in href or "/groups/joins" in href:
                            continue
                            
                        if not any(g['url'] == href for g in groups):
                            groups.append({"name": name.strip(), "url": href})
                except Exception as e:
                    pass
                    
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(groups, f, ensure_ascii=False, indent=2)
                
            with open(log_file_path, "a", encoding="utf-8") as lf:
                lf.write(f"Saved {len(groups)} joined groups to {output_file}\n")
                lf.write("=== FINISHED FETCH JOINED GROUPS ===\n")
                
            page.close()
    except Exception as e:
        with open(log_file_path, "a", encoding="utf-8") as lf:
            lf.write(f"Exception during fetching joined groups: {e}\n")

if __name__ == "__main__":
    get_joined_groups()
