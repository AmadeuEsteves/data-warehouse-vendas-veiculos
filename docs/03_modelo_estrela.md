# Modelo Estrela (Destino - DuckDB)

O destino é um Data Warehouse modelado em Star Schema (Kimball), otimizado para consultas de BI.

## Dimensões (Contexto)
- **tb_dim_tempo:** Calendário completo (ano, mês, trimestre, dia da semana). Surrogate Key no formato YYYYMMDD.
- **tb_dim_filial (SCD1):** Dados da filial desnormalizados (cidade, UF, região).
- **tb_dim_produto (SCD1):** Dados do veículo desnormalizados (modelo, marca, categoria).
- **tb_dim_vendedor (SCD2):** Guarda o histórico de comissão do vendedor. Se a comissão muda, uma nova linha é gerada com datas de vigência (dt_ini_vigencia, dt_fim_vigencia).

## Fato (Métricas)
- **tb_fato_vendas:** Grão (nível de detalhe) = 1 linha por item de venda efetivada.
- **Chaves (FKs):** sk_tempo, sk_filial, sk_produto, sk_vendedor.
- **Dimensões Degeneradas:** nr_venda, nr_item (não têm tabela própria, ficam direto na fato).
- **Métricas:** vl_bruto, vl_desconto, vl_icms, vl_receita_liquida, vl_custo, vl_lucro_bruto, vl_comissao, vl_lucro_liquido, vl_desvio_meta.

## Controle
- **tb_etl_controle:** Registra a execução do pipeline (start, end, status, qtde lidos/gravados/rejeitados).