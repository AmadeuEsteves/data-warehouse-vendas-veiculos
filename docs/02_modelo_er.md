# Modelo Entidade-Relacionamento (Origem - SQLite)

A origem simula um sistema transacional (OLTP) de uma revenda de veículos.
É um modelo normalizado, focado em integridade transacional e não em performance de leitura.

## Entidades Principais

- **tb_estado:** UF, Nome e Região.
- **tb_filial:** Lojas espalhadas pelo país (vinculadas ao estado).
- **tb_vendedor:** Vendedores vinculados a uma filial. *Nota: Na origem, a comissão do vendedor é um valor único, mas no mundo real ela muda. O ETL tratará isso.*
- **tb_marca:** Fabricantes (Toyota, Honda, etc.).
- **tb_produto:** Catálogo de veículos com custo de aquisição.
- **tb_venda:** Cabeçalho da venda (Data, Filial, Vendedor, Status F/C).
- **tb_item_venda:** Produtos vendidos na venda (Quantidade, Valor Unitário, Desconto).

## Tabelas de Configuração (Regras de Negócio)
- **tb_cfg_margem_produto:** Margem alvo de lucro do produto por período de vigência.
- **tb_cfg_icms_estado:** Alíquota de ICMS por estado com data de início e fim de vigência.
- **tb_historico_comissao:** Tabela criada para simular a mudança no percentual de comissão dos vendedores ao longo do tempo.

*(Os scripts DDL completos estão disponíveis no arquivo de seed que será criado no Sprint 2).*