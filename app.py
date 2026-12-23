import html
import io
import json
import re
from datetime import datetime
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


# ==============================================================================
# 1. CONFIGURAÇÃO DA PÁGINA & CSS RESPONSIVO (MESMO ESTILO DO CRIA-GRÁFICO)
# ==============================================================================
st.set_page_config(
    page_title="Calculadora do Km Rodado",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CSS_GLOBAL = """
<style>
    html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"], .block-container {
        overflow-anchor: none !important;
    }
    header[data-testid="stHeader"] {
        background: transparent !important;
    }
    html body:not(#_cg) [data-testid="stAppViewContainer"],
    html body:not(#_cg) [data-testid="stApp"] {
        background:
            radial-gradient(ellipse 68% 44% at 50% 0%, rgba(14, 78, 138, 0.34), transparent 70%),
            radial-gradient(ellipse 46% 36% at 88% 34%, rgba(2, 132, 199, 0.16), transparent 70%),
            #020B18 !important;
    }
    [data-testid="stMainBlockContainer"],
    .block-container {
        padding-top: 3.2rem !important;
        padding-bottom: 5rem !important;
        max-width: 1400px;
    }
    .cg-header-card {
        background: linear-gradient(135deg, rgba(10, 26, 46, 0.96) 0%, rgba(12, 34, 58, 0.92) 100%);
        border: 1px solid rgba(56, 189, 248, 0.34);
        border-radius: 16px;
        padding: 20px 26px;
        margin-bottom: 12px;
        box-shadow: 0 8px 26px rgba(2, 6, 23, 0.45);
        box-sizing: border-box;
    }
    .cg-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 7px 16px;
        border-radius: 999px;
        font-size: 0.85rem;
        font-weight: 600;
        background: rgba(14, 165, 233, 0.14);
        border: 1px solid rgba(56, 189, 248, 0.56);
        color: #BAE6FD;
        white-space: nowrap;
    }
    .cg-badge-green {
        background: rgba(16, 185, 129, 0.16);
        border-color: rgba(52, 211, 153, 0.55);
        color: #6EE7B7;
    }
    .cg-kpi-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
        gap: 12px;
        margin: 10px 0 14px 0;
    }
    .cg-kpi-card {
        background: linear-gradient(180deg, rgba(11, 24, 52, 0.95), rgba(7, 15, 34, 0.98));
        border: 1px solid rgba(59, 130, 246, 0.34);
        border-radius: 13px;
        padding: 14px 16px;
        box-shadow: 0 6px 20px rgba(2, 6, 23, 0.38), inset 0 1px 0 rgba(147, 197, 253, 0.08);
    }
    .cg-kpi-card.win {
        border-color: rgba(52, 211, 153, 0.55);
        background: linear-gradient(180deg, rgba(11, 44, 42, 0.90), rgba(7, 22, 30, 0.96));
    }
    .cg-kpi-label {
        font-size: 0.78rem;
        color: #94A3B8;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.03em;
    }
    .cg-kpi-value {
        font-size: 1.48rem;
        font-weight: 800;
        color: #F8FAFC;
        margin-top: 4px;
        font-variant-numeric: tabular-nums;
    }
    .cg-kpi-value.green {
        color: #4ADE80;
    }
    .cg-kpi-sub {
        font-size: 0.80rem;
        color: #93C5FD;
        margin-top: 3px;
    }
    /* Expanders */
    div[data-testid="stExpander"] {
        border: 1px solid rgba(59, 130, 246, 0.42) !important;
        border-radius: 14px !important;
        background:
            radial-gradient(ellipse 72% 46% at 28% 38%, rgba(30, 64, 175, 0.20), transparent 70%),
            linear-gradient(180deg, rgba(11, 22, 48, 0.96), rgba(7, 13, 30, 0.98)) !important;
        box-shadow: 0 10px 30px rgba(2, 6, 23, 0.50), inset 0 1px 0 rgba(147, 197, 253, 0.10);
    }
    div[data-testid="stExpander"] > details > summary {
        background: linear-gradient(180deg, rgba(15, 33, 74, 0.92), rgba(10, 22, 50, 0.95)) !important;
        border-radius: 13px !important;
        padding: 0.68rem 1rem !important;
    }
    div[data-testid="stExpander"] > details[open] > summary {
        border-radius: 13px 13px 0 0 !important;
        border-bottom: 1px solid rgba(59, 130, 246, 0.26) !important;
    }
    div[data-testid="stExpander"] > details > summary p {
        font-weight: 600 !important;
        color: #F8FAFC !important;
    }
    /* Abas em formato pílula */
    .stTabs [data-baseweb="tab-list"],
    div[data-testid="stTabs"] [data-baseweb="tab-list"] {
        gap: 8px !important;
        border-bottom: none !important;
        padding-bottom: 6px !important;
        flex-wrap: wrap !important;
    }
    .stTabs [data-baseweb="tab-border"],
    .stTabs [data-baseweb="tab-highlight"] {
        display: none !important;
        height: 0 !important;
    }
    .stTabs button[data-baseweb="tab"] {
        border-radius: 10px !important;
        padding: 8px 16px !important;
        color: #94A3B8 !important;
        background: rgba(11, 28, 49, 0.65) !important;
        border: 1px solid rgba(96, 165, 250, 0.20) !important;
        font-weight: 600 !important;
    }
    .stTabs button[data-baseweb="tab"]:hover {
        color: #E2E8F0 !important;
        border-color: rgba(56, 189, 248, 0.45) !important;
    }
    .stTabs button[data-baseweb="tab"][aria-selected="true"] {
        background: linear-gradient(180deg, rgba(30, 64, 138, 0.64), rgba(15, 35, 82, 0.84)) !important;
        border: 1px solid rgba(56, 189, 248, 0.62) !important;
        color: #F8FAFC !important;
        box-shadow: 0 0 16px rgba(56, 189, 248, 0.24), inset 0 1px 0 rgba(191, 219, 254, 0.22) !important;
    }
    /* Inputs */
    div[data-testid="stWidgetLabel"] p {
        font-weight: 600 !important;
        color: #E2E8F0 !important;
    }
    div[data-testid="stTextInput"] div[data-baseweb="input"],
    div[data-testid="stNumberInput"] div[data-baseweb="input"],
    div[data-testid="stTextArea"] div[data-baseweb="textarea"] {
        background: linear-gradient(180deg, rgba(19, 31, 60, 0.80), rgba(12, 22, 46, 0.90)) !important;
        border: 1px solid rgba(96, 165, 250, 0.30) !important;
        border-radius: 10px !important;
    }
    div[data-testid="stTextInput"] input,
    div[data-testid="stNumberInput"] input,
    div[data-testid="stTextArea"] textarea {
        background: transparent !important;
        color: #F8FAFC !important;
    }
    /* Tabelas HTML estilizadas dark-blue */
    .cg-tbl-card {
        border: 1px solid rgba(59, 130, 246, 0.36);
        border-radius: 12px;
        background: linear-gradient(180deg, rgba(10, 21, 46, 0.94), rgba(7, 14, 32, 0.97));
        box-shadow: 0 8px 26px rgba(2, 6, 23, 0.45);
        overflow-x: auto;
        margin: 8px 0 14px 0;
    }
    table.cg-tbl {
        width: 100%;
        border-collapse: separate;
        border-spacing: 0;
        font-size: 0.89rem;
        color: #E2E8F0;
    }
    table.cg-tbl thead th {
        background: linear-gradient(180deg, rgba(16, 33, 72, 0.98), rgba(11, 24, 54, 0.98));
        border-bottom: 1px solid rgba(59, 130, 246, 0.30);
        color: #CBD5E1;
        font-weight: 700;
        padding: 11px 14px;
        white-space: nowrap;
        text-align: center;
    }
    table.cg-tbl thead th.cg-grp-sm {
        background: linear-gradient(180deg, rgba(120, 53, 15, 0.82), rgba(88, 38, 12, 0.86));
        color: #FDE68A;
    }
    table.cg-tbl thead th.cg-grp-cm {
        background: linear-gradient(180deg, rgba(14, 62, 112, 0.92), rgba(11, 44, 82, 0.95));
        color: #BAE6FD;
    }
    table.cg-tbl tbody td {
        padding: 10px 14px;
        border-bottom: 1px solid rgba(59, 130, 246, 0.14);
        white-space: nowrap;
    }
    table.cg-tbl tbody tr:nth-child(even) {
        background: rgba(14, 27, 58, 0.72);
    }
    table.cg-tbl tbody tr:hover {
        background: rgba(30, 58, 138, 0.32);
    }
    table.cg-tbl td.cg-num {
        text-align: right;
        font-variant-numeric: tabular-nums;
    }
    table.cg-tbl td.cg-win {
        color: #4ADE80;
        font-weight: 800;
    }
    table.cg-tbl td.cg-center {
        text-align: center;
    }
    .cg-pill {
        display: inline-block;
        padding: 2px 10px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
        white-space: nowrap;
    }
    .cg-pill-ok {
        background: rgba(16, 185, 129, 0.18);
        border: 1px solid rgba(52, 211, 153, 0.48);
        color: #6EE7B7;
    }
    .cg-pill-warn {
        background: rgba(245, 158, 11, 0.18);
        border: 1px solid rgba(251, 191, 36, 0.50);
        color: #FDE68A;
    }
    .cg-pill-bad {
        background: rgba(239, 68, 68, 0.18);
        border: 1px solid rgba(248, 113, 113, 0.52);
        color: #FECACA;
    }
    .cg-pill-info {
        background: rgba(30, 58, 138, 0.46);
        border: 1px solid rgba(96, 165, 250, 0.36);
        color: #BAE6FD;
    }
    button[data-testid="stBaseButton-primary"],
    button[kind="primary"] {
        background: linear-gradient(90deg, #38BDF8 0%, #0EA5E9 50%, #0284C7 100%) !important;
        border: 1px solid rgba(125, 211, 252, 0.70) !important;
        border-radius: 10px !important;
        color: #FFFFFF !important;
        font-weight: 700 !important;
    }
    button[data-testid="stBaseButton-secondary"],
    button[kind="secondary"] {
        background: linear-gradient(180deg, rgba(24, 42, 84, 0.82), rgba(14, 26, 56, 0.90)) !important;
        border: 1px solid rgba(96, 165, 250, 0.35) !important;
        border-radius: 9px !important;
        color: #E2E8F0 !important;
    }
    @media (max-width: 768px) {
        .block-container {
            padding-left: 0.7rem !important;
            padding-right: 0.7rem !important;
            padding-top: 1rem !important;
        }
        .cg-header-card {
            padding: 14px 16px;
        }
    }
</style>
"""
st.markdown(CSS_GLOBAL, unsafe_allow_html=True)


# ==============================================================================
# 2. DADOS PADRÃO (IDÊNTICOS ÀS IMAGENS DO EXCEL)
# ==============================================================================
CONFIG_PADRAO: Dict[str, Any] = {
    "veiculo": "FORD FOCUS HATCH 1.6 2013",
    "km_atual": 226000.0,
    "preco_gasolina": 5.94,
    "preco_etanol": 3.89,
    "consumo_cidade_gas": 9.7,
    "consumo_cidade_eta": 6.5,
    "consumo_rodovia_gas": 11.7,
    "consumo_rodovia_eta": 9.2,
    "km_viagem": 485.0,
    "pedagios": 40.10,
    "notas": "bico e vela quando trocar? qual o preço?",
}

MANUTENCAO_PADRAO: List[Dict[str, Any]] = [
    {"Item": "Óleo motor + Filtro do óleo", "Preço (R$)": 270.00, "Intervalo (km)": 10000.0, "Observação": ""},
    {"Item": "Filtro de ar do motor", "Preço (R$)": 80.00, "Intervalo (km)": 10000.0, "Observação": ""},
    {"Item": "Alinhamento e balanceamento", "Preço (R$)": 160.00, "Intervalo (km)": 10000.0, "Observação": "Rodízio de pneu em X"},
    {"Item": "Filtro de combustível", "Preço (R$)": 30.00, "Intervalo (km)": 10000.0, "Observação": ""},
    {"Item": "Filtro do ar condicionado", "Preço (R$)": 30.00, "Intervalo (km)": 10000.0, "Observação": ""},
    {"Item": "Fluído de freio", "Preço (R$)": 80.00, "Intervalo (km)": 20000.0, "Observação": ""},
    {"Item": "Pastilha de freio / Limpeza do freio", "Preço (R$)": 450.00, "Intervalo (km)": 30000.0, "Observação": "Verificar a cada 10.000 km"},
    {"Item": "Pneu (4 pneus + mão de obra)", "Preço (R$)": 1492.22, "Intervalo (km)": 40000.0, "Observação": ""},
    {"Item": "Kit Correia dentada", "Preço (R$)": 352.00, "Intervalo (km)": 40000.0, "Observação": ""},
    {"Item": "Fluído do radiador", "Preço (R$)": 30.00, "Intervalo (km)": 40000.0, "Observação": ""},
    {"Item": "Fluído da Transmissão / Direção Hidráulica", "Preço (R$)": 150.00, "Intervalo (km)": 40000.0, "Observação": ""},
    {"Item": "Correia do alternador", "Preço (R$)": 225.00, "Intervalo (km)": 40000.0, "Observação": ""},
    {"Item": "Velas de ignição", "Preço (R$)": 300.00, "Intervalo (km)": 40000.0, "Observação": ""},
    {"Item": "Discos de freio / sensor de combustível (bóia)", "Preço (R$)": 750.00, "Intervalo (km)": 60000.0, "Observação": ""},
    {"Item": "Óleo do câmbio", "Preço (R$)": 350.00, "Intervalo (km)": 80000.0, "Observação": ""},
    {"Item": "Bomba d'água", "Preço (R$)": 300.00, "Intervalo (km)": 75000.0, "Observação": ""},
]

AGENDA_PADRAO: List[Dict[str, Any]] = [
    {"Item": "Encerar", "Próxima Troca (km)": None, "Data / Observação": "a partir de 01/27"},
    {"Item": "Bateria", "Próxima Troca (km)": None, "Data / Observação": "Troquei 11/03/24"},
    {"Item": "Revisão Completa", "Próxima Troca (km)": 250000.0, "Data / Observação": ""},
    {"Item": "Óleo motor + Filtro do óleo", "Próxima Troca (km)": None, "Data / Observação": "Troquei dia 11/12/2026 (xxx km)"},
    {"Item": "Filtro de ar do motor", "Próxima Troca (km)": 234000.0, "Data / Observação": ""},
    {"Item": "Alinhamento e balanceamento, rodízio de pneu em X", "Próxima Troca (km)": 234000.0, "Data / Observação": ""},
    {"Item": "Filtro do combustível", "Próxima Troca (km)": 234000.0, "Data / Observação": ""},
    {"Item": "Filtro do ar condicionado", "Próxima Troca (km)": 234000.0, "Data / Observação": ""},
    {"Item": "Fluído de freio", "Próxima Troca (km)": 234000.0, "Data / Observação": ""},
    {"Item": "Pastilha de freio / Limpeza do freio", "Próxima Troca (km)": 234000.0, "Data / Observação": ""},
    {"Item": "Discos de freio", "Próxima Troca (km)": 234000.0, "Data / Observação": ""},
    {"Item": "Pneu", "Próxima Troca (km)": 250000.0, "Data / Observação": ""},
    {"Item": "Kit Correia dentada", "Próxima Troca (km)": 250000.0, "Data / Observação": ""},
    {"Item": "Fluído do radiador", "Próxima Troca (km)": 250000.0, "Data / Observação": "Completando a 250.000 km"},
    {"Item": "Fluído da Transmissão / Direção Hidráulica", "Próxima Troca (km)": 250000.0, "Data / Observação": "Completando a 250.000 km"},
    {"Item": "Correia do alternador", "Próxima Troca (km)": 250000.0, "Data / Observação": ""},
    {"Item": "Velas de ignição", "Próxima Troca (km)": 250000.0, "Data / Observação": ""},
    {"Item": "Óleo do câmbio", "Próxima Troca (km)": 250000.0, "Data / Observação": ""},
    {"Item": "Bomba d'água", "Próxima Troca (km)": 250000.0, "Data / Observação": ""},
]


# ==============================================================================
# 3. FUNÇÕES AUXILIARES & CÁLCULOS
# ==============================================================================
def fmt_brl(valor: float, casas: int = 2) -> str:
    s = f"{float(valor):,.{casas}f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_num(valor: float, casas: int = 0) -> str:
    s = f"{float(valor):,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def inicializar_estado() -> None:
    if "cfg" not in st.session_state:
        st.session_state["cfg"] = dict(CONFIG_PADRAO)
    if "df_manut" not in st.session_state:
        st.session_state["df_manut"] = pd.DataFrame(MANUTENCAO_PADRAO)
    if "df_agenda" not in st.session_state:
        st.session_state["df_agenda"] = pd.DataFrame(AGENDA_PADRAO)
    if "wseq" not in st.session_state:
        st.session_state["wseq"] = 1


def calcular_manutencao(df_raw: pd.DataFrame) -> pd.DataFrame:
    df = df_raw.copy()
    if df.empty:
        df["Custo / km (R$)"] = pd.Series(dtype=float)
        df["% do Total"] = pd.Series(dtype=float)
        return df

    preco = pd.to_numeric(df["Preço (R$)"], errors="coerce").fillna(0.0)
    km = pd.to_numeric(df["Intervalo (km)"], errors="coerce").fillna(0.0)
    custo_km = np.where(km > 0, preco / km, 0.0)
    total = float(np.sum(custo_km))
    df["Custo / km (R$)"] = custo_km
    df["% do Total"] = np.where(total > 0, (custo_km / total) * 100.0, 0.0)
    return df


def gerar_excel_completo(
    cfg: Dict[str, Any],
    df_resumo: pd.DataFrame,
    df_manut_calc: pd.DataFrame,
    df_agenda_calc: pd.DataFrame,
) -> bytes:
    buf = io.BytesIO()
    df_params = pd.DataFrame(
        [
            {"Parâmetro": "Veículo", "Valor": cfg["veiculo"]},
            {"Parâmetro": "Km Atual", "Valor": cfg["km_atual"]},
            {"Parâmetro": "Preço Gasolina (R$)", "Valor": cfg["preco_gasolina"]},
            {"Parâmetro": "Preço Etanol (R$)", "Valor": cfg["preco_etanol"]},
            {"Parâmetro": "Consumo Cidade Gasolina (km/L)", "Valor": cfg["consumo_cidade_gas"]},
            {"Parâmetro": "Consumo Cidade Etanol (km/L)", "Valor": cfg["consumo_cidade_eta"]},
            {"Parâmetro": "Consumo Rodovia Gasolina (km/L)", "Valor": cfg["consumo_rodovia_gas"]},
            {"Parâmetro": "Consumo Rodovia Etanol (km/L)", "Valor": cfg["consumo_rodovia_eta"]},
            {"Parâmetro": "Km da Viagem", "Valor": cfg["km_viagem"]},
            {"Parâmetro": "Pedágios (R$)", "Valor": cfg["pedagios"]},
            {"Parâmetro": "Observações", "Valor": cfg.get("notas", "")},
        ]
    )
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df_params.to_excel(writer, index=False, sheet_name="Parametros")
        df_resumo.to_excel(writer, index=False, sheet_name="Resumo_Custos")
        df_manut_calc.to_excel(writer, index=False, sheet_name="Manutencao_Km")
        df_agenda_calc.to_excel(writer, index=False, sheet_name="Agenda_Trocas")
    return buf.getvalue()


def _safe_div(a: float, b: float) -> float:
    return (float(a) / float(b)) if b and float(b) > 0 else 0.0


# ==============================================================================
# 4. APLICAÇÃO PRINCIPAL
# ==============================================================================
def main() -> None:
    inicializar_estado()
    cfg = st.session_state["cfg"]
    wseq = st.session_state["wseq"]

    # Calcula manutenção atual para usar em todas as abas e no cabeçalho
    df_manut_calc = calcular_manutencao(st.session_state["df_manut"])
    custo_manut_km = float(df_manut_calc["Custo / km (R$)"].sum()) if not df_manut_calc.empty else 0.0

    # Cálculos de combustível
    km_cid_gas = _safe_div(cfg["preco_gasolina"], cfg["consumo_cidade_gas"])
    km_cid_eta = _safe_div(cfg["preco_etanol"], cfg["consumo_cidade_eta"])
    km_rod_gas = _safe_div(cfg["preco_gasolina"], cfg["consumo_rodovia_gas"])
    km_rod_eta = _safe_div(cfg["preco_etanol"], cfg["consumo_rodovia_eta"])

    pct_etanol_gas = _safe_div(cfg["preco_etanol"], cfg["preco_gasolina"]) * 100.0
    breakeven_cid = _safe_div(cfg["consumo_cidade_eta"], cfg["consumo_cidade_gas"]) * 100.0
    breakeven_rod = _safe_div(cfg["consumo_rodovia_eta"], cfg["consumo_rodovia_gas"]) * 100.0

    vencedor_cid = "Etanol" if km_cid_eta < km_cid_gas else "Gasolina"
    vencedor_rod = "Etanol" if km_rod_eta < km_rod_gas else "Gasolina"

    # Cabeçalho principal
    st.markdown(
        f"""
        <div class="cg-header-card">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;">
                <div>
                    <h1 style="margin:0;font-size:1.55rem;font-weight:800;color:#F8FAFC;line-height:1.2;">
                        🚗 {html.escape(str(cfg["veiculo"]))}
                    </h1>
                    <div style="color:#94A3B8;font-size:0.92rem;margin-top:4px;">
                        Calculadora do Preço do Km Rodado (Combustível + Manutenção + Pedágios) e Agenda de Revisões
                    </div>
                </div>
                <div style="display:flex;gap:8px;flex-wrap:wrap;">
                    <span class="cg-badge">🧭 {fmt_num(cfg["km_atual"], 0)} km</span>
                    <span class="cg-badge cg-badge-green">Cidade: {vencedor_cid} · Rodovia: {vencedor_rod}</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    aba_calc, aba_manut, aba_agenda, aba_dados = st.tabs(
        [
            "🧮 Calculadora de Km & Viagem",
            "🔧 Manutenção (R$/km)",
            "📅 Agenda (Trocar com o Km)",
            "💾 Salvar / Exportar",
        ]
    )

    # ==========================================================================
    # ABA 1 — CALCULADORA DE KM & VIAGEM
    # ==========================================================================
    with aba_calc:
        with st.expander("⚙️ Parâmetros do Carro, Combustível e Viagem", expanded=True):
            c_v1, c_v2, c_v3, c_v4 = st.columns([2.2, 1.1, 1.0, 1.0])
            cfg["veiculo"] = c_v1.text_input("Veículo", value=str(cfg["veiculo"]), key=f"inp_veiculo_{wseq}")
            cfg["km_atual"] = c_v2.number_input("Km atual do carro", min_value=0.0, value=float(cfg["km_atual"]), step=500.0, format="%.0f", key=f"inp_km_at_{wseq}")
            cfg["preco_gasolina"] = c_v3.number_input("Gasolina (R$/L)", min_value=0.01, value=float(cfg["preco_gasolina"]), step=0.05, format="%.2f", key=f"inp_pgas_{wseq}")
            cfg["preco_etanol"] = c_v4.number_input("Etanol (R$/L)", min_value=0.01, value=float(cfg["preco_etanol"]), step=0.05, format="%.2f", key=f"inp_peta_{wseq}")

            p1, p2, p3, p4, p5, p6 = st.columns(6)
            cfg["consumo_cidade_gas"] = p1.number_input("Cidade Gas. (km/L)", min_value=0.1, value=float(cfg["consumo_cidade_gas"]), step=0.1, format="%.1f", key=f"inp_ccg_{wseq}")
            cfg["consumo_cidade_eta"] = p2.number_input("Cidade Eta. (km/L)", min_value=0.1, value=float(cfg["consumo_cidade_eta"]), step=0.1, format="%.1f", key=f"inp_cce_{wseq}")
            cfg["consumo_rodovia_gas"] = p3.number_input("Rodovia Gas. (km/L)", min_value=0.1, value=float(cfg["consumo_rodovia_gas"]), step=0.1, format="%.1f", key=f"inp_crg_{wseq}")
            cfg["consumo_rodovia_eta"] = p4.number_input("Rodovia Eta. (km/L)", min_value=0.1, value=float(cfg["consumo_rodovia_eta"]), step=0.1, format="%.1f", key=f"inp_cre_{wseq}")
            cfg["km_viagem"] = p5.number_input("Km da viagem", min_value=0.0, value=float(cfg["km_viagem"]), step=10.0, format="%.0f", key=f"inp_kmv_{wseq}")
            cfg["pedagios"] = p6.number_input("Pedágios (R$)", min_value=0.0, value=float(cfg["pedagios"]), step=1.0, format="%.2f", key=f"inp_ped_{wseq}")

        # Recalcula com os valores editados
        km_cid_gas = _safe_div(cfg["preco_gasolina"], cfg["consumo_cidade_gas"])
        km_cid_eta = _safe_div(cfg["preco_etanol"], cfg["consumo_cidade_eta"])
        km_rod_gas = _safe_div(cfg["preco_gasolina"], cfg["consumo_rodovia_gas"])
        km_rod_eta = _safe_div(cfg["preco_etanol"], cfg["consumo_rodovia_eta"])

        km_cid_gas_cm = km_cid_gas + custo_manut_km
        km_cid_eta_cm = km_cid_eta + custo_manut_km
        km_rod_gas_cm = km_rod_gas + custo_manut_km
        km_rod_eta_cm = km_rod_eta + custo_manut_km

        km_v = float(cfg["km_viagem"])
        ped = float(cfg["pedagios"])
        dif_manut_viagem = km_v * custo_manut_km

        c_cid_gas_sm = km_v * km_cid_gas + ped
        c_cid_eta_sm = km_v * km_cid_eta + ped
        c_rod_gas_sm = km_v * km_rod_gas + ped
        c_rod_eta_sm = km_v * km_rod_eta + ped

        c_cid_gas_cm = c_cid_gas_sm + dif_manut_viagem
        c_cid_eta_cm = c_cid_eta_sm + dif_manut_viagem
        c_rod_gas_cm = c_rod_gas_sm + dif_manut_viagem
        c_rod_eta_cm = c_rod_eta_sm + dif_manut_viagem

        pct_etanol_gas = _safe_div(cfg["preco_etanol"], cfg["preco_gasolina"]) * 100.0
        breakeven_cid = _safe_div(cfg["consumo_cidade_eta"], cfg["consumo_cidade_gas"]) * 100.0
        breakeven_rod = _safe_div(cfg["consumo_rodovia_eta"], cfg["consumo_rodovia_gas"]) * 100.0
        vencedor_cid = "Etanol" if km_cid_eta < km_cid_gas else "Gasolina"
        vencedor_rod = "Etanol" if km_rod_eta < km_rod_gas else "Gasolina"

        # Cards KPI principais
        st.markdown(
            f"""
            <div class="cg-kpi-grid">
                <div class="cg-kpi-card {'win' if pct_etanol_gas < breakeven_cid else ''}">
                    <div class="cg-kpi-label">% Etanol / Gasolina</div>
                    <div class="cg-kpi-value {'green' if pct_etanol_gas < breakeven_rod else ''}">{fmt_num(pct_etanol_gas, 2)}%</div>
                    <div class="cg-kpi-sub">Ideal p/ seu carro: &lt;{fmt_num(breakeven_cid, 1)}% cid. · &lt;{fmt_num(breakeven_rod, 1)}% rod.</div>
                </div>
                <div class="cg-kpi-card">
                    <div class="cg-kpi-label">Manutenção por Km</div>
                    <div class="cg-kpi-value">{fmt_brl(custo_manut_km, 4)}</div>
                    <div class="cg-kpi-sub">{fmt_brl(custo_manut_km * 1000, 2)} a cada 1.000 km</div>
                </div>
                <div class="cg-kpi-card win">
                    <div class="cg-kpi-label">Mais barato (Cidade)</div>
                    <div class="cg-kpi-value green">{vencedor_cid} · {fmt_brl(min(km_cid_gas, km_cid_eta), 2)}/km</div>
                    <div class="cg-kpi-sub">C/ manut.: {fmt_brl(min(km_cid_gas_cm, km_cid_eta_cm), 2)}/km</div>
                </div>
                <div class="cg-kpi-card win">
                    <div class="cg-kpi-label">Mais barato (Rodovia)</div>
                    <div class="cg-kpi-value green">{vencedor_rod} · {fmt_brl(min(km_rod_gas, km_rod_eta), 2)}/km</div>
                    <div class="cg-kpi-sub">C/ manut.: {fmt_brl(min(km_rod_gas_cm, km_rod_eta_cm), 2)}/km</div>
                </div>
                <div class="cg-kpi-card">
                    <div class="cg-kpi-label">Manutenção na viagem</div>
                    <div class="cg-kpi-value">{fmt_brl(dif_manut_viagem, 2)}</div>
                    <div class="cg-kpi-sub">Em {fmt_num(km_v, 0)} km (+ {fmt_brl(ped, 2)} pedágios)</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Tabela comparativa no formato da planilha Excel
        linhas_html = []
        cenarios = [
            ("Cidade", "Gasolina", km_cid_gas, km_cid_gas_cm, c_cid_gas_sm, c_cid_gas_cm, km_cid_gas <= km_cid_eta),
            ("Cidade", "Etanol", km_cid_eta, km_cid_eta_cm, c_cid_eta_sm, c_cid_eta_cm, km_cid_eta < km_cid_gas),
            ("Rodovia", "Gasolina", km_rod_gas, km_rod_gas_cm, c_rod_gas_sm, c_rod_gas_cm, km_rod_gas <= km_rod_eta),
            ("Rodovia", "Etanol", km_rod_eta, km_rod_eta_cm, c_rod_eta_sm, c_rod_eta_cm, km_rod_eta < km_rod_gas),
        ]
        for amb, comb, sm_km, cm_km, sm_tot, cm_tot, venceu in cenarios:
            cls_w = "cg-num cg-win" if venceu else "cg-num"
            selo = ' <span class="cg-pill cg-pill-ok">Mais barato</span>' if venceu else ""
            linhas_html.append(
                f"<tr>"
                f"<td><strong>{amb}</strong></td>"
                f"<td>{comb}{selo}</td>"
                f'<td class="{cls_w}">{fmt_brl(sm_km, 2)}</td>'
                f'<td class="{cls_w}">{fmt_brl(cm_km, 2)}</td>'
                f'<td class="{cls_w}">{fmt_brl(sm_tot, 2)}</td>'
                f'<td class="{cls_w}">{fmt_brl(cm_tot, 2)}</td>'
                f'<td class="cg-num">{fmt_brl(dif_manut_viagem, 2)}</td>'
                f"</tr>"
            )

        st.markdown(
            f"""
            <div class="cg-tbl-card">
                <table class="cg-tbl">
                    <thead>
                        <tr>
                            <th rowspan="2">Ambiente</th>
                            <th rowspan="2">Combustível</th>
                            <th class="cg-grp-sm">Preço do Km<br>(S/ Manutenção)</th>
                            <th class="cg-grp-cm">Preço do Km<br>(C/ Manutenção)</th>
                            <th class="cg-grp-sm">Custo Viagem {fmt_num(km_v, 0)} km<br>(S/ Manutenção + Ped.)</th>
                            <th class="cg-grp-cm">Custo Viagem {fmt_num(km_v, 0)} km<br>(C/ Manutenção + Ped.)</th>
                            <th rowspan="2">Diferença<br>(C/ e S/ Manut.)</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join(linhas_html)}
                    </tbody>
                </table>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Gráficos lado a lado
        g1, g2 = st.columns(2)
        cats_g = ["Cidade<br>Gasolina", "Cidade<br>Etanol", "Rodovia<br>Gasolina", "Rodovia<br>Etanol"]

        with g1:
            fig_km = go.Figure()
            vals_comb = [km_cid_gas, km_cid_eta, km_rod_gas, km_rod_eta]
            vals_man = [custo_manut_km] * 4
            fig_km.add_trace(
                go.Bar(
                    name="Combustível (R$/km)",
                    x=cats_g,
                    y=vals_comb,
                    marker_color=["#38BDF8", "#4ADE80", "#38BDF8", "#4ADE80"],
                    text=[fmt_brl(v, 2) for v in vals_comb],
                    textposition="inside",
                )
            )
            fig_km.add_trace(
                go.Bar(
                    name="Manutenção (R$/km)",
                    x=cats_g,
                    y=vals_man,
                    marker_color="#F59E0B",
                    text=[fmt_brl(v, 2) for v in vals_man],
                    textposition="inside",
                )
            )
            fig_km.update_layout(
                barmode="stack",
                template="plotly_dark",
                paper_bgcolor="rgba(10, 21, 46, 0.72)",
                plot_bgcolor="rgba(15, 23, 42, 0.35)",
                title="Preço por Km — Combustível + Manutenção",
                yaxis_title="R$ / km",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
                margin=dict(l=20, r=20, t=72, b=36),
                height=390,
            )
            st.plotly_chart(fig_km, use_container_width=True, config={"displaylogo": False})

        with g2:
            fig_v = go.Figure()
            vals_sm_v = [km_v * km_cid_gas, km_v * km_cid_eta, km_v * km_rod_gas, km_v * km_rod_eta]
            vals_ped_v = [ped] * 4
            vals_man_v = [dif_manut_viagem] * 4
            fig_v.add_trace(go.Bar(name="Combustível", x=cats_g, y=vals_sm_v, marker_color="#38BDF8"))
            fig_v.add_trace(go.Bar(name="Pedágios", x=cats_g, y=vals_ped_v, marker_color="#A78BFA"))
            fig_v.add_trace(go.Bar(name="Manutenção", x=cats_g, y=vals_man_v, marker_color="#F59E0B"))
            totais_v = [a + b + c for a, b, c in zip(vals_sm_v, vals_ped_v, vals_man_v)]
            fig_v.add_trace(
                go.Scatter(
                    x=cats_g,
                    y=totais_v,
                    mode="text",
                    text=[fmt_brl(v, 2) for v in totais_v],
                    textposition="top center",
                    showlegend=False,
                    hoverinfo="skip",
                    textfont=dict(color="#F8FAFC", size=12),
                )
            )
            fig_v.update_layout(
                barmode="stack",
                template="plotly_dark",
                paper_bgcolor="rgba(10, 21, 46, 0.72)",
                plot_bgcolor="rgba(15, 23, 42, 0.35)",
                title=f"Custo Total da Viagem ({fmt_num(km_v, 0)} km)",
                yaxis_title="R$",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
                margin=dict(l=20, r=20, t=72, b=36),
                height=390,
            )
            st.plotly_chart(fig_v, use_container_width=True, config={"displaylogo": False})

        # Simulador extra de trajeto misto
        with st.expander("🛣️ Simular trajeto misto (ex.: % Cidade e % Rodovia)"):
            pct_rod = st.slider("Percentual rodado em Rodovia (%)", min_value=0, max_value=100, value=60, step=5)
            pct_cid = 100 - pct_rod
            km_r = km_v * (pct_rod / 100.0)
            km_c = km_v * (pct_cid / 100.0)
            tot_misto_gas = km_c * km_cid_gas_cm + km_r * km_rod_gas_cm + ped
            tot_misto_eta = km_c * km_cid_eta_cm + km_r * km_rod_eta_cm + ped
            econ = abs(tot_misto_gas - tot_misto_eta)
            melhor_misto = "Etanol" if tot_misto_eta < tot_misto_gas else "Gasolina"
            mc1, mc2, mc3 = st.columns(3)
            mc1.metric(f"Gasolina ({pct_cid}% cid. / {pct_rod}% rod.)", fmt_brl(tot_misto_gas, 2))
            mc2.metric(f"Etanol ({pct_cid}% cid. / {pct_rod}% rod.)", fmt_brl(tot_misto_eta, 2))
            mc3.metric("Economia escolhendo " + melhor_misto, fmt_brl(econ, 2))

        df_resumo_export = pd.DataFrame(
            [
                {
                    "Ambiente": amb,
                    "Combustível": comb,
                    "R$/km (S/ Manut.)": round(sm_km, 4),
                    "R$/km (C/ Manut.)": round(cm_km, 4),
                    "Viagem S/ Manut. + Ped. (R$)": round(sm_tot, 2),
                    "Viagem C/ Manut. + Ped. (R$)": round(cm_tot, 2),
                    "Diferença Manutenção (R$)": round(dif_manut_viagem, 2),
                }
                for amb, comb, sm_km, cm_km, sm_tot, cm_tot, _ in cenarios
            ]
        )

    # ==========================================================================
    # ABA 2 — MANUTENÇÃO (R$/KM)
    # ==========================================================================
    with aba_manut:
        st.caption(
            "Edite preços, intervalos em km ou adicione/remova linhas diretamente na tabela abaixo. "
            "O custo por km da **Calculadora** é atualizado automaticamente!"
        )
        df_manut_ed = st.data_editor(
            st.session_state["df_manut"],
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            key=f"ed_manut_{wseq}",
            column_config={
                "Item": st.column_config.TextColumn("Item de manutenção", width="large"),
                "Preço (R$)": st.column_config.NumberColumn("Preço (R$)", min_value=0.0, format="R$ %.2f"),
                "Intervalo (km)": st.column_config.NumberColumn("Km que será rodado", min_value=0.0, step=1000.0, format="%.0f km"),
                "Observação": st.column_config.TextColumn("Observação", width="medium"),
            },
        )
        st.session_state["df_manut"] = df_manut_ed
        df_manut_calc = calcular_manutencao(df_manut_ed)
        custo_manut_km = float(df_manut_calc["Custo / km (R$)"].sum()) if not df_manut_calc.empty else 0.0

        mk1, mk2, mk3, mk4 = st.columns(4)
        mk1.metric("Total Manutenção / km", fmt_brl(custo_manut_km, 4))
        mk2.metric("A cada 1.000 km", fmt_brl(custo_manut_km * 1000, 2))
        mk3.metric("A cada 10.000 km", fmt_brl(custo_manut_km * 10000, 2))
        mk4.metric("Soma dos preços (1 ciclo cada)", fmt_brl(float(pd.to_numeric(df_manut_calc["Preço (R$)"], errors="coerce").fillna(0).sum()), 2))

        if not df_manut_calc.empty:
            df_rank = df_manut_calc.copy()
            df_rank["Item"] = df_rank["Item"].fillna("(Sem nome)").astype(str)
            df_rank = df_rank.sort_values("Custo / km (R$)", ascending=True)
            fig_m = go.Figure(
                data=[
                    go.Bar(
                        y=df_rank["Item"],
                        x=df_rank["Custo / km (R$)"],
                        orientation="h",
                        marker_color="#38BDF8",
                        text=[f"{fmt_brl(v, 4)} ({p:.1f}%)" for v, p in zip(df_rank["Custo / km (R$)"], df_rank["% do Total"])],
                        textposition="outside",
                        cliponaxis=False,
                    )
                ]
            )
            fig_m.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(10, 21, 46, 0.72)",
                plot_bgcolor="rgba(15, 23, 42, 0.35)",
                title="Peso de Cada Item no Custo por Km (R$/km)",
                xaxis_title="R$ / km",
                height=max(420, len(df_rank) * 28 + 110),
                margin=dict(l=20, r=120, t=58, b=40),
            )
            st.plotly_chart(fig_m, use_container_width=True, config={"displaylogo": False})

    # ==========================================================================
    # ABA 3 — AGENDA "TROCAR COM O KM"
    # ==========================================================================
    with aba_agenda:
        st.caption(
            f"Comparando automaticamente com o **Km atual do carro: {fmt_num(cfg['km_atual'], 0)} km** "
            "(altere o Km atual na aba Calculadora)."
        )
        df_ag_ed = st.data_editor(
            st.session_state["df_agenda"],
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            key=f"ed_agenda_{wseq}",
            column_config={
                "Item": st.column_config.TextColumn("Item", width="large"),
                "Próxima Troca (km)": st.column_config.NumberColumn("Próxima Troca (km)", min_value=0.0, step=1000.0, format="%.0f km"),
                "Data / Observação": st.column_config.TextColumn("Data / Observação", width="large"),
            },
        )
        st.session_state["df_agenda"] = df_ag_ed

        km_atual = float(cfg["km_atual"])
        linhas_ag_html: List[str] = []
        ag_export_rows: List[Dict[str, Any]] = []
        for _, r in df_ag_ed.iterrows():
            item_s = str(r.get("Item") or "").strip()
            obs_s = str(r.get("Data / Observação") or "").strip()
            prox_raw = r.get("Próxima Troca (km)")
            prox_val: Optional[float] = None
            if prox_raw is not None and not (isinstance(prox_raw, float) and np.isnan(prox_raw)):
                try:
                    prox_val = float(prox_raw)
                except Exception:
                    prox_val = None

            if prox_val is not None and prox_val > 0:
                falta = prox_val - km_atual
                if falta < 0:
                    badge = f'<span class="cg-pill cg-pill-bad">Vencido ({fmt_num(abs(falta), 0)} km)</span>'
                    status_txt = f"Vencido ({fmt_num(abs(falta), 0)} km)"
                elif falta <= 5000:
                    badge = f'<span class="cg-pill cg-pill-warn">Próximo ({fmt_num(falta, 0)} km)</span>'
                    status_txt = f"Faltam {fmt_num(falta, 0)} km"
                else:
                    badge = f'<span class="cg-pill cg-pill-ok">Faltam {fmt_num(falta, 0)} km</span>'
                    status_txt = f"Faltam {fmt_num(falta, 0)} km"
                prox_txt = f"{fmt_num(prox_val, 0)} km"
            else:
                badge = '<span class="cg-pill cg-pill-info">Por data / aviso</span>'
                status_txt = "Por data / aviso"
                prox_txt = "—"

            linhas_ag_html.append(
                f"<tr>"
                f"<td><strong>{html.escape(item_s)}</strong></td>"
                f'<td class="cg-center">{html.escape(prox_txt)}</td>'
                f'<td class="cg-center">{badge}</td>'
                f"<td>{html.escape(obs_s) if obs_s else '—'}</td>"
                f"</tr>"
            )
            ag_export_rows.append(
                {
                    "Item": item_s,
                    "Próxima Troca (km)": prox_val,
                    "Status": status_txt,
                    "Data / Observação": obs_s,
                }
            )
        df_agenda_calc = pd.DataFrame(ag_export_rows)

        st.markdown(
            f"""
            <div class="cg-tbl-card">
                <table class="cg-tbl">
                    <thead>
                        <tr>
                            <th>Item</th>
                            <th>Próxima Troca</th>
                            <th>Status (vs {fmt_num(km_atual, 0)} km)</th>
                            <th>Data / Observação</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join(linhas_ag_html)}
                    </tbody>
                </table>
            </div>
            """,
            unsafe_allow_html=True,
        )

        cfg["notas"] = st.text_area(
            "📝 Lembretes e anotações rápidas",
            value=str(cfg.get("notas") or ""),
            height=90,
            key=f"ta_notas_{wseq}",
        )

    # ==========================================================================
    # ABA 4 — SALVAR / IMPORTAR / EXPORTAR
    # ==========================================================================
    with aba_dados:
        st.info(
            "💡 Como o Streamlit Cloud reinicia a memória depois de um tempo sem uso, "
            "**baixe o Backup (.json)** sempre que fizer alterações importantes para restaurar em 1 clique quando voltar."
        )
        nome_arq = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(cfg["veiculo"])).strip("_") or "meu_carro"
        pacote = {
            "versao": 1,
            "salvo_em": datetime.now().isoformat(timespec="seconds"),
            "cfg": cfg,
            "manutencao": st.session_state["df_manut"].to_dict(orient="records"),
            "agenda": st.session_state["df_agenda"].to_dict(orient="records"),
        }
        bytes_json = json.dumps(pacote, ensure_ascii=False, indent=2).encode("utf-8")
        bytes_xlsx = gerar_excel_completo(cfg, df_resumo_export, df_manut_calc, df_agenda_calc)

        dc1, dc2, dc3 = st.columns(3)
        dc1.download_button(
            "💾 Baixar Backup (.json)",
            data=bytes_json,
            file_name=f"{nome_arq}_backup.json",
            mime="application/json",
            use_container_width=True,
            type="primary",
        )
        dc2.download_button(
            "📊 Exportar Excel (.xlsx)",
            data=bytes_xlsx,
            file_name=f"{nome_arq}_calculadora.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
        dc3.download_button(
            "📄 Exportar Manutenção (.csv)",
            data=df_manut_calc.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"{nome_arq}_manutencao.csv",
            mime="text/csv",
            use_container_width=True,
        )

        st.divider()
        arq_up = st.file_uploader("📥 Restaurar Backup (.json)", type=["json"], key="up_bkp_carro")
        if arq_up is not None:
            sig = f"{arq_up.name}:{arq_up.size}"
            if st.session_state.get("_ultimo_bkp_carro") != sig:
                try:
                    raw = json.loads(arq_up.getvalue().decode("utf-8-sig"))
                    if isinstance(raw.get("cfg"), dict):
                        st.session_state["cfg"] = {**CONFIG_PADRAO, **raw["cfg"]}
                    if isinstance(raw.get("manutencao"), list):
                        st.session_state["df_manut"] = pd.DataFrame(raw["manutencao"])
                    if isinstance(raw.get("agenda"), list):
                        st.session_state["df_agenda"] = pd.DataFrame(raw["agenda"])
                    st.session_state["wseq"] += 1
                    st.session_state["_ultimo_bkp_carro"] = sig
                    st.toast("Backup restaurado com sucesso!", icon="✅")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Erro ao ler o backup: {exc}")

        if st.button("↺ Restaurar dados originais do Ford Focus 2013", use_container_width=False):
            st.session_state["cfg"] = dict(CONFIG_PADRAO)
            st.session_state["df_manut"] = pd.DataFrame(MANUTENCAO_PADRAO)
            st.session_state["df_agenda"] = pd.DataFrame(AGENDA_PADRAO)
            st.session_state["wseq"] += 1
            st.session_state.pop("_ultimo_bkp_carro", None)
            st.toast("Dados restaurados para o padrão da planilha!", icon="↺")
            st.rerun()


if __name__ == "__main__":
    main()
