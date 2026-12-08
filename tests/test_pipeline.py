import pytest
import duckdb
import polars as pl
import os
from unittest.mock import patch
from src.extract.extractor import SQLiteExtractor
from src.transform.dimensions import DimensionTransformer
from src.transform.facts import FactTransformer

# Caminho para um DuckDB temporário que só existe durante o teste
TEST_DB_PATH = "data/target/test_pipeline.duckdb"

@pytest.fixture(scope="module")
def run_pipeline():
    """
    Fixture que roda o pipeline completo em um banco temporário.
    É executada uma vez para todos os testes deste arquivo.
    """
    # 1. Remove o banco de teste se ele já existir
    if os.path.exists(TEST_DB_PATH):
        os.remove(TEST_DB_PATH)

    # 2. Executa a extração e transformação com dados reais
    extractor = SQLiteExtractor()
    
    dim_transformer = DimensionTransformer(extractor)
    fact_transformer = FactTransformer(extractor)

    df_tempo = dim_transformer.build_dim_tempo()
    df_filial = dim_transformer.build_dim_filial()
    df_produto = dim_transformer.build_dim_produto()
    df_vendedor = dim_transformer.build_dim_vendedor()
    df_fato = fact_transformer.build_fact()

    # 3. Carrega no DuckDB de teste
    con = duckdb.connect(TEST_DB_PATH)
    
    # Criação das tabelas (mesmo DDL do main.py)
    con.execute("""
        CREATE TABLE tb_dim_tempo (sk_tempo INTEGER, dt DATE, ano SMALLINT, semestre SMALLINT, trimestre SMALLINT, mes SMALLINT, nm_mes VARCHAR, semana_ano SMALLINT, dia_semana SMALLINT, nm_dia_semana VARCHAR, fl_fim_semana BOOLEAN);
        CREATE TABLE tb_dim_filial (sk_filial INTEGER, cd_filial INTEGER, nm_filial VARCHAR, cidade VARCHAR, cd_uf VARCHAR, nm_estado VARCHAR, regiao VARCHAR);
        CREATE TABLE tb_dim_produto (sk_produto INTEGER, cd_produto INTEGER, nm_modelo VARCHAR, nm_marca VARCHAR, tp_veiculo VARCHAR, categoria VARCHAR, ano_modelo SMALLINT);
        CREATE TABLE tb_dim_vendedor (sk_vendedor INTEGER, cd_vendedor INTEGER, nm_vendedor VARCHAR, cd_filial INTEGER, nm_filial VARCHAR, cd_uf VARCHAR, pc_comissao DOUBLE, dt_admissao DATE, dt_vigencia_ini DATE, dt_vigencia_fim DATE, fl_atual BOOLEAN);
        CREATE TABLE tb_fato_vendas (sk_tempo INTEGER, sk_filial INTEGER, sk_vendedor INTEGER, sk_produto INTEGER, nr_venda BIGINT, nr_item BIGINT, qt_vendida BIGINT, vl_bruto DOUBLE, vl_desconto DOUBLE, vl_icms DOUBLE, vl_receita_liquida DOUBLE, vl_custo DOUBLE, vl_lucro_bruto DOUBLE, vl_comissao DOUBLE, vl_lucro_liquido DOUBLE, vl_lucro_alvo DOUBLE, vl_desvio_meta DOUBLE, pc_icms_aplicado DOUBLE, pc_margem_alvo DOUBLE, pc_margem_real DOUBLE, pc_comissao_aplicada DOUBLE);
    """)

    # Insere os dados
    con.register("df_tempo", df_tempo)
    con.execute("INSERT INTO tb_dim_tempo SELECT * FROM df_tempo")
    
    con.register("df_filial", df_filial)
    con.execute("INSERT INTO tb_dim_filial SELECT * FROM df_filial")
    
    con.register("df_produto", df_produto)
    con.execute("INSERT INTO tb_dim_produto SELECT * FROM df_produto")
    
    con.register("df_vendedor", df_vendedor)
    con.execute("INSERT INTO tb_dim_vendedor SELECT * FROM df_vendedor")
    
    df_fato = df_fato.rename({"qt": "qt_vendida"})
    con.register("df_fato", df_fato)
    con.execute("INSERT INTO tb_fato_vendas SELECT * FROM df_fato")
    
    con.close()

    # Retorna o caminho do banco para os testes usarem
    yield TEST_DB_PATH

    # Teardown: Apaga o banco após os testes
    if os.path.exists(TEST_DB_PATH):
        os.remove(TEST_DB_PATH)


def test_volumetria_tabelas(run_pipeline):
    """Verifica se a quantidade de linhas inseridas está correta."""
    con = duckdb.connect(run_pipeline)
    
    # Contagem de registros
    count_tempo = con.execute("SELECT COUNT(*) FROM tb_dim_tempo").fetchone()[0]
    count_filial = con.execute("SELECT COUNT(*) FROM tb_dim_filial").fetchone()[0]
    count_produto = con.execute("SELECT COUNT(*) FROM tb_dim_produto").fetchone()[0]
    count_vendedor = con.execute("SELECT COUNT(*) FROM tb_dim_vendedor").fetchone()[0]
    count_fato = con.execute("SELECT COUNT(*) FROM tb_fato_vendas").fetchone()[0]
    
    con.close()

    # Validações
    assert count_tempo == 365  # Calendário de 1 ano
    assert count_filial == 28  # 2 filiais x 14 estados
    assert count_produto == 500  # 500 modelos
    assert count_vendedor == 392  # 196 vendedores x 2 vigências (SCD2)
    assert count_fato > 380000  # Tabela fato deve ter mais de 380 mil linhas


def test_integridade_referencial(run_pipeline):
    """Verifica se todas as SKs da fato existem nas dimensões."""
    con = duckdb.connect(run_pipeline)
    
    # Verifica se há vendas órfãs (que não têm correspondente nas dimensões)
    orfas_tempo = con.execute("""
        SELECT COUNT(*) FROM tb_fato_vendas f 
        LEFT JOIN tb_dim_tempo t ON f.sk_tempo = t.sk_tempo 
        WHERE t.sk_tempo IS NULL
    """).fetchone()[0]

    orfas_filial = con.execute("""
        SELECT COUNT(*) FROM tb_fato_vendas f 
        LEFT JOIN tb_dim_filial fi ON f.sk_filial = fi.sk_filial 
        WHERE fi.sk_filial IS NULL
    """).fetchone()[0]

    orfas_produto = con.execute("""
        SELECT COUNT(*) FROM tb_fato_vendas f 
        LEFT JOIN tb_dim_produto p ON f.sk_produto = p.sk_produto 
        WHERE p.sk_produto IS NULL
    """).fetchone()[0]

    orfas_vendedor = con.execute("""
        SELECT COUNT(*) FROM tb_fato_vendas f 
        LEFT JOIN tb_dim_vendedor v ON f.sk_vendedor = v.sk_vendedor 
        WHERE v.sk_vendedor IS NULL
    """).fetchone()[0]
    
    con.close()

    # Nenhuma venda pode ficar sem tempo, filial, produto ou vendedor
    assert orfas_tempo == 0, "Existem vendas sem correspondência na Dimensão Tempo"
    assert orfas_filial == 0, "Existem vendas sem correspondência na Dimensão Filial"
    assert orfas_produto == 0, "Existem vendas sem correspondência na Dimensão Produto"
    assert orfas_vendedor == 0, "Existem vendas sem correspondência na Dimensão Vendedor"


def test_soma_lucro(run_pipeline):
    """Verifica se o total de lucro bruto é positivo e coerente."""
    con = duckdb.connect(run_pipeline)
    
    total_lucro = con.execute("SELECT SUM(vl_lucro_bruto) FROM tb_fato_vendas").fetchone()[0]
    
    con.close()

    # O lucro bruto total de 380 mil vendas deve ser positivo
    assert total_lucro > 0, "O lucro bruto total não pode ser negativo"