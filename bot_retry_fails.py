import pandas as pd
from playwright.sync_api import sync_playwright
import time
import os
import csv
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# ================= CONFIGURAÇÕES =================
URL_OCOMON = "http://costalavos.ddns.net:2030/ocomon/login.php"
USUARIO = os.getenv("OCOMON_USER")
SENHA = os.getenv("OCOMON_PASS")
PLANILHA_PATH = "status_report.xlsx"
LOG_PATH = "relatorio_envio_ocomon.csv"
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


def selecionar_com_retry(frame, selector, texto, retries=2):
    """Tenta selecionar uma opção com retentativas se não for encontrada de imediato."""
    for i in range(retries + 1):
        if selecionar_por_texto(frame, selector, texto):
            return True
        if i < retries:
            print(f"    AVISO: Opção '{texto}' não encontrada no campo {selector}. Tentando novamente em 2s... ({i+1}/{retries})")
            time.sleep(2)
    return False


def abrir_chamado(frame, area, tipo, descricao, contato, departamento):
    """Preenche o formulário de abertura de chamado com lógica de resiliência."""

    # Aguardar o formulário carregar
    frame.wait_for_selector("select#idArea", state="visible", timeout=15000)

    # 1. Área Responsável
    selecionar_com_retry(frame, "select#idArea", area)
    
    # AGUARDAR AJAX: O campo de "Tipo de Solicitação" (idProblema) deve carregar opções
    try:
        frame.wait_for_function("""(id) => {
            let sel = document.querySelector(id);
            return sel && sel.options.length > 1;
        }""", "select#idProblema", timeout=12000)
    except:
        pass # Segue e tenta o retry interno do seletor

    # 2. Tipo de Solicitação
    time.sleep(0.5) # Micro-delay para estabilidade AJAX
    if not selecionar_com_retry(frame, "select#idProblema", tipo):
        raise Exception(f"Não foi possível selecionar o Tipo: {tipo}")

    # AGUARDAR AJAX: O campo de "Departamento" (idLocal)
    try:
        frame.wait_for_function("""(id) => {
            let sel = document.querySelector(id);
            return sel && sel.options.length > 1;
        }""", "select#idLocal", timeout=20000)
    except:
        pass

    # 3. Departamento
    time.sleep(0.5)
    if not selecionar_com_retry(frame, "select#idLocal", departamento):
         raise Exception(f"Não foi possível selecionar o Departamento: {departamento}")

    # 4. Contato (Solicitante)
    frame.fill("input#contato", contato)
    frame.fill("input#idTelefone", "111")

    # 5. Descrição (Editor Summernote)
    frame.evaluate("""(text) => {
        let editor = document.querySelector('div.note-editable');
        if (editor) { 
            editor.innerHTML = '<p>' + text + '</p>'; 
            editor.dispatchEvent(new Event('input', {bubbles: true}));
            editor.dispatchEvent(new Event('blur', {bubbles: true}));
        }
        let textarea = document.querySelector('textarea#idDescricao');
        if (textarea) { 
            textarea.value = text;
            textarea.dispatchEvent(new Event('change', {bubbles: true}));
        }
    }""", descricao)

    # 6. Submeter o chamado
    frame.wait_for_selector("button#idSubmit", state="visible", timeout=5000)
    time.sleep(0.8) # Garantia de renderização final
    frame.click("button#idSubmit")
    
    # Aguarda confirmação de submissão (sumiço do botão ou carregamento da próxima tela)
    try:
        frame.wait_for_selector("button#idSubmit", state="hidden", timeout=15000)
    except:
        # Se o botão ainda está lá, pode ser um erro de validação do sistema
        raise Exception("O formulário não foi processado após o clique em Enviar. Verifique os dados.")


def main():
    print(f"Lendo a planilha: {PLANILHA_PATH}")
    try:
        df = pd.read_excel(PLANILHA_PATH)
    except Exception as e:
        print(f"Erro ao ler planilha: {e}")
        return

    print(f"Total de chamados encontrados: {len(df)}")

    # Filtro para rodar apenas as linhas solicitadas (2, 4, 24)
    # Excel 2 -> Index 0, Excel 4 -> Index 2, Excel 24 -> Index 22
    df = df.iloc[[0, 2, 22]]
    print(f"Filtrado para rodar apenas {len(df)} chamados específicos (Linhas 2, 4, 24).")

    sucesso = 0
    erro = 0

    # Inicializar arquivo de Log CSV
    with open(LOG_PATH, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Horário', 'Linha', 'Contato', 'Tipo', 'Status', 'Mensagem'])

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

        for index, row in df.iterrows():
            linha_excel = index + 2
            area = str(row.get("Área Responsável", "")).strip()
            tipo = str(row.get("Tipo de Solicitação", "")).strip()
            descricao = str(row.get("Descrição", "")).strip()
            contato = str(row.get("Contato", "")).strip()
            departamento = str(row.get("Departamento", "")).strip()

            print(f"[{index + 1}/{len(df)}] Chamado: {contato} - {tipo}")
            
            status_envio = "Sucesso"
            msg_envio = "OK"

            try:
                # Navegar até Abrir Chamado
                page.click("#OCOMON")
                page.click("text=Abrir Chamado")

                # Aguarda o Iframe e o campo inicial do formulário aparecerem
                iframe = page.frame(name="iframeMain")
                if iframe is None:
                    raise Exception("iframe 'iframeMain' não encontrado!")
                
                # Aguarda o elemento inicial do formulário dentro do iframe para confirmar carregamento
                iframe.wait_for_selector("select#idArea", state="visible", timeout=15000)

                abrir_chamado(iframe, area, tipo, descricao, contato, departamento)
                sucesso += 1
                print(f"  > OK! Chamado submetido.")

            except Exception as ex:
                erro += 1
                status_envio = "Erro"
                msg_envio = str(ex)
                print(f"  > ERRO: {ex}")
                page.goto(URL_OCOMON.replace("login.php", "index.php"))
                page.wait_for_selector("#OCOMON", timeout=10000)

            # Gravar no LOG
            with open(LOG_PATH, mode='a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), linha_excel, contato, tipo, status_envio, msg_envio])

        print(f"\n{'='*50}")
        print(f"Processamento concluído!")
        print(f"  Sucesso: {sucesso}")
        print(f"  Erros:   {erro}")
        print(f"{'='*50}")
        browser.close()


if __name__ == "__main__":
    main()
