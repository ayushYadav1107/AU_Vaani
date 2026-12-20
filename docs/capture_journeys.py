from playwright.sync_api import sync_playwright
import os, sys; BASE=sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"; OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)), "screenshots", "12_journey_")
CSS = """.msg{font-size:21px !important;max-width:94% !important;line-height:1.4 !important}
.msg .who{font-size:13px !important}.sysline{font-size:15px !important}
.transfer-card{font-size:18px !important}.transfer-card dl{grid-template-columns:120px 1fr !important}
.transcript{gap:10px !important;padding:4px}"""
def run(page, idx, steps, keep):
    page.goto(BASE + "/call?tour=0"); page.wait_for_selector(f'[data-caller="{idx}"]')
    page.add_style_tag(content=CSS)
    page.click(f'[data-caller="{idx}"]'); page.uncheck("#ttsToggle"); page.click("#callBtn"); page.wait_for_timeout(500)
    cif = page.locator("#callerHint b").first.inner_text()
    for kind, val in steps:
        if kind == "say":
            page.fill("#textIn", val); page.click("#sendBtn")
        else:
            for d in cif: page.click(f'#keys button[data-k="{d}"]')
            page.click('#keys button[data-k="Send"]')
        page.wait_for_timeout(600)
    page.wait_for_timeout(1500)  # let the card effect finish
    items = page.locator("#transcript > *")
    n = items.count()
    for i in range(n):
        if i not in keep(n):
            items.nth(i).evaluate("e => e.style.display='none'")
    page.wait_for_timeout(200)
    return page.locator("#transcript")
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1500, "height": 1700}, device_scale_factor=2)
    pg.request.post(BASE + "/api/admin/reset?clear_audit=true")
    # children: 0 sysline incoming, 1 greeting, then turns
    run(pg, 2, [("say","Zero balance account kaunsa hai?")], lambda n: {n-2, n-1}).screenshot(path=OUT+"1.png")
    run(pg, 0, [("say","Mera next EMI kab hai, kitna hai?"),("key",None)], lambda n: {2, n-1}).screenshot(path=OUT+"2.png")
    pg.request.post(BASE + "/api/admin/reset")
    run(pg, 0, [("say","Debit card ka ATM use band karo."),("key",None),("say","Haan, kar do")], lambda n: {2, n-4, n-3, n-2, n-1}).screenshot(path=OUT+"3.png")
    run(pg, 4, [("say","Galat debit hua hai, complaint karni hai.")], lambda n: {2, 3, 4}).screenshot(path=OUT+"4.png")
    b.close()
