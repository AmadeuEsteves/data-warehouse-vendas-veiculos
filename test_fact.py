import polars as pl
import logging
from src.extract.extractor import SQLiteExtractor
from src.transform.facts import FactTransformer

# Configurar log para ver as mensagens no terminal
logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')

def main():
    print("Iniciando teste da Tabela Fato...")
    
    # 1. Instancia o extrator
    extractor = SQLiteExtractor()
    
    # 2. Instancia o transformador passando o extrator
    transformer = FactTransformer(extractor)
    
    # 3. Executa a construção da Fato
    df_fato = transformer.build_fact()
    
    # 4. Mostra o resultado
    print("\n--- Shape Final ---")
    print(df_fato.shape)
    
    print("\n--- Tipos de Dados ---")
    print(df_fato.schema)
    
    print("\n--- Primeiras 5 Linhas ---")
    # Configura o Polars para mostrar todas as colunas (ou o terminal corta)
    with pl.Config(tbl_cols=-1, tbl_width_chars=200):
        print(df_fato.head(5))

if __name__ == "__main__":
    main()