# Estratégia de Testes (QA) do Pipeline

Para garantir a confiabilidade do Data Warehouse e a integridade das regras de negócio, o projeto utiliza a biblioteca `pytest` para a execução de testes automatizados. A estratégia é dividida em duas camadas: **Testes Unitários** e **Testes de Integração**.

## 1. Testes Unitários (`tests/test_transform.py`)

**Objetivo:** Validar a lógica de transformação de dados de forma isolada, sem depender do banco de dados real. Para isso, utilizamos um `MockExtractor` que injeta dados controlados e previsíveis na classe `FactTransformer`.

### `test_vigencia_temporal`
**O que testa:** A capacidade do Polars de respeitar as datas de vigência (Point-in-Time) através do `join_asof`.
**Cenário:** Simulamos duas vendas:
- Uma em **Março** (15/03/2023), quando a comissão era 2%, o ICMS era 18% e a margem alvo era 10%.
- Outra em **Agosto** (15/08/2023), quando as regras mudaram para 5% de comissão, 20% de ICMS e 15% de margem.
**Validação:** O teste garante que a venda de Março recebeu os percentuais antigos e a de Agosto recebeu os novos, comprovando que o join temporal funcionou.

### `test_calculos_financeiros`
**O que testa:** A cascata de cálculos matemáticos da Tabela Fato.
**Cenário:** Usamos uma venda com valores redondos (R$ 100.000) para facilitar a verificação manual da matemática.
**Validação:** O teste verifica se o Lucro Bruto, a Receita Líquida, a Comissão e o Desvio da Meta foram calculados exatamente como a regra de negócio exige, sem erros de arredondamento ou ordem de precedência.

## 2. Testes de Integração (`tests/test_pipeline.py`)

**Objetivo:** Validar o pipeline de ponta a ponta (End-to-End). Estes testes executam o fluxo completo (Extract -> Transform -> Load) em um banco DuckDB temporário, garantindo que todas as peças se encaixam.

### `test_volumetria_tabelas`
**O que testa:** A quantidade de registros inserida em cada tabela do Data Warehouse.
**Validação:** O teste verifica se o número de linhas corresponde ao esperado:
- `dim_tempo`: 365 linhas (calendário de 1 ano).
- `dim_filial`: 28 linhas (14 UFs x 2 filiais).
- `dim_produto`: 500 linhas.
- `dim_vendedor`: 392 linhas (196 vendedores com 2 registros de vigência SCD2 cada).
- `fato_vendas`: Mais de 380 mil linhas.

### `test_integridade_referencial`
**O que testa:** A qualidade dos dados e a integridade do modelo Star Schema.
**Validação:** O teste faz um `LEFT JOIN` da Tabela Fato com cada Dimensão para garantir que **não existem vendas órfãs**. Se uma venda for inserida na fato sem ter uma Surrogate Key correspondente na dimensão de Tempo, Filial, Produto ou Vendedor, o teste falha.

### `test_soma_lucro`
**O que testa:** Sanidade dos dados financeiros no banco final.
**Validação:** Verifica se a soma total do lucro bruto de todas as vendas é um valor positivo. Isso evita que erros de fórmula (ex: multiplicar o custo por -1) passem despercebidos.

## Como Executar os Testes

Para rodar toda a suíte de testes e ver o relatório de cobertura:

```bash
# Executar todos os testes
pytest tests/ -v

# Executar um arquivo específico
pytest tests/test_transform.py -v

# Executar um teste específico
pytest tests/test_pipeline.py::test_volumetria_tabelas -v