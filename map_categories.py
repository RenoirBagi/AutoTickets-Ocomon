from playwright.sync_api import sync_playwright
import time
import json
import os
from dotenv import load_dotenv

load_dotenv()

URL_OCOMON = "http://costalavos.ddns.net:2030/ocomon/login.php"
USUARIO = os.getenv("OCOMON_USER")
SENHA = os.getenv("OCOMON_PASS")

def map_ocomon():
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="chrome", headless=True)
        except Exception:
            browser = p.chromium.launch(channel="msedge", headless=True)
            
        context = browser.new_context()
        page = context.new_page()
        page.goto(URL_OCOMON)

        page.fill("input#user", USUARIO)
        page.fill("input#pass", SENHA)
        page.click("button#bt_login")
        page.wait_for_selector("#OCOMON", timeout=10000)
        
        page.click("#OCOMON")
        time.sleep(0.5)
        page.click("text=Abrir Chamado")
        time.sleep(3)

        iframe = page.frame(name="iframeMain")
        iframe.wait_for_selector("select#idArea", state="attached", timeout=15000)

        # Get all Area options
        areas = iframe.evaluate("""() => {
            let sel = document.querySelector('select#idArea');
            let opts = [];
            for (let i=1; i<sel.options.length; i++) { // skip first
                opts.push({value: sel.options[i].value, text: sel.options[i].text.trim()});
            }
            return opts;
        }""")

        mapping = {}

        for area in areas:
            # Select the area using javascript + jquery
            iframe.evaluate("""(val) => {
                let sel = document.querySelector('select#idArea');
                sel.value = val;
                sel.dispatchEvent(new Event('change', {bubbles: true}));
                if (typeof jQuery !== 'undefined') {
                    jQuery(sel).trigger('change');
                    if (typeof jQuery(sel).selectpicker === 'function') {
                        jQuery(sel).selectpicker('refresh');
                    }
                }
            }""", area['value'])
            
            time.sleep(2) # Wait for AJAX

            # Get problema options
            problemas = iframe.evaluate("""() => {
                let sel = document.querySelector('select#idProblema');
                let opts = [];
                for (let i=1; i<sel.options.length; i++) { // skip first empty
                    if (sel.options[i].text.trim() !== "Tipo de Solicitação" && sel.options[i].text.trim() !== "") {
                        opts.push(sel.options[i].text.trim());
                    }
                }
                return opts;
            }""")
            
            mapping[area['text']] = problemas
            print(f"Area: {area['text']}")
            for p in problemas:
                print(f"  - {p}")
            print()

        browser.close()
        
        with open("mapa_ocomon.json", "w", encoding="utf-8") as f:
            json.dump(mapping, f, ensure_ascii=False, indent=4)

if __name__ == "__main__":
    map_ocomon()
