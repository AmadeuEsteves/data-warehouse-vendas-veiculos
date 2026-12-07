import sqlite3
import random
from datetime import datetime, timedelta
import os

# Configurações do "Caos"
DB_PATH = "data/source/revenda.db"
TOTAL_VENDAS = 200_000

# Dados de Estados com Pesos Regionais
# Ordem de peso: SE (50%), S (25%), NE (15%), CO (10%)
ESTADOS = [
    # SUDESTE (Peso 50%)
    ("SP", "São Paulo", "SE", 20), ("RJ", "Rio de Janeiro", "SE", 15), 
    ("MG", "Minas Gerais", "SE", 10), ("ES", "Espírito Santo", "SE", 5),
    # SUL (Peso 25%)
    ("PR", "Paraná", "S", 10), ("SC", "Santa Catarina", "S", 7), 
    ("RS", "Rio Grande do Sul", "S", 8),
    # NORDESTE (Peso 15%)
    ("BA", "Bahia", "NE", 6), ("PE", "Pernambuco", "NE", 5), 
    ("CE", "Ceará", "NE", 4),
    # CENTRO-OESTE (Peso 10%)
    ("DF", "Distrito Federal", "CO", 4), ("GO", "Goiás", "CO", 3), 
    ("MT", "Mato Grosso", "CO", 2), ("MS", "Mato Grosso do Sul", "CO", 1)
]

CAPITAIS = {
    "SP": "São Paulo", "RJ": "Rio de Janeiro", "MG": "Belo Horizonte", "ES": "Vitória",
    "PR": "Curitiba", "SC": "Florianópolis", "RS": "Porto Alegre", "BA": "Salvador",
    "PE": "Recife", "CE": "Fortaleza", "DF": "Brasília", "GO": "Goiânia",
    "MT": "Cuiabá", "MS": "Campo Grande"
}

MARCAS = [("Toyota",), ("Honda",), ("Volkswagen",), ("Chevrolet",), ("Fiat",), ("Hyundai",), ("Yamaha",), ("Honda Motos",)]
CATEGORIAS = ["SUV", "Sedan", "Hatch", "Picape", "Moto Esportiva", "Moto Street"]

def criar_tabelas(cursor):
    cursor.executescript("""
        PRAGMA foreign_keys = ON;
        CREATE TABLE IF NOT EXISTS tb_estado (cd_uf TEXT PRIMARY KEY, nm_estado TEXT, regiao TEXT);
        CREATE TABLE IF NOT EXISTS tb_filial (cd_filial INTEGER PRIMARY KEY, nm_filial TEXT, cd_uf TEXT, cidade TEXT, dt_abertura TEXT, ativo INTEGER);
        CREATE TABLE IF NOT EXISTS tb_vendedor (cd_vendedor INTEGER PRIMARY KEY, nm_vendedor TEXT, cd_filial INTEGER, dt_admissao TEXT, pc_comissao REAL, ativo INTEGER);
        CREATE TABLE IF NOT EXISTS tb_historico_comissao (cd_vendedor INTEGER, dt_vigencia_ini TEXT, dt_vigencia_fim TEXT, pc_comissao REAL, PRIMARY KEY (cd_vendedor, dt_vigencia_ini));
        CREATE TABLE IF NOT EXISTS tb_marca (cd_marca INTEGER PRIMARY KEY, nm_marca TEXT);
        CREATE TABLE IF NOT EXISTS tb_produto (cd_produto INTEGER PRIMARY KEY, cd_marca INTEGER, nm_modelo TEXT, tp_veiculo TEXT, categoria TEXT, ano_modelo INTEGER, vl_custo_aquisicao REAL, ativo INTEGER);
        CREATE TABLE IF NOT EXISTS tb_venda (nr_venda INTEGER PRIMARY KEY, dt_venda TEXT, cd_filial INTEGER, cd_vendedor INTEGER, forma_pagto TEXT, status TEXT);
        CREATE TABLE IF NOT EXISTS tb_item_venda (nr_venda INTEGER, nr_item INTEGER, cd_produto INTEGER, qt INTEGER, vl_unitario REAL, vl_desconto REAL, PRIMARY KEY (nr_venda, nr_item));
        CREATE TABLE IF NOT EXISTS tb_cfg_margem_produto (cd_produto INTEGER, dt_vigencia_ini TEXT, dt_vigencia_fim TEXT, pc_margem_alvo REAL, PRIMARY KEY (cd_produto, dt_vigencia_ini));
        CREATE TABLE IF NOT EXISTS tb_cfg_icms_estado (cd_uf TEXT, dt_vigencia_ini TEXT, dt_vigencia_fim TEXT, pc_icms REAL, PRIMARY KEY (cd_uf, dt_vigencia_ini));
    """)

def popular_dados(conn, cursor):
    # 1. Estados e Filiais
    cursor.executemany("INSERT INTO tb_estado VALUES (?, ?, ?)", [(uf, nome, reg) for uf, nome, reg, _ in ESTADOS])
    
    filiais = []
    # Guardaremos os pesos das filiais para usar no sorteio de vendas
    pesos_filiais = [] 
    
    for i, (uf, _, _, peso_estado) in enumerate(ESTADOS, start=1):
        for j in range(1, 3): # 2 filiais por estado
            cd_filial = len(filiais) + 1
            filiais.append((cd_filial, f"Filial {CAPITAIS[uf]} {j}", uf, CAPITAIS[uf], "2020-01-01", 1))
            # O peso da filial é o peso do estado dividido pelas 2 filiais
            pesos_filiais.append(peso_estado / 2) 
            
    cursor.executemany("INSERT INTO tb_filial VALUES (?, ?, ?, ?, ?, ?)", filiais)

    # 2. Vendedores e Histórico (200 vendedores - 7 por filial + ajustes)
    vendedores = []
    historico_comissoes = []
    id_vendedor = 1
    
    for cd_filial, _, _, _, _, _ in filiais:
        qtd_vendedores_na_filial = 7 if id_vendedor <= 196 else (200 - id_vendedor + 1)
        
        for _ in range(qtd_vendedores_na_filial):
            if id_vendedor > 200: break
            
            dt_admissao = "2022-01-01"
            pc_comissao_atual = round(random.uniform(1.0, 5.0), 2)
            vendedores.append((id_vendedor, f"Vendedor {id_vendedor}", cd_filial, dt_admissao, pc_comissao_atual, 1))
            
            # Histórico: Comissão menor no 1º semestre, maior no 2º
            pc_antigo = round(pc_comissao_atual - random.uniform(0.5, 1.5), 2)
            historico_comissoes.append((id_vendedor, "2023-01-01", "2023-06-30", pc_antigo))
            historico_comissoes.append((id_vendedor, "2023-07-01", "9999-12-31", pc_comissao_atual))
            
            id_vendedor += 1
        if id_vendedor > 200: break

    cursor.executemany("INSERT INTO tb_vendedor VALUES (?, ?, ?, ?, ?, ?)", vendedores)
    cursor.executemany("INSERT INTO tb_historico_comissao VALUES (?, ?, ?, ?)", historico_comissoes)

    # 3. Marcas e Produtos
    marcas = [(i, m[0]) for i, m in enumerate(MARCAS, start=1)]
    cursor.executemany("INSERT INTO tb_marca VALUES (?, ?)", marcas)
    
    produtos = []
    cfg_margem = []
    for i in range(1, 501): 
        cd_marca = random.choice(marcas)[0]
        tp = "C" if cd_marca <= 6 else "M"
        custo = round(random.uniform(30000, 250000), 2) if tp == "C" else round(random.uniform(5000, 30000), 2)
        produtos.append((i, cd_marca, f"Modelo {i}", tp, random.choice(CATEGORIAS), random.randint(2020, 2024), custo, 1))
        
        margem_base = round(random.uniform(10.0, 25.0), 2)
        cfg_margem.append((i, "2023-01-01", "2023-06-30", margem_base))
        cfg_margem.append((i, "2023-07-01", "2023-12-31", margem_base + 2.0)) 

    cursor.executemany("INSERT INTO tb_produto VALUES (?, ?, ?, ?, ?, ?, ?, ?)", produtos)
    cursor.executemany("INSERT INTO tb_cfg_margem_produto VALUES (?, ?, ?, ?)", cfg_margem)

    # 4. ICMS por Estado (Muda no meio do ano)
    cfg_icms = []
    for uf, _, _, _ in ESTADOS:
        icms_base = round(random.uniform(12.0, 18.0), 2)
        cfg_icms.append((uf, "2023-01-01", "2023-06-30", icms_base))
        cfg_icms.append((uf, "2023-07-01", "2023-12-31", icms_base + 1.0)) 
    cursor.executemany("INSERT INTO tb_cfg_icms_estado VALUES (?, ?, ?, ?)", cfg_icms)

    # 5. Vendas (Usando os pesos regionais)
    vendas = []
    itens = []
    base_date = datetime(2023, 1, 1)
    
    print("Gerando 200.000 vendas com pesos regionais...")
    for i in range(1, TOTAL_VENDAS + 1):
        dias_aleatorios = random.randint(0, 364)
        dt_venda = (base_date + timedelta(days=dias_aleatorios)).strftime("%Y-%m-%d")
        
        # Sorteia a filial baseada no peso da região
        filial_sorteada = random.choices(filiais, weights=pesos_filiais, k=1)[0]
        cd_filial = filial_sorteada[0]
        
        # Sorteia um vendedor que pertença a essa filial (para manter a coerência)
        vendedor_sorteado = random.choice([v for v in vendedores if v[2] == cd_filial])
        cd_vendedor = vendedor_sorteado[0]
        
        status = "C" if random.random() < 0.05 else "F"
        
        vendas.append((i, dt_venda, cd_filial, cd_vendedor, random.choice(["Cartão", "Financiamento", "PIX"]), status))
        
        for j in range(1, random.randint(2, 4)):
            cd_produto = random.randint(1, 500)
            custo = next(p[6] for p in produtos if p[0] == cd_produto)
            vl_unitario = round(custo * random.uniform(1.1, 1.4), 2)
            vl_desconto = round(vl_unitario * random.uniform(0.0, 0.05), 2) if random.random() > 0.5 else 0.0
            
            itens.append((i, j, cd_produto, 1, vl_unitario, vl_desconto))

        if i % 20000 == 0:
            cursor.executemany("INSERT INTO tb_venda VALUES (?, ?, ?, ?, ?, ?)", vendas)
            cursor.executemany("INSERT INTO tb_item_venda VALUES (?, ?, ?, ?, ?, ?)", itens)
            conn.commit()
            vendas.clear()
            itens.clear()
            print(f"Progresso: {i} vendas...")

    if vendas:
        cursor.executemany("INSERT INTO tb_venda VALUES (?, ?, ?, ?, ?, ?)", vendas)
        cursor.executemany("INSERT INTO tb_item_venda VALUES (?, ?, ?, ?, ?, ?)", itens)
        conn.commit()

if __name__ == "__main__":
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print("Banco antigo removido.")

    print("Iniciando a geração do caos (seed)...")
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        criar_tabelas(cursor)
        popular_dados(conn, cursor)
    
    print(f"Sucesso! Banco criado em {DB_PATH} com {TOTAL_VENDAS} vendas.")