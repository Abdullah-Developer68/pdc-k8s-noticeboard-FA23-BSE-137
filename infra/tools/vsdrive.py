"""Drives the browser VS Code (openvscode-server) on the Minikube host and takes screenshots.

Runs headless inside the mcr.microsoft.com/playwright/python container (host network),
so no window ever opens on anyone's desktop. Every command shown in a terminal
screenshot is really typed into the VS Code integrated terminal and really runs.

Usage: python vsdrive.py steps.json OUT_DIR

Steps:
  {"open": "k8s/04-db-deployment.yaml"}           open a file in the editor (Quick Open)
  {"terminal": true}                              open a new integrated terminal
  {"cmd": "kubectl get pods", "timeout": 120}     type a command, wait for the next prompt
  {"clear": true}                                 clear the terminal
  {"panel": "max" | "normal" | "hide"}            terminal panel size
  {"sleep": 30}                                   wait (seconds)
  {"shot": "15_apply"}                            screenshot of the whole VS Code window
  {"web": "http://192.168.49.2:30080/", "shot": "20_app", "actions": [...]}  screenshot of a web page,
                                                   framed as a browser window with its address
"""
import base64
import html
import json
import pathlib
import re
import sys
import time

from playwright.sync_api import sync_playwright

HOME = pathlib.Path("/work")
TOKEN = (HOME / "token").read_text().strip()
FOLDER = "/home/ec2-user/pdc-k8s-noticeboard-FA23-BSE-137"
VSCODE = f"http://localhost:3000/?tkn={TOKEN}&folder={FOLDER}"
PROMPT = re.compile(r"ec2-user@pdc-a4:.*\$\s*$")
W, H = 1600, 1000

FRAME_CSS = """
body { margin: 0; padding: 22px; background: #e7ebf0; font-family: 'DejaVu Sans', sans-serif; }
.win { display: inline-block; border-radius: 10px; overflow: hidden;
       box-shadow: 0 10px 30px rgba(0,0,0,.25); background: #fff; }
.bar { display: flex; align-items: center; gap: 10px; padding: 9px 12px; background: #dfe3e8; }
.dots span { display: inline-block; width: 11px; height: 11px; border-radius: 50%; margin-right: 5px; }
.url { flex: 1; background: #fff; border-radius: 16px; padding: 5px 14px; font-size: 13px; color: #333; }
img { display: block; }
"""
DOTS = ('<div class="dots"><span style="background:#ff5f57"></span>'
        '<span style="background:#febc2e"></span><span style="background:#28c840"></span></div>')


def framed(framer, png, url, dest):
    data = base64.b64encode(png).decode()
    framer.set_viewport_size({"width": W + 100, "height": H + 100})
    framer.set_content(f'<style>{FRAME_CSS}</style><div class="win" id="shot"><div class="bar">{DOTS}'
                       f'<div class="url">{html.escape(url)}</div></div>'
                       f'<img src="data:image/png;base64,{data}"></div>')
    framer.wait_for_timeout(200)
    framer.locator("#shot").screenshot(path=str(dest))


def term_lines(page):
    return page.evaluate("""() => {
        const t = document.querySelector('.terminal-wrapper.active .xterm-rows')
               || document.querySelector('.xterm-rows');
        if (!t) return [];
        return Array.from(t.children).map(r => r.textContent.replace(/\\u00a0/g, ' ').trimEnd());
    }""")


def wait_prompt(page, timeout):
    end = time.time() + timeout
    page.wait_for_timeout(1200)
    while time.time() < end:
        lines = [ln for ln in term_lines(page) if ln.strip()]
        if lines and PROMPT.search(lines[-1]):
            return True
        page.wait_for_timeout(700)
    print("  timeout waiting for prompt", flush=True)
    return False


def focus_terminal(page):
    page.locator(".terminal-wrapper.active .xterm-helper-textarea, .xterm-helper-textarea").first.focus()


def palette(page, command):
    page.keyboard.press("F1")
    page.wait_for_selector(".quick-input-widget input", state="visible")
    page.keyboard.type(command, delay=5)
    page.wait_for_timeout(700)
    page.keyboard.press("Enter")
    page.wait_for_timeout(900)


def click_action(page, label):
    loc = page.locator(f'.part.panel .title-actions [aria-label^="{label}"], .part.panel [aria-label^="{label}"]')
    if loc.count():
        loc.first.click()
        page.wait_for_timeout(900)
        return True
    return False


def set_panel(page, mode):
    visible = page.locator(".part.panel").count() and page.locator(".part.panel").first.is_visible()
    if mode == "hide":
        if visible and not click_action(page, "Hide Panel"):
            palette(page, "View: Hide Panel")
        return
    if not visible:
        palette(page, "Terminal: Focus Terminal")
    if mode == "max":
        click_action(page, "Maximize Panel")
    elif mode == "normal":
        click_action(page, "Restore Panel")


def main():
    steps = json.loads(pathlib.Path(sys.argv[1]).read_text())
    out = pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": W, "height": H}, timezone_id="Asia/Karachi",
                                  device_scale_factor=1)
        page = ctx.new_page()
        web = ctx.new_page()
        framer = ctx.new_page()
        page.goto(VSCODE, wait_until="domcontentloaded")
        page.wait_for_selector(".monaco-workbench", timeout=60000)
        page.wait_for_selector(".explorer-folders-view, .explorer-viewlet", timeout=60000)
        page.wait_for_timeout(4000)
        # close notifications toasts if any
        trust = page.get_by_role("button", name="Yes, I trust the authors")
        if trust.count():
            trust.first.click()
            page.wait_for_timeout(1500)
        page.mouse.click(W // 2, H // 2)
        page.keyboard.press("Escape")
        palette(page, "View: Close All Editors")
        page.keyboard.press("Escape")
        if page.locator(".part.auxiliarybar").count() and page.locator(".part.auxiliarybar").first.is_visible():
            palette(page, "View: Toggle Secondary Side Bar Visibility")
            page.keyboard.press("Escape")
        try:
            run_steps(page, web, framer, steps, out)
        except Exception:
            page.screenshot(path=str(out / "zz_debug.png"))
            raise
        browser.close()


def run_steps(page, web, framer, steps, out):
        for step in steps:
            if "viewport" in step:
                page.set_viewport_size({"width": step["viewport"][0], "height": step["viewport"][1]})
                page.wait_for_timeout(800)
                continue
            print("step", json.dumps(step)[:120], flush=True)
            if "web" in step:
                web.set_viewport_size({"width": step.get("width", 1366), "height": step.get("height", 800)})
                web.goto(step["web"], wait_until="networkidle")
                for act in step.get("actions", []):
                    if "fill" in act:
                        web.fill(act["fill"][0], act["fill"][1])
                    elif "select" in act:
                        web.select_option(act["select"][0], act["select"][1])
                    elif "click" in act:
                        web.click(act["click"])
                    elif "wait" in act:
                        web.wait_for_timeout(act["wait"])
                web.wait_for_timeout(step.get("settle", 1200))
                png = web.screenshot(full_page=step.get("full", False))
                framed(framer, png, step.get("show_url", step["web"]), out / f"{step['shot']}.png")
                continue
            if "open" in step:
                page.keyboard.press("F1")
                page.wait_for_selector(".quick-input-widget input", state="visible")
                page.keyboard.press("Backspace")
                page.keyboard.type(step["open"], delay=5)
                page.wait_for_timeout(1200)
                page.keyboard.press("Enter")
                page.wait_for_timeout(1500)
                if step.get("line"):
                    page.keyboard.press("F1")
                    page.wait_for_selector(".quick-input-widget input", state="visible")
                    page.keyboard.press("Backspace")
                    page.keyboard.type(f":{step['line']}")
                    page.wait_for_timeout(400)
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(600)
            if step.get("terminal"):
                palette(page, "Terminal: Create New Terminal")
                page.wait_for_selector(".xterm-rows", timeout=30000)
                wait_prompt(page, 30)
            if step.get("panel"):
                set_panel(page, step["panel"])
            if step.get("clear"):
                focus_terminal(page)
                page.keyboard.type("clear")
                page.keyboard.press("Enter")
                page.wait_for_timeout(800)
            if "cmd" in step:
                focus_terminal(page)
                page.keyboard.type(step["cmd"], delay=2)
                page.keyboard.press("Enter")
                if step.get("nowait"):
                    page.wait_for_timeout(step.get("settle", 3000))
                else:
                    wait_prompt(page, step.get("timeout", 120))
            if "keys" in step:
                focus_terminal(page)
                page.keyboard.press(step["keys"])
                page.wait_for_timeout(1500)
            if "sleep" in step:
                page.wait_for_timeout(int(step["sleep"] * 1000))
            if "shot" in step:
                page.mouse.move(5, 300)
                page.wait_for_timeout(step.get("settle", 600))
                page.screenshot(path=str(out / f"{step['shot']}.png"))
                print("  OK", step["shot"], flush=True)


if __name__ == "__main__":
    main()
