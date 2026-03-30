import pandas as pd
from playwright.sync_api import sync_playwright
import time
import os
from dotenv import load_dotenv

load_dotenv()

# ================= CONFIGURAÇÕES =================
URL_OCOMON = "http://costalavos.ddns.net:2030/ocomon/login.php"
USUARIO = os.getenv("OCOMON_USER")
SENHA = os.getenv("OCOMON_PASS")
PLANILHA_PATH = "status_report_renoir.xlsx"
# =================================================


def selecionar_por_texto(frame, selector, texto):
    """
    Define o valor de um <select> pela label do texto da opção.
    Usa JavaScript para setar diretamente, evitando problemas com Bootstrap-Select.
    """
    result = frame.evaluate("""(args) => {
        let sel = document.querySelector(args.selector);
        if (!sel) return {ok: false, msg: 'Select nao encontrado: ' + args.selector};

        let found = false;
        for (let opt of sel.options) {
            if (opt.text.trim().toLowerCase() === args.texto.toLowerCase()) {
                sel.value = opt.value;
                found = true;
                break;
            }
        }
        if (!found) {
            // Tenta encontrar por conteúdo parcial
            for (let opt of sel.options) {
                if (opt.text.trim().toLowerCase().includes(args.texto.toLowerCase())) {
                    sel.value = opt.value;
                    found = true;
                    break;
                }
            }
        }
        if (!found) {
            let available = Array.from(sel.options).map(o => o.text.trim()).join(', ');
            return {ok: false, msg: 'Opcao nao encontrada: "' + args.texto + '". Disponiveis: ' + available};
        }

        // Dispara evento de change para o sistema reagir
        sel.dispatchEvent(new Event('change', {bubbles: true}));
        
        // Dispara eventos JQuery para o Bootstrap-select e atualizar AJAX
        try {
            if (typeof jQuery !== 'undefined') {
                jQuery(sel).trigger('change');
                if (typeof jQuery(sel).selectpicker === 'function') {
                    jQuery(sel).selectpicker('refresh');
                }
            }
        } catch(e) {}

        return {ok: true, msg: 'Selecionado com sucesso'};
    }""", {"selector": selector, "texto": texto})

    if not result["ok"]:
        print(f"    AVISO: {result['msg']}")
    return result["ok"]


def abrir_chamado(frame, area, tipo, descricao, contato, departamento):
    """Preenche o formulário de abertura de chamado dentro do iframe."""

    # Aguardar o formulário carregar
    frame.wait_for_selector("select#idArea", state="attached", timeout=15000)

    # 1. Área Responsável
    selecionar_por_texto(frame, "select#idArea", area)
    time.sleep(1.5)  # Aguarda a página reagir e carregar Tipo de Solicitação

    # 2. Tipo de Solicitação (carrega dinamicamente após selecionar área)
    frame.wait_for_selector("select#idProblema", state="attached", timeout=10000)
    selecionar_por_texto(frame, "select#idProblema", tipo)
    time.sleep(0.5)

    # 3. Departamento
    frame.wait_for_selector("select#idLocal", state="attached", timeout=10000)
    selecionar_por_texto(frame, "select#idLocal", departamento)
    time.sleep(0.5)

    # 4. Contato (Solicitante)
    frame.fill("input#contato", contato)

    # 4.1 Telefone (fixo: 111)
    frame.fill("input#idTelefone", "111")

    # 5. Descrição (Editor Summernote + textarea oculto)
    # O Summernote usa um div.note-editable para exibição, mas o formulário envia o textarea#idDescricao
    # Precisamos preencher AMBOS para a validação funcionar
    frame.evaluate("""(text) => {
        // Preencher o editor visual
        let editor = document.querySelector('div.note-editable');
        if (editor) { editor.innerHTML = '<p>' + text + '</p>'; }
        // Sincronizar com o textarea oculto que o formulário realmente envia
        let textarea = document.querySelector('textarea#idDescricao');
        if (textarea) { textarea.value = text; }
        // Disparar evento para o Summernote reconhecer a mudança
        if (editor) { editor.dispatchEvent(new Event('input', {bubbles: true})); }
    }""", descricao)

    # 6. Submeter o chamado
    time.sleep(6)
    #frame.click("button#idSubmit")
    time.sleep(1.5)


def main():
    print(f"Lendo a planilha: {PLANILHA_PATH}")
    try:
        df = pd.read_excel(PLANILHA_PATH)
    except Exception as e:
        print(f"Erro ao ler planilha: {e}")
        return

    print(f"Total de chamados encontrados: {len(df)}")

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="chrome", headless=False)
        except Exception:
            browser = p.chromium.launch(channel="msedge", headless=False)

        context = browser.new_context(viewport={"width": 1366, "height": 768})
        page = context.new_page()

        print("Acessando o sistema Ocomon...")
        page.goto(URL_OCOMON)

        # Login
        page.fill("input#user", USUARIO)
        page.fill("input#pass", SENHA)
        page.click("button#bt_login")
        page.wait_for_selector("#OCOMON", timeout=10000)
        print("Login realizado com sucesso!\n")

        sucesso = 0
        erro = 0

        for index, row in df.iterrows():
            area = str(row.get("Área Responsável", "")).strip()
            tipo = str(row.get("Tipo de Solicitação", "")).strip()
            descricao = str(row.get("Descrição", "")).strip()
            contato = str(row.get("Contato", "")).strip()
            departamento = str(row.get("Departamento", "")).strip()

            print(f"[{index + 1}/{len(df)}] Chamado: {contato} - {tipo}")

            try:
                # Navegar até Abrir Chamado
                page.click("#OCOMON")
                time.sleep(0.5)
                page.click("text=Abrir Chamado")
                time.sleep(2)

                iframe = page.frame(name="iframeMain")
                if iframe is None:
                    print("  > ERRO: iframe 'iframeMain' não encontrado!")
                    erro += 1
                    continue

                abrir_chamado(iframe, area, tipo, descricao, contato, departamento)
                sucesso += 1
                print(f"  > OK! (Submissão comentada por segurança)")

            except Exception as ex:
                erro += 1
                print(f"  > ERRO: {ex}")
                page.goto(URL_OCOMON.replace("login.php", "index.php"))
                page.wait_for_selector("#OCOMON", timeout=10000)

        print(f"\n{'='*50}")
        print(f"Processamento concluído!")
        print(f"  Sucesso: {sucesso}")
        print(f"  Erros:   {erro}")
        print(f"{'='*50}")
        browser.close()


if __name__ == "__main__":
    main()
