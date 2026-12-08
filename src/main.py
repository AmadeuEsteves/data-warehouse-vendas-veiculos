import logging
import time
import duckdb
import polars as pl
from src.extract.extractor import SQLiteExtractor
from src.transform.facts import FactTransformer
from src.transform.dimensions import DimensionTransformer

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

DUCKDB_PATH = "data/target/revenda_dw.duckdb"

def create_duckdb_schema(con: duckdb.DuckDBPyConnection):
    """Cria as tabelas no DuckDB (DDL que você anexou)."""
    logging.info("Criando schema no DuckDB...")
    con.execute("""
        CREATE TABLE IF NOT EXISTS tb_dim_tempo (
            sk_tempo INTEGER PRIMARY KEY, dt DATE NOT NULL, ano SMALLINT, semestre SMALLINT,
            trimestre SMALLINT, mes SMALLINT, nm_mes VARCHAR, semana_ano SMALLINT,
            dia_semana SMALLINT, nm_dia_semana VARCHAR, fl_fim_semana BOOLEAN
        );
        CREATE TABLE IF NOT EXISTS tb_dim_filial (
            sk_filial INTEGER PRIMARY KEY, cd_filial INTEGER NOT NULL UNIQUE, nm_filial VARCHAR,
            cidade VARCHAR, cd_uf VARCHAR(2), nm_estado VARCHAR, regiao VARCHAR(2)
        );
        CREATE TABLE IF NOT EXISTS tb_dim_vendedor (
            sk_vendedor INTEGER PRIMARY KEY, cd_vendedor INTEGER NOT NULL, nm_vendedor VARCHAR,
            cd_filial INTEGER, nm_filial VARCHAR, cd_uf VARCHAR(2), pc_comissao DECIMAL(5,2),
            dt_admissao DATE, dt_ini_vigencia DATE NOT NULL, dt_fim_vigencia DATE NOT NULL, fl_atual BOOLEAN NOT NULL
        );
        CREATE TABLE IF NOT EXISTS tb_dim_produto (
            sk_produto INTEGER PRIMARY KEY, cd_produto INTEGER NOT NULL UNIQUE, nm_modelo VARCHAR,
            nm_marca VARCHAR, tp_veiculo VARCHAR(1), categoria VARCHAR, ano_modelo SMALLINT
        );
        CREATE TABLE IF NOT EXISTS tb_fato_vendas (
            sk_tempo INTEGER NOT NULL, sk_filial INTEGER NOT NULL, sk_vendedor INTEGER NOT NULL,
            sk_produto INTEGER NOT NULL, nr_venda BIGINT NOT NULL, nr_item SMALLINT NOT NULL,
            qt_vendida INTEGER, vl_bruto DECIMAL(14,2), vl_desconto DECIMAL(14,2),
            vl_icms DECIMAL(14,2), vl_receita_liquida DECIMAL(14,2), vl_custo DECIMAL(14,2),
            vl_lucro_bruto DECIMAL(14,2), vl_comissao DECIMAL(14,2), vl_lucro_liquido DECIMAL(14,2),
            vl_lucro_alvo DECIMAL(14,2), vl_desvio_meta DECIMAL(14,2), pc_icms_aplicado DECIMAL(9,2),
            pc_margem_alvo DECIMAL(9,2), pc_margem_real DECIMAL(9,2)
        );
    """)

def main():
    start_time = time.time()
    logging.info("=== Iniciando Pipeline ETL ===")

    # 1. Instancia Extrator
    extractor = SQLiteExtractor()

    # 2. Transformações
    dim_transformer = DimensionTransformer(extractor)
    fact_transformer = FactTransformer(extractor)

    logging.info("Iniciando processamento das dimensões...")
    df_tempo = dim_transformer.build_dim_tempo()
    df_filial = dim_transformer.build_dim_filial()
    df_produto = dim_transformer.build_dim_produto()
    df_vendedor = dim_transformer.build_dim_vendedor()

    logging.info("Iniciando processamento da tabela fato...")
    df_fato = fact_transformer.build_fact()

    # 3. Carga no DuckDB
    logging.info(f"Conectando ao DuckDB em {DUCKDB_PATH}...")
    # O DuckDB cria o arquivo automaticamente se não existir
    con = duckdb.connect(DUCKDB_PATH)
    
    create_duckdb_schema(con)

    logging.info("Carregando Dimensões...")
    # O truque do Polars com DuckDB: registrar o DataFrame e fazer um INSERT INTO
    con.register("view_tempo", df_tempo)
    con.execute("INSERT INTO tb_dim_tempo SELECT * FROM view_tempo")
    
    con.register("view_filial", df_filial)
    con.execute("INSERT INTO tb_dim_filial SELECT * FROM view_filial")

    con.register("view_produto", df_produto)
    con.execute("INSERT INTO tb_dim_produto SELECT * FROM view_produto")

    con.register("view_vendedor", df_vendedor)
    con.execute("INSERT INTO tb_dim_vendedor SELECT * FROM view_vendedor")

    logging.info("Carregando Tabela Fato...")
    # A Fato tem nomes de colunas diferentes do DDL, então fazemos um mapeamento simples
    # Nota: o DDL usa 'qt_vendida' e a fato gerou 'qt'
    df_fato = df_fato.rename({"qt": "qt_vendida"})
    con.register("view_fato", df_fato)
    con.execute("INSERT INTO tb_fato_vendas SELECT * FROM view_fato")

    con.close()

    elapsed = time.time() - start_time
    logging.info(f"=== Pipeline finalizado com sucesso em {elapsed:.2f} segundos! ===")

if __name__ == "__main__":
    main()