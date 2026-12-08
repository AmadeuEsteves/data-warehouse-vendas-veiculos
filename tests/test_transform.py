import pytest
import polars as pl
from datetime import date
from src.transform.facts import FactTransformer

# Criamos uma classe Mock (falsa) para simular o Extrator
# Assim não precisamos do banco SQLite real para testar a matemática.
class MockExtractor:
    def get_vendas(self):
        # Venda 1: Data no 1º Semestre (15/03/2023)
        # Venda 2: Data no 2º Semestre (15/08/2023)
        return pl.DataFrame({
            "nr_venda": [1, 2],
            "dt_venda": ["2023-03-15", "2023-08-15"],
            "cd_filial": [10, 10],
            "cd_vendedor": [100, 100],
            "forma_pagto": ["PIX", "PIX"],
            "status": ["F", "F"]
        })

    def get_itens_venda(self):
        return pl.DataFrame({
            "nr_venda": [1, 2],
            "nr_item": [1, 1],
            "cd_produto": [500, 500],
            "qt": [1, 1],
            "vl_unitario": [100000.0, 100000.0],
            "vl_desconto": [0.0, 0.0]
        })

    def get_filiais(self):
        return pl.DataFrame({
            "cd_filial": [10],
            "cd_uf": ["SP"]
        })

    def get_produtos(self):
        return pl.DataFrame({
            "cd_produto": [500],
            "vl_custo_aquisicao": [80000.0]
        })

    def get_cfg_icms_estado(self):
        # ICMS muda no meio do ano: 18% no 1º semestre, 20% no 2º
        return pl.DataFrame({
            "cd_uf": ["SP", "SP"],
            "dt_vigencia_ini": ["2023-01-01", "2023-07-01"],
            "dt_vigencia_fim": ["2023-06-30", "9999-12-31"],
            "pc_icms": [18.0, 20.0]
        })

    def get_cfg_margem_produto(self):
        # Margem muda: 10% no 1º semestre, 15% no 2º
        return pl.DataFrame({
            "cd_produto": [500, 500],
            "dt_vigencia_ini": ["2023-01-01", "2023-07-01"],
            "dt_vigencia_fim": ["2023-06-30", "9999-12-31"],
            "pc_margem_alvo": [10.0, 15.0]
        })

    def get_historico_comissao(self):
        # Comissão muda: 2% no 1º semestre, 5% no 2º
        return pl.DataFrame({
            "cd_vendedor": [100, 100],
            "dt_vigencia_ini": ["2023-01-01", "2023-07-01"],
            "dt_vigencia_fim": ["2023-06-30", "9999-12-31"],
            "pc_comissao": [2.0, 5.0]
        })


def test_vigencia_temporal():
    """
    Testa se o Polars está pegando as regras corretas baseado na data da venda.
    """
    extractor = MockExtractor()
    transformer = FactTransformer(extractor)
    
    # Executa a construção da fato
    df_fato = transformer.build_fact().sort("nr_venda")
    
    # --- Validações da Venda 1 (15/03/2023 - 1º Semestre) ---
    venda_1 = df_fato.filter(pl.col("nr_venda") == 1)
    assert venda_1["pc_icms_aplicado"][0] == 18.0
    assert venda_1["pc_margem_alvo"][0] == 10.0
    assert venda_1["pc_comissao_aplicada"][0] == 2.0
    
    # --- Validações da Venda 2 (15/08/2023 - 2º Semestre) ---
    venda_2 = df_fato.filter(pl.col("nr_venda") == 2)
    assert venda_2["pc_icms_aplicado"][0] == 20.0
    assert venda_2["pc_margem_alvo"][0] == 15.0
    assert venda_2["pc_comissao_aplicada"][0] == 5.0


def test_calculos_financeiros():
    """
    Testa se a matemática (Lucro, Receita, Desvio) está correta.
    Vamos usar a Venda 1 (1º Semestre):
    - Bruto: 100.000
    - ICMS (18%): 18.000
    - Receita Líquida: 82.000
    - Custo: 80.000
    - Lucro Bruto: 2.000
    - Comissão (2% de 100k): 2.000
    - Lucro Líquido: 0
    - Lucro Alvo (10% de 80k): 8.000
    - Desvio: 2.000 - 8.000 = -6.000
    """
    extractor = MockExtractor()
    transformer = FactTransformer(extractor)
    df_fato = transformer.build_fact().sort("nr_venda")
    
    venda_1 = df_fato.filter(pl.col("nr_venda") == 1)
    
    assert venda_1["vl_bruto"][0] == 100000.0
    assert venda_1["vl_icms"][0] == 18000.0
    assert venda_1["vl_receita_liquida"][0] == 82000.0
    assert venda_1["vl_lucro_bruto"][0] == 2000.0
    assert venda_1["vl_comissao"][0] == 2000.0
    assert venda_1["vl_lucro_liquido"][0] == 0.0
    assert venda_1["vl_lucro_alvo"][0] == 8000.0
    assert venda_1["vl_desvio_meta"][0] == -6000.0