from __future__ import annotations

import base64
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# ============================================================
# KONFIGURASI APLIKASI & PENCARIAN LOGO
# ============================================================

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR / "data"

LOGO_CANDIDATES = [
    APP_DIR / "logo.png",
    Path.cwd() / "logo.png",
    APP_DIR / "assets" / "logo.png",
]
LOGO_PATH = next((p for p in LOGO_CANDIDATES if p.is_file()), None)

st.set_page_config(
    page_title="Manyar Auto Service | Business Intelligence",
    page_icon=str(LOGO_PATH) if LOGO_PATH else None,
    layout="wide",
    initial_sidebar_state="expanded",
)

SERVICE_FILE = "dashboard_service.csv"
INVENTORY_FILE = "dashboard_inventory.csv"
USAGE_FILE = "dashboard_usage.csv"

SERVICE_REQUIRED = {
    "id_servis",
    "tanggal_servis",
    "bulan",
    "jenis_pelanggan",
    "jenis_servis",
    "kategori_kerusakan",
    "tingkat_keparahan",
    "jumlah_item_rencana",
    "status_acc",
    "durasi_pengerjaan_menit",
    "estimasi_menit",
    "selisih_estimasi",
    "biaya_sparepart",
    "waktu_antre_menit",
}

INVENTORY_REQUIRED = {
    "kode_sparepart",
    "nama_sparepart",
    "kategori_sparepart",
    "stok_awal",
    "stok_masuk",
    "stok_keluar",
    "stok_akhir",
    "stok_minimum",
}

USAGE_REQUIRED = {
    "id_penggunaan",
    "id_servis",
    "tanggal_servis",
    "kode_sparepart",
    "nama_sparepart",
    "jumlah",
    "harga_satuan",
    "total_biaya_sparepart",
}

# ============================================================
# PALET WARNA
# Merah = branding saja (tab, aksen UI). Grafik memakai DARK + abu senada.
# ============================================================

MAS_RED = "#E60000"
MAS_RED_DARK = "#DC2626"
MAS_RED_SOFT = "#FEF2F2"
MAS_RED_BORDER = "#FECACA"
BG_PAGE = "#F8F9FA"
BG_CARD = "#FFFFFF"
BORDER_LIGHT = "#E5E7EB"
DARK = "#1F2937"
MUTED = "#919191"

# Skala warna grafik (satu keluarga: slate/abu kebiruan gelap)
CH_DARK = DARK          # utama
CH_700 = "#374151"
CH_600 = "#4B5563"
CH_500 = "#6B7280"
CH_400 = "#9CA3AF"
CH_300 = "#D1D5DB"

# Palet grafik: SEMUA grafik memakai perpaduan dua warna ini
CHART_LIGHT = "#BCCDE0"   # batang/irisan biasa, nilai rendah
CHART_MID = "#869DB9"     # tingkat menengah (campuran keduanya)
CHART_DARK = "#4F6D92"    # sorotan, nilai utama, garis

# Target awal MAPE: hanya garis acuan target uji, bukan klaim capaian
MAPE_TARGET_UJI = 10.0

# Batas kekurangan stok (terhadap stok minimum) untuk warna merah pada grafik stok kritis
STOCK_HIGH_RATIO = 0.5

# Singkatan bulan bahasa Indonesia untuk label sumbu X yang seragam
BULAN_ID = {
    1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "Mei", 6: "Jun",
    7: "Jul", 8: "Agu", 9: "Sep", 10: "Okt", 11: "Nov", 12: "Des",
}


# ============================================================
# CUSTOM SVG ICONS (SINGLE-LINE AGAR AMAN DI MARKDOWN)
# ============================================================

def svg_icon(name: str, color: str = "currentColor", size: int = 18) -> str:
    icons = {
        "inventory": (
            f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"></path>'
            f'<polyline points="3.27 6.96 12 12.01 20.73 6.96"></polyline>'
            f'<line x1="12" y1="22.08" x2="12" y2="12"></line></svg>'
        ),
        "info": (
            f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            f'<circle cx="12" cy="12" r="10"></circle>'
            f'<line x1="12" y1="16" x2="12" y2="12"></line>'
            f'<line x1="12" y1="8" x2="12.01" y2="8"></line></svg>'
        ),
    }
    return icons.get(name, "")


# ============================================================
# CUSTOM CSS (LAYOUT DIBUAT LEBIH RINGKAS)
# ============================================================

st.markdown(
    f"""<style>
.stApp {{
    background-color: {BG_PAGE};
    color: {DARK};
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}}
header[data-testid="stHeader"] {{
    background-color: rgba(248, 249, 250, 0.85);
    backdrop-filter: blur(6px);
}}
.block-container {{
    padding-top: 4rem !important;
    padding-bottom: 1.5rem !important;
    padding-left: 2rem !important;
    padding-right: 2rem !important;
    max-width: 1500px;
}}
div[data-testid="stVerticalBlock"] {{
    gap: 1rem;
}}
/* Judul section (div custom, tidak bergantung CSS heading Streamlit) */
.section-title {{
    font-size: 1.05rem;
    font-weight: 700;
    color: {DARK};
    line-height: 1.5;
    margin: 0.7rem 0 0 0;
    padding-bottom: 0.5rem;
}}
[data-testid="stSidebar"] .section-title {{
    margin: 0.2rem 0 0.4rem 0;
    padding-bottom: 0.3rem;
}}
.section-title.sub {{
    font-size: 0.95rem;
    margin-top: 0.4rem;
    padding-bottom: 0.4rem;
}}
/* Grid kartu: tinggi kartu otomatis sama */
.card-grid {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 1rem;
    align-items: stretch;
}}
/* Grafik tampil sebagai kartu agar seragam dengan KPI */
div[data-testid="stPlotlyChart"] {{
    background-color: {BG_CARD};
    border: 1px solid {BORDER_LIGHT};
    border-radius: 10px;
    overflow: hidden;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.02);
}}
[data-testid="stSidebar"] {{
    background-color: {BG_CARD};
    border-right: 1px solid {BORDER_LIGHT};
}}
[data-testid="stSidebar"] .block-container {{
    padding-top: 1.2rem !important;
}}
.sidebar-brand {{
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 2px 2px 12px 2px;
    border-bottom: 1px solid {BORDER_LIGHT};
    margin-bottom: 10px;
}}
.sidebar-brand-title {{
    font-size: 0.95rem;
    font-weight: 700;
    color: {DARK};
    line-height: 1.2;
}}
.sidebar-brand-sub {{
    font-size: 0.72rem;
    color: #6B7280;
    font-weight: 500;
}}
.nav-pill-active {{
    background-color: {MAS_RED_SOFT};
    color: {MAS_RED_DARK};
    border-radius: 10px;
    padding: 8px 12px;
    font-size: 0.88rem;
    font-weight: 600;
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 14px;
}}
[data-testid="stMultiSelectTagsContainer"] [data-tag],
[data-testid="stMultiSelect"] [data-baseweb="tag"] {{
    background-color: {BG_CARD} !important;
    border: 1px solid #D1D5DB !important;
    border-radius: 8px !important;
    color: {DARK} !important;
}}
[data-testid="stMultiSelectTagsContainer"] [data-tag] *,
[data-testid="stMultiSelect"] [data-baseweb="tag"] * {{
    color: {DARK} !important;
    font-weight: 500 !important;
}}
[data-testid="stMultiSelectTagsContainer"] [data-tag] svg,
[data-testid="stMultiSelect"] [data-baseweb="tag"] svg {{
    fill: {DARK} !important;
}}
[data-testid="stMultiSelectTagsContainer"] [data-tag]:hover {{
    border-color: #9CA3AF !important;
}}
div[data-baseweb="select"] > div:focus-within,
div[data-baseweb="input"] > div:focus-within {{
    border-color: {MAS_RED} !important;
    box-shadow: 0 0 0 1px {MAS_RED} !important;
}}
.top-navbar {{
    background-color: {BG_CARD};
    border: 1px solid {BORDER_LIGHT};
    border-radius: 12px;
    padding: 10px 18px;
    margin-bottom: 4px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03);
}}
.top-navbar-left {{
    display: flex;
    align-items: center;
    gap: 14px;
}}
.eyebrow {{
    color: {MAS_RED};
    text-transform: uppercase;
    letter-spacing: 0.08em;
    font-size: 0.68rem;
    font-weight: 700;
    margin-bottom: 2px;
}}
.main-title {{
    font-size: 1.3rem;
    line-height: 1.2;
    font-weight: 700;
    color: {DARK};
    margin: 0;
}}
.subtitle {{
    color: {MUTED};
    font-size: 0.8rem;
    margin-top: 2px;
}}
.status-badge {{
    background-color: {MAS_RED_SOFT};
    color: {MAS_RED_DARK};
    border: 1px solid {MAS_RED_BORDER};
    padding: 5px 12px;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    gap: 6px;
}}
.status-dot {{
    height: 7px;
    width: 7px;
    background-color: {MAS_RED};
    border-radius: 50%;
    display: inline-block;
}}
/* KPI */
div[data-testid="stMetric"] {{
    background-color: {BG_CARD};
    border: 1px solid {BORDER_LIGHT};
    border-radius: 10px;
    padding: 10px 14px;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.02);
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
}}
div[data-testid="stMetric"]:hover {{
    border-color: {MAS_RED_BORDER};
    box-shadow: 0 4px 10px rgba(230, 0, 0, 0.05);
}}
div[data-testid="stMetricLabel"] p {{
    color: #6B7280 !important;
    font-size: 0.78rem !important;
    font-weight: 500 !important;
    white-space: normal !important;
    line-height: 1.2 !important;
}}
div[data-testid="stMetricValue"] div {{
    color: {DARK} !important;
    font-size: 1.3rem !important;
    font-weight: 700 !important;
    line-height: 1.3 !important;
}}

/* ===== Navigasi Tab: merah saat hover & saat aktif ===== */
[data-testid="stTabs"] [role="tab"],
[data-testid="stTabs"] [role="tab"] p,
[data-baseweb="tab"],
[data-baseweb="tab"] p {{
    color: {MUTED} !important;
    font-size: 0.9rem !important;
    font-weight: 500 !important;
}}
[data-testid="stTabs"] [role="tab"]:hover,
[data-testid="stTabs"] [role="tab"]:hover p,
[data-baseweb="tab"]:hover,
[data-baseweb="tab"]:hover p {{
    color: {MAS_RED} !important;
}}
[data-testid="stTabs"] [role="tab"][aria-selected="true"],
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p,
[data-baseweb="tab"][aria-selected="true"],
[data-baseweb="tab"][aria-selected="true"] p {{
    color: {MAS_RED} !important;
    font-weight: 700 !important;
}}
[data-baseweb="tab-highlight"] {{
    background-color: {MAS_RED} !important;
}}

.insight-card {{
    background-color: {BG_CARD};
    border: 1px solid {BORDER_LIGHT};
    border-radius: 10px;
    padding: 12px 14px;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.02);
}}
.insight-kicker {{
    color: {DARK};
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    margin-bottom: 4px;
}}
.insight-title {{
    color: {MAS_RED};
    font-size: 0.95rem;
    font-weight: 700;
    margin-bottom: 4px;
}}
.insight-body {{
    color: #6B7280;
    font-size: 0.8rem;
    line-height: 1.45;
}}
.rec-card {{
    background-color: {BG_CARD};
    border: 1px solid {BORDER_LIGHT};
    border-radius: 10px;
    padding: 12px 14px;
    height: 100%;
}}
.rec-number {{
    display: inline-block;
    background-color: {MAS_RED_SOFT};
    color: {MAS_RED_DARK};
    border: 1px solid {MAS_RED_BORDER};
    font-weight: 700;
    font-size: 0.74rem;
    padding: 2px 9px;
    border-radius: 6px;
    margin-bottom: 6px;
}}
.clean-callout {{
    background-color: {BG_CARD};
    border: 1px solid {BORDER_LIGHT};
    border-radius: 8px;
    padding: 9px 14px;
    margin-top: 6px;
    margin-bottom: 6px;
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 0.82rem;
    color: {DARK};
}}
.stDownloadButton button,
[data-testid="stDownloadButton"] button {{
    background-color: {BG_CARD};
    color: {DARK};
    border: 1px solid #D1D5DB;
    border-radius: 8px;
    font-weight: 500;
    font-size: 0.9rem;
    padding: 0.45rem 1rem;
    box-shadow: none;
    transition: color 0.15s ease, border-color 0.15s ease, background-color 0.15s ease;
}}
.stDownloadButton button p,
[data-testid="stDownloadButton"] button p {{
    color: inherit !important;
}}
.stDownloadButton button:hover,
[data-testid="stDownloadButton"] button:hover {{
    background-color: {MAS_RED_SOFT};
    color: {MAS_RED};
    border-color: {MAS_RED};
}}
</style>""",
    unsafe_allow_html=True,
)


# ============================================================
# FUNGSI BANTU & DATA
# ============================================================

@st.cache_data
def get_logo_base64(path_str: str | None) -> str | None:
    if not path_str:
        return None
    p = Path(path_str)
    if not p.is_file():
        return None
    return base64.b64encode(p.read_bytes()).decode("utf-8")


def locate_data_file(filename: str) -> Path | None:
    candidates = [DATA_DIR / filename, APP_DIR / filename, Path.cwd() / "data" / filename]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


@st.cache_data(show_spinner="Memuat dataset dashboard...")
def read_csv_cached(path_string: str) -> pd.DataFrame:
    return pd.read_csv(path_string)


def load_dataset(filename: str, required: set[str]) -> pd.DataFrame:
    path = locate_data_file(filename)
    if path is None:
        st.error(
            f"File **{filename}** belum ditemukan. "
            f"Letakkan file tersebut di folder `{DATA_DIR.name}/`."
        )
        st.stop()

    try:
        df = read_csv_cached(str(path))
    except Exception as exc:
        st.error(f"Gagal membaca `{filename}`: {exc}")
        st.stop()

    missing = sorted(required.difference(df.columns))
    if missing:
        st.error(
            f"Kolom pada `{filename}` belum sesuai. "
            f"Kolom yang tidak ditemukan: {', '.join(missing)}"
        )
        st.stop()

    return df


def to_numeric_columns(df: pd.DataFrame, columns: Iterable[str]) -> pd.DataFrame:
    for col in columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def rupiah(value: float | int) -> str:
    value = float(value) if pd.notna(value) else 0.0
    if abs(value) >= 1_000_000_000:
        return f"Rp{value / 1_000_000_000:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " miliar"
    if abs(value) >= 1_000_000:
        return f"Rp{value / 1_000_000:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " juta"
    return "Rp" + f"{value:,.0f}".replace(",", ".")


def angka(value: float | int, decimals: int = 0) -> str:
    if pd.isna(value):
        return "—"
    return f"{value:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def bulan_label(ym: str) -> str:
    """'2026-05' -> 'Mei 2026' (format bulan seragam untuk semua grafik)."""
    try:
        year, month = str(ym).split("-")[:2]
        return f"{BULAN_ID[int(month)]} {year}"
    except (ValueError, KeyError):
        return str(ym)


def juta_label(value: float | int) -> str:
    """Format label biaya: 882345678 -> 'Rp882,3 jt' (hindari 'M' yang terbaca Miliar)."""
    if pd.isna(value):
        return "—"
    return "Rp" + angka(value / 1_000_000, 1) + " jt"


def section_title(text: str, sub: bool = False) -> None:
    cls = "section-title sub" if sub else "section-title"
    st.markdown(f'<div class="{cls}">{text}</div>', unsafe_allow_html=True)


def insight_card(kicker: str, title: str, body: str) -> str:
    return (
        f'<div class="insight-card">'
        f'<div class="insight-kicker">{kicker}</div>'
        f'<div class="insight-title">{title}</div>'
        f'<div class="insight-body">{body}</div>'
        f'</div>'
    )


def card_grid(cards: list[str]) -> None:
    st.markdown(
        '<div class="card-grid">' + "".join(cards) + '</div>',
        unsafe_allow_html=True,
    )


def render_callout(icon_name: str, content_html: str) -> None:
    html = (
        f'<div class="clean-callout">'
        f'{svg_icon(icon_name, CH_500, 18)}'
        f'<div>{content_html}</div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def chart_layout(fig, height: int = 300):
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=24, t=42, b=10),
        paper_bgcolor=BG_CARD,
        plot_bgcolor=BG_CARD,
        font=dict(color=DARK, family="Inter, Arial, sans-serif", size=12),
        title_font=dict(size=14, color=DARK),
        legend_title_text="",
        hoverlabel=dict(bgcolor="white", font_color=DARK, bordercolor=BORDER_LIGHT),
        separators=",.",  # desimal koma, pemisah ribuan titik (format Indonesia)
    )
    axis_title = dict(size=12, color=CH_500)
    fig.update_xaxes(showgrid=False, linecolor=BORDER_LIGHT, automargin=True,
                     title_font=axis_title, tickfont=dict(size=11))
    fig.update_yaxes(gridcolor="#F3F4F6", zeroline=False, automargin=True,
                     title_font=axis_title, tickfont=dict(size=11))
    return fig


# ============================================================
# MEMUAT DATASET HASIL ETL NOTEBOOK
# ============================================================

service = load_dataset(SERVICE_FILE, SERVICE_REQUIRED)
inventory = load_dataset(INVENTORY_FILE, INVENTORY_REQUIRED)
usage = load_dataset(USAGE_FILE, USAGE_REQUIRED)

service["tanggal_servis"] = pd.to_datetime(service["tanggal_servis"], errors="coerce")
usage["tanggal_servis"] = pd.to_datetime(usage["tanggal_servis"], errors="coerce")

service = to_numeric_columns(
    service,
    [
        "jumlah_item_rencana",
        "durasi_pengerjaan_menit",
        "estimasi_menit",
        "selisih_estimasi",
        "biaya_sparepart",
        "waktu_antre_menit",
    ],
)
inventory = to_numeric_columns(
    inventory,
    ["stok_awal", "stok_masuk", "stok_keluar", "stok_akhir", "stok_minimum"],
)
usage = to_numeric_columns(
    usage,
    ["jumlah", "harga_satuan", "total_biaya_sparepart"],
)

service["status_acc"] = service["status_acc"].astype(str).str.strip()
service["kategori_kerusakan"] = service["kategori_kerusakan"].astype(str).str.strip()
service["tingkat_keparahan"] = service["tingkat_keparahan"].astype(str).str.strip()

service["bulan"] = service["tanggal_servis"].dt.strftime("%Y-%m")
usage["bulan"] = usage["tanggal_servis"].dt.strftime("%Y-%m")

inventory["kritis"] = inventory["stok_akhir"] <= inventory["stok_minimum"]
inventory["selisih_stok"] = inventory["stok_akhir"] - inventory["stok_minimum"]

if service["tanggal_servis"].notna().sum() == 0:
    st.error("Kolom tanggal_servis tidak memiliki tanggal valid.")
    st.stop()


# ============================================================
# SIDEBAR: BRANDING WEB & FILTER GLOBAL
# ============================================================

logo_b64 = get_logo_base64(str(LOGO_PATH) if LOGO_PATH else None)

with st.sidebar:
    if logo_b64:
        brand_html = (
            f'<div class="sidebar-brand">'
            f'<img src="data:image/png;base64,{logo_b64}" width="40" style="border-radius: 6px; object-fit: contain;">'
            f'<div>'
            f'<div class="sidebar-brand-title">Manyar Auto Service</div>'
            f'<div class="sidebar-brand-sub">BI &amp; Analytics Portal</div>'
            f'</div></div>'
        )
        st.markdown(brand_html, unsafe_allow_html=True)
    else:
        st.markdown("## Manyar Auto Service")
        st.caption("BI & Analytics Portal")

    section_title("Filter Data")

    valid_dates = service["tanggal_servis"].dropna()
    min_date = valid_dates.min().date()
    max_date = valid_dates.max().date()

    selected_dates = st.date_input(
        "Rentang tanggal servis",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
        format="DD/MM/YYYY",
    )

    if isinstance(selected_dates, (tuple, list)):
        if len(selected_dates) == 2:
            start_date, end_date = selected_dates
        elif len(selected_dates) == 1:
            start_date = end_date = selected_dates[0]
        else:
            start_date, end_date = min_date, max_date
    else:
        start_date = end_date = selected_dates

    category_options = sorted(service["kategori_kerusakan"].dropna().unique().tolist())
    severity_order = ["Ringan", "Sedang", "Berat"]
    available_severity = [
        item for item in severity_order
        if item in service["tingkat_keparahan"].dropna().unique()
    ]
    available_severity += sorted(
        set(service["tingkat_keparahan"].dropna().unique()) - set(available_severity)
    )

    selected_categories = st.multiselect(
        "Kategori pekerjaan/kerusakan",
        options=category_options,
        default=category_options,
    )
    selected_severities = st.multiselect(
        "Tingkat keparahan",
        options=available_severity,
        default=available_severity,
    )

mask = (
    service["tanggal_servis"].dt.date.between(start_date, end_date)
    & service["kategori_kerusakan"].isin(selected_categories)
    & service["tingkat_keparahan"].isin(selected_severities)
)
filtered = service.loc[mask].copy()

usage["id_servis"] = usage["id_servis"].astype(str)
filtered_service_ids = set(filtered["id_servis"].astype(str))
usage_mask = (
    usage["tanggal_servis"].dt.date.between(start_date, end_date)
    & usage["id_servis"].isin(filtered_service_ids)
)
filtered_usage = usage.loc[usage_mask].copy()

filtered_inventory = inventory.copy()
critical_inventory = filtered_inventory.loc[
    filtered_inventory["kritis"]
].sort_values("selisih_stok")


# ============================================================
# HEADER ALA TOPBAR WEB MANYAR AUTO SERVICE
# ============================================================

logo_html = (
    f'<img src="data:image/png;base64,{logo_b64}" width="44" style="object-fit: contain;">'
    if logo_b64
    else ""
)
jumlah_terfilter_str = angka(len(filtered))

header_html = (
    f'<div class="top-navbar">'
    f'<div class="top-navbar-left">'
    f'{logo_html}'
    f'<div>'
    f'<div class="eyebrow">CV. MANYAR AUTO SERVICE</div>'
    f'<div class="main-title">Business Intelligence Dashboard</div>'
    f'<div class="subtitle">Monitoring performa servis, akurasi estimasi pengerjaan, biaya sparepart, dan stok inventori.</div>'
    f'</div></div>'
    f'<div><span class="status-badge"><span class="status-dot"></span>'
    f'Periode: {start_date.strftime("%d/%m/%Y")} – {end_date.strftime("%d/%m/%Y")} ({jumlah_terfilter_str} servis)'
    f'</span></div></div>'
)
st.markdown(header_html, unsafe_allow_html=True)


# ============================================================
# KPI: ENAM INDIKATOR (SATU BARIS)
# ============================================================

total_servis = len(filtered)
jumlah_acc = int(filtered["status_acc"].eq("ACC").sum())
acc_rate = (jumlah_acc / total_servis * 100) if total_servis else 0.0

filtered_acc = filtered.loc[
    filtered["status_acc"].eq("ACC")
    & filtered["durasi_pengerjaan_menit"].notna()
].copy()

avg_duration = (
    filtered_acc["durasi_pengerjaan_menit"].mean()
    if not filtered_acc.empty else np.nan
)

valid_mape = filtered_acc.loc[
    filtered_acc["estimasi_menit"].notna()
    & (filtered_acc["durasi_pengerjaan_menit"] > 0)
].copy()

if not valid_mape.empty:
    mape = (
        (
            valid_mape["estimasi_menit"]
            - valid_mape["durasi_pengerjaan_menit"]
        ).abs()
        / valid_mape["durasi_pengerjaan_menit"]
    ).mean() * 100
else:
    mape = np.nan

critical_count = int(filtered_inventory["kritis"].sum())
inventory_count = len(filtered_inventory)
total_cost = filtered["biaya_sparepart"].fillna(0).sum()

section_title("Ringkasan Indikator Utama")

kpi = st.columns(6)
kpi[0].metric(
    "Total Servis",
    angka(total_servis),
    help="Jumlah record servis sesuai filter."
)
kpi[1].metric(
    "ACC Rate",
    f"{angka(acc_rate, 2)}%",
    help=f"Tingkat persetujuan: {angka(jumlah_acc)} servis ACC dari {angka(total_servis)} servis."
)
kpi[2].metric(
    "Rata-Rata Durasi Pengerjaan",
    f"{angka(avg_duration, 1)} menit" if pd.notna(avg_duration) else "—",
    help="Rata-rata durasi hanya dihitung pada servis ACC yang memiliki durasi aktual."
)
kpi[3].metric(
    "MAPE Estimasi",
    f"{angka(mape, 2)}%" if pd.notna(mape) else "—",
    help=(
        "Mean Absolute Percentage Error pada servis ACC dengan durasi dan estimasi valid. "
        "Target awal MAPE < 10% adalah target uji, bukan klaim capaian saat ini; "
        "evaluasi dilakukan pada transaksi riil."
    ),
)
kpi[4].metric(
    "Stok Kritis",
    f"{critical_count} / {inventory_count}",
    help="Snapshot inventori: stok akhir <= stok minimum. Tidak terpengaruh filter servis."
)
kpi[5].metric(
    "Total Biaya Sparepart",
    rupiah(total_cost),
    help="Jumlah biaya sparepart yang terhubung dengan servis sesuai filter."
)


# ============================================================
# NAVIGASI HALAMAN (TABS GARIS BAWAH MERAH)
# ============================================================

tab1, tab2, tab3 = st.tabs([
    "Ringkasan & Insight",
    "Analisis Operasional",
    "Inventori & Keputusan",
])


# ============================================================
# HALAMAN 1: RINGKASAN DAN INSIGHT
# ============================================================

with tab1:
    if filtered.empty:
        st.info("Tidak ada servis yang sesuai dengan filter saat ini. Ubah filter pada sidebar.")
    else:
        col_a, col_b = st.columns([1.5, 1])

        with col_a:
            monthly = (
                filtered.assign(
                    bulan=filtered["tanggal_servis"].dt.to_period("M").astype(str)
                )
                .groupby("bulan", as_index=False)
                .agg(total_servis=("id_servis", "count"))
                .sort_values("bulan")
            )
            monthly["bulan_label"] = monthly["bulan"].map(bulan_label)

            fig_month = px.line(
                monthly,
                x="bulan_label",
                y="total_servis",
                markers=True,
                title="Tren Jumlah Servis per Bulan",
                labels={
                    "bulan_label": "Bulan",
                    "total_servis": "Jumlah Servis",
                },
            )
            fig_month.update_traces(
                line=dict(color=CHART_DARK, width=3),
                marker=dict(size=8, color=CHART_DARK),
                cliponaxis=False,
            )
            y_min = monthly["total_servis"].min()
            y_max = monthly["total_servis"].max()
            fig_month.update_yaxes(range=[max(0, y_min - 4), y_max * 1.12])
            fig_month.update_xaxes(
                type="category",
                categoryorder="array",
                categoryarray=monthly["bulan_label"].tolist(),
            )
            chart_layout(fig_month, 290)
            st.plotly_chart(fig_month, use_container_width=True)

        with col_b:
            status_df = (
                filtered["status_acc"]
                .value_counts()
                .rename_axis("status")
                .reset_index(name="jumlah")
            )
            fig_status = px.pie(
                status_df,
                names="status",
                values="jumlah",
                hole=0.62,
                title="Komposisi Persetujuan Servis (ACC)",
                color="status",
                color_discrete_map={
                    "ACC": CHART_DARK,
                    "Tidak ACC": CHART_LIGHT,
                },
            )
            fig_status.update_traces(
                textposition="inside",
                textinfo="percent",
                insidetextorientation="horizontal",
            )
            chart_layout(fig_status, 290)
            st.plotly_chart(fig_status, use_container_width=True)

        section_title("Insight Utama")

        cat_duration = (
            filtered_acc.groupby("kategori_kerusakan")
            .agg(
                rata2_durasi=("durasi_pengerjaan_menit", "mean"),
                jumlah=("id_servis", "count"),
            )
            .dropna()
            .sort_values("rata2_durasi", ascending=False)
        )

        cards = []

        if not cat_duration.empty:
            highest = cat_duration.iloc[0]
            lowest = cat_duration.iloc[-1]
            highest_name = cat_duration.index[0]
            lowest_name = cat_duration.index[-1]
            cards.append(insight_card(
                "Durasi Pekerjaan",
                f"{highest_name}: {angka(highest['rata2_durasi'], 1)} menit",
                f"Rata-rata durasi tertinggi pada filter terpilih. "
                f"Terendah adalah {lowest_name} ({angka(lowest['rata2_durasi'], 1)} menit). "
                "Gunakan kategori pekerjaan sebagai acuan estimasi."
            ))
        else:
            cards.append(insight_card(
                "Durasi Pekerjaan",
                "Belum tersedia",
                "Tidak ada servis ACC berdurasi valid pada filter terpilih."
            ))

        tidak_acc = total_servis - jumlah_acc
        cards.append(insight_card(
            "Persetujuan Servis",
            f"ACC Rate {angka(acc_rate, 1)}%",
            f"{angka(jumlah_acc)} dari {angka(total_servis)} servis berstatus ACC; "
            f"{angka(tidak_acc)} servis tidak ACC pada filter terpilih."
        ))

        if not critical_inventory.empty:
            first_critical = critical_inventory.iloc[0]
            gap = abs(float(first_critical["selisih_stok"]))
            cards.append(insight_card(
                "Prioritas Inventori",
                f"{critical_count} dari {inventory_count} item kritis",
                f"Kekurangan terbesar pada {first_critical['nama_sparepart']}: "
                f"stok akhir {angka(first_critical['stok_akhir'])}, minimum "
                f"{angka(first_critical['stok_minimum'])}, selisih {angka(gap)} unit."
            ))
        else:
            cards.append(insight_card(
                "Prioritas Inventori",
                "Tidak ada item kritis",
                "Seluruh stok akhir berada di atas stok minimum pada snapshot inventori."
            ))

        card_grid(cards)

        if not monthly.empty:
            busiest = monthly.loc[monthly["total_servis"].idxmax()]
            quietest = monthly.loc[monthly["total_servis"].idxmin()]
            render_callout(
                "info",
                f'<b>Aktivitas Bulanan:</b> Bulan tersibuk adalah <b>{busiest["bulan_label"]}</b> '
                f'({angka(busiest["total_servis"])} servis), sedangkan terendah '
                f'<b>{quietest["bulan_label"]}</b> ({angka(quietest["total_servis"])} servis).'
            )

    section_title("Rekomendasi Keputusan")

    names = (
        ", ".join(critical_inventory["nama_sparepart"].head(3).astype(str).tolist())
        if not critical_inventory.empty
        else "Tidak ada item kritis saat ini"
    )
    rec1_html = (
        f'<div class="rec-card">'
        f'<span class="rec-number">1. Prioritas Stok Kritis</span>'
        f'<p style="font-size:0.82rem; color:{DARK}; margin-bottom:4px;">'
        f'<b>Pelaksana:</b> Admin gudang &amp; owner. Verifikasi kebutuhan dan <i>lead time</i> pemasok untuk: <b>{names}</b>.'
        f'</p>'
        f'<p style="font-size:0.8rem; color:#6B7280; margin:0;">'
        f'<b>Target uji:</b> Item kritis turun dari {critical_count} menjadi 0 dalam satu bulan setelah verifikasi.'
        f'</p></div>'
    )
    rec2_html = (
        f'<div class="rec-card">'
        f'<span class="rec-number">2. Perbaikan Estimasi Servis</span>'
        f'<p style="font-size:0.82rem; color:{DARK}; margin-bottom:4px;">'
        f'<b>Pelaksana:</b> Admin bengkel. Gunakan kategori pekerjaan dan tingkat keparahan sebagai masukan estimasi awal.'
        f'</p>'
        f'<p style="font-size:0.8rem; color:#6B7280; margin:0;">'
        f'<b>Ukuran keberhasilan:</b> Evaluasi MAPE pada transaksi aktual; target uji MAPE &lt; 10%.'
        f'</p></div>'
    )
    rec3_html = (
        f'<div class="rec-card">'
        f'<span class="rec-number">3. Validasi Transaksi Aktual</span>'
        f'<p style="font-size:0.82rem; color:{DARK}; margin-bottom:4px;">'
        f'<b>Pelaksana:</b> Owner &amp; tim administrasi. Kumpulkan transaksi aktual untuk menguji ulang pola statistik.'
        f'</p>'
        f'<p style="font-size:0.8rem; color:#6B7280; margin:0;">'
        f'<b>Ukuran keberhasilan:</b> Tersedia minimal tiga bulan data aktual dari sistem web yang siap divalidasi.'
        f'</p></div>'
    )
    card_grid([rec1_html, rec2_html, rec3_html])


# ============================================================
# HALAMAN 2: ANALISIS OPERASIONAL
# ============================================================

with tab2:
    section_title("Analisis Durasi dan Aktivitas Servis")

    if filtered.empty:
        st.info("Tidak ada data operasional pada filter terpilih.")
    else:
        op_left, op_right = st.columns(2)

        with op_left:
            category_duration = (
                filtered_acc.groupby("kategori_kerusakan", as_index=False)
                .agg(
                    rata2_durasi=("durasi_pengerjaan_menit", "mean"),
                    jumlah_servis=("id_servis", "count"),
                )
                .sort_values("rata2_durasi", ascending=True)
            )

            if not category_duration.empty:
                fig_category = px.bar(
                    category_duration,
                    x="rata2_durasi",
                    y="kategori_kerusakan",
                    orientation="h",
                    text="rata2_durasi",
                    title="Rata-rata Durasi per Kategori Kerusakan",
                    labels={
                        "rata2_durasi": "Durasi Rata-rata (menit)",
                        "kategori_kerusakan": "Kategori Kerusakan",
                    },
                    hover_data={"jumlah_servis": True},
                    color="rata2_durasi",
                    color_continuous_scale=[CHART_LIGHT, CHART_DARK],
                )
                fig_category.update_traces(
                    texttemplate="%{x:.1f}",
                    textposition="outside",
                    cliponaxis=False,
                )
                fig_category.update_xaxes(range=[0, category_duration["rata2_durasi"].max() * 1.18])
                fig_category.update_coloraxes(showscale=False)
                chart_layout(fig_category, 320)
                st.plotly_chart(fig_category, use_container_width=True)
            else:
                st.info("Belum tersedia durasi ACC untuk grafik kategori.")

        with op_right:
            severity_order_local = ["Ringan", "Sedang", "Berat"]
            severity_duration = (
                filtered_acc.groupby("tingkat_keparahan", as_index=False)
                .agg(
                    rata2_durasi=("durasi_pengerjaan_menit", "mean"),
                    jumlah_servis=("id_servis", "count"),
                )
            )
            severity_duration["urutan"] = severity_duration["tingkat_keparahan"].map(
                {name: i for i, name in enumerate(severity_order_local)}
            )
            severity_duration = severity_duration.sort_values("urutan")

            if not severity_duration.empty:
                fig_severity = px.bar(
                    severity_duration,
                    x="tingkat_keparahan",
                    y="rata2_durasi",
                    text="rata2_durasi",
                    title="Rata-rata Durasi per Tingkat Keparahan",
                    labels={
                        "tingkat_keparahan": "Tingkat Keparahan",
                        "rata2_durasi": "Durasi Rata-rata (menit)",
                    },
                    hover_data={"jumlah_servis": True},
                    color="tingkat_keparahan",
                    color_discrete_map={
                        "Ringan": CHART_LIGHT,
                        "Sedang": CHART_MID,
                        "Berat": CHART_DARK,
                    },
                )
                fig_severity.update_traces(
                    texttemplate="%{y:.1f}",
                    textposition="outside",
                    cliponaxis=False,
                )
                fig_severity.update_yaxes(range=[0, severity_duration["rata2_durasi"].max() * 1.15])
                fig_severity.update_layout(showlegend=False)
                chart_layout(fig_severity, 320)
                st.plotly_chart(fig_severity, use_container_width=True)
            else:
                st.info("Belum tersedia durasi ACC untuk grafik keparahan.")

        # ---------- Evaluasi akurasi estimasi vs aktual per kategori ----------
        section_title("Evaluasi Akurasi Estimasi Waktu")

        mape_src = filtered_acc.loc[
            filtered_acc["estimasi_menit"].notna()
            & (filtered_acc["durasi_pengerjaan_menit"] > 0)
        ].copy()
        mape_src["ape"] = (
            (mape_src["estimasi_menit"] - mape_src["durasi_pengerjaan_menit"]).abs()
            / mape_src["durasi_pengerjaan_menit"]
            * 100
        )
        mape_cat = (
            mape_src.groupby("kategori_kerusakan", as_index=False)
            .agg(
                mape=("ape", "mean"),
                jumlah_servis=("id_servis", "count"),
                rata_estimasi=("estimasi_menit", "mean"),
                rata_aktual=("durasi_pengerjaan_menit", "mean"),
            )
            .sort_values("mape", ascending=True)
        )

        if not mape_cat.empty:
            mape_max = max(float(mape_cat["mape"].max()), MAPE_TARGET_UJI)

            fig_mape = go.Figure(
                go.Bar(
                    x=mape_cat["mape"],
                    y=mape_cat["kategori_kerusakan"],
                    orientation="h",
                    marker_color=CHART_DARK,
                    text=[f"{angka(v, 2)}%" for v in mape_cat["mape"]],
                    textposition="outside",
                    cliponaxis=False,
                    customdata=mape_cat[
                        ["jumlah_servis", "rata_estimasi", "rata_aktual"]
                    ].to_numpy(),
                    hovertemplate=(
                        "<b>%{y}</b><br>"
                        "MAPE: %{x:.2f}%<br>"
                        "Jumlah servis: %{customdata[0]:,.0f}<br>"
                        "Rata-rata estimasi: %{customdata[1]:.1f} mnt<br>"
                        "Rata-rata aktual: %{customdata[2]:.1f} mnt<extra></extra>"
                    ),
                )
            )
            fig_mape.add_vline(
                x=MAPE_TARGET_UJI,
                line_width=1.5,
                line_dash="dash",
                line_color=CH_500,
                annotation_text=f"Target uji: {angka(MAPE_TARGET_UJI, 0)}%",
                annotation_position="top",
                annotation_font=dict(size=11, color=CH_500),
            )
            fig_mape.update_layout(
                title_text="MAPE Estimasi Waktu per Kategori Kerusakan"
            )
            fig_mape.update_xaxes(
                title_text="MAPE (%)",
                range=[0, mape_max * 1.2],
            )
            fig_mape.update_yaxes(title_text="Kategori Kerusakan")
            chart_layout(fig_mape, 320)
            fig_mape.update_layout(margin=dict(l=10, r=24, t=58, b=10))
            st.plotly_chart(fig_mape, use_container_width=True)
            st.caption(
                "MAPE per kategori dihitung dari servis ACC yang memiliki durasi aktual dan estimasi valid. "
                "Garis putus-putus menandai target awal MAPE < 10% sebagai target uji, bukan klaim capaian saat ini; "
                "evaluasi dilakukan pada transaksi riil."
            )
        else:
            st.info("Belum tersedia data estimasi dan durasi ACC untuk evaluasi.")

        # ---------- Biaya dan penggunaan sparepart ----------
        section_title("Tren Biaya dan Penggunaan Sparepart")
        usage_by_month = (
            filtered_usage.assign(
                bulan=filtered_usage["tanggal_servis"].dt.to_period("M").astype(str)
            )
            .groupby("bulan", as_index=False)
            .agg(
                total_biaya=("total_biaya_sparepart", "sum"),
                total_penggunaan=("jumlah", "sum"),
            )
            .sort_values("bulan")
        )

        if not usage_by_month.empty:
            col_u1, col_u2 = st.columns(2)
            with col_u1:
                usage_by_month["bulan_label"] = usage_by_month["bulan"].map(bulan_label)
                usage_by_month["biaya_juta"] = usage_by_month["total_biaya"] / 1_000_000
                usage_by_month["label_juta"] = usage_by_month["total_biaya"].apply(juta_label)

                # Sorot bulan dengan biaya tertinggi, sisanya abu muda
                peak_cost = usage_by_month["total_biaya"].max()
                cost_colors = [
                    CHART_DARK if v == peak_cost else CHART_LIGHT
                    for v in usage_by_month["total_biaya"]
                ]

                cost_fig = go.Figure(
                    go.Bar(
                        x=usage_by_month["bulan_label"],
                        y=usage_by_month["biaya_juta"],
                        text=usage_by_month["label_juta"],
                        textposition="outside",
                        cliponaxis=False,
                        marker_color=cost_colors,
                        hovertemplate="<b>%{x}</b><br>Total biaya: %{text}<extra></extra>",
                    )
                )
                cost_fig.update_layout(title_text="Total Biaya Sparepart per Bulan")
                cost_fig.update_xaxes(
                    title_text="Bulan",
                    type="category",
                    categoryorder="array",
                    categoryarray=usage_by_month["bulan_label"].tolist(),
                )
                cost_fig.update_yaxes(
                    title_text="Biaya Sparepart (Rp juta)",
                    tickformat=",.0f",
                    range=[0, usage_by_month["biaya_juta"].max() * 1.18],
                )
                chart_layout(cost_fig, 300)
                st.plotly_chart(cost_fig, use_container_width=True)

            with col_u2:
                top_parts = (
                    filtered_usage.groupby("nama_sparepart", as_index=False)
                    .agg(total_penggunaan=("jumlah", "sum"))
                    .nlargest(10, "total_penggunaan")
                    .sort_values("total_penggunaan", ascending=True)
                )

                if not top_parts.empty:
                    # Sorot 3 sparepart teratas (3 baris terakhir karena urut naik)
                    n_bars = len(top_parts)
                    part_colors = [
                        CHART_DARK if i >= n_bars - 3 else CHART_LIGHT
                        for i in range(n_bars)
                    ]

                    parts_fig = go.Figure(
                        go.Bar(
                            x=top_parts["total_penggunaan"],
                            y=top_parts["nama_sparepart"],
                            orientation="h",
                            text=[angka(v) for v in top_parts["total_penggunaan"]],
                            textposition="outside",
                            cliponaxis=False,
                            marker_color=part_colors,
                            hovertemplate="<b>%{y}</b><br>Total penggunaan: %{text} unit<extra></extra>",
                        )
                    )
                    parts_fig.update_layout(
                        title_text="Top 10 Sparepart Paling Sering Digunakan"
                    )
                    parts_fig.update_xaxes(
                        title_text="Total Penggunaan (unit)",
                        range=[0, top_parts["total_penggunaan"].max() * 1.18],
                    )
                    parts_fig.update_yaxes(title_text="Nama Sparepart")
                    chart_layout(parts_fig, 300)
                    st.plotly_chart(parts_fig, use_container_width=True)
        else:
            st.info("Tidak ada catatan penggunaan sparepart pada periode terpilih.")

        # ---------- Tabel ringkasan (durasi terlama di baris pertama) ----------
        section_title("Ringkasan Tabel per Kategori Kerusakan")
        if not category_duration.empty:
            table_duration = category_duration.sort_values("rata2_durasi", ascending=False)
            st.dataframe(
                table_duration.drop(columns=["urutan"], errors="ignore"),
                hide_index=True,
                use_container_width=True,
                column_config={
                    "kategori_kerusakan": st.column_config.TextColumn("Kategori Pekerjaan/Kerusakan"),
                    "rata2_durasi": st.column_config.NumberColumn("Rata-rata Durasi (menit)", format="%.2f"),
                    "jumlah_servis": st.column_config.NumberColumn("Jumlah Servis", format="%d"),
                },
            )


# ============================================================
# HALAMAN 3: INVENTORI DAN KEPUTUSAN
# ============================================================

with tab3:
    section_title("Monitoring Inventori Sparepart")
    st.caption(
        "Data inventori merupakan snapshot akhir periode. "
        "Status kritis didefinisikan sebagai stok akhir <= stok minimum."
    )

    inv_a, inv_b, inv_c = st.columns(3)
    inv_a.metric("Total Item Terdaftar", f"{angka(inventory_count)} item")
    inv_b.metric("Item Stok Kritis", f"{angka(critical_count)} item")
    critical_pct = (critical_count / inventory_count * 100) if inventory_count else 0
    inv_c.metric("Proporsi Item Kritis", f"{angka(critical_pct, 1)}%")

    if not critical_inventory.empty:
        section_title("Daftar Item Kritis yang Perlu Diverifikasi", sub=True)
        table = critical_inventory[
            [
                "kode_sparepart",
                "nama_sparepart",
                "stok_akhir",
                "stok_minimum",
                "selisih_stok",
            ]
        ].rename(
            columns={
                "kode_sparepart": "Kode",
                "nama_sparepart": "Nama Sparepart",
                "stok_akhir": "Stok Akhir",
                "stok_minimum": "Stok Minimum",
                "selisih_stok": "Selisih",
            }
        )
        st.dataframe(
            table,
            hide_index=True,
            use_container_width=True,
            column_config={
                "Stok Akhir": st.column_config.NumberColumn(format="%d unit"),
                "Stok Minimum": st.column_config.NumberColumn(format="%d unit"),
                "Selisih": st.column_config.NumberColumn(format="%d unit"),
            },
        )

        stock_df = critical_inventory.sort_values("selisih_stok").copy()
        stock_df["rasio_kekurangan"] = np.where(
            stock_df["stok_minimum"] > 0,
            (stock_df["stok_minimum"] - stock_df["stok_akhir"]) / stock_df["stok_minimum"],
            0.0,
        )
        label_high = f"Kekurangan ≥ {int(STOCK_HIGH_RATIO * 100)}% dari minimum"
        label_mid = f"Kekurangan < {int(STOCK_HIGH_RATIO * 100)}% dari minimum"
        stock_df["tingkat"] = np.where(
            stock_df["rasio_kekurangan"] >= STOCK_HIGH_RATIO, label_high, label_mid
        )

        fig_stock = px.bar(
            stock_df,
            x="selisih_stok",
            y="nama_sparepart",
            orientation="h",
            text="selisih_stok",
            color="tingkat",
            color_discrete_map={label_high: CHART_DARK, label_mid: CHART_LIGHT},
            title="Kesenjangan Stok Akhir terhadap Batas Minimum",
            labels={
                "selisih_stok": "Stok Akhir - Stok Minimum (unit)",
                "nama_sparepart": "Nama Sparepart",
            },
        )
        fig_stock.update_traces(
            texttemplate="%{x:.0f}",
            textposition="outside",
            cliponaxis=False,
        )
        chart_layout(fig_stock, 320)
        fig_stock.update_layout(
            legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1)
        )
        st.plotly_chart(fig_stock, use_container_width=True)
        st.caption(
            f"Warna menunjukkan tingkat kekurangan stok terhadap stok minimum: "
            f"biru tua jika kekurangan ≥ {int(STOCK_HIGH_RATIO * 100)}%, biru muda jika kurang dari itu."
        )
    else:
        st.success("Tidak ada item dengan stok akhir di bawah atau sama dengan stok minimum.")

    section_title("Seluruh Data Inventori", sub=True)
    all_inventory = inventory[
        [
            "kode_sparepart",
            "nama_sparepart",
            "kategori_sparepart",
            "stok_awal",
            "stok_masuk",
            "stok_keluar",
            "stok_akhir",
            "stok_minimum",
            "selisih_stok",
            "kritis",
        ]
    ].copy()

    st.dataframe(
        all_inventory.sort_values(["kritis", "selisih_stok"], ascending=[False, True]),
        hide_index=True,
        use_container_width=True,
        height=318,
        column_config={
            "kode_sparepart": st.column_config.TextColumn("Kode"),
            "nama_sparepart": st.column_config.TextColumn("Nama Sparepart"),
            "kategori_sparepart": st.column_config.TextColumn("Kategori"),
            "stok_awal": st.column_config.NumberColumn("Stok Awal", format="%d"),
            "stok_masuk": st.column_config.NumberColumn("Stok Masuk", format="%d"),
            "stok_keluar": st.column_config.NumberColumn("Stok Keluar", format="%d"),
            "stok_akhir": st.column_config.NumberColumn("Stok Akhir", format="%d"),
            "stok_minimum": st.column_config.NumberColumn("Stok Minimum", format="%d"),
            "selisih_stok": st.column_config.NumberColumn("Selisih Stok", format="%d"),
            "kritis": st.column_config.CheckboxColumn("Kritis"),
        },
    )

    if not critical_inventory.empty:
        priority_item = critical_inventory.iloc[0]
        render_callout(
            "inventory",
            f'<b>Prioritas Verifikasi:</b> <b>{priority_item["nama_sparepart"]}</b> '
            f'({priority_item["kode_sparepart"]}) memiliki stok akhir '
            f'{angka(priority_item["stok_akhir"])} unit, sedangkan stok minimum '
            f'{angka(priority_item["stok_minimum"])} unit (kekurangan {angka(abs(priority_item["selisih_stok"]))} unit). '
            f'Admin gudang dan owner perlu memeriksa kebutuhan aktual serta <i>lead time</i> pemasok.'
        )

    dl_inv, _ = st.columns([1, 3])
    with dl_inv:
        st.download_button(
            "Unduh Tabel Inventori (.CSV)",
            data=inventory.to_csv(index=False).encode("utf-8-sig"),
            file_name="inventori_dashboard.csv",
            mime="text/csv",
            use_container_width=True,
        )


# ============================================================
# DOWNLOAD DATA TERFILTER DAN FOOTER
# ============================================================

st.divider()
download_col1, download_col2, _ = st.columns([1.2, 1.5, 2.3])

with download_col1:
    st.download_button(
        "Unduh Data Servis Terfilter (.CSV)",
        data=filtered.to_csv(index=False).encode("utf-8-sig"),
        file_name="servis_terfilter.csv",
        mime="text/csv",
        disabled=filtered.empty,
        use_container_width=True,
    )

with download_col2:
    st.download_button(
        "Unduh Penggunaan Sparepart Terfilter (.CSV)",
        data=filtered_usage.to_csv(index=False).encode("utf-8-sig"),
        file_name="penggunaan_sparepart_terfilter.csv",
        mime="text/csv",
        disabled=filtered_usage.empty,
        use_container_width=True,
    )

st.caption(
    "Copyright © 2026 CV. Manyar Auto Service. All rights reserved."
)