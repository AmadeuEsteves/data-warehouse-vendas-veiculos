import streamlit as st
import duckdb
import polars as pl
import plotly.express as px

# Configuração da página
st.set_page_config(page_title="Data Warehouse - Vendas de Veículos", layout="wide", initial_sidebar_state="expanded")

DB_PATH = "data/target/revenda_dw.duckdb"

@st.cache_data
def load_data(query: str) -> pl.DataFrame:
    """Executa a query no DuckDB e retorna um DataFrame Polars."""
    con = duckdb.connect(DB_PATH, read_only=True)
    # Usa a função do próprio Polars para ler do DuckDB
    df = pl.read_database(query, connection=con)
    con.close()
    return df 

@st.cache_data
def load_data(query: str) -> pl.DataFrame:
    """Executa a query no DuckDB e retorna um DataFrame Polars."""
    con = duckdb.connect(DB_PATH, read_only=True)
    # Usa a função do próprio Polars para ler do DuckDB
    df = pl.read_database(query, connection=con)
    con.close()
    return df    @st.cache_data
def load_data(query: str) -> pl.DataFrame:
    """Executa a query no DuckDB e retorna um DataFrame Polars."""
    con = duckdb.connect(DB_PATH, read_only=True)
    # Usa a função do próprio Polars para ler do DuckDB
    df = pl.read_database(query, connection=con)
    con.close()
    return df    @st.cache_data
def load_data(query: str) -> pl.DataFrame:
    """Executa a query no DuckDB e retorna um DataFrame Polars."""
    con = duckdb.connect(DB_PATH, read_only=True)
    # Usa a função do próprio Polars para ler do DuckDB
    df = pl.read_database(query, connection=con)
    con.close()
    return df    @st.cache_data
def load_data(query: str) -> pl.DataFrame:
    """Executa a query no DuckDB e retorna um DataFrame Polars."""
    con = duckdb.connect(DB_PATH, read_only=True)
    # Usa a função do próprio Polars para ler do DuckDB
    df = pl.read_database(query, connection=con)
    con.close()
    return df    @st.cache_data
def load_data(query: str) -> pl.DataFrame:
    """Executa a query no DuckDB e retorna um DataFrame Polars."""
    con = duckdb.connect(DB_PATH, read_only=True)
    # Usa a função do próprio Polars para ler do DuckDB
    df = pl.read_database(query, connection=con)
    con.close()
    return df
# --- CARREGAMENTO DE DADOS (KPIs) ---
df_kpi = load_data("""
    SELECT 
        SUM(vl_receita_liquida) as faturamento_liquido,
        SUM(vl_lucro_liquido) as lucro_liquido,
        SUM(vl_lucro_bruto) / SUM(vl_custo) as margem_real_media,
        SUM(vl_receita_liquida) / COUNT(DISTINCT nr_venda) as ticket_medio
    FROM tb_fato_vendas
""")

# Extraindo os valores
faturamento = df_kpi["faturamento_liquido"][0] or 0
lucro = df_kpi["lucro_liquido"][0] or 0
margem = df_kpi["margem_real_media"][0] or 0
ticket = df_kpi["ticket_medio"][0] or 0

# --- CABEÇALHO ---
st.title("Painel de Vendas - Rede de Concessionárias")
st.markdown("Visão gerencial do Data Warehouse (DuckDB + Polars). Dados simulados de 2023.")
st.divider()

# --- LINHA DE KPIs ---
col1, col2, col3, col4 = st.columns(4)

col1.metric("Faturamento Líquido", f"R$ {faturamento:,.2f}")
col2.metric("Lucro Líquido", f"R$ {lucro:,.2f}")
col3.metric("Margem Real Média", f"{margem * 100:.2f}%")
col4.metric("Ticket Médio", f"R$ {ticket:,.2f}")

st.divider()

# --- GRÁFICOS ---
col_esq, col_dir = st.columns(2)

with col_esq:
    st.subheader("Faturamento por Região")
    df_regiao = load_data("""
        SELECT f.regiao, SUM(fat.vl_receita_liquida) as faturamento
        FROM tb_fato_vendas fat
        JOIN tb_dim_filial f ON fat.sk_filial = f.sk_filial
        GROUP BY f.regiao
        ORDER BY faturamento DESC
    """)
    fig_regiao = px.bar(df_regiao.to_pandas(), x="regiao", y="faturamento", 
                        color="regiao", text_auto='.2s', 
                        labels={"regiao": "Região", "faturamento": "Faturamento (R$)"})
    st.plotly_chart(fig_regiao, use_container_width=True)

with col_dir:
    st.subheader("Evolução de Vendas (Mensal)")
    df_mes = load_data("""
        SELECT t.nm_mes, SUM(fat.vl_receita_liquida) as faturamento
        FROM tb_fato_vendas fat
        JOIN tb_dim_tempo t ON fat.sk_tempo = t.sk_tempo
        GROUP BY t.mes, t.nm_mes
        ORDER BY t.mes
    """)
    fig_mes = px.line(df_mes.to_pandas(), x="nm_mes", y="faturamento", 
                      markers=True, 
                      labels={"nm_mes": "Mês", "faturamento": "Faturamento (R$)"})
    st.plotly_chart(fig_mes, use_container_width=True)

st.divider()

# --- RANKING DE VENDEDORES ---
st.subheader("Top 10 Vendedores por Lucro Líquido")
df_vendedor = load_data("""
    SELECT v.nm_vendedor, SUM(fat.vl_lucro_liquido) as lucro_gerado
    FROM tb_fato_vendas fat
    JOIN tb_dim_vendedor v ON fat.sk_vendedor = v.sk_vendedor
    GROUP BY v.nm_vendedor
    ORDER BY lucro_gerado DESC
    LIMIT 10
""")
fig_vendedor = px.bar(df_vendedor.to_pandas(), x="lucro_gerado", y="nm_vendedor", 
                      orientation='h', 
                      color="lucro_gerado", 
                      labels={"nm_vendedor": "Vendedor", "lucro_gerado": "Lucro Líquido (R$)"})
fig_vendedor.update_layout(yaxis={'categoryorder':'total ascending'})
st.plotly_chart(fig_vendedor, use_container_width=True)