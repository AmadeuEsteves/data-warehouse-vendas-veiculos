# Data Warehouse de Vendas de Veículos ( Versão Inicial)

Pipeline de Engenharia de Dados (ETL) para uma rede de concessionárias, transformando dados transacionais (OLTP) em um modelo dimensional (OLAP) para Business Intelligence (BI).

## Tecnologias Utilizadas
- **Python 3.x**
- **Polars** (Processamento de dados em memória)
- **DuckDB** (Data Warehouse analítico embutido)
- **SQLAlchemy / ADBC** (Conexões e cargas de alta performance)
- **Pytest** (Testes unitários)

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

## Como Executar (Em breve)
*Os scripts de extração e carga serão adicionados no Sprint 2.*