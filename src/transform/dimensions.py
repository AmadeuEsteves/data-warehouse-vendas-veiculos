import polars as pl
import logging
from src.extract.extractor import SQLiteExtractor

logger = logging.getLogger(__name__)

class DimensionTransformer:
    def __init__(self, extractor: SQLiteExtractor):
        self.extractor = extractor

    def build_dim_tempo(self) -> pl.DataFrame:
        logger.info("Construindo Dimensão Tempo...")
        # Descobre o intervalo de datas das vendas
        df_vendas = self.extractor.get_vendas()
        min_date = df_vendas.select(pl.col("dt_venda").min()).item()
        max_date = df_vendas.select(pl.col("dt_venda").max()).item()

        # Gera o calendário usando a função date_range do Polars
        df_tempo = pl.date_range(
            start=pl.lit(min_date).str.to_date("%Y-%m-%d"),
            end=pl.lit(max_date).str.to_date("%Y-%m-%d"),
            interval="1d",
            eager=True
        ).alias("dt").to_frame()

        # Cria os atributos da dimensão
        df_tempo = df_tempo.with_columns([
            pl.col("dt").dt.strftime("%Y%m%d").cast(pl.Int32).alias("sk_tempo"),
            pl.col("dt").dt.year().cast(pl.Int16).alias("ano"),
            pl.col("dt").dt.quarter().cast(pl.Int16).alias("trimestre"),
            pl.col("dt").dt.month().cast(pl.Int16).alias("mes"),
            pl.col("dt").dt.week().cast(pl.Int16).alias("semana_ano"),
            pl.col("dt").dt.weekday().cast(pl.Int16).alias("dia_semana"),
            (pl.col("dt").dt.weekday() >= 6).alias("fl_fim_semana"),
        ])
        
        # Mapeamento de mês para nome
        meses = {1:"Jan", 2:"Fev", 3:"Mar", 4:"Abr", 5:"Mai", 6:"Jun", 7:"Jul", 8:"Ago", 9:"Set", 10:"Out", 11:"Nov", 12:"Dez"}
        df_tempo = df_tempo.with_columns(
            pl.col("mes").replace_strict(meses, return_dtype=pl.Utf8).alias("nm_mes")
        )
        
        # Mapeamento de dia da semana para nome (1=Segunda ... 7=Domingo)
        dias = {1:"Segunda", 2:"Terça", 3:"Quarta", 4:"Quinta", 5:"Sexta", 6:"Sábado", 7:"Domingo"}
        df_tempo = df_tempo.with_columns(
            pl.col("dia_semana").replace_strict(dias, return_dtype=pl.Utf8).alias("nm_dia_semana")
        )
        
        # Semestre
        df_tempo = df_tempo.with_columns(
            pl.when(pl.col("mes") <= 6).then(1).otherwise(2).cast(pl.Int16).alias("semestre")
        )

        return df_tempo.select([
            "sk_tempo", "dt", "ano", "semestre", "trimestre", "mes", "nm_mes", 
            "semana_ano", "dia_semana", "nm_dia_semana", "fl_fim_semana"
        ])

    def build_dim_filial(self) -> pl.DataFrame:
        logger.info("Construindo Dimensão Filial...")
        df_filiais = self.extractor.get_filiais()
        df_estados = self.extractor.get_estados()

        df_dim = df_filiais.join(df_estados, on="cd_uf", how="left")

        df_dim = df_dim.with_columns(
            pl.col("cd_filial").rank("dense").cast(pl.Int32).alias("sk_filial")
        )

        return df_dim.select([
            "sk_filial", "cd_filial", "nm_filial", "cidade", "cd_uf", "nm_estado", "regiao"
        ])

    def build_dim_produto(self) -> pl.DataFrame:
        logger.info("Construindo Dimensão Produto...")
        df_produtos = self.extractor.get_produtos()
        df_marcas = self.extractor.get_marcas()

        df_dim = df_produtos.join(df_marcas, on="cd_marca", how="left")

        df_dim = df_dim.with_columns(
            pl.col("cd_produto").rank("dense").cast(pl.Int32).alias("sk_produto")
        )

        return df_dim.select([
            "sk_produto", "cd_produto", "nm_modelo", "nm_marca", "tp_veiculo", "categoria", "ano_modelo"
        ])

    def build_dim_vendedor(self) -> pl.DataFrame:
        logger.info("Construindo Dimensão Vendedor (SCD2)...")
        df_vendedores = self.extractor.get_vendedores()
        df_hist = self.extractor.get_historico_comissao()
        df_filiais = self.extractor.get_filiais()
        df_estados = self.extractor.get_estados()

        # 1. Remove a comissão atual do vendedor para não conflitar com o histórico
        df_vendedores = df_vendedores.drop("pc_comissao")

        # 2. Junta o histórico de comissão com o vendedor e a filial
        df_dim = df_hist.join(df_vendedores, on="cd_vendedor", how="left")
        df_dim = df_dim.join(df_filiais.select(["cd_filial", "nm_filial", "cd_uf"]), on="cd_filial", how="left")
        df_dim = df_dim.join(df_estados.select(["cd_uf", "nm_estado"]), on="cd_uf", how="left")

        # 3. Gera a Surrogate Key para a SCD2. 
        df_dim = df_dim.with_columns(
            pl.concat_str(["cd_vendedor", "dt_vigencia_ini"]).rank("dense").cast(pl.Int32).alias("sk_vendedor")
        )

        # 4. Cria a coluna 'fl_atual' e converte datas
        df_dim = df_dim.with_columns([
            pl.col("dt_admissao").str.to_date("%Y-%m-%d"),
            pl.col("dt_vigencia_ini").str.to_date("%Y-%m-%d"),
            pl.col("dt_vigencia_fim").str.to_date("%Y-%m-%d"),
        ]).with_columns([
            (pl.col("dt_vigencia_fim").dt.year() == 9999).alias("fl_atual")
        ])

        # 5. Seleciona as colunas
        return df_dim.select([
            "sk_vendedor", "cd_vendedor", "nm_vendedor", "cd_filial", "nm_filial", 
            "cd_uf", "pc_comissao", "dt_admissao", "dt_vigencia_ini", 
            "dt_vigencia_fim", "fl_atual"
        ])