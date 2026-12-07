import sqlite3
import logging
import polars as pl
from src.config.settings import settings

logger = logging.getLogger(__name__)

class SQLiteExtractor:
    def __init__(self, db_path: str = None):
        self.db_path = db_path or settings.sqlite_db_path

    def _get_connection(self) -> sqlite3.Connection:
        """Cria e retorna a conexão com o SQLite."""
        try:
            conn = sqlite3.connect(self.db_path)
            logger.info(f"Conectado ao SQLite: {self.db_path}")
            return conn
        except sqlite3.Error as e:
            logger.error(f"Erro ao conectar no SQLite: {e}")
            raise

    def extract_table(self, query: str) -> pl.DataFrame:
        """
        Executa uma query no SQLite e retorna um DataFrame do Polars.
        """
        with self._get_connection() as conn:
            logger.info("Executando extração de dados...")
            try:
                # O Polars lê a query diretamente da conexão
                df = pl.read_database(query=query, connection=conn)
                logger.info(f"Extração concluída: {df.shape[0]} linhas, {df.shape[1]} colunas.")
                return df
            except Exception as e:
                logger.error(f"Erro ao extrair dados: {e}")
                raise

    # --- Métodos Específicos para cada Tabela ---
    # (Isso mantém as queries organizadas e não espalhadas pelo código)

    def get_estados(self) -> pl.DataFrame:
        return self.extract_table("SELECT * FROM tb_estado")

    def get_filiais(self) -> pl.DataFrame:
        return self.extract_table("SELECT * FROM tb_filial")

    def get_vendedores(self) -> pl.DataFrame:
        return self.extract_table("SELECT * FROM tb_vendedor")

    def get_historico_comissao(self) -> pl.DataFrame:
        return self.extract_table("SELECT * FROM tb_historico_comissao")

    def get_marcas(self) -> pl.DataFrame:
        return self.extract_table("SELECT * FROM tb_marca")

    def get_produtos(self) -> pl.DataFrame:
        return self.extract_table("SELECT * FROM tb_produto")

    def get_vendas(self) -> pl.DataFrame:
        # Aqui filtramos na origem para já não trazer vendas canceladas
        # (A regra de negócio diz que status='C' não entra na fato)
        return self.extract_table("SELECT * FROM tb_venda WHERE status = 'F'")

    def get_itens_venda(self) -> pl.DataFrame:
        return self.extract_table("SELECT * FROM tb_item_venda")

    def get_cfg_margem_produto(self) -> pl.DataFrame:
        return self.extract_table("SELECT * FROM tb_cfg_margem_produto")

    def get_cfg_icms_estado(self) -> pl.DataFrame:
        return self.extract_table("SELECT * FROM tb_cfg_icms_estado")