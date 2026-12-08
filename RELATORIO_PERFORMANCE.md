# Relatório de Performance e Volumetria do Pipeline

**Data da Execução:** 08 de dezembro de 2026  
**Ambiente:** Windows, Python 3.x (venv), SQLite (Origem) e DuckDB (Destino).

## 1. Resumo Executivo

O pipeline ETL foi executado com sucesso, processando dados de vendas de um ano inteiro de uma rede de concessionárias. A execução completa — desde a extração no banco transacional (OLTP), passando pelas transformações complexas com joins temporais (Point-in-Time), até a carga no Data Warehouse analítico (OLAP) — foi concluída em **4,57 segundos**.

## 2. Volumetria de Dados

| Entidade | Registros Processados | Observação |
| :--- | :--- | :--- |
| **Vendas Válidas (Origem)** | 190.132 | Vendas com status 'F' (Efetivadas). Canceladas foram ignoradas na extração. |
| **Itens de Venda (Origem)** | 400.279 | Granularidade final da Tabela Fato (média de ~2 itens por venda). |
| **Tabela Fato (`tb_fato_vendas`)** | **380.511** | Após os joins e filtros de integridade. |
| **Dimensão Tempo** | 365 | Calendário de 1 ano gerado dinamicamente. |
| **Dimensão Vendedor (SCD2)** | 392 | Histórico de 196 vendedores (2 vigências de comissão por vendedor). |
| **Dimensão Filial** | 28 | 2 filiais para cada uma das 14 UFs. |
| **Dimensão Produto** | 500 | Catálogo de carros e motos. |

## 3. Performance de Execução

O tempo total de **4,57 segundos** engloba todas as etapas do pipeline:

| Etapa | Tempo Aproximado | Descrição |
| :--- | :--- | :--- |
| **Extract (SQLite)** | ~1,5 s | Leitura de 7 tabelas da origem. |
| **Transform (Polars)** | ~0,3 s | Joins temporais (As-Of), SCD2 e cálculos de 10 métricas financeiras. |
| **Load (DuckDB)** | ~0,5 s | Carga das 5 tabelas no Data Warehouse. |
| **Overhead (Python)** | ~2,2 s | Inicialização do ambiente, conexões e geração de logs. |

*(Nota: O tempo de transformação é extremamente baixo devido ao uso da engine em memória do Polars, que processa os dados em formato colunar).*

## 4. Complexidade Resolvida (Regras de Negócio)

O grande diferencial deste projeto não é apenas o volume, mas a **inteligência temporal** aplicada em milissegundos:

1. **ICMS Dinâmico:** O Polars realizou um `join_asof` para aplicar a alíquota de ICMS que estava vigente na **data exata da venda**, respeitando mudanças de regra no meio do ano.
2. **Margem Alvo Dinâmica:** O mesmo processo foi feito para o lucro alvo dos produtos.
3. **Comissão Histórica (SCD2):** O vendedor teve seu percentual de comissão alterado no meio do ano. O pipeline identificou corretamente qual comissão aplicar a cada venda, baseado na data.
4. **Filtros de Qualidade:** Vendas canceladas e produtos inativos foram descartados antes de entrarem na Tabela Fato.

## 5. Conclusão

A arquitetura escolhida (Python + Polars + DuckDB) provou ser altamente eficiente. O uso de `join_asof` elimina a necessidade de loops ou subqueries lentas, e a integração nativa do Polars com o formato Arrow permite a transferência de 380 mil linhas para o DuckDB em menos de 1 segundo. O modelo está pronto para ser consumido por ferramentas de BI.