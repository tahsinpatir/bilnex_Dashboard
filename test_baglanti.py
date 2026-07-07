import pyodbc
import pandas as pd

sunucu = r'.\BILNEXSQL' 
veritabani = 'BILNEX_BILNEX' 

try:
    baglanti_metni = (
        f'DRIVER={{ODBC Driver 17 for SQL Server}};'
        f'SERVER={sunucu};'
        f'DATABASE={veritabani};'
        f'Trusted_Connection=yes;'
        f'Encrypt=yes;'
        f'TrustServerCertificate=yes;'
    )
    
    baglanti = pyodbc.connect(baglanti_metni)
    
    # FATURA_DT (Fatura Detayları) Tablosu Sütunları
    sorgu_dt = """
    SELECT COLUMN_NAME, DATA_TYPE 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_NAME = 'FATURA_DT'
    """
    df_dt = pd.read_sql(sorgu_dt, baglanti)
    
    # STOK Tablosu Sütunları
    sorgu_stok = """
    SELECT COLUMN_NAME, DATA_TYPE 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_NAME = 'STOK'
    """
    df_stok = pd.read_sql(sorgu_stok, baglanti)
    
    print("📌 FATURA_DT (Detay) Tablosu Sütunları:")
    print(df_dt.to_string(index=False))
    print("\n-----------------------------------\n")
    print("📦 STOK Tablosu Sütunları:")
    print(df_stok.to_string(index=False))

except Exception as hata:
    print(f"❌ Hata:\n{hata}")