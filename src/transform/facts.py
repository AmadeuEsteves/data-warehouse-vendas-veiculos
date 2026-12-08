import polars as pl
import logging
from src.extract.extractor import SQLiteExtractor

logger = logging.getLogger(__name__)

class FactTransformer:
    def __init__(self, extractor: SQLiteExtractor):
        self.extractor = extractor

    def build_fact(self) -> pl.DataFrame:
        logger.info("Iniciando a construção da Tabela Fato...")

        # 1. Extração dos dados necessários
        df_vendas = self.extractor.get_vendas()
        df_itens = self.extractor.get_itens_venda()
        df_filiais = self.extractor.get_filiais()
        df_produtos = self.extractor.get_produtos()
        df_cfg_icms = self.extractor.get_cfg_icms_estado()
        df_cfg_margem = self.extractor.get_cfg_margem_produto()
        df_hist_comissao = self.extractor.get_historico_comissao()

        # 2. Cruzar Itens com Vendas
        df_fato = df_itens.join(df_vendas, on="nr_venda", how="inner")

        # 3. Conversão de Datas (String -> Date)
        df_fato = df_fato.with_columns([
            pl.col("dt_venda").str.to_date("%Y-%m-%d").alias("dt_venda_date")
        ])

        # 4. Preparação e Renomeação das tabelas de Configuração
        # O sufixo _cfg evita conflito com os nomes originais do Polars
        df_cfg_icms = df_cfg_icms.with_columns(
            pl.col("dt_vigencia_ini").str.to_date("%Y-%m-%d").alias("icms_dt_ini"),
            pl.col("dt_vigencia_fim").str.to_date("%Y-%m-%d").alias("icms_dt_fim")
        ).sort("icms_dt_ini")

        df_cfg_margem = df_cfg_margem.with_columns(
            pl.col("dt_vigencia_ini").str.to_date("%Y-%m-%d").alias("margem_dt_ini"),
            pl.col("dt_vigencia_fim").str.to_date("%Y-%m-%d").alias("margem_dt_fim")
        ).sort("margem_dt_ini")

        df_hist_comissao = df_hist_comissao.with_columns(
            pl.col("dt_vigencia_ini").str.to_date("%Y-%m-%d").alias("comissao_dt_ini"),
            pl.col("dt_vigencia_fim").str.to_date("%Y-%m-%d").alias("comissao_dt_fim")
        ).sort("comissao_dt_ini").drop(["dt_vigencia_ini", "dt_vigencia_fim"])

        # 5. Join Temporal (ICMS)
        df_fato = df_fato.join(df_filiais.select(["cd_filial", "cd_uf"]), on="cd_filial", how="left")
        df_fato = df_fato.sort("dt_venda_date")

        df_fato = df_fato.join_asof(
            df_cfg_icms,
            left_on="dt_venda_date",
            right_on="icms_dt_ini",
            by="cd_uf", 
            strategy="backward"
        ).rename({"pc_icms": "pc_icms_aplicado"})
        
        df_fato = df_fato.drop(["icms_dt_ini", "icms_dt_fim"])

        # 6. Join Temporal (Margem Alvo)
        df_fato = df_fato.join_asof(
            df_cfg_margem,
            left_on="dt_venda_date",
            right_on="margem_dt_ini",
            by="cd_produto",
            strategy="backward"
        )
        
        df_fato = df_fato.drop(["margem_dt_ini", "margem_dt_fim"])

        # 7. Join Temporal (Comissão SCD2)
        df_fato = df_fato.join_asof(
            df_hist_comissao,
            left_on="dt_venda_date",
            right_on="comissao_dt_ini",
            by="cd_vendedor",
            strategy="backward"
        ).rename({"pc_comissao": "pc_comissao_aplicada"})
        
        df_fato = df_fato.drop(["comissao_dt_ini", "comissao_dt_fim"])

        # 8. Trazer o custo do produto
        df_fato = df_fato.join(
            df_produtos.select(["cd_produto", "vl_custo_aquisicao"]), 
            on="cd_produto", 
            how="left"
        )

        # 9. Cálculos Matemáticos (Regras de Negócio)
        logger.info("Aplicando as fórmulas financeiras...")
        
        df_fato = df_fato.with_columns([
            (pl.col("qt") * pl.col("vl_unitario")).alias("vl_bruto"),
            ((pl.col("qt") * pl.col("vl_unitario")) - pl.col("vl_desconto")).alias("vl_bruto_liq_temp"),
        ])
        
        df_fato = df_fato.with_columns([
            (pl.col("vl_bruto_liq_temp") * (pl.col("pc_icms_aplicado") / 100)).alias("vl_icms"),
        ]).with_columns([
            (pl.col("vl_bruto_liq_temp") - pl.col("vl_icms")).alias("vl_receita_liquida"),
        ])
        
        df_fato = df_fato.with_columns([
            (pl.col("qt") * pl.col("vl_custo_aquisicao")).alias("vl_custo"),
            (pl.col("vl_bruto_liq_temp") * (pl.col("pc_comissao_aplicada") / 100)).alias("vl_comissao"),
        ]).with_columns([
            (pl.col("vl_receita_liquida") - pl.col("vl_custo")).alias("vl_lucro_bruto"),
            (pl.col("vl_custo") * (pl.col("pc_margem_alvo") / 100)).alias("vl_lucro_alvo"),
        ])
        
        df_fato = df_fato.with_columns([
            (pl.col("vl_lucro_bruto") - pl.col("vl_comissao")).alias("vl_lucro_liquido"),
            (pl.col("vl_lucro_bruto") - pl.col("vl_lucro_alvo")).alias("vl_desvio_meta"),
            pl.when(pl.col("vl_custo") > 0)
              .then(pl.col("vl_lucro_bruto") / pl.col("vl_custo"))
              .otherwise(0)
              .alias("pc_margem_real"),
            pl.col("dt_venda_date").dt.strftime("%Y%m%d").cast(pl.Int32).alias("sk_tempo"),
        ])

        # 10. Geração das Surrogate Keys
        df_fato = df_fato.with_columns([
            pl.col("cd_filial").rank("dense").cast(pl.Int32).alias("sk_filial"),
            pl.col("cd_vendedor").rank("dense").cast(pl.Int32).alias("sk_vendedor"),
            pl.col("cd_produto").rank("dense").cast(pl.Int32).alias("sk_produto"),
        ])

        # 11. Selecionar apenas as colunas da tabela Fato
        df_fato_final = df_fato.select([
            "sk_tempo", "sk_filial", "sk_vendedor", "sk_produto",
            "nr_venda", "nr_item",
            "qt", "vl_bruto", "vl_desconto", "vl_icms", "vl_receita_liquida",
            "vl_custo", "vl_lucro_bruto", "vl_comissao", "vl_lucro_liquido",
            "vl_lucro_alvo", "vl_desvio_meta",
            "pc_icms_aplicado", "pc_margem_alvo", "pc_margem_real",
            "pc_comissao_aplicada" 
        ])

        logger.info(f"Tabela Fato construída com sucesso. Shape: {df_fato_final.shape}")
        return df_fato_final