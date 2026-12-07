# Regras de Negócio e Transformações (ETL)

## 1. Filtros Iniciais
- **Vendas Canceladas:** Vendas com `status = 'C'` na origem são ignoradas (não entram na tabela fato).
- **Vendas Efetivadas:** Apenas `status = 'F'` seguem para o cálculo.

## 2. Inteligência Temporal (Joins "As-Of")
O grande diferencial deste projeto é respeitar a vigência das regras de negócio na data exata da venda.
- **ICMS:** A alíquota aplicada é a que estava vigente na `dt_venda` para a UF da filial.
- **Margem Alvo:** O percentual de margem aplicado é o que estava vigente na `dt_venda` para o produto.
- **Comissão:** O percentual de comissão aplicado é o que estava vigente para o vendedor na `dt_venda`.

## 3. Cálculos da Tabela Fato (Ordem de Execução)
1. `vl_bruto` = (qt_vendida * vl_unitario)
2. `vl_receita_liquida` = (vl_bruto - vl_desconto) - vl_icms
3. `vl_custo` = (qt_vendida * vl_custo_aquisicao do produto)
4. `vl_lucro_bruto` = vl_receita_liquida - vl_custo
5. `vl_comissao` = (vl_bruto - vl_desconto) * (pc_comissao / 100)
6. `vl_lucro_liquido` = vl_lucro_bruto - vl_comissao
7. `vl_lucro_alvo` = vl_custo * (pc_margem_alvo / 100)
8. `vl_desvio_meta` = vl_lucro_bruto - vl_lucro_alvo

## 4. Geração de Surrogate Keys (SK)
- **Tempo:** `sk_tempo` = YYYYMMDD da data da venda.
- **Filial:** `sk_filial` gerada sequencialmente na criação da dimensão.
- **Produto:** `sk_produto` gerada sequencialmente na criação da dimensão.
- **Vendedor:** `sk_vendedor` gerada sequencialmente na criação da dimensão, respeitando as quebras de vigência (SCD2).