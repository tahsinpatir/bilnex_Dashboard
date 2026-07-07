from fastapi import FastAPI, HTTPException
import pyodbc
import jwt
from datetime import datetime, timedelta
import os

app = FastAPI(title="Bilnex Kurumsal BI & Güvenlik API")

SECRET_KEY = "bilnex_cok_gizli_anahtar_123"
ALGORITHM = "HS256"

KULLANICILAR = {
    "tahsin": {"sifre": "bilnex123", "rol": "yonetici"},
    "ahmet": {"sifre": "depo123", "rol": "depo_sorumlusu"}
}

class BilnexRepository:
    def __init__(self):
        self.sunucu = os.getenv("DB_SERVER", r".\BILNEXSQL")
        self.veritabani = os.getenv("DB_NAME", "BILNEX_BILNEX")
        self.baglanti_metni = (
            f'DRIVER={{ODBC Driver 17 for SQL Server}};'
            f'SERVER={self.sunucu};'
            f'DATABASE={self.veritabani};'
            f'Trusted_Connection=yes;'
            f'Encrypt=yes;'
            f'TrustServerCertificate=yes;'
        )

    def kapsamli_rapor_getir(self):
        try:
            conn = pyodbc.connect(self.baglanti_metni)
            cursor = conn.cursor()
            
            sorgu = """
            SELECT TOP 1000 
                F.TARIH AS Islem_Tarihi,
                F.KODU AS Fatura_No,
                F.ADI AS Cari_Ad,
                FD.MIKTAR AS Satis_Miktari,
                FD.BIRIM AS Birim,
                FD.FIYAT AS Birim_Fiyati,
                FD.TUTAR AS Satir_Tutari,
                S.ADI AS Urun_Adi,
                S.ANAGRUP AS Kategori,
                S.MARKA AS Marka
            FROM FATURA F
            INNER JOIN FATURA_DT FD ON F.COUNTER = FD.FCOUNTER AND FD.AKTIF = 1
            LEFT JOIN STOK S ON FD.KODU = S.KODU AND S.AKTIF = 1
            WHERE F.AKTIF = 1 
            ORDER BY F.TARIH DESC
            """
            cursor.execute(sorgu)
            
            sutunlar = [column[0] for column in cursor.description]
            satirlar = cursor.fetchall()
            
            sonuclar = []
            for satir in satirlar:
                satir_sozlugu = dict(zip(sutunlar, satir))
                if not satir_sozlugu['Kategori']: satir_sozlugu['Kategori'] = "Belirtilmemiş"
                if not satir_sozlugu['Urun_Adi']: satir_sozlugu['Urun_Adi'] = "Tanımsız Ürün"
                sonuclar.append(satir_sozlugu)
                
            conn.close()
            return sonuclar
        except Exception as e:
            raise Exception(f"SQL Bağlantı/Sorgu Hatası: {str(e)}")

@app.post("/api/login")
def login(giriş_verisi: dict):
    kullanici = giriş_verisi.get("username")
    sifre = giriş_verisi.get("password")
    
    if kullanici in KULLANICILAR and KULLANICILAR[kullanici]["sifre"] == sifre:
        kullanici_bilgisi = KULLANICILAR[kullanici]
        
        sure = datetime.utcnow() + timedelta(hours=1)
        payload = {"sub": kullanici, "rol": kullanici_bilgisi["rol"], "exp": sure}
        token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
        
        return {
            "durum": "basarili", 
            "token": token, 
            "rol": kullanici_bilgisi["rol"],
            "kullanici_adi": kullanici
        }
    
    raise HTTPException(status_code=401, detail="Kullanıcı adı veya şifre hatalı!")

@app.get("/api/kapsamli-rapor")
def raporu_sun():
    repo = BilnexRepository() 
    try:
        veri = repo.kapsamli_rapor_getir()
        return {"mesaj": "Başarılı", "kayit_sayisi": len(veri), "data": veri}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))