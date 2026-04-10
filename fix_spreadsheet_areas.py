import pandas as pd
import json
import os

def normalize(text):
    return str(text).strip().lower()

def fix_spreadsheet():
    planilha = 'status_report.xlsx'
    mapa_file = 'mapa_ocomon.json'

    if not os.path.exists(planilha):
        print(f"Erro: Arquivo {planilha} não encontrado.")
        return

    if not os.path.exists(mapa_file):
        print(f"Erro: Arquivo {mapa_file} não encontrado.")
        return

    print(f"Carregando {planilha} e {mapa_file}...")
    df = pd.read_excel(planilha)
    with open(mapa_file, 'r', encoding='utf-8') as f:
        mapa = json.load(f)

    # Inverter o mapa: Tipo -> Area
    tipo_to_area = {}
    for area, tipos in mapa.items():
        for tipo in tipos:
            tipo_norm = normalize(tipo)
            if tipo_norm not in tipo_to_area:
                tipo_to_area[tipo_norm] = area
            else:
                # Se o tipo existe em múltiplas áreas, guardamos como lista ou priorizamos
                if isinstance(tipo_to_area[tipo_norm], list):
                    tipo_to_area[tipo_norm].append(area)
                else:
                    tipo_to_area[tipo_norm] = [tipo_to_area[tipo_norm], area]

    print("Corrigindo áreas baseadas nos tipos...")
    correcoes = 0
    for idx, row in df.iterrows():
        tipo_raw = row.get('Tipo de Solicitação', '')
        tipo_norm = normalize(tipo_raw)
        area_atual = row.get('Área Responsável', '')

        if tipo_norm in tipo_to_area:
            correta = tipo_to_area[tipo_norm]
            
            # Se a área atual já é válida para esse tipo, não mexe
            if isinstance(correta, list):
                if area_atual in correta:
                    continue
                nova_area = correta[0] # Pega a primeira como sugestão
            else:
                if area_atual == correta:
                    continue
                nova_area = correta

            print(f"  Linha {idx+2}: Tipo '{tipo_raw}' -> Trocando Área de '{area_atual}' para '{nova_area}'")
            df.at[idx, 'Área Responsável'] = nova_area
            correcoes += 1

    if correcoes > 0:
        df.to_excel(planilha, index=False)
        print(f"\nSucesso! {correcoes} áreas foram corrigidas no arquivo {planilha}.")
    else:
        print("\nNenhuma correção necessária encontrada.")

if __name__ == "__main__":
    fix_spreadsheet()
