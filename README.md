# Data Warehouse de Vendas de Veículos

Pipeline de Engenharia de Dados (ETL) para uma rede de concessionárias, transformando dados transacionais (OLTP) em um modelo dimensional (OLAP) para Business Intelligence (BI).

## Tecnologias Utilizadas
- **Python 3.x**
- **Polars** (Processamento de dados em memória)
- **DuckDB** (Data Warehouse analítico embutido)
- **SQLAlchemy / ADBC** (Conexões e cargas de alta performance)
- **Pytest** (Testes unitários e de integração)

## Arquitetura do Pipeline
1. **Extract:** Leitura das tabelas de um banco SQLite (Origem).
2. **Transform:** 
   - Limpeza de dados e filtros de vendas canceladas.
   - Cálculo de métricas financeiras (ICMS, Margem, Lucro, Comissão).
   - Aplicação de *As-Of Join* para respeitar a vigência temporal das regras (Impostos e Comissões).
3. **Load:** Gravação das tabelas Fato e Dimensões no DuckDB (Modelo Star Schema).

## Documentação Detalhada
Toda a modelagem e regras de negócio estão documentadas na pasta `docs/`:
- [Arquitetura](docs/01_arquitetura.md)
- [Modelo ER (Origem)](docs/02_modelo_er.md)
- [Modelo Estrela (Destino)](docs/03_modelo_estrela.md)
- [Regras de Negócio](docs/04_regras_negocio.md)
- [Estratégia de Testes](docs/05_testes.md)
- [Relatório de Performance](RELATORIO_PERFORMANCE.md)

## Como Executar

### 1. Configuração do Ambiente
```bash

git clone https://github.com/AmadeuEsteves/data-warehouse-vendas-veiculos.git
cd data-warehouse-vendas-veiculos

python -m venv .venv
.venv\Scripts\activate  # Windows (PowerShell)
# source .venv/bin/activate  # Linux/Mac

pip install -r requirements.txt

### 2. Gerar a Base de Dados (Origem)
O arquivo é gerado em data/source/revenda.db.

python scripts/seed_database.py

### 3. Executar o Pipeline ETL
O tempo esperado de execução é de aproximadamente 5 segundos.

python -m src.main

### 4. Visualizar os Dados (DuckDB) 
O Data Warehouse é gerado em data/target/revenda_dw.duckdb. Para visualizá-lo, utilize a UI nativa do DuckDB ou o DBeaver:

duckdb data/target/revenda_dw.duckdb -ui

### 5. Rodar o Dashboard de BI
Para abrir a interface interativa no navegador:

streamlit run dashboard/app.py

### 6. Como Executar os Testes
O projeto possui uma suíte de testes unitários e de integração para garantir a integridade das regras de negócio e a volumetria dos dados.

# Rodar todos os testes
pytest tests/ -v

# Rodar testes de transformação (Regras de Negócio)
pytest tests/test_transform.py -v

# Rodar testes de integração (Pipeline ponta a ponta)
pytest tests/test_pipeline.py -v

