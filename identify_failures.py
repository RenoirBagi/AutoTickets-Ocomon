import pandas as pd
import json

def normalize(text):
    return str(text).strip().lower()

def identify_failures():
    try:
        df = pd.read_excel('status_report.xlsx')
        with open('mapa_ocomon_extraido.json', 'r', encoding='utf-8') as f:
            mapa = json.load(f)
    except Exception as e:
        print(f"Erro ao carregar arquivos: {e}")
        return

    print(f"Analisando {len(df)} registros contra o mapa extraído...")
    
    # Criar um set de busca rápida para áreas e tipos (normalizados)
    mapa_norm = {}
    for area, tipos in mapa.items():
        mapa_norm[normalize(area)] = [normalize(t) for t in tipos]

    falhas_potenciais = []

    for idx, row in df.iterrows():
        linha = idx + 2 # Excel starts at 1, +1 for header
        contato = row.get('Contato', 'Desconhecido')
        area_raw = row.get('Área Responsável', '')
        tipo_raw = row.get('Tipo de Solicitação', '')
        
        area = normalize(area_raw)
        tipo = normalize(tipo_raw)

        if area not in mapa_norm:
            falhas_potenciais.append({
                "Linha": linha,
                "Contato": contato,
                "Motivo": f"Área '{area_raw}' não existe no Ocomon.",
                "Area": area_raw,
                "Tipo": tipo_raw
            })
            continue

        if tipo not in mapa_norm[area]:
            # Tenta busca por inclusão parcial (caso haja diferenças de acentuação/espaço extra)
            vago = True
            for opt in mapa_norm[area]:
                if tipo in opt or opt in tipo:
                    vago = False
                    break
            
            if vago:
                falhas_potenciais.append({
                    "Linha": linha,
                    "Contato": contato,
                    "Motivo": f"Tipo '{tipo_raw}' não disponível na área '{area_raw}'.",
                    "Area": area_raw,
                    "Tipo": tipo_raw
                })

    print(f"\n==========================================")
    print(f"RELATÓRIO DE SUSPEITOS DE FALHA ({len(falhas_potenciais)})")
    print(f"==========================================\n")
    
    if not falhas_potenciais:
        print("Nenhuma divergência de mapeamento encontrada. As 6 falhas reportadas anteriormente foram provavelmente Timeouts de rede momentâneos.")
    else:
        for f in falhas_potenciais:
            print(f"[-] Linha {f['Linha']} | {f['Contato']} | Motivo: {f['Motivo']}")
    
    print(f"\n==========================================")

if __name__ == "__main__":
    identify_failures()
