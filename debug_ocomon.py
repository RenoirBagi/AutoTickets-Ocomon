from playwright.sync_api import sync_playwright
import time

URL = "http://costalavos.ddns.net:2030/ocomon/login.php"

with sync_playwright() as p:
    try:
        browser = p.chromium.launch(channel="chrome", headless=True)
    except:
        browser = p.chromium.launch(channel="msedge", headless=True)

    context = browser.new_context()
    page = context.new_page()
    page.goto(URL)

    page.fill("input#user", "renoir")
    page.fill("input#pass", "cl1989@")
    page.click("button#bt_login")
    page.wait_for_selector("#OCOMON", timeout=10000)
    print("Login OK")

    page.click("#OCOMON")
    time.sleep(0.5)
    page.click("text=Abrir Chamado")
    time.sleep(3)

    iframe = page.frame(name="iframeMain")
    iframe.wait_for_selector("select#idArea", state="attached", timeout=15000)

    # Selecionar "Suporte T.I" na Area para desbloquear os outros campos
    iframe.select_option("select#idArea", label="Suporte T.I")
    time.sleep(2)

    # Listar TODOS os selects do formulário
    selects = iframe.evaluate("""() => {
        let results = [];
        let selects = document.querySelectorAll('select');
        for (let s of selects) {
            let options = [];
            for (let o of s.options) {
                options.push({value: o.value, text: o.text.trim()});
            }
            results.push({
                id: s.id,
                name: s.name,
                className: s.className,
                optionCount: s.options.length,
                options: options.slice(0, 15)  // primeiras 15 opções
            });
        }
        return results;
    }""")

    print("\n=== TODOS OS SELECTS NO FORMULARIO ===")
    for s in selects:
        print(f"\nID: {s['id']}")
        print(f"Name: {s['name']}")
        print(f"Class: {s['className']}")
        print(f"Total opcoes: {s['optionCount']}")
        print(f"Primeiras opcoes:")
        for o in s['options']:
            print(f"  value={o['value']} | text={o['text']}")

    # Listar TODOS os inputs
    inputs = iframe.evaluate("""() => {
        let results = [];
        let inputs = document.querySelectorAll('input[type=text], input[type=hidden], textarea');
        for (let i of inputs) {
            results.push({
                id: i.id,
                name: i.name,
                type: i.type,
                placeholder: i.placeholder || '',
                value: i.value || ''
            });
        }
        return results;
    }""")

    print("\n\n=== TODOS OS INPUTS NO FORMULARIO ===")
    for inp in inputs:
        print(f"  id={inp['id']} | name={inp['name']} | type={inp['type']} | placeholder={inp['placeholder']}")

    browser.close()
