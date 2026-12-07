# Arquitetura do Projeto

## Visão Geral
Este projeto implementa um pipeline de Engenharia de Dados (ETL) focado em Business Intelligence (BI), simulando o fluxo de dados de uma rede de concessionárias de veículos (carros e motos).

O objetivo é extrair dados de um sistema transacional (OLTP), aplicar regras de negócio complexas com vigência temporal e carregar os dados em um modelo dimensional (OLAP) otimizado para consultas analíticas.

## Fluxo de Dados
1. **Origem (OLTP - SQLite):** Banco de dados relacional normalizado simulando o ERP da concessionária.
2. **Processamento (ETL):** Python + Polars. Extração, Data Quality (limpeza) e Aplicação de Regras de Negócio (SCD2, joins temporais).
3. **Destino (OLAP - DuckDB):** Data Warehouse com modelagem Star Schema (Tabela Fato + Dimensões).

## Por que DuckDB?
O DuckDB foi escolhido por ser um banco de dados analítico (OLAP) embarcado, com armazenamento colunar. Ele é extremamente rápido para consultas de agregação (somas, médias, group by) e se integra perfeitamente com o ecossistema Apache Arrow / Polars.

## Estrutura de Camadas (Clean Architecture)
O código foi desenhado para não ter acoplamento. O script `main.py` apenas orquestra a execução, chamando as camadas de forma independente:
- `src/extract`: Lê os dados da origem.
- `src/transform`: Contém as regras de negócio e cálculos (dividido entre dimensões e fato).
- `src/load`: Grava no destino.
- `src/utils`: Funções de suporte (logs, conexões).