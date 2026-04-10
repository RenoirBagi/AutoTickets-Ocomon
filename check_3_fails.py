import pandas as pd
import json

def check_3_fails():
    df = pd.read_excel('status_report.xlsx')
    with open('mapa_ocomon_extraido.json', 'r', encoding='utf-8') as f:
        mapa = json.load(f)
    
    indices = [0, 2, 22] # Rows 2, 4, 24
    for i in indices:
        row = df.iloc[i]
        area = str(row.get('Área Responsável')).strip()
        tipo = str(row.get('Tipo de Solicitação')).strip()
        dep = str(row.get('Departamento')).strip()
        print(f"Linha {i+2}: Área='{area}', Tipo='{tipo}', Dep='{dep}'")
        if area in mapa:
            print(f"  Tipos Disponíveis no Mapa: {mapa[area]}")
            if tipo not in mapa[area]:
               print(f"  [X] ALERTA: Tipo '{tipo}' NÃO encontrado no mapa para a Área '{area}'")
        else:
            print(f"  [X] ALERTA: Área '{area}' NÃO encontrada no mapa!")

if __name__ == "__main__":
    check_3_fails()
