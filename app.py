import streamlit as st
import pandas as pd
import requests
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

st.set_page_config(page_title="Bilnex BI Platformu", page_icon="🔑", layout="wide")

if "giris_yapildi" not in st.session_state:
    st.session_state["giris_yapildi"] = False
if "token" not in st.session_state:
    st.session_state["token"] = ""
if "rol" not in st.session_state:
    st.session_state["rol"] = ""
if "aktif_kullanici" not in st.session_state:
    st.session_state["aktif_kullanici"] = ""

@st.cache_data(ttl=60)
def veriyi_getir():
    try:
        cevap = requests.get("http://127.0.0.1:8000/api/kapsamli-rapor")
        if cevap.status_code == 200:
            df = pd.DataFrame(cevap.json()["data"])
            df['Islem_Tarihi'] = pd.to_datetime(df['Islem_Tarihi'])
            return df
        return pd.DataFrame()
    except:
        return pd.DataFrame()

if not st.session_state["giris_yapildi"]:
    st.markdown("<h2 style='text-align: center;'>🔐 Bilnex Yönetim Paneli Girişi</h2>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("Giriş Formu"):
            kullanici_adi = st.text_input("Kullanıcı Adı")
            sifre = st.text_input("Şifre", type="password")
            giris_butonu = st.form_submit_button("Sisteme Giriş Yap")
            
            if giris_butonu:
                cevap = requests.post("http://127.0.0.1:8000/api/login", json={"username": kullanici_adi, "password": sifre})
                
                if cevap.status_code == 200:
                    gelen_veri = cevap.json()
                    st.session_state["giris_yapildi"] = True
                    st.session_state["token"] = gelen_veri["token"]
                    st.session_state["rol"] = gelen_veri["rol"]
                    st.session_state["aktif_kullanici"] = gelen_veri["kullanici_adi"]
                    st.rerun()
                else:
                    st.error("❌ Hata: Kullanıcı adı veya şifre yanlış!")

else:
    df = veriyi_getir()
    
    with st.sidebar:
        st.title("📈 Bilnex BI")
        st.caption(f"👤 Kullanıcı: **{st.session_state['aktif_kullanici']}**")
        
        rol_etiketi = "👑 Sistem Yöneticisi" if st.session_state['rol'] == "yonetici" else "📦 Depo Sorumlusu"
        st.info(f"Yetki: {rol_etiketi}")
        st.divider()
        
        if st.session_state["rol"] == "yonetici":
            menu_secenekleri = [
                "🏠 Genel Özet (Finans & Ciro)", 
                "👥 Müşteri Zekası (CRM)", 
                "🚨 Anormallik & Denetim",
                "🛍️ Kategori & Ürün Analizi", 
                "📑 Detaylı Veri Tablosu"
            ]
        else:
            menu_secenekleri = ["🛍️ Kategori & Ürün Analizi", "📑 Detaylı Veri Tablosu"]
            
        aktif_sekme = st.radio("Modüller", menu_secenekleri)
        st.divider()
        if st.button("🚪 Güvenli Çıkış Yap"):
            st.session_state.clear()
            st.rerun()

    if df.empty:
        st.error("❌ Veri alınamadı.")
    else:
        if aktif_sekme == "🏠 Genel Özet (Finans & Ciro)":
            st.title("📊 Şirket Genel Durum Özeti")
            
            kpi1, kpi2, kpi3, kpi4 = st.columns(4)
            kpi1.metric("Toplam Ciro", f"{df['Satir_Tutari'].sum():,.2f} ₺")
            kpi2.metric("Satılan Ürün", f"{df['Satis_Miktari'].sum():,.0f}")
            kpi3.metric("Fatura Sayısı", f"{df['Fatura_No'].nunique()}")
            kpi4.metric("Müşteri Sayısı", f"{df['Cari_Ad'].nunique()}")
            
            col1, col2 = st.columns(2)
            with col1:
                top_cariler = df.groupby("Cari_Ad")["Satir_Tutari"].sum().nlargest(5).reset_index()
                fig_musteri = px.bar(top_cariler, x='Cari_Ad', y='Satir_Tutari', text_auto='.2s', title="En İyi 5 Müşteri")
                st.plotly_chart(fig_musteri, use_container_width=True)
                
            with col2:
                kat_satis = df.groupby("Kategori")["Satir_Tutari"].sum().reset_index()
                fig_kat = px.pie(kat_satis, names='Kategori', values='Satir_Tutari', hole=0.4, title="Kategori Dağılımı")
                st.plotly_chart(fig_kat, use_container_width=True)

        elif aktif_sekme == "👥 Müşteri Zekası (CRM)":
            st.title("👥 Müşteri Zekası ve Sadakat Analizi")
            
            crm_df = df.groupby("Cari_Ad").agg(
                Toplam_Harcama=("Satir_Tutari", "sum"),
                Satin_Alinan_Urun_Adedi=("Satis_Miktari", "sum"),
                Islem_Sayisi=("Fatura_No", "nunique")
            ).reset_index()

            ortalama_harcama = crm_df["Toplam_Harcama"].mean()
            crm_df["Segment"] = crm_df["Toplam_Harcama"].apply(
                lambda x: "🌟 VIP Müşteri" if x > ortalama_harcama * 1.5 
                else ("⚠️ Riskli/Kayıp" if x < ortalama_harcama * 0.5 else "✅ Standart Müşteri")
            )

            col1, col2 = st.columns(2)
            with col1:
                segment_dagilim = crm_df["Segment"].value_counts().reset_index()
                segment_dagilim.columns = ["Segment", "Kisi_Sayisi"]
                fig_segment = px.pie(segment_dagilim, names="Segment", values="Kisi_Sayisi", hole=0.4, title="Müşteri Segmentasyonu")
                st.plotly_chart(fig_segment, use_container_width=True)

            with col2:
                fig_scatter = px.scatter(crm_df, x="Islem_Sayisi", y="Toplam_Harcama", color="Segment", hover_name="Cari_Ad", size="Satin_Alinan_Urun_Adedi", title="Müşteri Değer Haritası")
                st.plotly_chart(fig_scatter, use_container_width=True)

            st.dataframe(crm_df.sort_values(by="Toplam_Harcama", ascending=False), use_container_width=True, hide_index=True)

        elif aktif_sekme == "🚨 Anormallik & Denetim":
            st.title("🚨 İstatistiksel Anormallik ve Risk Denetimi")
            
            ortalama_tutar = df["Satir_Tutari"].mean()
            standart_sapma = df["Satir_Tutari"].std()
            
            df_analiz = df.copy()
            if standart_sapma > 0:
                df_analiz["Z_Skoru"] = (df_analiz["Satir_Tutari"] - ortalama_tutar) / standart_sapma
            else:
                df_analiz["Z_Skoru"] = 0

            anomali_siniri = 2.0
            anomaliler = df_analiz[df_analiz["Z_Skoru"].abs() > anomali_siniri]

            kpi_col1, kpi_col2, kpi_col3 = st.columns(3)
            kpi_col1.metric("Genel Satır Ortalaması", f"{ortalama_tutar:,.2f} ₺")
            kpi_col2.metric("Standart Sapma", f"{standart_sapma:,.2f} ₺")
            anomali_orani = (len(anomaliler) / len(df)) * 100 if len(df) > 0 else 0
            kpi_col3.metric("Yakalanan Şüpheli İşlem", f"{len(anomaliler)} Adet", f"%{anomali_orani:.1f} Sapma Oranı")

            st.divider()

            if anomaliler.empty:
                st.success("✅ Şüpheli işlem saptanmadı.")
            else:
                st.warning(f"⚠️ {len(anomaliler)} adet işlem standart dağılım sınırlarının dışında.")
                
                fig_anomali = px.scatter(
                    df_analiz, 
                    x="Islem_Tarihi", 
                    y="Satir_Tutari", 
                    color=df_analiz["Z_Skoru"].abs() > anomali_siniri,
                    color_discrete_map={True: "red", False: "blue"},
                    title="İşlem Dağılım Grafiği"
                )
                st.plotly_chart(fig_anomali, use_container_width=True)

                st.dataframe(
                    anomaliler.sort_values(by="Satir_Tutari", ascending=False),
                    use_container_width=True,
                    hide_index=True
                )

        elif aktif_sekme == "🛍️ Kategori & Ürün Analizi":
            st.title("🛍️ Kategori ve Ürün Performansı")
            secilen_kategori = st.selectbox("Kategori Seçin", ["Tümü"] + list(df["Kategori"].unique()))
            
            filtreli_df = df if secilen_kategori == "Tümü" else df[df["Kategori"] == secilen_kategori]
                
            urun_satis = filtreli_df.groupby("Urun_Adi")["Satis_Miktari"].sum().nlargest(10).reset_index()
            fig_urun = px.bar(urun_satis, x='Satis_Miktari', y='Urun_Adi', orientation='h', title="En Çok Satan Ürünler")
            fig_urun.update_layout(yaxis={'categoryorder':'total ascending'})
            st.plotly_chart(fig_urun, use_container_width=True)

        elif aktif_sekme == "📑 Detaylı Veri Tablosu":
            st.title("📑 Tüm Hareketler (Ham Veri)")
            st.dataframe(df, use_container_width=True, hide_index=True)