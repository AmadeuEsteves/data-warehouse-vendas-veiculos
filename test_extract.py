from src.extract.extractor import SQLiteExtractor

ext = SQLiteExtractor()
df = ext.get_vendas()

print("Colunas:", df.columns)
print("Shape:", df.shape)
print(df.head(3))