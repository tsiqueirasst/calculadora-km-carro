import base64
import hashlib
import hmac
import html
import inspect
import io
import json
import math
import os
import re
import secrets
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from calendar import monthrange
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

try:
    from streamlit_searchbox import st_searchbox
    SEARCHBOX_DISPONIVEL = True
except Exception:
    SEARCHBOX_DISPONIVEL = False
    st_searchbox = None

try:
    from veiculos_inmetro import (
        buscar_veiculos_completo,
        buscar_veiculos_inmetro,
        classificar_perfil_manutencao,
        estimar_manutencao_por_veiculo,
        obter_veiculo_inmetro_exato,
        resolver_veiculo_selecionado,
    )
    INMETRO_DISPONIVEL = True
except Exception:
    INMETRO_DISPONIVEL = False
    buscar_veiculos_completo = None  # type: ignore[assignment]
    buscar_veiculos_inmetro = None  # type: ignore[assignment]
    classificar_perfil_manutencao = None  # type: ignore[assignment]
    estimar_manutencao_por_veiculo = None  # type: ignore[assignment]
    obter_veiculo_inmetro_exato = None  # type: ignore[assignment]
    resolver_veiculo_selecionado = None  # type: ignore[assignment]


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
    html body:not(#_cg) header[data-testid="stHeader"] {
        background: transparent !important;
    }
    html body:not(#_cg) header[data-testid="stHeader"],
    html body:not(#_cg) header[data-testid="stHeader"] *,
    html body:not(#_cg) div[data-testid="stDecoration"] {
        pointer-events: none !important;
    }
    html body:not(#_cg) header[data-testid="stHeader"] button,
    html body:not(#_cg) header[data-testid="stHeader"] button *,
    html body:not(#_cg) header[data-testid="stHeader"] a,
    html body:not(#_cg) header[data-testid="stHeader"] a *,
    html body:not(#_cg) header[data-testid="stHeader"] [role="button"],
    html body:not(#_cg) header[data-testid="stHeader"] [role="button"] * {
        pointer-events: auto !important;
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
    .cg-kpi-row-3 {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 12px;
        margin: 10px 0 12px 0;
    }
    .cg-kpi-row-2 {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px;
        margin: 0 0 14px 0;
    }
    .cg-kpi-card {
        background: linear-gradient(180deg, rgba(11, 26, 56, 0.92), rgba(7, 17, 38, 0.96));
        border: 1px solid rgba(56, 189, 248, 0.34);
        border-radius: 12px;
        padding: 15px 16px;
        text-align: center;
        box-shadow: 0 6px 20px rgba(2, 6, 23, 0.36), inset 0 1px 0 rgba(147, 197, 253, 0.08);
    }
    .cg-kpi-card.win {
        border-color: rgba(52, 211, 153, 0.56);
        background: linear-gradient(180deg, rgba(10, 46, 42, 0.90), rgba(7, 25, 31, 0.96));
    }
    .cg-kpi-label {
        font-size: 0.78rem;
        color: #93C5FD;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    .cg-kpi-card.win .cg-kpi-label {
        color: #86EFAC;
    }
    .cg-kpi-value {
        font-size: 1.56rem;
        font-weight: 800;
        color: #F8FAFC;
        margin-top: 5px;
        line-height: 1.2;
        font-variant-numeric: tabular-nums;
    }
    .cg-kpi-value.green {
        color: #4ADE80;
    }
    .cg-kpi-sub {
        font-size: 0.80rem;
        color: #7DD3FC;
        margin-top: 4px;
    }
    .cg-kpi-card.win .cg-kpi-sub {
        color: #6EE7B7;
    }
    /* Cards do Simulador de Trajeto Misto */
    .cg-misto-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 12px;
        margin: 12px 0 0 0;
        padding-bottom: 18px;
    }
    .cg-misto-card {
        background: linear-gradient(180deg, rgba(13, 33, 66, 0.82), rgba(9, 22, 46, 0.92));
        border: 1px solid rgba(56, 189, 248, 0.36);
        border-radius: 12px;
        padding: 15px 14px;
        text-align: center;
        box-shadow: 0 4px 16px rgba(2, 6, 23, 0.30), inset 0 1px 0 rgba(147, 197, 253, 0.08);
    }
    .cg-misto-card.win {
        background: linear-gradient(180deg, rgba(10, 48, 42, 0.88), rgba(7, 28, 32, 0.94));
        border-color: rgba(52, 211, 153, 0.56);
    }
    .cg-misto-label {
        font-size: 0.84rem;
        color: #93C5FD;
        font-weight: 600;
    }
    .cg-misto-card.win .cg-misto-label {
        color: #86EFAC;
    }
    .cg-misto-val {
        font-size: 1.56rem;
        font-weight: 800;
        color: #F8FAFC;
        margin-top: 4px;
        font-variant-numeric: tabular-nums;
    }
    .cg-misto-card.win .cg-misto-val {
        color: #4ADE80;
    }
    /* Expanders (abertura e fechamento instantâneos sem vazamento visual) */
    div[data-testid="stExpander"],
    div[data-testid="stExpander"] > details,
    div[data-testid="stExpander"] > details > div,
    div[data-testid="stExpander"] [data-testid="stExpanderDetails"] {
        animation: none !important;
        transition: none !important;
    }
    div[data-testid="stExpander"] {
        border: 1px solid rgba(56, 189, 248, 0.36) !important;
        border-radius: 13px !important;
        background: linear-gradient(180deg, rgba(8, 25, 52, 0.95), rgba(6, 18, 38, 0.97)) !important;
        box-shadow: 0 8px 24px rgba(2, 6, 23, 0.42), inset 0 1px 0 rgba(147, 197, 253, 0.08);
        overflow: hidden;
    }
    div[data-testid="stExpander"] > details:not([open]) > *:not(summary),
    div[data-testid="stExpander"] > details:not([open]) > div,
    div[data-testid="stExpander"] > details:not([open]) [data-testid="stExpanderDetails"] {
        display: none !important;
        overflow: hidden !important;
        height: 0 !important;
    }
    div[data-testid="stExpander"] > details > summary {
        background: transparent !important;
        border-radius: 12px !important;
        padding: 0.72rem 1rem !important;
    }
    div[data-testid="stExpander"] > details[open] > summary {
        border-radius: 12px 12px 0 0 !important;
        border-bottom: 1px solid rgba(56, 189, 248, 0.24) !important;
        margin-bottom: 4px !important;
    }
    div[data-testid="stExpander"] > details > summary p {
        font-weight: 700 !important;
        color: #F8FAFC !important;
    }
    /* Abas em formato de botões dentro de moldura arredondada (aplicação imediata via CSS, sem piscar) */
    html body:not(#_cg) .cg-sticky-tabs,
    html body:not(#_cg) div[data-testid="stTabs"],
    html body:not(#_cg) div[data-testid="stTabs"] > div,
    html body:not(#_cg) div[data-testid="stTabs"] [data-baseweb="tabs"] {
        overflow: visible !important;
    }
    html body:not(#_cg) .cg-sticky-tablist,
    html body:not(#_cg) div[data-testid="stTabs"] [role="tablist"],
    html body:not(#_cg) div[data-testid="stTabs"] [data-baseweb="tab-list"] {
        position: sticky !important;
        top: 0 !important;
        z-index: 9999 !important;
        pointer-events: auto !important;
        display: flex !important;
        flex-wrap: nowrap !important;
        align-items: stretch !important;
        gap: 10px !important;
        padding: 8px 10px !important;
        margin: 4px 0 12px 0 !important;
        background: linear-gradient(180deg, rgba(8, 22, 46, 0.96), rgba(5, 16, 36, 0.98)) !important;
        border: 1px solid rgba(56, 189, 248, 0.34) !important;
        border-radius: 14px !important;
        box-shadow: 0 8px 24px rgba(2, 6, 23, 0.42), inset 0 1px 0 rgba(147, 197, 253, 0.08) !important;
        backdrop-filter: blur(10px) !important;
        -webkit-backdrop-filter: blur(10px) !important;
        box-sizing: border-box !important;
        width: 100% !important;
        overflow: visible !important;
    }
    html body:not(#_cg) .cg-sticky-tablist::after,
    html body:not(#_cg) .cg-sticky-tablist::before,
    html body:not(#_cg) div[data-testid="stTabs"] [role="tablist"]::after,
    html body:not(#_cg) div[data-testid="stTabs"] [role="tablist"]::before,
    html body:not(#_cg) div[data-testid="stTabs"] [role="tablist"] > div:not([role="tab"]):not(button),
    html body:not(#_cg) div[data-testid="stTabs"] [role="tablist"] > span,
    html body:not(#_cg) div[data-testid="stTabs"] > div > div:not([role="tablist"]):not([role="tabpanel"]):not([data-baseweb="tab-panel"]),
    html body:not(#_cg) .cg-sticky-tablist > div:not([role="tab"]):not(button),
    html body:not(#_cg) .stTabs [data-baseweb="tab-border"],
    html body:not(#_cg) .stTabs [data-baseweb="tab-highlight"],
    html body:not(#_cg) div[data-testid="stTabs"] [data-baseweb="tab-border"],
    html body:not(#_cg) div[data-testid="stTabs"] [data-baseweb="tab-highlight"],
    html body:not(#_cg) div[data-testid="stTabs"] [data-testid*="TabBorder"],
    html body:not(#_cg) div[data-testid="stTabs"] [data-testid*="TabHighlight"],
    html body:not(#_cg) div[data-testid="stTabs"] [class*="tab-highlight"],
    html body:not(#_cg) div[data-testid="stTabs"] [class*="TabHighlight"] {
        display: none !important;
        height: 0 !important;
        opacity: 0 !important;
        border: none !important;
        background: transparent !important;
        content: none !important;
    }
    html body:not(#_cg) .cg-sticky-tablist button,
    html body:not(#_cg) .cg-sticky-tablist [role="tab"],
    html body:not(#_cg) div[data-testid="stTabs"] button[data-baseweb="tab"],
    html body:not(#_cg) div[data-testid="stTabs"] [role="tab"] {
        flex: 1 1 0 !important;
        min-width: 0 !important;
        min-height: 44px !important;
        height: auto !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        padding: 10px 14px !important;
        margin: 0 !important;
        border-radius: 10px !important;
        overflow: hidden !important;
        color: #E2E8F0 !important;
        background: linear-gradient(180deg, rgba(16, 40, 74, 0.90), rgba(11, 29, 56, 0.94)) !important;
        border: 1px solid rgba(96, 165, 250, 0.34) !important;
        box-shadow: inset 0 1px 0 rgba(191, 219, 254, 0.08) !important;
        font-weight: 700 !important;
        font-size: 0.92rem !important;
        white-space: nowrap !important;
        pointer-events: auto !important;
        cursor: pointer !important;
        transition: none !important;
    }
    html body:not(#_cg) .cg-sticky-tablist button::after,
    html body:not(#_cg) .cg-sticky-tablist [role="tab"]::after,
    html body:not(#_cg) .cg-sticky-tablist button::before,
    html body:not(#_cg) .cg-sticky-tablist [role="tab"]::before,
    html body:not(#_cg) div[data-testid="stTabs"] [role="tab"]::after,
    html body:not(#_cg) div[data-testid="stTabs"] [role="tab"]::before,
    html body:not(#_cg) div[data-testid="stTabs"] [role="tab"] *::after,
    html body:not(#_cg) div[data-testid="stTabs"] [role="tab"] *::before {
        display: none !important;
        content: none !important;
    }
    html body:not(#_cg) .cg-sticky-tablist [role="tab"] *,
    html body:not(#_cg) div[data-testid="stTabs"] [role="tab"] * {
        pointer-events: auto !important;
        color: inherit !important;
        font-weight: inherit !important;
        font-size: inherit !important;
        margin: 0 !important;
    }
    html body:not(#_cg) .cg-sticky-tablist button:hover,
    html body:not(#_cg) .cg-sticky-tablist [role="tab"]:hover,
    html body:not(#_cg) div[data-testid="stTabs"] [role="tab"]:hover {
        color: #FFFFFF !important;
        background: linear-gradient(180deg, rgba(22, 54, 98, 0.94), rgba(14, 36, 70, 0.96)) !important;
        border-color: rgba(125, 211, 252, 0.65) !important;
    }
    html body:not(#_cg) .cg-sticky-tablist button[aria-selected="true"],
    html body:not(#_cg) .cg-sticky-tablist [role="tab"][aria-selected="true"],
    html body:not(#_cg) .cg-sticky-tablist [role="tab"][data-selected="true"],
    html body:not(#_cg) div[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"],
    html body:not(#_cg) div[data-testid="stTabs"] [role="tab"][aria-selected="true"],
    html body:not(#_cg) div[data-testid="stTabs"] [role="tab"][data-selected="true"] {
        background: linear-gradient(180deg, #1AB8FA 0%, #0EA5E9 55%, #0293E0 100%) !important;
        border: 1.5px solid rgba(186, 230, 253, 0.90) !important;
        color: #FFFFFF !important;
        font-weight: 800 !important;
        box-shadow: 0 0 18px rgba(14, 165, 233, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.35) !important;
    }
    @media (max-width: 768px) {
        html body:not(#_cg) .cg-sticky-tablist,
        html body:not(#_cg) div[data-testid="stTabs"] [role="tablist"],
        html body:not(#_cg) div[data-testid="stTabs"] [data-baseweb="tab-list"] {
            display: grid !important;
            grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
            gap: 8px !important;
        }
        html body:not(#_cg) .cg-sticky-tablist [role="tab"],
        html body:not(#_cg) div[data-testid="stTabs"] [role="tab"] {
            font-size: 0.84rem !important;
            padding: 8px 10px !important;
        }
    }
    /* Cards agrupados dos Parâmetros */
    div[data-testid="stElementContainer"]:has(.cg-pbox-host) {
        height: 0 !important;
        min-height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
        display: none !important;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-pbox-host) {
        background: linear-gradient(180deg, rgba(10, 31, 62, 0.56), rgba(7, 22, 46, 0.68)) !important;
        border: 1.5px solid #7DD3FC !important;
        border-radius: 13px !important;
        padding: 14px 16px 16px 16px !important;
        margin: 2px 0 6px 0 !important;
        box-shadow: 0 4px 16px rgba(2, 6, 23, 0.28), inset 0 1px 0 rgba(186, 230, 253, 0.10) !important;
        box-sizing: border-box !important;
    }
    /* Dropdown flutuante de Veículo: impede o card e o app de subir/descer ao digitar */
    div[data-testid="stElementContainer"]:has(.cg-sb-float-host) {
        height: 0 !important;
        min-height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
        display: none !important;
    }
    html body:not(#_cg) div[data-testid="stExpander"]:has(> details[open] .cg-sb-float-host),
    html body:not(#_cg) div[data-testid="stExpander"] > details[open]:has(.cg-sb-float-host),
    html body:not(#_cg) div[data-testid="stExpander"] > details[open]:has(.cg-sb-float-host) > [data-testid="stExpanderDetails"],
    html body:not(#_cg) div[data-testid="stExpander"] > details[open] [data-testid="stVerticalBlock"]:has(.cg-sb-float-host),
    html body:not(#_cg) div[data-testid="stExpander"] > details[open] div[data-testid="stHorizontalBlock"]:has(.cg-sb-float-host),
    html body:not(#_cg) div[data-testid="stExpander"] > details[open] div[data-testid="stColumn"]:has(.cg-sb-float-host) {
        overflow: visible !important;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-pbox-host):has(.cg-sb-float-host) {
        position: relative !important;
        z-index: 80 !important;
    }
    html body:not(#_cg) div[data-testid="stColumn"]:has(.cg-sb-float-host) div[data-testid="stElementContainer"]:has(iframe) {
        height: 42px !important;
        min-height: 42px !important;
        max-height: 42px !important;
        position: relative !important;
        overflow: visible !important;
        z-index: 600 !important;
    }
    html body:not(#_cg) div[data-testid="stColumn"]:has(.cg-sb-float-host) div[data-testid="stElementContainer"]:has(iframe) iframe {
        position: absolute !important;
        top: 0 !important;
        left: 0 !important;
        width: 100% !important;
        z-index: 601 !important;
    }
    /* Cards de KPI e moldura do gráfico na aba Manutenção */
    .cg-manut-kpi-row {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 12px;
        margin: 12px 0 14px 0;
    }
    .cg-manut-kpi-card {
        background: linear-gradient(180deg, rgba(13, 30, 58, 0.90), rgba(8, 20, 42, 0.95));
        border: 1px solid rgba(56, 189, 248, 0.30);
        border-radius: 12px;
        padding: 15px 14px;
        text-align: center;
        box-shadow: 0 6px 18px rgba(2, 6, 23, 0.34), inset 0 1px 0 rgba(147, 197, 253, 0.08);
        box-sizing: border-box;
    }
    .cg-manut-kpi-label {
        font-size: 0.78rem;
        color: #CBD5E1;
        font-weight: 500;
        margin-bottom: 6px;
        line-height: 1.25;
    }
    .cg-manut-kpi-value {
        font-size: 1.54rem;
        font-weight: 800;
        color: #F8FAFC;
        line-height: 1.15;
        font-variant-numeric: tabular-nums;
    }
    @media (max-width: 768px) {
        .cg-manut-kpi-row {
            grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
        }
    }
    div[data-testid="stElementContainer"]:has(.cg-chart-box-host) {
        height: 0 !important;
        min-height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
        display: none !important;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-chart-box-host) {
        background: linear-gradient(180deg, rgba(10, 26, 52, 0.92), rgba(7, 19, 40, 0.96)) !important;
        border: 1px solid rgba(56, 189, 248, 0.32) !important;
        border-radius: 14px !important;
        padding: 16px 18px 10px 18px !important;
        margin: 0 0 12px 0 !important;
        box-shadow: 0 8px 24px rgba(2, 6, 23, 0.38), inset 0 1px 0 rgba(147, 197, 253, 0.08) !important;
        box-sizing: border-box !important;
    }
    div[data-testid="stElementContainer"]:has(.cg-fipe-card-host) {
        height: 0 !important;
        min-height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
        display: none !important;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-fipe-card-host) {
        background: transparent !important;
        border: none !important;
        border-radius: 0 !important;
        padding: 2px 0 0 0 !important;
        margin: 0 !important;
        box-shadow: none !important;
        box-sizing: border-box !important;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-fipe-card-host) div[data-testid="stElementContainer"]:has(div[data-testid="stPlotlyChart"]),
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-fipe-card-host) div[data-testid="stPlotlyChart"],
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-fipe-card-host) div[data-testid="stPlotlyChart"] .js-plotly-plot,
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-fipe-card-host) div[data-testid="stPlotlyChart"] .plot-container,
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-fipe-card-host) div[data-testid="stPlotlyChart"] .svg-container,
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-fipe-card-host) div[data-testid="stPlotlyChart"] .modebar-container,
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-fipe-card-host) div[data-testid="stPlotlyChart"] .modebar,
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-fipe-card-host) [data-testid="stElementToolbar"] {
        overflow: visible !important;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-fipe-card-host) div[data-testid="stPlotlyChart"] {
        border: 1px solid rgba(56, 189, 248, 0.20) !important;
        border-radius: 10px !important;
        background: rgba(5, 14, 32, 0.52) !important;
        padding: 8px 18px 6px 8px !important;
        box-sizing: border-box !important;
        position: relative !important;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-fipe-scroll-host) div[data-testid="stPlotlyChart"] {
        overflow-x: auto !important;
        overflow-y: hidden !important;
        scrollbar-width: thin;
        scrollbar-color: #38BDF8 rgba(11, 25, 51, 0.9);
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-fipe-card-host) div[data-testid="stPlotlyChart"] .modebar-container {
        left: auto !important;
        right: 8px !important;
        top: 2px !important;
        width: auto !important;
        max-width: none !important;
        z-index: 25 !important;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-fipe-card-host) div[data-testid="stPlotlyChart"] .modebar {
        position: relative !important;
        right: 0 !important;
        left: auto !important;
        display: inline-flex !important;
        flex-wrap: nowrap !important;
        align-items: center !important;
        white-space: nowrap !important;
        width: auto !important;
        max-width: none !important;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-fipe-card-host) div[data-testid="stPlotlyChart"] .modebar-group {
        display: inline-flex !important;
        flex-wrap: nowrap !important;
        align-items: center !important;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-fipe-card-host) div[data-testid="stPlotlyChart"] .modebar-btn[data-title]:last-child::after {
        left: auto !important;
        right: 0 !important;
        transform: none !important;
    }
    .cg-fipe-fs-btn {
        background: rgba(15, 33, 74, 0.85);
        border: 1px solid rgba(56, 189, 248, 0.55);
        color: #BAE6FD;
        border-radius: 7px;
        padding: 3px 8px;
        font-size: 13px;
        cursor: pointer;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        transition: all 0.15s ease;
        line-height: 1;
        min-height: 24px;
    }
    .cg-fipe-fs-btn:hover {
        background: rgba(14, 165, 233, 0.32);
        color: #FFFFFF;
        border-color: #38BDF8;
        transform: scale(1.06);
    }
    .cg-fipe-mode-btn {
        display: none;
        background: rgba(15, 33, 74, 0.85);
        border: 1px solid rgba(56, 189, 248, 0.48);
        color: #BAE6FD;
        border-radius: 7px;
        padding: 3px 10px;
        font-size: 0.72rem;
        font-weight: 700;
        cursor: pointer;
        align-items: center;
        gap: 4px;
        transition: all 0.15s ease;
        line-height: 1.2;
        min-height: 24px;
        text-transform: none;
        letter-spacing: 0.01em;
    }
    .cg-fipe-mode-btn:hover,
    .cg-fipe-mode-btn.active {
        background: rgba(14, 165, 233, 0.32);
        color: #FFFFFF;
        border-color: #38BDF8;
    }
    body.cg-fipe-fs-open {
        overflow: hidden !important;
    }
    .cg-fipe-fs-backdrop {
        position: fixed;
        inset: 0;
        background: rgba(2, 8, 20, 0.86);
        backdrop-filter: blur(5px);
        -webkit-backdrop-filter: blur(5px);
        z-index: 999990;
    }
    .cg-fipe-fs-ancestor {
        overflow: visible !important;
        transform: none !important;
        filter: none !important;
        perspective: none !important;
        contain: none !important;
        clip-path: none !important;
        isolation: auto !important;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"].cg-fipe-expanded {
        position: fixed !important;
        inset: 18px !important;
        width: auto !important;
        height: auto !important;
        max-width: none !important;
        max-height: none !important;
        margin: 0 !important;
        padding: 20px 24px 16px 24px !important;
        z-index: 999999 !important;
        overflow-y: auto !important;
        overflow-x: hidden !important;
        background: linear-gradient(180deg, rgba(8, 22, 52, 0.99), rgba(4, 12, 28, 0.99)) !important;
        border: 1.5px solid rgba(56, 189, 248, 0.65) !important;
        border-radius: 16px !important;
        box-shadow: 0 24px 80px rgba(0, 0, 0, 0.78), inset 0 1px 0 rgba(147, 197, 253, 0.14) !important;
        display: flex !important;
        flex-direction: column !important;
        justify-content: flex-start !important;
        gap: 8px !important;
        box-sizing: border-box !important;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"].cg-fipe-expanded .cg-fipe-mode-btn {
        display: inline-flex !important;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"].cg-fipe-expanded .cg-fipe-fs-btn {
        font-size: 14px;
        padding: 4px 10px;
        border-color: rgba(248, 113, 113, 0.55);
        color: #FECACA;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"].cg-fipe-expanded .cg-fipe-fs-btn:hover {
        background: rgba(239, 68, 68, 0.28);
        border-color: #F87171;
        color: #FFFFFF;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"].cg-fipe-expanded div[data-testid="stPlotlyChart"] {
        overflow-x: auto !important;
        overflow-y: hidden !important;
        flex: 1 1 auto !important;
        min-height: 400px !important;
        scrollbar-width: thin;
        scrollbar-color: #38BDF8 rgba(11, 25, 51, 0.9);
    }
    @media (max-width: 768px) {
        html body:not(#_cg) [data-testid="stVerticalBlock"].cg-fipe-expanded {
            inset: 8px !important;
            padding: 12px 12px 10px 12px !important;
            border-radius: 12px !important;
        }
    }
    /* Esconde apenas iframes inline auxiliares (srcdoc) de altura 0, sem afetar st_searchbox */
    div[data-testid="stElementContainer"]:has(> iframe[srcdoc][height="0"]) {
        height: 0 !important;
        min-height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
        display: none !important;
    }
    /* Inputs e labels */
    [data-testid="stWidgetLabel"],
    [data-testid="stWidgetLabel"] p,
    [data-testid="stWidgetLabel"] span,
    .cg-sb-label {
        font-weight: 700 !important;
        color: #E2E8F0 !important;
        font-size: 0.88rem !important;
        line-height: 1.4 !important;
        background: transparent !important;
    }
    .cg-sb-label {
        margin: 0 0 6px 0 !important;
        padding: 0 !important;
    }
    html body:not(#_cg) div[data-testid="stTextInputRootElement"],
    html body:not(#_cg) div[data-testid="stNumberInputContainer"],
    html body:not(#_cg) div[data-testid="stTextInput"] div[data-baseweb="input"],
    html body:not(#_cg) div[data-testid="stNumberInput"] div[data-baseweb="input"],
    html body:not(#_cg) div[data-testid="stTextArea"] div[data-baseweb="textarea"],
    html body:not(#_cg) [data-testid="stSelectbox"] .react-aria-ComboBox > div,
    html body:not(#_cg) [data-testid="stSelectbox"] .react-aria-Group,
    html body:not(#_cg) [data-testid="stSelectbox"] [data-baseweb="select"] > div,
    html body:not(#_cg) .stSelectbox .react-aria-ComboBox > div,
    html body:not(#_cg) .stSelectbox [data-baseweb="select"] > div {
        background: rgba(11, 29, 58, 0.72) !important;
        background-color: rgba(11, 29, 58, 0.72) !important;
        border: 1px solid rgba(56, 189, 248, 0.44) !important;
        border-radius: 8px !important;
        box-shadow: inset 0 1px 2px rgba(2, 6, 23, 0.35) !important;
        color: #F8FAFC !important;
    }
    html body:not(#_cg) [data-testid="stSelectbox"] .react-aria-ComboBox > div:hover,
    html body:not(#_cg) [data-testid="stSelectbox"] .react-aria-Group:hover,
    html body:not(#_cg) [data-testid="stSelectbox"] [data-baseweb="select"] > div:hover,
    html body:not(#_cg) .stSelectbox .react-aria-ComboBox > div:hover,
    html body:not(#_cg) .stSelectbox [data-baseweb="select"] > div:hover {
        border-color: rgba(56, 189, 248, 0.68) !important;
    }
    html body:not(#_cg) [data-testid="stSelectbox"] .react-aria-ComboBox > div:focus-within,
    html body:not(#_cg) [data-testid="stSelectbox"] .react-aria-Group[data-focus-within],
    html body:not(#_cg) [data-testid="stSelectbox"] .react-aria-Group:focus-within,
    html body:not(#_cg) [data-testid="stSelectbox"] [data-baseweb="select"] > div:focus-within,
    html body:not(#_cg) .stSelectbox .react-aria-ComboBox > div:focus-within {
        border-color: #38BDF8 !important;
        box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.24) !important;
    }
    html body:not(#_cg) [data-testid="stSelectbox"] .react-aria-ComboBox > div input,
    html body:not(#_cg) [data-testid="stSelectbox"] .react-aria-ComboBox > div button,
    html body:not(#_cg) [data-testid="stSelectbox"] .react-aria-ComboBox > div span,
    html body:not(#_cg) [data-testid="stSelectbox"] .react-aria-ComboBox > div div,
    html body:not(#_cg) [data-testid="stSelectbox"] [data-baseweb="select"],
    html body:not(#_cg) [data-testid="stSelectbox"] [data-baseweb="select"] > div div,
    html body:not(#_cg) [data-testid="stSelectbox"] [data-baseweb="select"] > div span,
    html body:not(#_cg) [data-testid="stSelectbox"] [data-baseweb="select"] input,
    html body:not(#_cg) .stSelectbox [data-baseweb="select"] {
        background: transparent !important;
        background-color: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: #F8FAFC !important;
    }
    html body:not(#_cg) [data-testid="stSelectbox"] svg,
    html body:not(#_cg) .stSelectbox svg {
        color: #7DD3FC !important;
        fill: currentColor !important;
    }
    html body:not(#_cg) .react-aria-Popover,
    html body:not(#_cg) .react-aria-ListBox,
    html body:not(#_cg) [data-baseweb="popover"],
    html body:not(#_cg) [data-baseweb="popover"] > div,
    html body:not(#_cg) ul[data-testid="stSelectboxVirtualDropdown"],
    html body:not(#_cg) [role="listbox"] {
        background: #0B1D3A !important;
        background-color: #0B1D3A !important;
        border-color: rgba(56, 189, 248, 0.44) !important;
        border-radius: 8px !important;
        color: #E2E8F0 !important;
    }
    html body:not(#_cg) .react-aria-ListBoxItem[data-hovered],
    html body:not(#_cg) .react-aria-ListBoxItem[data-focused],
    html body:not(#_cg) .react-aria-ListBoxItem[data-selected],
    html body:not(#_cg) [role="option"]:hover,
    html body:not(#_cg) [role="option"][aria-selected="true"] {
        background: rgba(56, 189, 248, 0.22) !important;
        color: #FFFFFF !important;
    }
    /* Botão "Abrir esta rota no Google Maps" no estilo do botão Limpar */
    html body:not(#_cg) div[data-testid="stLinkButton"] a {
        background: linear-gradient(180deg, rgba(24, 42, 84, 0.82), rgba(14, 26, 56, 0.90)) !important;
        border: 1px solid rgba(96, 165, 250, 0.35) !important;
        border-radius: 9px !important;
        color: #E2E8F0 !important;
        font-weight: 600 !important;
        min-height: 38px !important;
        text-decoration: none !important;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08), 0 2px 8px rgba(2, 6, 23, 0.28) !important;
        transition: border-color 0.15s ease, background 0.15s ease !important;
    }
    html body:not(#_cg) div[data-testid="stLinkButton"] a:hover {
        border-color: rgba(56, 189, 248, 0.60) !important;
        background: linear-gradient(180deg, rgba(30, 58, 120, 0.88), rgba(17, 34, 74, 0.94)) !important;
        color: #FFFFFF !important;
    }
    html body:not(#_cg) div[data-testid="stLinkButton"] a p {
        color: inherit !important;
        font-weight: 600 !important;
        margin: 0 !important;
    }
    /* Cursor do mapa: seta normal no mapa e mãozinha (pointer) sobre rotas selecionáveis */
    html body:not(#_cg) div[class*="st-key-mapa_rotas_interativo"] .js-plotly-plot,
    html body:not(#_cg) div[class*="st-key-mapa_rotas_interativo"] .plot-container,
    html body:not(#_cg) div[class*="st-key-mapa_rotas_interativo"] .maplibregl-canvas-container,
    html body:not(#_cg) div[class*="st-key-mapa_rotas_interativo"] .maplibregl-canvas,
    html body:not(#_cg) div[class*="st-key-mapa_rotas_interativo"] .mapboxgl-canvas-container,
    html body:not(#_cg) div[class*="st-key-mapa_rotas_interativo"] .mapboxgl-canvas,
    html body:not(#_cg) div[class*="st-key-mapa_rotas_interativo"] .nsewdrag,
    html body:not(#_cg) div[class*="st-key-mapa_rotas_interativo"] .draglayer {
        cursor: default !important;
    }
    html body:not(#_cg) div[class*="st-key-mapa_rotas_interativo"].cg-route-hover .js-plotly-plot,
    html body:not(#_cg) div[class*="st-key-mapa_rotas_interativo"].cg-route-hover .plot-container,
    html body:not(#_cg) div[class*="st-key-mapa_rotas_interativo"].cg-route-hover .maplibregl-canvas-container,
    html body:not(#_cg) div[class*="st-key-mapa_rotas_interativo"].cg-route-hover .maplibregl-canvas,
    html body:not(#_cg) div[class*="st-key-mapa_rotas_interativo"].cg-route-hover .mapboxgl-canvas-container,
    html body:not(#_cg) div[class*="st-key-mapa_rotas_interativo"].cg-route-hover .mapboxgl-canvas,
    html body:not(#_cg) div[class*="st-key-mapa_rotas_interativo"].cg-route-hover .nsewdrag,
    html body:not(#_cg) div[class*="st-key-mapa_rotas_interativo"].cg-route-hover .draglayer,
    html body:not(#_cg) div[class*="st-key-mapa_rotas_interativo"].cg-route-hover canvas {
        cursor: pointer !important;
    }
    html body:not(#_cg) div[data-testid="stCheckbox"] label,
    html body:not(#_cg) div[data-testid="stCheckbox"] label p {
        background: transparent !important;
        color: #E2E8F0 !important;
    }
    /* Alça drag-and-drop + indicador vertical da rota (origem -> paradas -> destino) */
    div[class*="st-key-inp_cg_drag_cmd"] {
        position: fixed !important;
        left: -9999px !important;
        top: -9999px !important;
        width: 1px !important;
        height: 1px !important;
        opacity: 0 !important;
        pointer-events: none !important;
        overflow: hidden !important;
    }
    .cg-route-ctrl {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 6px;
        height: 44px;
        margin-top: 22px;
    }
    .cg-drag-handle {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        color: #64748B;
        font-size: 16px;
        line-height: 1;
        padding: 6px 2px;
        cursor: grab;
        user-select: none;
        touch-action: none;
        border-radius: 6px;
        transition: color 0.15s ease, background 0.15s ease;
    }
    .cg-drag-handle:hover {
        color: #38BDF8;
        background: rgba(56, 189, 248, 0.12);
    }
    body.cg-dragging-rows,
    body.cg-dragging-rows * {
        cursor: grabbing !important;
        user-select: none !important;
    }
    body.cg-dragging-rows iframe {
        pointer-events: none !important;
    }
    div[data-testid="stHorizontalBlock"].cg-drag-row-active {
        outline: 1.5px solid rgba(56, 189, 248, 0.80) !important;
        border-radius: 10px !important;
        opacity: 0.72 !important;
    }
    div[data-testid="stHorizontalBlock"].cg-drop-before {
        box-shadow: inset 0 3px 0 0 #38BDF8 !important;
        border-radius: 6px !important;
    }
    div[data-testid="stHorizontalBlock"].cg-drop-after {
        box-shadow: inset 0 -3px 0 0 #38BDF8 !important;
        border-radius: 6px !important;
    }
    .cg-route-node {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        height: 44px;
        position: relative;
        margin-top: 0;
    }
    .cg-route-dot-orig {
        width: 14px;
        height: 14px;
        border-radius: 50%;
        border: 2.5px solid #F8FAFC;
        background: transparent;
        box-sizing: border-box;
        z-index: 2;
    }
    .cg-route-dot-mid {
        width: 11px;
        height: 11px;
        border-radius: 50%;
        border: 2px solid #FBBF24;
        background: rgba(251, 191, 36, 0.25);
        box-sizing: border-box;
        z-index: 2;
    }
    .cg-route-dot-dest {
        width: 14px;
        height: 14px;
        border-radius: 50%;
        background: #EF4444;
        border: 2px solid #FECACA;
        box-sizing: border-box;
        box-shadow: 0 0 8px rgba(239, 68, 68, 0.55);
        z-index: 2;
    }
    .cg-route-line-down {
        position: absolute;
        top: 30px;
        bottom: -36px;
        width: 0;
        border-left: 2px dotted rgba(148, 163, 184, 0.72);
        z-index: 1;
    }
    .cg-route-line-up {
        position: absolute;
        top: -28px;
        bottom: 29px;
        width: 0;
        border-left: 2px dotted rgba(148, 163, 184, 0.72);
        z-index: 1;
    }
    div[class*="st-key-btn_add_destino_rota"] button {
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: #E2E8F0 !important;
        font-weight: 700 !important;
        padding: 4px 10px !important;
        width: auto !important;
    }
    div[class*="st-key-btn_add_destino_rota"] button:hover {
        color: #38BDF8 !important;
        background: rgba(56, 189, 248, 0.10) !important;
    }
    html body:not(#_cg) div[data-testid="stTextInputRootElement"] div[data-baseweb="input"],
    html body:not(#_cg) div[data-testid="stNumberInputContainer"] div[data-baseweb="input"],
    html body:not(#_cg) div[data-testid="stTextInput"] div[data-baseweb="base-input"],
    html body:not(#_cg) div[data-testid="stNumberInput"] div[data-baseweb="base-input"],
    html body:not(#_cg) div[data-testid="stTextArea"] div[data-baseweb="base-input"],
    html body:not(#_cg) div[data-testid="stTextInput"] div[data-baseweb="input"] > div,
    html body:not(#_cg) div[data-testid="stNumberInput"] div[data-baseweb="input"] > div {
        background: transparent !important;
        background-color: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }
    html body:not(#_cg) div[data-testid="stTextInputRootElement"]:focus-within,
    html body:not(#_cg) div[data-testid="stNumberInputContainer"]:focus-within,
    html body:not(#_cg) div[data-testid="stTextInput"] div[data-baseweb="input"]:focus-within,
    html body:not(#_cg) div[data-testid="stNumberInput"] div[data-baseweb="input"]:focus-within,
    html body:not(#_cg) div[data-testid="stTextArea"] div[data-baseweb="textarea"]:focus-within {
        border-color: #38BDF8 !important;
        box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.24) !important;
    }
    html body:not(#_cg) div[data-testid="stTextInput"] input,
    html body:not(#_cg) div[data-testid="stNumberInput"] input,
    html body:not(#_cg) div[data-testid="stTextArea"] textarea {
        background: transparent !important;
        background-color: transparent !important;
        color: #F8FAFC !important;
    }
    html body:not(#_cg) div[data-testid="stNumberInput"] button[data-testid="stNumberInputStepDown"],
    html body:not(#_cg) div[data-testid="stNumberInput"] button[data-testid="stNumberInputStepUp"] {
        background: transparent !important;
        color: #7DD3FC !important;
        border: none !important;
    }
    html body:not(#_cg) div[data-testid="stNumberInput"] button[data-testid="stNumberInputStepDown"]:hover,
    html body:not(#_cg) div[data-testid="stNumberInput"] button[data-testid="stNumberInputStepUp"]:hover {
        color: #FFFFFF !important;
        background: rgba(56, 189, 248, 0.16) !important;
    }
    /* Slider com contorno branco na bolinha */
    div[data-testid="stSlider"] [role="slider"] {
        border: 2px solid #FFFFFF !important;
        box-shadow: 0 0 0 2px rgba(244, 63, 94, 0.32) !important;
    }
    /* Pílulas do filtro de barras dos gráficos */
    div[class*="st-key-rad_filtro_barras_"] div[data-testid="stRadio"] > div {
        display: flex !important;
        flex-wrap: wrap !important;
        gap: 8px !important;
    }
    div[class*="st-key-rad_filtro_barras_"] label:has(input[type="radio"]) {
        background: rgba(11, 28, 54, 0.80) !important;
        border: 1px solid rgba(96, 165, 250, 0.30) !important;
        border-radius: 999px !important;
        padding: 5px 14px !important;
        margin: 0 !important;
        transition: all 0.15s ease !important;
    }
    div[class*="st-key-rad_filtro_barras_"] label:has(input[type="radio"]:checked) {
        background: linear-gradient(90deg, #0EA5E9 0%, #2563EB 100%) !important;
        border-color: rgba(125, 211, 252, 0.85) !important;
        box-shadow: 0 0 12px rgba(56, 189, 248, 0.32) !important;
    }
    div[class*="st-key-rad_filtro_barras_"] label:has(input[type="radio"]) p {
        color: #CBD5E1 !important;
        font-size: 0.84rem !important;
        font-weight: 600 !important;
        margin: 0 !important;
    }
    div[class*="st-key-rad_filtro_barras_"] label:has(input[type="radio"]:checked) p {
        color: #FFFFFF !important;
    }
    /* Cards lado a lado para seleção da fonte de Km e Pedágios (Rota vs Manual) */
    html body:not(#_cg) div[class*="st-key-rad_modo_viagem_"],
    html body:not(#_cg) div[class*="st-key-rad_modo_viagem_"] > div,
    html body:not(#_cg) div[class*="st-key-rad_modo_viagem_"] div[data-testid="stRadio"] {
        display: block !important;
        width: 100% !important;
        min-width: 100% !important;
        max-width: 100% !important;
        align-self: stretch !important;
        box-sizing: border-box !important;
    }
    html body:not(#_cg) div[class*="st-key-rad_modo_viagem_"] div[data-testid="stRadio"] {
        padding: 4px 0 8px 0 !important;
    }
    html body:not(#_cg) div[class*="st-key-rad_modo_viagem_"] [data-testid="stWidgetLabel"] {
        display: flex !important;
        justify-content: center !important;
        align-items: center !important;
        align-self: stretch !important;
        width: 100% !important;
        max-width: 100% !important;
        text-align: center !important;
        margin: 0 0 12px 0 !important;
    }
    html body:not(#_cg) div[class*="st-key-rad_modo_viagem_"] [data-testid="stWidgetLabel"] > div,
    html body:not(#_cg) div[class*="st-key-rad_modo_viagem_"] [data-testid="stWidgetLabel"] p {
        width: 100% !important;
        text-align: center !important;
        font-size: 0.96rem !important;
        font-weight: 700 !important;
        color: #F1F5F9 !important;
        margin: 0 !important;
    }
    html body:not(#_cg) div[class*="st-key-rad_modo_viagem_"] div[role="radiogroup"],
    html body:not(#_cg) div[class*="st-key-rad_modo_viagem_"] div[data-testid="stRadio"] > div {
        display: grid !important;
        grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
        width: 100% !important;
        min-width: 100% !important;
        max-width: 100% !important;
        gap: 14px !important;
        align-items: stretch !important;
        box-sizing: border-box !important;
    }
    html body:not(#_cg) div[class*="st-key-rad_modo_viagem_"] label:has(input[type="radio"]) {
        width: 100% !important;
        max-width: 100% !important;
        min-width: 0 !important;
        height: 100% !important;
        min-height: 62px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
        padding: 14px 20px !important;
        margin: 0 !important;
        border-radius: 12px !important;
        background: rgba(11, 29, 58, 0.72) !important;
        border: 1.5px solid rgba(56, 189, 248, 0.42) !important;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05) !important;
        box-sizing: border-box !important;
        cursor: pointer !important;
        transition: all 0.16s ease !important;
    }
    html body:not(#_cg) div[class*="st-key-rad_modo_viagem_"] label:has(input[type="radio"]):hover {
        background: rgba(19, 46, 88, 0.86) !important;
        border-color: rgba(125, 211, 252, 0.75) !important;
    }
    html body:not(#_cg) div[class*="st-key-rad_modo_viagem_"] label:has(input[type="radio"]:checked) {
        background: linear-gradient(90deg, #0EA5E9 0%, #22C3FA 50%, #0EA5E9 100%) !important;
        border-color: rgba(186, 230, 253, 0.92) !important;
        box-shadow: 0 0 18px rgba(56, 189, 248, 0.36), inset 0 1px 0 rgba(255, 255, 255, 0.25) !important;
    }
    html body:not(#_cg) div[class*="st-key-rad_modo_viagem_"] label:has(input[type="radio"]:not(:checked)) > div:first-child {
        background: transparent !important;
        border: 2px solid rgba(96, 165, 250, 0.80) !important;
    }
    html body:not(#_cg) div[class*="st-key-rad_modo_viagem_"] label:has(input[type="radio"]) p {
        color: #E2E8F0 !important;
        font-size: 1.0rem !important;
        font-weight: 700 !important;
        margin: 0 !important;
        text-align: center !important;
        white-space: nowrap !important;
    }
    html body:not(#_cg) div[class*="st-key-rad_modo_viagem_"] label:has(input[type="radio"]:checked) p {
        color: #FFFFFF !important;
    }
    @media (max-width: 768px) {
        html body:not(#_cg) div[class*="st-key-rad_modo_viagem_"] div[role="radiogroup"],
        html body:not(#_cg) div[class*="st-key-rad_modo_viagem_"] div[data-testid="stRadio"] > div {
            grid-template-columns: 1fr !important;
        }
    }
    /* Moldura azul ao redor do mapa de rotas (igual às caixas de resumo da rota) */
    html body:not(#_cg) div[class*="st-key-mapa_rotas_interativo"] {
        background: linear-gradient(180deg, rgba(10, 31, 62, 0.56), rgba(7, 22, 46, 0.68)) !important;
        border: 1.5px solid #7DD3FC !important;
        border-radius: 13px !important;
        padding: 12px 14px 10px 14px !important;
        margin: 6px 0 6px 0 !important;
        box-shadow: 0 4px 16px rgba(2, 6, 23, 0.28), inset 0 1px 0 rgba(186, 230, 253, 0.10) !important;
        box-sizing: border-box !important;
        overflow: hidden !important;
    }
    /* Bordas e acabamento das tabelas editáveis (st.data_editor / st.dataframe) no padrão azul-escuro */
    html body:not(#_cg) div[data-testid="stDataEditor"],
    html body:not(#_cg) div[data-testid="stDataFrame"] {
        border: none !important;
        background: transparent !important;
        box-shadow: none !important;
        overflow: visible !important;
    }
    html body:not(#_cg) div[data-testid="stDataEditor"] div[data-testid="stDataFrameResizable"],
    html body:not(#_cg) div[data-testid="stDataFrame"] div[data-testid="stDataFrameResizable"] {
        border: 1px solid rgba(56, 189, 248, 0.28) !important;
        border-radius: 10px !important;
        background: #061126 !important;
        box-shadow: 0 6px 20px rgba(2, 6, 23, 0.38) !important;
        overflow: hidden !important;
    }
    /* Barra compacta de adicionar/remover colunas */
    .cg-col-bar-hint {
        font-size: 0.80rem;
        color: #93C5FD;
        padding-top: 6px;
    }
    /* Barra de rolagem horizontal dupla (topo + rodapé) no padrão da Imagem 5 */
    .cg-top-scroll {
        width: 100%;
        height: 14px;
        min-height: 14px;
        overflow-x: auto;
        overflow-y: hidden;
        background: #061126;
        box-sizing: border-box;
        scrollbar-width: thin;
        scrollbar-color: #64748B #0B1933;
    }
    .cg-top-scroll-tbl {
        border: 2px solid #7DD3FC;
        border-bottom: 1px solid rgba(125, 211, 252, 0.35);
        border-radius: 2px 2px 0 0;
        background: rgba(9, 20, 44, 0.96);
        margin: 8px 0 0 0;
    }
    .cg-top-scroll-tbl + .cg-tbl-card {
        margin-top: 0 !important;
        border-top: none !important;
    }
    html body:not(#_cg) div.cg-has-top-scroll {
        position: relative !important;
    }
    .cg-top-scroll-shell {
        position: absolute !important;
        z-index: 6 !important;
        box-sizing: border-box;
        height: 10px;
        min-height: 10px;
        background: #0B1933;
        border: none;
        border-radius: 9px 9px 0 0;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden;
        opacity: 0;
        pointer-events: none;
        transition: opacity 0.14s ease;
    }
    html body:not(#_cg) div.cg-has-top-scroll:hover > div.cg-top-scroll-shell,
    html body:not(#_cg) div.cg-top-scroll-shell:hover,
    html body:not(#_cg) div.cg-top-scroll-shell:active,
    html body:not(#_cg) div.cg-top-scroll-shell.cg-top-scroll-dragging {
        opacity: 1;
        pointer-events: auto;
    }
    .cg-top-scroll-ed {
        height: 10px;
        min-height: 10px;
        border: none;
        border-radius: 0;
        background: #0B1933;
        margin: 0;
        padding: 0;
        will-change: scroll-position;
    }
    .cg-top-scroll-inner {
        height: 1px;
        pointer-events: none;
    }
    .cg-top-scroll::-webkit-scrollbar,
    .cg-tbl-card::-webkit-scrollbar,
    div[data-testid="stDataEditor"] ::-webkit-scrollbar,
    div[data-testid="stDataFrame"] ::-webkit-scrollbar {
        height: 10px;
        width: 10px;
    }
    .cg-top-scroll::-webkit-scrollbar-track,
    .cg-tbl-card::-webkit-scrollbar-track,
    div[data-testid="stDataEditor"] ::-webkit-scrollbar-track,
    div[data-testid="stDataFrame"] ::-webkit-scrollbar-track {
        background: #0B1933;
    }
    .cg-top-scroll::-webkit-scrollbar-thumb,
    .cg-tbl-card::-webkit-scrollbar-thumb,
    div[data-testid="stDataEditor"] ::-webkit-scrollbar-thumb,
    div[data-testid="stDataFrame"] ::-webkit-scrollbar-thumb {
        background: #64748B;
        border-radius: 999px;
        border: 2px solid #0B1933;
    }
    .cg-top-scroll::-webkit-scrollbar-thumb:hover,
    .cg-tbl-card::-webkit-scrollbar-thumb:hover,
    div[data-testid="stDataEditor"] ::-webkit-scrollbar-thumb:hover,
    div[data-testid="stDataFrame"] ::-webkit-scrollbar-thumb:hover {
        background: #94A3B8;
    }
    div[class*="st-key-inp_reord_"] {
        height: 0 !important;
        min-height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
        opacity: 0 !important;
        pointer-events: none !important;
    }
    /* Tabelas HTML estilizadas (grade estilo Excel dark-blue) */
    .cg-tbl-card {
        border: 2px solid #7DD3FC;
        border-radius: 2px;
        background: rgba(9, 20, 44, 0.96);
        box-shadow: 0 8px 26px rgba(2, 6, 23, 0.48);
        overflow-x: auto;
        overflow-y: hidden;
        padding: 0;
        margin: 8px 0 16px 0;
        box-sizing: border-box;
    }
    .cg-tbl-scrollable-y {
        max-height: 440px !important;
        overflow-y: auto !important;
        overflow-x: auto !important;
    }
    .cg-tbl-scrollable-y thead th {
        position: sticky !important;
        top: 0 !important;
        z-index: 5 !important;
        box-shadow: 0 2px 4px rgba(2, 6, 23, 0.4) !important;
    }
    table.cg-tbl {
        width: 100%;
        border-collapse: collapse;
        border-spacing: 0;
        border: none !important;
        margin: 0 !important;
        padding: 0 !important;
        font-size: 0.89rem;
        line-height: 1.3;
        color: #E2E8F0;
    }
    table.cg-tbl thead th {
        position: relative;
        background: linear-gradient(180deg, #1d4f82 0%, #143a62 100%);
        border-top: none;
        border-left: none;
        border-right: 2px solid #7DD3FC;
        border-bottom: 2px solid #7DD3FC;
        color: #F8FAFC;
        font-weight: 700;
        padding: 11px 16px 11px 13px;
        white-space: nowrap;
        text-align: center;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    table.cg-tbl thead th.cg-sortable {
        cursor: pointer;
        user-select: none;
        transition: background 0.14s ease;
    }
    table.cg-tbl thead th.cg-sortable:hover {
        background: linear-gradient(180deg, #2563a1 0%, #194b7d 100%);
    }
    table.cg-tbl thead th .cg-sort-ind {
        font-size: 0.72rem;
        color: #7DD3FC;
        margin-left: 5px;
    }
    table.cg-tbl thead th .cg-col-resizer {
        position: absolute;
        top: 0;
        right: 0;
        width: 8px;
        height: 100%;
        cursor: col-resize;
        z-index: 4;
    }
    table.cg-tbl thead th .cg-col-resizer:hover,
    table.cg-tbl thead th .cg-col-resizer.active {
        background: rgba(56, 189, 248, 0.55);
    }
    table.cg-tbl.cg-fixed-cols tbody td {
        overflow: hidden;
        text-overflow: ellipsis;
    }
    table.cg-tbl thead th:last-child,
    table.cg-tbl tbody td:last-child {
        border-right: none;
    }
    table.cg-tbl thead th.cg-grp-sm {
        background: linear-gradient(180deg, #85400c 0%, #612b08 100%);
        color: #FBBF24;
    }
    table.cg-tbl thead th.cg-grp-cm {
        background: linear-gradient(180deg, #16558f 0%, #0f3c66 100%);
        color: #7DD3FC;
    }
    table.cg-tbl tbody td {
        padding: 10px 13px;
        border-top: none;
        border-left: none;
        border-right: 2px solid #7DD3FC;
        border-bottom: 1px solid rgba(147, 197, 253, 0.28);
        white-space: nowrap;
    }
    table.cg-tbl tbody tr:last-child td {
        border-bottom: none;
    }
    table.cg-tbl:has(th.cg-grp-sm) tbody tr:nth-child(2) td {
        border-bottom: 2px solid #7DD3FC;
    }
    table.cg-tbl:has(th.cg-grp-sm) tbody td:nth-child(2) {
        font-weight: 700;
        color: #F8FAFC;
    }
    table.cg-tbl tbody tr:nth-child(odd) {
        background: rgba(9, 21, 46, 0.92);
    }
    table.cg-tbl tbody tr:nth-child(even) {
        background: rgba(15, 31, 64, 0.78);
    }
    table.cg-tbl tbody tr:hover {
        background: rgba(30, 64, 138, 0.36);
    }
    table.cg-tbl td.cg-num {
        text-align: center;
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
    .cg-ai-note {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 6px;
        font-size: 0.86rem;
        color: #93C5FD;
        margin: 2px 0 10px 0;
        line-height: 1.4;
    }
    .cg-ai-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 1px 6px;
        border-radius: 5px;
        font-size: 0.74rem;
        font-weight: 700;
        color: #7DD3FC;
        background: rgba(30, 58, 138, 0.55);
        border: 1px solid rgba(56, 189, 248, 0.40);
    }
    .cg-ai-note strong {
        color: #E2E8F0;
        font-weight: 600;
    }
    .cg-ai-note code {
        background: rgba(23, 37, 84, 0.72);
        border: 1px solid rgba(96, 165, 250, 0.30);
        color: #7DD3FC;
        border-radius: 5px;
        padding: 1px 6px;
        font-size: 0.80rem;
    }
    .ft-hero {
        display: grid;
        grid-template-columns: minmax(260px, 1.05fr) minmax(260px, 1.35fr);
        gap: 16px;
        background: linear-gradient(135deg, rgba(10, 24, 52, 0.96) 0%, rgba(7, 15, 34, 0.98) 100%);
        border: 1px solid rgba(56, 189, 248, 0.36);
        border-radius: 14px;
        padding: 16px;
        margin: 8px 0 14px 0;
        box-shadow: 0 10px 28px rgba(2, 6, 23, 0.45);
    }
    .ft-hero-img-wrap {
        display: flex;
        flex-direction: column;
        gap: 10px;
    }
    .ft-hero-img {
        width: 100%;
        max-height: 270px;
        object-fit: cover;
        border-radius: 10px;
        border: 1px solid rgba(56, 189, 248, 0.30);
        background: rgba(15, 23, 42, 0.85);
    }
    .ft-hero-placeholder {
        width: 100%;
        height: 210px;
        border-radius: 10px;
        border: 1px dashed rgba(96, 165, 250, 0.38);
        background: rgba(15, 23, 42, 0.55);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: 6px;
        color: #94A3B8;
        font-size: 0.86rem;
    }
    .ft-ratings {
        background: rgba(15, 28, 58, 0.68);
        border: 1px solid rgba(59, 130, 246, 0.24);
        border-radius: 10px;
        padding: 8px 12px;
        font-size: 0.84rem;
    }
    .ft-card {
        background: linear-gradient(180deg, rgba(10, 22, 48, 0.94), rgba(7, 14, 32, 0.98));
        border: 1px solid rgba(59, 130, 246, 0.32);
        border-radius: 12px;
        padding: 14px 16px;
        margin-bottom: 12px;
        box-shadow: 0 6px 20px rgba(2, 6, 23, 0.36);
    }
    .ft-sec-title {
        font-size: 0.96rem;
        font-weight: 800;
        color: #38BDF8;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        border-bottom: 1px solid rgba(56, 189, 248, 0.24);
        padding-bottom: 6px;
        margin: 0 0 10px 0;
    }
    .ft-kv-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 5px 20px;
    }
    .ft-kv-grid-1 {
        display: grid;
        grid-template-columns: 1fr;
        gap: 4px;
    }
    .ft-kv-row {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        gap: 12px;
        padding: 5px 8px;
        border-radius: 6px;
        background: rgba(15, 29, 60, 0.45);
        border-bottom: 1px solid rgba(59, 130, 246, 0.10);
        font-size: 0.84rem;
    }
    .ft-kv-row:nth-child(even) {
        background: rgba(19, 36, 72, 0.32);
    }
    .ft-kv-lbl {
        color: #93C5FD;
        font-weight: 600;
        white-space: nowrap;
        flex-shrink: 0;
    }
    .ft-kv-val {
        color: #F1F5F9;
        font-weight: 500;
        text-align: right;
        word-break: break-word;
    }
    .ft-eq-sub {
        font-size: 0.82rem;
        font-weight: 700;
        color: #FCA5A5;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        margin: 10px 0 6px 0;
    }
    .ft-eq-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 5px 14px;
    }
    .ft-eq-item {
        font-size: 0.83rem;
        color: #E2E8F0;
        padding: 4px 8px;
        border-radius: 6px;
        background: rgba(15, 28, 56, 0.44);
        display: flex;
        align-items: center;
        gap: 6px;
    }
    .ft-foto-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(175px, 1fr));
        gap: 10px;
        margin-top: 8px;
    }
    .ft-foto-card {
        display: block;
        border-radius: 9px;
        overflow: hidden;
        border: 1px solid rgba(56, 189, 248, 0.28);
        background: rgba(15, 23, 42, 0.72);
        text-decoration: none;
        transition: border-color 0.15s ease, transform 0.12s ease;
    }
    .ft-foto-card:hover {
        border-color: #38BDF8;
        transform: translateY(-1px);
    }
    .ft-foto-card img {
        width: 100%;
        height: 120px;
        object-fit: cover;
        display: block;
    }
    @media (max-width: 768px) {
        .ft-hero,
        .ft-kv-grid,
        .ft-eq-grid {
            grid-template-columns: 1fr !important;
        }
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
    /* --- Tela de Autenticação (mesmo visual do cria-graficos) --- */
    div[data-testid="stElementContainer"]:has(.cg-login-card-host),
    div[data-testid="stElementContainer"]:has(.cg-btn-google-host),
    div[data-testid="stElementContainer"]:has(.cg-btn-pwd-host),
    div[data-testid="stElementContainer"]:has(.cg-btn-logout-host) {
        height: 0 !important;
        min-height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
        display: none !important;
    }
    div[class*="st-key-btn_ag_refresh_status"] {
        position: fixed !important;
        left: -9999px !important;
        top: 0 !important;
        width: 0 !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
        opacity: 0 !important;
        pointer-events: none !important;
    }
    html body:not(#_cg) [data-testid="stAppViewContainer"]:has(.cg-login-card-host),
    html body:not(#_cg) [data-testid="stApp"]:has(.cg-login-card-host) {
        background:
            radial-gradient(ellipse 68% 44% at 50% 0%, rgba(14, 78, 138, 0.38), transparent 70%),
            radial-gradient(ellipse 46% 36% at 88% 34%, rgba(2, 132, 199, 0.18), transparent 70%),
            #020B18 !important;
    }
    .cg-login-hero {
        text-align: center;
        padding: 18px 12px 22px 12px;
        max-width: 620px;
        margin: 0 auto;
    }
    .cg-login-hero-icon {
        font-size: 3.1rem;
        line-height: 1;
        margin-bottom: 12px;
        filter: drop-shadow(0 6px 18px rgba(14, 165, 233, 0.25));
    }
    .cg-login-hero-title {
        margin: 0 0 12px 0;
        font-size: 2.3rem;
        font-weight: 800;
        color: #F8FAFC;
        letter-spacing: -0.02em;
        line-height: 1.15;
    }
    .cg-login-hero-sub {
        color: #94A3B8;
        font-size: 1.03rem;
        line-height: 1.48;
        max-width: 490px;
        margin: 0 auto;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-login-card-host) {
        background: linear-gradient(180deg, rgba(9, 25, 45, 0.94) 0%, rgba(5, 17, 34, 0.96) 100%) !important;
        border: 1px solid rgba(56, 189, 248, 0.30) !important;
        border-radius: 18px !important;
        padding: 26px 26px 22px 26px !important;
        box-shadow: 0 20px 48px rgba(0, 0, 0, 0.50), inset 0 1px 0 rgba(147, 197, 253, 0.10) !important;
        box-sizing: border-box !important;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-login-card-host) [data-testid="stForm"],
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-login-card-host) [data-baseweb="tab-panel"] [data-testid="stVerticalBlockBorderWrapper"] {
        background: transparent !important;
        border: none !important;
        padding: 0 !important;
        box-shadow: none !important;
    }
    html body:not(#_cg) div[data-testid="stElementContainer"]:has(.cg-btn-google-host) + div[data-testid="stElementContainer"] button {
        background: #FFFFFF !important;
        background-image: none !important;
        color: #0F172A !important;
        border: 1px solid rgba(255, 255, 255, 0.92) !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        font-size: 0.98rem !important;
        min-height: 48px !important;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.28) !important;
        transition: transform 0.12s ease, background 0.12s ease !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 10px !important;
    }
    html body:not(#_cg) div[data-testid="stElementContainer"]:has(.cg-btn-google-host) + div[data-testid="stElementContainer"] button:hover {
        background: #F1F5F9 !important;
        transform: translateY(-1px) !important;
    }
    html body:not(#_cg) div[data-testid="stElementContainer"]:has(.cg-btn-google-host) + div[data-testid="stElementContainer"] button::before {
        content: "";
        display: inline-block;
        width: 20px;
        height: 20px;
        flex-shrink: 0;
        background-repeat: no-repeat;
        background-size: contain;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'%3E%3Cpath fill='%23EA4335' d='M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z'/%3E%3Cpath fill='%234285F4' d='M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z'/%3E%3Cpath fill='%23FBBC05' d='M10.53 28.59a14.5 14.5 0 0 1 0-9.18l-7.98-6.19a24.0 24.0 0 0 0 0 21.56l7.98-6.19z'/%3E%3Cpath fill='%2334A853' d='M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z'/%3E%3C/svg%3E");
    }
    html body:not(#_cg) div[data-testid="stElementContainer"]:has(.cg-btn-pwd-host) + div[data-testid="stElementContainer"] button {
        background-color: #0e2d4b !important;
        background-image: linear-gradient(180deg, #13395d 0%, #0e2d4b 100%) !important;
        border: 1px solid rgba(56, 189, 248, 0.48) !important;
        color: #E0F2FE !important;
        border-radius: 10px !important;
        font-weight: 700 !important;
        min-height: 38px !important;
        font-size: 0.85rem !important;
    }
    html body:not(#_cg) div[data-testid="stElementContainer"]:has(.cg-btn-pwd-host) + div[data-testid="stElementContainer"] button:hover {
        background-image: linear-gradient(180deg, #194875 0%, #12385c 100%) !important;
        border-color: rgba(125, 211, 252, 0.72) !important;
        color: #FFFFFF !important;
    }
    html body:not(#_cg) div[data-testid="stElementContainer"]:has(.cg-btn-logout-host) + div[data-testid="stElementContainer"] button {
        background-color: #2c0b11 !important;
        background-image: linear-gradient(180deg, #3f1119 0%, #2c0b11 100%) !important;
        border: 1px solid rgba(248, 113, 113, 0.48) !important;
        color: #FECACA !important;
        border-radius: 10px !important;
        font-weight: 700 !important;
        min-height: 38px !important;
        font-size: 0.85rem !important;
    }
    html body:not(#_cg) div[data-testid="stElementContainer"]:has(.cg-btn-logout-host) + div[data-testid="stElementContainer"] button:hover {
        background-image: linear-gradient(180deg, #541722 0%, #3a0f17 100%) !important;
        border-color: rgba(252, 165, 165, 0.75) !important;
        color: #FFFFFF !important;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-login-card-host) [data-testid="stTabs"] [role="tablist"] {
        display: flex !important;
        flex-direction: row !important;
        gap: 8px !important;
        padding: 6px 0 10px 0 !important;
        border-bottom: none !important;
        width: 100% !important;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-login-card-host) [data-testid="stTabs"] [role="tablist"] [role="tab"] {
        flex: 1 1 0% !important;
        min-width: 0 !important;
        justify-content: center !important;
        background: rgba(11, 28, 49, 0.88) !important;
        border: 1px solid rgba(125, 211, 252, 0.24) !important;
        border-radius: 10px !important;
        padding: 9px 6px !important;
        min-height: 40px !important;
        color: #CBD5E1 !important;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-login-card-host) [data-testid="stTabs"] [role="tablist"] [role="tab"][aria-selected="true"] {
        background-color: #0284C7 !important;
        background-image: linear-gradient(180deg, #0EA5E9 0%, #0284C7 100%) !important;
        border: 1px solid rgba(125, 211, 252, 0.72) !important;
        color: #FFFFFF !important;
        box-shadow: 0 3px 14px rgba(14, 165, 233, 0.30) !important;
    }
    html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-login-card-host) [data-testid="stTabs"] [role="tablist"] [role="tab"] p {
        margin: 0 !important;
        font-size: 0.85rem !important;
        font-weight: 600 !important;
        color: inherit !important;
        white-space: nowrap !important;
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
        .cg-kpi-row-3,
        .cg-kpi-row-2,
        .cg-misto-grid {
            grid-template-columns: 1fr !important;
        }
        .cg-vencidos-grid > .cg-misto-card {
            flex: 1 1 100% !important;
            max-width: 100% !important;
        }
        .cg-login-hero-title {
            font-size: 1.75rem;
        }
        html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-login-card-host) {
            padding: 18px 14px 16px 14px !important;
            border-radius: 14px !important;
        }
        html body:not(#_cg) [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cg-login-card-host) [data-testid="stTabs"] [role="tablist"] {
            flex-wrap: wrap !important;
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
    "modo_viagem": "rota",
    "notas": "bico e vela quando trocar? qual o preço?",
}

COLUNAS_MANUT_PADRAO: List[str] = ["Item", "Preço (R$)", "Intervalo (km)", "Tempo", "Observação"]
COLUNAS_AGENDA_PADRAO: List[str] = ["Item", "Última Troca (Data)", "Km da Última Troca", "Trocar a cada (meses)", "Próxima Troca (km)", "Data / Observação"]

CONFIG_NOVA_CONTA: Dict[str, Any] = {
    "veiculo": "",
    "km_atual": 0.0,
    "preco_gasolina": 0.0,
    "preco_etanol": 0.0,
    "consumo_cidade_gas": 0.0,
    "consumo_cidade_eta": 0.0,
    "consumo_rodovia_gas": 0.0,
    "consumo_rodovia_eta": 0.0,
    "km_viagem": 0.0,
    "pedagios": 0.0,
    "modo_viagem": "rota",
    "notas": "",
    "_manut_v2_migrado": True,
    "_manut_v3_reset_completo": True,
    "_agenda_v2_migrado": True,
    "_agenda_v3_migrado": True,
    "_agenda_v4_migrado": True,
}

MANUTENCAO_PADRAO: List[Dict[str, Any]] = [
    # --- 1) Cuidados rápidos, fluidos e filtros (5.000 – 10.000 km) ---
    {"Item": "Calibragem dos pneus e checagem do estepe", "Preço (R$)": 0.00, "Intervalo (km)": 5000.0, "Tempo": "15 dias", "Observação": "Calibrar sempre com pneus frios (incluir estepe). Reduz consumo e desgaste irregular."},
    {"Item": "Água/fluido do limpador de para-brisa + aditivo", "Preço (R$)": 25.00, "Intervalo (km)": 5000.0, "Tempo": "3 meses", "Observação": "Evitar detergente comum (resseca borrachas e entope os esguichos)."},
    {"Item": "Óleo do motor + filtro de óleo", "Preço (R$)": 280.00, "Intervalo (km)": 10000.0, "Tempo": "1 ano", "Observação": "Ou a cada 6 meses em uso severo (cidade / trânsito pesado). Seguir especificação do manual."},
    {"Item": "Filtro de ar do motor", "Preço (R$)": 80.00, "Intervalo (km)": 10000.0, "Tempo": "1 ano", "Observação": "Inspecionar antes se rodar em estrada de terra; filtro limpo melhora consumo e potência."},
    {"Item": "Filtro de combustível", "Preço (R$)": 35.00, "Intervalo (km)": 10000.0, "Tempo": "1 ano", "Observação": "Essencial em carros flex para proteger bicos injetores e bomba de combustível."},
    {"Item": "Filtro do ar-condicionado (cabine)", "Preço (R$)": 40.00, "Intervalo (km)": 10000.0, "Tempo": "6 meses a 1 ano", "Observação": "Trocar junto com a higienização do A/C para evitar mau cheiro, ácaros e fungos."},
    {"Item": "Alinhamento, balanceamento e rodízio de pneus", "Preço (R$)": 160.00, "Intervalo (km)": 10000.0, "Tempo": "1 ano", "Observação": "Rodízio em X/cruzado. Refazer após buracos fortes ou troca de pneus/suspensão."},
    {"Item": "Aditivo de limpeza do sistema de combustível", "Preço (R$)": 45.00, "Intervalo (km)": 10000.0, "Tempo": "6 meses", "Observação": "Ajuda a reduzir carbonização em bicos e válvulas, principalmente usando gasolina comum."},
    {"Item": "Lavagem técnica e enceramento / proteção de pintura", "Preço (R$)": 150.00, "Intervalo (km)": 10000.0, "Tempo": "6 meses", "Observação": "Protege o verniz contra sol, chuva ácida, seiva e desgaste prematuro da pintura."},
    # --- 2) Visibilidade, cabine e revisão anual (15.000 – 20.000 km) ---
    {"Item": "Palhetas do limpador de para-brisa (jogo completo)", "Preço (R$)": 90.00, "Intervalo (km)": 15000.0, "Tempo": "6 meses a 1 ano", "Observação": "Trocar dianteiras e traseira se riscarem o vidro, trepidarem ou estiverem ressecadas."},
    {"Item": "Higienização do ar-condicionado (ozônio / antibacteriano)", "Preço (R$)": 90.00, "Intervalo (km)": 15000.0, "Tempo": "1 ano", "Observação": "Fazer junto com o filtro de cabine para eliminar bactérias, fungos e mau odor."},
    {"Item": "Limpeza / hidratação de bancos e painel (proteção UV)", "Preço (R$)": 180.00, "Intervalo (km)": 20000.0, "Tempo": "1 ano", "Observação": "Evita ressecamento de plásticos, borrachas e rachaduras em bancos de couro/vinil."},
    {"Item": "Borrachas de portas e lubrificação de fechaduras/dobradiças", "Preço (R$)": 60.00, "Intervalo (km)": 20000.0, "Tempo": "1 a 2 anos", "Observação": "Reduz ruídos de vedação, infiltração de água e desgaste de maçanetas e trilhos."},
    {"Item": "Fluido de freio (DOT 4 — sangria completa)", "Preço (R$)": 120.00, "Intervalo (km)": 20000.0, "Tempo": "2 anos", "Observação": "Higroscópico: absorve umidade com o tempo e perde eficiência mesmo rodando pouco."},
    {"Item": "Revisão elétrica (alternador, partida, fusíveis e aterramentos)", "Preço (R$)": 150.00, "Intervalo (km)": 20000.0, "Tempo": "2 anos", "Observação": "Conferir carga da bateria/alternador e limpar bornes para evitar falhas na partida."},
    # --- 3) Freios, injeção, ignição e pneus (30.000 – 40.000 km) ---
    {"Item": "Pastilhas de freio dianteiras + limpeza das pinças", "Preço (R$)": 450.00, "Intervalo (km)": 30000.0, "Tempo": "2 a 3 anos", "Observação": "Inspecionar a cada 10.000 km. Trocar se espessura estiver abaixo de 2–3 mm ou chiar."},
    {"Item": "Limpeza de bicos injetores + reparos (o-rings e filtros)", "Preço (R$)": 240.00, "Intervalo (km)": 30000.0, "Tempo": "2 a 3 anos", "Observação": "Indicado em caso de engasgos, falha na partida a frio ou aumento de consumo."},
    {"Item": "Limpeza do corpo de borboleta (TBI)", "Preço (R$)": 160.00, "Intervalo (km)": 30000.0, "Tempo": "2 anos", "Observação": "Remove carbonização, estabiliza marcha lenta e melhora resposta do acelerador."},
    {"Item": "Lâmpadas (farol, lanterna, freio, ré e setas)", "Preço (R$)": 130.00, "Intervalo (km)": 30000.0, "Tempo": "2 a 3 anos", "Observação": "Conferir todas antes de viajar; evita risco de acidente e autuação/multa."},
    {"Item": "Velas de ignição", "Preço (R$)": 300.00, "Intervalo (km)": 40000.0, "Tempo": "3 anos", "Observação": "Velas gastas aumentam consumo e forçam bobina (irídio pode durar 60–100 mil km)."},
    {"Item": "Fluido de arrefecimento (radiador + água desmineralizada)", "Preço (R$)": 140.00, "Intervalo (km)": 40000.0, "Tempo": "2 anos", "Observação": "Nunca completar só com água da torneira; evita ferrugem, entupimento e superaquecimento."},
    {"Item": "Fluido da direção hidráulica (ou checagem elétrica)", "Preço (R$)": 150.00, "Intervalo (km)": 40000.0, "Tempo": "3 anos", "Observação": "Verificar nível mensalmente e observar vazamentos em mangueiras e caixa de direção."},
    {"Item": "Pneus (4 pneus + válvulas + montagem)", "Preço (R$)": 1800.00, "Intervalo (km)": 40000.0, "Tempo": "5 anos", "Observação": "Acompanhar marca TWI (1,6 mm) e validade DOT da borracha (máx. 5 anos mesmo pouco rodado)."},
    {"Item": "Recarga / revisão do gás e óleo do ar-condicionado", "Preço (R$)": 260.00, "Intervalo (km)": 40000.0, "Tempo": "3 a 4 anos", "Observação": "Fazer teste de vazamento e vácuo caso o ar perca eficiência ao gelar."},
    {"Item": "Geometria traseira / cambagem / cáster", "Preço (R$)": 180.00, "Intervalo (km)": 40000.0, "Tempo": "3 anos", "Observação": "Previne desgaste irregular nos ombros dos pneus e melhora estabilidade em curvas."},
    # --- 4) Bateria, correias, discos e suspensão (50.000 – 60.000 km) ---
    {"Item": "Bateria automotiva (60 Ah)", "Preço (R$)": 480.00, "Intervalo (km)": 50000.0, "Tempo": "2 a 3 anos", "Observação": "Testar saúde da bateria antes de viagens; evitar deixar descarregar por completo."},
    {"Item": "Cabos de vela e bobina de ignição", "Preço (R$)": 320.00, "Intervalo (km)": 50000.0, "Tempo": "4 anos", "Observação": "Avaliar fuga de corrente na troca de velas; falhas aumentam consumo e trepidação."},
    {"Item": "Buchas de bandeja, pivôs e bieletas", "Preço (R$)": 580.00, "Intervalo (km)": 50000.0, "Tempo": "3 a 4 anos", "Observação": "Batidas secas em buracos indicam folga; fazer alinhamento após substituir."},
    {"Item": "Kit correia dentada + tensor/rolamento", "Preço (R$)": 550.00, "Intervalo (km)": 50000.0, "Tempo": "4 anos", "Observação": "Se aplicável ao motor; rompimento causa dano grave ao cabeçote e válvulas."},
    {"Item": "Correia de acessórios (alternador/poly-V) + tensionador", "Preço (R$)": 260.00, "Intervalo (km)": 50000.0, "Tempo": "4 anos", "Observação": "Checar ressecamento, trincas e chiados; ideal trocar junto com a correia dentada."},
    {"Item": "Discos de freio dianteiros", "Preço (R$)": 650.00, "Intervalo (km)": 60000.0, "Tempo": "4 a 5 anos", "Observação": "Medir espessura mínima e empenamento (vibração ao frear) a cada troca de pastilha."},
    {"Item": "Lonas / sapatas de freio traseiro e cilindros de roda", "Preço (R$)": 380.00, "Intervalo (km)": 60000.0, "Tempo": "4 anos", "Observação": "Inspecionar desgaste, regulagem e possíveis vazamentos nos cilindros de roda."},
    {"Item": "Amortecedores (jogo dianteiro e traseiro)", "Preço (R$)": 1400.00, "Intervalo (km)": 60000.0, "Tempo": "4 a 5 anos", "Observação": "Checar vazamentos e estabilidade; gastos aumentam distância de frenagem e desgaste dos pneus."},
    {"Item": "Kits de amortecedor (coxins, batentes e coifas)", "Preço (R$)": 400.00, "Intervalo (km)": 60000.0, "Tempo": "4 a 5 anos", "Observação": "Trocar sempre junto com os amortecedores para evitar ruídos, folgas e sujeira na haste."},
    {"Item": "Terminais de direção e barras axiais", "Preço (R$)": 360.00, "Intervalo (km)": 60000.0, "Tempo": "4 anos", "Observação": "Folgas causam vibração no volante e perda de precisão; alinhar após trocar."},
    {"Item": "Válvula termostática + mangueiras do radiador", "Preço (R$)": 290.00, "Intervalo (km)": 60000.0, "Tempo": "4 anos", "Observação": "Previne superaquecimento; trocar se houver ressecamento, inchaço ou vazamento."},
    {"Item": "Reservatório de expansão do radiador e tampa", "Preço (R$)": 150.00, "Intervalo (km)": 60000.0, "Tempo": "4 a 5 anos", "Observação": "Trincas e tampa vencida causam perda de pressão, bolhas e vazamento de fluido."},
    {"Item": "Junta da tampa de válvulas", "Preço (R$)": 200.00, "Intervalo (km)": 60000.0, "Tempo": "4 anos", "Observação": "Trocar se houver vazamento de óleo no bloco ou óleo entrando nos poços das velas."},
    {"Item": "Cabo e regulagem do freio de mão", "Preço (R$)": 220.00, "Intervalo (km)": 60000.0, "Tempo": "4 a 5 anos", "Observação": "Se a alavanca subir demais ou não segurar em ladeira, revisar cabo e regulagem."},
    {"Item": "Polimento e vitrificação de faróis", "Preço (R$)": 160.00, "Intervalo (km)": 60000.0, "Tempo": "3 a 4 anos", "Observação": "Remove o amarelado das lentes e recupera a iluminação noturna."},
    {"Item": "Limpeza do evaporador e filtro secador do A/C", "Preço (R$)": 350.00, "Intervalo (km)": 60000.0, "Tempo": "4 a 5 anos", "Observação": "Protege o compressor e mantém a vazão de ar e resfriamento originais."},
    # --- 5) Arrefecimento, câmbio, vedação e trem de força (75.000 – 120.000 km) ---
    {"Item": "Bomba d'água", "Preço (R$)": 380.00, "Intervalo (km)": 75000.0, "Tempo": "5 anos", "Observação": "Recomendado trocar preventivamente junto com a correia dentada (economiza mão de obra)."},
    {"Item": "Óleo do câmbio (manual ou automático)", "Preço (R$)": 420.00, "Intervalo (km)": 80000.0, "Tempo": "4 a 5 anos", "Observação": "Óleo vencido causa trancos, engates duros e desgaste prematuro das engrenagens."},
    {"Item": "Bomba de combustível (refil) + pré-filtro + boia", "Preço (R$)": 420.00, "Intervalo (km)": 80000.0, "Tempo": "5 anos", "Observação": "Evitar rodar na reserva com frequência para não superaquecer a bomba e errar leitura."},
    {"Item": "Coxins do motor e do câmbio", "Preço (R$)": 520.00, "Intervalo (km)": 80000.0, "Tempo": "5 anos", "Observação": "Vibração excessiva na cabine ou trancos ao arrancar/trocar marcha indicam desgaste."},
    {"Item": "Rolamentos de roda", "Preço (R$)": 460.00, "Intervalo (km)": 80000.0, "Tempo": "5 anos", "Observação": "Ronco contínuo que aumenta conforme a velocidade indica desgaste do rolamento."},
    {"Item": "Juntas homocinéticas e coifas da transmissão", "Preço (R$)": 560.00, "Intervalo (km)": 80000.0, "Tempo": "5 anos", "Observação": "Estalos ao esterçar e acelerar indicam folga; trocar coifas rasgadas imediatamente."},
    {"Item": "Escapamento / silencioso / coxins / anéis de vedação", "Preço (R$)": 480.00, "Intervalo (km)": 80000.0, "Tempo": "5 anos", "Observação": "Checar corrosão, furos e ruído excessivo; afeta consumo, conforto e emissões."},
    {"Item": "Sonda Lambda (sensor de oxigênio)", "Preço (R$)": 320.00, "Intervalo (km)": 80000.0, "Tempo": "5 anos", "Observação": "Controla a mistura ar/combustível; sonda lenta aumenta bastante o consumo."},
    {"Item": "Sensores de rotação, fase, temperatura e MAP/MAF", "Preço (R$)": 350.00, "Intervalo (km)": 80000.0, "Tempo": "5 a 6 anos", "Observação": "Avaliar em scanner se houver luz da injeção, falha de leitura ou perda de potência."},
    {"Item": "Mangueiras e flexíveis de freio", "Preço (R$)": 280.00, "Intervalo (km)": 80000.0, "Tempo": "5 a 6 anos", "Observação": "Verificar trincas, bolhas ou ressecamento; falha compromete toda a frenagem."},
    {"Item": "Kit embreagem (platô, disco e atuador/rolamento)", "Preço (R$)": 1500.00, "Intervalo (km)": 100000.0, "Tempo": "5 a 7 anos", "Observação": "Pedal duro, alto ou patinando em subidas indica necessidade de substituição."},
    {"Item": "Molas da suspensão (jogo dianteiro e traseiro)", "Preço (R$)": 750.00, "Intervalo (km)": 100000.0, "Tempo": "6 a 8 anos", "Observação": "Trocar se o carro estiver arriado, inclinado ou com elo trincado/quebrado."},
    {"Item": "Coifas e reparo da caixa de direção", "Preço (R$)": 420.00, "Intervalo (km)": 100000.0, "Tempo": "6 anos", "Observação": "Checar folgas, ruídos ao esterçar parado e vazamento de fluido/graxa."},
    {"Item": "Radiador / eletroventilador (ventoinha)", "Preço (R$)": 650.00, "Intervalo (km)": 100000.0, "Tempo": "6 a 8 anos", "Observação": "Inspecionar aletas obstruídas, vazamentos e acionamento correto dos estágios."},
    {"Item": "Amortecedores a gás do porta-malas", "Preço (R$)": 140.00, "Intervalo (km)": 100000.0, "Tempo": "5 a 7 anos", "Observação": "Trocar o par quando a tampa não sustentar mais o peso ou descer rápido demais."},
    {"Item": "Retentores de virabrequim e comando de válvulas", "Preço (R$)": 450.00, "Intervalo (km)": 120000.0, "Tempo": "6 a 8 anos", "Observação": "Avaliar vazamentos de óleo na região das correias e embreagem ao revisar."},
    {"Item": "Catalisador", "Preço (R$)": 1200.00, "Intervalo (km)": 120000.0, "Tempo": "8 a 10 anos", "Observação": "Trocar se houver perda de rendimento, cheiro de enxofre ou falha na inspeção de emissões."},
]

AGENDA_PADRAO: List[Dict[str, Any]] = [
    {"Item": "Encerar", "Última Troca (Data)": None, "Km da Última Troca": None, "Trocar a cada (meses)": 6, "Próxima Troca (km)": None, "Data / Observação": "a partir de 01/27"},
    {"Item": "Bateria", "Última Troca (Data)": "2024-03-11", "Km da Última Troca": None, "Trocar a cada (meses)": 30, "Próxima Troca (km)": None, "Data / Observação": "Troquei 11/03/24"},
    {"Item": "Revisão Completa", "Última Troca (Data)": None, "Km da Última Troca": None, "Trocar a cada (meses)": 12, "Próxima Troca (km)": 250000.0, "Data / Observação": ""},
    {"Item": "Óleo motor + Filtro do óleo", "Última Troca (Data)": "2026-12-11", "Km da Última Troca": None, "Trocar a cada (meses)": 12, "Próxima Troca (km)": None, "Data / Observação": "Troquei dia 11/12/2026 (xxx km)"},
    {"Item": "Filtro de ar do motor", "Última Troca (Data)": None, "Km da Última Troca": None, "Trocar a cada (meses)": 12, "Próxima Troca (km)": 234000.0, "Data / Observação": ""},
    {"Item": "Alinhamento e balanceamento, rodízio de pneu em X", "Última Troca (Data)": None, "Km da Última Troca": None, "Trocar a cada (meses)": 12, "Próxima Troca (km)": 234000.0, "Data / Observação": ""},
    {"Item": "Filtro do combustível", "Última Troca (Data)": None, "Km da Última Troca": None, "Trocar a cada (meses)": 12, "Próxima Troca (km)": 234000.0, "Data / Observação": ""},
    {"Item": "Filtro do ar condicionado", "Última Troca (Data)": None, "Km da Última Troca": None, "Trocar a cada (meses)": 12, "Próxima Troca (km)": 234000.0, "Data / Observação": ""},
    {"Item": "Fluído de freio", "Última Troca (Data)": None, "Km da Última Troca": None, "Trocar a cada (meses)": 24, "Próxima Troca (km)": 234000.0, "Data / Observação": ""},
    {"Item": "Pastilha de freio / Limpeza do freio", "Última Troca (Data)": None, "Km da Última Troca": None, "Trocar a cada (meses)": 24, "Próxima Troca (km)": 234000.0, "Data / Observação": ""},
    {"Item": "Discos de freio", "Última Troca (Data)": None, "Km da Última Troca": None, "Trocar a cada (meses)": 48, "Próxima Troca (km)": 234000.0, "Data / Observação": ""},
    {"Item": "Pneu", "Última Troca (Data)": None, "Km da Última Troca": None, "Trocar a cada (meses)": 60, "Próxima Troca (km)": 250000.0, "Data / Observação": ""},
    {"Item": "Kit Correia dentada", "Última Troca (Data)": None, "Km da Última Troca": None, "Trocar a cada (meses)": 48, "Próxima Troca (km)": 250000.0, "Data / Observação": ""},
    {"Item": "Fluído do radiador", "Última Troca (Data)": None, "Km da Última Troca": None, "Trocar a cada (meses)": 24, "Próxima Troca (km)": 250000.0, "Data / Observação": "Completando a 250.000 km"},
    {"Item": "Fluído da Transmissão / Direção Hidráulica", "Última Troca (Data)": None, "Km da Última Troca": None, "Trocar a cada (meses)": 36, "Próxima Troca (km)": 250000.0, "Data / Observação": "Completando a 250.000 km"},
    {"Item": "Correia do alternador", "Última Troca (Data)": None, "Km da Última Troca": None, "Trocar a cada (meses)": 48, "Próxima Troca (km)": 250000.0, "Data / Observação": ""},
    {"Item": "Velas de ignição", "Última Troca (Data)": None, "Km da Última Troca": None, "Trocar a cada (meses)": 36, "Próxima Troca (km)": 250000.0, "Data / Observação": ""},
    {"Item": "Óleo do câmbio", "Última Troca (Data)": None, "Km da Última Troca": None, "Trocar a cada (meses)": 48, "Próxima Troca (km)": 250000.0, "Data / Observação": ""},
    {"Item": "Bomba d'água", "Última Troca (Data)": None, "Km da Última Troca": None, "Trocar a cada (meses)": 60, "Próxima Troca (km)": 250000.0, "Data / Observação": ""},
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


GITHUB_REPO_PADRAO = "tsiqueirasst/calculadora-km-carro"
GITHUB_BRANCH_DADOS_PADRAO = "dados"
GITHUB_ARQ_DADOS_PADRAO = "dados_salvos.json"


def _ler_secret_texto(chave: str) -> str:
    try:
        if chave in st.secrets:
            return str(st.secrets[chave] or "").strip()
    except Exception:
        pass
    return str(os.environ.get(chave) or "").strip()


def _ler_config_github_persist() -> Dict[str, str]:
    token = _ler_secret_texto("GITHUB_TOKEN") or _ler_secret_texto("GH_TOKEN")
    repo = _ler_secret_texto("GITHUB_REPO") or GITHUB_REPO_PADRAO
    branch = _ler_secret_texto("GITHUB_DATA_BRANCH") or GITHUB_BRANCH_DADOS_PADRAO
    u_hash = str(st.session_state.get("_auth_loaded_user_hash") or "").strip()
    if u_hash:
        path = f"dados_usuarios/{u_hash}.json"
    else:
        path = _ler_secret_texto("GITHUB_DATA_PATH") or GITHUB_ARQ_DADOS_PADRAO
    return {"token": token, "repo": repo, "branch": branch, "path": path}


def _caminho_dados_usuario() -> str:
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    except Exception:
        base_dir = "."
    u_hash = str(st.session_state.get("_auth_loaded_user_hash") or "").strip()
    nome = f".cg_dados_usuario_{u_hash}.json" if u_hash else ".cg_dados_usuario.json"
    return os.path.join(base_dir, nome)


def _limpar_para_json(obj: Any) -> Any:
    if obj is None or isinstance(obj, (bool, str)):
        return obj
    if isinstance(obj, pd.Timestamp):
        return None if pd.isna(obj) else obj.date().isoformat()
    if isinstance(obj, datetime):
        return obj.date().isoformat()
    if isinstance(obj, date):
        return obj.isoformat()
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        v = float(obj)
        return None if (math.isnan(v) or math.isinf(v)) else v
    try:
        if pd.isna(obj):
            return None
    except Exception:
        pass
    if isinstance(obj, dict):
        return {str(k): _limpar_para_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_limpar_para_json(x) for x in obj]
    return obj


def _parse_data_br(val: Any) -> Optional[date]:
    if val is None:
        return None
    try:
        if pd.isna(val):
            return None
    except Exception:
        pass
    if isinstance(val, pd.Timestamp):
        return val.date()
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    s = str(val).strip()
    if not s or s.lower() in ("none", "nat", "nan", "—", "-"):
        return None
    if s.lower() == "hoje":
        return date.today()
    m_iso = re.search(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s)
    if m_iso:
        try:
            return date(int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3)))
        except Exception:
            pass
    m_br = re.search(r"(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4})", s)
    if m_br:
        try:
            d_i, m_i, y_i = int(m_br.group(1)), int(m_br.group(2)), int(m_br.group(3))
            if y_i < 100:
                y_i += 2000
            return date(y_i, m_i, d_i)
        except Exception:
            pass
    so_dig = re.sub(r"\D", "", s)
    if len(so_dig) == 8:
        try:
            return date(int(so_dig[4:8]), int(so_dig[2:4]), int(so_dig[0:2]))
        except Exception:
            pass
    elif len(so_dig) == 6:
        try:
            return date(2000 + int(so_dig[4:6]), int(so_dig[2:4]), int(so_dig[0:2]))
        except Exception:
            pass
    return None


def _somar_meses(dt: date, meses: float) -> date:
    m_int = int(round(meses))
    if m_int <= 0:
        return dt
    tot_m = (dt.month - 1) + m_int
    ano = dt.year + (tot_m // 12)
    mes = (tot_m % 12) + 1
    dia = min(dt.day, monthrange(ano, mes)[1])
    return date(ano, mes, dia)


def _texto_tempo_to_meses(txt: Any) -> Optional[int]:
    s = str(txt or "").strip().lower()
    if not s:
        return None
    m_ano = re.search(r"(\d+)\s*ano", s)
    if m_ano and "mes" not in s and "mês" not in s:
        return max(1, int(m_ano.group(1)) * 12)
    m_mes = re.search(r"(\d+)\s*m[eê]s", s)
    if m_mes:
        return max(1, int(m_mes.group(1)))
    m_dia = re.search(r"(\d+)\s*dia", s)
    if m_dia:
        return 1
    return None


def _fmt_dias_restantes(dias: int) -> str:
    abs_d = abs(int(dias))
    if abs_d == 0:
        return "hoje"
    if abs_d >= 365:
        anos = abs_d // 365
        meses = (abs_d % 365) // 30
        a_txt = f"{anos} ano" if anos == 1 else f"{anos} anos"
        if meses > 0:
            m_txt = "1 mês" if meses == 1 else f"{meses} meses"
            return f"{a_txt} e {m_txt}"
        return a_txt
    if abs_d >= 30:
        meses = abs_d // 30
        resto_d = abs_d % 30
        m_txt = "1 mês" if meses == 1 else f"{meses} meses"
        if resto_d > 0:
            d_txt = "1 dia" if resto_d == 1 else f"{resto_d} dias"
            return f"{m_txt} e {d_txt}"
        return m_txt
    return "1 dia" if abs_d == 1 else f"{abs_d} dias"


def _assinatura_pacote(pacote: Dict[str, Any]) -> str:
    base = {k: v for k, v in pacote.items() if k != "salvo_em"}
    raw = json.dumps(_limpar_para_json(base), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _montar_pacote_dados(cfg_obj: Dict[str, Any]) -> Dict[str, Any]:
    dados_end = _carregar_enderecos_usuario()
    return _limpar_para_json(
        {
            "versao": 2,
            "salvo_em": datetime.now().isoformat(timespec="seconds"),
            "cfg": dict(cfg_obj),
            "manutencao": st.session_state["df_manut"].to_dict(orient="records"),
            "agenda": st.session_state["df_agenda"].to_dict(orient="records"),
            "favoritos_enderecos": dados_end["favoritos"],
            "historico_enderecos": dados_end["historico"],
        }
    )


def _gh_api_request(
    method: str,
    endpoint: str,
    token: str,
    payload: Optional[Dict[str, Any]] = None,
    timeout: int = 12,
) -> Tuple[int, Optional[Dict[str, Any]]]:
    url = f"https://api.github.com{endpoint}"
    data_bytes = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data_bytes,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "calculadora-km-carro",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            txt = resp.read().decode("utf-8")
            return resp.status, (json.loads(txt) if txt else {})
    except urllib.error.HTTPError as err:
        try:
            err_txt = err.read().decode("utf-8")
            err_json = json.loads(err_txt) if err_txt else {}
        except Exception:
            err_json = {"message": str(err)}
        return int(err.code), err_json


def _gh_garantir_branch(cfg_gh: Dict[str, str]) -> bool:
    repo, branch, token = cfg_gh["repo"], cfg_gh["branch"], cfg_gh["token"]
    st_code, _ = _gh_api_request("GET", f"/repos/{repo}/git/ref/heads/{urllib.parse.quote(branch, safe='')}", token)
    if st_code == 200:
        return True
    if st_code != 404:
        return False
    st_repo, repo_info = _gh_api_request("GET", f"/repos/{repo}", token)
    if st_repo != 200 or not isinstance(repo_info, dict):
        return False
    base_br = str(repo_info.get("default_branch") or "main")
    st_base, base_info = _gh_api_request("GET", f"/repos/{repo}/git/ref/heads/{urllib.parse.quote(base_br, safe='')}", token)
    if st_base != 200 or not isinstance(base_info, dict):
        return False
    sha_base = str((base_info.get("object") or {}).get("sha") or "").strip()
    if not sha_base:
        return False
    st_mk, _ = _gh_api_request(
        "POST",
        f"/repos/{repo}/git/refs",
        token,
        {"ref": f"refs/heads/{branch}", "sha": sha_base},
    )
    return st_mk in (200, 201, 422)


def _carregar_dados_github(cfg_gh: Dict[str, str]) -> Optional[Dict[str, Any]]:
    token, repo, branch, path = cfg_gh["token"], cfg_gh["repo"], cfg_gh["branch"], cfg_gh["path"]
    if not token:
        return None
    q_path = urllib.parse.quote(path, safe="/")
    q_br = urllib.parse.quote(branch, safe="")
    st_code, resp = _gh_api_request("GET", f"/repos/{repo}/contents/{q_path}?ref={q_br}", token)
    if st_code != 200 or not isinstance(resp, dict):
        return None
    sha_arq = str(resp.get("sha") or "")
    if sha_arq:
        st.session_state["_persist_gh_sha"] = sha_arq
    b64_content = str(resp.get("content") or "").replace("\n", "")
    if not b64_content:
        return None
    try:
        raw = json.loads(base64.b64decode(b64_content).decode("utf-8"))
        return raw if isinstance(raw, dict) else None
    except Exception:
        return None


def _salvar_dados_github(cfg_gh: Dict[str, str], pacote: Dict[str, Any]) -> Tuple[bool, str]:
    token, repo, branch, path = cfg_gh["token"], cfg_gh["repo"], cfg_gh["branch"], cfg_gh["path"]
    if not token:
        return False, "GITHUB_TOKEN não configurado."
    if not _gh_garantir_branch(cfg_gh):
        return False, f"Não foi possível acessar ou criar o branch '{branch}' no repositório {repo}."
    q_path = urllib.parse.quote(path, safe="/")
    q_br = urllib.parse.quote(branch, safe="")
    conteudo_b64 = base64.b64encode(json.dumps(pacote, ensure_ascii=False, indent=2).encode("utf-8")).decode("ascii")

    for tentativa in range(2):
        sha_at = str(st.session_state.get("_persist_gh_sha") or "")
        if not sha_at or tentativa > 0:
            st_get, info_get = _gh_api_request("GET", f"/repos/{repo}/contents/{q_path}?ref={q_br}", token)
            if st_get == 200 and isinstance(info_get, dict):
                sha_at = str(info_get.get("sha") or "")
            else:
                sha_at = ""
        body: Dict[str, Any] = {
            "message": f"chore(dados): salva estado do usuário ({pacote.get('salvo_em', '')})",
            "content": conteudo_b64,
            "branch": branch,
        }
        if sha_at:
            body["sha"] = sha_at
        st_put, resp_put = _gh_api_request("PUT", f"/repos/{repo}/contents/{q_path}", token, body)
        if st_put in (200, 201) and isinstance(resp_put, dict):
            novo_sha = str(((resp_put.get("content") or {}).get("sha")) or "")
            if novo_sha:
                st.session_state["_persist_gh_sha"] = novo_sha
            return True, ""
        if st_put != 409:
            msg = str((resp_put or {}).get("message") or f"HTTP {st_put}")
            return False, msg
    return False, "Conflito de versão ao salvar no GitHub."


def _aplicar_pacote_estado(raw: Dict[str, Any]) -> None:
    conta_logada = bool(str(st.session_state.get("_auth_loaded_user_hash") or "").strip())
    base_cfg = CONFIG_NOVA_CONTA if conta_logada else CONFIG_PADRAO
    if isinstance(raw.get("cfg"), dict):
        st.session_state["cfg"] = {**base_cfg, **raw["cfg"]}
    if isinstance(raw.get("manutencao"), list):
        st.session_state["df_manut"] = (
            pd.DataFrame(raw["manutencao"])
            if len(raw["manutencao"]) > 0
            else pd.DataFrame(columns=COLUNAS_MANUT_PADRAO)
        )
    if isinstance(raw.get("agenda"), list):
        st.session_state["df_agenda"] = (
            pd.DataFrame(raw["agenda"])
            if len(raw["agenda"]) > 0
            else pd.DataFrame(columns=COLUNAS_AGENDA_PADRAO)
        )
    if isinstance(raw.get("favoritos_enderecos"), list) or isinstance(raw.get("historico_enderecos"), list):
        favs = [x for x in (raw.get("favoritos_enderecos") or []) if isinstance(x, dict) and str(x.get("endereco") or "").strip()]
        hist = [x for x in (raw.get("historico_enderecos") or []) if isinstance(x, dict) and str(x.get("endereco") or "").strip()]
        _salvar_enderecos_usuario(favs, hist[:25])


def _salvar_dados_persistidos(pacote: Dict[str, Any], forcar_cloud: bool = False) -> None:
    sig = _assinatura_pacote(pacote)
    if forcar_cloud or sig != st.session_state.get("_persist_sig_local"):
        try:
            with open(_caminho_dados_usuario(), "w", encoding="utf-8") as fp:
                json.dump(pacote, fp, ensure_ascii=False, indent=2)
            st.session_state["_persist_sig_local"] = sig
            st.session_state["_persist_ultimo_salvo"] = pacote.get("salvo_em", "")
        except Exception:
            pass

    cfg_gh = _ler_config_github_persist()
    if not cfg_gh["token"]:
        st.session_state["_persist_cloud_ativo"] = False
        return
    st.session_state["_persist_cloud_ativo"] = True

    agora = time.time()
    ult_ts = float(st.session_state.get("_persist_ultimo_ts_cloud") or 0.0)
    precisa_cloud = forcar_cloud or (sig != st.session_state.get("_persist_sig_cloud") and (agora - ult_ts) >= 3.0)
    if not precisa_cloud:
        return

    st.session_state["_persist_ultimo_ts_cloud"] = agora
    ok, err_msg = _salvar_dados_github(cfg_gh, pacote)
    if ok:
        st.session_state["_persist_sig_cloud"] = sig
        st.session_state["_persist_ultimo_cloud"] = pacote.get("salvo_em", "")
        st.session_state["_persist_erro_cloud"] = ""
    else:
        st.session_state["_persist_erro_cloud"] = err_msg


MAX_UNDO_STEPS = 100


def _capturar_snapshot_undo() -> Dict[str, Any]:
    dados_end = _carregar_enderecos_usuario()
    df_m = st.session_state.get("df_manut")
    df_a = st.session_state.get("df_agenda")
    manut_cols = list(df_m.columns) if isinstance(df_m, pd.DataFrame) else []
    agenda_cols = list(df_a.columns) if isinstance(df_a, pd.DataFrame) else []
    manut_rows = df_m.to_dict(orient="records") if isinstance(df_m, pd.DataFrame) else []
    agenda_rows = df_a.to_dict(orient="records") if isinstance(df_a, pd.DataFrame) else []

    return _limpar_para_json(
        {
            "cfg": dict(st.session_state.get("cfg") or CONFIG_PADRAO),
            "manut_cols": manut_cols,
            "manutencao": manut_rows,
            "agenda_cols": agenda_cols,
            "agenda": agenda_rows,
            "favoritos_enderecos": list(dados_end.get("favoritos") or []),
            "historico_enderecos": list(dados_end.get("historico") or []),
            "rota_origem": str(st.session_state.get("rota_origem") or ""),
            "rota_num_origem": str(st.session_state.get("rota_num_origem") or ""),
            "rota_destino": str(st.session_state.get("rota_destino") or ""),
            "rota_num_destino": str(st.session_state.get("rota_num_destino") or ""),
            "rota_extras": list(st.session_state.get("rota_extras") or []),
            "rota_ida_volta": bool(st.session_state.get("rota_ida_volta", False)),
            "rota_pedagio_manual": float(st.session_state.get("rota_pedagio_manual", 0.0)),
        }
    )


def _assinatura_undo(snap: Dict[str, Any]) -> str:
    raw = json.dumps(_limpar_para_json(snap), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _aplicar_snapshot_undo(snap: Dict[str, Any]) -> None:
    cfg_rest = {**CONFIG_PADRAO, **(snap.get("cfg") or {})}
    st.session_state["cfg"] = cfg_rest
    st.session_state["_sync_modo_viagem"] = str(cfg_rest.get("modo_viagem") or "rota")

    m_cols = snap.get("manut_cols")
    m_rows = snap.get("manutencao") or []
    st.session_state["df_manut"] = pd.DataFrame(m_rows, columns=m_cols if isinstance(m_cols, list) and m_cols else None)

    a_cols = snap.get("agenda_cols")
    a_rows = snap.get("agenda") or []
    st.session_state["df_agenda"] = pd.DataFrame(a_rows, columns=a_cols if isinstance(a_cols, list) and a_cols else None)

    favs_r = snap.get("favoritos_enderecos") if isinstance(snap.get("favoritos_enderecos"), list) else []
    hist_r = snap.get("historico_enderecos") if isinstance(snap.get("historico_enderecos"), list) else []
    _salvar_enderecos_usuario(favs_r, hist_r)

    st.session_state["rota_origem"] = str(snap.get("rota_origem") or "")
    st.session_state["rota_num_origem"] = str(snap.get("rota_num_origem") or "")
    st.session_state["rota_destino"] = str(snap.get("rota_destino") or "")
    st.session_state["rota_num_destino"] = str(snap.get("rota_num_destino") or "")
    st.session_state["rota_extras"] = list(snap.get("rota_extras") or [])
    st.session_state["rota_ida_volta"] = bool(snap.get("rota_ida_volta", False))
    st.session_state["rota_pedagio_manual"] = float(snap.get("rota_pedagio_manual", 0.0))

    st.session_state["wseq"] = int(st.session_state.get("wseq") or 1) + 1
    st.session_state["_manut_col_seq"] = int(st.session_state.get("_manut_col_seq") or 0) + 1
    st.session_state["_agenda_col_seq"] = int(st.session_state.get("_agenda_col_seq") or 0) + 1
    st.session_state["_rota_swap_seq"] = int(st.session_state.get("_rota_swap_seq") or 0) + 1
    st.session_state["chk_rota_iv"] = bool(snap.get("rota_ida_volta", False))
    st.session_state["inp_ped_rota_manual"] = float(snap.get("rota_pedagio_manual", 0.0))

    _salvar_dados_persistidos(_montar_pacote_dados(cfg_rest), forcar_cloud=False)


def _registrar_snapshot_undo() -> None:
    snap = _capturar_snapshot_undo()
    sig = _assinatura_undo(snap)
    stack = st.session_state.get("_undo_stack")
    if not isinstance(stack, list) or not stack:
        st.session_state["_undo_stack"] = [{"sig": sig, "snap": snap}]
        st.session_state.pop("_undo_ignore_once", None)
        return
    if st.session_state.pop("_undo_ignore_once", False):
        return
    if stack[-1].get("sig") != sig:
        stack.append({"sig": sig, "snap": snap})
        if len(stack) > MAX_UNDO_STEPS:
            del stack[: len(stack) - MAX_UNDO_STEPS]
        st.session_state["_undo_stack"] = stack


def _callback_desfazer_global() -> None:
    stack = st.session_state.get("_undo_stack")
    if not isinstance(stack, list) or len(stack) <= 1:
        return
    stack.pop()
    anterior = stack[-1]["snap"]
    st.session_state["_undo_stack"] = stack
    st.session_state["_undo_ignore_once"] = True
    _aplicar_snapshot_undo(anterior)
    restantes = max(0, len(stack) - 1)
    st.toast(f"Desfeito! ({restantes} passo(s) restante(s))", icon="↩️")


def _texto_limpo_celula(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and math.isnan(v):
        return ""
    s = str(v).strip()
    return "" if s.lower() == "none" else s


def _completar_manutencao_padrao(df_raw: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
    df = df_raw.copy() if isinstance(df_raw, pd.DataFrame) else pd.DataFrame(MANUTENCAO_PADRAO)
    mapa_padrao = {str(x["Item"]).strip().lower(): x for x in MANUTENCAO_PADRAO}
    if "Item" not in df.columns:
        return pd.DataFrame(MANUTENCAO_PADRAO), len(MANUTENCAO_PADRAO)
    if "Tempo" not in df.columns:
        pos_t = (
            list(df.columns).index("Intervalo (km)") + 1
            if "Intervalo (km)" in df.columns
            else len(df.columns)
        )
        df.insert(pos_t, "Tempo", "")
    if "Observação" not in df.columns:
        df["Observação"] = ""

    df["Tempo"] = df["Tempo"].apply(_texto_limpo_celula)
    df["Observação"] = df["Observação"].apply(_texto_limpo_celula)

    for idx_r in df.index:
        chave_it = _texto_limpo_celula(df.at[idx_r, "Item"]).lower()
        if chave_it in mapa_padrao:
            ref_it = mapa_padrao[chave_it]
            if not df.at[idx_r, "Tempo"]:
                df.at[idx_r, "Tempo"] = str(ref_it.get("Tempo") or "")
            if not df.at[idx_r, "Observação"]:
                df.at[idx_r, "Observação"] = str(ref_it.get("Observação") or "")

    existentes = {_texto_limpo_celula(x).lower() for x in df["Item"].tolist()}
    novas_linhas = [dict(x) for x in MANUTENCAO_PADRAO if str(x["Item"]).strip().lower() not in existentes]
    if novas_linhas:
        df_novas = pd.DataFrame(novas_linhas)
        for col_extra in df.columns:
            if col_extra not in df_novas.columns:
                df_novas[col_extra] = ""
        df = pd.concat([df, df_novas[df.columns]], ignore_index=True)
    return df, len(novas_linhas)


def _norm_busca(texto: Any) -> str:
    s = _texto_limpo_celula(texto).lower()
    if not s:
        return ""
    s_nfd = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in s_nfd if not unicodedata.combining(ch))


def _chave_canonica_item(texto: Any) -> str:
    s = _norm_busca(texto)
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return s


def _sincronizar_agenda_com_manutencao(
    df_ag_raw: pd.DataFrame,
    df_manut_raw: pd.DataFrame,
) -> Tuple[pd.DataFrame, int]:
    df_ag = df_ag_raw.copy() if isinstance(df_ag_raw, pd.DataFrame) else pd.DataFrame(AGENDA_PADRAO)
    if "Item" not in df_ag.columns:
        df_ag["Item"] = ""
    if "Próxima Troca (km)" not in df_ag.columns:
        df_ag["Próxima Troca (km)"] = np.nan
    if "Data / Observação" not in df_ag.columns:
        df_ag["Data / Observação"] = ""
    df_ag["Data / Observação"] = df_ag["Data / Observação"].apply(_texto_limpo_celula)

    aliases_evitar = {
        "oleo motor filtro do oleo": "oleo motor",
        "filtro do combustivel": "filtro combustivel",
        "filtro de combustivel": "filtro combustivel",
        "alinhamento e balanceamento rodizio de pneu em x": "alinhamento e balanceamento",
        "pneu": "pneu",
        "bateria": "bateria",
        "bateria automotiva": "bateria",
        "encerar": "enceramento",
        "enceramento protecao de pintura": "enceramento",
        "discos de freio": "discos de freio",
        "discos de freio sensor de combustivel": "discos de freio",
    }

    def _chave_dedup(nome: Any) -> str:
        c = _chave_canonica_item(nome)
        return aliases_evitar.get(c, c)

    existentes = {_chave_dedup(x) for x in df_ag["Item"].tolist() if _chave_canonica_item(x)}
    novas: List[Dict[str, Any]] = []

    if isinstance(df_manut_raw, pd.DataFrame) and "Item" in df_manut_raw.columns:
        for _, rm in df_manut_raw.iterrows():
            nm = _texto_limpo_celula(rm.get("Item"))
            if not nm:
                continue
            ch = _chave_dedup(nm)
            if not ch or ch in existentes:
                continue
            existentes.add(ch)
            partes_ref: List[str] = []
            try:
                iv = float(rm.get("Intervalo (km)") or 0.0)
                if iv > 0:
                    partes_ref.append(f"A cada {fmt_num(iv, 0)} km")
            except Exception:
                pass
            tp = _texto_limpo_celula(rm.get("Tempo"))
            if tp:
                partes_ref.append(tp)
            meses_sug = _texto_tempo_to_meses(tp)
            nova_linha: Dict[str, Any] = {
                "Item": nm,
                "Última Troca (Data)": None,
                "Km da Última Troca": None,
                "Trocar a cada (meses)": meses_sug,
                "Próxima Troca (km)": None,
                "Data / Observação": " · ".join(partes_ref) if partes_ref else "Definir km ou data",
            }
            for col_ex in df_ag.columns:
                if col_ex not in nova_linha:
                    nova_linha[col_ex] = ""
            novas.append(nova_linha)

    if novas:
        df_n = pd.DataFrame(novas)
        for col_req in ("Última Troca (Data)", "Km da Última Troca", "Trocar a cada (meses)"):
            if col_req not in df_ag.columns:
                df_ag[col_req] = None
        df_ag = pd.concat([df_ag, df_n[df_ag.columns]], ignore_index=True)
    return df_ag, len(novas)


def _chave_alias_agenda_manut(nome: Any) -> str:
    aliases = {
        "oleo motor filtro do oleo": "oleo motor",
        "oleo do motor filtro de oleo": "oleo motor",
        "oleo motor": "oleo motor",
        "filtro do combustivel": "filtro combustivel",
        "filtro de combustivel": "filtro combustivel",
        "alinhamento e balanceamento rodizio de pneu em x": "alinhamento balanceamento rodizio",
        "alinhamento balanceamento e rodizio de pneus": "alinhamento balanceamento rodizio",
        "pneu": "pneu",
        "pneus": "pneu",
        "bateria": "bateria",
        "bateria automotiva": "bateria",
        "encerar": "enceramento",
        "enceramento protecao de pintura": "enceramento",
        "lavagem tecnica e enceramento protecao de pintura": "enceramento",
        "discos de freio": "discos de freio",
        "discos de freio dianteiros": "discos de freio",
        "discos de freio sensor de combustivel": "discos de freio",
        "pastilha de freio limpeza do freio": "pastilha de freio",
        "pastilhas de freio dianteiras limpeza das pincas": "pastilha de freio",
        "fluido do radiador": "fluido radiador arrefecimento",
        "fluido de arrefecimento": "fluido radiador arrefecimento",
        "fluido da transmissao direcao hidraulica": "fluido direcao hidraulica",
        "fluido da direcao hidraulica": "fluido direcao hidraulica",
        "kit correia dentada": "kit correia dentada",
        "kit correia dentada tensor rolamento": "kit correia dentada",
        "correia do alternador": "correia alternador acessorios",
        "correia de acessorios tensionador": "correia alternador acessorios",
        "oleo do cambio": "oleo do cambio",
        "bomba d agua": "bomba d agua",
    }
    c = _chave_canonica_item(nome)
    return aliases.get(c, c)


def _sincronizar_agenda_total_com_manutencao(
    df_ag_raw: pd.DataFrame,
    df_manut_raw: pd.DataFrame,
) -> Tuple[pd.DataFrame, int, int, int, int]:
    """Substitui itens e prazo ('A cada') da Agenda pelos da tabela de Manutenção,
    preservando dados próprios não puxados (Última Troca, Km na Troca, Próx. Troca (km), Observação e extras)."""
    df_ag = df_ag_raw.copy() if isinstance(df_ag_raw, pd.DataFrame) else pd.DataFrame(AGENDA_PADRAO)
    for col_req in ("Item", "Última Troca (Data)", "Km da Última Troca", "Trocar a cada (meses)", "Próxima Troca (km)", "Data / Observação"):
        if col_req not in df_ag.columns:
            df_ag[col_req] = np.nan if col_req in ("Km da Última Troca", "Trocar a cada (meses)", "Próxima Troca (km)") else (None if col_req == "Última Troca (Data)" else "")

    cols_principais = {"Item", "Última Troca (Data)", "Km da Última Troca", "Trocar a cada (meses)", "Próxima Troca (km)", "Data / Observação"}
    cols_extras = [c for c in df_ag.columns if c not in cols_principais]
    cols_finais = ["Item", "Última Troca (Data)", "Km da Última Troca", "Trocar a cada (meses)", "Próxima Troca (km)", "Data / Observação"] + cols_extras

    def _tem_dados_proprios(row: Any) -> int:
        score = 0
        if _parse_data_br(row.get("Última Troca (Data)")) is not None:
            score += 4
        for col_n in ("Km da Última Troca", "Próxima Troca (km)"):
            v = row.get(col_n)
            if v is not None and not (isinstance(v, float) and np.isnan(v)):
                try:
                    if float(v) > 0:
                        score += 2
                except Exception:
                    pass
        if _texto_limpo_celula(row.get("Data / Observação")):
            score += 1
        for ce in cols_extras:
            v = row.get(ce)
            if v is not None and not (isinstance(v, float) and np.isnan(v)) and _texto_limpo_celula(v):
                score += 1
        return score

    mapa_exist: Dict[str, Dict[str, Any]] = {}
    mapa_score: Dict[str, int] = {}
    chaves_exist_orig: set = set()
    for _, ra in df_ag.iterrows():
        nm_a = _texto_limpo_celula(ra.get("Item"))
        if not nm_a:
            continue
        ch_a = _chave_alias_agenda_manut(nm_a)
        if not ch_a:
            continue
        chaves_exist_orig.add(ch_a)
        sc = _tem_dados_proprios(ra)
        if ch_a not in mapa_exist or sc > mapa_score.get(ch_a, -1):
            mapa_exist[ch_a] = ra.to_dict()
            mapa_score[ch_a] = sc

    novas_linhas: List[Dict[str, Any]] = []
    chaves_usadas: set = set()
    qtd_preservados = 0
    qtd_novos = 0

    if isinstance(df_manut_raw, pd.DataFrame) and "Item" in df_manut_raw.columns:
        for _, rm in df_manut_raw.iterrows():
            nm_m = _texto_limpo_celula(rm.get("Item"))
            if not nm_m:
                continue
            ch_m = _chave_alias_agenda_manut(nm_m)
            if not ch_m or ch_m in chaves_usadas:
                continue
            chaves_usadas.add(ch_m)

            meses_m = _texto_tempo_to_meses(rm.get("Tempo"))
            prev = mapa_exist.get(ch_m)
            if prev is not None:
                qtd_preservados += 1
                nova: Dict[str, Any] = {
                    "Item": nm_m,
                    "Última Troca (Data)": prev.get("Última Troca (Data)"),
                    "Km da Última Troca": prev.get("Km da Última Troca"),
                    "Trocar a cada (meses)": meses_m if meses_m is not None else np.nan,
                    "Próxima Troca (km)": prev.get("Próxima Troca (km)"),
                    "Data / Observação": _texto_limpo_celula(prev.get("Data / Observação")),
                }
                for ce in cols_extras:
                    nova[ce] = prev.get(ce)
            else:
                qtd_novos += 1
                nova = {
                    "Item": nm_m,
                    "Última Troca (Data)": None,
                    "Km da Última Troca": np.nan,
                    "Trocar a cada (meses)": meses_m if meses_m is not None else np.nan,
                    "Próxima Troca (km)": np.nan,
                    "Data / Observação": "",
                }
                for ce in cols_extras:
                    nova[ce] = np.nan if pd.api.types.is_numeric_dtype(df_ag[ce]) else ""
            novas_linhas.append(nova)

    qtd_removidos = len(chaves_exist_orig - chaves_usadas)
    df_nova = pd.DataFrame(novas_linhas, columns=cols_finais)
    for col_num in ("Km da Última Troca", "Trocar a cada (meses)", "Próxima Troca (km)"):
        df_nova[col_num] = pd.to_numeric(df_nova[col_num], errors="coerce")
    return df_nova, len(novas_linhas), qtd_preservados, qtd_removidos, qtd_novos


def _completar_colunas_tempo_agenda(df_ag_raw: pd.DataFrame, df_manut_raw: pd.DataFrame) -> pd.DataFrame:
    df_ag = df_ag_raw.copy() if isinstance(df_ag_raw, pd.DataFrame) else pd.DataFrame(AGENDA_PADRAO)
    if "Item" not in df_ag.columns:
        return pd.DataFrame(AGENDA_PADRAO)

    if "Última Troca (Data)" not in df_ag.columns:
        pos_u = list(df_ag.columns).index("Item") + 1
        df_ag.insert(pos_u, "Última Troca (Data)", None)
    if "Km da Última Troca" not in df_ag.columns:
        pos_k = list(df_ag.columns).index("Última Troca (Data)") + 1
        df_ag.insert(pos_k, "Km da Última Troca", np.nan)
    if "Trocar a cada (meses)" not in df_ag.columns:
        pos_t = list(df_ag.columns).index("Km da Última Troca") + 1
        df_ag.insert(pos_t, "Trocar a cada (meses)", np.nan)

    mapa_meses: Dict[str, Optional[int]] = {}
    for item_p in AGENDA_PADRAO:
        mapa_meses[_chave_canonica_item(item_p["Item"])] = item_p.get("Trocar a cada (meses)")
    if isinstance(df_manut_raw, pd.DataFrame) and "Item" in df_manut_raw.columns:
        for _, rm in df_manut_raw.iterrows():
            ch_m = _chave_canonica_item(rm.get("Item"))
            ms = _texto_tempo_to_meses(rm.get("Tempo"))
            if ch_m and ms:
                mapa_meses.setdefault(ch_m, ms)

    for idx_r in df_ag.index:
        it_ch = _chave_canonica_item(df_ag.at[idx_r, "Item"])
        obs_at = _texto_limpo_celula(df_ag.at[idx_r, "Data / Observação"]) if "Data / Observação" in df_ag.columns else ""
        if _parse_data_br(df_ag.at[idx_r, "Última Troca (Data)"]) is None and obs_at:
            dt_obs = _parse_data_br(obs_at)
            if dt_obs is not None:
                df_ag.at[idx_r, "Última Troca (Data)"] = dt_obs.isoformat()
        val_m = df_ag.at[idx_r, "Trocar a cada (meses)"]
        m_num: Optional[float] = None
        if val_m is not None and not (isinstance(val_m, float) and math.isnan(val_m)):
            try:
                m_num = float(val_m)
            except Exception:
                m_num = None
        if (m_num is None or m_num <= 0) and it_ch in mapa_meses and mapa_meses[it_ch]:
            df_ag.at[idx_r, "Trocar a cada (meses)"] = int(mapa_meses[it_ch])
        elif (m_num is None or m_num <= 0) and obs_at:
            ms_obs = _texto_tempo_to_meses(obs_at)
            if ms_obs:
                df_ag.at[idx_r, "Trocar a cada (meses)"] = int(ms_obs)
    return df_ag


def _render_reordenador_linhas(
    df_key: str,
    col_seq_key: str,
    prefix: str,
    sub_col: str = "",
) -> None:
    df_cur = st.session_state.get(df_key)
    if not isinstance(df_cur, pd.DataFrame) or len(df_cur) < 2:
        return
    with st.expander("↕️ Subir ou descer linhas (arraste ⠿ ou clique ▲ ▼)", expanded=False):
        st.caption("Arraste pela alça **⠿** para qualquer posição ou clique em **▲ / ▼** para subir ou descer 1 linha:")
        cmd_key = f"inp_reord_{prefix}"
        cmd_val = st.text_input("cg_reord_cmd", value="", key=cmd_key, label_visibility="collapsed")
        last_cmd_key = f"_last_reord_cmd_{prefix}"
        if cmd_val and ":" in cmd_val and cmd_val != st.session_state.get(last_cmd_key):
            st.session_state[last_cmd_key] = cmd_val
            partes = cmd_val.split(":")
            if len(partes) >= 2:
                try:
                    f_idx = int(partes[0])
                    t_idx = int(partes[1])
                    n_rows = len(df_cur)
                    if 0 <= f_idx < n_rows and 0 <= t_idx < n_rows and f_idx != t_idx:
                        ordem = list(range(n_rows))
                        mov = ordem.pop(f_idx)
                        ordem.insert(t_idx, mov)
                        st.session_state[df_key] = df_cur.iloc[ordem].reset_index(drop=True)
                        st.session_state[col_seq_key] = int(st.session_state.get(col_seq_key) or 0) + 1
                        st.rerun()
                except Exception:
                    pass

        linhas_html: List[str] = []
        for idx_l in range(len(df_cur)):
            row_l = df_cur.iloc[idx_l]
            nome_l = _texto_limpo_celula(row_l.get("Item")) or f"(Linha {idx_l + 1})"
            det_txt = ""
            if sub_col and sub_col in df_cur.columns:
                val_sub = row_l.get(sub_col)
                if sub_col == "Preço (R$)":
                    det_txt = fmt_brl(_parse_brl(val_sub), 2)
                else:
                    det_txt = _texto_limpo_celula(val_sub)
            det_span = f'<span class="r-sub">{html.escape(det_txt)}</span>' if det_txt else ""
            linhas_html.append(
                f'<div class="r-row" data-idx="{idx_l}" draggable="true">'
                f'<span class="r-handle" title="Arraste para mover">⠿</span>'
                f'<span class="r-num">#{idx_l + 1}</span>'
                f'<span class="r-name">{html.escape(nome_l)}</span>'
                f'{det_span}'
                f'<div class="r-btns">'
                f'<button type="button" class="r-btn" data-act="up" data-idx="{idx_l}" {"disabled" if idx_l == 0 else ""} title="Subir 1 linha">▲</button>'
                f'<button type="button" class="r-btn" data-act="down" data-idx="{idx_l}" {"disabled" if idx_l == len(df_cur) - 1 else ""} title="Descer 1 linha">▼</button>'
                f'</div>'
                f'</div>'
            )

        altura_box = min(360, max(120, len(df_cur) * 38 + 20))
        html_lista = f"""
        <style>
          * {{ box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
          body {{ margin: 0; padding: 2px; background: transparent; color: #E2E8F0; }}
          .r-wrap {{
            max-height: {altura_box - 6}px;
            overflow-y: auto;
            border: 1px solid rgba(56, 189, 248, 0.30);
            border-radius: 10px;
            background: #061126;
            padding: 4px;
          }}
          .r-wrap::-webkit-scrollbar {{ width: 8px; }}
          .r-wrap::-webkit-scrollbar-track {{ background: #0B1933; }}
          .r-wrap::-webkit-scrollbar-thumb {{ background: #64748B; border-radius: 999px; }}
          .r-row {{
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 6px 10px;
            margin: 3px 0;
            border-radius: 8px;
            background: rgba(13, 30, 61, 0.72);
            border: 1px solid rgba(56, 189, 248, 0.18);
            user-select: none;
            transition: background 0.12s ease, border-color 0.12s ease;
          }}
          .r-row:hover {{
            background: rgba(20, 46, 92, 0.88);
            border-color: rgba(56, 189, 248, 0.45);
          }}
          .r-row.dragging {{ opacity: 0.45; }}
          .r-row.drop-before {{ border-top: 2px solid #38BDF8; }}
          .r-row.drop-after {{ border-bottom: 2px solid #38BDF8; }}
          .r-handle {{ cursor: grab; color: #7DD3FC; font-size: 16px; line-height: 1; padding: 2px 4px; }}
          .r-handle:active {{ cursor: grabbing; }}
          .r-num {{ color: #7DD3FC; font-weight: 700; font-size: 12px; min-width: 28px; }}
          .r-name {{ flex: 1; font-size: 13px; font-weight: 600; color: #F1F5F9; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
          .r-sub {{ font-size: 12px; color: #93C5FD; margin-right: 6px; white-space: nowrap; }}
          .r-btns {{ display: flex; gap: 4px; }}
          .r-btn {{
            background: rgba(15, 35, 72, 0.92);
            color: #BAE6FD;
            border: 1px solid rgba(56, 189, 248, 0.35);
            border-radius: 6px;
            padding: 3px 8px;
            font-size: 11px;
            cursor: pointer;
          }}
          .r-btn:hover:not(:disabled) {{ background: #0EA5E9; color: #FFFFFF; border-color: #7DD3FC; }}
          .r-btn:disabled {{ opacity: 0.30; cursor: not-allowed; }}
        </style>
        <div class="r-wrap" id="rWrap">{"".join(linhas_html)}</div>
        <script>
        (function() {{
          var wrap = document.getElementById('rWrap');
          if (!wrap) return;
          var cmdClass = 'st-key-{cmd_key}';

          function enviar(fromIdx, toIdx) {{
            try {{
              var pWin = window.parent;
              var pDoc = pWin && pWin.document;
              if (!pDoc) return;
              var inp = pDoc.querySelector('div[class*="' + cmdClass + '"] input');
              if (!inp) return;
              var val = String(fromIdx) + ':' + String(toIdx) + ':' + String(Date.now());
              var desc = Object.getOwnPropertyDescriptor(pWin.HTMLInputElement.prototype, 'value');
              if (desc && desc.set) desc.set.call(inp, val); else inp.value = val;
              inp.dispatchEvent(new pWin.Event('input', {{ bubbles: true }}));
              inp.dispatchEvent(new pWin.KeyboardEvent('keydown', {{ key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true }}));
            }} catch (_) {{}}
          }}

          wrap.addEventListener('click', function(ev) {{
            var b = ev.target && ev.target.closest ? ev.target.closest('.r-btn') : null;
            if (!b || b.disabled) return;
            var idx = parseInt(b.getAttribute('data-idx'), 10);
            var act = b.getAttribute('data-act');
            if (isNaN(idx)) return;
            if (act === 'up' && idx > 0) enviar(idx, idx - 1);
            if (act === 'down') enviar(idx, idx + 1);
          }});

          var dragFrom = null;
          var dropTo = null;
          function limparDrop() {{
            wrap.querySelectorAll('.r-row').forEach(function(el) {{
              el.classList.remove('drop-before', 'drop-after');
            }});
          }}
          wrap.addEventListener('dragstart', function(ev) {{
            var r = ev.target && ev.target.closest ? ev.target.closest('.r-row') : null;
            if (!r) return;
            dragFrom = parseInt(r.getAttribute('data-idx'), 10);
            r.classList.add('dragging');
            if (ev.dataTransfer) {{
              ev.dataTransfer.effectAllowed = 'move';
              ev.dataTransfer.setData('text/plain', String(dragFrom));
            }}
          }});
          wrap.addEventListener('dragend', function() {{
            wrap.querySelectorAll('.r-row').forEach(function(el) {{ el.classList.remove('dragging'); }});
            limparDrop();
            dragFrom = null;
            dropTo = null;
          }});
          wrap.addEventListener('dragover', function(ev) {{
            if (dragFrom === null) return;
            ev.preventDefault();
            var r = ev.target && ev.target.closest ? ev.target.closest('.r-row') : null;
            if (!r) return;
            var idx = parseInt(r.getAttribute('data-idx'), 10);
            var rect = r.getBoundingClientRect();
            var depois = (ev.clientY - rect.top) > (rect.height / 2);
            limparDrop();
            r.classList.add(depois ? 'drop-after' : 'drop-before');
            var gap = depois ? idx + 1 : idx;
            dropTo = gap > dragFrom ? gap - 1 : gap;
          }});
          wrap.addEventListener('drop', function(ev) {{
            if (dragFrom === null) return;
            ev.preventDefault();
            var f = dragFrom, t = dropTo;
            limparDrop();
            dragFrom = null;
            dropTo = null;
            if (t !== null && !isNaN(f) && !isNaN(t) && f !== t) {{
              enviar(f, t);
            }}
          }});
        }})();
        </script>
        """
        components.html(html_lista, height=altura_box)


def _col_w(px: int, fallback: str) -> Any:
    try:
        parts = tuple(int(p) for p in re.findall(r"\d+", str(st.__version__))[:2])
        if parts >= (1, 45):
            return int(px)
    except Exception:
        pass
    return fallback


def _render_ordenador_colunas(
    df_key: str,
    col_seq_key: str,
    prefix: str,
    tipos: Optional[Dict[str, str]] = None,
) -> None:
    pass


def inicializar_estado() -> None:
    primeira_carga = "cfg" not in st.session_state
    conta_logada = bool(str(st.session_state.get("_auth_loaded_user_hash") or "").strip())
    if "cfg" not in st.session_state:
        st.session_state["cfg"] = dict(CONFIG_NOVA_CONTA if conta_logada else CONFIG_PADRAO)
    if "df_manut" not in st.session_state:
        st.session_state["df_manut"] = (
            pd.DataFrame(columns=COLUNAS_MANUT_PADRAO) if conta_logada else pd.DataFrame(MANUTENCAO_PADRAO)
        )
    if "df_agenda" not in st.session_state:
        st.session_state["df_agenda"] = (
            pd.DataFrame(columns=COLUNAS_AGENDA_PADRAO) if conta_logada else pd.DataFrame(AGENDA_PADRAO)
        )
    if "wseq" not in st.session_state:
        st.session_state["wseq"] = 1

    if primeira_carga:
        cfg_gh = _ler_config_github_persist()
        st.session_state["_persist_cloud_ativo"] = bool(cfg_gh["token"])
        raw_carregado: Optional[Dict[str, Any]] = None
        if cfg_gh["token"]:
            try:
                raw_carregado = _carregar_dados_github(cfg_gh)
                if raw_carregado:
                    st.session_state["_persist_origem_carga"] = "GitHub"
                else:
                    owner_em = _ler_secret_texto("AUTH_OWNER_EMAIL").lower()
                    usr_em = str(st.session_state.get("_auth_loaded_user_email") or "").strip().lower()
                    if owner_em and usr_em == owner_em:
                        cfg_legado = dict(cfg_gh)
                        cfg_legado["path"] = _ler_secret_texto("GITHUB_DATA_PATH") or GITHUB_ARQ_DADOS_PADRAO
                        raw_leg = _carregar_dados_github(cfg_legado)
                        if isinstance(raw_leg, dict):
                            raw_carregado = raw_leg
                            st.session_state["_persist_gh_sha"] = ""
                            st.session_state["_persist_origem_carga"] = "GitHub (legado)"
            except Exception as exc_gh:
                st.session_state["_persist_erro_cloud"] = str(exc_gh)
        if raw_carregado is None:
            try:
                caminho_loc = _caminho_dados_usuario()
                if os.path.isfile(caminho_loc):
                    with open(caminho_loc, "r", encoding="utf-8") as fp:
                        raw_tmp = json.load(fp)
                    if isinstance(raw_tmp, dict):
                        raw_carregado = raw_tmp
                        st.session_state["_persist_origem_carga"] = "local"
            except Exception:
                pass
        if isinstance(raw_carregado, dict):
            _aplicar_pacote_estado(raw_carregado)
            st.session_state["_persist_ultimo_salvo"] = str(raw_carregado.get("salvo_em") or "")
            if st.session_state.get("_persist_origem_carga") == "GitHub":
                st.session_state["_persist_ultimo_cloud"] = str(raw_carregado.get("salvo_em") or "")

        migrou_algo = False
        if conta_logada:
            # Contas com login não devem herdar automaticamente a planilha de exemplo do Focus 2013
            st.session_state["cfg"]["_manut_v2_migrado"] = True
            st.session_state["cfg"]["_manut_v3_reset_completo"] = True
            st.session_state["cfg"]["_agenda_v2_migrado"] = True
            st.session_state["cfg"]["_agenda_v3_migrado"] = True
            st.session_state["cfg"]["_agenda_v4_migrado"] = True
        else:
            if not bool(st.session_state["cfg"].get("_manut_v3_reset_completo")):
                st.session_state["df_manut"] = pd.DataFrame(MANUTENCAO_PADRAO)
                st.session_state["cfg"]["_manut_v2_migrado"] = True
                st.session_state["cfg"]["_manut_v3_reset_completo"] = True
                migrou_algo = True
            elif not bool(st.session_state["cfg"].get("_manut_v2_migrado")):
                df_mig, _ = _completar_manutencao_padrao(st.session_state["df_manut"])
                st.session_state["df_manut"] = df_mig
                st.session_state["cfg"]["_manut_v2_migrado"] = True
                migrou_algo = True

            if not bool(st.session_state["cfg"].get("_agenda_v2_migrado")):
                df_ag_mig, _ = _sincronizar_agenda_com_manutencao(
                    st.session_state["df_agenda"],
                    st.session_state["df_manut"],
                )
                st.session_state["df_agenda"] = df_ag_mig
                st.session_state["cfg"]["_agenda_v2_migrado"] = True
                migrou_algo = True

            if not bool(st.session_state["cfg"].get("_agenda_v3_migrado")) or not bool(st.session_state["cfg"].get("_agenda_v4_migrado")):
                st.session_state["df_agenda"] = _completar_colunas_tempo_agenda(
                    st.session_state["df_agenda"],
                    st.session_state["df_manut"],
                )
                st.session_state["cfg"]["_agenda_v3_migrado"] = True
                st.session_state["cfg"]["_agenda_v4_migrado"] = True
                migrou_algo = True

        pac_ini = _montar_pacote_dados(st.session_state["cfg"])
        sig_ini = _assinatura_pacote(pac_ini)
        if migrou_algo:
            st.session_state["_persist_sig_local"] = ""
            st.session_state["_persist_sig_cloud"] = ""
        else:
            st.session_state["_persist_sig_local"] = sig_ini
            if st.session_state.get("_persist_origem_carga") == "GitHub":
                st.session_state["_persist_sig_cloud"] = sig_ini


def _parse_brl(val: Any) -> float:
    if val is None:
        return 0.0
    if isinstance(val, (int, float, np.integer, np.floating)):
        v = float(val)
        return 0.0 if (math.isnan(v) or math.isinf(v)) else max(0.0, v)
    s = str(val).strip()
    if not s:
        return 0.0
    s = re.sub(r"[rR]\$|\s+", "", s)
    if not s:
        return 0.0
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(".", "").replace(",", ".")
    elif s.count(".") > 1:
        s = s.replace(".", "")
    try:
        v = float(s)
        return 0.0 if (math.isnan(v) or math.isinf(v)) else max(0.0, v)
    except Exception:
        return 0.0


def calcular_manutencao(df_raw: pd.DataFrame) -> pd.DataFrame:
    df = df_raw.copy()
    if df.empty:
        df["Custo / km (R$)"] = pd.Series(dtype=float)
        df["% do Total"] = pd.Series(dtype=float)
        return df

    preco = df["Preço (R$)"].apply(_parse_brl).astype(float)
    df["Preço (R$)"] = preco
    km = pd.to_numeric(df["Intervalo (km)"], errors="coerce").fillna(0.0)
    custo_km = np.where(km > 0, preco / km, 0.0)
    total = float(np.sum(custo_km))
    df["Custo / km (R$)"] = custo_km
    df["% do Total"] = np.where(total > 0, (custo_km / total) * 100.0, 0.0)
    return df


# ==============================================================================
# 3B. PONTE TAMPERMONKEY / GOOGLE AI STUDIO — ATUALIZAÇÃO DA MANUTENÇÃO POR IA
# ==============================================================================
_MODELOS_AI_STUDIO_FALLBACK: List[Dict[str, Any]] = [
    {"id": "gemini-helium", "nome": "Gemini Helium", "free": True, "score": 4125},
    {"id": "gemini-4-hydrogen", "nome": "Gemini 4 Hydrogen", "free": True, "score": 4100},
    {"id": "gemini-3.8-flash", "nome": "Gemini 3.8 Flash", "free": True, "score": 3880},
    {"id": "gemini-3.6-flash", "nome": "Gemini 3.6 Flash", "free": True, "score": 3680},
    {"id": "gemini-3.5-flash-lite", "nome": "Gemini 3.5 Flash-Lite", "free": True, "score": 3520},
    {"id": "gemini-3.1-flash-lite", "nome": "Gemini 3.1 Flash-Lite", "free": True, "score": 3120},
    {"id": "gemini-4-carbon", "nome": "Gemini 4 Carbon", "free": False, "score": 4900},
    {"id": "gemini-4-neon", "nome": "Gemini 4 Neon", "free": False, "score": 4700},
]

_EXCLUIR_MODELO_AI_TOKENS = (
    "image", "banana", "tts", "transcribe", "live", "audio", "video",
    "omni", "veo", "lyria", "music", "embed", "robotics", "decision",
    "computer-use", "cyber", "translate", "gemma", "custom", "tuning",
    "aqa", "bison", "gecko", "deep-research", "antigravity",
)


def _limpar_texto_celula_md(txt: str) -> str:
    txt = re.sub(r"<[^>]+>", " ", txt or "")
    txt = html.unescape(txt)
    return re.sub(r"\s+", " ", txt).strip()


def _pontuar_modelo_ai_studio(model_id: str, nome: str, preco_input: float) -> int:
    mid = (model_id or "").lower()
    nm = (nome or "").lower()
    score = 0
    m_ver = re.search(r"gemini-(\d+)(?:\.(\d+))?", mid)
    if m_ver:
        maj = int(m_ver.group(1))
        min_v = int(m_ver.group(2)) if m_ver.group(2) else 0
        score += maj * 1000 + min_v * 100
    elif any(el in mid for el in ("helium", "hydrogen", "neon", "carbon", "argon")):
        score += 4000
    if "carbon" in mid:
        score += 320
    elif "neon" in mid:
        score += 240
    elif "helium" in mid:
        score += 125
    elif "hydrogen" in mid:
        score += 100
    if "pro" in mid and "flash" not in mid:
        score += 180
    elif "flash-lite" in mid or "flash lite" in nm:
        score -= 40
    elif "flash" in mid:
        score += 60
    if preco_input > 0:
        score += min(500, int(round(preco_input * 40)))
    if "preview" in mid or "exp" in mid:
        score -= 25
    return score


def _parsear_modelos_pricing_md(md_text: str) -> List[Dict[str, Any]]:
    if not md_text:
        return []
    secoes = re.split(r"(?m)^##\s+", md_text)
    encontrados: Dict[str, Dict[str, Any]] = {}
    for sec in secoes[1:]:
        linhas = sec.splitlines()
        if not linhas:
            continue
        titulo_raw = linhas[0].strip()
        titulo = re.sub(r"\s*\{#[^}]+\}\s*$", "", titulo_raw)
        titulo = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", titulo).strip()
        titulo_low = titulo.lower()
        if not titulo or not titulo_low.startswith("gemini"):
            continue
        if any(tok in titulo_low for tok in (
            "deprecated", "shut down", "shutdown", "legacy", "tts", "live",
            "translate", "transcribe", "image", "video", "music", "audio",
            "decision", "nano banana", "veo", "lyria", "omni", "embedding",
            "robotics", "cyber", "computer use", "gemma",
        )):
            continue
        corpo = "\n".join(linhas[1:140])
        cabecalho = corpo[:700]
        if re.search(
            r"\b(deprecated|shut\s*down|no longer available to select|automatically routed to)\b",
            cabecalho,
            re.I,
        ):
            continue
        m_id = re.search(r"prompts/new_chat\?model=([a-z0-9][a-z0-9._-]{2,64})", cabecalho)
        if not m_id:
            m_id = re.search(r"`(gemini-[a-z0-9][a-z0-9._-]{1,64})`", cabecalho)
        if not m_id:
            continue
        model_id = m_id.group(1).strip().lower()
        if any(tok in model_id for tok in _EXCLUIR_MODELO_AI_TOKENS):
            continue
        if re.match(r"^gemini-(1\.|2\.0)", model_id) or model_id in encontrados:
            continue
        corpo_low = corpo.lower()
        is_free: Optional[bool] = None
        if re.search(r"not available on the free tier|paid tier only|requires?\s+(?:a\s+)?paid", corpo_low):
            is_free = False
        preco_input = 0.0
        for tr_m in re.finditer(r"<tr[^>]*>(.*?)</tr>", corpo, re.S | re.I):
            cels = [
                _limpar_texto_celula_md(c)
                for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr_m.group(1), re.S | re.I)
            ]
            if len(cels) >= 2 and "input price" in cels[0].lower():
                free_cel = cels[1].lower()
                if is_free is None:
                    if "free of charge" in free_cel:
                        is_free = True
                    elif "not available" in free_cel or free_cel in ("-", "—", "n/a"):
                        is_free = False
                if len(cels) >= 3:
                    precos = [float(p) for p in re.findall(r"\$(\d+(?:\.\d+)?)", cels[2])]
                    if precos:
                        preco_input = max(precos)
                break
        if is_free is None or preco_input == 0.0:
            for ln in linhas[1:140]:
                if "|" in ln and "input price" in ln.lower():
                    cels = [_limpar_texto_celula_md(c) for c in ln.strip().strip("|").split("|")]
                    if len(cels) >= 2:
                        free_cel = cels[1].lower()
                        if is_free is None:
                            if "free of charge" in free_cel:
                                is_free = True
                            elif "not available" in free_cel or free_cel in ("-", "—", "n/a"):
                                is_free = False
                        if preco_input == 0.0 and len(cels) >= 3:
                            precos = [float(p) for p in re.findall(r"\$(\d+(?:\.\d+)?)", cels[2])]
                            if precos:
                                preco_input = max(precos)
                        break
        encontrados[model_id] = {
            "id": model_id,
            "nome": titulo,
            "free": bool(is_free),
            "preco_input": preco_input,
            "score": _pontuar_modelo_ai_studio(model_id, titulo, preco_input),
        }
    gratis = sorted([m for m in encontrados.values() if m["free"]], key=lambda m: (m["score"], m["id"]), reverse=True)
    pagos = sorted([m for m in encontrados.values() if not m["free"]], key=lambda m: (m["score"], m["id"]), reverse=True)
    return gratis + pagos


@st.cache_data(ttl=21600, show_spinner=False)
def obter_catalogo_modelos_ai_studio() -> Dict[str, Any]:
    url_pricing = "https://aistudio.google.com/docs/pricing.md"
    try:
        req = urllib.request.Request(url_pricing, headers={"User-Agent": "calculadora-km-carro/1.0"})
        with urllib.request.urlopen(req, timeout=4.5) as resp:
            if getattr(resp, "status", 200) == 200:
                md_text = resp.read().decode("utf-8", errors="replace")
                modelos = _parsear_modelos_pricing_md(md_text)
                if sum(1 for m in modelos if m.get("free")) >= 2:
                    return {
                        "modelos": modelos,
                        "fonte": "online",
                        "atualizado_em": datetime.now().strftime("%d/%m %H:%M"),
                    }
    except Exception:
        pass
    return {"modelos": list(_MODELOS_AI_STUDIO_FALLBACK), "fonte": "fallback", "atualizado_em": ""}


def _remover_comentarios_fora_strings_ia(texto: str) -> str:
    out: List[str] = []
    i, n = 0, len(texto)
    em_str = escapado = False
    while i < n:
        ch = texto[i]
        if em_str:
            out.append(ch)
            if escapado:
                escapado = False
            elif ch == "\\":
                escapado = True
            elif ch == '"':
                em_str = False
            i += 1
        elif ch == '"':
            em_str = True
            out.append(ch)
            i += 1
        elif ch == "/" and i + 1 < n and texto[i + 1] == "/":
            i += 2
            while i < n and texto[i] != "\n":
                i += 1
        elif ch == "/" and i + 1 < n and texto[i + 1] == "*":
            i += 2
            while i + 1 < n and not (texto[i] == "*" and texto[i + 1] == "/"):
                i += 1
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _fechar_json_truncado_ia(texto: str) -> str:
    pilha: List[str] = []
    em_str = escapado = False
    for ch in texto:
        if em_str:
            if escapado:
                escapado = False
            elif ch == "\\":
                escapado = True
            elif ch == '"':
                em_str = False
        else:
            if ch == '"':
                em_str = True
            elif ch == "{":
                pilha.append("}")
            elif ch == "[":
                pilha.append("]")
            elif ch in ("}", "]") and pilha and pilha[-1] == ch:
                pilha.pop()
    res = texto.rstrip()
    if em_str:
        res += '"'
    res = re.sub(r",\s*$", "", res)
    if pilha:
        res += "".join(reversed(pilha))
    return res


def _reparar_e_parsear_json_ia(texto_bruto: str) -> Tuple[Optional[Any], Optional[str]]:
    if not isinstance(texto_bruto, str) or not texto_bruto.strip():
        return None, "Cole um JSON válido antes de carregar."
    txt = texto_bruto.lstrip("\ufeff").strip()
    m_fence = re.search(r"```(?:json)?\s*([\s\S]*?)(?:```|$)", txt, re.IGNORECASE)
    if m_fence and ("{" in m_fence.group(1) or "[" in m_fence.group(1)):
        txt = m_fence.group(1).strip()
    idx_obj, idx_arr = txt.find("{"), txt.find("[")
    if idx_obj == -1 and idx_arr == -1:
        return None, "Nenhum bloco JSON ({...} ou [...]) encontrado."
    if idx_obj != -1 and (idx_arr == -1 or idx_obj < idx_arr):
        txt = txt[idx_obj:]
        ultimo = txt.rfind("}")
    else:
        txt = txt[idx_arr:]
        ultimo = txt.rfind("]")
    cand = txt[: ultimo + 1] if ultimo > 0 else txt
    for tentativa in (cand, txt):
        limpo = _remover_comentarios_fora_strings_ia(tentativa)
        limpo = re.sub(r"\b(?:NaN|-?Infinity|undefined)\b", "null", limpo)
        limpo = re.sub(r",(\s*[}\]])", r"\1", limpo)
        try:
            return json.loads(limpo, strict=False), None
        except json.JSONDecodeError:
            rep = re.sub(r",(\s*[}\]])", r"\1", _fechar_json_truncado_ia(limpo))
            try:
                return json.loads(rep, strict=False), None
            except json.JSONDecodeError:
                pass
    return None, "Não foi possível ler/reparar o JSON retornado pela IA."


def _montar_prompt_manutencao_ia(
    veiculo_nome: str,
    df_manut_atual: pd.DataFrame,
    modo_aplicacao: str = "atualizar",
    obs_extra: str = "",
    pedido_especifico: str = "",
) -> str:
    hoje_str = datetime.now().strftime("%d/%m/%Y")
    veic_limpo = str(veiculo_nome or "").strip() or "Carro de passeio flex no Brasil"
    itens_atuais_lista: List[str] = []
    if not df_manut_atual.empty and "Item" in df_manut_atual.columns:
        for _, row in df_manut_atual.iterrows():
            nm = _texto_limpo_celula(row.get("Item"))
            if nm:
                itens_atuais_lista.append(nm)
    bloco_itens = (
        "\n".join(f"- {nm}" for nm in itens_atuais_lista)
        if itens_atuais_lista
        else "- (Tabela vazia: crie uma lista completa de manutenção preventiva)"
    )
    obs_padrao_online = (
        "Preços de peças compradas na internet no Brasil, principalmente Shopee e Mercado Livre "
        "(peça de boa qualidade/OEM online, sem incluir mão de obra, salvo se o item for serviço puro como alinhamento/higienização)."
    )
    obs_efetiva = obs_extra.strip() or obs_padrao_online
    bloco_obs = f"\nPREFERÊNCIAS / CONTEXTO DE PREÇOS: {obs_efetiva}\n"
    pedido_esp_limpo = str(pedido_especifico or "").strip()
    if pedido_esp_limpo:
        return (
            f"Ative a pesquisa na web (Google Search) e atenda EXCLUSIVAMENTE ao pedido específico abaixo no Brasil "
            f"(data de referência: {hoje_str}) para o seguinte veículo:\n"
            f"VEÍCULO: {veic_limpo}\n"
            f"{bloco_obs}\n"
            f"PEDIDO ESPECÍFICO DO USUÁRIO:\n{pedido_esp_limpo}\n\n"
            "INSTRUÇÕES OBRIGATÓRIAS:\n"
            "1. Retorne em `\"dados\"` APENAS os itens diretamente ligados ao pedido específico acima (NÃO devolva a tabela inteira).\n"
            f"2. Pesquise dados REAIS e precisos especificamente para o veículo **{veic_limpo}** no Brasil "
            "(código/aplicação correta, motorização, ano, combustível/câmbio).\n"
            "3. Se o pedido se referir a um item que já existe na lista de referência abaixo, mantenha EXATAMENTE o mesmo nome em `\"Item\"` "
            "para atualizar a linha existente; se for um item novo, dê um nome claro e objetivo (ex.: \"Sensor de nível de combustível (bóia)\").\n"
            "4. Pesquise preço médio real em reais (seguindo as preferências de preços acima; padrão: Shopee e Mercado Livre, peça de boa qualidade/OEM online).\n"
            "5. `\"Preço (R$)\"` deve ser número puro em reais (ex.: 145.00, sem \"R$\").\n"
            "6. `\"Intervalo (km)\"` deve ser número inteiro realista em km para prevenção/vida útil esperada da peça nesse carro (ex.: 80000).\n"
            "7. `\"Tempo\"` deve ser texto curto (ex.: \"4 anos\", \"5 anos\", \"6 anos\").\n"
            "8. `\"Observação\"` deve ser técnica, completa e específica para este carro "
            "(marcas recomendadas/OEM, código de referência se houver, sintomas de defeito, se é falha comum/crônica do modelo e dica de troca).\n"
            "9. Retorne EXCLUSIVAMENTE um bloco JSON válido dentro de ```json ... ``` (sem texto fora do JSON, sem comentários // e sem NaN).\n\n"
            "LISTA ATUAL DA TABELA (APENAS REFERÊNCIA PARA EVITAR DUPLICIDADE):\n"
            f"{bloco_itens}\n\n"
            "SCHEMA JSON OBRIGATÓRIO:\n"
            "{\n"
            f'  "titulo": "Pedido específico — {veic_limpo}",\n'
            '  "veiculo": "Nome/versão pesquisada",\n'
            '  "data_referencia": "Mês/Ano da pesquisa",\n'
            '  "resumo": "Resumo curto do item/ajuste pesquisado especificamente para este veículo",\n'
            '  "fontes": ["Mercado Livre / Shopee / AutoPeças / Catálogo OEM"],\n'
            '  "dados": [\n'
            '    {"Item": "Nome do item", "Preço (R$)": 145.00, "Intervalo (km)": 80000, "Tempo": "5 anos", "Observação": "Aplicação exata, marcas/OEM, sintomas e dica para este carro"}\n'
            "  ],\n"
            '  "paginacao": {"etapa_atual": 1, "total_etapas_estimado": 1, "tem_mais": false, "proximo_recorte": ""}\n'
            "}"
        )
    if modo_aplicacao == "substituir":
        regra_modo = (
            "MODO MONTAR LISTA COMPLETA DO ZERO PARA ESTE MODELO: Pesquise e retorne TODOS os itens de manutenção preventiva "
            f"e componentes que DEVEM SER MONITORADOS para possível troca no veículo **{veic_limpo}** "
            "(cobrindo tanto os essenciais aplicáveis quanto itens específicos do motor/câmbio/suspensão/arrefecimento e "
            "problemas crônicos conhecidos desse modelo/ano no Brasil — não inclua peças que o carro não possui)."
        )
    elif modo_aplicacao == "adicionar":
        regra_modo = (
            "MODO DESCOBRIR E ADICIONAR ITENS FALTANTES: Pesquise e retorne EXCLUSIVAMENTE os itens de manutenção preventiva, "
            f"peças de desgaste e problemas crônicos conhecidos que devem ser monitorados para possível troca no **{veic_limpo}** "
            "e que ainda NÃO estão na lista abaixo."
        )
    else:
        regra_modo = (
            f"MODO ATUALIZAR TODOS + DESCOBRIR ITENS ESPECÍFICOS DO MODELO: "
            f"(A) Retorne TODOS os {len(itens_atuais_lista)} itens da lista abaixo atualizados com preços reais no Brasil, "
            f"intervalos em km, prazos de tempo e observações técnicas específicas para o **{veic_limpo}** "
            "(mantendo exatamente o nome de cada item em \"Item\" para casar automaticamente com a tabela); "
            f"(B) E TAMBÉM pesquise e ADICIONE no final da lista TODOS os demais itens importantes que devem ser monitorados "
            f"para possível troca nesse **{veic_limpo}** (peças específicas do motor/câmbio/arrefecimento/suspensão/elétrica e "
            "problemas crônicos conhecidos desse modelo/ano no Brasil)."
        )
    return (
        f"Ative a pesquisa na web (Google Search) e levante a lista COMPLETA de manutenção preventiva e itens a monitorar "
        f"para possível troca no Brasil (data de referência: {hoje_str}) para o seguinte veículo:\n"
        f"VEÍCULO: {veic_limpo}\n"
        f"{bloco_obs}\n"
        f"{regra_modo}\n\n"
        "SISTEMAS QUE DEVEM SER VERIFICADOS PARA NÃO ESQUECER NENHUM ITEM DE MONITORAMENTO:\n"
        "- Motor, lubrificação, filtros, velas/bobinas/cabos, injeção (bicos, TBI, sensores, sonda lambda, catalisador, PCV)\n"
        "- Arrefecimento específico do modelo (fluido, bomba d'água, válvula/carcaça termostática, reservatório/tampa, mangueiras, radiador, ventoinha)\n"
        "- Distribuição (correia dentada + tensor OU corrente de comando + tensor/guias/variador) e correia de acessórios\n"
        "- Transmissão / câmbio (manual, automático, CVT, automatizado: óleo/filtro/trocador de calor, embreagem/atuador, coxins, homocinéticas)\n"
        "- Freios (pastilhas, discos, lonas/tambores ou discos traseiros, fluido, flexíveis, pinças, freio de mão)\n"
        "- Suspensão, direção e pneus (amortecedores, kits/coxins, molas, buchas, pivôs, bieletas, terminais/axiais, caixa de direção elétrica/hidráulica, rolamentos, alinhamento/pneus)\n"
        "- Elétrica, ar-condicionado e segurança (bateria com Ah correto, alternador, motor de partida, lâmpadas, palhetas, gás/evaporador/compressor do A/C, fechaduras/borrachas/escapamento)\n"
        f"- **Pontos críticos e defeitos crônicos conhecidos do {veic_limpo}** (peças com troca recorrente relatadas por donos/mecânicos ao longo da vida útil do carro)\n\n"
        "REGRAS DE PRECISÃO:\n"
        "1. Pesquise preços médios reais de **peças na internet no Brasil, principalmente Shopee e Mercado Livre** (peça de boa qualidade/OEM comprada online, salvo se o usuário pedir oficina/mão de obra nas preferências acima).\n"
        "2. Respeite as características técnicas REAIS deste modelo/motor/ano/câmbio:\n"
        "   - Óleo (viscosidade, norma e litros), velas (convencional/irídio), correia dentada vs. corrente de comando, direção hidráulica vs. elétrica, freio traseiro tambor vs. disco, câmbio manual vs. automático/CVT/DSG, medida típica de pneu e bateria (Ah).\n"
        "   - Se algum item da lista atual não se aplicar ao carro (ex.: correia dentada em motor com corrente, ou óleo de direção hidráulica em direção elétrica), coloque `\"Preço (R$)\": 0` e explique claramente em `\"Observação\"` (ou remova se estiver no modo substituir).\n"
        "3. `\"Preço (R$)\"` deve ser número puro em reais (ex.: 320.00, sem \"R$\").\n"
        "4. `\"Intervalo (km)\"` deve ser número inteiro em km (ex.: 10000, 40000).\n"
        "5. `\"Tempo\"` deve ser texto curto (ex.: \"15 dias\", \"6 meses\", \"1 ano\", \"2 a 3 anos\", \"5 anos\").\n"
        "6. `\"Observação\"` deve ser objetiva e útil para este carro específico (especificação técnica, sinais/sintomas de troca, se é problema crônico do modelo ou dica de economia).\n"
        "7. Retorne EXCLUSIVAMENTE um bloco JSON válido dentro de ```json ... ``` (sem texto fora do JSON, sem comentários // e sem NaN).\n"
        "8. Compacte cada objeto em 1 linha dentro de `\"dados\"` para não truncar a resposta. Se a lista ficar extensa (acima de ~35 itens), divida em lotes de ~30 itens usando `\"paginacao\"` com `\"tem_mais\": true` e `\"proximo_recorte\"` indicando os próximos sistemas/itens.\n\n"
        "LISTA ATUAL DE ITENS DA TABELA:\n"
        f"{bloco_itens}\n\n"
        "SCHEMA JSON OBRIGATÓRIO:\n"
        "{\n"
        f'  "titulo": "Manutenção e Monitoramento — {veic_limpo}",\n'
        '  "veiculo": "Nome/versão pesquisada",\n'
        '  "data_referencia": "Mês/Ano da pesquisa",\n'
        '  "resumo": "Resumo curto das características técnicas e principais pontos crônicos a monitorar neste veículo",\n'
        '  "fontes": ["Manual do proprietário / Mercado Livre / AutoPeças / Oficinas e fóruns especializados"],\n'
        '  "dados": [\n'
        '    {"Item": "Nome exato do item", "Preço (R$)": 320.00, "Intervalo (km)": 10000, "Tempo": "1 ano", "Observação": "Especificação, sintomas de troca e dica para este carro"}\n'
        "  ],\n"
        '  "paginacao": {"etapa_atual": 1, "total_etapas_estimado": 1, "tem_mais": false, "proximo_recorte": ""}\n'
        "}"
    )


def _aplicar_json_manutencao_ia(
    obj_parsed: Any,
    df_atual: pd.DataFrame,
    veiculo_nome: str,
    modo_aplicacao: str = "atualizar",
) -> Tuple[pd.DataFrame, int, int, str]:
    itens_raw: List[Any] = []
    meta_resumo = ""
    meta_data_ref = ""
    if isinstance(obj_parsed, list):
        itens_raw = obj_parsed
    elif isinstance(obj_parsed, dict):
        meta_resumo = _texto_limpo_celula(obj_parsed.get("resumo") or obj_parsed.get("resumo_contexto") or "")
        meta_data_ref = _texto_limpo_celula(obj_parsed.get("data_referencia") or "")
        for chave_lista in ("dados", "itens", "items", "data", "manutencao"):
            if isinstance(obj_parsed.get(chave_lista), list):
                itens_raw = obj_parsed[chave_lista]
                break
    if not itens_raw:
        raise ValueError("O JSON não contém a lista de itens em 'dados' ou 'itens'.")

    def _pegar(d: Dict[str, Any], aliases: Tuple[str, ...]) -> Any:
        mapa_low = {_norm_busca(k): v for k, v in d.items()}
        for al in aliases:
            val = mapa_low.get(_norm_busca(al))
            if val is not None:
                return val
        return None

    novos_registros: List[Dict[str, Any]] = []
    for r in itens_raw:
        if not isinstance(r, dict):
            continue
        item_nm = _texto_limpo_celula(_pegar(r, ("Item", "Item de manutenção", "item", "nome", "servico", "serviço", "descricao")))
        if not item_nm:
            continue
        preco_val = _parse_brl(_pegar(r, ("Preço (R$)", "preco", "preço", "valor", "custo", "price", "preco_brl")))
        km_raw = _pegar(r, ("Intervalo (km)", "Km que será rodado", "intervalo_km", "km", "intervalo", "quilometragem"))
        if km_raw is None or str(km_raw).strip() == "":
            km_val = 0.0
        elif isinstance(km_raw, (int, float, np.integer, np.floating)):
            km_val = 0.0 if (math.isnan(float(km_raw)) or math.isinf(float(km_raw))) else max(0.0, float(km_raw))
        else:
            km_s = re.sub(r"[^\d.,]", "", str(km_raw))
            km_val = _parse_brl(km_s)
        tempo_val = _texto_limpo_celula(_pegar(r, ("Tempo", "tempo", "prazo", "validade", "periodicidade")))
        obs_val = _texto_limpo_celula(_pegar(r, ("Observação", "observacao", "obs", "detalhes", "nota", "notas")))
        novos_registros.append({
            "Item": item_nm,
            "Preço (R$)": round(float(preco_val), 2),
            "Intervalo (km)": round(float(km_val), 0),
            "Tempo": tempo_val,
            "Observação": obs_val,
        })
    if not novos_registros:
        raise ValueError("Nenhum item válido encontrado no JSON.")

    cols_extras = [c for c in df_atual.columns if c not in ("Item", "Preço (R$)", "Intervalo (km)", "Tempo", "Observação")]
    qtd_upd = 0
    qtd_add = 0

    if modo_aplicacao == "substituir" or df_atual.empty:
        df_res = pd.DataFrame(novos_registros)
        for ce in cols_extras:
            df_res[ce] = np.nan if pd.api.types.is_numeric_dtype(df_atual[ce]) else ""
        qtd_add = len(df_res)
    else:
        df_res = df_atual.copy()
        for col_ob in ("Item", "Preço (R$)", "Intervalo (km)", "Tempo", "Observação"):
            if col_ob not in df_res.columns:
                df_res[col_ob] = 0.0 if col_ob in ("Preço (R$)", "Intervalo (km)") else ""
        idx_canon: Dict[str, Any] = {}
        idx_norm: Dict[str, Any] = {}
        for idx_r, row_r in df_res.iterrows():
            nm_r = _texto_limpo_celula(row_r.get("Item"))
            if nm_r:
                idx_canon[_chave_canonica_item(nm_r)] = idx_r
                idx_norm[_norm_busca(nm_r)] = idx_r
        linhas_add: List[Dict[str, Any]] = []
        for reg in novos_registros:
            k_n = _norm_busca(reg["Item"])
            k_c = _chave_canonica_item(reg["Item"])
            alvo_idx = idx_norm.get(k_n)
            if alvo_idx is None:
                alvo_idx = idx_canon.get(k_c)
            if alvo_idx is not None:
                if modo_aplicacao == "atualizar":
                    df_res.at[alvo_idx, "Preço (R$)"] = reg["Preço (R$)"]
                    if reg["Intervalo (km)"] > 0:
                        df_res.at[alvo_idx, "Intervalo (km)"] = reg["Intervalo (km)"]
                    if reg["Tempo"]:
                        df_res.at[alvo_idx, "Tempo"] = reg["Tempo"]
                    if reg["Observação"]:
                        df_res.at[alvo_idx, "Observação"] = reg["Observação"]
                    qtd_upd += 1
            else:
                nova_l = dict(reg)
                for ce in cols_extras:
                    nova_l[ce] = np.nan if pd.api.types.is_numeric_dtype(df_res[ce]) else ""
                linhas_add.append(nova_l)
                idx_norm[k_n] = -1
                idx_canon[k_c] = -1
                qtd_add += 1
        if linhas_add:
            df_res = pd.concat([df_res, pd.DataFrame(linhas_add)], ignore_index=True)

    df_res["Preço (R$)"] = df_res["Preço (R$)"].apply(_parse_brl).astype(float)
    df_res["Intervalo (km)"] = pd.to_numeric(df_res["Intervalo (km)"], errors="coerce").fillna(0.0).astype(float)
    for col_t in ("Item", "Tempo", "Observação"):
        df_res[col_t] = df_res[col_t].apply(_texto_limpo_celula)

    info_resumo = f"IA ({meta_data_ref or datetime.now().strftime('%m/%Y')})"
    if meta_resumo:
        info_resumo = f"{info_resumo} — {meta_resumo}"
    return df_res, qtd_upd, qtd_add, info_resumo


def _renderizar_ponte_tampermonkey_manut(
    prompt_texto: str,
    veiculo_nome: str,
    qtd_itens: int,
    obs_usuario: str = "",
    pedido_especifico: str = "",
) -> None:
    seq = int(st.session_state.get("_manut_ia_bridge_seq") or 1)
    catalogo_ai = obter_catalogo_modelos_ai_studio()
    modelos_cat = catalogo_ai.get("modelos") or _MODELOS_AI_STUDIO_FALLBACK
    modelos_gratis = [m for m in modelos_cat if m.get("free")]
    modelos_pagos = [m for m in modelos_cat if not m.get("free")]
    ids_gratis = [m["id"] for m in modelos_gratis]
    mapa_nomes = {m["id"]: m["nome"] for m in modelos_cat}

    pulados = [mid for mid in (st.session_state.get("_manut_ai_pulados") or []) if mid in ids_gratis]
    fila_disp = [mid for mid in ids_gratis if mid not in pulados]
    if not fila_disp and ids_gratis:
        pulados = []
        fila_disp = list(ids_gratis)
        st.session_state["_manut_ai_pulados"] = []

    topo_gratis = fila_disp[0] if fila_disp else ""
    topo_nome = mapa_nomes.get(topo_gratis, topo_gratis)

    opcoes_mod: List[Tuple[str, str]] = [
        ("auto_free", f"⚡ Auto — Melhor IA grátis ({topo_nome})" if topo_nome else "⚡ Auto — Melhor IA grátis")
    ]
    for idx_g, m in enumerate(modelos_gratis):
        opcoes_mod.append((m["id"], f"{m['nome']}{' · #1 grátis' if idx_g == 0 else ' · Grátis'}"))
    for m in modelos_pagos:
        opcoes_mod.append((m["id"], f"{m['nome']} · Pago / Plano"))
    opcoes_mod.append(("", "Padrão do AI Studio (sem fixar modelo)"))

    cods_mod = [m[0] for m in opcoes_mod]
    nomes_mod = {m[0]: m[1] for m in opcoes_mod}
    mod_atual = st.session_state.get("_manut_ai_modelo", "auto_free")
    if mod_atual not in cods_mod:
        mod_atual = "auto_free"

    c_sel, c_skip, c_ref = st.columns([5.0, 1.0, 0.6], vertical_alignment="bottom")
    modelo_sel = c_sel.selectbox(
        "Modelo no Google AI Studio",
        options=cods_mod,
        index=cods_mod.index(mod_atual),
        format_func=lambda c: nomes_mod.get(c, c),
        key="sel_modelo_ai_manut",
        help="Sincronizado automaticamente com os modelos grátis ativos do Google AI Studio (cache de 6h).",
    )
    st.session_state["_manut_ai_modelo"] = modelo_sel

    if modelo_sel == "auto_free":
        modelo_efetivo, fila_envio, modelo_modo = topo_gratis, list(fila_disp), "auto_free"
    elif modelo_sel in ids_gratis:
        modelo_efetivo = modelo_sel
        fila_envio = [modelo_sel] + [mid for mid in fila_disp if mid != modelo_sel]
        modelo_modo = "fixo_com_fallback"
    else:
        modelo_efetivo = modelo_sel
        fila_envio = [modelo_sel] if modelo_sel else list(fila_disp)
        modelo_modo = "fixo"

    def _pular_mod_manut() -> None:
        st.session_state["_manut_ia_exp_aberto"] = True
        p = list(st.session_state.get("_manut_ai_pulados") or [])
        if modelo_efetivo and modelo_efetivo not in p:
            p.append(modelo_efetivo)
        if ids_gratis and all(mid in p for mid in ids_gratis):
            p = []
        st.session_state["_manut_ai_pulados"] = p
        st.session_state["_manut_ai_modelo"] = "auto_free"
        st.session_state.pop("sel_modelo_ai_manut", None)

    def _atualizar_mods_manut() -> None:
        st.session_state["_manut_ia_exp_aberto"] = True
        obter_catalogo_modelos_ai_studio.clear()
        st.session_state["_manut_ai_pulados"] = []

    c_skip.button(
        "⏭️ Próximo",
        key="btn_skip_modelo_ai_manut",
        use_container_width=True,
        disabled=len(ids_gratis) < 2,
        on_click=_pular_mod_manut,
        help="Se acabarem os tokens do modelo atual, desça para o próximo modelo grátis.",
    )
    c_ref.button(
        "🔄",
        key="btn_ref_modelos_ai_manut",
        use_container_width=True,
        on_click=_atualizar_mods_manut,
        help="Atualizar lista de modelos grátis do Google AI Studio.",
    )

    if fila_disp:
        fila_txt = " → ".join(mapa_nomes.get(mid, mid) for mid in fila_disp)
        origem_txt = f"sync online {catalogo_ai.get('atualizado_em', '')}" if catalogo_ai.get("fonte") == "online" else "lista reserva"
        pul_txt = f" · pulados: {', '.join(mapa_nomes.get(mid, mid) for mid in pulados)}" if pulados else ""
        st.caption(f"🎯 Fila grátis ({origem_txt}) · ativo: `{modelo_efetivo}`{pul_txt}: {fila_txt}")

    url_ai = (
        f"https://aistudio.google.com/prompts/new_chat?model={modelo_efetivo}#tm_manut_auto=1"
        if modelo_efetivo
        else "https://aistudio.google.com/prompts/new_chat#tm_manut_auto=1"
    )
    pedido_esp_clean = str(pedido_especifico or "").strip()
    sig_hash = hashlib.md5(f"{seq}|{veiculo_nome}|{modelo_efetivo}|{len(prompt_texto)}|{prompt_texto}".encode("utf-8")).hexdigest()[:12]
    pedido_usuario_bridge = " | ".join(p for p in (pedido_esp_clean, obs_usuario.strip()) if p)
    tema_bridge = (
        f"Pedido específico: {pedido_esp_clean[:42]} ({veiculo_nome[:26]})"
        if pedido_esp_clean
        else f"Manutenção: {veiculo_nome[:65]}"
    )
    payload_bridge = {
        "sig": sig_hash,
        "load_seq": seq,
        "target_app": "calculadora-km-carro",
        "modo_envio": "manutencao_veiculo",
        "tema": tema_bridge,
        "veiculo": veiculo_nome,
        "paises_lote": max(1, int(qtd_itens)),
        "total_paises": max(1, int(qtd_itens)),
        "lote_atual": 1,
        "total_lotes": 1,
        "concluido": False,
        "pedido_usuario": pedido_usuario_bridge,
        "prompt": prompt_texto,
        "imagens": [],
        "modelo": modelo_efetivo,
        "modelo_modo": modelo_modo,
        "modelo_selecionado": modelo_efetivo,
        "modelos_fila": fila_envio,
        "url_ai": url_ai,
    }
    json_seguro = json.dumps(payload_bridge, ensure_ascii=False).replace("</", "<\\/")
    if pedido_esp_clean:
        label_btn = html.escape(f"🚀 Abrir Google AI Studio — Pedido específico ({veiculo_nome[:40]}) ↗")
    else:
        label_btn = html.escape(f"🚀 Abrir Google AI Studio e Pesquisar Preços: {veiculo_nome[:52]} ↗")
    html_comp = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8" />
      <style>
        body {{ margin: 0; padding: 3px 1px; background: transparent; font-family: system-ui, -apple-system, sans-serif; }}
        .btn-ai {{
          display: inline-flex; align-items: center; justify-content: center; gap: 8px;
          width: 100%; box-sizing: border-box; padding: 12px 18px; border-radius: 10px;
          background: linear-gradient(180deg, rgba(255,255,255,0.16) 0%, rgba(255,255,255,0) 46%), linear-gradient(90deg, #0EA5E9 0%, #2563EB 52%, #1D4ED8 100%);
          color: #FFFFFF; font-weight: 700; font-size: 14px; text-decoration: none;
          border: 1px solid rgba(125,211,252,0.65);
          box-shadow: 0 4px 18px rgba(14,165,233,0.42), inset 0 1px 0 rgba(255,255,255,0.32);
          cursor: pointer; transition: filter 0.15s ease;
        }}
        .btn-ai:hover {{ filter: brightness(1.09); }}
      </style>
    </head>
    <body>
      <script id="km-manut-pr-data" type="application/json">{json_seguro}</script>
      <a id="lnk-ai-km-manut" class="btn-ai" href="{url_ai}" data-model="{html.escape(modelo_efetivo, quote=True)}" data-model-mode="{html.escape(modelo_modo, quote=True)}" target="_blank" rel="noopener noreferrer">{label_btn}</a>
      <script>
        (function () {{
          var lnk = document.getElementById("lnk-ai-km-manut");
          var dataEl = document.getElementById("km-manut-pr-data");
          if (!lnk || !dataEl) return;
          lnk.addEventListener("pointerdown", function () {{
            try {{
              var ae = window.parent.document.activeElement;
              if (ae && (ae.tagName === "TEXTAREA" || ae.tagName === "INPUT") && ae.blur) ae.blur();
            }} catch (_) {{}}
          }}, true);
        }})();
      </script>
    </body>
    </html>
    """
    components.html(html_comp, height=58)


def _montar_prompt_consumo_ia(
    veiculo_nome: str,
    obs_extra: str = "",
    df_manut_atual: Optional[pd.DataFrame] = None,
    modo_manut: str = "substituir",
) -> str:
    hoje_str = datetime.now().strftime("%d/%m/%Y")
    veic_limpo = str(veiculo_nome or "").strip() or "Carro de passeio flex no Brasil"
    obs_padrao_online = (
        "Preços de peças compradas na internet no Brasil, principalmente Shopee e Mercado Livre "
        "(peça de boa qualidade/OEM online, sem incluir mão de obra, salvo se o item for serviço puro como alinhamento/higienização)."
    )
    obs_efetiva = obs_extra.strip() or obs_padrao_online
    bloco_obs = f"\nPREFERÊNCIAS / CONDIÇÕES DE PREÇOS: {obs_efetiva}\n"

    itens_atuais_lista: List[str] = []
    if isinstance(df_manut_atual, pd.DataFrame) and not df_manut_atual.empty and "Item" in df_manut_atual.columns:
        for _, row in df_manut_atual.iterrows():
            nm = _texto_limpo_celula(row.get("Item"))
            if nm:
                itens_atuais_lista.append(nm)

    if modo_manut == "atualizar" and itens_atuais_lista:
        bloco_modo_manut = (
            f"ATUALIZAR + COMPLETAR MANUTENÇÃO: Em `\"dados\"`, retorne TODOS os {len(itens_atuais_lista)} itens da lista atual "
            f"atualizados para o **{veic_limpo}** (mantendo o nome exato de cada item) E TAMBÉM inclua ao final todos os demais itens "
            "específicos e problemas crônicos conhecidos que devem ser monitorados para possível troca nesse carro.\n"
            "LISTA ATUAL DE ITENS:\n" + "\n".join(f"- {nm}" for nm in itens_atuais_lista) + "\n\n"
        )
    else:
        bloco_modo_manut = (
            f"MONTAR LISTA COMPLETA DO ZERO: Em `\"dados\"`, pesquise e retorne TODOS os itens de manutenção preventiva "
            f"e peças que DEVEM SER MONITORADAS para possível troca no **{veic_limpo}** "
            "(cobrindo motor/fluidos/filtros, arrefecimento específico, distribuição correia vs. corrente, transmissão/embreagem/câmbio, "
            "freios, suspensão/direção/pneus, elétrica/ar-condicionado/segurança e problemas crônicos conhecidos desse modelo/ano no Brasil — "
            "não inclua peças que o carro não possui).\n\n"
        )

    return (
        f"Ative a pesquisa na web (Google Search) e busque TUDO DE UMA VEZ no Brasil (data de referência: {hoje_str}) "
        f"para o veículo abaixo:\n"
        f"1) O NOME COMPLETO E CORRETO DO VEÍCULO (marca, modelo, carroceria, motor, válvulas, combustível, câmbio e ano/geração)\n"
        f"2) O CONSUMO OFICIAL/REAL DE COMBUSTÍVEL (km/L)\n"
        f"3) A FICHA TÉCNICA COMPLETA estilo 'Carros na Web' (em `\"ficha_tecnica\"`: geral com `\"Código FIPE\"`, motor, transmissão, suspensão, freios, direção, pneus, dimensões, aerodinâmica, desempenho, consumo, autonomia, equipamentos, fotos e `\"fipe_historico\"`)\n"
        f"4) O HISTÓRICO COMPLETO MÊS A MÊS DA TABELA FIPE (em `\"ficha_tecnica.fipe_historico\"`: TODOS os meses consecutivos desde o lançamento/primeiro mês disponível até {hoje_str}, sem pular nenhum mês)\n"
        f"5) A TABELA COMPLETA DE MANUTENÇÃO PREVENTIVA E ITENS A MONITORAR PARA POSSÍVEL TROCA (em `\"dados\"`)\n\n"
        f"VEÍCULO PESQUISADO: {veic_limpo}\n"
        f"{bloco_obs}\n"
        "REGRAS DE CONSUMO:\n"
        "- Priorize dados oficiais do **INMETRO / PBEV**. Se não constar, use ficha técnica da montadora ou média de testes (Quatro Rodas, Carros na Web, Motor1 Brasil) e informe em `\"fonte\"`.\n"
        "- Se for **Flex**, informe todos os 4 valores em km/L (`cidade_gas`, `rodovia_gas`, `cidade_eta`, `rodovia_eta`).\n"
        "- Se for **Gasolina / Diesel / Híbrido** (não flex), informe `cidade_gas` e `rodovia_gas` e coloque `cidade_eta` e `rodovia_eta` como `null`.\n"
        "- Use números decimais puros com ponto (ex.: 9.7, 12.9) — sem \"km/L\".\n\n"
        "REGRAS DA FICHA TÉCNICA E HISTÓRICO FIPE (`\"ficha_tecnica\"`):\n"
        "- Pesquise prioritariamente em **carrosnaweb.com.br**, ficha técnica oficial e **Tabela FIPE** (incluindo `\"Código FIPE\"` ex.: `\"003281-6\"` em `geral`), preenchendo na **Etapa 1** todos os blocos (`geral`, `motor`, `transmissao`, `suspensao`, `freios`, `direcao`, `pneus`, `dimensoes`, `aerodinamica`, `desempenho`, `consumo`, `autonomia`, `equipamentos` com `\"serie\"`/`\"opcional\"`, `foto_principal`, `fotos`, `link_fonte` e `fipe_historico`). Não invente valores.\n"
        "- Em `\"fipe_historico\"`, retorne **OBRIGATORIAMENTE 100% MÊS A MÊS** (todos os 12 meses de cada ano: jan, fev, mar, abr, mai, jun, jul, ago, set, out, nov, dez, em ordem cronológica, **SEM pular nenhum mês**) desde o primeiro mês disponível do carro/ano-modelo até o mês atual (" + datetime.now().strftime("%m/%Y") + "), pesquisando em Tabela FIPE, Fipe Histórico, Tabela FIPE Brasil, Carros na Web, Mobiauto e Webmotors. Para economizar espaço e NÃO truncar, use pares ultra-compactos em linha `[\"jan/13\",51485]` (valor numérico puro sem `R$` e sem ponto de milhar). Não resuma com pontos semestrais ou anuais!\n"
        "- ATENÇÃO sobre `\"link_fonte\"`: NUNCA use o número do \"Ranking CNW\" (ex.: 8053) como `codigo=` em `fichadetalhe.asp?codigo=...` — são números diferentes! Só preencha `\"link_fonte\"` se tiver visto a URL exata nos resultados da busca; caso contrário deixe `\"\"` (o app localiza o link oficial automaticamente).\n\n"
        "REGRAS DA TABELA DE MANUTENÇÃO (`\"dados\"`):\n"
        f"{bloco_modo_manut}"
        "- Pesquise preços médios reais de **peças na internet no Brasil, principalmente Shopee e Mercado Livre** (peça de boa qualidade/OEM comprada online, salvo se o usuário pedir oficina/mão de obra nas preferências acima).\n"
        "- Respeite as características reais desse motor/ano/câmbio (viscosidade/norma/litros de óleo, velas, correia dentada vs. corrente, direção hidráulica vs. elétrica, freio tambor vs. disco, medida de pneu, bateria Ah e peças crônicas conhecidas).\n"
        "- `\"Preço (R$)\"`: número puro em reais (sem \"R$\"). `\"Intervalo (km)\"`: inteiro em km. `\"Tempo\"`: prazo curto (ex.: \"1 ano\", \"4 anos\"). `\"Observação\"`: código/especificação/marca, sintomas de troca e dica útil.\n"
        "- Compacte cada objeto em 1 linha dentro de `\"dados\"` e compacte cada bloco de `\"ficha_tecnica\"` para não truncar. Se `\"dados\"` passar de ~35 itens, entregue `\"ficha_tecnica\"` + consumo + primeiro lote de ~30 itens na Etapa 1 com `\"paginacao\": {\"tem_mais\": true}` e envie os demais itens de manutenção na Etapa 2+.\n"
        "- Retorne EXCLUSIVAMENTE um bloco JSON válido dentro de ```json ... ``` (sem texto fora do JSON, sem comentários // e sem NaN).\n\n"
        "SCHEMA JSON OBRIGATÓRIO:\n"
        "```json\n"
        "{\n"
        f'  "veiculo": "{veic_limpo}",\n'
        '  "combustivel": "Flex | Gasolina | Diesel | Híbrido | Elétrico",\n'
        '  "cidade_gas": 9.7,\n'
        '  "rodovia_gas": 12.9,\n'
        '  "cidade_eta": 6.5,\n'
        '  "rodovia_eta": 8.7,\n'
        '  "fonte": "INMETRO/PBEV / Carros na Web + referência dos preços",\n'
        '  "observacao": "Resumo curto sobre versão/motor/câmbio, consumo real e principais pontos crônicos",\n'
        '  "ficha_tecnica": {\n'
        '    "link_fonte": "https://www.carrosnaweb.com.br/...",\n'
        '    "foto_principal": "https://...",\n'
        '    "fotos": [{"url": "https://...", "legenda": "Frente/Lateral"}],\n'
        '    "geral": {"Ano": "2013", "Preço": "R$ 40.052", "Desvalorização": "-8,66%", "Propulsão": "Combustão", "Combustível": "Flex", "IPVA": "R$ 1.602", "Seguro": "Indisponível", "Revisões": "Preços não tabelados", "Procedência": "Importado", "Garantia": "3 anos", "Configuração": "Hatchback", "Porte": "Médio", "Lugares": "5", "Portas": "4", "Geração": "2", "Plataforma": "Ford C1", "Índice CNW": "1.590,40", "Ranking CNW": "8053", "Código FIPE": "003281-6", "Nota do leitor": "8,1", "Proteção adulto": "16,52", "Proteção infantil": "38,06"},\n'
        '    "motor": {"Instalação": "Dianteiro", "Aspiração": "Natural", "Disposição": "Transversal", "Alimentação": "Injeção multiponto", "Cilindros": "4 em linha", "Comando de válvulas": "Duplo no cabeçote", "Cilindrada unitária": "399 cm³", "Acionamento comando": "Correia dentada", "Válvulas por cilindro": "4", "Diâmetro do cilindro": "79 mm", "Razão de compressão": "11:1", "Curso do pistão": "81,4 mm", "Deslocamento": "1596 cm³", "Potência máxima": "116 cv (A) 109 cv (G) a 5500 rpm", "Código do motor": "Sigma", "Torque máximo": "16,3 kgfm (A) 15,4 kgfm (G) a 4250 rpm", "Peso/potência": "11,12 kg/cv", "Torque específico": "10,2 kgfm/litro", "Peso/torque": "79,1 kg/kgfm", "Potência específica": "72,7 cv/litro"},\n'
        '    "transmissao": {"Tração": "Dianteira", "Câmbio": "Manual de 5 marchas", "Código do câmbio": "IB5", "Acoplamento": "Embreagem monodisco a seco"},\n'
        '    "suspensao": {"Dianteira": "Independente, McPherson", "Elemento elástico dianteiro": "Mola helicoidal", "Traseira": "Independente, multibraço", "Elemento elástico traseiro": "Mola helicoidal"},\n'
        '    "freios": {"Dianteiros": "Disco ventilado", "Traseiros": "Tambor"},\n'
        '    "direcao": {"Assistência": "Hidráulica", "Diâmetro de giro": "10,4 m"},\n'
        '    "pneus": {"Dianteiros": "205/55 R16", "Altura do flanco dianteiro": "113 mm", "Traseiros": "205/55 R16", "Altura do flanco traseiro": "113 mm"},\n'
        '    "dimensoes": {"Comprimento": "4337 mm", "Largura": "1840 mm", "Distância entre-eixos": "2640 mm", "Altura": "1497 mm", "Bitola dianteira": "1540 mm", "Bitola traseira": "1536 mm", "Porta-malas": "328 litros", "Tanque de combustível": "55 litros", "Peso": "1290 kg", "Carga útil": "400 kg", "Altura mínima do solo": "149 mm"},\n'
        '    "aerodinamica": {"Área frontal (A)": "2,34 m²", "Coef. de arrasto (Cx)": "0,324", "Área frontal corrigida": "0,758 m²"},\n'
        '    "desempenho": {"Velocidade máxima": "189 km/h", "Aceleração 0-100 km/h": "12,5 s"},\n'
        '    "consumo": {"Urbano (A)": "6,5 km/l", "Urbano (G)": "9,7 km/l", "Rodoviário (A)": "8,7 km/l", "Rodoviário (G)": "12,9 km/l"},\n'
        '    "autonomia": {"Urbana (A)": "358 km", "Urbana (G)": "534 km", "Rodoviária (A)": "478 km", "Rodoviária (G)": "710 km"},\n'
        '    "equipamentos": {"seguranca": [{"nome": "Airbags frontais", "tipo": "serie"}], "conforto": [{"nome": "Ar-condicionado", "tipo": "serie"}], "infotenimento": [{"nome": "Computador de bordo", "tipo": "serie"}]},\n'
        '    "fipe_historico": [["jan/13",51485],["fev/13",51200],["mar/13",50950],["...TODOS_OS_MESES..."],["out/26",41200],["nov/26",41180],["dez/26",41316]]\n'
        '  },\n'
        '  "dados": [\n'
        '    {"Item": "Óleo do motor + filtro de óleo", "Preço (R$)": 310.00, "Intervalo (km)": 10000, "Tempo": "1 ano", "Observação": "Especificação, litros, marca e dica para este carro"}\n'
        '  ],\n'
        '  "paginacao": {"etapa_atual": 1, "total_etapas_estimado": 1, "tem_mais": false, "proximo_recorte": ""}\n'
        "}\n"
        "```"
    )


def _aplicar_json_consumo_ia(obj_parsed: Any, veiculo_fallback: str = "") -> Dict[str, Any]:
    alvo: Optional[Dict[str, Any]] = None
    if isinstance(obj_parsed, list):
        for el in obj_parsed:
            if isinstance(el, dict):
                alvo = el
                break
    elif isinstance(obj_parsed, dict):
        alvo = dict(obj_parsed)
        if not any(k in alvo for k in ("cidade_gas", "rodovia_gas", "consumo_cidade_gas")):
            for ch in ("dados", "itens", "items", "data"):
                lst = alvo.get(ch)
                if isinstance(lst, list) and lst and isinstance(lst[0], dict):
                    merged = dict(alvo)
                    merged.update(lst[0])
                    alvo = merged
                    break
    if not alvo:
        raise ValueError("JSON de consumo inválido ou vazio.")

    def _num_opt(aliases: Tuple[str, ...]) -> Optional[float]:
        mapa_low = {_norm_busca(k): v for k, v in alvo.items()}
        for al in aliases:
            val = mapa_low.get(_norm_busca(al))
            if val is None or str(val).strip() == "" or str(val).strip().lower() in ("null", "none", "n/a", "-"):
                continue
            s = re.sub(r"[^\d.,]", "", str(val))
            if not s:
                continue
            v = _parse_brl(s)
            if v > 0:
                return round(float(v), 1)
        return None

    def _txt_opt(aliases: Tuple[str, ...]) -> str:
        mapa_low = {_norm_busca(k): v for k, v in alvo.items()}
        for al in aliases:
            val = mapa_low.get(_norm_busca(al))
            t = _texto_limpo_celula(val)
            if t:
                return t
        return ""

    cid_gas = _num_opt(("cidade_gas", "consumo_cidade_gas", "urbano_gas", "urbano_gasolina", "cidade_gasolina", "gas_cidade"))
    rod_gas = _num_opt(("rodovia_gas", "consumo_rodovia_gas", "estrada_gas", "estrada_gasolina", "rodovia_gasolina", "gas_rodovia"))
    cid_eta = _num_opt(("cidade_eta", "consumo_cidade_eta", "urbano_eta", "urbano_etanol", "cidade_etanol", "eta_cidade", "cidade_alcool"))
    rod_eta = _num_opt(("rodovia_eta", "consumo_rodovia_eta", "estrada_eta", "estrada_etanol", "rodovia_etanol", "eta_rodovia", "rodovia_alcool"))

    if cid_gas is None and rod_gas is None and cid_eta is None and rod_eta is None:
        raise ValueError("Nenhum valor numérico de consumo encontrado no JSON (ex.: cidade_gas, rodovia_gas).")

    veic_nm = _txt_opt(("veiculo", "modelo", "carro", "nome")) or str(veiculo_fallback or "").strip()
    comb = _txt_opt(("combustivel", "tipo_combustivel")) or ("Flex" if (cid_eta or rod_eta) else "Gasolina")
    fonte = _txt_opt(("fonte_consumo", "fonte", "origem", "referencia")) or "Google AI Studio (pesquisa web)"
    obs = _txt_opt(("observacao_consumo", "observacao", "obs", "resumo", "nota"))

    return {
        "veiculo": veic_nm,
        "combustivel": comb,
        "cid_gas": cid_gas,
        "rod_gas": rod_gas,
        "cid_eta": cid_eta,
        "rod_eta": rod_eta,
        "fonte": fonte,
        "observacao": obs,
        "atualizado_em": datetime.now().strftime("%d/%m/%Y %H:%M"),
    }


def _renderizar_ponte_tampermonkey_consumo(
    prompt_texto: str,
    veiculo_nome: str,
    obs_usuario: str = "",
) -> None:
    seq = int(st.session_state.get("_consumo_ia_bridge_seq") or 1)
    catalogo_ai = obter_catalogo_modelos_ai_studio()
    modelos_cat = catalogo_ai.get("modelos") or _MODELOS_AI_STUDIO_FALLBACK
    modelos_gratis = [m for m in modelos_cat if m.get("free")]
    modelos_pagos = [m for m in modelos_cat if not m.get("free")]
    ids_gratis = [m["id"] for m in modelos_gratis]
    mapa_nomes = {m["id"]: m["nome"] for m in modelos_cat}

    pulados = [mid for mid in (st.session_state.get("_consumo_ai_pulados") or []) if mid in ids_gratis]
    fila_disp = [mid for mid in ids_gratis if mid not in pulados]
    if not fila_disp and ids_gratis:
        pulados = []
        fila_disp = list(ids_gratis)
        st.session_state["_consumo_ai_pulados"] = []

    topo_gratis = fila_disp[0] if fila_disp else ""
    topo_nome = mapa_nomes.get(topo_gratis, topo_gratis)

    opcoes_mod: List[Tuple[str, str]] = [
        ("auto_free", f"⚡ Auto — Melhor IA grátis ({topo_nome})" if topo_nome else "⚡ Auto — Melhor IA grátis")
    ]
    for idx_g, m in enumerate(modelos_gratis):
        opcoes_mod.append((m["id"], f"{m['nome']}{' · #1 grátis' if idx_g == 0 else ' · Grátis'}"))
    for m in modelos_pagos:
        opcoes_mod.append((m["id"], f"{m['nome']} · Pago / Plano"))
    opcoes_mod.append(("", "Padrão do AI Studio (sem fixar modelo)"))

    cods_mod = [m[0] for m in opcoes_mod]
    nomes_mod = {m[0]: m[1] for m in opcoes_mod}
    mod_atual = st.session_state.get("_consumo_ai_modelo", "auto_free")
    if mod_atual not in cods_mod:
        mod_atual = "auto_free"

    c_sel, c_skip, c_ref = st.columns([5.0, 1.0, 0.6], vertical_alignment="bottom")
    modelo_sel = c_sel.selectbox(
        "Modelo no Google AI Studio",
        options=cods_mod,
        index=cods_mod.index(mod_atual),
        format_func=lambda c: nomes_mod.get(c, c),
        key="sel_modelo_ai_consumo",
        on_change=lambda: st.session_state.update({"_consumo_ia_exp_aberto": True}),
        help="Sincronizado automaticamente com os modelos grátis ativos do Google AI Studio.",
    )
    st.session_state["_consumo_ai_modelo"] = modelo_sel

    if modelo_sel == "auto_free":
        modelo_efetivo, fila_envio, modelo_modo = topo_gratis, list(fila_disp), "auto_free"
    elif modelo_sel in ids_gratis:
        modelo_efetivo = modelo_sel
        fila_envio = [modelo_sel] + [mid for mid in fila_disp if mid != modelo_sel]
        modelo_modo = "fixo_com_fallback"
    else:
        modelo_efetivo = modelo_sel
        fila_envio = [modelo_sel] if modelo_sel else list(fila_disp)
        modelo_modo = "fixo"

    def _pular_mod_cons() -> None:
        st.session_state["_consumo_ia_exp_aberto"] = True
        p = list(st.session_state.get("_consumo_ai_pulados") or [])
        if modelo_efetivo and modelo_efetivo not in p:
            p.append(modelo_efetivo)
        if ids_gratis and all(mid in p for mid in ids_gratis):
            p = []
        st.session_state["_consumo_ai_pulados"] = p
        st.session_state["_consumo_ai_modelo"] = "auto_free"
        st.session_state.pop("sel_modelo_ai_consumo", None)

    def _atualizar_mods_cons() -> None:
        st.session_state["_consumo_ia_exp_aberto"] = True
        obter_catalogo_modelos_ai_studio.clear()
        st.session_state["_consumo_ai_pulados"] = []

    c_skip.button(
        "⏭️ Próximo",
        key="btn_skip_modelo_ai_consumo",
        use_container_width=True,
        disabled=len(ids_gratis) < 2,
        on_click=_pular_mod_cons,
    )
    c_ref.button(
        "🔄",
        key="btn_ref_modelos_ai_consumo",
        use_container_width=True,
        on_click=_atualizar_mods_cons,
    )

    url_ai = (
        f"https://aistudio.google.com/prompts/new_chat?model={modelo_efetivo}#tm_manut_auto=1"
        if modelo_efetivo
        else "https://aistudio.google.com/prompts/new_chat#tm_manut_auto=1"
    )
    sig_hash = hashlib.md5(f"cons|{seq}|{veiculo_nome}|{modelo_efetivo}|{len(prompt_texto)}".encode("utf-8")).hexdigest()[:12]
    payload_bridge = {
        "sig": sig_hash,
        "load_seq": seq,
        "target_app": "calculadora-km-carro",
        "tipo_tarefa": "consumo",
        "modo_envio": "consumo_veiculo",
        "tema": f"Consumo: {veiculo_nome[:65]}",
        "veiculo": veiculo_nome,
        "paises_lote": 1,
        "total_paises": 1,
        "lote_atual": 1,
        "total_lotes": 1,
        "concluido": False,
        "pedido_usuario": obs_usuario.strip(),
        "prompt": prompt_texto,
        "imagens": [],
        "modelo": modelo_efetivo,
        "modelo_modo": modelo_modo,
        "modelo_selecionado": modelo_efetivo,
        "modelos_fila": fila_envio,
        "url_ai": url_ai,
    }
    json_seguro = json.dumps(payload_bridge, ensure_ascii=False).replace("</", "<\\/")
    label_btn = html.escape(f"🚀 Abrir Google AI Studio e Buscar Consumo: {veiculo_nome[:48] or 'Digite o carro'} ↗")
    html_comp = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8" />
      <style>
        body {{ margin: 0; padding: 3px 1px; background: transparent; font-family: system-ui, -apple-system, sans-serif; }}
        .btn-ai {{
          display: inline-flex; align-items: center; justify-content: center; gap: 8px;
          width: 100%; box-sizing: border-box; padding: 12px 18px; border-radius: 10px;
          background: linear-gradient(180deg, rgba(255,255,255,0.16) 0%, rgba(255,255,255,0) 46%), linear-gradient(90deg, #0EA5E9 0%, #2563EB 52%, #1D4ED8 100%);
          color: #FFFFFF; font-weight: 700; font-size: 14px; text-decoration: none;
          border: 1px solid rgba(125,211,252,0.65);
          box-shadow: 0 4px 18px rgba(14,165,233,0.42), inset 0 1px 0 rgba(255,255,255,0.32);
          cursor: pointer; transition: filter 0.15s ease;
        }}
        .btn-ai:hover {{ filter: brightness(1.09); }}
      </style>
    </head>
    <body>
      <script id="km-consumo-pr-data" type="application/json">{json_seguro}</script>
      <a id="lnk-ai-km-consumo" class="btn-ai" href="{url_ai}" data-model="{html.escape(modelo_efetivo, quote=True)}" data-model-mode="{html.escape(modelo_modo, quote=True)}" target="_blank" rel="noopener noreferrer">{label_btn}</a>
      <script>
        (function () {{
          var lnk = document.getElementById("lnk-ai-km-consumo");
          var dataEl = document.getElementById("km-consumo-pr-data");
          if (!lnk || !dataEl) return;
          lnk.addEventListener("pointerdown", function () {{
            try {{
              var pDoc = window.parent && window.parent.document;
              if (!pDoc) return;
              var ae = pDoc.activeElement;
              if (ae && (ae.tagName === "TEXTAREA" || ae.tagName === "INPUT") && ae.blur) ae.blur();
            }} catch (_) {{}}
          }}, true);
          lnk.addEventListener("click", function () {{
            try {{
              var pDoc = window.parent && window.parent.document;
              if (!pDoc) return;
              var inp = pDoc.querySelector('input[aria-label*="Nome completo do carro"]');
              var liveVeic = inp && typeof inp.value === "string" ? inp.value.trim() : "";
              if (!liveVeic) return;
              var payload = JSON.parse(dataEl.textContent || "{{}}");
              if (liveVeic === String(payload.veiculo || "").trim()) return;
              var pTxt = String(payload.prompt || "");
              pTxt = pTxt.replace(/VEÍCULO:\\s*[^\\n]+/, "VEÍCULO: " + liveVeic);
              pTxt = pTxt.replace(/"veiculo":\\s*"[^"]*"/g, '"veiculo": ' + JSON.stringify(liveVeic));
              payload.prompt = pTxt;
              payload.veiculo = liveVeic;
              payload.tema = "Consumo: " + liveVeic.slice(0, 65);
              payload.sig = String(payload.sig || "c") + "_" + Date.now();
              dataEl.textContent = JSON.stringify(payload);
            }} catch (_) {{}}
          }}, true);
        }})();
      </script>
    </body>
    </html>
    """
    components.html(html_comp, height=58)


def _montar_prompt_ficha_tecnica_ia(veiculo_nome: str, obs_extra: str = "") -> str:
    hoje_str = datetime.now().strftime("%d/%m/%Y")
    veic_limpo = str(veiculo_nome or "").strip() or "Ford Focus GL 1.6 16V 2013"
    bloco_obs = f"\nOBSERVAÇÕES / VERSÃO EXTRA: {obs_extra.strip()}\n" if obs_extra.strip() else ""
    return (
        f"Ative a pesquisa na web (Google Search) e busque a FICHA TÉCNICA COMPLETA estilo 'Carros na Web' no Brasil "
        f"(data de referência: {hoje_str}) para o seguinte veículo:\n"
        f"VEÍCULO: {veic_limpo}\n"
        f"{bloco_obs}\n"
        "REGRAS OBRIGATÓRIAS:\n"
        "1. Pesquise prioritariamente em **carrosnaweb.com.br**, ficha técnica oficial da montadora, **Tabela FIPE** e **INMETRO/PBEV**.\n"
        "2. Preencha TODOS os grupos técnicos (use `\"Indisponível\"` somente se não encontrar de jeito nenhum — não invente valores!).\n"
        "3. Em `\"equipamentos\"`, classifique cada item como `\"serie\"` (equipamento de série) ou `\"opcional\"`.\n"
        "4. Em `\"fotos\"`, inclua URLs diretas reais e públicas (começando com `https://`) encontradas na pesquisa. Se não tiver certeza absoluta da URL exata de `fichadetalhe.asp?codigo=...`, deixe `\"link_fonte\": \"\"` (NUNCA use o 'Ranking CNW' no lugar de `codigo=`, o app resolve automaticamente).\n"
        "5. Em `\"consumo_numerico\"`, informe os números decimais puros (ex.: 9.7, 12.9) — ou `null` para etanol se não for flex.\n"
        "6. Em `\"fipe_historico\"`, inclua a evolução REAL da Tabela FIPE deste carro **OBRIGATORIAMENTE 100% MÊS A MÊS** (todos os 12 meses de cada ano: jan, fev, mar, abr, mai, jun, jul, ago, set, out, nov, dez, em ordem cronológica, **SEM pular nenhum mês**) desde o primeiro mês disponível até o mês atual (" + datetime.now().strftime("%m/%Y") + "). Para não truncar, use o formato ultra-compacto `[\"jan/13\",51485]` (valor numérico puro sem `R$` e sem ponto de milhar) na mesma linha — não resuma com pontos semestrais ou anuais! Informe também `\"Código FIPE\"` em `\"geral\"`.\n"
        "7. Retorne EXCLUSIVAMENTE um bloco JSON válido dentro de ```json ... ``` (sem texto fora do JSON e sem comentários //).\n\n"
        "SCHEMA JSON OBRIGATÓRIO:\n"
        "```json\n"
        "{\n"
        f'  "veiculo": "{veic_limpo}",\n'
        '  "fonte": "Carros na Web / Tabela FIPE / INMETRO",\n'
        '  "link_fonte": "https://www.carrosnaweb.com.br/...",\n'
        f'  "data_referencia": "{hoje_str}",\n'
        '  "foto_principal": "https://...",\n'
        '  "fotos": [{"url": "https://...", "legenda": "Frente/Lateral"}],\n'
        '  "geral": {\n'
        '    "Ano": "2013", "Preço": "R$ 40.052", "Desvalorização": "-8,66%", "Propulsão": "Combustão",\n'
        '    "Combustível": "Flex (álcool/gasolina)", "IPVA": "R$ 1.602", "Seguro": "Indisponível",\n'
        '    "Revisões": "Preços não tabelados", "Procedência": "Importado", "Garantia": "3 anos",\n'
        '    "Configuração": "Hatchback", "Porte": "Médio", "Lugares": "5", "Portas": "4",\n'
        '    "Geração": "2", "Plataforma": "Ford C1", "Índice CNW": "1.590,40", "Ranking CNW": "8053",\n'
        '    "Código FIPE": "003281-6", "Nota do leitor": "8,1", "Proteção adulto": "16,52", "Proteção infantil": "38,06"\n'
        '  },\n'
        '  "motor": {\n'
        '    "Instalação": "Dianteiro", "Aspiração": "Natural", "Disposição": "Transversal", "Alimentação": "Injeção multiponto",\n'
        '    "Cilindros": "4 em linha", "Comando de válvulas": "Duplo no cabeçote", "Cilindrada unitária": "399 cm³",\n'
        '    "Acionamento comando": "Correia dentada", "Válvulas por cilindro": "4", "Diâmetro do cilindro": "79 mm",\n'
        '    "Razão de compressão": "11:1", "Curso do pistão": "81,4 mm", "Deslocamento": "1596 cm³",\n'
        '    "Potência máxima": "116 cv (A) 109 cv (G) a 5500 rpm", "Código do motor": "Sigma",\n'
        '    "Torque máximo": "16,3 kgfm (A) 15,4 kgfm (G) a 4250 rpm", "Peso/potência": "11,12 kg/cv",\n'
        '    "Torque específico": "10,2 kgfm/litro", "Peso/torque": "79,1 kg/kgfm", "Potência específica": "72,7 cv/litro"\n'
        '  },\n'
        '  "transmissao": {"Tração": "Dianteira", "Câmbio": "Manual de 5 marchas", "Código do câmbio": "IB5", "Acoplamento": "Embreagem monodisco a seco"},\n'
        '  "suspensao": {"Dianteira": "Independente, McPherson", "Elemento elástico dianteiro": "Mola helicoidal", "Traseira": "Independente, multibraço", "Elemento elástico traseiro": "Mola helicoidal"},\n'
        '  "freios": {"Dianteiros": "Disco ventilado", "Traseiros": "Tambor"},\n'
        '  "direcao": {"Assistência": "Hidráulica", "Diâmetro de giro": "10,4 m"},\n'
        '  "pneus": {"Dianteiros": "205/55 R16", "Altura do flanco dianteiro": "113 mm", "Traseiros": "205/55 R16", "Altura do flanco traseiro": "113 mm"},\n'
        '  "dimensoes": {\n'
        '    "Comprimento": "4337 mm", "Largura": "1840 mm", "Distância entre-eixos": "2640 mm", "Altura": "1497 mm",\n'
        '    "Bitola dianteira": "1540 mm", "Bitola traseira": "1536 mm", "Porta-malas": "328 litros",\n'
        '    "Tanque de combustível": "55 litros", "Peso": "1290 kg", "Carga útil": "400 kg", "Altura mínima do solo": "149 mm"\n'
        '  },\n'
        '  "aerodinamica": {"Área frontal (A)": "2,34 m²", "Coef. de arrasto (Cx)": "0,324", "Área frontal corrigida": "0,758 m²"},\n'
        '  "desempenho": {"Velocidade máxima": "189 km/h", "Aceleração 0-100 km/h": "12,5 s"},\n'
        '  "consumo": {"Urbano (A)": "6,5 km/l", "Urbano (G)": "9,7 km/l", "Rodoviário (A)": "8,7 km/l", "Rodoviário (G)": "12,9 km/l"},\n'
        '  "consumo_numerico": {"cidade_gas": 9.7, "rodovia_gas": 12.9, "cidade_eta": 6.5, "rodovia_eta": 8.7},\n'
        '  "autonomia": {"Urbana (A)": "358 km", "Urbana (G)": "534 km", "Rodoviária (A)": "478 km", "Rodoviária (G)": "710 km"},\n'
        '  "equipamentos": {\n'
        '    "seguranca": [{"nome": "Airbags frontais", "tipo": "serie"}],\n'
        '    "conforto": [{"nome": "Ar-condicionado", "tipo": "serie"}],\n'
        '    "infotenimento": [{"nome": "Computador de bordo", "tipo": "serie"}]\n'
        '  },\n'
        '  "fipe_historico": [["jan/13",51485],["fev/13",51200],["mar/13",50950],["...TODOS_OS_MESES..."],["out/26",41200],["nov/26",41180],["dez/26",41316]]\n'
        "}\n"
        "```"
    )


def _tokens_veiculo_busca(veiculo_nome: str, ano_hint: str = "") -> Tuple[List[str], str]:
    txt = _norm_busca(veiculo_nome)
    m_ano = re.search(r"\b(19\d{2}|20\d{2})\b", f"{ano_hint} {veiculo_nome}")
    ano = m_ano.group(1) if m_ano else ""
    txt = re.sub(r"\([^)]*\)", " ", txt)
    stop = {
        "flex", "gasolina", "etanol", "alcool", "diesel", "hibrido", "eletrico",
        "manual", "automatico", "cvt", "dsg", "powershift", "tiptronic", "at", "mt",
        "16v", "8v", "12v", "24v", "4x4", "4x2", "awd", "fwd", "rwd",
        "geracao", "mk1", "mk2", "mk25", "mk3", "mk4", "motor", "5m", "6m",
        "hatch", "hatchback", "sedan", "seda", "suv", "pickup", "picape", "wagon", "sw",
        "completo", "carro", "brasil",
    }
    toks = [t for t in re.split(r"[\s/,-]+", txt) if t and t != ano and t not in stop and not re.fullmatch(r"\d+m", t)]
    return toks, ano


def _extrair_titulo_e_fotos_cnw(html_txt: str) -> Tuple[str, List[Dict[str, str]]]:
    m_tit = re.search(r"<title[^>]*>(.*?)</title>", html_txt, re.I | re.S)
    titulo = _texto_limpo_celula(html.unescape(m_tit.group(1))) if m_tit else ""
    fotos_out: List[Dict[str, str]] = []
    vistos: set = set()
    for m_img in re.finditer(r'(?:https?:)?//www\.carrosnaweb\.com\.br/(imagensbd[^"\'\s<>]+?\.(?:jpg|jpeg|png|webp))|(?:src|href)=["\'](imagensbd[^"\'\s<>]+?\.(?:jpg|jpeg|png|webp))["\']', html_txt, re.I):
        rel = m_img.group(1) or m_img.group(2) or ""
        if not rel or "/thumb/" in rel.lower():
            continue
        url_abs = f"https://www.carrosnaweb.com.br/{rel.lstrip('/')}"
        if url_abs not in vistos:
            vistos.add(url_abs)
            fotos_out.append({"url": url_abs, "legenda": ""})
    return titulo, fotos_out[:12]


def _titulo_cnw_bate_veiculo(titulo_pag: str, veiculo_nome: str, ano: str) -> bool:
    tit_n = _norm_busca(titulo_pag)
    if not tit_n or "ficha tecnica" not in tit_n and "carros na web" not in tit_n:
        # Mesmo se o título não tiver a frase padrão, exige pelo menos o modelo
        pass
    toks, ano_v = _tokens_veiculo_busca(veiculo_nome, ano)
    if not toks:
        return False
    marcas = {
        "ford", "chevrolet", "gm", "volkswagen", "vw", "fiat", "hyundai", "toyota",
        "honda", "renault", "nissan", "jeep", "peugeot", "citroen", "kia",
        "mitsubishi", "suzuki", "chery", "caoa", "bmw", "mercedes", "audi", "volvo",
        "byd", "gwm", "jac", "ram", "land", "rover", "subaru", "porsche",
    }
    modelos_toks = [t for t in toks if t not in marcas and not re.fullmatch(r"\d+(?:\.\d+)?", t)]
    # Exige que a marca (se informada) ou o modelo principal esteja no título
    tem_modelo = any(t in tit_n for t in modelos_toks[:2]) if modelos_toks else any(t in tit_n for t in toks)
    if not tem_modelo:
        return False
    if ano_v and re.search(r"\b(19\d{2}|20\d{2})\b", tit_n) and ano_v not in tit_n:
        return False
    # Evita trocar Hatch por Sedan ou vice-versa
    veic_n = _norm_busca(veiculo_nome)
    if "sedan" in veic_n and "sedan" not in tit_n:
        return False
    if "hatch" in veic_n and "sedan" in tit_n:
        return False
    return True


def _http_get_texto(url: str, timeout: float = 3.5) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        for enc in ("utf-8", "windows-1252", "iso-8859-1"):
            try:
                return raw.decode(enc)
            except Exception:
                continue
        return raw.decode("utf-8", errors="replace")


@st.cache_data(ttl=86400, show_spinner=False)
def _resolver_carrosnaweb_oficial(
    veiculo_nome: str,
    link_candidato: str = "",
    ano_hint: str = "",
) -> Dict[str, Any]:
    veic_limpo = str(veiculo_nome or "").strip()
    if not veic_limpo:
        return {"link_fonte": "", "link_validado": False, "foto_principal": "", "fotos": []}

    toks, ano = _tokens_veiculo_busca(veic_limpo, ano_hint)

    # 1) Se veio um fichadetalhe.asp?codigo=..., valida se a página realmente pertence ao carro
    cand_s = str(link_candidato or "").strip()
    if "carrosnaweb.com.br/fichadetalhe.asp" in cand_s.lower() and "codigo=" in cand_s.lower():
        try:
            html_c = _http_get_texto(cand_s, timeout=3.2)
            tit_c, fotos_c = _extrair_titulo_e_fotos_cnw(html_c)
            if _titulo_cnw_bate_veiculo(tit_c, veic_limpo, ano):
                return {
                    "link_fonte": cand_s,
                    "link_validado": True,
                    "foto_principal": fotos_c[0]["url"] if fotos_c else "",
                    "fotos": fotos_c,
                }
        except Exception:
            pass

    # 2) Busca no DuckDuckGo HTML por site:carrosnaweb.com.br/fichadetalhe.asp + termos do carro
    candidatos_links: List[Tuple[int, str, str]] = []
    q_parts = toks[:5] + ([ano] if ano else [])
    q_str = " ".join(q_parts)
    try:
        url_ddg = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote_plus('site:carrosnaweb.com.br/fichadetalhe.asp ' + q_str)}"
        html_ddg = _http_get_texto(url_ddg, timeout=4.0)
        for m_a in re.finditer(r'<a[^>]+href=["\']([^"\']*fichadetalhe\.asp\?codigo=(\d+)[^"\']*)["\'][^>]*>(.*?)</a>', html_ddg, re.I | re.S):
            href_raw, cod_cnw, tit_raw = m_a.group(1), m_a.group(2), _texto_limpo_celula(re.sub(r"<[^>]+>", " ", html.unescape(m_a.group(3))))
            url_limpa = f"https://www.carrosnaweb.com.br/fichadetalhe.asp?codigo={cod_cnw}"
            tit_n = _norm_busca(tit_raw)
            veic_n = _norm_busca(veic_limpo)
            score = 0
            for idx_t, t in enumerate(toks):
                if t in tit_n:
                    score += 35 if idx_t < 2 else (18 if idx_t == 2 else 12)
            if ano and ano in tit_n:
                score += 25
            if "sedan" in veic_n and "sedan" not in tit_n:
                score -= 30
            if "hatch" in veic_n and "sedan" in tit_n:
                score -= 30
            if "gl " in f"{veic_n} " and "glx" in tit_n:
                score -= 15
            if "glx" in veic_n and "glx" not in tit_n:
                score -= 15
            candidatos_links.append((score, url_limpa, tit_raw))
    except Exception:
        pass

    # 3) Tenta também buscar diretamente no catalogo.asp do Carros na Web se precisar
    if not candidatos_links and toks:
        marcas_map = {
            "vw": "Volkswagen", "volkswagen": "Volkswagen", "gm": "Chevrolet", "chevrolet": "Chevrolet",
            "ford": "Ford", "fiat": "Fiat", "hyundai": "Hyundai", "toyota": "Toyota", "honda": "Honda",
            "renault": "Renault", "nissan": "Nissan", "jeep": "Jeep", "peugeot": "Peugeot",
            "citroen": "Citroen", "kia": "Kia", "mitsubishi": "Mitsubishi", "suzuki": "Suzuki",
            "chery": "CAOA Chery", "bmw": "BMW", "mercedes": "Mercedes-Benz", "audi": "Audi", "byd": "BYD",
        }
        fab_q = marcas_map.get(toks[0], "")
        mod_q = toks[1] if fab_q and len(toks) > 1 else toks[0]
        if fab_q and mod_q:
            try:
                qs = urllib.parse.urlencode({"fabricante": fab_q, "modelo": mod_q, "anoini": ano or "1990", "anofim": ano or "2027"})
                html_cat = _http_get_texto(f"https://www.carrosnaweb.com.br/catalogo.asp?{qs}", timeout=4.0)
                for m_c in re.finditer(r'href=["\'][^"\']*fichadetalhe\.asp\?codigo=(\d+)[^"\']*["\'][^>]*>(.*?)</a>', html_cat, re.I | re.S):
                    cod_c, txt_c = m_c.group(1), _texto_limpo_celula(re.sub(r"<[^>]+>", " ", html.unescape(m_c.group(2))))
                    url_c = f"https://www.carrosnaweb.com.br/fichadetalhe.asp?codigo={cod_c}"
                    tit_n = _norm_busca(txt_c)
                    sc = sum(20 for t in toks if t in tit_n) + (20 if ano and ano in tit_n else 0)
                    candidatos_links.append((sc, url_c, txt_c))
            except Exception:
                pass

    if candidatos_links:
        candidatos_links.sort(key=lambda x: x[0], reverse=True)
        vistos_u: set = set()
        for _, url_cand, _ in candidatos_links[:4]:
            if url_cand in vistos_u:
                continue
            vistos_u.add(url_cand)
            try:
                html_p = _http_get_texto(url_cand, timeout=3.5)
                tit_p, fotos_p = _extrair_titulo_e_fotos_cnw(html_p)
                if _titulo_cnw_bate_veiculo(tit_p, veic_limpo, ano):
                    return {
                        "link_fonte": url_cand,
                        "link_validado": True,
                        "foto_principal": fotos_p[0]["url"] if fotos_p else "",
                        "fotos": fotos_p,
                    }
            except Exception:
                continue

    # 4) Fallback seguro: link de busca exata no Google restrita ao carrosnaweb.com.br (nunca abre outro carro!)
    link_busca = f"https://www.google.com/search?q={urllib.parse.quote_plus('site:carrosnaweb.com.br/fichadetalhe.asp ' + q_str)}"
    if cand_s and "carrosnaweb.com.br/fichadetalhe.asp" not in cand_s.lower():
        link_busca = cand_s
    return {"link_fonte": link_busca, "link_validado": False, "foto_principal": "", "fotos": []}


def _normalizar_ficha_tecnica_ia(obj_parsed: Any, veiculo_fallback: str = "") -> Dict[str, Any]:
    if not isinstance(obj_parsed, dict):
        raise ValueError("O JSON da ficha técnica precisa ser um objeto {...}.")

    def _dict_str(chave: str) -> Dict[str, str]:
        bruto = obj_parsed.get(chave)
        if not isinstance(bruto, dict):
            return {}
        return {str(k).strip(): _texto_limpo_celula(v) for k, v in bruto.items() if str(k).strip() and _texto_limpo_celula(v)}

    def _lista_eq(sec: str) -> List[Dict[str, str]]:
        eq_root = obj_parsed.get("equipamentos")
        if not isinstance(eq_root, dict):
            return []
        bruto = eq_root.get(sec)
        if not isinstance(bruto, list):
            return []
        out: List[Dict[str, str]] = []
        for it in bruto:
            if isinstance(it, str) and it.strip():
                out.append({"nome": it.strip(), "tipo": "serie"})
            elif isinstance(it, dict):
                nm = _texto_limpo_celula(it.get("nome") or it.get("item") or it.get("label"))
                if nm:
                    tp = str(it.get("tipo") or "serie").strip().lower()
                    out.append({"nome": nm, "tipo": "opcional" if "opc" in tp else "serie"})
        return out

    fotos_clean: List[Dict[str, str]] = []
    fotos_raw = obj_parsed.get("fotos")
    if isinstance(fotos_raw, list):
        for f in fotos_raw:
            if isinstance(f, str) and f.strip().startswith(("http://", "https://")):
                fotos_clean.append({"url": f.strip(), "legenda": ""})
            elif isinstance(f, dict):
                u = str(f.get("url") or f.get("src") or "").strip()
                if u.startswith(("http://", "https://")):
                    fotos_clean.append({"url": u, "legenda": _texto_limpo_celula(f.get("legenda") or f.get("alt"))})
    foto_p = str(obj_parsed.get("foto_principal") or "").strip()
    if not foto_p.startswith(("http://", "https://")):
        foto_p = fotos_clean[0]["url"] if fotos_clean else ""

    cn_raw = obj_parsed.get("consumo_numerico")
    cons_num: Dict[str, Optional[float]] = {"cidade_gas": None, "rodovia_gas": None, "cidade_eta": None, "rodovia_eta": None}
    if isinstance(cn_raw, dict):
        for k_cn in list(cons_num.keys()):
            v = cn_raw.get(k_cn)
            if v is not None and str(v).strip() not in ("", "null", "None"):
                s = re.sub(r"[^\d.,]", "", str(v))
                if s:
                    fv = _parse_brl(s)
                    if fv > 0:
                        cons_num[k_cn] = round(float(fv), 1)

    veic_nm = _texto_limpo_celula(obj_parsed.get("veiculo") or obj_parsed.get("modelo")) or str(veiculo_fallback or "").strip()
    link_f = str(obj_parsed.get("link_fonte") or "").strip()
    if link_f and not link_f.startswith(("http://", "https://")):
        link_f = ""
    ano_geral = str((obj_parsed.get("geral") or {}).get("Ano") or "") if isinstance(obj_parsed.get("geral"), dict) else ""
    cnw_res = _resolver_carrosnaweb_oficial(veic_nm, link_f, ano_geral)
    if cnw_res.get("link_fonte"):
        link_f = str(cnw_res["link_fonte"])
    if cnw_res.get("fotos"):
        urls_ex = {f["url"] for f in fotos_clean}
        for f_cnw in cnw_res["fotos"]:
            if f_cnw["url"] not in urls_ex:
                fotos_clean.append(f_cnw)
                urls_ex.add(f_cnw["url"])
    if (not foto_p or not cnw_res.get("link_validado")) and cnw_res.get("foto_principal"):
        foto_p = str(cnw_res["foto_principal"])

    geral_dict = _dict_str("geral")
    fipe_hist_ia = _normalizar_fipe_historico_ia(
        obj_parsed.get("fipe_historico") or obj_parsed.get("historico_fipe") or obj_parsed.get("fipe_history"),
        geral_dict,
        veic_nm,
    )
    resultado_ft: Dict[str, Any] = {
        "veiculo": veic_nm,
        "fonte": _texto_limpo_celula(obj_parsed.get("fonte")) or "Google AI Studio",
        "link_fonte": link_f,
        "_link_validado": bool(cnw_res.get("link_validado")),
        "data_referencia": _texto_limpo_celula(obj_parsed.get("data_referencia")) or datetime.now().strftime("%d/%m/%Y"),
        "foto_principal": foto_p,
        "fotos": fotos_clean[:12],
        "geral": geral_dict,
        "motor": _dict_str("motor"),
        "transmissao": _dict_str("transmissao"),
        "suspensao": _dict_str("suspensao"),
        "freios": _dict_str("freios"),
        "direcao": _dict_str("direcao"),
        "pneus": _dict_str("pneus"),
        "dimensoes": _dict_str("dimensoes"),
        "aerodinamica": _dict_str("aerodinamica"),
        "desempenho": _dict_str("desempenho"),
        "consumo": _dict_str("consumo"),
        "consumo_numerico": cons_num,
        "autonomia": _dict_str("autonomia"),
        "equipamentos": {
            "seguranca": _lista_eq("seguranca"),
            "conforto": _lista_eq("conforto"),
            "infotenimento": _lista_eq("infotenimento"),
        },
    }
    if fipe_hist_ia is not None:
        resultado_ft["_fipe_historico"] = fipe_hist_ia
    return resultado_ft


def _normalizar_fipe_historico_ia(raw_hist: Any, geral: Dict[str, str], veiculo_nome: str) -> Optional[Dict[str, Any]]:
    if not isinstance(raw_hist, list) or not raw_hist:
        return None
    meses_abrev = ["", "jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    abrev_map = {ab: i for i, ab in enumerate(meses_abrev) if ab}
    nomes_map = {
        "janeiro": 1, "fevereiro": 2, "marco": 3, "março": 3, "abril": 4,
        "maio": 5, "junho": 6, "julho": 7, "agosto": 8, "setembro": 9,
        "outubro": 10, "novembro": 11, "dezembro": 12,
        "jan": 1, "feb": 2, "fev": 2, "mar": 3, "apr": 4, "abr": 4,
        "may": 5, "mai": 5, "jun": 6, "jul": 7, "aug": 8, "ago": 8,
        "sep": 9, "set": 9, "oct": 10, "out": 10, "nov": 11, "dec": 12, "dez": 12,
    }

    def _parse_data_fipe(item: Any) -> Optional[Tuple[int, int, str]]:
        if isinstance(item, dict):
            a_raw = item.get("ano") or item.get("year")
            m_raw = item.get("mes_num") or (item.get("mes") if isinstance(item.get("mes"), (int, float)) else None)
            if a_raw and m_raw:
                try:
                    ai, mi = int(float(a_raw)), int(float(m_raw))
                    if 1995 <= ai <= 2100 and 1 <= mi <= 12:
                        return ai, mi, f"{meses_abrev[mi]}/{str(ai)[-2:]}"
                except Exception:
                    pass
            s = str(item.get("mes") or item.get("data") or item.get("periodo") or item.get("label") or "").strip().lower()
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            s = str(item[0] or "").strip().lower()
        else:
            return None

        m1 = re.match(r"^(\d{4})[-/](\d{1,2})(?:[-/]\d{1,2})?$", s)
        if m1:
            ai, mi = int(m1.group(1)), int(m1.group(2))
            if 1995 <= ai <= 2100 and 1 <= mi <= 12:
                return ai, mi, f"{meses_abrev[mi]}/{str(ai)[-2:]}"
        m2 = re.match(r"^(\d{1,2})[-/](\d{2,4})$", s)
        if m2:
            mi, yi = int(m2.group(1)), int(m2.group(2))
            ai = (2000 + yi if yi <= 50 else 1900 + yi) if yi < 100 else yi
            if 1995 <= ai <= 2100 and 1 <= mi <= 12:
                return ai, mi, f"{meses_abrev[mi]}/{str(ai)[-2:]}"
        m3 = re.search(r"([a-zç]{3,12})\s*(?:de\s*|/|-|\s)\s*(\d{2,4})", s)
        if m3:
            mi = nomes_map.get(m3.group(1)) or abrev_map.get(m3.group(1)[:3])
            yi = int(m3.group(2))
            ai = (2000 + yi if yi <= 50 else 1900 + yi) if yi < 100 else yi
            if mi and 1995 <= ai <= 2100 and 1 <= mi <= 12:
                return ai, mi, f"{meses_abrev[mi]}/{str(ai)[-2:]}"
        return None

    por_data: Dict[Tuple[int, int], Dict[str, Any]] = {}
    for el in raw_hist:
        dt_p = _parse_data_fipe(el)
        if not dt_p:
            continue
        ai, mi, lbl = dt_p
        val_raw = (
            el.get("valor") if el.get("valor") is not None else (
                el.get("preco") if el.get("preco") is not None else (
                    el.get("price") if el.get("price") is not None else el.get("value")
                )
            )
        ) if isinstance(el, dict) else (el[1] if isinstance(el, (list, tuple)) and len(el) >= 2 else None)
        v_num = _parse_brl(val_raw)
        if v_num > 0:
            por_data[(ai, mi)] = {
                "code": "", "ano": ai, "mes": mi, "label": lbl,
                "data": f"{ai:04d}-{mi:02d}-01", "valor": float(v_num),
            }
    if not por_data:
        return None

    pontos = [por_data[k] for k in sorted(por_data.keys())]
    cod_fipe = ""
    for v_g in (geral or {}).values():
        m_cf = re.search(r"\b(\d{6}-\d)\b", str(v_g or ""))
        if m_cf:
            cod_fipe = m_cf.group(1)
            break
    ano_mod = 0
    m_ano = re.search(r"\b(19\d{2}|20\d{2})\b", f"{(geral or {}).get('Ano', '')} {veiculo_nome}")
    if m_ano:
        ano_mod = int(m_ano.group(1))
    return {
        "v": 2,
        "key": f"{cod_fipe}_{ano_mod}" if (cod_fipe and ano_mod) else f"ia_{len(pontos)}",
        "passo": 1,
        "pontos": pontos,
        "year_id": "",
        "fonte": "Google AI Studio (Tabela FIPE)",
        "erro": "",
    }


def _renderizar_ponte_tampermonkey_ficha(
    prompt_texto: str,
    veiculo_nome: str,
    obs_usuario: str = "",
) -> None:
    seq = int(st.session_state.get("_ficha_ia_bridge_seq") or 1)
    catalogo_ai = obter_catalogo_modelos_ai_studio()
    modelos_cat = catalogo_ai.get("modelos") or _MODELOS_AI_STUDIO_FALLBACK
    modelos_gratis = [m for m in modelos_cat if m.get("free")]
    modelos_pagos = [m for m in modelos_cat if not m.get("free")]
    ids_gratis = [m["id"] for m in modelos_gratis]
    mapa_nomes = {m["id"]: m["nome"] for m in modelos_cat}

    pulados = [mid for mid in (st.session_state.get("_ficha_ai_pulados") or []) if mid in ids_gratis]
    fila_disp = [mid for mid in ids_gratis if mid not in pulados]
    if not fila_disp and ids_gratis:
        pulados = []
        fila_disp = list(ids_gratis)
        st.session_state["_ficha_ai_pulados"] = []

    topo_gratis = fila_disp[0] if fila_disp else ""
    topo_nome = mapa_nomes.get(topo_gratis, topo_gratis)

    opcoes_mod: List[Tuple[str, str]] = [
        ("auto_free", f"⚡ Auto — Melhor IA grátis ({topo_nome})" if topo_nome else "⚡ Auto — Melhor IA grátis")
    ]
    for idx_g, m in enumerate(modelos_gratis):
        opcoes_mod.append((m["id"], f"{m['nome']}{' · #1 grátis' if idx_g == 0 else ' · Grátis'}"))
    for m in modelos_pagos:
        opcoes_mod.append((m["id"], f"{m['nome']} · Pago / Plano"))
    opcoes_mod.append(("", "Padrão do AI Studio (sem fixar modelo)"))

    cods_mod = [m[0] for m in opcoes_mod]
    nomes_mod = {m[0]: m[1] for m in opcoes_mod}
    mod_atual = st.session_state.get("_ficha_ai_modelo", "auto_free")
    if mod_atual not in cods_mod:
        mod_atual = "auto_free"

    c_sel, c_skip, c_ref = st.columns([5.0, 1.0, 0.6], vertical_alignment="bottom")
    modelo_sel = c_sel.selectbox(
        "Modelo no Google AI Studio",
        options=cods_mod,
        index=cods_mod.index(mod_atual),
        format_func=lambda c: nomes_mod.get(c, c),
        key="sel_modelo_ai_ficha",
        on_change=lambda: st.session_state.update({"_ficha_ia_exp_aberto": True}),
    )
    st.session_state["_ficha_ai_modelo"] = modelo_sel

    if modelo_sel == "auto_free":
        modelo_efetivo, fila_envio, modelo_modo = topo_gratis, list(fila_disp), "auto_free"
    elif modelo_sel in ids_gratis:
        modelo_efetivo = modelo_sel
        fila_envio = [modelo_sel] + [mid for mid in fila_disp if mid != modelo_sel]
        modelo_modo = "fixo_com_fallback"
    else:
        modelo_efetivo = modelo_sel
        fila_envio = [modelo_sel] if modelo_sel else list(fila_disp)
        modelo_modo = "fixo"

    def _pular_mod_ficha() -> None:
        st.session_state["_ficha_ia_exp_aberto"] = True
        p = list(st.session_state.get("_ficha_ai_pulados") or [])
        if modelo_efetivo and modelo_efetivo not in p:
            p.append(modelo_efetivo)
        if ids_gratis and all(mid in p for mid in ids_gratis):
            p = []
        st.session_state["_ficha_ai_pulados"] = p
        st.session_state["_ficha_ai_modelo"] = "auto_free"
        st.session_state.pop("sel_modelo_ai_ficha", None)

    def _atualizar_mods_ficha() -> None:
        st.session_state["_ficha_ia_exp_aberto"] = True
        obter_catalogo_modelos_ai_studio.clear()
        st.session_state["_ficha_ai_pulados"] = []

    c_skip.button("⏭️ Próximo", key="btn_skip_modelo_ai_ficha", use_container_width=True, disabled=len(ids_gratis) < 2, on_click=_pular_mod_ficha)
    c_ref.button("🔄", key="btn_ref_modelos_ai_ficha", use_container_width=True, on_click=_atualizar_mods_ficha)

    url_ai = (
        f"https://aistudio.google.com/prompts/new_chat?model={modelo_efetivo}#tm_manut_auto=1"
        if modelo_efetivo
        else "https://aistudio.google.com/prompts/new_chat#tm_manut_auto=1"
    )
    sig_hash = hashlib.md5(f"ficha|{seq}|{veiculo_nome}|{modelo_efetivo}|{len(prompt_texto)}".encode("utf-8")).hexdigest()[:12]
    payload_bridge = {
        "sig": sig_hash,
        "load_seq": seq,
        "target_app": "calculadora-km-carro",
        "tipo_tarefa": "ficha_tecnica",
        "modo_envio": "ficha_tecnica_veiculo",
        "tema": f"Ficha Técnica: {veiculo_nome[:60]}",
        "veiculo": veiculo_nome,
        "paises_lote": 1,
        "total_paises": 1,
        "lote_atual": 1,
        "total_lotes": 1,
        "concluido": False,
        "pedido_usuario": obs_usuario.strip(),
        "prompt": prompt_texto,
        "imagens": [],
        "modelo": modelo_efetivo,
        "modelo_modo": modelo_modo,
        "modelo_selecionado": modelo_efetivo,
        "modelos_fila": fila_envio,
        "url_ai": url_ai,
    }
    json_seguro = json.dumps(payload_bridge, ensure_ascii=False).replace("</", "<\\/")
    label_btn = html.escape(f"🚀 Abrir Google AI Studio e Buscar Ficha Técnica Completa ↗")
    html_comp = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8" />
      <style>
        body {{ margin: 0; padding: 3px 1px; background: transparent; font-family: system-ui, -apple-system, sans-serif; }}
        .btn-ai {{
          display: inline-flex; align-items: center; justify-content: center; gap: 8px;
          width: 100%; box-sizing: border-box; padding: 12px 18px; border-radius: 10px;
          background: linear-gradient(180deg, rgba(255,255,255,0.16) 0%, rgba(255,255,255,0) 46%), linear-gradient(90deg, #0EA5E9 0%, #2563EB 52%, #1D4ED8 100%);
          color: #FFFFFF; font-weight: 700; font-size: 14px; text-decoration: none;
          border: 1px solid rgba(125,211,252,0.65);
          box-shadow: 0 4px 18px rgba(14,165,233,0.42), inset 0 1px 0 rgba(255,255,255,0.32);
          cursor: pointer; transition: filter 0.15s ease;
        }}
        .btn-ai:hover {{ filter: brightness(1.09); }}
      </style>
    </head>
    <body>
      <script id="km-ficha-pr-data" type="application/json">{json_seguro}</script>
      <a id="lnk-ai-km-ficha" class="btn-ai" href="{url_ai}" data-model="{html.escape(modelo_efetivo, quote=True)}" data-model-mode="{html.escape(modelo_modo, quote=True)}" target="_blank" rel="noopener noreferrer">{label_btn}</a>
      <script>
        (function () {{
          var lnk = document.getElementById("lnk-ai-km-ficha");
          var dataEl = document.getElementById("km-ficha-pr-data");
          if (!lnk || !dataEl) return;
          lnk.addEventListener("pointerdown", function () {{
            try {{
              var ae = window.parent.document.activeElement;
              if (ae && (ae.tagName === "TEXTAREA" || ae.tagName === "INPUT") && ae.blur) ae.blur();
            }} catch (_) {{}}
          }}, true);
        }})();
      </script>
    </body>
    </html>
    """
    components.html(html_comp, height=58)


@st.cache_data(ttl=21600, show_spinner=False)
def _fipe_api_v2_get_json(url: str, timeout: float = 5.0) -> Any:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json",
    }
    try:
        tok = _ler_secret_texto("FIPE_API_TOKEN")
        if tok:
            headers["X-Subscription-Token"] = tok
    except Exception:
        pass
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
            return json.loads(raw)
    except Exception:
        return None


def _parse_mes_ano_fipe_api(texto: Any) -> Optional[Tuple[int, int, str]]:
    meses_abrev = ["", "jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    nomes_map = {
        "janeiro": 1, "fevereiro": 2, "marco": 3, "março": 3, "abril": 4,
        "maio": 5, "junho": 6, "julho": 7, "agosto": 8, "setembro": 9,
        "outubro": 10, "novembro": 11, "dezembro": 12,
        "jan": 1, "feb": 2, "fev": 2, "mar": 3, "apr": 4, "abr": 4,
        "may": 5, "mai": 5, "jun": 6, "jul": 7, "aug": 8, "ago": 8,
        "sep": 9, "set": 9, "oct": 10, "out": 10, "nov": 11, "dec": 12, "dez": 12,
    }
    s = str(texto or "").strip().lower()
    if not s:
        return None
    m1 = re.search(r"([a-zç]{3,12})\s*(?:de\s*|/|-|\s)\s*(\d{2,4})", s)
    if m1:
        mi = nomes_map.get(m1.group(1)) or nomes_map.get(m1.group(1)[:3])
        yi = int(m1.group(2))
        ai = (2000 + yi if yi <= 50 else 1900 + yi) if yi < 100 else yi
        if mi and 1995 <= ai <= 2100 and 1 <= mi <= 12:
            return ai, mi, f"{meses_abrev[mi]}/{str(ai)[-2:]}"
    m2 = re.match(r"^(\d{4})[-/](\d{1,2})", s)
    if m2:
        ai, mi = int(m2.group(1)), int(m2.group(2))
        if 1995 <= ai <= 2100 and 1 <= mi <= 12:
            return ai, mi, f"{meses_abrev[mi]}/{str(ai)[-2:]}"
    return None


def _extrair_cod_ano_fipe(ficha: Dict[str, Any], geral: Dict[str, str]) -> Tuple[str, int]:
    cod_fipe = ""
    for k_g, v_g in (geral or {}).items():
        if "fipe" in str(k_g).lower() and "c" in str(k_g).lower():
            m_cf = re.search(r"(\d{6}-\d)", str(v_g or ""))
            if m_cf:
                cod_fipe = m_cf.group(1)
                break
    if not cod_fipe:
        for v_g in (geral or {}).values():
            m_cf = re.search(r"\b(\d{6}-\d)\b", str(v_g or ""))
            if m_cf:
                cod_fipe = m_cf.group(1)
                break
    ano_mod = 0
    m_ano = re.search(r"\b(19\d{2}|20\d{2})\b", str((geral or {}).get("Ano") or ""))
    if m_ano:
        ano_mod = int(m_ano.group(1))
    else:
        m_ano_v = re.search(r"\b(19\d{2}|20\d{2})\b", str((ficha or {}).get("veiculo") or ""))
        if m_ano_v:
            ano_mod = int(m_ano_v.group(1))
    return cod_fipe, ano_mod


def _resolver_year_id_fipe_v2(cod_fipe: str, ano_mod: int, geral: Dict[str, str]) -> str:
    if not cod_fipe:
        return ""
    dados_anos = _fipe_api_v2_get_json(f"https://fipe.parallelum.com.br/api/v2/cars/{urllib.parse.quote(cod_fipe)}/years")
    if not isinstance(dados_anos, list) or not dados_anos:
        return ""
    cands: List[Dict[str, str]] = []
    for item in dados_anos:
        if not isinstance(item, dict):
            continue
        code = str(item.get("code") or "").strip()
        name = str(item.get("name") or "").strip()
        if not code:
            continue
        if ano_mod > 0:
            if code.startswith(f"{ano_mod}-") or str(ano_mod) in name:
                cands.append({"code": code, "name": name})
        else:
            cands.append({"code": code, "name": name})
    if not cands:
        return ""
    if len(cands) == 1:
        return cands[0]["code"]
    comb_txt = _norm_busca((geral or {}).get("Combustível") or "")
    pref_suf = "-3" if "diesel" in comb_txt else ("-2" if ("etanol" in comb_txt or "alcool" in comb_txt) and "flex" not in comb_txt and "gasolina" not in comb_txt else "-1")
    for c in cands:
        if c["code"].endswith(pref_suf):
            return c["code"]
    return cands[0]["code"]


def _atualizar_fipe_historico_mensal_auto(ficha: Dict[str, Any], geral: Dict[str, str]) -> int:
    if not isinstance(ficha, dict):
        return 0
    cod_fipe, ano_mod = _extrair_cod_ano_fipe(ficha, geral)
    if not cod_fipe:
        return 0

    hist_salvo = ficha.get("_fipe_historico")
    if not (isinstance(hist_salvo, dict) and hist_salvo.get("pontos")):
        raw_direto = ficha.get("fipe_historico") or ficha.get("historico_fipe")
        if isinstance(raw_direto, list) and raw_direto:
            norm_dir = _normalizar_fipe_historico_ia(raw_direto, geral, str(ficha.get("veiculo") or ""))
            if norm_dir is not None:
                ficha["_fipe_historico"] = norm_dir
                hist_salvo = norm_dir
    if not (isinstance(hist_salvo, dict) and hist_salvo.get("pontos")):
        return 0

    pontos = list(hist_salvo.get("pontos") or [])
    if not pontos:
        return 0

    por_ym: Dict[Tuple[int, int], Dict[str, Any]] = {}
    for p in pontos:
        try:
            por_ym[(int(p["ano"]), int(p["mes"]))] = dict(p)
        except Exception:
            continue
    if not por_ym:
        return 0

    ult_ym = max(por_ym.keys())
    old_last_label = str(por_ym[ult_ym].get("label") or "")
    hoje_dt = date.today()
    hoje_ym = (hoje_dt.year, hoje_dt.month)
    if ult_ym >= hoje_ym:
        return 0

    chk_map = st.session_state.get("_fipe_auto_chk_ts")
    if not isinstance(chk_map, dict):
        chk_map = {}
    chk_key = f"{cod_fipe}_{ano_mod}_{hoje_ym[0]:04d}{hoje_ym[1]:02d}"
    agora_ts = time.time()
    if agora_ts - float(chk_map.get(chk_key) or 0.0) < 21600.0:
        return 0
    chk_map[chk_key] = agora_ts
    st.session_state["_fipe_auto_chk_ts"] = chk_map

    year_id = str(hist_salvo.get("year_id") or "").strip()
    if not year_id:
        year_id = _resolver_year_id_fipe_v2(cod_fipe, ano_mod, geral)
        if not year_id:
            return 0
        hist_salvo["year_id"] = year_id

    base_url = f"https://fipe.parallelum.com.br/api/v2/cars/{urllib.parse.quote(cod_fipe)}/years/{urllib.parse.quote(year_id)}"
    novos_pts: List[Tuple[int, int, str, float, str]] = []

    def _coletar_payload(payload: Any) -> None:
        if not isinstance(payload, dict):
            return
        ph = payload.get("priceHistory")
        if isinstance(ph, list):
            for el in ph:
                if not isinstance(el, dict):
                    continue
                pm = _parse_mes_ano_fipe_api(el.get("month"))
                val = _parse_brl(el.get("price"))
                if pm and val > 0:
                    novos_pts.append((pm[0], pm[1], pm[2], float(val), str(el.get("reference") or "")))
        pm_top = _parse_mes_ano_fipe_api(payload.get("referenceMonth"))
        val_top = _parse_brl(payload.get("price"))
        if pm_top and val_top > 0:
            novos_pts.append((pm_top[0], pm_top[1], pm_top[2], float(val_top), str(payload.get("reference") or "")))

    resp_hist = _fipe_api_v2_get_json(f"{base_url}/history")
    _coletar_payload(resp_hist)
    if not novos_pts:
        resp_cur = _fipe_api_v2_get_json(base_url)
        _coletar_payload(resp_cur)

    # Se ainda houver meses faltantes entre ult_ym e hoje_ym (ex.: app ficou fechado vários meses),
    # tenta recuperar até 6 referências mensais recentes via /references.
    cobertos_ym = set(por_ym.keys()) | {(x[0], x[1]) for x in novos_pts}
    if max(cobertos_ym) < hoje_ym:
        refs = _fipe_api_v2_get_json("https://fipe.parallelum.com.br/api/v2/references")
        if isinstance(refs, list):
            chamadas_ref = 0
            for rf in refs:
                if chamadas_ref >= 6 or not isinstance(rf, dict):
                    break
                pm_r = _parse_mes_ano_fipe_api(rf.get("month"))
                cod_r = str(rf.get("code") or "").strip()
                if not pm_r or not cod_r:
                    continue
                ym_r = (pm_r[0], pm_r[1])
                if ym_r > ult_ym and ym_r <= hoje_ym and ym_r not in cobertos_ym:
                    resp_r = _fipe_api_v2_get_json(f"{base_url}?reference={urllib.parse.quote(cod_r)}")
                    chamadas_ref += 1
                    _coletar_payload(resp_r)
                    cobertos_ym = set(por_ym.keys()) | {(x[0], x[1]) for x in novos_pts}

    qtd_novos = 0
    for ai, mi, lbl, val, ref_c in novos_pts:
        ym = (ai, mi)
        if ym not in por_ym:
            por_ym[ym] = {
                "code": ref_c,
                "ano": ai,
                "mes": mi,
                "label": lbl,
                "data": f"{ai:04d}-{mi:02d}-01",
                "valor": float(val),
            }
            qtd_novos += 1

    if qtd_novos <= 0:
        return 0

    novos_ordenados = [por_ym[k] for k in sorted(por_ym.keys())]
    novo_ult_ym = (int(novos_ordenados[-1]["ano"]), int(novos_ordenados[-1]["mes"]))
    novo_ult_lbl = str(novos_ordenados[-1]["label"])
    novo_ult_val = float(novos_ordenados[-1]["valor"])

    hist_salvo["pontos"] = novos_ordenados
    hist_salvo["ultima_atualizacao_auto"] = hoje_dt.strftime("%d/%m/%Y")
    ficha["_fipe_historico"] = hist_salvo

    if novo_ult_ym > ult_ym and isinstance(ficha.get("geral"), dict):
        ficha["geral"]["Preço"] = fmt_brl(novo_ult_val, 0)

    # Se o slider estava estendido até o último mês anterior, avança automaticamente para o novo mês
    cache_key_fipe = f"{cod_fipe}_{ano_mod or len(novos_ordenados)}"
    st_key_rng = f"fipe_hist_rng_{cache_key_fipe}"
    rng_at = st.session_state.get(st_key_rng)
    if isinstance(rng_at, (tuple, list)) and len(rng_at) == 2 and rng_at[1] == old_last_label:
        st.session_state[st_key_rng] = (rng_at[0], novo_ult_lbl)

    st.session_state["_persist_sig_local"] = ""
    st.session_state["_persist_sig_cloud"] = ""
    st.toast(
        f"Tabela FIPE atualizada automaticamente: +{qtd_novos} mês(es) — {novo_ult_lbl}: {fmt_brl(novo_ult_val, 0)}",
        icon="📈",
    )
    return qtd_novos


def _renderizar_grafico_historico_fipe(ficha: Dict[str, Any], geral: Dict[str, str]) -> None:
    cod_fipe = ""
    for k_g, v_g in geral.items():
        if "fipe" in str(k_g).lower() and "c" in str(k_g).lower():
            m_cf = re.search(r"(\d{6}-\d)", str(v_g or ""))
            if m_cf:
                cod_fipe = m_cf.group(1)
                break
    if not cod_fipe:
        for v_g in geral.values():
            m_cf = re.search(r"\b(\d{6}-\d)\b", str(v_g or ""))
            if m_cf:
                cod_fipe = m_cf.group(1)
                break

    ano_mod = 0
    ano_txt = str(geral.get("Ano") or "")
    m_ano = re.search(r"\b(19\d{2}|20\d{2})\b", ano_txt)
    if m_ano:
        ano_mod = int(m_ano.group(1))
    else:
        m_ano_v = re.search(r"\b(19\d{2}|20\d{2})\b", str(ficha.get("veiculo") or ""))
        if m_ano_v:
            ano_mod = int(m_ano_v.group(1))

    hist_salvo = ficha.get("_fipe_historico")
    if not (
        isinstance(hist_salvo, dict)
        and ("ai studio" in str(hist_salvo.get("fonte") or "").lower() or "ia" in str(hist_salvo.get("fonte") or "").lower())
        and hist_salvo.get("pontos")
    ):
        raw_direto = ficha.get("fipe_historico") or ficha.get("historico_fipe")
        if isinstance(raw_direto, list) and raw_direto:
            norm_dir = _normalizar_fipe_historico_ia(raw_direto, geral, str(ficha.get("veiculo") or ""))
            if norm_dir is not None:
                ficha["_fipe_historico"] = norm_dir
                hist_salvo = norm_dir
            else:
                hist_salvo = None
        else:
            hist_salvo = None

    pontos = list(hist_salvo.get("pontos") or []) if isinstance(hist_salvo, dict) else []
    sub_cod_ano = " · ".join(p for p in (f"CÓD. {cod_fipe}" if cod_fipe else "", str(ano_mod) if ano_mod else "") if p)

    with st.container():
        st.markdown('<span class="cg-fipe-card-host" style="display:none;"></span>', unsafe_allow_html=True)
        if not pontos:
            st.caption(
                "🤖 Histórico FIPE ainda não carregado via Tampermonkey. "
                "Clique no botão **Buscar Carro Completo** (aba Calculadora) ou **Buscar Ficha Técnica Completa** acima para puxar junto com as demais informações."
            )
            return

        labels_all = [str(p["label"]) for p in pontos]
        cache_key_fipe = f"{cod_fipe or 'ia'}_{ano_mod or len(pontos)}"
        st_key_rng = f"fipe_hist_rng_{cache_key_fipe}"
        def_ini = labels_all[0]
        def_fim = labels_all[-1]
        val_rng_at = st.session_state.get(st_key_rng)
        if not (isinstance(val_rng_at, (tuple, list)) and len(val_rng_at) == 2 and val_rng_at[0] in labels_all and val_rng_at[1] in labels_all):
            val_rng_at = (def_ini, def_fim)
            st.session_state[st_key_rng] = val_rng_at

        i_ini = labels_all.index(val_rng_at[0])
        i_fim = labels_all.index(val_rng_at[1])
        if i_ini > i_fim:
            i_ini, i_fim = i_fim, i_ini
        sub_pts = pontos[i_ini : i_fim + 1] or pontos

        xs = [p["label"] for p in sub_pts]
        ys = [float(p["valor"]) for p in sub_pts]
        y_min = min(ys)
        y_max = max(ys)
        span = max(100.0, y_max - y_min)
        pad_y = max(300.0, span * 0.34) if y_max > y_min else max(500.0, y_max * 0.05)
        y_lo = max(0.0, y_min - pad_y)
        y_hi = y_max + pad_y

        # Ticks do eixo Y em R$ formatados no padrão PT-BR (ponto nos milhares)
        passo_cand = max(100.0, (y_hi - y_lo) / 3.2)
        degrau = 10000.0
        for d in (100.0, 200.0, 250.0, 500.0, 1000.0, 2000.0, 2500.0, 5000.0, 10000.0, 20000.0):
            if passo_cand <= d:
                degrau = d
                break
        t_ini = math.ceil(y_lo / degrau) * degrau
        tick_vals: List[float] = []
        tv = t_ini
        while tv <= y_hi - degrau * 0.1 and len(tick_vals) < 6:
            tick_vals.append(tv)
            tv += degrau
        if not tick_vals:
            tick_vals = [round(y_min, 0), round(y_max, 0)] if y_max > y_min else [round(y_min, 0)]
        tick_texts = [fmt_brl(v, 0) for v in tick_vals]

        n_pts = len(sub_pts)
        c_hdr_l, c_hdr_r = st.columns([2.6, 1.4], vertical_alignment="center")
        c_hdr_l.markdown(
            f'<div style="font-size:0.80rem;color:#93C5FD;font-weight:700;letter-spacing:0.03em;">{html.escape(sub_cod_ano) if sub_cod_ano else "EVOLUÇÃO MENSAL"}</div>',
            unsafe_allow_html=True,
        )
        mostrar_todos_vals = c_hdr_r.toggle(
            "Mostrar todos os valores",
            value=(n_pts <= 20),
            key=f"tgl_fipe_todos_{cache_key_fipe}",
            help="Quando ativo em períodos longos, expande o gráfico horizontalmente com barra de rolagem para evitar sobreposição.",
        )

        # Quando "Mostrar todos" está desligado, escolhe até ~14 pontos bem distribuídos para não embolar
        idxs_visiveis = {0, n_pts - 1}
        if n_pts >= 5 and not mostrar_todos_vals:
            i_min_pt = int(ys.index(y_min))
            i_max_pt = int(ys.index(y_max))
            idxs_visiveis.add(i_min_pt)
            idxs_visiveis.add(i_max_pt)
            passo_vis = max(2, math.floor(n_pts / 12))
            for i_cand in range(passo_vis, n_pts - 1, passo_vis):
                if not any(abs(i_cand - dj) <= 1 for dj in idxs_visiveis):
                    idxs_visiveis.add(i_cand)

        textos_pts: List[str] = []
        posicoes_pts: List[str] = []
        for i_p, v_p in enumerate(ys):
            fmt_v = f"<b>{v_p:,.0f}</b>".replace(",", ".")
            textos_pts.append(fmt_v if (mostrar_todos_vals or i_p in idxs_visiveis) else "")
            if n_pts >= 3 and 0 < i_p < n_pts - 1 and ys[i_p] < ys[i_p - 1] and ys[i_p] <= ys[i_p + 1]:
                posicoes_pts.append("bottom center")
            elif n_pts >= 3 and 0 < i_p < n_pts - 1 and ys[i_p] > ys[i_p - 1] and ys[i_p] >= ys[i_p + 1]:
                posicoes_pts.append("top center")
            else:
                posicoes_pts.append("top center" if (i_p % 2 == 0 or n_pts <= 3) else "bottom center")

        usar_scroll_largura = bool(mostrar_todos_vals and n_pts > 22)
        if usar_scroll_largura:
            st.markdown('<span class="cg-fipe-scroll-host" style="display:none;"></span>', unsafe_allow_html=True)
        fig_f = go.Figure(
            data=[
                go.Scatter(
                    x=xs,
                    y=ys,
                    mode="lines+markers+text",
                    line=dict(color="#6ED3C8", width=3.0),
                    marker=dict(size=9, color="#081632", line=dict(color="#6ED3C8", width=2.4)),
                    text=textos_pts,
                    textposition=posicoes_pts,
                    textfont=dict(size=11.5, color="#F8FAFC"),
                    customdata=[fmt_brl(v, 0) for v in ys],
                    hovertemplate="<b>%{x}</b><br>FIPE: <b>%{customdata}</b><extra></extra>",
                    cliponaxis=False,
                )
            ]
        )
        layout_kw: Dict[str, Any] = dict(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=430,
            margin=dict(l=12, r=36, t=40, b=52 if (n_pts > 16 or usar_scroll_largura) else 38),
            xaxis=dict(
                showgrid=False,
                tickangle=0 if n_pts <= 14 else (-45 if usar_scroll_largura else -35),
                tickfont=dict(size=11.5, color="#94A3B8"),
                linecolor="rgba(148,163,184,0.22)",
            ),
            yaxis=dict(
                showgrid=True,
                gridcolor="rgba(148,163,184,0.12)",
                tickvals=tick_vals,
                ticktext=tick_texts,
                tickfont=dict(size=11.5, color="#94A3B8"),
                range=[y_lo, y_hi],
                automargin=True,
            ),
            showlegend=False,
            hovermode="x unified",
        )
        if usar_scroll_largura:
            layout_kw["width"] = max(1050, n_pts * 58)
        fig_f.update_layout(**layout_kw)
        st.plotly_chart(
            fig_f,
            use_container_width=(not usar_scroll_largura),
            config={
                "displaylogo": False,
                "responsive": True,
                "modeBarButtonsToRemove": ["lasso2d", "select2d"],
            },
        )

        v_ini, v_fim = ys[0], ys[-1]
        var_pct = ((v_fim - v_ini) / v_ini * 100.0) if v_ini > 0 else 0.0
        cor_var = "#4ADE80" if var_pct > 0 else ("#FB7185" if var_pct < 0 else "#94A3B8")
        sinal_var = "+" if var_pct > 0 else ""
        st.markdown(
            f'<div style="text-align:center;font-size:0.95rem;margin:2px 0 8px 0;">'
            f'<span style="color:{cor_var};font-weight:800;">{sinal_var}{var_pct:.2f}%</span> '
            f'<span style="color:#E2E8F0;">entre <b style="color:#F8FAFC;">{html.escape(xs[0])}</b> até <b style="color:#F8FAFC;">{html.escape(xs[-1])}</b></span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        if len(labels_all) >= 2:
            st.select_slider(
                "Período da Tabela FIPE",
                options=labels_all,
                value=val_rng_at,
                label_visibility="collapsed",
                key=st_key_rng,
            )

        fonte_lbl = str(hist_salvo.get("fonte") or "Google AI Studio (Tabela FIPE)")
        ult_auto = str(hist_salvo.get("ultima_atualizacao_auto") or "").strip()
        suf_auto = f" · Atualização mensal automática via API FIPE{f' (última em {ult_auto})' if ult_auto else ''}." if cod_fipe else "."
        meses_esperados = (int(pontos[-1]["ano"]) - int(pontos[0]["ano"])) * 12 + (int(pontos[-1]["mes"]) - int(pontos[0]["mes"])) + 1
        meses_faltando = max(0, meses_esperados - len(pontos))
        if meses_faltando > 0:
            st.caption(
                f"Base: {fonte_lbl} ({len(pontos)} de {meses_esperados} meses carregados de `{labels_all[0]}` até `{labels_all[-1]}` "
                f"— faltam {meses_faltando} meses; busque novamente via Tampermonkey para puxar mês a mês){suf_auto}"
            )
        else:
            st.caption(f"Base: {fonte_lbl} ({len(pontos)} meses consecutivos carregados de `{labels_all[0]}` até `{labels_all[-1]}`){suf_auto}")


def _renderizar_html_ficha_tecnica(ficha: Dict[str, Any]) -> None:
    esc = lambda v: html.escape(str(v or ""))
    veic_raw_f = str(ficha.get("veiculo") or "Veículo")
    veic_tit = esc(veic_raw_f)
    fonte_txt = esc(ficha.get("fonte") or "IA")
    dt_ref = esc(ficha.get("data_referencia") or "")
    link_f = str(ficha.get("link_fonte") or "").strip()
    geral = dict(ficha.get("geral") or {})
    if not bool(ficha.get("_link_validado")):
        _cnw_chk = _resolver_carrosnaweb_oficial(veic_raw_f, link_f, str(geral.get("Ano") or ""))
        if _cnw_chk.get("link_fonte"):
            link_f = str(_cnw_chk["link_fonte"])
            ficha["link_fonte"] = link_f
        if _cnw_chk.get("link_validado"):
            ficha["_link_validado"] = True
        if _cnw_chk.get("foto_principal") and not str(ficha.get("foto_principal") or "").strip():
            ficha["foto_principal"] = _cnw_chk["foto_principal"]
        if _cnw_chk.get("fotos") and not (ficha.get("fotos") or []):
            ficha["fotos"] = _cnw_chk["fotos"]

    nota = geral.pop("Nota do leitor", "")
    prot_ad = geral.pop("Proteção adulto", "")
    prot_in = geral.pop("Proteção infantil", "")

    def _kv_rows(dados: Dict[str, str], single: bool = False) -> str:
        if not dados:
            return '<div style="color:#64748B;font-size:0.83rem;">Informação não disponível.</div>'
        cls = "ft-kv-grid-1" if single else "ft-kv-grid"
        itens = "".join(
            f'<div class="ft-kv-row"><span class="ft-kv-lbl">{esc(k)}</span><span class="ft-kv-val">{esc(v)}</span></div>'
            for k, v in dados.items()
        )
        return f'<div class="{cls}">{itens}</div>'

    foto_p = str(ficha.get("foto_principal") or "").strip()
    if foto_p:
        img_html = (
            f'<a href="{esc(foto_p)}" target="_blank" rel="noopener noreferrer">'
            f'<img class="ft-hero-img" src="{esc(foto_p)}" alt="{veic_tit}" referrerpolicy="no-referrer" '
            f'onerror="this.style.display=\'none\';this.nextElementSibling.style.display=\'flex\';" />'
            f'<div class="ft-hero-placeholder" style="display:none;">🚗 Imagem bloqueada pelo site de origem</div></a>'
        )
    else:
        img_html = '<div class="ft-hero-placeholder">🚗<br/>Sem foto direta disponível</div>'

    ratings_rows = ""
    if nota or prot_ad or prot_in:
        r_dict = {}
        if nota:
            r_dict["⭐ Nota do leitor"] = nota
        if prot_ad:
            r_dict["🛡️ Proteção adulto"] = prot_ad
        if prot_in:
            r_dict["👶 Proteção infantil"] = prot_in
        ratings_rows = f'<div class="ft-ratings">{_kv_rows(r_dict, single=True)}</div>'

    link_html = (
        f' · <a href="{esc(link_f)}" target="_blank" rel="noopener noreferrer" style="color:#38BDF8;">Abrir fonte ↗</a>'
        if link_f else ""
    )
    with st.container(border=True):
        col_ft_esq, col_ft_dir = st.columns([1.0, 1.08], gap="medium", vertical_alignment="top")
        with col_ft_esq:
            st.markdown(
                f'<div class="ft-hero-img-wrap">'
                f'<div style="font-size:1.35rem;font-weight:800;color:#F8FAFC;line-height:1.2;">🚗 {veic_tit}</div>'
                f'<div style="font-size:0.78rem;color:#94A3B8;margin-top:-6px;">Fonte: {fonte_txt} · {dt_ref}{link_html}</div>'
                f'{img_html}{ratings_rows}'
                f'</div>',
                unsafe_allow_html=True,
            )
        with col_ft_dir:
            st.markdown(
                f'<div style="padding-bottom:10px;"><div class="ft-sec-title">📋 Resumo Geral</div>{_kv_rows(geral, single=True)}</div>',
                unsafe_allow_html=True,
            )

    secoes_principais = [
        ("⚙️ Motor", ficha.get("motor") or {}),
        ("🕹️ Transmissão", ficha.get("transmissao") or {}),
        ("🛞 Suspensão", ficha.get("suspensao") or {}),
        ("🛑 Freios", ficha.get("freios") or {}),
        ("🧭 Direção", ficha.get("direcao") or {}),
        ("⭕ Pneus", ficha.get("pneus") or {}),
        ("📐 Dimensões", ficha.get("dimensoes") or {}),
        ("💨 Aerodinâmica", ficha.get("aerodinamica") or {}),
        ("🏁 Desempenho", ficha.get("desempenho") or {}),
        ("⛽ Consumo", ficha.get("consumo") or {}),
        ("🔋 Autonomia", ficha.get("autonomia") or {}),
    ]
    for tit_s, dic_s in secoes_principais:
        if dic_s:
            st.markdown(
                f'<div class="ft-card"><div class="ft-sec-title">{tit_s}</div>{_kv_rows(dic_s)}</div>',
                unsafe_allow_html=True,
            )

    eq = ficha.get("equipamentos") or {}
    seg = eq.get("seguranca") or []
    conf = eq.get("conforto") or []
    info_t = eq.get("infotenimento") or []
    if seg or conf or info_t:
        blocos_eq = ""
        for nome_grp, lista_grp in (("Segurança", seg), ("Conforto", conf), ("Infotenimento", info_t)):
            if lista_grp:
                itens_h = "".join(
                    f'<div class="ft-eq-item"><span>{"⚠️" if it.get("tipo") == "opcional" else "✅"}</span><span>{esc(it.get("nome"))}</span></div>'
                    for it in lista_grp
                )
                blocos_eq += f'<div class="ft-eq-sub">{nome_grp}</div><div class="ft-eq-grid">{itens_h}</div>'
        blocos_eq += '<div style="font-size:0.78rem;color:#94A3B8;margin-top:10px;text-align:center;">Legenda: ✅ Equipamento de série &nbsp;&nbsp; ⚠️ Equipamento opcional</div>'
        st.markdown(
            f'<div class="ft-card"><div class="ft-sec-title">🧩 Equipamentos</div>{blocos_eq}</div>',
            unsafe_allow_html=True,
        )

    fotos = ficha.get("fotos") or []
    if fotos:
        cards_f = "".join(
            f'<a class="ft-foto-card" href="{esc(f.get("url"))}" target="_blank" rel="noopener noreferrer" title="{esc(f.get("legenda") or veic_tit)}">'
            f'<img src="{esc(f.get("url"))}" alt="{esc(f.get("legenda") or veic_tit)}" referrerpolicy="no-referrer" '
            f'onerror="this.parentElement.style.display=\'none\';" />'
            + (f'<div style="font-size:0.74rem;color:#CBD5E1;padding:4px 7px;">{esc(f.get("legenda"))}</div>' if f.get("legenda") else "")
            + '</a>'
            for f in fotos
        )
        st.markdown(
            f'<div class="ft-card"><div class="ft-sec-title">📸 Fotos</div><div class="ft-foto-grid">{cards_f}</div></div>',
            unsafe_allow_html=True,
        )


TOLL_PASS_OPCOES: Dict[str, str] = {
    "Dinheiro / Padrão": "",
    "Sem Parar": "BR_SEM_PARAR",
    "ConectCar": "BR_CONECTCAR",
    "Veloe": "BR_VELOE",
    "Move Mais": "BR_MOVE_MAIS",
    "NuTag (Nubank) / Taggy": "BR_TAGGY",
}

GOOGLE_ROUTES_COTA_MENSAL = 1000


def _caminho_cota_google() -> str:
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    except Exception:
        base_dir = "."
    return os.path.join(base_dir, ".cg_google_routes_quota.json")


def _ler_uso_cota_google() -> int:
    mes_at = datetime.now().strftime("%Y-%m")
    mem = st.session_state.get("_google_routes_quota_mem")
    if isinstance(mem, dict) and mem.get("mes") == mes_at:
        return max(0, int(mem.get("usadas") or 0))
    try:
        caminho = _caminho_cota_google()
        if os.path.isfile(caminho):
            with open(caminho, "r", encoding="utf-8") as fp:
                dados = json.load(fp)
            if isinstance(dados, dict) and dados.get("mes") == mes_at:
                usadas = max(0, int(dados.get("usadas") or 0))
                st.session_state["_google_routes_quota_mem"] = {"mes": mes_at, "usadas": usadas}
                return usadas
    except Exception:
        pass
    st.session_state["_google_routes_quota_mem"] = {"mes": mes_at, "usadas": 0}
    return 0


def _definir_uso_cota_google(usadas: int) -> None:
    mes_at = datetime.now().strftime("%Y-%m")
    val = max(0, int(usadas))
    reg = {"mes": mes_at, "usadas": val}
    st.session_state["_google_routes_quota_mem"] = reg
    try:
        with open(_caminho_cota_google(), "w", encoding="utf-8") as fp:
            json.dump(reg, fp)
    except Exception:
        pass


def _incrementar_uso_cota_google(qtd: int = 1) -> None:
    atual = _ler_uso_cota_google()
    _definir_uso_cota_google(atual + max(1, int(qtd)))


def _caminho_enderecos_usuario() -> str:
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    except Exception:
        base_dir = "."
    u_hash = str(st.session_state.get("_auth_loaded_user_hash") or "").strip()
    nome = f".cg_enderecos_usuario_{u_hash}.json" if u_hash else ".cg_enderecos_usuario.json"
    return os.path.join(base_dir, nome)


def _carregar_enderecos_usuario() -> Dict[str, List[Dict[str, str]]]:
    mem = st.session_state.get("_enderecos_usuario_cache")
    if isinstance(mem, dict) and isinstance(mem.get("favoritos"), list) and isinstance(mem.get("historico"), list):
        return mem
    dados_padrao: Dict[str, List[Dict[str, str]]] = {"favoritos": [], "historico": []}
    try:
        caminho = _caminho_enderecos_usuario()
        if os.path.isfile(caminho):
            with open(caminho, "r", encoding="utf-8") as fp:
                raw = json.load(fp)
            if isinstance(raw, dict):
                favs = [x for x in (raw.get("favoritos") or []) if isinstance(x, dict) and str(x.get("endereco") or "").strip()]
                hist = [x for x in (raw.get("historico") or []) if isinstance(x, dict) and str(x.get("endereco") or "").strip()]
                dados_padrao = {"favoritos": favs, "historico": hist[:25]}
    except Exception:
        pass
    st.session_state["_enderecos_usuario_cache"] = dados_padrao
    return dados_padrao


def _salvar_enderecos_usuario(favoritos: List[Dict[str, str]], historico: List[Dict[str, str]]) -> None:
    reg = {"favoritos": list(favoritos), "historico": list(historico[:25])}
    st.session_state["_enderecos_usuario_cache"] = reg
    try:
        with open(_caminho_enderecos_usuario(), "w", encoding="utf-8") as fp:
            json.dump(reg, fp, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _registrar_endereco_historico(endereco: str, numero: str = "") -> None:
    end_s = str(endereco or "").strip()
    num_s = str(numero or "").strip()
    if not end_s:
        return
    dados = _carregar_enderecos_usuario()
    favs = dados["favoritos"]
    hist = [
        h for h in dados["historico"]
        if not (str(h.get("endereco") or "").strip().lower() == end_s.lower() and str(h.get("numero") or "").strip().lower() == num_s.lower())
    ]
    hist.insert(0, {"endereco": end_s, "numero": num_s, "usado_em": datetime.now().strftime("%d/%m %H:%M")})
    _salvar_enderecos_usuario(favs, hist[:25])


def _salvar_favorito_endereco(apelido: str, endereco: str, numero: str = "") -> None:
    ap_s = str(apelido or "").strip()
    end_s = str(endereco or "").strip()
    num_s = str(numero or "").strip()
    if not ap_s or not end_s:
        return
    dados = _carregar_enderecos_usuario()
    favs = [f for f in dados["favoritos"] if str(f.get("apelido") or "").strip().lower() != ap_s.lower()]
    favs.append({"apelido": ap_s, "endereco": end_s, "numero": num_s})
    _salvar_enderecos_usuario(favs, dados["historico"])


def _buscar_sugestoes_com_historico(termo: str) -> List[str]:
    q = str(termo or "").strip().lower()
    if len(q) < 2:
        return []
    dados = _carregar_enderecos_usuario()
    locais: List[str] = []
    vistos = set()

    for f in dados["favoritos"]:
        ap = str(f.get("apelido") or "").strip()
        end = str(f.get("endereco") or "").strip()
        num = str(f.get("numero") or "").strip()
        if q in ap.lower() or q in end.lower():
            comb = _combinar_endereco_com_numero(end, num)
            if comb and comb.lower() not in vistos:
                vistos.add(comb.lower())
                locais.append(comb)

    for h in dados["historico"]:
        end = str(h.get("endereco") or "").strip()
        num = str(h.get("numero") or "").strip()
        if q in end.lower():
            comb = _combinar_endereco_com_numero(end, num)
            if comb and comb.lower() not in vistos:
                vistos.add(comb.lower())
                locais.append(comb)

    remotas = buscar_sugestoes_endereco(termo) if len(q) >= 3 else []
    for r in remotas:
        if r and r.lower() not in vistos:
            vistos.add(r.lower())
            locais.append(r)
    return locais[:10]


def ler_chave_google_routes() -> str:
    chave_sess = str(st.session_state.get("_google_api_key_temp") or "").strip()
    if chave_sess:
        return chave_sess
    try:
        for k in ("GOOGLE_MAPS_API_KEY", "GOOGLE_ROUTES_API_KEY"):
            val = st.secrets.get(k)
            if val and str(val).strip():
                return str(val).strip()
        for sec in ("google", "google_maps"):
            bloco = st.secrets.get(sec)
            if isinstance(bloco, dict):
                val = bloco.get("api_key") or bloco.get("maps_api_key") or bloco.get("routes_api_key")
                if val and str(val).strip():
                    return str(val).strip()
    except Exception:
        pass
    return ""


def _fmt_duracao(segundos: float) -> str:
    tot_min = max(1, int(round(float(segundos) / 60.0)))
    h, m = divmod(tot_min, 60)
    return f"{h}h {m:02d}min" if h > 0 else f"{m}min"


def _decodificar_polyline(encoded: str) -> List[Tuple[float, float]]:
    if not encoded:
        return []
    coords: List[Tuple[float, float]] = []
    index = 0
    lat = 0
    lng = 0
    n = len(encoded)
    while index < n:
        shift = 0
        result = 0
        while index < n:
            b = ord(encoded[index]) - 63
            index += 1
            result |= (b & 0x1F) << shift
            shift += 5
            if b < 0x20:
                break
        lat += ~(result >> 1) if (result & 1) else (result >> 1)

        shift = 0
        result = 0
        while index < n:
            b = ord(encoded[index]) - 63
            index += 1
            result |= (b & 0x1F) << shift
            shift += 5
            if b < 0x20:
                break
        lng += ~(result >> 1) if (result & 1) else (result >> 1)
        coords.append((lat / 1e5, lng / 1e5))
    return coords


def _parse_rotas_google_resp(data: Dict[str, Any], sem_pedagio: bool = False) -> List[Dict[str, Any]]:
    rotas: List[Dict[str, Any]] = []
    for idx, r in enumerate(data.get("routes") or []):
        dist_m = float(r.get("distanceMeters") or 0.0)
        if dist_m <= 0:
            continue
        dur_raw = str(r.get("duration") or "0s").rstrip("s")
        try:
            dur_s = float(dur_raw)
        except Exception:
            dur_s = 0.0
        desc = str(r.get("description") or "").strip() or f"Opção {idx + 1}"
        if sem_pedagio:
            desc = f"Sem pedágio · {desc}"
        poly_enc = str(((r.get("polyline") or {}).get("encodedPolyline")) or "")
        coords = _decodificar_polyline(poly_enc)
        legs = r.get("legs") or []
        paradas_coords: List[Tuple[float, float]] = []
        if len(legs) > 1:
            for lg in legs[:-1]:
                ll = ((lg.get("endLocation") or {}).get("latLng")) or {}
                if ll.get("latitude") is not None and ll.get("longitude") is not None:
                    paradas_coords.append((float(ll["latitude"]), float(ll["longitude"])))
        ep_list = (((r.get("travelAdvisory") or {}).get("tollInfo") or {}).get("estimatedPrice")) or []
        pedagio_val = 0.0
        moeda_aviso = ""
        for ep in ep_list:
            cur = str(ep.get("currencyCode") or "BRL").upper()
            u = float(ep.get("units") or 0.0)
            nanos = float(ep.get("nanos") or 0.0) / 1e9
            pedagio_val += u + nanos
            if cur != "BRL":
                moeda_aviso = cur
        if paradas_coords:
            desc = f"{desc} ({len(paradas_coords)} parada(s))"
        rotas.append(
            {
                "nome": desc,
                "km": dist_m / 1000.0,
                "duracao_s": dur_s,
                "pedagio": 0.0 if sem_pedagio else round(pedagio_val, 2),
                "moeda_aviso": moeda_aviso,
                "coords": coords,
                "paradas_coords": paradas_coords,
                "fonte": "Google Routes API",
            }
        )
    return rotas


def _chamar_google_routes(
    api_key: str,
    origem: str,
    destino: str,
    avoid_tolls: bool = False,
    toll_pass_enum: str = "",
    intermediates: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    url = "https://routes.googleapis.com/directions/v2:computeRoutes"
    inter_limpos = [p.strip() for p in (intermediates or []) if p and p.strip()]
    route_modifiers: Dict[str, Any] = {
        "avoidTolls": bool(avoid_tolls),
        "vehicleInfo": {"emissionType": "GASOLINE"},
    }
    if toll_pass_enum and not avoid_tolls:
        route_modifiers["tollPasses"] = [toll_pass_enum]
    payload: Dict[str, Any] = {
        "origin": {"address": origem},
        "destination": {"address": destino},
        "travelMode": "DRIVE",
        "routingPreference": "TRAFFIC_AWARE",
        "computeAlternativeRoutes": not bool(inter_limpos),
        "languageCode": "pt-BR",
        "units": "METRIC",
        "extraComputations": ["TOLLS"],
        "routeModifiers": route_modifiers,
    }
    if inter_limpos:
        payload["intermediates"] = [{"address": p} for p in inter_limpos]
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": api_key,
            "X-Goog-FieldMask": "routes.description,routes.duration,routes.distanceMeters,routes.polyline.encodedPolyline,routes.travelAdvisory.tollInfo,routes.legs.endLocation",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15.0) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        _incrementar_uso_cota_google(1)
    except urllib.error.HTTPError as exc:
        detalhe = ""
        try:
            err_json = json.loads(exc.read().decode("utf-8", errors="ignore"))
            detalhe = str((err_json.get("error") or {}).get("message") or "")
        except Exception:
            pass
        raise RuntimeError(f"Google Routes API (HTTP {exc.code}): {detalhe or exc.reason}") from exc
    return _parse_rotas_google_resp(raw, sem_pedagio=avoid_tolls)


def buscar_rotas_google(
    api_key: str,
    origem: str,
    destino: str,
    comparar_sem_pedagio: bool = True,
    toll_pass_enum: str = "",
    intermediates: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    rotas = _chamar_google_routes(
        api_key,
        origem,
        destino,
        avoid_tolls=False,
        toll_pass_enum=toll_pass_enum,
        intermediates=intermediates,
    )
    if comparar_sem_pedagio and any((r.get("pedagio") or 0.0) > 0 for r in rotas):
        try:
            rotas_sp = _chamar_google_routes(
                api_key,
                origem,
                destino,
                avoid_tolls=True,
                toll_pass_enum="",
                intermediates=intermediates,
            )
            vistas = {(round(r["km"], 1), r["nome"].lower()) for r in rotas}
            for rs in rotas_sp:
                sig = (round(rs["km"], 1), rs["nome"].replace("Sem pedágio · ", "").lower())
                if sig not in vistas:
                    rotas.append(rs)
                    vistas.add(sig)
        except Exception:
            pass
    return rotas[:5]


def _geocodificar_nominatim(endereco: str) -> Optional[Tuple[float, float, str]]:
    for extra in ("&countrycodes=br", ""):
        q = urllib.parse.quote(endereco.strip())
        url = f"https://nominatim.openstreetmap.org/search?q={q}&format=jsonv2&limit=1{extra}"
        req = urllib.request.Request(url, headers={"User-Agent": "CalculadoraKmCarroStreamlit/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=10.0) as resp:
                dados = json.loads(resp.read().decode("utf-8"))
                if isinstance(dados, list) and dados:
                    it = dados[0]
                    return float(it["lat"]), float(it["lon"]), str(it.get("display_name") or endereco)
        except Exception:
            continue
    return None


def buscar_rotas_osrm(
    origem: str,
    destino: str,
    intermediates: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    inter_limpos = [p.strip() for p in (intermediates or []) if p and p.strip()]
    nomes_pts = [origem] + inter_limpos + [destino]
    pts_geo: List[Tuple[float, float, str]] = []
    for idx_p, end_p in enumerate(nomes_pts):
        pg = _geocodificar_nominatim(end_p)
        if not pg:
            raise RuntimeError(f"Não foi possível localizar o ponto {idx_p + 1}: '{end_p}'.")
        pts_geo.append(pg)

    coords_url = ";".join(f"{lon},{lat}" for lat, lon, _ in pts_geo)
    usa_alt = "true" if len(pts_geo) == 2 else "false"
    url = (
        f"https://router.project-osrm.org/route/v1/driving/"
        f"{coords_url}?alternatives={usa_alt}&overview=full&geometries=geojson&steps=false"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "CalculadoraKmCarroStreamlit/1.0"})
    with urllib.request.urlopen(req, timeout=12.0) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if data.get("code") != "Ok" or not data.get("routes"):
        raise RuntimeError("Nenhuma rota encontrada entre esses pontos.")

    paradas_coords = [(lat, lon) for lat, lon, _ in pts_geo[1:-1]]
    rotas: List[Dict[str, Any]] = []
    for idx, r in enumerate(data["routes"][:4]):
        dist_km = float(r.get("distance") or 0.0) / 1000.0
        dur_s = float(r.get("duration") or 0.0)
        geom = (r.get("geometry") or {}).get("coordinates") or []
        coords = [(float(pt[1]), float(pt[0])) for pt in geom if len(pt) >= 2]
        resumo = str(r.get("legs", [{}])[0].get("summary") or "").strip() if r.get("legs") else ""
        nome = f"Rota {idx + 1} · via {resumo}" if resumo else f"Rota {idx + 1}"
        if paradas_coords:
            nome = f"{nome} ({len(paradas_coords)} parada(s))"
        rotas.append(
            {
                "nome": nome,
                "km": dist_km,
                "duracao_s": dur_s,
                "pedagio": None,
                "moeda_aviso": "",
                "coords": coords,
                "paradas_coords": paradas_coords,
                "fonte": "OSRM (gratuito)",
            }
        )
    return rotas


def _extrair_numero_casa(texto: str) -> str:
    s = str(texto or "").strip()
    if not s:
        return ""
    m_pref = re.search(r"(?:,\s*|\s+)(?:n[º°.]?|num(?:ero)?)\s*(\d{1,5}[a-zA-Z]?)\b", s, re.I)
    if m_pref:
        return m_pref.group(1).strip()
    m_virg = re.search(r",\s*(\d{1,5}[a-zA-Z]?)(?:\s*,|\s*$|\s+-)", s)
    if m_virg:
        return m_virg.group(1).strip()
    m_fim = re.search(r"\b(?:rua|r\.|av|avenida|al\.|alameda|trav|travessa|estr|estrada|rod|rodovia|pça|praca|praça|largo|via)\b[^,\d]*\s+(\d{1,5}[a-zA-Z]?)(?:\s*,|\s*$)", s, re.I)
    if m_fim:
        return m_fim.group(1).strip()
    return ""


def _combinar_endereco_com_numero(endereco: str, numero: str) -> str:
    end = str(endereco or "").strip()
    num = str(numero or "").strip()
    if not end or not num:
        return end
    if re.search(rf"(?:^|[\s,]){re.escape(num)}(?:[\s,]|$)", end, re.I):
        return end
    if "," in end:
        prim, resto = end.split(",", 1)
        return f"{prim.strip()}, {num}, {resto.strip()}"
    return f"{end}, {num}"


@st.cache_data(ttl=1800, show_spinner=False)
def buscar_sugestoes_endereco(termo: str) -> List[str]:
    q_limpo = str(termo or "").strip()
    if len(q_limpo) < 3:
        return []
    num_digitado = _extrair_numero_casa(q_limpo)
    q_enc = urllib.parse.quote_plus(q_limpo)
    urls = [
        f"https://photon.komoot.io/api/?q={q_enc}&limit=6&countrycode=BR&lat=-14.235&lon=-51.925",
        f"https://photon.komoot.io/api/?q={q_enc}&limit=6&lat=-14.235&lon=-51.925",
    ]
    data: Optional[Dict[str, Any]] = None
    for url in urls:
        req = urllib.request.Request(url, headers={"User-Agent": "CalculadoraKmCarroStreamlit/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=4.5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if isinstance(data, dict) and data.get("features"):
                    break
        except Exception:
            continue

    re_logradouro = re.compile(
        r"^(rua|r\.|av|avenida|al\.|alameda|trav|travessa|estr|estrada|rod|rodovia|pça|praca|praça|largo|via)\b",
        re.I,
    )
    sugestoes_prior: List[str] = []
    sugestoes: List[str] = []
    vistos = set()
    for feat in (data or {}).get("features") or []:
        props = feat.get("properties") or {}
        nome = str(props.get("name") or "").strip()
        rua = str(props.get("street") or "").strip()
        num = str(props.get("housenumber") or "").strip()
        bairro = str(props.get("district") or "").strip()
        cidade = str(props.get("city") or props.get("county") or "").strip()
        estado = str(props.get("state") or "").strip()
        tipo = str(props.get("type") or "").strip()

        partes: List[str] = []
        if nome:
            partes.append(nome)
        if rua and rua.lower() != nome.lower():
            partes.append(f"{rua}, {num}" if num else rua)
        if bairro and bairro.lower() not in (nome.lower(), cidade.lower()):
            partes.append(bairro)
        if cidade and cidade.lower() != nome.lower():
            partes.append(f"{cidade} - {estado}" if estado else cidade)
        elif estado and tipo == "city":
            partes.append(estado)
        elif estado and estado.lower() not in nome.lower():
            partes.append(estado)

        texto = ", ".join(p for p in partes if p)
        if not texto:
            continue

        # Preserva o número digitado pelo usuário quando o OpenStreetMap não tem o número exato
        eh_logradouro = bool(rua or re_logradouro.search(nome))
        injetou_num = False
        if num_digitado and not num and eh_logradouro:
            texto_com_num = _combinar_endereco_com_numero(texto, num_digitado)
            if texto_com_num.lower() not in vistos:
                vistos.add(texto_com_num.lower())
                sugestoes_prior.append(texto_com_num)
                injetou_num = True

        if not injetou_num and texto.lower() not in vistos:
            vistos.add(texto.lower())
            sugestoes.append(texto)

    return sugestoes_prior + sugestoes


def _mercator_y(lat: float) -> float:
    lat_c = max(-85.0511, min(85.0511, float(lat)))
    rad = math.radians(lat_c)
    return math.log(math.tan(math.pi / 4.0 + rad / 2.0))


def _calcular_zoom_fit(
    lats: List[float],
    lons: List[float],
    largura_px: float,
    altura_px: float,
    tile_px: float,
) -> float:
    if not lats or not lons:
        return 4.0
    lat_min, lat_max = min(lats), max(lats)
    lon_min, lon_max = min(lons), max(lons)
    lat_frac = max(abs(_mercator_y(lat_max) - _mercator_y(lat_min)) / (2.0 * math.pi), 1e-5)
    lon_frac = max(abs(lon_max - lon_min) / 360.0, 1e-5)
    z_lat = math.log2((altura_px * 0.72) / (tile_px * lat_frac))
    z_lon = math.log2((largura_px * 0.76) / (tile_px * lon_frac))
    return max(3.5, min(14.5, min(z_lat, z_lon)))


def construir_mapa_rotas(
    rotas: List[Dict[str, Any]],
    idx_sel: int,
    fator_iv: float = 1.0,
) -> go.Figure:
    usa_scattermap = hasattr(go, "Scattermap")
    scatter_cls = go.Scattermap if usa_scattermap else go.Scattermapbox
    layout_key = "map" if usa_scattermap else "mapbox"
    tile_px = 512.0 if usa_scattermap else 256.0
    altura_mapa = 480

    fig = go.Figure()
    all_lats: List[float] = []
    all_lons: List[float] = []

    # Desenha primeiro as alternativas e depois a rota selecionada por cima
    ordem = [i for i in range(len(rotas)) if i != idx_sel] + ([idx_sel] if 0 <= idx_sel < len(rotas) else [])
    for i in ordem:
        r = rotas[i]
        coords = r.get("coords") or []
        if not coords:
            continue
        lats = [c[0] for c in coords]
        lons = [c[1] for c in coords]
        all_lats.extend(lats)
        all_lons.extend(lons)
        eh_sel = i == idx_sel
        cor = "#38BDF8" if eh_sel else "rgba(148, 163, 184, 0.78)"
        larg = 6.5 if eh_sel else 4.0
        km_ex = r["km"] * fator_iv
        dur_ex = _fmt_duracao(r["duracao_s"] * fator_iv)
        ped_txt = fmt_brl(r["pedagio"] * fator_iv, 2) if r.get("pedagio") is not None else "Manual"

        # Linha suave do percurso completo
        fig.add_trace(
            scatter_cls(
                lat=lats,
                lon=lons,
                mode="lines",
                name=f"{r['nome']} ({fmt_num(km_ex, 1)} km)",
                line=dict(color=cor, width=larg),
                hoverinfo="skip",
            )
        )

        # Pontos discretos ao longo da rota para hover preciso e clique fácil no mapa
        passo = max(1, len(coords) // 65)
        idxs_pt = list(range(0, len(coords), passo))
        if (len(coords) - 1) not in idxs_pt:
            idxs_pt.append(len(coords) - 1)
        pts_lat = [coords[k][0] for k in idxs_pt]
        pts_lon = [coords[k][1] for k in idxs_pt]
        fig.add_trace(
            scatter_cls(
                lat=pts_lat,
                lon=pts_lon,
                mode="markers",
                name=r["nome"],
                showlegend=False,
                marker=dict(size=12 if eh_sel else 10, color=cor, opacity=0.02),
                customdata=[i] * len(pts_lat),
                hovertemplate=(
                    f"<b>{html.escape(r['nome'])}</b><br>"
                    f"Distância: <b>{fmt_num(km_ex, 1)} km</b><br>"
                    f"Tempo: <b>{dur_ex}</b><br>"
                    f"Pedágio: <b>{ped_txt}</b><br>"
                    f"<i>Clique para selecionar esta rota</i><extra></extra>"
                ),
            )
        )

    if 0 <= idx_sel < len(rotas) and rotas[idx_sel].get("coords"):
        c_sel = rotas[idx_sel]["coords"]
        fig.add_trace(
            scatter_cls(
                lat=[c_sel[0][0]],
                lon=[c_sel[0][1]],
                mode="markers",
                name="Origem",
                marker=dict(size=14, color="#22C55E"),
                hovertemplate="<b>Origem</b><extra></extra>",
            )
        )
        paradas_sel = rotas[idx_sel].get("paradas_coords") or []
        if paradas_sel:
            fig.add_trace(
                scatter_cls(
                    lat=[p[0] for p in paradas_sel],
                    lon=[p[1] for p in paradas_sel],
                    mode="markers",
                    name="Paradas",
                    marker=dict(size=12, color="#FBBF24"),
                    text=[f"Parada {idx_p + 1}" for idx_p in range(len(paradas_sel))],
                    hovertemplate="<b>%{text}</b><extra></extra>",
                )
            )
        fig.add_trace(
            scatter_cls(
                lat=[c_sel[-1][0]],
                lon=[c_sel[-1][1]],
                mode="markers",
                name="Destino final",
                marker=dict(size=14, color="#EF4444"),
                hovertemplate="<b>Destino final</b><extra></extra>",
            )
        )

    if all_lats and all_lons:
        lat_c = (min(all_lats) + max(all_lats)) / 2.0
        lon_c = (min(all_lons) + max(all_lons)) / 2.0
        zoom = _calcular_zoom_fit(all_lats, all_lons, largura_px=960.0, altura_px=float(altura_mapa), tile_px=tile_px)
    else:
        lat_c, lon_c, zoom = -14.235, -51.925, 4.0

    map_cfg = dict(
        style="open-street-map",
        center=dict(lat=lat_c, lon=lon_c),
        zoom=zoom,
    )
    fig.update_layout(
        **{layout_key: map_cfg},
        template="plotly_dark",
        paper_bgcolor="rgba(10, 21, 46, 0.72)",
        clickmode="event+select",
        margin=dict(l=0, r=0, t=8, b=0),
        height=altura_mapa,
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.01,
            xanchor="left",
            x=0,
            bgcolor="rgba(9, 20, 44, 0.85)",
        ),
    )
    return fig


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
# 3.5. AUTENTICAÇÃO (GOOGLE SSO NATIVO + E-MAIL/SENHA NO GITHUB PRIVADO / SMTP)
# ==============================================================================
COOKIE_EMAIL_AUTH_NAME = "ckm_email_auth"
GITHUB_ARQ_USUARIOS_PADRAO = "usuarios_auth.json"


@st.cache_resource
def _auth_mem_store() -> Dict[str, Any]:
    return {"codigos": {}, "fallback_secret": secrets.token_urlsafe(32)}


def _auth_ler_secret_flex(chave: str, default: Any = None) -> Any:
    try:
        if chave in st.secrets:
            val = st.secrets[chave]
            if val not in (None, ""):
                return val
    except Exception:
        pass
    chave_low = chave.lower()
    for sec, aliases in (
        ("smtp", (chave, chave_low, chave_low.replace("smtp_", ""))),
        ("auth", (chave, chave_low)),
    ):
        try:
            bloco = st.secrets.get(sec)
            if isinstance(bloco, dict) or hasattr(bloco, "get"):
                for al in aliases:
                    v = bloco.get(al)
                    if v not in (None, ""):
                        return v
        except Exception:
            pass
    env_v = os.environ.get(chave)
    return env_v if env_v not in (None, "") else default


def _auth_google_configurado() -> bool:
    if not (hasattr(st, "login") and hasattr(st, "user") and hasattr(st, "logout")):
        return False
    try:
        bloco = st.secrets.get("auth")
        if bloco is None:
            return False
        obrigatorios = ("client_id", "client_secret", "redirect_uri", "cookie_secret", "server_metadata_url")
        return all(bool(str(bloco.get(k) or "").strip()) for k in obrigatorios)
    except Exception:
        return False


def _auth_smtp_configurado() -> bool:
    return bool(
        str(_auth_ler_secret_flex("SMTP_HOST", "") or "").strip()
        and str(_auth_ler_secret_flex("SMTP_USER", "") or "").strip()
        and str(_auth_ler_secret_flex("SMTP_PASS", "") or "").strip()
    )


def _auth_secrets_faltando_email() -> List[str]:
    faltando: List[str] = []
    if not str(_auth_ler_secret_flex("SMTP_HOST", "") or "").strip():
        faltando.append("SMTP_HOST")
    if not str(_auth_ler_secret_flex("SMTP_USER", "") or "").strip():
        faltando.append("SMTP_USER")
    if not str(_auth_ler_secret_flex("SMTP_PASS", "") or "").strip():
        faltando.append("SMTP_PASS")
    return faltando


def _auth_cookie_secret() -> str:
    s = str(_auth_ler_secret_flex("cookie_secret", "") or _auth_ler_secret_flex("AUTH_COOKIE_SECRET", "") or "").strip()
    if s:
        return s
    gh_tok = _ler_secret_texto("AUTH_GITHUB_TOKEN") or _ler_secret_texto("GITHUB_TOKEN") or _ler_secret_texto("GH_TOKEN")
    if gh_tok:
        return hashlib.sha256(f"ckm_cookie_v1:{gh_tok}".encode("utf-8")).hexdigest()
    return str(_auth_mem_store().get("fallback_secret") or "ckm-local-secret")


def _auth_user_hash(email: str) -> str:
    return hashlib.sha256(str(email or "").strip().lower().encode("utf-8")).hexdigest()[:16]


def _auth_hash_texto(texto: str, salt_hex: Optional[str] = None) -> Tuple[str, str]:
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", texto.encode("utf-8"), salt, 100_000)
    return salt.hex(), dk.hex()


def _auth_verificar_texto(texto: str, salt_hex: str, hash_salvo: str) -> bool:
    if not salt_hex or not hash_salvo:
        return False
    _, novo = _auth_hash_texto(texto, salt_hex)
    return hmac.compare_digest(novo, hash_salvo)


def _auth_armazenar_codigo(finalidade: str, email: str, codigo: str, ttl_seg: int = 900) -> None:
    store = _auth_mem_store().setdefault("codigos", {})
    agora = time.time()
    for k in [k for k, v in store.items() if not isinstance(v, dict) or agora > float(v.get("exp", 0.0) or 0.0)]:
        store.pop(k, None)
    salt_h, hash_h = _auth_hash_texto(codigo)
    store[(finalidade, email.strip().lower())] = {
        "salt": salt_h, "hash": hash_h, "exp": agora + ttl_seg, "tentativas": 0, "enviado_em": agora,
    }


def _auth_obter_codigo(finalidade: str, email: str) -> Optional[Dict[str, Any]]:
    return _auth_mem_store().setdefault("codigos", {}).get((finalidade, email.strip().lower()))


def _auth_remover_codigo(finalidade: str, email: str) -> None:
    _auth_mem_store().setdefault("codigos", {}).pop((finalidade, email.strip().lower()), None)


def _auth_enviar_email_codigo(email_dest: str, codigo: str, finalidade: str = "recuperacao", minutos: int = 15) -> None:
    import smtplib
    from email.message import EmailMessage

    host = str(_auth_ler_secret_flex("SMTP_HOST", "") or "").strip()
    port_raw = _auth_ler_secret_flex("SMTP_PORT", 587)
    try:
        port = int(port_raw) if port_raw not in (None, "") else 587
    except Exception:
        port = 587
    user = str(_auth_ler_secret_flex("SMTP_USER", "") or "").strip()
    pwd = str(_auth_ler_secret_flex("SMTP_PASS", "") or "").strip()
    if "gmail" in host.lower():
        pwd = "".join(pwd.split())
    remetente = str(_auth_ler_secret_flex("SMTP_FROM", "") or user).strip()
    ssl_cfg = _auth_ler_secret_flex("SMTP_USE_SSL", None)
    usar_ssl = (port == 465) if ssl_cfg is None else str(ssl_cfg).strip().lower() in ("1", "true", "sim", "yes")

    if finalidade == "cadastro":
        assunto = "Calculadora do Km Rodado — Código para confirmar seu e-mail"
        acao_txt = "a criação da sua conta na Calculadora do Km Rodado"
    else:
        assunto = "Calculadora do Km Rodado — Código para recuperação de senha"
        acao_txt = "a redefinição de senha da sua conta na Calculadora do Km Rodado"

    msg = EmailMessage()
    msg["Subject"] = assunto
    msg["From"] = remetente
    msg["To"] = email_dest
    msg.set_content(
        "Olá,\n\n"
        f"Você solicitou {acao_txt}.\n\n"
        f"Seu código de verificação é: {codigo}\n\n"
        f"Este código expira em {minutos} minutos.\n"
        "Se você não fez esta solicitação, ignore este e-mail com segurança.\n"
    )
    if usar_ssl:
        with smtplib.SMTP_SSL(host, port, timeout=20) as srv:
            srv.login(user, pwd)
            srv.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=20) as srv:
            srv.ehlo()
            srv.starttls()
            srv.ehlo()
            srv.login(user, pwd)
            srv.send_message(msg)


def _auth_gerar_token_cookie(email: str, nome: str = "", ttl_dias: int = 30) -> str:
    payload = {"e": email.strip().lower(), "n": str(nome or "").strip(), "exp": int(time.time()) + ttl_dias * 86400}
    raw_b64 = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8")).decode("ascii").rstrip("=")
    sig = hmac.new(_auth_cookie_secret().encode("utf-8"), raw_b64.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{raw_b64}.{sig}"


def _auth_validar_token_cookie(token: str) -> Optional[Dict[str, str]]:
    try:
        tok = str(token or "").strip()
        if "." not in tok:
            return None
        raw_b64, sig_in = tok.rsplit(".", 1)
        sig_esp = hmac.new(_auth_cookie_secret().encode("utf-8"), raw_b64.encode("ascii"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig_in, sig_esp):
            return None
        pad = raw_b64 + "=" * (-len(raw_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(pad.encode("ascii")).decode("utf-8"))
        email = str(payload.get("e") or "").strip().lower()
        exp = float(payload.get("exp") or 0)
        if not email or exp <= time.time():
            return None
        return {"email": email, "nome": str(payload.get("n") or "").strip()}
    except Exception:
        return None


def _auth_ler_cookie_email() -> Optional[str]:
    try:
        val = st.context.cookies.get(COOKIE_EMAIL_AUTH_NAME)
        return str(val).strip() if val and str(val).strip() else None
    except Exception:
        return None


def _auth_sincronizar_cookie_js() -> None:
    op = st.session_state.pop("_auth_cookie_op", None)
    if not op:
        return
    acao, valor = op[0], (op[1] if len(op) > 1 else "")
    nome_j = json.dumps(COOKIE_EMAIL_AUTH_NAME)
    val_j = json.dumps(str(valor or ""))
    if acao == "set" and valor:
        js = (
            f"<script>(function(){{var n={nome_j},v=encodeURIComponent({val_j});"
            "var s=(window.location.protocol==='https:')?'; Secure':'';"
            "var c=n+'='+v+'; max-age=2592000; path=/; SameSite=Lax'+s;"
            "try{document.cookie=c;}catch(e){}try{window.parent.document.cookie=c;}catch(e){}})();</script>"
        )
    else:
        js = (
            f"<script>(function(){{var n={nome_j};"
            "var s=(window.location.protocol==='https:')?'; Secure':'';"
            "var c=n+'=; max-age=0; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/; SameSite=Lax'+s;"
            "try{document.cookie=c;}catch(e){}try{window.parent.document.cookie=c;}catch(e){}})();</script>"
        )
    components.html(js, height=0)


def _auth_ler_cfg_github() -> Dict[str, str]:
    base = _ler_config_github_persist()
    return {
        "token": _ler_secret_texto("AUTH_GITHUB_TOKEN") or base["token"],
        "repo": _ler_secret_texto("AUTH_GITHUB_REPO") or base["repo"],
        "branch": _ler_secret_texto("AUTH_GITHUB_BRANCH") or base["branch"],
        "path": _ler_secret_texto("AUTH_GITHUB_PATH") or GITHUB_ARQ_USUARIOS_PADRAO,
    }


def _auth_caminho_usuarios_local() -> str:
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    except Exception:
        base_dir = "."
    return os.path.join(base_dir, ".cg_usuarios_auth.json")


def _auth_carregar_usuarios(forcar: bool = False) -> Dict[str, Dict[str, Any]]:
    agora = time.time()
    cache_u = st.session_state.get("_auth_users_cache")
    cache_ts = float(st.session_state.get("_auth_users_cache_ts") or 0.0)
    if not forcar and isinstance(cache_u, dict) and (agora - cache_ts) < 30.0:
        return cache_u

    cfg_gh = _auth_ler_cfg_github()
    usuarios: Optional[Dict[str, Dict[str, Any]]] = None
    if cfg_gh["token"]:
        q_path = urllib.parse.quote(cfg_gh["path"], safe="/")
        q_br = urllib.parse.quote(cfg_gh["branch"], safe="")
        st_code, resp = _gh_api_request("GET", f"/repos/{cfg_gh['repo']}/contents/{q_path}?ref={q_br}", cfg_gh["token"])
        if st_code == 200 and isinstance(resp, dict):
            st.session_state["_auth_users_gh_sha"] = str(resp.get("sha") or "")
            b64_c = str(resp.get("content") or "").replace("\n", "")
            if b64_c:
                try:
                    raw = json.loads(base64.b64decode(b64_c).decode("utf-8"))
                    if isinstance(raw, dict):
                        u_sub = raw.get("usuarios") if isinstance(raw.get("usuarios"), dict) else raw
                        usuarios = {str(k).strip().lower(): v for k, v in u_sub.items() if isinstance(v, dict)}
                except Exception:
                    pass
    if usuarios is None:
        usuarios = {}
        try:
            cam = _auth_caminho_usuarios_local()
            if os.path.isfile(cam):
                with open(cam, "r", encoding="utf-8") as fp:
                    raw_l = json.load(fp)
                if isinstance(raw_l, dict):
                    u_sub_l = raw_l.get("usuarios") if isinstance(raw_l.get("usuarios"), dict) else raw_l
                    usuarios = {str(k).strip().lower(): v for k, v in u_sub_l.items() if isinstance(v, dict)}
        except Exception:
            pass
    st.session_state["_auth_users_cache"] = usuarios
    st.session_state["_auth_users_cache_ts"] = agora
    return usuarios


def _auth_salvar_usuarios(usuarios: Dict[str, Dict[str, Any]]) -> Tuple[bool, str]:
    pacote = {"versao": 1, "atualizado_em": datetime.now().isoformat(timespec="seconds"), "usuarios": usuarios}
    try:
        with open(_auth_caminho_usuarios_local(), "w", encoding="utf-8") as fp:
            json.dump(pacote, fp, ensure_ascii=False, indent=2)
    except Exception:
        pass
    st.session_state["_auth_users_cache"] = dict(usuarios)
    st.session_state["_auth_users_cache_ts"] = time.time()

    cfg_gh = _auth_ler_cfg_github()
    if not cfg_gh["token"]:
        return True, ""
    if not _gh_garantir_branch(cfg_gh):
        return False, f"Não foi possível acessar o branch '{cfg_gh['branch']}' no repositório {cfg_gh['repo']}."
    q_path = urllib.parse.quote(cfg_gh["path"], safe="/")
    q_br = urllib.parse.quote(cfg_gh["branch"], safe="")
    conteudo_b64 = base64.b64encode(json.dumps(pacote, ensure_ascii=False, indent=2).encode("utf-8")).decode("ascii")
    for tent in range(2):
        sha_at = str(st.session_state.get("_auth_users_gh_sha") or "")
        if not sha_at or tent > 0:
            st_g, info_g = _gh_api_request("GET", f"/repos/{cfg_gh['repo']}/contents/{q_path}?ref={q_br}", cfg_gh["token"])
            sha_at = str(info_g.get("sha") or "") if (st_g == 200 and isinstance(info_g, dict)) else ""
        body: Dict[str, Any] = {"message": "chore(auth): atualiza usuarios cadastrados", "content": conteudo_b64, "branch": cfg_gh["branch"]}
        if sha_at:
            body["sha"] = sha_at
        st_p, resp_p = _gh_api_request("PUT", f"/repos/{cfg_gh['repo']}/contents/{q_path}", cfg_gh["token"], body)
        if st_p in (200, 201) and isinstance(resp_p, dict):
            novo_sha = str(((resp_p.get("content") or {}).get("sha")) or "")
            if novo_sha:
                st.session_state["_auth_users_gh_sha"] = novo_sha
            return True, ""
        if st_p != 409:
            return False, str((resp_p or {}).get("message") or f"HTTP {st_p}")
    return False, "Conflito ao salvar usuários no GitHub."


def _auth_limpar_estado_usuario() -> None:
    for k in (
        "cfg", "df_manut", "df_agenda", "wseq", "_enderecos_usuario_cache",
        "_persist_gh_sha", "_persist_sig_local", "_persist_sig_cloud",
        "_persist_ultimo_salvo", "_persist_ultimo_cloud", "_persist_erro_cloud",
        "_persist_origem_carga", "_persist_ultimo_ts_cloud", "_undo_stack",
        "_ultimo_bkp_carro", "_auth_loaded_user_hash",
    ):
        st.session_state.pop(k, None)


def _auth_iniciar_sessao_email(email: str, nome: str = "") -> None:
    em = email.strip().lower()
    st.session_state["_auth_user_email_sess"] = {"email": em, "nome": str(nome or "").strip(), "provedor": "email", "user_hash": _auth_user_hash(em)}
    st.session_state["_auth_just_logged_out"] = False
    st.session_state["_auth_cookie_op"] = ("set", _auth_gerar_token_cookie(em, nome))
    _auth_limpar_estado_usuario()


def _auth_obter_usuario_ativo() -> Optional[Dict[str, str]]:
    sess_em = st.session_state.get("_auth_user_email_sess")
    if isinstance(sess_em, dict) and sess_em.get("email"):
        return sess_em
    if _auth_google_configurado():
        try:
            if bool(getattr(st.user, "is_logged_in", False)):
                em_g = str(getattr(st.user, "email", "") or "").strip().lower()
                if em_g:
                    nm_g = str(getattr(st.user, "name", "") or "").strip()
                    return {"email": em_g, "nome": nm_g, "provedor": "google", "user_hash": _auth_user_hash(em_g)}
        except Exception:
            pass
    if not st.session_state.get("_auth_just_logged_out"):
        tok = _auth_ler_cookie_email()
        if tok:
            val = _auth_validar_token_cookie(tok)
            if val and val.get("email"):
                em_c = val["email"]
                info = {"email": em_c, "nome": val.get("nome", ""), "provedor": "email", "user_hash": _auth_user_hash(em_c)}
                st.session_state["_auth_user_email_sess"] = info
                return info
    return None


def _auth_fazer_logout(usr_atual: Optional[Dict[str, str]]) -> None:
    eh_google = bool(usr_atual and usr_atual.get("provedor") == "google")
    st.session_state.pop("_auth_user_email_sess", None)
    st.session_state["_auth_just_logged_out"] = True
    st.session_state["_auth_cookie_op"] = ("clear", "")
    _auth_limpar_estado_usuario()
    if eh_google and _auth_google_configurado():
        st.logout()
    st.rerun()


def _renderizar_tela_login() -> None:
    _auth_sincronizar_cookie_js()
    google_ok = _auth_google_configurado()
    faltando_smtp = _auth_secrets_faltando_email()
    gh_auth_ok = bool(_auth_ler_cfg_github()["token"])

    st.markdown(
        """
        <div class="cg-login-hero">
            <div class="cg-login-hero-icon">🚗</div>
            <h1 class="cg-login-hero-title">Calculadora do Km Rodado</h1>
            <p class="cg-login-hero-sub">
                Calcule combustível, manutenção, pedágios e agenda de revisões com seus dados salvos por conta.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, col_centro, _ = st.columns([0.9, 1.45, 0.9])
    with col_centro:
        st.markdown("<span class='cg-login-card-host' style='display:none;'></span>", unsafe_allow_html=True)

        if google_ok:
            st.markdown("<span class='cg-btn-google-host' style='display:none;'></span>", unsafe_allow_html=True)
            st.button("Entrar com Google (SSO)", use_container_width=True, key="btn_login_google_sso", on_click=st.login)
            st.write("")
        else:
            st.info(
                "🔐 **Google SSO:** adicione a seção `[auth]` nos **Secrets** do Streamlit Cloud "
                "(`client_id`, `client_secret`, `redirect_uri`, `cookie_secret`, `server_metadata_url`) para ativar o botão do Google."
            )

        if not gh_auth_ok:
            st.caption("ℹ️ Sem `GITHUB_TOKEN` nos Secrets, contas de e-mail ficam salvas apenas localmente nesta instância.")

        aba_entrar, aba_criar, aba_recuperar = st.tabs(["🔑 Entrar", "🆕 Criar Conta", "📧 Recuperar Senha"])

        with aba_entrar:
            with st.form("ckm_form_login_email"):
                email_in = st.text_input("E-mail", placeholder="seu@email.com").strip().lower()
                senha_in = st.text_input("Senha", type="password", placeholder="Sua senha")
                enviar_login = st.form_submit_button("Entrar com E-mail e Senha", type="primary", use_container_width=True)
                if enviar_login:
                    if not email_in or not senha_in:
                        st.error("Preencha e-mail e senha.")
                    else:
                        usuarios = _auth_carregar_usuarios(forcar=True)
                        reg = usuarios.get(email_in)
                        if not reg or not _auth_verificar_texto(senha_in, str(reg.get("salt") or ""), str(reg.get("hash") or "")):
                            st.error("E-mail ou senha incorretos.")
                        else:
                            _auth_iniciar_sessao_email(email_in, str(reg.get("nome") or ""))
                            st.rerun()

        with aba_criar:
            if faltando_smtp:
                st.warning(
                    "📧 Para criar conta com confirmação por código no e-mail, adicione no **topo** dos **Secrets** "
                    "(antes de `[auth]`): " + ", ".join(f"`{k}`" for k in faltando_smtp) + " *(e opcionalmente `SMTP_PORT` e `SMTP_FROM`)*."
                )
            else:
                with st.container(border=True):
                    novo_email = st.text_input("Seu melhor e-mail", placeholder="seu@email.com", key="ckm_up_em").strip().lower()
                    if st.button("Enviar código de confirmação", key="ckm_up_btn_env", use_container_width=True):
                        if "@" not in novo_email or "." not in novo_email:
                            st.error("Informe um e-mail válido.")
                        elif novo_email in _auth_carregar_usuarios(forcar=True):
                            st.error("Esse e-mail já possui conta cadastrada. Use Entrar ou Recuperar Senha.")
                        else:
                            pt_ant = _auth_obter_codigo("cadastro", novo_email) or {}
                            if time.time() - float(pt_ant.get("enviado_em", 0.0) or 0.0) < 60:
                                st.warning("Aguarde 1 minuto antes de solicitar outro código.")
                            else:
                                cod6 = f"{secrets.randbelow(1_000_000):06d}"
                                _auth_armazenar_codigo("cadastro", novo_email, cod6, ttl_seg=900)
                                try:
                                    _auth_enviar_email_codigo(novo_email, cod6, finalidade="cadastro", minutos=15)
                                    st.success("Código enviado! Confira sua caixa de entrada e o spam (válido por 15 min).")
                                except Exception:
                                    _auth_remover_codigo("cadastro", novo_email)
                                    st.error("Erro ao enviar o e-mail. Confira as configurações SMTP nos Secrets.")

                    with st.form("ckm_form_signup_email", border=False):
                        nome_up = st.text_input("Seu nome (opcional)", key="ckm_up_nm").strip()
                        cod_up = st.text_input("Código (6 dígitos)", placeholder="000000", key="ckm_up_cod").strip()
                        sn1 = st.text_input("Crie uma senha (mín. 6 caracteres)", type="password", key="ckm_up_sn")
                        sn2 = st.text_input("Confirme a senha", type="password", key="ckm_up_sc")
                        if st.form_submit_button("Confirmar e Criar Conta", type="primary", use_container_width=True):
                            pt = _auth_obter_codigo("cadastro", novo_email)
                            if "@" not in novo_email or "." not in novo_email:
                                st.error("Informe um e-mail válido acima.")
                            elif not cod_up or not pt or not pt.get("hash"):
                                st.error("Código inválido ou expirado. Clique em Enviar código acima.")
                            elif time.time() > float(pt.get("exp", 0.0) or 0.0):
                                _auth_remover_codigo("cadastro", novo_email)
                                st.error("Código expirado. Clique em Enviar código acima.")
                            elif int(pt.get("tentativas", 0) or 0) >= 5:
                                _auth_remover_codigo("cadastro", novo_email)
                                st.error("Muitas tentativas inválidas. Solicite um novo código.")
                            elif not _auth_verificar_texto(cod_up, pt.get("salt", ""), pt.get("hash", "")):
                                pt["tentativas"] = int(pt.get("tentativas", 0) or 0) + 1
                                st.error("Código incorreto.")
                            elif len(sn1) < 6:
                                st.error("A senha deve ter pelo menos 6 caracteres.")
                            elif sn1 != sn2:
                                st.error("As senhas não coincidem.")
                            else:
                                usuarios = _auth_carregar_usuarios(forcar=True)
                                if novo_email in usuarios:
                                    _auth_remover_codigo("cadastro", novo_email)
                                    st.error("Esse e-mail já possui conta cadastrada.")
                                else:
                                    salt_s, hash_s = _auth_hash_texto(sn1)
                                    usuarios[novo_email] = {
                                        "nome": nome_up, "salt": salt_s, "hash": hash_s,
                                        "criado_em": datetime.now().isoformat(timespec="seconds"),
                                    }
                                    ok_sv, err_sv = _auth_salvar_usuarios(usuarios)
                                    if not ok_sv:
                                        st.error(f"Erro ao salvar conta: {err_sv}")
                                    else:
                                        _auth_remover_codigo("cadastro", novo_email)
                                        _auth_iniciar_sessao_email(novo_email, nome_up)
                                        st.rerun()

        with aba_recuperar:
            if faltando_smtp:
                st.warning(
                    "📧 Para recuperar senha por código no e-mail, adicione no **topo** dos **Secrets** "
                    "(antes de `[auth]`): " + ", ".join(f"`{k}`" for k in faltando_smtp) + "."
                )
            else:
                with st.container(border=True):
                    em_rec = st.text_input("E-mail cadastrado", placeholder="seu@email.com", key="ckm_rec_em").strip().lower()
                    if st.button("Enviar código", key="ckm_rec_btn_env", use_container_width=True):
                        if "@" not in em_rec or "." not in em_rec:
                            st.error("Informe um e-mail válido.")
                        else:
                            rt_ant = _auth_obter_codigo("recuperacao", em_rec) or {}
                            if time.time() - float(rt_ant.get("enviado_em", 0.0) or 0.0) < 60:
                                st.warning("Aguarde 1 minuto antes de solicitar outro código.")
                            else:
                                try:
                                    if em_rec in _auth_carregar_usuarios(forcar=True) or google_ok:
                                        cod6 = f"{secrets.randbelow(1_000_000):06d}"
                                        _auth_armazenar_codigo("recuperacao", em_rec, cod6, ttl_seg=900)
                                        _auth_enviar_email_codigo(em_rec, cod6, finalidade="recuperacao", minutos=15)
                                    st.success("Se o e-mail estiver cadastrado, enviamos um código de 6 dígitos (válido por 15 min).")
                                except Exception:
                                    _auth_remover_codigo("recuperacao", em_rec)
                                    st.error("Erro ao enviar o e-mail. Confira as configurações SMTP nos Secrets.")

                    with st.form("ckm_form_reset_senha", border=False):
                        cod_rec = st.text_input("Código (6 dígitos)", placeholder="000000", key="ckm_rec_cod").strip()
                        sr1 = st.text_input("Nova senha (mín. 6 caracteres)", type="password", key="ckm_rec_sn1")
                        sr2 = st.text_input("Confirme a nova senha", type="password", key="ckm_rec_sn2")
                        if st.form_submit_button("Redefinir Senha", type="primary", use_container_width=True):
                            rt = _auth_obter_codigo("recuperacao", em_rec)
                            if "@" not in em_rec or "." not in em_rec:
                                st.error("Informe um e-mail válido acima.")
                            elif not cod_rec or not rt or not rt.get("hash"):
                                st.error("Código inválido ou expirado. Clique em Enviar código acima.")
                            elif time.time() > float(rt.get("exp", 0.0) or 0.0):
                                _auth_remover_codigo("recuperacao", em_rec)
                                st.error("Código expirado.")
                            elif int(rt.get("tentativas", 0) or 0) >= 5:
                                _auth_remover_codigo("recuperacao", em_rec)
                                st.error("Muitas tentativas inválidas.")
                            elif not _auth_verificar_texto(cod_rec, rt.get("salt", ""), rt.get("hash", "")):
                                rt["tentativas"] = int(rt.get("tentativas", 0) or 0) + 1
                                st.error("Código incorreto.")
                            elif len(sr1) < 6:
                                st.error("A nova senha deve ter pelo menos 6 caracteres.")
                            elif sr1 != sr2:
                                st.error("As senhas não coincidem.")
                            else:
                                usuarios = _auth_carregar_usuarios(forcar=True)
                                salt_s, hash_s = _auth_hash_texto(sr1)
                                reg_at = dict(usuarios.get(em_rec) or {"criado_em": datetime.now().isoformat(timespec="seconds")})
                                reg_at["salt"], reg_at["hash"] = salt_s, hash_s
                                reg_at["atualizado_em"] = datetime.now().isoformat(timespec="seconds")
                                usuarios[em_rec] = reg_at
                                ok_sv, err_sv = _auth_salvar_usuarios(usuarios)
                                if not ok_sv:
                                    st.error(f"Erro ao salvar nova senha: {err_sv}")
                                else:
                                    _auth_remover_codigo("recuperacao", em_rec)
                                    _auth_iniciar_sessao_email(em_rec, str(reg_at.get("nome") or ""))
                                    st.rerun()


@st.dialog("🔑 Trocar Senha")
def _modal_trocar_senha(usr_atual: Dict[str, str]) -> None:
    em = str(usr_atual.get("email") or "").strip().lower()
    st.caption(f"Conta: **{em}**")
    usuarios = _auth_carregar_usuarios(forcar=True)
    reg = usuarios.get(em)
    tem_senha = bool(isinstance(reg, dict) and reg.get("hash") and reg.get("salt"))
    if not tem_senha:
        st.info("Você entrou com **Google** e ainda não definiu uma senha local. Crie uma abaixo para também poder entrar com e-mail e senha.")

    with st.form("ckm_modal_form_trocar_senha"):
        sn_atual = st.text_input("Senha atual:", type="password", key="ckm_mod_sn_atual") if tem_senha else ""
        sn_nova = st.text_input("Nova senha (mín. 6 caracteres):", type="password", key="ckm_mod_sn_nova")
        sn_conf = st.text_input("Confirme a nova senha:", type="password", key="ckm_mod_sn_conf")
        if st.form_submit_button("💾 Salvar nova senha", type="primary", use_container_width=True):
            if tem_senha and not _auth_verificar_texto(sn_atual, str(reg.get("salt") or ""), str(reg.get("hash") or "")):
                st.error("Senha atual incorreta.")
            elif len(sn_nova) < 6:
                st.error("A nova senha deve ter pelo menos 6 caracteres.")
            elif sn_nova != sn_conf:
                st.error("As senhas não coincidem.")
            else:
                salt_s, hash_s = _auth_hash_texto(sn_nova)
                reg_novo = dict(reg or {"nome": usr_atual.get("nome", ""), "criado_em": datetime.now().isoformat(timespec="seconds")})
                reg_novo["salt"], reg_novo["hash"] = salt_s, hash_s
                reg_novo["atualizado_em"] = datetime.now().isoformat(timespec="seconds")
                usuarios[em] = reg_novo
                ok_sv, err_sv = _auth_salvar_usuarios(usuarios)
                if ok_sv:
                    st.success("Senha atualizada com sucesso!")
                else:
                    st.error(f"Erro ao salvar senha: {err_sv}")


def _auth_instalar_skip_olho_senha_js() -> None:
    """Faz a tecla Tab pular o botão de mostrar/ocultar senha (olho) em todas as telas de login/senha."""
    components.html(
        """
        <script>
        (function () {
          try {
            var pWin = window.parent;
            var pDoc = pWin && pWin.document;
            if (!pWin || !pDoc || pWin.__ckmPwdTabGuardV2) return;
            pWin.__ckmPwdTabGuardV2 = true;

            var lastPointerTs = 0;
            var lastShiftTab = false;
            var lastTabTs = 0;

            function ehControleInternoInput(el) {
              if (!el || el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.tagName === 'SELECT') return false;
              return !!(
                el.closest('div[data-testid="stTextInput"]') ||
                el.closest('div[data-testid="stTextInputRootElement"]') ||
                el.closest('div[data-baseweb="input"]') ||
                el.closest('div[data-baseweb="base-input"]') ||
                el.closest('div[data-testid="stNumberInput"]')
              );
            }

            function limparTabIndexControles(root) {
              var scope = root && root.querySelectorAll ? root : pDoc;
              var sels = [
                'div[data-testid="stTextInput"] button',
                'div[data-testid="stTextInput"] [role="button"]',
                'div[data-testid="stTextInputRootElement"] button',
                'div[data-testid="stTextInputRootElement"] [role="button"]',
                'div[data-baseweb="input"] button',
                'div[data-baseweb="input"] [role="button"]',
                'div[data-baseweb="base-input"] button',
                'div[data-baseweb="base-input"] [role="button"]'
              ].join(', ');
              var els = scope.querySelectorAll(sels);
              for (var i = 0; i < els.length; i++) {
                var b = els[i];
                if (b.tagName === 'INPUT' || b.tagName === 'TEXTAREA' || b.tagName === 'SELECT') continue;
                if (b.getAttribute('tabindex') !== '-1') {
                  b.setAttribute('tabindex', '-1');
                }
              }
            }

            function obterEscopoAuth(el) {
              if (!el || !el.closest) return null;
              var dlg = el.closest('[role="dialog"], [data-testid="stDialog"]');
              if (dlg) return dlg;
              var form = el.closest('[data-testid="stForm"]');
              if (form) {
                var cardHost = pDoc.querySelector('.cg-login-card-host');
                if (cardHost) {
                  var cardPanel = el.closest('[data-baseweb="tab-panel"]');
                  if (cardPanel) return cardPanel;
                }
                return form;
              }
              var cardHost2 = pDoc.querySelector('.cg-login-card-host');
              if (cardHost2) {
                var tabP = el.closest('[data-baseweb="tab-panel"]');
                if (tabP) return tabP;
                var vb = cardHost2.closest('[data-testid="stVerticalBlock"]');
                if (vb && vb.contains(el)) return vb;
              }
              return null;
            }

            function coletarAlvosTab(escopo) {
              var raw = escopo.querySelectorAll(
                'input:not([disabled]):not([type="hidden"]), textarea:not([disabled]), select:not([disabled]), button:not([disabled])'
              );
              var lista = [];
              for (var i = 0; i < raw.length; i++) {
                var el = raw[i];
                if (ehControleInternoInput(el)) continue;
                if (el.tagName === 'BUTTON' && (el.getAttribute('role') === 'tab' || el.closest('[role="tablist"]'))) continue;
                var rect = el.getBoundingClientRect ? el.getBoundingClientRect() : null;
                if (!rect || rect.width <= 0 || rect.height <= 0) continue;
                if (lista.indexOf(el) === -1) lista.push(el);
              }
              return lista;
            }

            function pularDe(alvo, reverso) {
              var escopo = obterEscopoAuth(alvo);
              if (!escopo) return false;
              var lista = coletarAlvosTab(escopo);
              if (!lista.length) return false;
              var idx = lista.indexOf(alvo);
              if (idx === -1) {
                // Caso foco tenha caído no olho dentro do stTextInput, usa o input irmão como referência
                var stI = alvo.closest('div[data-testid="stTextInput"], div[data-baseweb="input"], div[data-baseweb="base-input"]');
                var irmao = stI ? stI.querySelector('input') : null;
                if (irmao) idx = lista.indexOf(irmao);
              }
              if (idx === -1) return false;
              var prox = reverso ? (idx - 1) : (idx + 1);
              if (prox >= 0 && prox < lista.length) {
                lista[prox].focus();
                return true;
              }
              return false;
            }

            limparTabIndexControles(pDoc);
            if (pWin.MutationObserver) {
              var obs = new pWin.MutationObserver(function () {
                limparTabIndexControles(pDoc);
              });
              obs.observe(pDoc.body, { childList: true, subtree: true });
            }
            pWin.setInterval(function () {
              limparTabIndexControles(pDoc);
            }, 600);

            pDoc.addEventListener('pointerdown', function () {
              lastPointerTs = Date.now();
            }, true);

            pDoc.addEventListener('keydown', function (ev) {
              if (ev.key !== 'Tab' || ev.ctrlKey || ev.altKey || ev.metaKey) return;
              lastShiftTab = !!ev.shiftKey;
              lastTabTs = Date.now();
              var tgt = ev.target;
              if (!tgt) return;
              limparTabIndexControles(pDoc);
              if (tgt.tagName === 'INPUT' || ehControleInternoInput(tgt)) {
                if (pularDe(tgt, !!ev.shiftKey)) {
                  ev.preventDefault();
                  ev.stopPropagation();
                  if (typeof ev.stopImmediatePropagation === 'function') ev.stopImmediatePropagation();
                }
              }
            }, true);

            pDoc.addEventListener('focusin', function (ev) {
              var tgt = ev.target;
              if (!ehControleInternoInput(tgt)) return;
              // Se o foco veio de clique do mouse, deixa funcionar normalmente
              if (Date.now() - lastPointerTs < 350) return;
              if (tgt.getAttribute('tabindex') !== '-1') tgt.setAttribute('tabindex', '-1');
              var rev = (Date.now() - lastTabTs < 400) ? lastShiftTab : false;
              pWin.setTimeout(function () {
                if (!pularDe(tgt, rev)) {
                  var stI = tgt.closest('div[data-testid="stTextInput"], div[data-baseweb="input"]');
                  var inp = stI ? stI.querySelector('input') : null;
                  if (inp) inp.focus();
                }
              }, 0);
            }, true);
          } catch (_) {}
        })();
        </script>
        """,
        height=0,
    )


# ==============================================================================
# 4. APLICAÇÃO PRINCIPAL
# ==============================================================================
def main() -> None:
    _auth_sincronizar_cookie_js()
    _auth_instalar_skip_olho_senha_js()
    usr_ativo = _auth_obter_usuario_ativo()
    if not usr_ativo:
        _renderizar_tela_login()
        return

    u_hash_at = str(usr_ativo.get("user_hash") or "")
    if st.session_state.get("_auth_loaded_user_hash") != u_hash_at:
        _auth_limpar_estado_usuario()
        st.session_state["_auth_loaded_user_hash"] = u_hash_at
        st.session_state["_auth_loaded_user_email"] = str(usr_ativo.get("email") or "").strip().lower()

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

    def _gerar_html_header(cfg_obj: Dict[str, Any]) -> Tuple[str, Tuple[Any, ...]]:
        km_cg = _safe_div(cfg_obj["preco_gasolina"], cfg_obj["consumo_cidade_gas"])
        km_ce = _safe_div(cfg_obj["preco_etanol"], cfg_obj["consumo_cidade_eta"])
        km_rg = _safe_div(cfg_obj["preco_gasolina"], cfg_obj["consumo_rodovia_gas"])
        km_re = _safe_div(cfg_obj["preco_etanol"], cfg_obj["consumo_rodovia_eta"])
        v_cid = "Etanol" if km_ce < km_cg else "Gasolina"
        v_rod = "Etanol" if km_re < km_rg else "Gasolina"
        veic_s = str(cfg_obj.get("veiculo") or "")
        km_at_v = float(cfg_obj.get("km_atual") or 0.0)

        ft_hdr = cfg_obj.get("_ficha_tecnica_ia")
        foto_hdr = ""
        if isinstance(ft_hdr, dict):
            if not bool(ft_hdr.get("_link_validado")):
                _ano_h = str((ft_hdr.get("geral") or {}).get("Ano") or "") if isinstance(ft_hdr.get("geral"), dict) else ""
                _cnw_h = _resolver_carrosnaweb_oficial(veic_s or str(ft_hdr.get("veiculo") or ""), str(ft_hdr.get("link_fonte") or ""), _ano_h)
                if _cnw_h.get("link_fonte"):
                    ft_hdr["link_fonte"] = _cnw_h["link_fonte"]
                if _cnw_h.get("link_validado"):
                    ft_hdr["_link_validado"] = True
                if _cnw_h.get("foto_principal") and not str(ft_hdr.get("foto_principal") or "").strip():
                    ft_hdr["foto_principal"] = _cnw_h["foto_principal"]
                if _cnw_h.get("fotos") and not (ft_hdr.get("fotos") or []):
                    ft_hdr["fotos"] = _cnw_h["fotos"]
            cand_f = str(ft_hdr.get("foto_principal") or "").strip()
            if not cand_f.startswith(("http://", "https://")):
                lista_f = ft_hdr.get("fotos") or []
                if isinstance(lista_f, list) and lista_f and isinstance(lista_f[0], dict):
                    cand_f = str(lista_f[0].get("url") or "").strip()
            if cand_f.startswith(("http://", "https://")):
                foto_hdr = cand_f

        sig = (veic_s, round(km_at_v, 1), v_cid, v_rod, foto_hdr)
        fallback_box = (
            '<div title="Busque a Ficha Técnica para exibir a foto real do carro" '
            'style="width:112px;height:74px;border-radius:10px;border:1px solid rgba(56,189,248,0.34);'
            'background:rgba(15,29,60,0.75);display:flex;align-items:center;justify-content:center;font-size:2rem;flex-shrink:0;">🚗</div>'
        )
        if foto_hdr:
            foto_esc = html.escape(foto_hdr)
            foto_html = (
                f'<a href="{foto_esc}" target="_blank" rel="noopener noreferrer" style="flex-shrink:0;display:inline-flex;">'
                f'<img src="{foto_esc}" alt="{html.escape(veic_s)}" referrerpolicy="no-referrer" '
                'style="width:124px;height:78px;object-fit:cover;border-radius:10px;border:1px solid rgba(56,189,248,0.45);background:#0F172A;display:block;" '
                'onerror="this.style.display=\'none\';this.nextElementSibling.style.display=\'flex\';" />'
                '<div style="display:none;width:124px;height:78px;border-radius:10px;border:1px solid rgba(56,189,248,0.34);'
                'background:rgba(15,29,60,0.75);align-items:center;justify-content:center;font-size:2rem;">🚗</div></a>'
            )
        else:
            foto_html = fallback_box

        tem_dados_comb = (
            float(cfg_obj.get("preco_gasolina") or 0) > 0
            and float(cfg_obj.get("preco_etanol") or 0) > 0
            and float(cfg_obj.get("consumo_cidade_gas") or 0) > 0
            and float(cfg_obj.get("consumo_cidade_eta") or 0) > 0
        )
        badge_comb = (
            f"Cidade: {v_cid} · Rodovia: {v_rod}"
            if tem_dados_comb
            else "Informe consumo e preços"
        )
        titulo_veic_hdr = veic_s.strip() or "Nenhum veículo cadastrado"
        markup = f"""
        <div class="cg-header-card">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:14px;">
                <div style="display:flex;align-items:center;gap:14px;flex:1 1 320px;min-width:0;">
                    {foto_html}
                    <div style="min-width:0;">
                        <h1 style="margin:0;font-size:1.48rem;font-weight:800;color:#F8FAFC;line-height:1.22;">
                            {html.escape(titulo_veic_hdr)}
                        </h1>
                        <div style="color:#94A3B8;font-size:0.90rem;margin-top:4px;">
                            Calculadora do Preço do Km Rodado (Combustível + Manutenção + Pedágios) e Agenda de Revisões
                        </div>
                    </div>
                </div>
                <div style="display:flex;flex-direction:column;align-items:flex-end;gap:7px;flex-shrink:0;">
                    <span class="cg-badge cg-badge-green">{badge_comb}</span>
                    <span class="cg-badge">🧭 {fmt_num(km_at_v, 0)} km</span>
                </div>
            </div>
        </div>
        """
        return markup, sig

    # Renderiza cabeçalho imediatamente (evita colapso/pulo durante reruns) e só atualiza no fim se mudar
    ph_header = st.empty()
    _html_hdr_ini, _sig_hdr_ini = _gerar_html_header(cfg)
    ph_header.markdown(_html_hdr_ini, unsafe_allow_html=True)

    # Barra superior de conta (e-mail, trocar senha, sair) + Desfazer
    _qtd_undo_topo = max(0, len(st.session_state.get("_undo_stack") or []) - 1)
    _lbl_undo_topo = f"↩️ Desfazer ({_qtd_undo_topo}) · Ctrl+Z" if _qtd_undo_topo > 0 else "↩️ Desfazer · Ctrl+Z"
    u_acc, u_pwd, u_out, u_btn = st.columns([2.9, 0.95, 0.85, 1.15], vertical_alignment="center")
    _prov_ico = "G" if usr_ativo.get("provedor") == "google" else "✉️"
    u_acc.markdown(
        f'<span class="cg-badge" style="font-size:0.82rem;padding:6px 12px;">'
        f'{_prov_ico} {html.escape(str(usr_ativo.get("email") or ""))}</span>',
        unsafe_allow_html=True,
    )
    with u_pwd:
        st.markdown("<span class='cg-btn-pwd-host' style='display:none;'></span>", unsafe_allow_html=True)
        if st.button("🔑 Senha", use_container_width=True, key="btn_trocar_senha_top", help="Trocar ou definir senha de e-mail"):
            _modal_trocar_senha(usr_ativo)
    with u_out:
        st.markdown("<span class='cg-btn-logout-host' style='display:none;'></span>", unsafe_allow_html=True)
        if st.button("🚪 Sair", use_container_width=True, key="btn_logout_global", help="Sair desta conta"):
            _auth_fazer_logout(usr_ativo)
    u_btn.button(
        _lbl_undo_topo,
        disabled=(_qtd_undo_topo == 0),
        use_container_width=True,
        key="btn_desfazer_global",
        on_click=_callback_desfazer_global,
        help="Volta a última alteração feita no site (atalho: Ctrl+Z ou Cmd+Z).",
    )

    aba_calc, aba_manut, aba_agenda, aba_ficha, aba_dados = st.tabs(
        [
            "🧮 Calculadora de Km & Viagem",
            "🔧 Manutenção (R$/km)",
            "📅 Agenda (Trocar com o Km)",
            "📋 Ficha Técnica",
            "💾 Salvar / Exportar",
        ]
    )

    # ==========================================================================
    # ABA 1 — CALCULADORA DE KM & VIAGEM
    # ==========================================================================
    with aba_calc:
        with st.expander("⚙️ Parâmetros do Carro, Combustível e Viagem", expanded=True):
            with st.container():
                st.markdown('<span class="cg-pbox-host" style="display:none;"></span>', unsafe_allow_html=True)
                r1_c1, r1_c2 = st.columns(2)
                veic_atual_str = str(cfg.get("veiculo") or "").strip()

                if SEARCHBOX_DISPONIVEL and st_searchbox is not None and INMETRO_DISPONIVEL and (buscar_veiculos_completo is not None or buscar_veiculos_inmetro is not None):
                    def _buscar_veiculo_ui(termo: str) -> List[Tuple[str, str]]:
                        t_limpo = str(termo or "").strip()
                        fn_busca = buscar_veiculos_completo or buscar_veiculos_inmetro
                        sug = list(fn_busca(t_limpo, limite=15))
                        if t_limpo:
                            exato_ja = any(val.lower() == t_limpo.lower() for _, val in sug)
                            if not exato_ja:
                                sug.append((f'✍️ Usar "{t_limpo}" (consumo manual)', f"__CG_CUSTOM__:{t_limpo}"))
                        return sug

                    _sb_p_v = inspect.signature(st_searchbox).parameters
                    sb_kw_v: Dict[str, Any] = {}
                    if "style_overrides" in _sb_p_v:
                        sb_kw_v["style_overrides"] = {
                            "searchbox": {
                                "control": {
                                    "backgroundColor": "rgba(11, 29, 58, 0.72)",
                                    "border": "1px solid rgba(56, 189, 248, 0.44)",
                                    "borderColor": "rgba(56, 189, 248, 0.44)",
                                    "borderRadius": "8px",
                                    "minHeight": "42px",
                                    "height": "42px",
                                    "boxShadow": "none",
                                    "&:hover": {
                                        "border": "1px solid rgba(56, 189, 248, 0.78)",
                                        "borderColor": "rgba(56, 189, 248, 0.78)",
                                    },
                                    "&:focus-within": {
                                        "border": "1px solid #38BDF8",
                                        "borderColor": "#38BDF8",
                                        "boxShadow": "0 0 0 1px rgba(56, 189, 248, 0.25)",
                                    },
                                },
                                "menu": {
                                    "backgroundColor": "#0B1D3A",
                                    "border": "1px solid rgba(56, 189, 248, 0.44)",
                                    "borderRadius": "8px",
                                    "marginTop": "4px",
                                    "zIndex": 9999,
                                },
                                "menuList": {
                                    "backgroundColor": "#0B1D3A",
                                    "maxHeight": "220px",
                                    "overflowY": "auto",
                                },
                                "singleValue": {"color": "#F8FAFC"},
                                "input": {"color": "#F8FAFC"},
                                "placeholder": {"color": "#7D95B2"},
                                "option": {
                                    "color": "#E2E8F0",
                                    "backgroundColor": "#0B1D3A",
                                    "highlightColor": "#38BDF8",
                                    "fontSize": "0.84rem",
                                    "padding": "7px 12px",
                                    "lineHeight": "1.25",
                                    "whiteSpace": "nowrap",
                                    "overflow": "hidden",
                                    "textOverflow": "ellipsis",
                                },
                            }
                        }
                    if "default_searchterm" in _sb_p_v:
                        sb_kw_v["default_searchterm"] = veic_atual_str
                    if "default_use_searchterm" in _sb_p_v:
                        sb_kw_v["default_use_searchterm"] = True
                    if "edit_after_submit" in _sb_p_v:
                        sb_kw_v["edit_after_submit"] = "option"

                    with r1_c1:
                        st.markdown('<span class="cg-sb-float-host" style="display:none;"></span>', unsafe_allow_html=True)
                        st.markdown('<div class="cg-sb-label">Veículo (busca automática INMETRO)</div>', unsafe_allow_html=True)
                        sel_veic_raw = st_searchbox(
                            _buscar_veiculo_ui,
                            label=None,
                            placeholder="Digite marca, modelo, motor ou ano (ex.: focus 1.6 2013, onix turbo)...",
                            default=veic_atual_str or None,
                            debounce=240,
                            clear_on_submit=False,
                            key=f"sb_veiculo_{wseq}",
                            **sb_kw_v,
                        )

                    if sel_veic_raw:
                        sel_veic_s = str(sel_veic_raw).strip()
                        if sel_veic_s.startswith("__CG_CUSTOM__:"):
                            nome_custom = sel_veic_s.split(":", 1)[1].strip()
                            if nome_custom and nome_custom != veic_atual_str:
                                cfg["veiculo"] = nome_custom
                                cfg.pop("_veiculo_ref_obj", None)
                                st.session_state["_ultimo_veiculo_inmetro_aplicado"] = ""
                                st.session_state["wseq"] += 1
                                st.rerun()
                        elif sel_veic_s != veic_atual_str and (resolver_veiculo_selecionado is not None or obter_veiculo_inmetro_exato is not None):
                            fn_res = resolver_veiculo_selecionado or obter_veiculo_inmetro_exato
                            info_inm = fn_res(sel_veic_s)
                            if info_inm is not None and info_inm["nome"] != veic_atual_str:
                                cfg["veiculo"] = info_inm["nome"]
                                cfg["_veiculo_ref_obj"] = dict(info_inm)
                                cfg["consumo_cidade_gas"] = float(info_inm["cid_gas"])
                                cfg["consumo_rodovia_gas"] = float(info_inm["rod_gas"])
                                if float(info_inm.get("cid_eta") or 0.0) > 0:
                                    cfg["consumo_cidade_eta"] = float(info_inm["cid_eta"])
                                if float(info_inm.get("rod_eta") or 0.0) > 0:
                                    cfg["consumo_rodovia_eta"] = float(info_inm["rod_eta"])
                                msg_manut_auto = ""
                                if estimar_manutencao_por_veiculo is not None:
                                    itens_est, pf_est = estimar_manutencao_por_veiculo(info_inm, MANUTENCAO_PADRAO)
                                    st.session_state["df_manut"] = pd.DataFrame(itens_est)
                                    cfg["_manut_v2_migrado"] = True
                                    cfg["_manut_v3_reset_completo"] = True
                                    cfg["_manut_perfil_veiculo"] = info_inm["nome"]
                                    cfg["_manut_perfil_resumo"] = pf_est.get("resumo", "")
                                    st.session_state["_manut_col_seq"] = int(st.session_state.get("_manut_col_seq") or 0) + 1
                                    st.session_state["_persist_sig_local"] = ""
                                    st.session_state["_persist_sig_cloud"] = ""
                                    msg_manut_auto = f" + {len(itens_est)} itens de manutenção ajustados"
                                st.session_state["_ultimo_veiculo_inmetro_aplicado"] = info_inm["nome"]
                                st.session_state["wseq"] += 1
                                msg_eta = (
                                    f" · Eta: {fmt_num(info_inm['cid_eta'], 1)}/{fmt_num(info_inm['rod_eta'], 1)}"
                                    if float(info_inm.get("cid_eta") or 0.0) > 0
                                    else f" ({info_inm['combustivel']})"
                                )
                                orig_lbl = "FIPE estimado" if info_inm.get("fonte") == "FIPE" else "INMETRO"
                                st.toast(
                                    f"{orig_lbl}: Gas {fmt_num(info_inm['cid_gas'], 1)}/{fmt_num(info_inm['rod_gas'], 1)}{msg_eta} km/L{msg_manut_auto}!",
                                    icon="🚗",
                                )
                                st.rerun()
                            elif info_inm is None:
                                cfg["veiculo"] = sel_veic_s
                else:
                    novo_veic_txt = r1_c1.text_input("Veículo", value=veic_atual_str, key=f"inp_veiculo_{wseq}")
                    if novo_veic_txt != veic_atual_str:
                        cfg["veiculo"] = novo_veic_txt
                        if INMETRO_DISPONIVEL and obter_veiculo_inmetro_exato is not None:
                            info_inm_fb = obter_veiculo_inmetro_exato(novo_veic_txt)
                            if info_inm_fb is not None:
                                cfg["consumo_cidade_gas"] = float(info_inm_fb["cid_gas"])
                                cfg["consumo_rodovia_gas"] = float(info_inm_fb["rod_gas"])
                                if float(info_inm_fb.get("cid_eta") or 0.0) > 0:
                                    cfg["consumo_cidade_eta"] = float(info_inm_fb["cid_eta"])
                                if float(info_inm_fb.get("rod_eta") or 0.0) > 0:
                                    cfg["consumo_rodovia_eta"] = float(info_inm_fb["rod_eta"])
                                if estimar_manutencao_por_veiculo is not None:
                                    itens_est_fb, pf_est_fb = estimar_manutencao_por_veiculo(info_inm_fb, MANUTENCAO_PADRAO)
                                    st.session_state["df_manut"] = pd.DataFrame(itens_est_fb)
                                    cfg["_manut_v2_migrado"] = True
                                    cfg["_manut_v3_reset_completo"] = True
                                    cfg["_manut_perfil_veiculo"] = info_inm_fb["nome"]
                                    cfg["_manut_perfil_resumo"] = pf_est_fb.get("resumo", "")
                                    st.session_state["_manut_col_seq"] = int(st.session_state.get("_manut_col_seq") or 0) + 1
                                    st.session_state["_persist_sig_local"] = ""
                                    st.session_state["_persist_sig_cloud"] = ""
                                st.session_state["wseq"] += 1
                                st.rerun()

                cfg["km_atual"] = r1_c2.number_input("Km atual do carro", min_value=0.0, value=float(cfg["km_atual"]), step=500.0, format="%.0f", key=f"inp_km_at_{wseq}")

                _info_cons_ia_chk = cfg.get("_consumo_ia_info")
                _cons_ia_ativo = isinstance(_info_cons_ia_chk, dict) and str(_info_cons_ia_chk.get("veiculo") or "") == str(cfg.get("veiculo") or "")
                if (not _cons_ia_ativo) and INMETRO_DISPONIVEL and obter_veiculo_inmetro_exato is not None:
                    ref_inm_at = obter_veiculo_inmetro_exato(str(cfg.get("veiculo") or ""))
                    if ref_inm_at is None:
                        _ref_salvo = cfg.get("_veiculo_ref_obj")
                        if isinstance(_ref_salvo, dict) and str(_ref_salvo.get("nome") or "") == str(cfg.get("veiculo") or ""):
                            ref_inm_at = _ref_salvo
                    if ref_inm_at is not None:
                        gas_ok = (
                            abs(float(cfg["consumo_cidade_gas"]) - float(ref_inm_at["cid_gas"])) < 0.05
                            and abs(float(cfg["consumo_rodovia_gas"]) - float(ref_inm_at["rod_gas"])) < 0.05
                        )
                        tem_eta_ref = float(ref_inm_at.get("cid_eta") or 0.0) > 0 and float(ref_inm_at.get("rod_eta") or 0.0) > 0
                        eta_ok = True if not tem_eta_ref else (
                            abs(float(cfg["consumo_cidade_eta"]) - float(ref_inm_at["cid_eta"])) < 0.05
                            and abs(float(cfg["consumo_rodovia_eta"]) - float(ref_inm_at["rod_eta"])) < 0.05
                        )
                        txt_ref_eta = (
                            f" · Eta.: {fmt_num(ref_inm_at['cid_eta'], 1)}/{fmt_num(ref_inm_at['rod_eta'], 1)} km/L"
                            if tem_eta_ref
                            else f" · {ref_inm_at['combustivel']}"
                        )
                        lbl_fonte_v = "Tabela FIPE (estimativa pelo motor/porte)" if ref_inm_at.get("fonte") == "FIPE" else "INMETRO/PBEV"
                        if gas_ok and eta_ok:
                            st.caption(
                                f"📊 **Consumo de referência {lbl_fonte_v}** (Gas.: {fmt_num(ref_inm_at['cid_gas'], 1)}/{fmt_num(ref_inm_at['rod_gas'], 1)} km/L{txt_ref_eta}) — "
                                "você pode editar qualquer campo de consumo abaixo livremente."
                            )
                        else:
                            st.caption(
                                f"✏️ **Consumo editado manualmente** (referência {lbl_fonte_v}: Gas.: {fmt_num(ref_inm_at['cid_gas'], 1)}/{fmt_num(ref_inm_at['rod_gas'], 1)} km/L{txt_ref_eta})."
                            )


                _exp_cons_def = bool(st.session_state.get("_consumo_ia_exp_aberto", False))
                _exp_cons_kw: Dict[str, Any] = {}
                _exp_p_c = inspect.signature(st.expander).parameters
                if ("key" in _exp_p_c) and ("on_change" in _exp_p_c):
                    def _ao_toggle_exp_cons() -> None:
                        st.session_state["_consumo_ia_exp_aberto"] = bool(st.session_state.get("exp_consumo_ia_main"))
                    _exp_cons_kw["key"] = "exp_consumo_ia_main"
                    _exp_cons_kw["on_change"] = _ao_toggle_exp_cons
                    if "exp_consumo_ia_main" not in st.session_state:
                        _exp_cons_kw["expanded"] = _exp_cons_def
                else:
                    _exp_cons_kw["expanded"] = _exp_cons_def

                with st.expander("🤖 Buscar Carro Completo: Nome + Consumo + Tabela de Manutenção (Tampermonkey)", **_exp_cons_kw):
                    st.markdown(
                        '<div class="cg-ai-note">'
                        '<span class="cg-ai-badge">Ai</span>'
                        '<span>Digite o <strong>nome completo do carro</strong> para buscar <strong>TUDO de uma só vez</strong> no Google AI Studio: '
                        '<strong>nome oficial no campo Veículo</strong> + <strong>consumo (Gas./Eta.)</strong> + '
                        '<strong>Ficha Técnica completa (+ fotos/equipamentos)</strong> + '
                        '<strong>tabela completa de manutenção e itens a monitorar</strong> (+ Agenda).</span>'
                        '</div>',
                        unsafe_allow_html=True,
                    )
                    _veic_c_sig = hashlib.md5(veic_atual_str.encode("utf-8")).hexdigest()[:8]
                    cc_i1, cc_i2 = st.columns([1.95, 1.35], vertical_alignment="bottom")
                    veic_cons_in = cc_i1.text_input(
                        "🚗 Nome completo do carro (marca, modelo, motor, câmbio, ano)",
                        value=veic_atual_str,
                        placeholder="Ex.: Honda Civic EXL 2.0 16V Flex CVT 2020",
                        key=f"inp_cons_ia_veic_{_veic_c_sig}",
                        on_change=lambda: st.session_state.update({"_consumo_ia_exp_aberto": True}),
                    ).strip()
                    _obs_def_unif = str(st.session_state.get("_consumo_ia_obs") or st.session_state.get("_manut_ia_obs") or "")
                    obs_cons_in = cc_i2.text_input(
                        "📍 Preferência de preços / obs. (opcional)",
                        value=_obs_def_unif,
                        placeholder="Padrão se vazio: peças online (Shopee e Mercado Livre)",
                        key="inp_cons_ia_obs",
                        on_change=lambda: st.session_state.update({"_consumo_ia_exp_aberto": True}),
                        help="Se deixar vazio, a IA pesquisa automaticamente preços médios de peças na internet (principalmente Shopee e Mercado Livre).",
                    )
                    st.session_state["_consumo_ia_obs"] = obs_cons_in

                    op_modo_unif = [
                        "♻️ Montar tabela de manutenção completa do zero p/ o carro (Padrão)",
                        "🔄 Atualizar itens atuais + adicionar itens do modelo",
                    ]
                    modo_unif_lbl = st.radio(
                        "🔧 Como atualizar a tabela de manutenção junto com o consumo:",
                        options=op_modo_unif,
                        index=0,
                        horizontal=True,
                        key="rad_cons_ia_modo_manut",
                        on_change=lambda: st.session_state.update({"_consumo_ia_exp_aberto": True}),
                    )
                    modo_manut_unif = "atualizar" if modo_unif_lbl.startswith("🔄") else "substituir"

                    sinc_ag_unif = st.checkbox(
                        "📅 Sincronizar também a aba Agenda ('Trocar com o Km') preservando minhas datas e km já anotados",
                        value=bool(st.session_state.get("_manut_ia_sinc_agenda", True)),
                        key="chk_cons_ia_sinc_agenda",
                        on_change=lambda: st.session_state.update({"_consumo_ia_exp_aberto": True}),
                    )
                    st.session_state["_manut_ia_sinc_agenda"] = sinc_ag_unif

                    veic_cons_efetivo = veic_cons_in or veic_atual_str
                    if veic_cons_efetivo:
                        prompt_cons = _montar_prompt_consumo_ia(
                            veiculo_nome=veic_cons_efetivo,
                            obs_extra=obs_cons_in,
                            df_manut_atual=st.session_state.get("df_manut"),
                            modo_manut=modo_manut_unif,
                        )
                        _renderizar_ponte_tampermonkey_consumo(
                            prompt_texto=prompt_cons,
                            veiculo_nome=veic_cons_efetivo,
                            obs_usuario=obs_cons_in,
                        )
                    else:
                        st.info("✍️ Digite acima o nome completo do carro (marca, modelo, motor, câmbio e ano) para liberar o botão do Google AI Studio.")

                    if st.session_state.pop("_limpar_ta_consumo_ia_json", False):
                        st.session_state["ta_consumo_ia_json"] = ""
                    flash_c_ia = st.session_state.pop("_consumo_ia_flash", "")
                    if flash_c_ia:
                        st.success(flash_c_ia)

                    json_cons_colado = st.text_area(
                        "Cole aqui o JSON do Consumo (Google AI Studio)",
                        placeholder="Tampermonkey: o JSON completo (carro + consumo + manutenção) é colado aqui automaticamente (ou cole manualmente)...",
                        height=95,
                        key="ta_consumo_ia_json",
                        on_change=lambda: st.session_state.update({"_consumo_ia_exp_aberto": True}),
                    )
                    if st.button(
                        "Carregar Consumo nos Campos",
                        type="primary",
                        use_container_width=True,
                        key="btn_carregar_consumo_ia",
                        on_click=lambda: st.session_state.update({"_consumo_ia_exp_aberto": True}),
                    ):
                        _raw_c_in = json_cons_colado if (json_cons_colado and json_cons_colado.strip()) else str(st.session_state.get("ta_consumo_ia_json") or "")
                        obj_c, err_c = _reparar_e_parsear_json_ia(_raw_c_in)
                        if err_c or obj_c is None:
                            st.error(err_c or "JSON inválido.")
                        else:
                            try:
                                _registrar_snapshot_undo()
                                res_c = _aplicar_json_consumo_ia(obj_c, veic_cons_efetivo)
                                # Prioriza o nome oficial/completo retornado pela IA para preencher o campo Veículo
                                nome_final_c = str(res_c.get("veiculo") or "").strip() or veic_cons_efetivo or veic_atual_str
                                cfg["veiculo"] = nome_final_c
                                res_c["veiculo"] = nome_final_c
                                cfg.pop("_veiculo_ref_obj", None)
                                cfg["_consumo_ia_info"] = res_c
                                st.session_state["_ultimo_veiculo_inmetro_aplicado"] = ""
                                if res_c.get("cid_gas"):
                                    cfg["consumo_cidade_gas"] = float(res_c["cid_gas"])
                                if res_c.get("rod_gas"):
                                    cfg["consumo_rodovia_gas"] = float(res_c["rod_gas"])
                                if res_c.get("cid_eta"):
                                    cfg["consumo_cidade_eta"] = float(res_c["cid_eta"])
                                if res_c.get("rod_eta"):
                                    cfg["consumo_rodovia_eta"] = float(res_c["rod_eta"])

                                # Atualiza também a tabela de manutenção (se vierem itens no JSON)
                                suf_manut_c = ""
                                itens_cand_m = []
                                if isinstance(obj_c, dict):
                                    for ch_m in ("dados", "itens", "items", "manutencao"):
                                        lst_m = obj_c.get(ch_m)
                                        if isinstance(lst_m, list) and lst_m and isinstance(lst_m[0], dict):
                                            if any(_norm_busca(k) in ("item", "item de manutencao", "servico", "nome") for k in lst_m[0].keys()):
                                                itens_cand_m = lst_m
                                                break
                                if itens_cand_m:
                                    df_m_atual = st.session_state.get("df_manut", pd.DataFrame(MANUTENCAO_PADRAO)).copy()
                                    df_nova_m, q_upd_m, q_add_m, resumo_m_ia = _aplicar_json_manutencao_ia(
                                        obj_parsed=obj_c,
                                        df_atual=df_m_atual,
                                        veiculo_nome=nome_final_c,
                                        modo_aplicacao=modo_manut_unif,
                                    )
                                    st.session_state["df_manut"] = df_nova_m
                                    cfg["_manut_perfil_veiculo"] = nome_final_c
                                    cfg["_manut_perfil_resumo"] = resumo_m_ia
                                    cfg["_manut_v2_migrado"] = True
                                    cfg["_manut_v3_reset_completo"] = True
                                    st.session_state["_manut_col_seq"] = int(st.session_state.get("_manut_col_seq") or 0) + 1
                                    suf_manut_c = f" · Manutenção: {len(df_nova_m)} itens ({q_upd_m} atualiz., {q_add_m} novos)"
                                    if sinc_ag_unif:
                                        df_ag_sync, ag_novos, ag_prazos, ag_rem, ag_pres = _sincronizar_agenda_total_com_manutencao(
                                            st.session_state["df_agenda"],
                                            df_nova_m,
                                        )
                                        st.session_state["df_agenda"] = df_ag_sync
                                        st.session_state["_agenda_col_seq"] = int(st.session_state.get("_agenda_col_seq") or 0) + 1
                                        suf_manut_c += f" · Agenda sincronizada (+{ag_novos}, {ag_pres} anotados mantidos)"

                                # Atualiza também a Ficha Técnica completa (se vier ficha_tecnica ou blocos técnicos no JSON)
                                suf_ft_c = ""
                                ft_bruta = None
                                if isinstance(obj_c, dict):
                                    if isinstance(obj_c.get("ficha_tecnica"), dict):
                                        ft_bruta = dict(obj_c["ficha_tecnica"])
                                    elif any(isinstance(obj_c.get(k_ft), dict) for k_ft in ("geral", "motor", "transmissao", "dimensoes", "equipamentos")):
                                        ft_bruta = {k_ft: obj_c[k_ft] for k_ft in ("geral", "motor", "transmissao", "suspensao", "freios", "direcao", "pneus", "dimensoes", "aerodinamica", "desempenho", "consumo", "autonomia", "equipamentos", "fotos", "foto_principal", "link_fonte") if k_ft in obj_c}
                                if isinstance(ft_bruta, dict) and ft_bruta:
                                    if isinstance(obj_c, dict) and "fipe_historico" not in ft_bruta and isinstance(obj_c.get("fipe_historico"), list):
                                        ft_bruta["fipe_historico"] = obj_c["fipe_historico"]
                                    ft_bruta.setdefault("veiculo", nome_final_c)
                                    ft_bruta.setdefault("fonte", res_c.get("fonte") or "Google AI Studio")
                                    ft_bruta.setdefault("data_referencia", datetime.now().strftime("%d/%m/%Y"))
                                    if not isinstance(ft_bruta.get("consumo_numerico"), dict):
                                        ft_bruta["consumo_numerico"] = {
                                            "cidade_gas": res_c.get("cid_gas"),
                                            "rodovia_gas": res_c.get("rod_gas"),
                                            "cidade_eta": res_c.get("cid_eta"),
                                            "rodovia_eta": res_c.get("rod_eta"),
                                        }
                                    ficha_norm_c = _normalizar_ficha_tecnica_ia(ft_bruta, nome_final_c)
                                    cfg["_ficha_tecnica_ia"] = ficha_norm_c
                                    st.session_state["_ficha_ia_exp_aberto"] = False
                                    st.session_state["_ficha_ia_bridge_seq"] = int(st.session_state.get("_ficha_ia_bridge_seq") or 1) + 1
                                    qtd_fh_c = len(((ficha_norm_c.get("_fipe_historico") or {}).get("pontos")) or [])
                                    suf_ft_c = f" · Ficha Técnica atualizada!" + (f" (FIPE: {qtd_fh_c} pontos)" if qtd_fh_c else "")
                                elif isinstance(obj_c, dict) and isinstance(obj_c.get("fipe_historico"), list) and isinstance(cfg.get("_ficha_tecnica_ia"), dict):
                                    _ft_at = cfg["_ficha_tecnica_ia"]
                                    _fh_only = _normalizar_fipe_historico_ia(obj_c["fipe_historico"], dict(_ft_at.get("geral") or {}), nome_final_c)
                                    if _fh_only is not None:
                                        _ft_at["_fipe_historico"] = _fh_only
                                        suf_ft_c = f" · Histórico FIPE atualizado ({len(_fh_only['pontos'])} pontos)!"

                                st.session_state["_consumo_ia_bridge_seq"] = int(st.session_state.get("_consumo_ia_bridge_seq") or 1) + 1
                                st.session_state["wseq"] += 1
                                st.session_state["_persist_sig_local"] = ""
                                st.session_state["_persist_sig_cloud"] = ""
                                st.session_state["_limpar_ta_consumo_ia_json"] = True
                                st.session_state["_consumo_ia_flash"] = (
                                    f"✅ Tudo atualizado para {nome_final_c}! "
                                    f"Gas: {fmt_num(float(cfg['consumo_cidade_gas']), 1)}/{fmt_num(float(cfg['consumo_rodovia_gas']), 1)} · "
                                    f"Eta: {fmt_num(float(cfg['consumo_cidade_eta']), 1)}/{fmt_num(float(cfg['consumo_rodovia_eta']), 1)} km/L"
                                    f"{suf_manut_c}{suf_ft_c}"
                                )
                                st.toast(f"Carro, consumo, manutenção e ficha técnica atualizados para {nome_final_c}!", icon="🚗")
                                st.rerun()
                            except Exception as exc_c:
                                st.error(f"Erro ao aplicar dados do carro: {exc_c}")

            b2_esq, b2_dir = st.columns(2, gap="medium")
            with b2_esq:
                with st.container():
                    st.markdown('<span class="cg-pbox-host" style="display:none;"></span>', unsafe_allow_html=True)
                    cfg["consumo_cidade_gas"] = st.number_input("Cidade Gas. (km/L)", min_value=0.0, value=max(0.0, float(cfg["consumo_cidade_gas"])), step=0.1, format="%.1f", key=f"inp_ccg_{wseq}")
                    cfg["consumo_rodovia_gas"] = st.number_input("Rodovia Gas. (km/L)", min_value=0.0, value=max(0.0, float(cfg["consumo_rodovia_gas"])), step=0.1, format="%.1f", key=f"inp_crg_{wseq}")
            with b2_dir:
                with st.container():
                    st.markdown('<span class="cg-pbox-host" style="display:none;"></span>', unsafe_allow_html=True)
                    cfg["consumo_cidade_eta"] = st.number_input("Cidade Eta. (km/L)", min_value=0.0, value=max(0.0, float(cfg["consumo_cidade_eta"])), step=0.1, format="%.1f", key=f"inp_cce_{wseq}")
                    cfg["consumo_rodovia_eta"] = st.number_input("Rodovia Eta. (km/L)", min_value=0.0, value=max(0.0, float(cfg["consumo_rodovia_eta"])), step=0.1, format="%.1f", key=f"inp_cre_{wseq}")

            with st.container():
                st.markdown('<span class="cg-pbox-host" style="display:none;"></span>', unsafe_allow_html=True)
                r4_c1, r4_c2 = st.columns(2)
                cfg["preco_gasolina"] = r4_c1.number_input("Gasolina (R$/L)", min_value=0.0, value=max(0.0, float(cfg["preco_gasolina"])), step=0.05, format="%.2f", key=f"inp_pgas_{wseq}")
                cfg["preco_etanol"] = r4_c2.number_input("Etanol (R$/L)", min_value=0.0, value=max(0.0, float(cfg["preco_etanol"])), step=0.05, format="%.2f", key=f"inp_peta_{wseq}")

        op_modos_viagem = ["🧭 Rota por Endereço / Cidade", "✍️ Km e Pedágios manuais"]
        sync_modo_v = st.session_state.pop("_sync_modo_viagem", None)
        if sync_modo_v in ("manual", "rota"):
            cfg["modo_viagem"] = sync_modo_v
            st.session_state[f"rad_modo_viagem_{wseq}"] = (
                op_modos_viagem[0] if sync_modo_v == "rota" else op_modos_viagem[1]
            )
        modo_viagem_salvo = str(cfg.get("modo_viagem") or "rota")
        if f"rad_modo_viagem_{wseq}" not in st.session_state:
            st.session_state[f"rad_modo_viagem_{wseq}"] = (
                op_modos_viagem[0] if modo_viagem_salvo == "rota" else op_modos_viagem[1]
            )

        km_v_efetivo = float(cfg["km_viagem"])
        ped_efetivo = float(cfg["pedagios"])
        origem_calculo_lbl = ""

        with st.expander("🧭 Rota por Endereço / Cidade ou Km e Pedágios Manuais", expanded=False):
            sel_modo_viagem = st.radio(
                "📍 Fonte de Km e Pedágios usada nos cálculos do site:",
                options=op_modos_viagem,
                horizontal=True,
                key=f"rad_modo_viagem_{wseq}",
            )
            modo_viagem = "rota" if sel_modo_viagem == op_modos_viagem[0] else "manual"
            cfg["modo_viagem"] = modo_viagem

            if modo_viagem == "manual":
                with st.container():
                    st.markdown('<span class="cg-pbox-host" style="display:none;"></span>', unsafe_allow_html=True)
                    r5_c1, r5_c2 = st.columns(2)
                    cfg["km_viagem"] = r5_c1.number_input("Km da viagem", min_value=0.0, value=float(cfg["km_viagem"]), step=10.0, format="%.1f", key=f"inp_kmv_{wseq}")
                    cfg["pedagios"] = r5_c2.number_input("Pedágios (R$)", min_value=0.0, value=float(cfg["pedagios"]), step=1.0, format="%.2f", key=f"inp_ped_{wseq}")
                    st.caption("✅ **Ativo nos cálculos:** todo o site está usando o Km e os Pedágios informados manualmente acima.")
                km_v_efetivo = float(cfg["km_viagem"])
                ped_efetivo = float(cfg["pedagios"])
                origem_calculo_lbl = f"Manual · {fmt_num(km_v_efetivo, 1)} km · Ped.: {fmt_brl(ped_efetivo, 2)}"

            chave_g_at = ler_chave_google_routes()
            ph_quota_top = st.empty()
            if modo_viagem == "rota" and not chave_g_at:
                st.caption("🟡 **Modo gratuito OSRM ativo** (puxa rotas, km, tempo e mapa sem chave). Para puxar **pedágios automáticos em R$**, configure `GOOGLE_MAPS_API_KEY` nos Secrets do Streamlit ou cole temporariamente abaixo.")
                key_tmp = st.text_input(
                    "🔑 Chave Google Routes API (opcional — fica só nesta sessão)",
                    type="password",
                    value=str(st.session_state.get("_google_api_key_temp") or ""),
                    placeholder="AIza...",
                    key="inp_google_key_temp",
                )
                st.session_state["_google_api_key_temp"] = key_tmp.strip()
                chave_g_at = key_tmp.strip()

            swap_seq = int(st.session_state.get("_rota_swap_seq") or 0)
            extras_raw = st.session_state.get("rota_extras")
            if not isinstance(extras_raw, list):
                extras_raw = []
                st.session_state["rota_extras"] = extras_raw

            sb_style_kw: Dict[str, Any] = {}
            if SEARCHBOX_DISPONIVEL and st_searchbox is not None and "style_overrides" in inspect.signature(st_searchbox).parameters:
                sb_style_kw["style_overrides"] = {
                    "searchbox": {
                        "control": {
                            "backgroundColor": "rgba(11, 29, 58, 0.72)",
                            "border": "1px solid rgba(56, 189, 248, 0.44)",
                            "borderColor": "rgba(56, 189, 248, 0.44)",
                            "borderRadius": "8px",
                            "boxShadow": "none",
                            "&:hover": {
                                "border": "1px solid rgba(56, 189, 248, 0.78)",
                                "borderColor": "rgba(56, 189, 248, 0.78)",
                            },
                            "&:focus-within": {
                                "border": "1px solid #38BDF8",
                                "borderColor": "#38BDF8",
                                "boxShadow": "0 0 0 1px rgba(56, 189, 248, 0.25)",
                            },
                        },
                        "menu": {
                            "backgroundColor": "#0B1D3A",
                            "border": "1px solid rgba(56, 189, 248, 0.44)",
                            "borderRadius": "8px",
                        },
                        "menuList": {"backgroundColor": "#0B1D3A"},
                        "singleValue": {"color": "#F8FAFC"},
                        "input": {"color": "#F8FAFC"},
                        "placeholder": {"color": "#7D95B2"},
                        "option": {
                            "color": "#E2E8F0",
                            "backgroundColor": "#0B1D3A",
                            "highlightColor": "#38BDF8",
                        },
                    }
                }

            _sb_params = inspect.signature(st_searchbox).parameters if (SEARCHBOX_DISPONIVEL and st_searchbox is not None) else {}
            _sb_prev_map = st.session_state.setdefault("_sb_prev_state", {})

            def _campo_endereco(col_obj: Any, lbl: str, ph: str, val_at: str, k_base: str) -> str:
                if SEARCHBOX_DISPONIVEL and st_searchbox is not None:
                    sb_extra_kw: Dict[str, Any] = dict(sb_style_kw)
                    if "default_searchterm" in _sb_params:
                        sb_extra_kw["default_searchterm"] = val_at or ""
                    if "default_use_searchterm" in _sb_params:
                        sb_extra_kw["default_use_searchterm"] = True
                    if "edit_after_submit" in _sb_params:
                        sb_extra_kw["edit_after_submit"] = "option"
                    if "default_options" in _sb_params and val_at:
                        sb_extra_kw["default_options"] = [val_at]

                    with col_obj:
                        st.markdown(f'<div class="cg-sb-label">{html.escape(lbl)}</div>', unsafe_allow_html=True)
                        sel_v = st_searchbox(
                            _buscar_sugestoes_com_historico,
                            label=None,
                            placeholder=ph,
                            default=val_at or None,
                            debounce=300,
                            key=f"sb_{k_base}",
                            **sb_extra_kw,
                        )
                    if sel_v:
                        _sb_prev_map[k_base] = True
                        return str(sel_v)
                    sb_state = st.session_state.get(f"sb_{k_base}")
                    if isinstance(sb_state, dict):
                        txt_s = str(sb_state.get("search") or "").strip()
                        if txt_s:
                            _sb_prev_map[k_base] = True
                            return txt_s
                        if _sb_prev_map.get(k_base) and sb_state.get("result") is None and "search" in sb_state:
                            _sb_prev_map[k_base] = False
                            return ""
                    return str(val_at or "")
                return col_obj.text_input(lbl, value=val_at, placeholder=ph, key=f"inp_{k_base}")

            # Caixa 1: Favoritos/Histórico rápido + Origem, Destino(s), Nº e Adicionar destino
            if modo_viagem == "rota":
                with st.container():
                    st.markdown('<span class="cg-pbox-host" style="display:none;"></span>', unsafe_allow_html=True)
                    dados_end_usr = _carregar_enderecos_usuario()
                    favs_usr = dados_end_usr["favoritos"]
                    hist_usr = dados_end_usr["historico"]

                    op_salvos: List[Tuple[str, str, str]] = []
                    for f_item in favs_usr:
                        ap_f = str(f_item.get("apelido") or "").strip()
                        ed_f = str(f_item.get("endereco") or "").strip()
                        nu_f = str(f_item.get("numero") or "").strip()
                        ico_f = "🏠" if "casa" in ap_f.lower() else ("🏢" if "trab" in ap_f.lower() else "⭐")
                        txt_num_f = f" · Nº {nu_f}" if nu_f else ""
                        op_salvos.append((f"{ico_f} {ap_f} — {ed_f}{txt_num_f}", ed_f, nu_f))
                    for h_item in hist_usr:
                        ed_h = str(h_item.get("endereco") or "").strip()
                        nu_h = str(h_item.get("numero") or "").strip()
                        txt_num_h = f" · Nº {nu_h}" if nu_h else ""
                        op_salvos.append((f"🕒 {ed_h}{txt_num_h}", ed_h, nu_h))

                    slots_disp = ["Origem", "Destino 1" if extras_raw else "Destino"] + [
                        f"Destino {idx_sl + 2}" for idx_sl in range(len(extras_raw))
                    ]
                    qk_c1, qk_c2, qk_c3, qk_c4 = st.columns([4.6, 1.85, 1.25, 1.85], vertical_alignment="bottom")
                    if op_salvos:
                        idx_saved_sel = qk_c1.selectbox(
                            "⭐ Endereços salvos & Histórico",
                            options=list(range(len(op_salvos))),
                            format_func=lambda idx_o: op_salvos[idx_o][0],
                            key="sel_end_salvo_hist",
                        )
                    else:
                        qk_c1.selectbox(
                            "⭐ Endereços salvos & Histórico",
                            options=["(Nenhum endereço salvo ainda — busque uma rota ou cadastre ao lado)"],
                            disabled=True,
                            key="sel_end_salvo_hist_vazio",
                        )
                        idx_saved_sel = None
                    slot_alvo = qk_c2.selectbox(
                        "Colocar em:",
                        options=slots_disp,
                        index=0,
                        key="sel_slot_end_salvo",
                    )
                    if qk_c3.button("📌 Usar", use_container_width=True, disabled=idx_saved_sel is None, key="btn_aplicar_end_salvo"):
                        _, end_pick, num_pick = op_salvos[int(idx_saved_sel)]
                        if slot_alvo == "Origem":
                            st.session_state["rota_origem"] = end_pick
                            st.session_state["rota_num_origem"] = num_pick
                        elif slot_alvo in ("Destino", "Destino 1"):
                            st.session_state["rota_destino"] = end_pick
                            st.session_state["rota_num_destino"] = num_pick
                        else:
                            idx_slot_ex = int(slot_alvo.split()[-1]) - 2
                            if 0 <= idx_slot_ex < len(extras_raw):
                                extras_raw[idx_slot_ex] = {"end": end_pick, "num": num_pick}
                                st.session_state["rota_extras"] = extras_raw
                        st.session_state["_rota_swap_seq"] = swap_seq + 1
                        st.toast(f"Preenchido em {slot_alvo}!", icon="📌")
                        st.rerun()

                    with qk_c4.popover("⭐ Cadastrar", use_container_width=True):
                        st.markdown("**Salvar favorito (Casa, Trabalho, etc.)**")
                        fonte_fav = st.radio(
                            "Puxar endereço de:",
                            options=["Origem atual", "Destino atual", "Digitar novo"],
                            horizontal=True,
                            key="rad_fonte_fav_end",
                        )
                        if fonte_fav == "Origem atual":
                            end_pref = str(st.session_state.get("rota_origem") or "")
                            num_pref = str(st.session_state.get("rota_num_origem") or "")
                        elif fonte_fav == "Destino atual":
                            end_pref = str(st.session_state.get("rota_destino") or "")
                            num_pref = str(st.session_state.get("rota_num_destino") or "")
                        else:
                            end_pref = ""
                            num_pref = ""

                        ap_novo = st.text_input("Apelido", placeholder="Ex: Casa, Trabalho, Faculdade...", key="inp_fav_apelido")
                        f_col_e, f_col_n = st.columns([3.2, 1.0])
                        end_fav_in = f_col_e.text_input("Endereço / Cidade", value=end_pref, placeholder="Rua, Bairro, Cidade...", key=f"inp_fav_end_{fonte_fav}")
                        num_fav_in = f_col_n.text_input("Nº", value=num_pref, placeholder="430", key=f"inp_fav_num_{fonte_fav}")
                        if st.button("💾 Salvar favorito", type="primary", use_container_width=True, key="btn_salvar_fav_end"):
                            if not ap_novo.strip() or not end_fav_in.strip():
                                st.warning("Informe o apelido e o endereço.")
                            else:
                                _salvar_favorito_endereco(ap_novo, end_fav_in, num_fav_in)
                                st.toast(f"'{ap_novo.strip()}' salvo nos favoritos!", icon="⭐")
                                st.rerun()

                        if favs_usr:
                            st.divider()
                            st.caption("Favoritos cadastrados:")
                            for i_fv, fv in enumerate(favs_usr):
                                fc1, fc2 = st.columns([4.0, 0.8], vertical_alignment="center")
                                n_fv = f", {fv['numero']}" if fv.get("numero") else ""
                                fc1.caption(f"**{fv['apelido']}:** {fv['endereco']}{n_fv}")
                                if fc2.button("🗑️", key=f"btn_del_fav_{i_fv}", help="Excluir favorito"):
                                    novos_f = [x for j, x in enumerate(favs_usr) if j != i_fv]
                                    _salvar_enderecos_usuario(novos_f, hist_usr)
                                    st.rerun()

                        if hist_usr:
                            st.divider()
                            if st.button(f"🧹 Limpar histórico ({len(hist_usr)})", use_container_width=True, key="btn_limpar_hist_end"):
                                _salvar_enderecos_usuario(favs_usr, [])
                                st.rerun()

                    drag_cmd_val = st.text_input("cg_drag_cmd", value="", key="inp_cg_drag_cmd", label_visibility="collapsed")
                    col_inputs, col_swap_side = st.columns([9.3, 0.7], vertical_alignment="center")
                    extras_novos: List[Dict[str, str]] = []
                    idx_rem_extra: Optional[int] = None
                    with col_inputs:
                        # Linha 1: Origem
                        o_ico, o_end, o_num, o_act = st.columns([0.62, 7.48, 1.35, 0.55], vertical_alignment="top")
                        o_ico.markdown(
                            '<div class="cg-route-ctrl">'
                            '<span class="cg-drag-handle" data-cg-drag-idx="0" title="Arraste para reordenar">⠿</span>'
                            '<div class="cg-route-node"><div class="cg-route-dot-orig"></div><div class="cg-route-line-down"></div></div>'
                            '</div>',
                            unsafe_allow_html=True,
                        )
                        origem_in = _campo_endereco(
                            o_end,
                            "Origem (cidade ou endereço)",
                            "Ex: Rua João Velasco de Andrade, Uberlândia...",
                            str(st.session_state.get("rota_origem") or ""),
                            f"rota_origem_{swap_seq}",
                        )
                        num_orig = o_num.text_input(
                            "Nº",
                            value=str(st.session_state.get("rota_num_origem") or ""),
                            placeholder="Ex: 450",
                            key=f"inp_rota_num_orig_{swap_seq}",
                            help="Opcional: número da casa/prédio na origem.",
                        )
                        o_act.write("")

                        # Linha 2: Destino 1
                        tem_extras = len(extras_raw) > 0
                        d_ico, d_end, d_num, d_act = st.columns([0.62, 7.48, 1.35, 0.55], vertical_alignment="top")
                        dot_cls_d1 = "cg-route-dot-mid" if tem_extras else "cg-route-dot-dest"
                        line_down_d1 = '<div class="cg-route-line-down"></div>' if tem_extras else ""
                        d_ico.markdown(
                            '<div class="cg-route-ctrl">'
                            '<span class="cg-drag-handle" data-cg-drag-idx="1" title="Arraste para reordenar">⠿</span>'
                            f'<div class="cg-route-node"><div class="cg-route-line-up"></div><div class="{dot_cls_d1}"></div>{line_down_d1}</div>'
                            '</div>',
                            unsafe_allow_html=True,
                        )
                        destino_in = _campo_endereco(
                            d_end,
                            "Destino 1 (parada)" if tem_extras else "Destino (cidade ou endereço)",
                            "Ex: Araçatuba, SP...",
                            str(st.session_state.get("rota_destino") or ""),
                            f"rota_destino_{swap_seq}",
                        )
                        num_dest = d_num.text_input(
                            "Nº",
                            value=str(st.session_state.get("rota_num_destino") or ""),
                            placeholder="Ex: 120",
                            key=f"inp_rota_num_dest_{swap_seq}",
                            help="Opcional: número da casa/prédio no destino.",
                        )
                        d_act.write("")

                        # Linhas extras: outros destinos / paradas
                        for i_ex, ex_item in enumerate(extras_raw):
                            eh_ultimo = i_ex == len(extras_raw) - 1
                            ex_ico, ex_end, ex_num, ex_act = st.columns([0.62, 7.48, 1.35, 0.55], vertical_alignment="top")
                            dot_cls_ex = "cg-route-dot-dest" if eh_ultimo else "cg-route-dot-mid"
                            line_down_ex = "" if eh_ultimo else '<div class="cg-route-line-down"></div>'
                            ex_ico.markdown(
                                '<div class="cg-route-ctrl">'
                                f'<span class="cg-drag-handle" data-cg-drag-idx="{i_ex + 2}" title="Arraste para reordenar">⠿</span>'
                                f'<div class="cg-route-node"><div class="cg-route-line-up"></div><div class="{dot_cls_ex}"></div>{line_down_ex}</div>'
                                '</div>',
                                unsafe_allow_html=True,
                            )
                            lbl_ex = f"Destino final ({i_ex + 2})" if eh_ultimo else f"Destino {i_ex + 2} (parada)"
                            end_ex = _campo_endereco(
                                ex_end,
                                lbl_ex,
                                "Ex: São José do Rio Preto, SP...",
                                str((ex_item or {}).get("end") or ""),
                                f"rota_ex_{i_ex}_{swap_seq}",
                            )
                            num_ex = ex_num.text_input(
                                "Nº",
                                value=str((ex_item or {}).get("num") or ""),
                                placeholder="Ex: 80",
                                key=f"inp_rota_ex_num_{i_ex}_{swap_seq}",
                                help="Opcional: número da casa/prédio neste destino.",
                            )
                            ex_act.markdown('<div style="height:26px;"></div>', unsafe_allow_html=True)
                            if ex_act.button("🗑️", key=f"btn_rem_ex_{i_ex}_{swap_seq}", help="Remover este destino"):
                                idx_rem_extra = i_ex
                            extras_novos.append({"end": end_ex, "num": num_ex.strip()})

                    if drag_cmd_val and ":" in drag_cmd_val and drag_cmd_val != st.session_state.get("_last_cg_drag_cmd"):
                        st.session_state["_last_cg_drag_cmd"] = drag_cmd_val
                        partes_d = drag_cmd_val.split(":")
                        if len(partes_d) >= 2:
                            try:
                                d_from = int(partes_d[0])
                                d_to = int(partes_d[1])
                                todos_d = [(origem_in, num_orig.strip()), (destino_in, num_dest.strip())] + [(e["end"], e["num"]) for e in extras_novos]
                                if 0 <= d_from < len(todos_d) and 0 <= d_to < len(todos_d) and d_from != d_to:
                                    item_mov = todos_d.pop(d_from)
                                    todos_d.insert(d_to, item_mov)
                                    st.session_state["rota_origem"], st.session_state["rota_num_origem"] = todos_d[0]
                                    st.session_state["rota_destino"], st.session_state["rota_num_destino"] = todos_d[1]
                                    st.session_state["rota_extras"] = [{"end": e, "num": n} for e, n in todos_d[2:]]
                                    st.session_state["_rota_swap_seq"] = swap_seq + 1
                                    st.rerun()
                            except Exception:
                                pass

                    if idx_rem_extra is not None:
                        extras_novos.pop(idx_rem_extra)
                        st.session_state["rota_extras"] = extras_novos
                        st.session_state["_rota_swap_seq"] = swap_seq + 1
                        st.rerun()

                    st.session_state["rota_origem"] = origem_in
                    st.session_state["rota_destino"] = destino_in
                    st.session_state["rota_num_origem"] = num_orig.strip()
                    st.session_state["rota_num_destino"] = num_dest.strip()
                    st.session_state["rota_extras"] = extras_novos

                    if col_swap_side.button("⇅", use_container_width=True, key="btn_swap_rota", help="Inverter ordem dos endereços (Origem ↔ Destino final)"):
                        extras_validos = [(e["end"], e["num"]) for e in extras_novos if str(e.get("end") or "").strip()]
                        todos_pts = [(origem_in, num_orig.strip()), (destino_in, num_dest.strip())] + extras_validos
                        todos_rev = list(reversed(todos_pts))
                        st.session_state["rota_origem"], st.session_state["rota_num_origem"] = todos_rev[0]
                        st.session_state["rota_destino"], st.session_state["rota_num_destino"] = todos_rev[1]
                        st.session_state["rota_extras"] = [{"end": e, "num": n} for e, n in todos_rev[2:]]
                        st.session_state["_rota_swap_seq"] = swap_seq + 1
                        st.rerun()

                    if len(extras_novos) < 8:
                        if st.button("⊕ Adicionar destino", key="btn_add_destino_rota"):
                            extras_novos.append({"end": "", "num": ""})
                            st.session_state["rota_extras"] = extras_novos
                            st.rerun()

                    components.html(
                        """
                    <script>
                    (function () {
                      try {
                        var pWin = window.parent;
                        var pDoc = pWin && pWin.document;
                        if (!pWin || !pDoc) return;
                        if (pWin.__cgRowDragV1) return;
                        pWin.__cgRowDragV1 = true;

                        var dragState = null;

                        function coletarLinhas() {
                          var handles = Array.prototype.slice.call(pDoc.querySelectorAll('.cg-drag-handle[data-cg-drag-idx]'));
                          var lista = [];
                          handles.forEach(function (h) {
                            var row = h.closest('div[data-testid="stHorizontalBlock"]');
                            var idx = parseInt(h.getAttribute('data-cg-drag-idx'), 10);
                            if (row && !isNaN(idx)) {
                              var r = row.getBoundingClientRect();
                              lista.push({ idx: idx, el: row, top: r.top, bottom: r.bottom, mid: (r.top + r.bottom) / 2 });
                            }
                          });
                          lista.sort(function (a, b) { return a.idx - b.idx; });
                          return lista;
                        }

                        function limparClasses(linhas) {
                          pDoc.body.classList.remove('cg-dragging-rows');
                          (linhas || coletarLinhas()).forEach(function (it) {
                            it.el.classList.remove('cg-drag-row-active', 'cg-drop-before', 'cg-drop-after');
                          });
                        }

                        function enviarComando(fromIdx, toIdx) {
                          var inp = pDoc.querySelector('div[class*="st-key-inp_cg_drag_cmd"] input');
                          if (!inp) return;
                          var val = String(fromIdx) + ':' + String(toIdx) + ':' + String(Date.now());
                          var desc = Object.getOwnPropertyDescriptor(pWin.HTMLInputElement.prototype, 'value');
                          if (desc && desc.set) {
                            desc.set.call(inp, val);
                          } else {
                            inp.value = val;
                          }
                          inp.dispatchEvent(new pWin.Event('input', { bubbles: true }));
                          inp.dispatchEvent(new pWin.KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true }));
                          pWin.setTimeout(function () {
                            try { inp.blur(); } catch (_) {}
                          }, 25);
                        }

                        pDoc.addEventListener('pointerdown', function (ev) {
                          var tgt = ev && ev.target;
                          if (!tgt || !tgt.closest) return;
                          var handle = tgt.closest('.cg-drag-handle[data-cg-drag-idx]');
                          if (!handle) return;
                          ev.preventDefault();
                          var fromIdx = parseInt(handle.getAttribute('data-cg-drag-idx'), 10);
                          var linhas = coletarLinhas();
                          if (isNaN(fromIdx) || linhas.length < 2) return;
                          var rowOrig = handle.closest('div[data-testid="stHorizontalBlock"]');
                          if (!rowOrig) return;

                          pDoc.body.classList.add('cg-dragging-rows');
                          rowOrig.classList.add('cg-drag-row-active');
                          dragState = { fromIdx: fromIdx, linhas: linhas, toIdx: fromIdx, gapIdx: fromIdx };
                        }, true);

                        pDoc.addEventListener('pointermove', function (ev) {
                          if (!dragState) return;
                          var y = ev.clientY;
                          var linhas = dragState.linhas;
                          var gapIdx = 0;
                          for (var i = 0; i < linhas.length; i++) {
                            if (y >= linhas[i].mid) {
                              gapIdx = i + 1;
                            }
                          }
                          var toIdx = gapIdx > dragState.fromIdx ? gapIdx - 1 : gapIdx;
                          dragState.toIdx = toIdx;
                          dragState.gapIdx = gapIdx;

                          linhas.forEach(function (it) {
                            it.el.classList.remove('cg-drop-before', 'cg-drop-after');
                          });
                          if (toIdx !== dragState.fromIdx) {
                            if (gapIdx < linhas.length) {
                              linhas[gapIdx].el.classList.add('cg-drop-before');
                            } else {
                              linhas[linhas.length - 1].el.classList.add('cg-drop-after');
                            }
                          }
                        }, true);

                        function finalizarArraste() {
                          if (!dragState) return;
                          var stAt = dragState;
                          dragState = null;
                          limparClasses(stAt.linhas);
                          if (stAt.toIdx !== stAt.fromIdx) {
                            enviarComando(stAt.fromIdx, stAt.toIdx);
                          }
                        }

                        pDoc.addEventListener('pointerup', finalizarArraste, true);
                        pDoc.addEventListener('pointercancel', finalizarArraste, true);
                      } catch (_) {}
                    })();
                    </script>
                    """,
                        height=0,
                    )
            else:
                origem_in = ""
                num_orig = ""
                destino_in = ""
                num_dest = ""
                extras_novos = []

            origem_completa = _combinar_endereco_com_numero(origem_in, num_orig)
            destinos_completos = [
                _combinar_endereco_com_numero(e_end, e_num)
                for e_end, e_num in [(destino_in, num_dest)] + [(e["end"], e["num"]) for e in extras_novos]
                if str(e_end or "").strip()
            ]
            destino_final = destinos_completos[-1] if destinos_completos else ""
            paradas_inter = destinos_completos[:-1] if len(destinos_completos) > 1 else []

            if modo_viagem == "rota":
                # Caixa 2: Tag de pedágio, opções, Buscar Rotas e Abrir no Google Maps
                with st.container():
                    st.markdown('<span class="cg-pbox-host" style="display:none;"></span>', unsafe_allow_html=True)
                    op_c1, op_c2, op_c3, op_c4 = st.columns([2.1, 1.15, 1.25, 1.45], vertical_alignment="bottom")
                    tag_lbl = op_c1.selectbox(
                        "Tag de pedágio (Google)",
                        options=list(TOLL_PASS_OPCOES.keys()),
                        index=0,
                        key="sel_rota_tag",
                        disabled=not bool(chave_g_at),
                    )
                    ida_volta = op_c2.checkbox("🔁 Ida e volta (×2)", value=bool(st.session_state.get("rota_ida_volta", False)), key="chk_rota_iv")
                    st.session_state["rota_ida_volta"] = ida_volta
                    comp_sem_ped = op_c3.checkbox("Incluir sem pedágio", value=True, key="chk_rota_sem_ped", disabled=not bool(chave_g_at))
                    btn_buscar_rota = op_c4.button("🔍 Buscar Rotas", type="primary", use_container_width=True, key="btn_buscar_rotas")

                    if origem_completa and destino_final:
                        wp_param = f"&waypoints={urllib.parse.quote('|'.join(paradas_inter))}" if paradas_inter else ""
                        url_gm = (
                            "https://www.google.com/maps/dir/?api=1"
                            f"&origin={urllib.parse.quote_plus(origem_completa)}"
                            f"&destination={urllib.parse.quote_plus(destino_final)}"
                            f"{wp_param}&travelmode=driving"
                        )
                        _, _, _, col_gm_btn = st.columns([2.1, 1.15, 1.25, 1.45])
                        col_gm_btn.link_button("🗺️ Abrir no Google Maps ↗", url_gm, use_container_width=True)
            else:
                tag_lbl = ""
                ida_volta = bool(st.session_state.get("rota_ida_volta", False))
                comp_sem_ped = True
                btn_buscar_rota = False

            if modo_viagem == "rota" and btn_buscar_rota:
                if not origem_completa or not destino_final:
                    st.warning("Informe a origem e pelo menos um destino antes de buscar as rotas.")
                else:
                    rotas_res: List[Dict[str, Any]] = []
                    aviso_fb = ""
                    with st.spinner("Buscando rotas e pedágios..."):
                        if chave_g_at:
                            try:
                                rotas_res = buscar_rotas_google(
                                    chave_g_at,
                                    origem_completa,
                                    destino_final,
                                    comparar_sem_pedagio=comp_sem_ped,
                                    toll_pass_enum=TOLL_PASS_OPCOES.get(tag_lbl, ""),
                                    intermediates=paradas_inter,
                                )
                            except Exception as exc_g:
                                aviso_fb = f"⚠️ Falha no Google Routes API ({exc_g}). Usando OSRM gratuito como reserva (sem pedágio automático)."
                        if not rotas_res:
                            try:
                                rotas_res = buscar_rotas_osrm(origem_completa, destino_final, intermediates=paradas_inter)
                            except Exception as exc_o:
                                st.error(f"Não foi possível buscar rotas: {exc_o}")
                    if aviso_fb:
                        st.warning(aviso_fb)
                    if rotas_res:
                        _registrar_endereco_historico(origem_in, num_orig)
                        _registrar_endereco_historico(destino_in, num_dest)
                        for ex_h in extras_novos:
                            if str(ex_h.get("end") or "").strip():
                                _registrar_endereco_historico(ex_h["end"], ex_h.get("num", ""))
                        st.session_state["rotas_encontradas"] = rotas_res
                        st.session_state["rota_idx_sel"] = 0
                        st.toast(f"{len(rotas_res)} rota(s) encontrada(s)!", icon="🧭")

            # Atualiza status + cota mensal gratuita no topo do expander
            if modo_viagem == "rota" and chave_g_at:
                usadas_mes = _ler_uso_cota_google()
                restantes_mes = max(0, GOOGLE_ROUTES_COTA_MENSAL - usadas_mes)
                mes_lbl = datetime.now().strftime("%m/%Y")
                cor_cota_cls = "cg-pill-ok" if restantes_mes > 200 else ("cg-pill-warn" if restantes_mes > 0 else "cg-pill-bad")
                with ph_quota_top.container():
                    qt_c1, qt_c2 = st.columns([3.8, 0.55], vertical_alignment="center")
                    qt_c1.markdown(
                        f'<div style="display:flex;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:6px;">'
                        f'<span style="font-size:0.86rem;color:#CBD5E1;">🟢 <strong>Google Routes API ativa:</strong> distância, tempo, alternativas e pedágios em R$.</span>'
                        f'<span class="cg-pill {cor_cota_cls}">🆓 {fmt_num(restantes_mes, 0)} / {fmt_num(GOOGLE_ROUTES_COTA_MENSAL, 0)} chamadas grátis restantes ({mes_lbl})</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                    with qt_c2.popover("⚙️ Cota", use_container_width=True):
                        st.caption(
                            "O Google libera **1.000 chamadas/mês grátis** na Routes API (com pedágios). "
                            "Cada busca usa **1 chamada** (ou **2** se *Incluir sem pedágio* estiver marcado e houver pedágio)."
                        )
                        novo_usadas = st.number_input(
                            f"Chamadas já usadas em {mes_lbl}",
                            min_value=0,
                            max_value=100000,
                            value=int(usadas_mes),
                            step=1,
                            key="inp_ajuste_cota_google",
                        )
                        if st.button("Salvar ajuste", type="primary", use_container_width=True, key="btn_salvar_cota_google"):
                            _definir_uso_cota_google(int(novo_usadas))
                            st.rerun()
                        st.link_button(
                            "Ver métricas reais no Google Cloud ↗",
                            "https://console.cloud.google.com/apis/api/routes.googleapis.com/metrics",
                            use_container_width=True,
                        )

            rotas_salvas: List[Dict[str, Any]] = st.session_state.get("rotas_encontradas") or []
            if modo_viagem == "rota" and rotas_salvas:
                fator_iv = 2.0 if ida_volta else 1.0
                custo_km_rod_est = min(
                    _safe_div(cfg["preco_gasolina"], cfg["consumo_rodovia_gas"]),
                    _safe_div(cfg["preco_etanol"], cfg["consumo_rodovia_eta"]),
                ) + custo_manut_km
                idx_sel_r = int(st.session_state.get("rota_idx_sel") or 0)
                if idx_sel_r >= len(rotas_salvas):
                    idx_sel_r = 0

                op_r_idxs = list(range(len(rotas_salvas)))
                def _label_rota(i_r: int) -> str:
                    rr = rotas_salvas[i_r]
                    km_t = rr["km"] * fator_iv
                    dur_t = _fmt_duracao(rr["duracao_s"] * fator_iv)
                    if rr.get("pedagio") is not None:
                        ped_t = rr["pedagio"] * fator_iv
                        tot_t = km_t * custo_km_rod_est + ped_t
                        return f"{rr['nome']} — {fmt_num(km_t, 1)} km · {dur_t} · Ped.: {fmt_brl(ped_t, 2)} · Est.: {fmt_brl(tot_t, 2)}"
                    return f"{rr['nome']} — {fmt_num(km_t, 1)} km · {dur_t} · Ped.: manual"

                sync_sel_r = st.session_state.pop("_sync_sel_rota_idx", None)
                if isinstance(sync_sel_r, int) and sync_sel_r in op_r_idxs:
                    st.session_state["sel_rota_escolhida"] = sync_sel_r
                    st.session_state["rota_idx_sel"] = sync_sel_r
                elif st.session_state.get("sel_rota_escolhida") not in op_r_idxs:
                    st.session_state["sel_rota_escolhida"] = idx_sel_r

                # Caixa 3: Seletor do caminho, ações e cards de resumo
                with st.container():
                    st.markdown('<span class="cg-pbox-host" style="display:none;"></span>', unsafe_allow_html=True)
                    sr_c1, sr_c2, sr_c3 = st.columns([3.0, 1.1, 0.7], vertical_alignment="bottom")
                    novo_idx_r = sr_c1.selectbox(
                        "Escolha o caminho (ou clique direto na linha do mapa):",
                        options=op_r_idxs,
                        format_func=_label_rota,
                        key="sel_rota_escolhida",
                    )
                    st.session_state["rota_idx_sel"] = novo_idx_r
                    rota_esc = rotas_salvas[novo_idx_r]
                    km_esc_tot = float(rota_esc["km"]) * fator_iv
                    dur_esc_tot = _fmt_duracao(float(rota_esc["duracao_s"]) * fator_iv)
                    ped_esc_raw = rota_esc.get("pedagio")
                    ped_esc_tot = (
                        float(ped_esc_raw) * fator_iv
                        if ped_esc_raw is not None
                        else float(st.session_state.get("rota_pedagio_manual", 0.0))
                    )
                    if modo_viagem == "rota":
                        if sr_c2.button("📋 Copiar p/ manual", use_container_width=True, key="btn_aplicar_rota"):
                            cfg["km_viagem"] = round(km_esc_tot, 1)
                            cfg["pedagios"] = round(ped_esc_tot, 2)
                            st.session_state["wseq"] += 1
                            st.toast(
                                f"Copiado p/ manual: {fmt_num(cfg['km_viagem'], 1)} km e pedágios de {fmt_brl(cfg['pedagios'], 2)}!",
                                icon="📋",
                            )
                            st.rerun()
                    else:
                        if sr_c2.button("✅ Usar esta rota", type="primary", use_container_width=True, key="btn_aplicar_rota"):
                            st.session_state["_sync_modo_viagem"] = "rota"
                            cfg["modo_viagem"] = "rota"
                            st.toast(f"Modo Rota ativado: {fmt_num(km_esc_tot, 1)} km nos cálculos!", icon="🧭")
                            st.rerun()
                    if sr_c3.button("Limpar", use_container_width=True, key="btn_limpar_rotas"):
                        st.session_state.pop("rotas_encontradas", None)
                        st.session_state.pop("rota_idx_sel", None)
                        st.session_state.pop("sel_rota_escolhida", None)
                        st.session_state.pop("_sync_sel_rota_idx", None)
                        st.session_state.pop("_ultimo_click_mapa_sig", None)
                        st.rerun()

                    if ped_esc_raw is not None:
                        ped_esc_lbl = fmt_brl(ped_esc_tot, 2)
                        ped_esc_sub = "Sem pedágio" if ped_esc_tot == 0 else "Estimado automático"
                    else:
                        if modo_viagem == "rota":
                            ped_m_val = st.number_input(
                                "Pedágio manual desta rota (R$) — modo gratuito OSRM",
                                min_value=0.0,
                                value=float(st.session_state.get("rota_pedagio_manual", 0.0)),
                                step=1.0,
                                format="%.2f",
                                key="inp_ped_rota_manual",
                            )
                            st.session_state["rota_pedagio_manual"] = float(ped_m_val)
                            ped_esc_tot = float(ped_m_val)
                        ped_esc_lbl = fmt_brl(ped_esc_tot, 2) if ped_esc_tot > 0 else "Manual"
                        ped_esc_sub = "Modo gratuito OSRM (editável)"

                    if modo_viagem == "rota":
                        km_v_efetivo = km_esc_tot
                        ped_efetivo = ped_esc_tot
                        origem_calculo_lbl = (
                            f"Rota: {rota_esc['nome']} {'(ida+volta)' if ida_volta else '(ida)'} · "
                            f"{fmt_num(km_v_efetivo, 1)} km · Ped.: {fmt_brl(ped_efetivo, 2)}"
                        )

                    c_comb_gas_esc = km_esc_tot * _safe_div(cfg["preco_gasolina"], cfg["consumo_rodovia_gas"])
                    c_comb_eta_esc = km_esc_tot * _safe_div(cfg["preco_etanol"], cfg["consumo_rodovia_eta"])
                    manut_rota_esc = km_esc_tot * custo_manut_km

                    custo_sm_gas_esc = c_comb_gas_esc + ped_esc_tot
                    custo_sm_eta_esc = c_comb_eta_esc + ped_esc_tot
                    custo_cm_gas_esc = custo_sm_gas_esc + manut_rota_esc
                    custo_cm_eta_esc = custo_sm_eta_esc + manut_rota_esc

                    eta_melhor_r = custo_cm_eta_esc < custo_cm_gas_esc
                    comb_vencedor = "Etanol" if eta_melhor_r else "Gasolina"
                    menor_cm = min(custo_cm_eta_esc, custo_cm_gas_esc)
                    menor_sm = min(custo_sm_eta_esc, custo_sm_gas_esc)

                    st.markdown(
                        f"""
                        <div class="cg-kpi-row-3" style="margin-top:8px;margin-bottom:8px;">
                            <div class="cg-kpi-card">
                                <div class="cg-kpi-label">📏 Distância {'(ida+volta)' if ida_volta else '(ida)'}</div>
                                <div class="cg-kpi-value">{fmt_num(km_esc_tot, 1)} km</div>
                                <div class="cg-kpi-sub">⏱️ {dur_esc_tot} · {html.escape(rota_esc['nome'])}</div>
                            </div>
                            <div class="cg-kpi-card">
                                <div class="cg-kpi-label">🪙 Pedágio</div>
                                <div class="cg-kpi-value">{ped_esc_lbl}</div>
                                <div class="cg-kpi-sub">{ped_esc_sub}</div>
                            </div>
                            <div class="cg-kpi-card win">
                                <div class="cg-kpi-label">💰 Custo Rodovia (+ pedágio) · {comb_vencedor}</div>
                                <div style="display:flex;align-items:center;justify-content:center;gap:14px;margin-top:6px;">
                                    <div style="text-align:center;">
                                        <div style="font-size:0.68rem;font-weight:700;color:#86EFAC;text-transform:uppercase;letter-spacing:0.04em;">S/ manut.</div>
                                        <div class="cg-kpi-value green" style="font-size:1.22rem;margin-top:2px;">{fmt_brl(menor_sm, 2)}</div>
                                    </div>
                                    <div style="width:1px;height:34px;background:rgba(52,211,153,0.34);"></div>
                                    <div style="text-align:center;">
                                        <div style="font-size:0.68rem;font-weight:700;color:#86EFAC;text-transform:uppercase;letter-spacing:0.04em;">C/ manut.</div>
                                        <div class="cg-kpi-value green" style="font-size:1.22rem;margin-top:2px;">{fmt_brl(menor_cm, 2)}</div>
                                    </div>
                                </div>
                                <div class="cg-kpi-sub" style="font-size:0.74rem;margin-top:6px;">Gas.: {fmt_brl(custo_sm_gas_esc, 2)} (c/ {fmt_brl(custo_cm_gas_esc, 2)}) · Eta.: {fmt_brl(custo_sm_eta_esc, 2)} (c/ {fmt_brl(custo_cm_eta_esc, 2)})</div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    st.caption(
                        f"Fonte: **{rota_esc.get('fonte', '')}** · Clique em qualquer rota no mapa para selecioná-la e ver os valores acima."
                        + (f" · Moeda retornada: {rota_esc['moeda_aviso']}" if rota_esc.get("moeda_aviso") else "")
                    )

                fig_mapa = construir_mapa_rotas(rotas_salvas, novo_idx_r, fator_iv=fator_iv)
                ev_mapa = st.plotly_chart(
                    fig_mapa,
                    use_container_width=True,
                    on_select="rerun",
                    selection_mode="points",
                    key="mapa_rotas_interativo",
                    config={"displaylogo": False, "scrollZoom": True},
                )
                components.html(
                    """
                    <script>
                    (function () {
                      try {
                        var pWin = window.parent;
                        var pDoc = pWin && pWin.document;
                        if (!pWin || !pDoc) return;

                        function definirPointer(wrap, ativo) {
                          if (!wrap) return;
                          if (ativo) {
                            wrap.classList.add('cg-route-hover');
                          } else {
                            wrap.classList.remove('cg-route-hover');
                          }
                        }

                        function hoverTextoEhRota(wrap) {
                          if (!wrap) return false;
                          var ht = wrap.querySelector('.hoverlayer .hovertext');
                          if (!ht) return false;
                          var txt = (ht.textContent || '').toLowerCase();
                          return txt.indexOf('clique para selecionar') !== -1;
                        }

                        function vincularMapaAtual() {
                          var wrap = pDoc.querySelector('div[class*="st-key-mapa_rotas_interativo"]');
                          if (!wrap) return;
                          var gd = wrap.querySelector('.js-plotly-plot');
                          if (!gd) return;

                          if (gd.dataset.cgCursorHookedV2 !== '1') {
                            gd.dataset.cgCursorHookedV2 = '1';
                            definirPointer(wrap, false);

                            if (typeof gd.on === 'function') {
                              gd.on('plotly_hover', function (ev) {
                                var pt = ev && ev.points && ev.points[0];
                                var temRota = !!(pt && pt.data && Array.isArray(pt.data.customdata) && pt.data.customdata.length > 0);
                                definirPointer(wrap, temRota);
                              });
                              gd.on('plotly_unhover', function () {
                                definirPointer(wrap, false);
                              });
                            }
                          }

                          if (wrap.dataset.cgLeaveHookedV2 !== '1') {
                            wrap.dataset.cgLeaveHookedV2 = '1';
                            wrap.addEventListener('mouseleave', function () {
                              definirPointer(wrap, false);
                            });
                          }
                        }

                        if (!pWin.__cgMapCursorWatcherV2) {
                          pWin.__cgMapCursorWatcherV2 = true;

                          pDoc.addEventListener('mousemove', function (ev) {
                            var wrap = pDoc.querySelector('div[class*="st-key-mapa_rotas_interativo"]');
                            if (!wrap) return;
                            var dentro = ev && ev.target && wrap.contains(ev.target);
                            if (!dentro) {
                              definirPointer(wrap, false);
                              return;
                            }
                            vincularMapaAtual();
                            definirPointer(wrap, hoverTextoEhRota(wrap));
                          }, { passive: true, capture: true });

                          pWin.setInterval(vincularMapaAtual, 250);
                        }

                        vincularMapaAtual();
                      } catch (_) {}
                    })();
                    </script>
                    """,
                    height=0,
                )
                pts_sel = []
                if ev_mapa is not None:
                    sel_obj = getattr(ev_mapa, "selection", None)
                    if isinstance(sel_obj, dict):
                        pts_sel = sel_obj.get("points") or []
                    elif sel_obj is not None:
                        pts_sel = getattr(sel_obj, "points", None) or []
                if pts_sel:
                    pt0 = pts_sel[0]
                    cd = pt0.get("customdata") if isinstance(pt0, dict) else getattr(pt0, "customdata", None)
                    if isinstance(cd, (list, tuple)) and cd:
                        cd = cd[0]
                    if isinstance(cd, (int, float)) and 0 <= int(cd) < len(rotas_salvas):
                        idx_clicado = int(cd)
                        sig_click = f"{idx_clicado}|{pt0.get('point_index') if isinstance(pt0, dict) else getattr(pt0, 'point_index', '')}"
                        if sig_click != st.session_state.get("_ultimo_click_mapa_sig"):
                            st.session_state["_ultimo_click_mapa_sig"] = sig_click
                            if idx_clicado != novo_idx_r:
                                st.session_state["rota_idx_sel"] = idx_clicado
                                st.session_state["_sync_sel_rota_idx"] = idx_clicado
                                st.rerun()

        if modo_viagem == "rota" and not rotas_salvas:
            km_v_efetivo = 0.0
            ped_efetivo = 0.0
            origem_calculo_lbl = "Rota por Endereço — nenhuma rota buscada ainda (busque acima para calcular)"

        # Recalcula com os valores editados (da fonte selecionada: manual ou rota)
        km_cid_gas = _safe_div(cfg["preco_gasolina"], cfg["consumo_cidade_gas"])
        km_cid_eta = _safe_div(cfg["preco_etanol"], cfg["consumo_cidade_eta"])
        km_rod_gas = _safe_div(cfg["preco_gasolina"], cfg["consumo_rodovia_gas"])
        km_rod_eta = _safe_div(cfg["preco_etanol"], cfg["consumo_rodovia_eta"])

        km_cid_gas_cm = km_cid_gas + custo_manut_km
        km_cid_eta_cm = km_cid_eta + custo_manut_km
        km_rod_gas_cm = km_rod_gas + custo_manut_km
        km_rod_eta_cm = km_rod_eta + custo_manut_km

        km_v = float(km_v_efetivo)
        ped = float(ped_efetivo)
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

        with st.expander("📋 Resumo e Comparativo (Km, Manutenção e Viagem)", expanded=False):
            # Cards KPI principais (2 linhas: 3 verdes em cima + 2 azuis embaixo)
            st.markdown(
                f"""
                <div class="cg-kpi-row-3">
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
                    <div class="cg-kpi-card {'win' if (pct_etanol_gas < breakeven_cid or pct_etanol_gas < breakeven_rod) else ''}">
                        <div class="cg-kpi-label">% Etanol / Gasolina</div>
                        <div class="cg-kpi-value {'green' if (pct_etanol_gas < breakeven_cid or pct_etanol_gas < breakeven_rod) else ''}">{fmt_num(pct_etanol_gas, 2)}%</div>
                        <div class="cg-kpi-sub">Ideal p/ seu carro: &lt;{fmt_num(breakeven_cid, 1)}% cid. · &lt;{fmt_num(breakeven_rod, 1)}% rod.</div>
                    </div>
                </div>
                <div class="cg-kpi-row-2">
                    <div class="cg-kpi-card">
                        <div class="cg-kpi-label">Manutenção por Km</div>
                        <div class="cg-kpi-value">{fmt_brl(custo_manut_km, 4)}</div>
                        <div class="cg-kpi-sub">{fmt_brl(custo_manut_km * 1000, 2)} a cada 1.000 km</div>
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

        with st.expander("📊 Gráficos Comparativos (Preço por Km e Custo da Viagem)", expanded=False):
            # Filtro rápido para exibir todas ou somente 1 barra nos gráficos
            op_barras = [
                "Todas",
                "Cidade Gasolina",
                "Cidade Etanol",
                "Rodovia Gasolina",
                "Rodovia Etanol",
            ]
            sel_barra = st.radio(
                "📊 Barras exibidas nos gráficos:",
                options=op_barras,
                index=0,
                horizontal=True,
                key=f"rad_filtro_barras_{wseq}",
            )

            cats_all = ["Cidade<br>Gasolina", "Cidade<br>Etanol", "Rodovia<br>Gasolina", "Rodovia<br>Etanol"]
            labels_all = ["Cidade Gasolina", "Cidade Etanol", "Rodovia Gasolina", "Rodovia Etanol"]
            vals_comb_all = [km_cid_gas, km_cid_eta, km_rod_gas, km_rod_eta]
            cores_comb_all = ["#38BDF8", "#4ADE80", "#38BDF8", "#4ADE80"]
            vals_man_all = [custo_manut_km] * 4
            vals_sm_v_all = [km_v * km_cid_gas, km_v * km_cid_eta, km_v * km_rod_gas, km_v * km_rod_eta]
            vals_ped_v_all = [ped] * 4
            vals_man_v_all = [dif_manut_viagem] * 4

            idxs_vis = list(range(4)) if sel_barra == "Todas" else [labels_all.index(sel_barra)]
            cats_g = [cats_all[i] for i in idxs_vis]
            vals_comb = [vals_comb_all[i] for i in idxs_vis]
            cores_comb = [cores_comb_all[i] for i in idxs_vis]
            vals_man = [vals_man_all[i] for i in idxs_vis]
            vals_sm_v = [vals_sm_v_all[i] for i in idxs_vis]
            vals_ped_v = [vals_ped_v_all[i] for i in idxs_vis]
            vals_man_v = [vals_man_v_all[i] for i in idxs_vis]
            totais_v = [a + b + c for a, b, c in zip(vals_sm_v, vals_ped_v, vals_man_v)]
            bargap_g = 0.62 if len(idxs_vis) == 1 else 0.24

            # Gráficos lado a lado
            g1, g2 = st.columns(2)

            with g1:
                fig_km = go.Figure()
                txt_km_size = 12 if len(idxs_vis) == 1 else 11
                lbls_comb_km = [fmt_brl(v, 4) for v in vals_comb]
                lbls_man_km = [fmt_brl(v, 4) for v in vals_man]
                totais_km = [a + b for a, b in zip(vals_comb, vals_man)]
                lbls_tot_km = [fmt_brl(v, 4) for v in totais_km]

                fig_km.add_trace(
                    go.Bar(
                        name="Combustível (R$/km)",
                        x=cats_g,
                        y=vals_comb,
                        marker_color=cores_comb,
                        text=lbls_comb_km,
                        customdata=list(zip(lbls_comb_km, lbls_tot_km)),
                        hovertemplate="<b>%{x}</b><br>Combustível: <b>%{customdata[0]}/km</b><br>Total c/ manut.: <b>%{customdata[1]}/km</b><extra></extra>",
                        textposition="inside",
                        insidetextanchor="middle",
                        textfont=dict(color="#0F172A", size=txt_km_size),
                    )
                )
                fig_km.add_trace(
                    go.Bar(
                        name="Manutenção (R$/km)",
                        x=cats_g,
                        y=vals_man,
                        marker_color="#F59E0B",
                        text=lbls_man_km,
                        customdata=list(zip(lbls_man_km, lbls_tot_km)),
                        hovertemplate="<b>%{x}</b><br>Manutenção: <b>%{customdata[0]}/km</b><br>Total c/ manut.: <b>%{customdata[1]}/km</b><extra></extra>",
                        textposition="inside",
                        insidetextanchor="middle",
                        textfont=dict(color="#0F172A", size=txt_km_size),
                    )
                )
                fig_km.add_trace(
                    go.Scatter(
                        x=cats_g,
                        y=totais_km,
                        mode="text",
                        text=lbls_tot_km,
                        textposition="top center",
                        showlegend=False,
                        hoverinfo="skip",
                        textfont=dict(color="#F8FAFC", size=12),
                    )
                )
                tot_km_max = max(totais_km, default=1.0)
                fig_km.update_layout(
                    barmode="stack",
                    bargap=bargap_g,
                    template="plotly_dark",
                    paper_bgcolor="rgba(10, 21, 46, 0.72)",
                    plot_bgcolor="rgba(15, 23, 42, 0.35)",
                    title="Preço por Km — Combustível + Manutenção",
                    yaxis_title="R$ / km",
                    yaxis=dict(range=[0, max(0.2, tot_km_max * 1.15)]),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
                    margin=dict(l=20, r=20, t=72, b=36),
                    height=410,
                )
                st.plotly_chart(fig_km, use_container_width=True, config={"displaylogo": False})

            with g2:
                fig_v = go.Figure()
                fig_v.add_trace(
                    go.Bar(
                        name="Combustível",
                        x=cats_g,
                        y=vals_sm_v,
                        marker_color="#38BDF8",
                        text=[fmt_brl(v, 2) if v > 0 else "" for v in vals_sm_v],
                        textposition="inside",
                        insidetextanchor="middle",
                        textfont=dict(color="#0F172A", size=12),
                    )
                )
                fig_v.add_trace(
                    go.Bar(
                        name="Pedágios",
                        x=cats_g,
                        y=vals_ped_v,
                        marker_color="#A78BFA",
                        text=[fmt_brl(v, 2) if v > 0 else "" for v in vals_ped_v],
                        textposition="inside",
                        insidetextanchor="middle",
                        textfont=dict(color="#0F172A", size=11),
                    )
                )
                fig_v.add_trace(
                    go.Bar(
                        name="Manutenção",
                        x=cats_g,
                        y=vals_man_v,
                        marker_color="#F59E0B",
                        text=[fmt_brl(v, 2) if v > 0 else "" for v in vals_man_v],
                        textposition="inside",
                        insidetextanchor="middle",
                        textfont=dict(color="#0F172A", size=12),
                    )
                )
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
                tot_v_max = max(totais_v, default=1.0)
                fig_v.update_layout(
                    barmode="stack",
                    bargap=bargap_g,
                    template="plotly_dark",
                    paper_bgcolor="rgba(10, 21, 46, 0.72)",
                    plot_bgcolor="rgba(15, 23, 42, 0.35)",
                    title=f"Custo Total da Viagem ({fmt_num(km_v, 0)} km)",
                    yaxis_title="R$",
                    yaxis=dict(range=[0, max(10.0, tot_v_max * 1.15)]),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
                    margin=dict(l=20, r=20, t=72, b=36),
                    height=410,
                )
                st.plotly_chart(fig_v, use_container_width=True, config={"displaylogo": False})

        # Simulador extra de trajeto misto
        with st.expander("🛣️ Simular trajeto misto (ex.: % Cidade e % Rodovia)"):
            pct_rod = st.slider("Percentual rodado em Rodovia (%)", min_value=0, max_value=100, value=95, step=5)
            pct_cid = 100 - pct_rod
            km_r = km_v * (pct_rod / 100.0)
            km_c = km_v * (pct_cid / 100.0)
            tot_misto_gas_sm = km_c * km_cid_gas + km_r * km_rod_gas + ped
            tot_misto_eta_sm = km_c * km_cid_eta + km_r * km_rod_eta + ped
            tot_misto_gas_cm = km_c * km_cid_gas_cm + km_r * km_rod_gas_cm + ped
            tot_misto_eta_cm = km_c * km_cid_eta_cm + km_r * km_rod_eta_cm + ped
            manut_misto = max(0.0, tot_misto_gas_cm - tot_misto_gas_sm)
            econ = abs(tot_misto_gas_cm - tot_misto_eta_cm)
            eta_vence = tot_misto_eta_cm < tot_misto_gas_cm
            melhor_misto = "Etanol" if eta_vence else "Gasolina"
            cor_sub_gas = "#A7F3D0" if not eta_vence else "#93C5FD"
            cor_sub_eta = "#A7F3D0" if eta_vence else "#93C5FD"
            cor_div_gas = "rgba(52, 211, 153, 0.25)" if not eta_vence else "rgba(56, 189, 248, 0.22)"
            cor_div_eta = "rgba(52, 211, 153, 0.25)" if eta_vence else "rgba(56, 189, 248, 0.22)"
            st.markdown(
                f"""
                <div class="cg-misto-grid">
                    <div class="cg-misto-card {'win' if not eta_vence else ''}">
                        <div class="cg-misto-label">Gasolina ({pct_cid}% cid. / {pct_rod}% rod.)</div>
                        <div style="font-size:0.75rem;color:{cor_sub_gas};margin-top:4px;opacity:0.9;">Sem manutenção</div>
                        <div class="cg-misto-val" style="margin-top:2px;">{fmt_brl(tot_misto_gas_sm, 2)}</div>
                        <div style="border-top:1px solid {cor_div_gas};margin:8px 0 6px 0;"></div>
                        <div style="font-size:0.75rem;color:{cor_sub_gas};opacity:0.88;">Com manutenção</div>
                        <div style="font-size:1.12rem;font-weight:700;color:#E2E8F0;font-variant-numeric:tabular-nums;margin-top:2px;">{fmt_brl(tot_misto_gas_cm, 2)}</div>
                    </div>
                    <div class="cg-misto-card {'win' if eta_vence else ''}">
                        <div class="cg-misto-label">Etanol ({pct_cid}% cid. / {pct_rod}% rod.)</div>
                        <div style="font-size:0.75rem;color:{cor_sub_eta};margin-top:4px;opacity:0.9;">Sem manutenção</div>
                        <div class="cg-misto-val" style="margin-top:2px;">{fmt_brl(tot_misto_eta_sm, 2)}</div>
                        <div style="border-top:1px solid {cor_div_eta};margin:8px 0 6px 0;"></div>
                        <div style="font-size:0.75rem;color:{cor_sub_eta};opacity:0.88;">Com manutenção</div>
                        <div style="font-size:1.12rem;font-weight:700;color:#E2E8F0;font-variant-numeric:tabular-nums;margin-top:2px;">{fmt_brl(tot_misto_eta_cm, 2)}</div>
                    </div>
                    <div class="cg-misto-card win">
                        <div class="cg-misto-label">Economia escolhendo {melhor_misto}</div>
                        <div style="font-size:0.75rem;color:#A7F3D0;margin-top:4px;opacity:0.9;">Igual com ou sem manutenção</div>
                        <div class="cg-misto-val" style="margin-top:2px;">{fmt_brl(econ, 2)}</div>
                        <div style="border-top:1px solid rgba(52, 211, 153, 0.25);margin:8px 0 6px 0;"></div>
                        <div style="font-size:0.75rem;color:#A7F3D0;opacity:0.88;">Custo de manutenção</div>
                        <div style="font-size:1.12rem;font-weight:700;color:#E2E8F0;font-variant-numeric:tabular-nums;margin-top:2px;">{fmt_brl(manut_misto, 2)}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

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
        if not bool(st.session_state["cfg"].get("_manut_v3_reset_completo")):
            st.session_state["df_manut"] = pd.DataFrame(MANUTENCAO_PADRAO)
            st.session_state["cfg"]["_manut_v2_migrado"] = True
            st.session_state["cfg"]["_manut_v3_reset_completo"] = True
            st.session_state["_manut_col_seq"] = int(st.session_state.get("_manut_col_seq") or 0) + 1
            st.session_state["_persist_sig_local"] = ""
            st.session_state["_persist_sig_cloud"] = ""

        manut_col_seq = int(st.session_state.get("_manut_col_seq") or 0)
        df_manut_base = st.session_state["df_manut"].copy()
        cols_manut_protegidas = {"Item", "Preço (R$)", "Intervalo (km)"}

        try:
            _st_ver_ed = tuple(int(p) for p in str(getattr(st, "__version__", "0.0")).split(".")[:2])
        except Exception:
            _st_ver_ed = (0, 0)
        _num_rows_sort_ed = "delete" if _st_ver_ed >= (1, 53) else "fixed"
        _sb_m_st = st.session_state.get("sb_busca_manut_live")
        _busca_m_ativa = bool(
            isinstance(_sb_m_st, dict) and str(_sb_m_st.get("search") or _sb_m_st.get("result") or "").strip()
        ) or bool(str(st.session_state.get("inp_busca_manut") or "").strip())

        _veic_ref_manut = (
            obter_veiculo_inmetro_exato(str(cfg.get("veiculo") or ""))
            if (INMETRO_DISPONIVEL and obter_veiculo_inmetro_exato is not None)
            else None
        )
        if _veic_ref_manut is None:
            _ref_m_cfg = cfg.get("_veiculo_ref_obj")
            if isinstance(_ref_m_cfg, dict) and str(_ref_m_cfg.get("nome") or "") == str(cfg.get("veiculo") or ""):
                _veic_ref_manut = _ref_m_cfg

        _veic_cfg_nome = str(cfg.get("veiculo") or "").strip()
        _veic_ia_key_sig = hashlib.md5(_veic_cfg_nome.encode("utf-8")).hexdigest()[:8]
        _exp_ia_manut_def = bool(st.session_state.get("_manut_ia_exp_aberto", False))
        _exp_ia_manut_kw: Dict[str, Any] = {}
        _exp_params_m = inspect.signature(st.expander).parameters
        if ("key" in _exp_params_m) and ("on_change" in _exp_params_m):
            def _ao_toggle_exp_manut_ia() -> None:
                st.session_state["_manut_ia_exp_aberto"] = bool(st.session_state.get("exp_manut_ia_main"))
            _exp_ia_manut_kw["key"] = "exp_manut_ia_main"
            _exp_ia_manut_kw["on_change"] = _ao_toggle_exp_manut_ia
            if "exp_manut_ia_main" not in st.session_state:
                _exp_ia_manut_kw["expanded"] = _exp_ia_manut_def
        else:
            _exp_ia_manut_kw["expanded"] = _exp_ia_manut_def

        with st.expander("🤖 Atualizar Tabela e Itens a Monitorar com IA (Google AI Studio + Tampermonkey)", **_exp_ia_manut_kw):
            st.markdown(
                '<div class="cg-ai-note">'
                '<span class="cg-ai-badge">Ai</span>'
                '<span>Pesquisa preços reais no Brasil, intervalos, observações técnicas e '
                '<strong>todos os itens que devem ser monitorados para possível troca</strong> (inclusive crônicos) do '
                '<strong>veículo selecionado na aba Calculadora</strong> '
                f'(<code>{html.escape(_veic_cfg_nome or "não informado")}</code>).</span>'
                '</div>',
                unsafe_allow_html=True,
            )

            ia_c1, ia_c2 = st.columns([1.85, 1.45], vertical_alignment="bottom")
            veic_ia_busca = ia_c1.text_input(
                "🚗 Veículo para pesquisar (automático da Calculadora)",
                value=_veic_cfg_nome,
                placeholder="Ex.: Ford Focus Hatch 1.6 16V Flex Manual (2009–2013)",
                key=f"inp_manut_ia_veic_{_veic_ia_key_sig}",
                on_change=lambda: st.session_state.update({"_manut_ia_exp_aberto": True}),
                help="Vem preenchido automaticamente com o carro escolhido na aba Calculadora. Você pode complementar a versão se quiser.",
            ).strip()
            obs_ia_busca = ia_c2.text_input(
                "📍 Preferência de preços / obs. (opcional)",
                value=str(st.session_state.get("_manut_ia_obs") or ""),
                placeholder="Padrão se vazio: peças online (Shopee e Mercado Livre)",
                key="inp_manut_ia_obs",
                on_change=lambda: st.session_state.update({"_manut_ia_exp_aberto": True}),
                help="Se deixar vazio, a IA pesquisa automaticamente preços médios de peças na internet (principalmente Shopee e Mercado Livre).",
            )
            st.session_state["_manut_ia_obs"] = obs_ia_busca

            if st.session_state.pop("_limpar_inp_manut_ia_pedido_esp", False):
                st.session_state["inp_manut_ia_pedido_esp"] = ""
            pedido_esp_ia = st.text_area(
                "🎯 Pedido específico para a IA (opcional)",
                value=str(st.session_state.get("_manut_ia_pedido_esp") or ""),
                placeholder="Ex.: Adicionar o item sensor de combustível (bóia) com preço, intervalo em km, tempo e observações para este carro...",
                height=68,
                key="inp_manut_ia_pedido_esp",
                on_change=lambda: st.session_state.update({"_manut_ia_exp_aberto": True}),
                help="Quando preenchido, a IA via Tampermonkey pesquisa apenas o que você pediu (ex.: adicionar um item específico ou corrigir dados de uma peça) e mescla na tabela preservando todos os demais itens.",
            ).strip()
            st.session_state["_manut_ia_pedido_esp"] = pedido_esp_ia

            op_modos_manut_ia = [
                "🔄 Atualizar todos + descobrir itens do modelo (Padrão)",
                "♻️ Montar lista completa do zero p/ o modelo",
                "➕ Só buscar itens novos/crônicos a monitorar",
            ]
            modo_ia_m_lbl = st.radio(
                "📥 Como aplicar a resposta da IA na tabela:",
                options=op_modos_manut_ia,
                index=0,
                horizontal=True,
                key="rad_manut_ia_modo",
                on_change=lambda: st.session_state.update({"_manut_ia_exp_aberto": True}),
            )
            sinc_agenda_ia = st.checkbox(
                "📅 Sincronizar também a aba Agenda ('Trocar com o Km') preservando minhas datas e km já anotados",
                value=bool(st.session_state.get("_manut_ia_sinc_agenda", True)),
                key="chk_manut_ia_sinc_agenda",
                on_change=lambda: st.session_state.update({"_manut_ia_exp_aberto": True}),
            )
            st.session_state["_manut_ia_sinc_agenda"] = sinc_agenda_ia
            if modo_ia_m_lbl.startswith("♻️"):
                modo_ia_m = "substituir"
            elif modo_ia_m_lbl.startswith("➕"):
                modo_ia_m = "adicionar"
            else:
                modo_ia_m = "atualizar"

            veic_efetivo_ia = veic_ia_busca or _veic_cfg_nome or "Carro de passeio flex no Brasil"
            if pedido_esp_ia:
                st.info(
                    f"🎯 **Modo pedido específico ativo:** a IA pesquisará exatamente o que você pediu para "
                    f"**{veic_efetivo_ia}** e o retorno será adicionado/atualizado na tabela **sem apagar os demais itens**."
                )
            prompt_manut_ia = _montar_prompt_manutencao_ia(
                veiculo_nome=veic_efetivo_ia,
                df_manut_atual=df_manut_base,
                modo_aplicacao=modo_ia_m,
                obs_extra=obs_ia_busca,
                pedido_especifico=pedido_esp_ia,
            )
            _renderizar_ponte_tampermonkey_manut(
                prompt_texto=prompt_manut_ia,
                veiculo_nome=veic_efetivo_ia,
                qtd_itens=max(1, len(df_manut_base)),
                obs_usuario=obs_ia_busca,
                pedido_especifico=pedido_esp_ia,
            )

            st.markdown("---")
            if st.session_state.pop("_limpar_ta_manut_ia_json", False):
                st.session_state["ta_manut_ia_json"] = ""
            flash_m_ia = st.session_state.pop("_manut_ia_flash", "")
            if flash_m_ia:
                st.success(flash_m_ia)

            json_manut_colado = st.text_area(
                "Cole aqui o JSON da Manutenção (Google AI Studio)",
                placeholder="Tampermonkey: o JSON retornado pelo Google AI Studio é colado aqui automaticamente (ou cole manualmente)...",
                height=100,
                key="ta_manut_ia_json",
                on_change=lambda: st.session_state.update({"_manut_ia_exp_aberto": True}),
            )
            if st.button(
                "Carregar na Tabela de Manutenção",
                type="primary",
                use_container_width=True,
                key="btn_carregar_manut_ia",
                on_click=lambda: st.session_state.update({"_manut_ia_exp_aberto": True}),
            ):
                obj_m, err_m = _reparar_e_parsear_json_ia(json_manut_colado)
                if err_m or obj_m is None:
                    st.error(err_m or "JSON inválido.")
                else:
                    try:
                        _registrar_snapshot_undo()
                        pag_m = obj_m.get("paginacao") if isinstance(obj_m, dict) else None
                        etapa_m = int(pag_m.get("etapa_atual", 1)) if isinstance(pag_m, dict) else 1
                        modo_aplicar_ef = "adicionar" if etapa_m > 1 else ("atualizar" if pedido_esp_ia else modo_ia_m)
                        df_nova_m, q_upd, q_add, resumo_ia = _aplicar_json_manutencao_ia(
                            obj_parsed=obj_m,
                            df_atual=df_manut_base,
                            veiculo_nome=veic_efetivo_ia,
                            modo_aplicacao=modo_aplicar_ef,
                        )
                        st.session_state["df_manut"] = df_nova_m
                        suf_ag_ia = ""
                        if sinc_agenda_ia:
                            df_ag_sync, ag_novos, ag_prazos, ag_rem, ag_pres = _sincronizar_agenda_total_com_manutencao(
                                st.session_state["df_agenda"],
                                df_nova_m,
                            )
                            st.session_state["df_agenda"] = df_ag_sync
                            st.session_state["_agenda_col_seq"] = int(st.session_state.get("_agenda_col_seq") or 0) + 1
                            suf_ag_ia = f" · Agenda sincronizada (+{ag_novos} novo(s), {ag_pres} anotado(s) preservado(s))"
                        cfg["_manut_perfil_veiculo"] = veic_efetivo_ia
                        cfg["_manut_perfil_resumo"] = resumo_ia
                        cfg["_manut_v2_migrado"] = True
                        cfg["_manut_v3_reset_completo"] = True
                        st.session_state["_manut_col_seq"] = manut_col_seq + 1
                        st.session_state["_manut_ia_bridge_seq"] = int(st.session_state.get("_manut_ia_bridge_seq") or 1) + 1
                        st.session_state["_persist_sig_local"] = ""
                        st.session_state["_persist_sig_cloud"] = ""
                        st.session_state["_limpar_ta_manut_ia_json"] = True
                        if pedido_esp_ia:
                            st.session_state["_limpar_inp_manut_ia_pedido_esp"] = True
                            st.session_state["_manut_ia_pedido_esp"] = ""
                        if isinstance(pag_m, dict) and pag_m.get("tem_mais"):
                            st.session_state["_manut_ia_pag_pend"] = pag_m
                        else:
                            st.session_state["_manut_ia_pag_pend"] = None
                        cab_msg_m = "Pedido específico aplicado" if pedido_esp_ia else "Tabela atualizada"
                        msg_res_m = (
                            f"✅ {cab_msg_m} para {veic_efetivo_ia}! "
                            f"({q_upd} atualizado(s), {q_add} adicionado(s), total: {len(df_nova_m)} itens{suf_ag_ia})"
                        )
                        st.session_state["_manut_ia_flash"] = msg_res_m
                        st.toast("Tabela de manutenção e Agenda atualizadas pela IA!", icon="🤖")
                        st.rerun()
                    except Exception as exc_m:
                        st.error(f"Erro ao aplicar JSON na tabela: {exc_m}")

            pag_m_pend = st.session_state.get("_manut_ia_pag_pend")
            if isinstance(pag_m_pend, dict) and pag_m_pend.get("tem_mais"):
                prox_et_m = int(pag_m_pend.get("etapa_atual", 1)) + 1
                rec_m_txt = f" ({pag_m_pend['proximo_recorte']})" if pag_m_pend.get("proximo_recorte") else ""
                st.info(f"📦 Lote parcial carregado — há mais itens pendentes{rec_m_txt}. Peça a continuação no AI Studio:")
                st.code(
                    f"Envie agora EXCLUSIVAMENTE a Etapa {prox_et_m}: retorne apenas um bloco ```json ... ``` válido com \"dados\" (próximos itens inéditos de manutenção para {veic_efetivo_ia}) e \"paginacao\" atualizada.",
                    language="text",
                )

            _res_m_ia = str(cfg.get("_manut_perfil_resumo") or "")
            if _res_m_ia.startswith("IA ("):
                st.caption(f"Última atualização por IA: **{_res_m_ia}** · Veículo: **{cfg.get('_manut_perfil_veiculo', _veic_cfg_nome)}**")
        mb_sp, mb_est, mb_comp, mb_row, mb_add, mb_rem = st.columns([1.65, 1.18, 1.05, 0.72, 0.76, 0.76], vertical_alignment="center")
        mb_sp.markdown(
            f'<div class="cg-col-bar-hint">📐 Colunas: <strong>{len(df_manut_base.columns)}</strong> · Itens: <strong>{len(df_manut_base)}</strong> · clique no título da coluna para ordenar.</div>',
            unsafe_allow_html=True,
        )
        if mb_est.button(
            "🔄 Ajustar p/ carro",
            use_container_width=True,
            key="btn_manut_ajustar_carro",
            disabled=(_veic_ref_manut is None or estimar_manutencao_por_veiculo is None),
            help=(
                "Recalcula preços, intervalos e observações estimados para o carro selecionado na aba Calculadora."
                if _veic_ref_manut is not None
                else "Selecione um carro da lista INMETRO na aba Calculadora para estimar automaticamente."
            ),
        ):
            itens_est_btn, pf_est_btn = estimar_manutencao_por_veiculo(_veic_ref_manut, MANUTENCAO_PADRAO)
            st.session_state["df_manut"] = pd.DataFrame(itens_est_btn)
            cfg["_manut_perfil_veiculo"] = _veic_ref_manut["nome"]
            cfg["_manut_perfil_resumo"] = pf_est_btn.get("resumo", "")
            st.session_state["_manut_col_seq"] = manut_col_seq + 1
            st.session_state["_persist_sig_local"] = ""
            st.session_state["_persist_sig_cloud"] = ""
            st.toast(f"Tabela ajustada para {_veic_ref_manut['marca']} {_veic_ref_manut['modelo']}!", icon="🔄")
            st.rerun()
        if mb_comp.button("📋 Completar lista", use_container_width=True, key="btn_manut_completar", help="Adiciona a coluna Tempo e todos os itens de manutenção recomendados que ainda não estiverem na sua lista, sem sobrescrever suas edições."):
            df_manut_base, qtd_novas = _completar_manutencao_padrao(df_manut_base)
            st.session_state["df_manut"] = df_manut_base
            st.session_state["_manut_col_seq"] = manut_col_seq + 1
            st.toast(f"Lista atualizada! (+{qtd_novas} item(ns) novo(s))", icon="📋")
            st.rerun()
        if mb_row.button(
            "➕ Linha",
            use_container_width=True,
            key="btn_manut_add_row",
            disabled=_busca_m_ativa,
            help="Limpe a busca para adicionar uma nova linha." if _busca_m_ativa else "Adiciona uma nova linha vazia no final da tabela.",
        ):
            nova_linha_m = {
                c: (np.nan if pd.api.types.is_numeric_dtype(df_manut_base[c]) else "")
                for c in df_manut_base.columns
            }
            df_manut_base = pd.concat([df_manut_base, pd.DataFrame([nova_linha_m])], ignore_index=True)
            st.session_state["df_manut"] = df_manut_base
            st.session_state["_manut_col_seq"] = manut_col_seq + 1
            st.toast("Nova linha adicionada!", icon="➕")
            st.rerun()

        with mb_add.popover("➕ Coluna", use_container_width=True):
            novo_nome_m = st.text_input("Nome da nova coluna", placeholder="Ex: Marca, Oficina, Garantia...", key="inp_manut_nova_col")
            novo_tipo_m = st.radio("Tipo", options=["Texto", "Número"], horizontal=True, key="rad_manut_tipo_col")
            if st.button("Adicionar", type="primary", use_container_width=True, key="btn_manut_add_col"):
                nome_c = novo_nome_m.strip()
                if not nome_c:
                    st.warning("Informe o nome da coluna.")
                elif nome_c in df_manut_base.columns:
                    st.warning(f"A coluna '{nome_c}' já existe.")
                else:
                    df_manut_base[nome_c] = np.nan if novo_tipo_m == "Número" else ""
                    st.session_state["df_manut"] = df_manut_base
                    st.session_state["_manut_col_seq"] = manut_col_seq + 1
                    st.toast(f"Coluna '{nome_c}' adicionada!", icon="➕")
                    st.rerun()
        with mb_rem.popover("🗑️ Coluna", use_container_width=True):
            cols_rem_m = [c for c in df_manut_base.columns if c not in cols_manut_protegidas]
            st.caption("As colunas **Item**, **Preço (R$)** e **Intervalo (km)** ficam protegidas pois alimentam os cálculos automáticos.")
            if cols_rem_m:
                col_del_m = st.selectbox("Coluna para remover", options=cols_rem_m, key="sel_manut_del_col")
                if st.button("Remover coluna", type="primary", use_container_width=True, key="btn_manut_del_col"):
                    df_manut_base = df_manut_base.drop(columns=[col_del_m])
                    st.session_state["df_manut"] = df_manut_base
                    st.session_state["_manut_col_seq"] = manut_col_seq + 1
                    st.toast(f"Coluna '{col_del_m}' removida!", icon="🗑️")
                    st.rerun()
            else:
                st.info("Não há colunas extras para remover.")

        # Prepara exibição de Preço (R$) como número real para ordenação numérica correta
        df_manut_view = df_manut_base.copy()
        for col_txt in ("Tempo", "Observação"):
            if col_txt in df_manut_view.columns:
                df_manut_view[col_txt] = df_manut_view[col_txt].apply(_texto_limpo_celula)
        if "Preço (R$)" in df_manut_view.columns:
            df_manut_view["Preço (R$)"] = df_manut_view["Preço (R$)"].apply(_parse_brl).astype(float)

        # Campo de busca ao vivo: filtra a tabela diretamente conforme digita (sem dropdown e sem precisar apertar Enter)
        def _buscar_itens_manut_live(termo: str) -> List[str]:
            return []

        busca_m = ""
        if SEARCHBOX_DISPONIVEL and st_searchbox is not None:
            sb_kw_m: Dict[str, Any] = {}
            _sb_p_m = _sb_params if "_sb_params" in locals() else {}
            if "style_overrides" in _sb_p_m:
                sb_kw_m["style_overrides"] = {
                    "searchbox": {
                        "control": {
                            "backgroundColor": "rgba(11, 29, 58, 0.72)",
                            "border": "1px solid rgba(56, 189, 248, 0.44)",
                            "borderColor": "rgba(56, 189, 248, 0.44)",
                            "borderRadius": "8px",
                            "boxShadow": "none",
                            "&:hover": {
                                "border": "1px solid rgba(56, 189, 248, 0.78)",
                                "borderColor": "rgba(56, 189, 248, 0.78)",
                            },
                            "&:focus-within": {
                                "border": "1px solid #38BDF8",
                                "borderColor": "#38BDF8",
                                "boxShadow": "0 0 0 1px rgba(56, 189, 248, 0.25)",
                            },
                        },
                        "menu": {"display": "none"},
                        "menuList": {"display": "none"},
                        "noOptionsMessage": {"display": "none"},
                        "dropdownIndicator": {"display": "none"},
                        "indicatorSeparator": {"display": "none"},
                        "singleValue": {"color": "#F8FAFC"},
                        "input": {"color": "#F8FAFC"},
                        "placeholder": {"color": "#7D95B2"},
                        "clearIndicator": {"color": "#94A3B8"},
                    }
                }
            if "edit_after_submit" in _sb_p_m:
                sb_kw_m["edit_after_submit"] = "current"
            st.markdown('<div class="cg-sb-label">🔎 Buscar item na manutenção</div>', unsafe_allow_html=True)
            sel_m = st_searchbox(
                _buscar_itens_manut_live,
                label=None,
                placeholder="Digite para filtrar a tabela na hora (ex.: óleo, pneu, freio, bateria, correia, 10000)...",
                default=None,
                debounce=160,
                clear_on_submit=False,
                key="sb_busca_manut_live",
                **sb_kw_m,
            )
            _sb_m_cur = st.session_state.get("sb_busca_manut_live")
            if isinstance(_sb_m_cur, dict):
                busca_m = str(_sb_m_cur.get("search") or "").strip()
            elif sel_m:
                busca_m = str(sel_m).strip()
        else:
            busca_m = st.text_input(
                "🔎 Buscar item na manutenção",
                placeholder="Digite para filtrar (ex.: óleo, pneu, freio, bateria, correia, 10000)...",
                key="inp_busca_manut",
            ).strip()

        termo_norm_m = _norm_busca(busca_m)
        if termo_norm_m:
            mask_m = df_manut_view.apply(
                lambda row: any(termo_norm_m in _norm_busca(val) for val in row.values),
                axis=1,
            )
            df_manut_exib = df_manut_view.loc[mask_m].copy()
            idxs_filtrados_m = list(df_manut_exib.index)
            st.caption(
                f"🔎 Mostrando **{len(df_manut_exib)}** de **{len(df_manut_view)}** itens para **\"{busca_m}\"** "
                "(edições de célula são salvas normalmente; limpe a busca para adicionar ou remover linhas)."
            )
            hash_busca_m = hashlib.sha256(termo_norm_m.encode("utf-8")).hexdigest()[:8]
            chave_ed_m = f"ed_manut_{wseq}_{manut_col_seq}_{hash_busca_m}"
            num_rows_m = "fixed"
        else:
            df_manut_exib = df_manut_view
            idxs_filtrados_m = []
            chave_ed_m = f"ed_manut_{wseq}_{manut_col_seq}"
            num_rows_m = _num_rows_sort_ed


        col_cfg_manut_base: Dict[str, Any] = {
            "Item": st.column_config.TextColumn("Item de manutenção", width=_col_w(280, "large")),
            "Preço (R$)": st.column_config.NumberColumn(
                "Preço (R$)",
                min_value=0.0,
                step=10.0,
                format="R$ %.2f",
                width=_col_w(130, "medium"),
                help="Valor numérico em Real (ordena numericamente: 0 primeiro na crescente e último na decrescente).",
            ),
            "Intervalo (km)": st.column_config.NumberColumn("Km que será rodado", min_value=0.0, step=1000.0, format="%.0f km", width=_col_w(150, "medium")),
            "Tempo": st.column_config.TextColumn("Tempo", width=_col_w(135, "small"), help="Prazo máximo de uso (ex.: 1 ano, 2 anos, 5 anos)."),
            "Observação": st.column_config.TextColumn("Observação", width=_col_w(640, "large")),
        }
        col_cfg_manut: Dict[str, Any] = {}
        for col_n in df_manut_exib.columns:
            if col_n in col_cfg_manut_base:
                col_cfg_manut[col_n] = col_cfg_manut_base[col_n]
            elif pd.api.types.is_numeric_dtype(df_manut_exib[col_n]):
                col_cfg_manut[col_n] = st.column_config.NumberColumn(str(col_n), width=_col_w(150, "medium"))
            else:
                col_cfg_manut[col_n] = st.column_config.TextColumn(str(col_n), width=_col_w(220, "medium"))

        df_manut_ed_view = st.data_editor(
            df_manut_exib,
            num_rows=num_rows_m,
            use_container_width=True,
            hide_index=True,
            key=chave_ed_m,
            column_config=col_cfg_manut,
        )
        df_manut_ed_parte = df_manut_ed_view.copy()
        if "Preço (R$)" in df_manut_ed_parte.columns:
            df_manut_ed_parte["Preço (R$)"] = df_manut_ed_parte["Preço (R$)"].apply(_parse_brl).astype(float)

        if termo_norm_m:
            df_manut_completo = df_manut_base.copy()
            for pos_f, idx_orig in enumerate(idxs_filtrados_m):
                if pos_f < len(df_manut_ed_parte):
                    for col_f in df_manut_ed_parte.columns:
                        df_manut_completo.at[idx_orig, col_f] = df_manut_ed_parte.iloc[pos_f][col_f]
            st.session_state["df_manut"] = df_manut_completo
            df_manut_ed = df_manut_completo
        else:
            st.session_state["df_manut"] = df_manut_ed_parte
            df_manut_ed = df_manut_ed_parte

        df_manut_calc = calcular_manutencao(df_manut_ed)
        custo_manut_km = float(df_manut_calc["Custo / km (R$)"].sum()) if not df_manut_calc.empty else 0.0

        soma_precos_ciclo = float(pd.to_numeric(df_manut_calc["Preço (R$)"], errors="coerce").fillna(0).sum()) if not df_manut_calc.empty else 0.0
        st.markdown(
            f"""
            <div class="cg-manut-kpi-row">
                <div class="cg-manut-kpi-card">
                    <div class="cg-manut-kpi-label">Total Manutenção / km</div>
                    <div class="cg-manut-kpi-value">{html.escape(fmt_brl(custo_manut_km, 4))}</div>
                </div>
                <div class="cg-manut-kpi-card">
                    <div class="cg-manut-kpi-label">A cada 1.000 km</div>
                    <div class="cg-manut-kpi-value">{html.escape(fmt_brl(custo_manut_km * 1000, 2))}</div>
                </div>
                <div class="cg-manut-kpi-card">
                    <div class="cg-manut-kpi-label">A cada 10.000 km</div>
                    <div class="cg-manut-kpi-value">{html.escape(fmt_brl(custo_manut_km * 10000, 2))}</div>
                </div>
                <div class="cg-manut-kpi-card">
                    <div class="cg-manut-kpi-label">Soma dos preços (1 ciclo cada)</div>
                    <div class="cg-manut-kpi-value">{html.escape(fmt_brl(soma_precos_ciclo, 2))}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if not df_manut_calc.empty:
            df_rank = df_manut_calc.copy()
            df_rank["Item"] = df_rank["Item"].fillna("(Sem nome)").astype(str)
            df_rank = df_rank.sort_values("Custo / km (R$)", ascending=True)
            max_x_m = float(df_rank["Custo / km (R$)"].max() or 0.0)
            fig_m = go.Figure(
                data=[
                    go.Bar(
                        y=df_rank["Item"],
                        x=df_rank["Custo / km (R$)"],
                        orientation="h",
                        marker=dict(color="#14B8F5"),
                        text=[f"{fmt_brl(v, 4)} ({p:.1f}%)" for v, p in zip(df_rank["Custo / km (R$)"], df_rank["% do Total"])],
                        textposition="outside",
                        textfont=dict(size=10, color="#CBD5E1"),
                        cliponaxis=False,
                    )
                ]
            )
            try:
                fig_m.update_traces(marker_cornerradius=3)
            except Exception:
                pass
            fig_m.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                title=dict(
                    text="Peso de Cada Item no Custo por Km (R$/km)",
                    font=dict(size=16, color="#F8FAFC"),
                    x=0.0,
                    xanchor="left",
                    pad=dict(b=6),
                ),
                xaxis=dict(
                    title=dict(text="R$ / km", font=dict(size=11.5, color="#94A3B8")),
                    tickfont=dict(size=10, color="#64748B"),
                    showgrid=False,
                    zeroline=False,
                    range=[0, max_x_m * 1.18] if max_x_m > 0 else None,
                ),
                yaxis=dict(
                    tickfont=dict(size=10.5, color="#CBD5E1"),
                    showgrid=False,
                    automargin=True,
                ),
                bargap=0.28,
                height=max(420, len(df_rank) * 17 + 96),
                margin=dict(l=12, r=86, t=46, b=46),
            )
            with st.container():
                st.markdown('<span class="cg-chart-box-host" style="display:none;"></span>', unsafe_allow_html=True)
                st.plotly_chart(fig_m, use_container_width=True, config={"displaylogo": False})

    # ==========================================================================
    # ABA 3 — AGENDA "TROCAR COM O KM"
    # ==========================================================================
    with aba_agenda:
        hoje_dt = date.today()
        ag_col_seq = int(st.session_state.get("_agenda_col_seq") or 0)
        df_ag_base = st.session_state["df_agenda"].copy()
        if any(c not in df_ag_base.columns for c in ("Última Troca (Data)", "Km da Última Troca", "Trocar a cada (meses)")):
            df_ag_base = _completar_colunas_tempo_agenda(df_ag_base, st.session_state["df_manut"])
            st.session_state["df_agenda"] = df_ag_base
        df_ag_base = df_ag_base.reset_index(drop=True)
        for _cn_ag in ("Km da Última Troca", "Trocar a cada (meses)", "Próxima Troca (km)"):
            if _cn_ag in df_ag_base.columns:
                df_ag_base[_cn_ag] = pd.to_numeric(df_ag_base[_cn_ag], errors="coerce")
        if "Data / Observação" in df_ag_base.columns:
            df_ag_base["Data / Observação"] = df_ag_base["Data / Observação"].apply(_texto_limpo_celula)

        cols_ag_protegidas = {"Item", "Última Troca (Data)", "Km da Última Troca", "Trocar a cada (meses)", "Próxima Troca (km)"}
        cols_ag_principais = {"Item", "Última Troca (Data)", "Km da Última Troca", "Trocar a cada (meses)", "Próxima Troca (km)", "Data / Observação", "Intervalo (km)"}
        cols_ag_extras_prev = [
            c for c in df_ag_base.columns
            if c not in cols_ag_principais and str(c) not in ("Preço (R$)", "Observação")
        ]
        tem_obs_ag = "Data / Observação" in df_ag_base.columns

        # Mapas de Intervalo (km), Preço (R$) e Observação da aba Manutenção
        mapa_interv_km: Dict[str, float] = {}
        mapa_preco_ag: Dict[str, float] = {}
        mapa_obs_ag: Dict[str, str] = {}
        df_m_ref = st.session_state.get("df_manut")
        if isinstance(df_m_ref, pd.DataFrame) and "Item" in df_m_ref.columns:
            for _, rm_ref in df_m_ref.iterrows():
                ch_ref = _chave_alias_agenda_manut(rm_ref.get("Item"))
                if not ch_ref:
                    continue
                if "Intervalo (km)" in df_m_ref.columns:
                    try:
                        iv_ref = float(rm_ref.get("Intervalo (km)") or 0.0)
                    except Exception:
                        iv_ref = 0.0
                    if iv_ref > 0:
                        mapa_interv_km.setdefault(ch_ref, iv_ref)
                if "Preço (R$)" in df_m_ref.columns:
                    pr_ref = _parse_brl(rm_ref.get("Preço (R$)"))
                    if pr_ref > 0:
                        mapa_preco_ag.setdefault(ch_ref, pr_ref)
                if "Observação" in df_m_ref.columns:
                    obs_m_ref = _texto_limpo_celula(rm_ref.get("Observação"))
                    if obs_m_ref:
                        mapa_obs_ag.setdefault(ch_ref, obs_m_ref)

        km_atual = float(cfg["km_atual"])
        registros_ag: List[Dict[str, Any]] = []
        qtd_venc = 0
        qtd_prox = 0
        qtd_em_dia = 0
        qtd_sem_ref = 0

        for idx_orig_ag, r in df_ag_base.iterrows():
            item_s = _texto_limpo_celula(r.get("Item"))
            if not item_s:
                continue
            _ch_item_reg = _chave_alias_agenda_manut(item_s)
            obs_s = mapa_obs_ag.get(_ch_item_reg, "") or (
                _texto_limpo_celula(r.get("Data / Observação")) if tem_obs_ag else ""
            )

            # 1) Controle por Km (usa Próxima Troca manual ou calcula Km da Última Troca + Intervalo da Manutenção)
            km_ult_raw = r.get("Km da Última Troca")
            km_ult_val: Optional[float] = None
            if km_ult_raw is not None and not (isinstance(km_ult_raw, float) and np.isnan(km_ult_raw)):
                try:
                    ku_f = float(km_ult_raw)
                    if ku_f > 0:
                        km_ult_val = ku_f
                except Exception:
                    km_ult_val = None
            km_ult_txt = f"{fmt_num(km_ult_val, 0)} km" if km_ult_val is not None else "—"

            prox_raw = r.get("Próxima Troca (km)")
            prox_val: Optional[float] = None
            if prox_raw is not None and not (isinstance(prox_raw, float) and np.isnan(prox_raw)):
                try:
                    pv_f = float(prox_raw)
                    if pv_f > 0:
                        prox_val = pv_f
                except Exception:
                    prox_val = None

            iv_km_item = mapa_interv_km.get(_chave_alias_agenda_manut(item_s), 0.0)
            if iv_km_item <= 0 and "Intervalo (km)" in df_ag_base.columns:
                try:
                    _iv_ag_fb = float(r.get("Intervalo (km)") or 0.0)
                    if not math.isnan(_iv_ag_fb) and _iv_ag_fb > 0:
                        iv_km_item = _iv_ag_fb
                except Exception:
                    pass
            alvo_status_km: Optional[float] = None
            if km_ult_val is not None and iv_km_item > 0:
                alvo_status_km = km_ult_val + iv_km_item
            prox_val = alvo_status_km

            falta_km: Optional[float] = None
            grupo_km: Optional[int] = None
            if alvo_status_km is not None and alvo_status_km > 0:
                falta_km = alvo_status_km - km_atual
                grupo_km = 0 if falta_km < 0 else (1 if falta_km <= 5000 else 2)

            if alvo_status_km is not None and alvo_status_km > 0:
                prox_km_txt = f"{fmt_num(alvo_status_km, 0)} km"
            else:
                prox_km_txt = "—"

            # 2) Controle por Data / Tempo (meses editáveis)
            ult_dt = _parse_data_br(r.get("Última Troca (Data)"))
            meses_raw = r.get("Trocar a cada (meses)")
            meses_val: Optional[int] = None
            if meses_raw is not None and not (isinstance(meses_raw, float) and np.isnan(meses_raw)):
                try:
                    m_f = float(meses_raw)
                    if m_f > 0:
                        meses_val = int(round(m_f))
                except Exception:
                    meses_val = None

            ult_dt_txt = ult_dt.strftime("%d/%m/%Y") if ult_dt else "—"
            cada_txt = f"{meses_val} {'mês' if meses_val == 1 else 'meses'}" if meses_val else "—"
            prox_dt: Optional[date] = None
            dias_faltam: Optional[int] = None
            grupo_tempo: Optional[int] = None
            prox_dt_txt = "—"
            tempo_badge_html = '<span style="color:#64748B;">—</span>'
            tempo_status_txt = "—"
            tempo_ed_txt = "—"

            if ult_dt is not None and meses_val is not None and meses_val > 0:
                prox_dt = _somar_meses(ult_dt, meses_val)
                prox_dt_txt = prox_dt.strftime("%d/%m/%Y")
                dias_faltam = (prox_dt - hoje_dt).days
                if dias_faltam < 0:
                    grupo_tempo = 0
                    txt_t = f"Vencido há {_fmt_dias_restantes(dias_faltam)}"
                    tempo_badge_html = f'<span class="cg-pill cg-pill-bad">{html.escape(txt_t)}</span>'
                    tempo_status_txt = txt_t
                    tempo_ed_txt = f"🔴 {prox_dt_txt} · {txt_t}"
                elif dias_faltam == 0:
                    grupo_tempo = 1
                    txt_t = "Vence hoje!"
                    tempo_badge_html = '<span class="cg-pill cg-pill-warn">Vence hoje!</span>'
                    tempo_status_txt = txt_t
                    tempo_ed_txt = f"🟡 {prox_dt_txt} · {txt_t}"
                elif dias_faltam <= 45:
                    grupo_tempo = 1
                    txt_t = f"Faltam {_fmt_dias_restantes(dias_faltam)}"
                    tempo_badge_html = f'<span class="cg-pill cg-pill-warn">{html.escape(txt_t)}</span>'
                    tempo_status_txt = txt_t
                    tempo_ed_txt = f"🟡 {prox_dt_txt} · {txt_t}"
                else:
                    grupo_tempo = 2
                    txt_t = f"Faltam {_fmt_dias_restantes(dias_faltam)}"
                    tempo_badge_html = f'<span class="cg-pill cg-pill-ok">{html.escape(txt_t)}</span>'
                    tempo_status_txt = txt_t
                    tempo_ed_txt = f"🟢 {prox_dt_txt} · {txt_t}"

            # 3) Status geral combinado (Km + Tempo — o que vencer primeiro)
            grupos_validos = [g for g in (grupo_km, grupo_tempo) if g is not None]
            if grupos_validos:
                grupo_ord = min(grupos_validos)
                if grupo_ord == 0:
                    qtd_venc += 1
                elif grupo_ord == 1:
                    qtd_prox += 1
                else:
                    qtd_em_dia += 1
            else:
                grupo_ord = 3
                qtd_sem_ref += 1

            # Monta badge geral de status (mostrando Km na Troca + Km que será rodado e quanto falta)
            partes_status_txt: List[str] = []
            if grupo_km is not None and falta_km is not None and alvo_status_km is not None:
                alvo_txt = f"{fmt_num(alvo_status_km, 0)} km"
                if falta_km < 0:
                    km_badge = f'<span class="cg-pill cg-pill-bad">{alvo_txt} · Vencido ({fmt_num(abs(falta_km), 0)} km)</span>'
                    partes_status_txt.append(f"{alvo_txt} · Vencido ({fmt_num(abs(falta_km), 0)} km)")
                    badge_geral_ed = f"🔴 {alvo_txt} · Vencido ({fmt_num(abs(falta_km), 0)} km)"
                elif falta_km <= 5000:
                    km_badge = f'<span class="cg-pill cg-pill-warn">{alvo_txt} · Faltam {fmt_num(falta_km, 0)} km</span>'
                    partes_status_txt.append(f"{alvo_txt} · Faltam {fmt_num(falta_km, 0)} km")
                    badge_geral_ed = f"🟡 {alvo_txt} · Faltam {fmt_num(falta_km, 0)} km"
                else:
                    km_badge = f'<span class="cg-pill cg-pill-ok">{alvo_txt} · Faltam {fmt_num(falta_km, 0)} km</span>'
                    partes_status_txt.append(f"{alvo_txt} · Faltam {fmt_num(falta_km, 0)} km")
                    badge_geral_ed = f"🟢 {alvo_txt} · Faltam {fmt_num(falta_km, 0)} km"
            else:
                km_badge = ""
                badge_geral_ed = "🔵 Definir km"

            if km_badge:
                badge_geral = km_badge
            else:
                badge_geral = '<span class="cg-pill cg-pill-info">Definir km</span>'
                partes_status_txt.append("Definir km")

            # Score de ordenação dentro do grupo (aproxima 1 mês ~ 1.000 km para priorizar o mais próximo)
            scores_urg: List[float] = []
            if dias_faltam is not None:
                scores_urg.append(dias_faltam / 30.0)
            if falta_km is not None:
                scores_urg.append(falta_km / 1000.0)
            score_ord = min(scores_urg) if scores_urg else float("inf")
            chave_ord = (grupo_ord, score_ord, _norm_busca(item_s))

            extras_vals: Dict[str, Any] = {}
            for ce in cols_ag_extras_prev:
                val_ce = r.get(ce)
                extras_vals[ce] = None if (val_ce is None or (isinstance(val_ce, float) and np.isnan(val_ce))) else val_ce

            registros_ag.append(
                {
                    "orig_idx": int(idx_orig_ag),
                    "chave_ord": chave_ord,
                    "grupo_ord": grupo_ord,
                    "item_s": item_s,
                    "ult_dt_iso": ult_dt.isoformat() if ult_dt else "",
                    "ult_dt_txt": ult_dt_txt,
                    "km_ult_val": km_ult_val,
                    "km_ult_txt": km_ult_txt,
                    "meses_val": meses_val,
                    "cada_txt": cada_txt,
                    "prox_dt_iso": prox_dt.isoformat() if prox_dt else "",
                    "prox_dt_txt": prox_dt_txt,
                    "dias_faltam": dias_faltam,
                    "tempo_badge_html": tempo_badge_html,
                    "tempo_status_txt": tempo_status_txt,
                    "tempo_ed_txt": tempo_ed_txt,
                    "prox_val": prox_val,
                    "prox_km_txt": prox_km_txt,
                    "falta_km": falta_km,
                    "km_badge": km_badge,
                    "badge_geral": badge_geral,
                    "badge_geral_ed": badge_geral_ed,
                    "status_txt": " · ".join(partes_status_txt),
                    "obs_s": obs_s,
                    "extras_vals": extras_vals,
                }
            )
        registros_ag.sort(key=lambda x: x["chave_ord"])

        # Resumo rápido de prioridades no topo da Agenda (cards arredondados no padrão da Imagem 2)
        st.markdown(
            f"""
            <div class="cg-manut-kpi-row" style="margin:4px 0 12px 0;">
                <div class="cg-manut-kpi-card">
                    <div class="cg-manut-kpi-label">🔴 Vencidos</div>
                    <div class="cg-manut-kpi-value">{qtd_venc}</div>
                </div>
                <div class="cg-manut-kpi-card">
                    <div class="cg-manut-kpi-label">🟡 Próximos (km ou data)</div>
                    <div class="cg-manut-kpi-value">{qtd_prox}</div>
                </div>
                <div class="cg-manut-kpi-card">
                    <div class="cg-manut-kpi-label">🟢 Em dia</div>
                    <div class="cg-manut-kpi-value">{qtd_em_dia}</div>
                </div>
                <div class="cg-manut-kpi-card">
                    <div class="cg-manut-kpi-label">🔵 Definir data / km</div>
                    <div class="cg-manut-kpi-value">{qtd_sem_ref}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        def _montar_card_item_urg(ug: Dict[str, Any]) -> str:
            g_ord = ug["grupo_ord"]
            cor_lbl = "Atrasado!" if g_ord == 0 else ("Próximo!" if g_ord == 1 else "Mais próximo")
            if g_ord == 0:
                card_st = (
                    "border:1.5px solid rgba(248,113,113,0.82);"
                    "box-shadow:0 4px 18px rgba(239,68,68,0.16),inset 0 1px 0 rgba(254,202,202,0.08);"
                )
                lbl_cor = "#FCA5A5"
            elif g_ord == 1:
                card_st = (
                    "border:1.5px solid rgba(251,191,36,0.72);"
                    "box-shadow:0 4px 18px rgba(245,158,11,0.14),inset 0 1px 0 rgba(253,230,138,0.08);"
                )
                lbl_cor = "#FDE68A"
            else:
                card_st = "border:1px solid rgba(56,189,248,0.44);"
                lbl_cor = "#7DD3FC"

            # Linha principal: sempre quilometragem prevista + badge de quanto falta
            if ug["prox_km_txt"] != "—" and ug["falta_km"] is not None:
                km_val_html = f'<div class="cg-misto-val" style="font-size:1.38rem;margin-top:6px;">{html.escape(ug["prox_km_txt"])}</div>'
                f_km = float(ug["falta_km"])
                if f_km < 0:
                    km_pill = f'<span class="cg-pill cg-pill-bad">Vencido ({fmt_num(abs(f_km), 0)} km)</span>'
                elif f_km <= 5000:
                    km_pill = f'<span class="cg-pill cg-pill-warn">Faltam {fmt_num(f_km, 0)} km</span>'
                else:
                    km_pill = f'<span class="cg-pill cg-pill-ok">Faltam {fmt_num(f_km, 0)} km</span>'
            else:
                km_val_html = '<div class="cg-misto-val" style="font-size:1.12rem;margin-top:6px;color:#94A3B8;">Km não definido</div>'
                km_pill = '<span class="cg-pill cg-pill-info">Definir km</span>'

            # Linha inferior: sempre data da troca + tempo restante conforme a data
            if ug["prox_dt_txt"] != "—" and ug["tempo_badge_html"] and "cg-pill" in ug["tempo_badge_html"]:
                dt_bloco = (
                    f'<div style="margin-top:10px;padding-top:8px;border-top:1px solid rgba(148,163,184,0.18);'
                    f'width:100%;display:flex;flex-direction:column;align-items:center;gap:5px;">'
                    f'<div style="font-size:0.82rem;color:#BFDBFE;font-weight:600;">Data: {html.escape(ug["prox_dt_txt"])}</div>'
                    f'{ug["tempo_badge_html"]}'
                    f'</div>'
                )
            else:
                dt_bloco = (
                    '<div style="margin-top:10px;padding-top:8px;border-top:1px solid rgba(148,163,184,0.18);'
                    'width:100%;text-align:center;font-size:0.80rem;color:#64748B;">Data: —</div>'
                )

            return (
                f'<div class="cg-misto-card" style="flex:0 1 calc((100% - 28px) / 3);min-width:260px;max-width:440px;'
                f'display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;'
                f'padding:18px 16px;min-height:158px;box-sizing:border-box;{card_st}">'
                f'<div class="cg-misto-label" style="color:{lbl_cor};text-align:center;">{cor_lbl} · {html.escape(ug["item_s"])}</div>'
                f'{km_val_html}'
                f'<div style="margin-top:7px;">{km_pill}</div>'
                f'{dt_bloco}'
                f'</div>'
            )

        # Mostra um card para cada item vencido (por quilometragem ou por tempo/data);
        # quando não houver nenhum vencido, não exibe nenhum bloco.
        vencidos_ag = [x for x in registros_ag if x["grupo_ord"] == 0]
        if vencidos_ag:
            cards_urg = [_montar_card_item_urg(ug_v) for ug_v in vencidos_ag]
            st.markdown(
                f'<div class="cg-vencidos-grid" style="display:flex;flex-wrap:wrap;justify-content:center;align-items:stretch;'
                f'margin:0 0 16px 0;padding-bottom:0;gap:14px;">{"".join(cards_urg)}</div>',
                unsafe_allow_html=True,
            )

        # Exportação Excel da Agenda (preserva exatamente o mesmo esquema de colunas)
        ag_export_rows: List[Dict[str, Any]] = []
        for reg in registros_ag:
            row_exp: Dict[str, Any] = {
                "Item": reg["item_s"],
                "Status Geral": reg["status_txt"],
                "Tempo Restante": reg["tempo_status_txt"],
                "Km na Troca": reg["km_ult_val"],
                "Próxima Troca (km)": reg["prox_val"],
                "A cada": reg["cada_txt"],
                "Última Troca (Data)": reg["ult_dt_txt"],
                "Próxima Troca (Data)": reg["prox_dt_txt"],
                "Observação": reg["obs_s"],
            }
            for ce in cols_ag_extras_prev:
                row_exp[ce] = reg["extras_vals"].get(ce)
            ag_export_rows.append(row_exp)
        df_agenda_calc = pd.DataFrame(ag_export_rows)

        # Cabeçalho + barra de ações diretamente acima da tabela unificada editável
        st.markdown(
            '<div style="font-weight:700;font-size:0.95rem;color:#7DD3FC;margin:4px 0 6px 0;">📅 Agenda Unificada de Revisões (Tempo & Quilometragem)</div>',
            unsafe_allow_html=True,
        )
        _busca_a_ativa = bool(str(st.session_state.get("inp_busca_agenda") or "").strip())
        _ag_status_sujo = bool(st.session_state.get("_agenda_status_sujo", False))
        if _ag_status_sujo:
            if st.button("", key="btn_ag_refresh_status"):
                st.session_state["_agenda_snap_seq"] = int(st.session_state.get("_agenda_snap_seq") or 0) + 1
                st.session_state["_agenda_status_sujo"] = False
                st.rerun()
        ab_sp, ab_sync, ab_row, ab_add, ab_rem = st.columns([1.85, 1.55, 0.72, 0.76, 0.76], vertical_alignment="center")
        ab_sp.markdown(
            f'<div class="cg-col-bar-hint">📐 Colunas: <strong>{len(df_ag_base.columns)}</strong> · Itens: <strong>{len(df_ag_base)}</strong> · edite direto na tabela (Status, Tempo e Próx. Data são automáticos).</div>',
            unsafe_allow_html=True,
        )
        if ab_sync.button(
            "🔄 Sincronizar c/ Manutenção",
            use_container_width=True,
            key="btn_ag_sync_manut",
            help="Substitui os itens e o prazo ('A cada') pelos da aba Manutenção, preservando dados próprios (Última Troca, Km na Troca, Próx. Troca (km), Observação e colunas extras).",
        ):
            st.session_state["_ag_sync_confirmar"] = True

        if ab_row.button(
            "➕ Linha",
            use_container_width=True,
            key="btn_ag_add_row",
            disabled=_busca_a_ativa,
            help="Limpe a busca para adicionar uma nova linha." if _busca_a_ativa else "Adiciona uma nova linha vazia no final da tabela.",
        ):
            nova_linha_a = {
                c: (np.nan if pd.api.types.is_numeric_dtype(df_ag_base[c]) else (None if c == "Última Troca (Data)" else ""))
                for c in df_ag_base.columns
            }
            df_ag_base = pd.concat([df_ag_base, pd.DataFrame([nova_linha_a])], ignore_index=True)
            st.session_state["df_agenda"] = df_ag_base
            st.session_state["_agenda_col_seq"] = ag_col_seq + 1
            st.session_state.pop("_agenda_order_sig", None)
            st.session_state.pop("_agenda_order_idxs", None)
            st.toast("Nova linha adicionada!", icon="➕")
            st.rerun()

        with ab_add.popover("➕ Coluna", use_container_width=True):
            novo_nome_a = st.text_input("Nome da nova coluna", placeholder="Ex: Oficina, Custo, Status...", key="inp_ag_nova_col")
            novo_tipo_a = st.radio("Tipo", options=["Texto", "Número"], horizontal=True, key="rad_ag_tipo_col")
            if st.button("Adicionar", type="primary", use_container_width=True, key="btn_ag_add_col"):
                nome_ca = novo_nome_a.strip()
                if not nome_ca:
                    st.warning("Informe o nome da coluna.")
                elif nome_ca in df_ag_base.columns:
                    st.warning(f"A coluna '{nome_ca}' já existe.")
                else:
                    df_ag_base[nome_ca] = np.nan if novo_tipo_a == "Número" else ""
                    st.session_state["df_agenda"] = df_ag_base
                    st.session_state["_agenda_col_seq"] = ag_col_seq + 1
                    st.session_state.pop("_agenda_order_sig", None)
                    st.session_state.pop("_agenda_order_idxs", None)
                    st.toast(f"Coluna '{nome_ca}' adicionada!", icon="➕")
                    st.rerun()

        with ab_rem.popover("🗑️ Coluna", use_container_width=True):
            cols_rem_a = [c for c in df_ag_base.columns if c not in cols_ag_protegidas]
            st.caption("As colunas **Item**, **Última Troca (Data)**, **Km da Última Troca**, **Trocar a cada (meses)** e **Próxima Troca (km)** ficam protegidas pois alimentam os cálculos automáticos.")
            if cols_rem_a:
                col_del_a = st.selectbox("Coluna para remover", options=cols_rem_a, key="sel_ag_del_col")
                if st.button("Remover coluna", type="primary", use_container_width=True, key="btn_ag_del_col"):
                    df_ag_base = df_ag_base.drop(columns=[col_del_a])
                    st.session_state["df_agenda"] = df_ag_base
                    st.session_state["_agenda_col_seq"] = ag_col_seq + 1
                    st.session_state.pop("_agenda_order_sig", None)
                    st.session_state.pop("_agenda_order_idxs", None)
                    st.toast(f"Coluna '{col_del_a}' removida!", icon="🗑️")
                    st.rerun()
            else:
                st.info("Não há colunas extras para remover.")

        # Painel de confirmação antes de substituir os dados pela aba Manutenção
        if st.session_state.get("_ag_sync_confirmar"):
            _, _prev_tot, _prev_pres, _prev_rem, _prev_nov = _sincronizar_agenda_total_com_manutencao(
                df_ag_base, st.session_state["df_manut"]
            )
            st.warning(
                f"⚠️ **Confirmar sincronização com a tabela de Manutenção?**\n\n"
                f"Todos os **itens**, **Km que será rodado** e o prazo (**A cada**) da Agenda serão **substituídos** exatamente pelos **{_prev_tot}** item(ns) da aba **Manutenção** "
                f"({_prev_nov} novo(s) serão adicionados e {_prev_rem} fora da Manutenção serão removidos).\n\n"
                f"As informações não puxadas da Manutenção (**Km na Troca**, **Última Troca (Data)**, **Observação** e colunas extras) "
                f"serão **preservadas** nos **{_prev_pres}** item(ns) correspondentes."
            )
            cf_ok, cf_cancel, _cf_sp = st.columns([1.35, 0.75, 2.5])
            if cf_ok.button("✅ Confirmar sincronização", type="primary", use_container_width=True, key="btn_ag_sync_confirm_yes"):
                df_ag_sync, n_tot, n_pres, n_rem, n_nov = _sincronizar_agenda_total_com_manutencao(
                    df_ag_base, st.session_state["df_manut"]
                )
                st.session_state["df_agenda"] = df_ag_sync.reset_index(drop=True)
                st.session_state["_agenda_col_seq"] = ag_col_seq + 1
                st.session_state["_ag_sync_confirmar"] = False
                st.session_state.pop("_agenda_order_sig", None)
                st.session_state.pop("_agenda_order_idxs", None)
                st.toast(
                    f"Agenda sincronizada! {n_tot} itens ({n_pres} preservados, {n_nov} novos, {n_rem} removidos).",
                    icon="🔄",
                )
                st.rerun()
            if cf_cancel.button("Cancelar", use_container_width=True, key="btn_ag_sync_confirm_no"):
                st.session_state["_ag_sync_confirmar"] = False
                st.rerun()

        busca_a = st.text_input(
            "🔎 Buscar item na agenda",
            placeholder="Digite para filtrar (ex.: óleo, bateria, pneu, freio, 234000, 12/2026)...",
            key="inp_busca_agenda",
        ).strip()
        termo_norm_a = _norm_busca(busca_a)

        # Ordem estável por urgência enquanto o usuário edita (evita linhas pulando / perda de foco)
        _sig_ord_ag = (wseq, ag_col_seq, len(df_ag_base))
        _ord_salva = st.session_state.get("_agenda_order_idxs")
        if (
            st.session_state.get("_agenda_order_sig") != _sig_ord_ag
            or not isinstance(_ord_salva, list)
            or len(_ord_salva) != len(df_ag_base)
            or sorted(_ord_salva) != list(range(len(df_ag_base)))
        ):
            _idxs_urg = [reg["orig_idx"] for reg in registros_ag]
            _set_urg = set(_idxs_urg)
            _idxs_vazios = [i for i in range(len(df_ag_base)) if i not in _set_urg]
            _ord_salva = _idxs_urg + _idxs_vazios
            st.session_state["_agenda_order_sig"] = _sig_ord_ag
            st.session_state["_agenda_order_idxs"] = _ord_salva

        mapa_reg_por_idx = {reg["orig_idx"]: reg for reg in registros_ag}
        col_status_ag = f"Status Geral (vs {fmt_num(km_atual, 0)} km)"
        col_tempo_ag = "Próx. Troca (Data / Tempo)"
        col_km_rodado_ag = "Km que será rodado"
        col_preco_ag = "Preço (R$)"

        col_map_ag: Dict[str, str] = {
            "Item": "Item",
            "Km na Troca": "Km da Última Troca",
            col_km_rodado_ag: "__MANUT_INTERVALO_KM__",
            "A cada": "Trocar a cada (meses)",
            "Última Troca (Data)": "Última Troca (Data)",
            col_preco_ag: "__MANUT_PRECO__",
            "Observação": "__MANUT_OBS__",
        }
        for ce in cols_ag_extras_prev:
            col_map_ag[str(ce)] = str(ce)

        ag_snap_seq = int(st.session_state.get("_agenda_snap_seq") or 0)
        hash_busca_a = hashlib.sha256(termo_norm_a.encode("utf-8")).hexdigest()[:8] if termo_norm_a else ""
        _manut_ref_sig_atual = (
            tuple(sorted(mapa_interv_km.items())),
            tuple(sorted(mapa_preco_ag.items())),
            tuple(sorted(mapa_obs_ag.items())),
        )
        _self_manut_sig = st.session_state.get("_agenda_self_manut_sig")
        _snap_manut_sig_salvo = st.session_state.get("_agenda_snap_manut_sig")
        if _self_manut_sig is not None and _manut_ref_sig_atual == _self_manut_sig and _snap_manut_sig_salvo is not None:
            _manut_sig_para_snap = _snap_manut_sig_salvo
        else:
            _manut_sig_para_snap = _manut_ref_sig_atual
        sig_snap_ag = (
            wseq,
            ag_col_seq,
            ag_snap_seq,
            hash_busca_a,
            round(km_atual, 1),
            _manut_sig_para_snap,
        )

        # Mantém o DataFrame de entrada do st.data_editor 100% estável enquanto o usuário edita células:
        # evita remount/reset de scroll/pisca-pisca no Glide Data Grid. KPIs, cards, persistência e Excel
        # continuam sendo atualizados imediatamente a partir de st.session_state["df_agenda"].
        _snap_prev_df = st.session_state.get("_agenda_ed_snap")
        if (
            st.session_state.get("_agenda_snap_sig") != sig_snap_ag
            or not isinstance(_snap_prev_df, pd.DataFrame)
            or col_preco_ag not in _snap_prev_df.columns
            or "Observação" not in _snap_prev_df.columns
            or not isinstance(st.session_state.get("_agenda_base_df"), pd.DataFrame)
        ):
            linhas_ed_ag: List[Dict[str, Any]] = []
            idxs_exib_orig: List[int] = []
            for idx_r in _ord_salva:
                r_raw = df_ag_base.iloc[idx_r]
                reg_r = mapa_reg_por_idx.get(idx_r)
                item_v = _texto_limpo_celula(r_raw.get("Item"))
                ch_item_v = _chave_alias_agenda_manut(item_v)
                ult_dt_r = _parse_data_br(r_raw.get("Última Troca (Data)"))
                ult_dt_ed = ult_dt_r.strftime("%d/%m/%Y") if ult_dt_r is not None else ""
                obs_v = mapa_obs_ag.get(ch_item_v, "") or (
                    _texto_limpo_celula(r_raw.get("Data / Observação")) if tem_obs_ag else ""
                )

                iv_km_exib = mapa_interv_km.get(ch_item_v, 0.0)
                if iv_km_exib <= 0 and "Intervalo (km)" in df_ag_base.columns:
                    try:
                        _iv_fb_e = float(r_raw.get("Intervalo (km)") or 0.0)
                        if not math.isnan(_iv_fb_e) and _iv_fb_e > 0:
                            iv_km_exib = _iv_fb_e
                    except Exception:
                        pass
                pr_exib = mapa_preco_ag.get(ch_item_v, 0.0)
                row_disp: Dict[str, Any] = {
                    "Item": item_v,
                    col_status_ag: reg_r["badge_geral_ed"] if reg_r else "🔵 Definir item",
                    col_tempo_ag: reg_r["tempo_ed_txt"] if reg_r else "—",
                    "Km na Troca": r_raw.get("Km da Última Troca"),
                    col_km_rodado_ag: iv_km_exib if iv_km_exib > 0 else np.nan,
                    "A cada": r_raw.get("Trocar a cada (meses)"),
                    "Última Troca (Data)": ult_dt_ed,
                    col_preco_ag: pr_exib if pr_exib > 0 else np.nan,
                    "Observação": obs_v,
                }
                for ce in cols_ag_extras_prev:
                    row_disp[str(ce)] = r_raw.get(ce)

                if termo_norm_a and not any(termo_norm_a in _norm_busca(v) for v in row_disp.values()):
                    continue
                linhas_ed_ag.append(row_disp)
                idxs_exib_orig.append(idx_r)

            cols_ordem_ag = ["Item", col_status_ag, col_tempo_ag, "Km na Troca", col_km_rodado_ag, "Última Troca (Data)", "A cada", col_preco_ag, "Observação"]
            cols_ordem_ag.extend(str(ce) for ce in cols_ag_extras_prev)

            df_ag_ed_snap = pd.DataFrame(linhas_ed_ag, columns=cols_ordem_ag)
            for _cn_disp in ("Km na Troca", col_km_rodado_ag, "A cada", col_preco_ag):
                df_ag_ed_snap[_cn_disp] = pd.to_numeric(df_ag_ed_snap[_cn_disp], errors="coerce")

            st.session_state["_agenda_snap_sig"] = sig_snap_ag
            st.session_state["_agenda_snap_manut_sig"] = _manut_ref_sig_atual
            st.session_state["_agenda_self_manut_sig"] = None
            st.session_state["_agenda_ed_snap"] = df_ag_ed_snap
            st.session_state["_agenda_base_df"] = df_ag_base.copy().reset_index(drop=True)
            st.session_state["_agenda_base_manut_df"] = (
                df_m_ref.copy().reset_index(drop=True) if isinstance(df_m_ref, pd.DataFrame) else None
            )
            st.session_state["_agenda_exib_idxs"] = idxs_exib_orig
            st.session_state["_agenda_col_map"] = col_map_ag
            st.session_state["_agenda_status_sujo"] = False
            _ag_status_sujo = False
        else:
            df_ag_ed_snap = _snap_prev_df

        if termo_norm_a:
            st.caption(
                f"🔎 Mostrando **{len(df_ag_ed_snap)}** de **{len(df_ag_base)}** itens para **\"{busca_a}\"** "
                "(edições de célula são salvas normalmente; limpe a busca para adicionar ou remover linhas)."
            )
            chave_ed_a = f"ed_agenda_{wseq}_{ag_col_seq}_{ag_snap_seq}_{hash_busca_a}"
            num_rows_a = "fixed"
        else:
            chave_ed_a = f"ed_agenda_{wseq}_{ag_col_seq}_{ag_snap_seq}"
            num_rows_a = _num_rows_sort_ed

        def _parse_num_ou_nan(val_in: Any) -> float:
            if val_in is None or str(val_in).strip() == "":
                return float("nan")
            try:
                f_val = float(val_in)
                return float("nan") if math.isnan(f_val) else f_val
            except Exception:
                return float("nan")

        def _cb_editar_agenda_unificada(ed_key: str) -> None:
            delta_a = st.session_state.get(ed_key) or {}
            if not isinstance(delta_a, dict):
                return
            ed_rows = delta_a.get("edited_rows") or {}
            add_rows = delta_a.get("added_rows") or []
            del_rows = delta_a.get("deleted_rows") or []
            base_snap = st.session_state.get("_agenda_base_df")
            if isinstance(base_snap, pd.DataFrame):
                df_cur = base_snap.copy().reset_index(drop=True)
            else:
                df_cur = st.session_state["df_agenda"].copy().reset_index(drop=True)
            for _cn in ("Km da Última Troca", "Trocar a cada (meses)", "Próxima Troca (km)", "Intervalo (km)"):
                if _cn in df_cur.columns:
                    df_cur[_cn] = pd.to_numeric(df_cur[_cn], errors="coerce")

            base_manut_snap = st.session_state.get("_agenda_base_manut_df")
            if isinstance(base_manut_snap, pd.DataFrame):
                df_m_cur = base_manut_snap.copy().reset_index(drop=True)
            elif isinstance(st.session_state.get("df_manut"), pd.DataFrame):
                df_m_cur = st.session_state["df_manut"].copy().reset_index(drop=True)
            else:
                df_m_cur = None
            alterou_manut = False
            if isinstance(df_m_cur, pd.DataFrame):
                if "Intervalo (km)" in df_m_cur.columns:
                    df_m_cur["Intervalo (km)"] = pd.to_numeric(df_m_cur["Intervalo (km)"], errors="coerce")
                if "Preço (R$)" in df_m_cur.columns:
                    df_m_cur["Preço (R$)"] = df_m_cur["Preço (R$)"].apply(_parse_brl).astype(float)
                if "Observação" in df_m_cur.columns:
                    df_m_cur["Observação"] = df_m_cur["Observação"].apply(_texto_limpo_celula)
            mapa_idx_m_cb: Dict[str, int] = {}
            if isinstance(df_m_cur, pd.DataFrame) and "Item" in df_m_cur.columns:
                for _im, _rm in df_m_cur.iterrows():
                    _ch_m = _chave_alias_agenda_manut(_rm.get("Item"))
                    if _ch_m:
                        mapa_idx_m_cb.setdefault(_ch_m, int(_im))

            if not ed_rows and not add_rows and not del_rows:
                st.session_state["df_agenda"] = df_cur
                if isinstance(df_m_cur, pd.DataFrame):
                    st.session_state["df_manut"] = df_m_cur
                st.session_state["_agenda_self_manut_sig"] = None
                st.session_state["_agenda_status_sujo"] = False
                return

            idxs_map = list(st.session_state.get("_agenda_exib_idxs") or [])
            cmap = dict(st.session_state.get("_agenda_col_map") or {})

            for pos_s, changes in ed_rows.items():
                try:
                    pos_i = int(pos_s)
                except Exception:
                    continue
                if pos_i < 0 or pos_i >= len(idxs_map):
                    continue
                orig_i = idxs_map[pos_i]
                if orig_i < 0 or orig_i >= len(df_cur) or not isinstance(changes, dict):
                    continue
                iv_km_pendente = None
                tem_iv_km_pendente = False
                preco_pendente = None
                tem_preco_pendente = False
                obs_pendente = ""
                tem_obs_pendente = False
                for col_disp, novo_v in changes.items():
                    col_b = cmap.get(str(col_disp))
                    if not col_b:
                        continue
                    if col_b == "__MANUT_INTERVALO_KM__":
                        iv_km_pendente = _parse_num_ou_nan(novo_v)
                        tem_iv_km_pendente = True
                        continue
                    if col_b == "__MANUT_PRECO__":
                        preco_pendente = _parse_num_ou_nan(novo_v)
                        tem_preco_pendente = True
                        continue
                    if col_b == "__MANUT_OBS__":
                        obs_pendente = _texto_limpo_celula(novo_v)
                        tem_obs_pendente = True
                        continue
                    if col_b not in df_cur.columns:
                        continue
                    if col_b == "Última Troca (Data)":
                        dt_p = _parse_data_br(novo_v)
                        df_cur.at[orig_i, col_b] = dt_p.isoformat() if dt_p is not None else None
                    elif col_b in ("Km da Última Troca", "Próxima Troca (km)", "Trocar a cada (meses)"):
                        df_cur.at[orig_i, col_b] = _parse_num_ou_nan(novo_v)
                    elif col_b in ("Item", "Data / Observação"):
                        df_cur.at[orig_i, col_b] = _texto_limpo_celula(novo_v)
                    elif pd.api.types.is_numeric_dtype(df_cur[col_b]):
                        df_cur.at[orig_i, col_b] = _parse_num_ou_nan(novo_v)
                    else:
                        df_cur.at[orig_i, col_b] = _texto_limpo_celula(novo_v)
                _ch_ag_it = _chave_alias_agenda_manut(df_cur.at[orig_i, "Item"]) if "Item" in df_cur.columns else ""
                if tem_iv_km_pendente:
                    _val_iv_clean = 0.0 if (iv_km_pendente is None or math.isnan(iv_km_pendente)) else max(0.0, float(iv_km_pendente))
                    if isinstance(df_m_cur, pd.DataFrame) and "Intervalo (km)" in df_m_cur.columns and _ch_ag_it in mapa_idx_m_cb:
                        df_m_cur.at[mapa_idx_m_cb[_ch_ag_it], "Intervalo (km)"] = _val_iv_clean
                        alterou_manut = True
                    else:
                        if "Intervalo (km)" not in df_cur.columns:
                            df_cur["Intervalo (km)"] = np.nan
                        df_cur.at[orig_i, "Intervalo (km)"] = _val_iv_clean if _val_iv_clean > 0 else np.nan
                if tem_preco_pendente:
                    _val_pr_clean = 0.0 if (preco_pendente is None or math.isnan(preco_pendente)) else round(max(0.0, float(preco_pendente)), 2)
                    if isinstance(df_m_cur, pd.DataFrame) and "Preço (R$)" in df_m_cur.columns and _ch_ag_it in mapa_idx_m_cb:
                        df_m_cur.at[mapa_idx_m_cb[_ch_ag_it], "Preço (R$)"] = _val_pr_clean
                        alterou_manut = True
                if tem_obs_pendente:
                    if isinstance(df_m_cur, pd.DataFrame) and "Observação" in df_m_cur.columns and _ch_ag_it in mapa_idx_m_cb:
                        df_m_cur.at[mapa_idx_m_cb[_ch_ag_it], "Observação"] = obs_pendente
                        if "Data / Observação" in df_cur.columns:
                            df_cur.at[orig_i, "Data / Observação"] = ""
                        alterou_manut = True
                    else:
                        if "Data / Observação" not in df_cur.columns:
                            df_cur["Data / Observação"] = ""
                        df_cur.at[orig_i, "Data / Observação"] = obs_pendente

            mudou_estrutura = False
            if add_rows:
                novas_add: List[Dict[str, Any]] = []
                for rd in add_rows:
                    if not isinstance(rd, dict):
                        continue
                    nova_r: Dict[str, Any] = {
                        c: (np.nan if pd.api.types.is_numeric_dtype(df_cur[c]) else (None if c == "Última Troca (Data)" else ""))
                        for c in df_cur.columns
                    }
                    iv_add_val = None
                    tem_iv_add = False
                    pr_add_val = None
                    tem_pr_add = False
                    obs_add_val = ""
                    tem_obs_add = False
                    for col_disp, novo_v in rd.items():
                        col_b = cmap.get(str(col_disp))
                        if not col_b:
                            continue
                        if col_b == "__MANUT_INTERVALO_KM__":
                            iv_add_val = _parse_num_ou_nan(novo_v)
                            tem_iv_add = True
                            continue
                        if col_b == "__MANUT_PRECO__":
                            pr_add_val = _parse_num_ou_nan(novo_v)
                            tem_pr_add = True
                            continue
                        if col_b == "__MANUT_OBS__":
                            obs_add_val = _texto_limpo_celula(novo_v)
                            tem_obs_add = True
                            continue
                        if col_b not in df_cur.columns:
                            continue
                        if col_b == "Última Troca (Data)":
                            dt_p = _parse_data_br(novo_v)
                            nova_r[col_b] = dt_p.isoformat() if dt_p is not None else None
                        elif col_b in ("Km da Última Troca", "Próxima Troca (km)", "Trocar a cada (meses)"):
                            nova_r[col_b] = _parse_num_ou_nan(novo_v)
                        elif col_b in ("Item", "Data / Observação"):
                            nova_r[col_b] = _texto_limpo_celula(novo_v)
                        elif pd.api.types.is_numeric_dtype(df_cur[col_b]):
                            nova_r[col_b] = _parse_num_ou_nan(novo_v)
                        else:
                            nova_r[col_b] = _texto_limpo_celula(novo_v)
                    _ch_add_it = _chave_alias_agenda_manut(nova_r.get("Item"))
                    if tem_iv_add:
                        _val_iv_add = 0.0 if (iv_add_val is None or math.isnan(iv_add_val)) else max(0.0, float(iv_add_val))
                        if isinstance(df_m_cur, pd.DataFrame) and "Intervalo (km)" in df_m_cur.columns and _ch_add_it in mapa_idx_m_cb:
                            df_m_cur.at[mapa_idx_m_cb[_ch_add_it], "Intervalo (km)"] = _val_iv_add
                            alterou_manut = True
                        else:
                            if "Intervalo (km)" not in df_cur.columns:
                                df_cur["Intervalo (km)"] = np.nan
                            nova_r["Intervalo (km)"] = _val_iv_add if _val_iv_add > 0 else np.nan
                    if tem_pr_add:
                        _val_pr_add = 0.0 if (pr_add_val is None or math.isnan(pr_add_val)) else round(max(0.0, float(pr_add_val)), 2)
                        if isinstance(df_m_cur, pd.DataFrame) and "Preço (R$)" in df_m_cur.columns and _ch_add_it in mapa_idx_m_cb:
                            df_m_cur.at[mapa_idx_m_cb[_ch_add_it], "Preço (R$)"] = _val_pr_add
                            alterou_manut = True
                    if tem_obs_add:
                        if isinstance(df_m_cur, pd.DataFrame) and "Observação" in df_m_cur.columns and _ch_add_it in mapa_idx_m_cb:
                            df_m_cur.at[mapa_idx_m_cb[_ch_add_it], "Observação"] = obs_add_val
                            alterou_manut = True
                        else:
                            if "Data / Observação" not in df_cur.columns:
                                df_cur["Data / Observação"] = ""
                            nova_r["Data / Observação"] = obs_add_val
                    novas_add.append(nova_r)
                if novas_add:
                    df_cur = pd.concat([df_cur, pd.DataFrame(novas_add, columns=df_cur.columns)], ignore_index=True)
                    mudou_estrutura = True

            if del_rows:
                orig_dels = []
                for pos_d in del_rows:
                    try:
                        pd_i = int(pos_d)
                    except Exception:
                        continue
                    if 0 <= pd_i < len(idxs_map):
                        orig_dels.append(idxs_map[pd_i])
                if orig_dels:
                    df_cur = df_cur.drop(index=[i for i in orig_dels if i in df_cur.index]).reset_index(drop=True)
                    mudou_estrutura = True

            if alterou_manut and isinstance(df_m_cur, pd.DataFrame):
                st.session_state["df_manut"] = df_m_cur
                st.session_state["_manut_col_seq"] = int(st.session_state.get("_manut_col_seq") or 0) + 1
                _iv_sig_n: Dict[str, float] = {}
                _pr_sig_n: Dict[str, float] = {}
                _obs_sig_n: Dict[str, str] = {}
                for _, _rm_n in df_m_cur.iterrows():
                    _ch_n = _chave_alias_agenda_manut(_rm_n.get("Item"))
                    if not _ch_n:
                        continue
                    if "Intervalo (km)" in df_m_cur.columns:
                        try:
                            _iv_n = float(_rm_n.get("Intervalo (km)") or 0.0)
                        except Exception:
                            _iv_n = 0.0
                        if _iv_n > 0:
                            _iv_sig_n.setdefault(_ch_n, _iv_n)
                    if "Preço (R$)" in df_m_cur.columns:
                        _pr_n = _parse_brl(_rm_n.get("Preço (R$)"))
                        if _pr_n > 0:
                            _pr_sig_n.setdefault(_ch_n, _pr_n)
                    if "Observação" in df_m_cur.columns:
                        _obs_n = _texto_limpo_celula(_rm_n.get("Observação"))
                        if _obs_n:
                            _obs_sig_n.setdefault(_ch_n, _obs_n)
                st.session_state["_agenda_self_manut_sig"] = (
                    tuple(sorted(_iv_sig_n.items())),
                    tuple(sorted(_pr_sig_n.items())),
                    tuple(sorted(_obs_sig_n.items())),
                )

            st.session_state["df_agenda"] = df_cur
            st.session_state["_agenda_status_sujo"] = True
            if mudou_estrutura:
                st.session_state.pop("_agenda_order_sig", None)
                st.session_state.pop("_agenda_order_idxs", None)

        _kw_item_pin: Dict[str, Any] = (
            {"pinned": True}
            if "pinned" in inspect.signature(st.column_config.TextColumn).parameters
            else {}
        )
        col_cfg_ag: Dict[str, Any] = {
            "Item": st.column_config.TextColumn("Item", width=_col_w(280, "large"), **_kw_item_pin),
            col_status_ag: st.column_config.TextColumn(
                col_status_ag,
                width=_col_w(280, "large"),
                help="Calculado automaticamente como (Km na Troca + Km que será rodado) comparado ao Km atual do veículo.",
            ),
            col_tempo_ag: st.column_config.TextColumn(
                col_tempo_ag,
                width=_col_w(300, "large"),
                help="Calculado automaticamente com base em Última Troca (Data) + A cada (meses). Exibe a data prevista e o tempo restante.",
            ),
            "Km na Troca": st.column_config.NumberColumn(
                "Km na Troca",
                min_value=0.0,
                step=1000.0,
                format="%.0f km",
                width=_col_w(135, "small"),
                help="Quilometragem que o carro estava quando você trocou a peça. O Status Geral calcula automaticamente (Km na Troca + Intervalo da Manutenção - Km atual).",
            ),
            col_km_rodado_ag: st.column_config.NumberColumn(
                col_km_rodado_ag,
                min_value=0.0,
                step=1000.0,
                format="%.0f km",
                width=_col_w(150, "medium"),
                help="Editável aqui e sincronizado automaticamente com a coluna 'Km que será rodado' da aba Manutenção.",
            ),
            "A cada": st.column_config.NumberColumn(
                "A cada",
                min_value=0,
                step=1,
                format="%d meses",
                width=_col_w(120, "small"),
                help="Prazo em meses para a próxima troca (sincronizado da aba Manutenção ou editável manualmente).",
            ),
            "Última Troca (Data)": st.column_config.TextColumn(
                "Última Troca (Data)",
                width=_col_w(160, "medium"),
                help="Aceita 11/12/2026, 11/12/26, 11122026, 111226 ou hoje.",
            ),
            col_preco_ag: st.column_config.NumberColumn(
                "Preço (R$)",
                min_value=0.0,
                step=10.0,
                format="R$ %.2f",
                width=_col_w(130, "medium"),
                help="Editável aqui e sincronizado automaticamente com a coluna 'Preço (R$)' da aba Manutenção.",
            ),
            "Observação": st.column_config.TextColumn(
                "Observação",
                width=_col_w(520, "large"),
                help="Puxada automaticamente da aba Manutenção; editável aqui e sincronizada de volta.",
            ),
        }
        for ce in cols_ag_extras_prev:
            if str(ce) in df_ag_ed_snap.columns and pd.api.types.is_numeric_dtype(df_ag_ed_snap[str(ce)]):
                col_cfg_ag[str(ce)] = st.column_config.NumberColumn(str(ce), width=_col_w(150, "medium"))
            else:
                col_cfg_ag[str(ce)] = st.column_config.TextColumn(str(ce), width=_col_w(220, "medium"))

        st.data_editor(
            df_ag_ed_snap,
            num_rows=num_rows_a,
            use_container_width=True,
            hide_index=True,
            key=chave_ed_a,
            column_config=col_cfg_ag,
            disabled=[col_status_ag, col_tempo_ag],
            on_change=_cb_editar_agenda_unificada,
            args=(chave_ed_a,),
        )

    # ==========================================================================
    # ABA 4 — FICHA TÉCNICA COMPLETA (CARROS NA WEB / IA + TAMPERMONKEY)
    # ==========================================================================
    with aba_ficha:
        _ficha_salva = cfg.get("_ficha_tecnica_ia")
        _tem_ficha = isinstance(_ficha_salva, dict) and bool(_ficha_salva.get("veiculo") or _ficha_salva.get("motor") or _ficha_salva.get("geral"))
        _veic_ft_cfg = str(cfg.get("veiculo") or "").strip()
        _veic_ft_sig = hashlib.md5(_veic_ft_cfg.encode("utf-8")).hexdigest()[:8]

        _exp_ft_def = bool(st.session_state.get("_ficha_ia_exp_aberto", not _tem_ficha))
        _exp_ft_kw: Dict[str, Any] = {}
        _exp_p_ft = inspect.signature(st.expander).parameters
        if ("key" in _exp_p_ft) and ("on_change" in _exp_p_ft):
            def _ao_toggle_exp_ft() -> None:
                st.session_state["_ficha_ia_exp_aberto"] = bool(st.session_state.get("exp_ficha_ia_main"))
            _exp_ft_kw["key"] = "exp_ficha_ia_main"
            _exp_ft_kw["on_change"] = _ao_toggle_exp_ft
            if "exp_ficha_ia_main" not in st.session_state:
                _exp_ft_kw["expanded"] = _exp_ft_def
        else:
            _exp_ft_kw["expanded"] = _exp_ft_def

        with st.expander("🤖 Buscar Ficha Técnica Completa com IA (Google AI Studio + Tampermonkey)", **_exp_ft_kw):
            st.markdown(
                '<div class="cg-ai-note">'
                '<span class="cg-ai-badge">Ai</span>'
                '<span>Puxa <strong>Resumo Geral</strong>, <strong>Motor</strong>, <strong>Transmissão</strong>, '
                '<strong>Suspensão</strong>, <strong>Freios</strong>, <strong>Direção</strong>, <strong>Pneus</strong>, '
                '<strong>Dimensões</strong>, <strong>Aerodinâmica</strong>, <strong>Desempenho</strong>, '
                '<strong>Consumo</strong>, <strong>Autonomia</strong>, <strong>Equipamentos</strong> e <strong>Fotos</strong> '
                f'para o veículo (<code>{html.escape(_veic_ft_cfg or "não informado")}</code>).</span>'
                '</div>',
                unsafe_allow_html=True,
            )

            ft_c1, ft_c2 = st.columns([1.95, 1.35], vertical_alignment="bottom")
            veic_ft_in = ft_c1.text_input(
                "🚗 Veículo para ficha técnica (automático da Calculadora)",
                value=_veic_ft_cfg,
                placeholder="Ex.: Ford Focus GL 1.6 16V Flex 2013",
                key=f"inp_ficha_ia_veic_{_veic_ft_sig}",
                on_change=lambda: st.session_state.update({"_ficha_ia_exp_aberto": True}),
            ).strip()
            obs_ft_in = ft_c2.text_input(
                "📍 Versão / detalhe extra (opcional)",
                value=str(st.session_state.get("_ficha_ia_obs") or ""),
                placeholder="Ex.: hatch, manual 5 marchas, flex...",
                key="inp_ficha_ia_obs",
                on_change=lambda: st.session_state.update({"_ficha_ia_exp_aberto": True}),
            )
            st.session_state["_ficha_ia_obs"] = obs_ft_in

            aplicar_cons_ft = st.checkbox(
                "⛽ Também atualizar nome do carro e consumo (Cidade/Rodovia) na aba Calculadora",
                value=bool(st.session_state.get("_ficha_ia_apl_consumo", True)),
                key="chk_ficha_ia_apl_consumo",
                on_change=lambda: st.session_state.update({"_ficha_ia_exp_aberto": True}),
            )
            st.session_state["_ficha_ia_apl_consumo"] = aplicar_cons_ft

            veic_ft_efetivo = veic_ft_in or _veic_ft_cfg
            if veic_ft_efetivo:
                prompt_ft = _montar_prompt_ficha_tecnica_ia(veic_ft_efetivo, obs_ft_in)
                _renderizar_ponte_tampermonkey_ficha(
                    prompt_texto=prompt_ft,
                    veiculo_nome=veic_ft_efetivo,
                    obs_usuario=obs_ft_in,
                )
            else:
                st.info("✍️ Digite acima o nome do veículo para liberar o botão do Google AI Studio.")

            st.markdown("---")
            if st.session_state.pop("_limpar_ta_ficha_ia_json", False):
                st.session_state["ta_ficha_ia_json"] = ""
            flash_ft_ia = st.session_state.pop("_ficha_ia_flash", "")
            if flash_ft_ia:
                st.success(flash_ft_ia)

            json_ft_colado = st.text_area(
                "Cole aqui o JSON da Ficha Técnica (Google AI Studio)",
                placeholder="Tampermonkey: o JSON completo da Ficha Técnica é colado aqui automaticamente (ou cole manualmente)...",
                height=100,
                key="ta_ficha_ia_json",
                on_change=lambda: st.session_state.update({"_ficha_ia_exp_aberto": True}),
            )
            if st.button(
                "Carregar Ficha Técnica",
                type="primary",
                use_container_width=True,
                key="btn_carregar_ficha_ia",
                on_click=lambda: st.session_state.update({"_ficha_ia_exp_aberto": True}),
            ):
                _raw_ft_in = json_ft_colado if (json_ft_colado and json_ft_colado.strip()) else str(st.session_state.get("ta_ficha_ia_json") or "")
                obj_ft, err_ft = _reparar_e_parsear_json_ia(_raw_ft_in)
                if err_ft or obj_ft is None:
                    st.error(err_ft or "JSON inválido.")
                else:
                    try:
                        _registrar_snapshot_undo()
                        ficha_norm = _normalizar_ficha_tecnica_ia(obj_ft, veic_ft_efetivo)
                        cfg["_ficha_tecnica_ia"] = ficha_norm
                        suf_c_ft = ""
                        if aplicar_cons_ft:
                            nome_ft_fin = str(ficha_norm.get("veiculo") or "").strip() or veic_ft_efetivo
                            if nome_ft_fin:
                                cfg["veiculo"] = nome_ft_fin
                            cn = ficha_norm.get("consumo_numerico") or {}
                            if cn.get("cidade_gas"):
                                cfg["consumo_cidade_gas"] = float(cn["cidade_gas"])
                            if cn.get("rodovia_gas"):
                                cfg["consumo_rodovia_gas"] = float(cn["rodovia_gas"])
                            if cn.get("cidade_eta"):
                                cfg["consumo_cidade_eta"] = float(cn["cidade_eta"])
                            if cn.get("rodovia_eta"):
                                cfg["consumo_rodovia_eta"] = float(cn["rodovia_eta"])
                            if any(cn.get(k) for k in ("cidade_gas", "rodovia_gas", "cidade_eta", "rodovia_eta")):
                                cfg.pop("_veiculo_ref_obj", None)
                                cfg["_consumo_ia_info"] = {
                                    "veiculo": cfg["veiculo"],
                                    "combustivel": str((ficha_norm.get("geral") or {}).get("Combustível") or ""),
                                    "cid_gas": cn.get("cidade_gas"),
                                    "rod_gas": cn.get("rodovia_gas"),
                                    "cid_eta": cn.get("cidade_eta"),
                                    "rod_eta": cn.get("rodovia_eta"),
                                    "fonte": ficha_norm.get("fonte") or "Ficha Técnica IA",
                                    "observacao": "",
                                    "atualizado_em": ficha_norm.get("data_referencia") or "",
                                }
                                st.session_state["wseq"] += 1
                                suf_c_ft = " · Consumo aplicado na Calculadora!"
                        st.session_state["_ficha_ia_bridge_seq"] = int(st.session_state.get("_ficha_ia_bridge_seq") or 1) + 1
                        st.session_state["_persist_sig_local"] = ""
                        st.session_state["_persist_sig_cloud"] = ""
                        st.session_state["_limpar_ta_ficha_ia_json"] = True
                        st.session_state["_ficha_ia_exp_aberto"] = False
                        st.session_state["_ficha_ia_flash"] = f"✅ Ficha Técnica carregada para {ficha_norm.get('veiculo', veic_ft_efetivo)}!{suf_c_ft}"
                        st.toast(f"Ficha Técnica de {ficha_norm.get('veiculo', veic_ft_efetivo)} carregada!", icon="📋")
                        st.rerun()
                    except Exception as exc_ft:
                        st.error(f"Erro ao carregar ficha técnica: {exc_ft}")

        if _tem_ficha:
            _geral_ft_exp = dict(_ficha_salva.get("geral") or {})
            _atualizar_fipe_historico_mensal_auto(_ficha_salva, _geral_ft_exp)
            _geral_ft_exp = dict(_ficha_salva.get("geral") or {})
            _cod_fipe_exp, _ = _extrair_cod_ano_fipe(_ficha_salva, _geral_ft_exp)
            _exp_fipe_def = bool(st.session_state.get("_fipe_hist_exp_aberto", False))
            _exp_fipe_kw: Dict[str, Any] = {}
            _exp_p_fp = inspect.signature(st.expander).parameters
            if ("key" in _exp_p_fp) and ("on_change" in _exp_p_fp):
                def _ao_toggle_exp_fipe() -> None:
                    st.session_state["_fipe_hist_exp_aberto"] = bool(st.session_state.get("exp_fipe_hist_main"))
                _exp_fipe_kw["key"] = "exp_fipe_hist_main"
                _exp_fipe_kw["on_change"] = _ao_toggle_exp_fipe
                if "exp_fipe_hist_main" not in st.session_state:
                    _exp_fipe_kw["expanded"] = _exp_fipe_def
            else:
                _exp_fipe_kw["expanded"] = _exp_fipe_def

            _lbl_exp_fipe = f"📈 Histórico Tabela FIPE — Cód. {_cod_fipe_exp}" if _cod_fipe_exp else "📈 Histórico Tabela FIPE"
            with st.expander(_lbl_exp_fipe, **_exp_fipe_kw):
                _renderizar_grafico_historico_fipe(_ficha_salva, _geral_ft_exp)
            _renderizar_html_ficha_tecnica(_ficha_salva)
        else:
            st.info("👆 Clique em **Abrir Google AI Studio e Buscar Ficha Técnica Completa ↗** acima para preencher todos os dados técnicos, equipamentos e fotos deste veículo.")

    # ==========================================================================
    # ABA 4 — SALVAR / IMPORTAR / EXPORTAR
    # ==========================================================================
    with aba_dados:
        pacote = _montar_pacote_dados(cfg)
        _salvar_dados_persistidos(pacote, forcar_cloud=False)

        cfg_gh_info = _ler_config_github_persist()
        erro_cloud = str(st.session_state.get("_persist_erro_cloud") or "")
        ult_cloud = str(st.session_state.get("_persist_ultimo_cloud") or "")
        ult_local = str(st.session_state.get("_persist_ultimo_salvo") or "")

        sc1, sc2 = st.columns([3.2, 1.0], vertical_alignment="center")
        if cfg_gh_info["token"]:
            if erro_cloud:
                sc1.warning(
                    f"⚠️ **Erro ao gravar no GitHub** (`{cfg_gh_info['repo']}` · branch `{cfg_gh_info['branch']}`): {erro_cloud}. "
                    "Os dados continuam salvos localmente nesta sessão."
                )
            else:
                txt_hr = f" (último save: `{ult_cloud.replace('T', ' ')}`)" if ult_cloud else ""
                sc1.success(
                    f"☁️ **Gravação permanente ATIVA para sua conta!** Tudo que você altera é salvo isoladamente no GitHub "
                    f"(`{cfg_gh_info['repo']}` · branch `{cfg_gh_info['branch']}` · `{cfg_gh_info['path']}` — não reinicia o app){txt_hr}."
                )
            if sc2.button("☁️ Salvar agora", use_container_width=True, key="btn_salvar_nuvem_agora"):
                _salvar_dados_persistidos(_montar_pacote_dados(cfg), forcar_cloud=True)
                if st.session_state.get("_persist_erro_cloud"):
                    st.error(f"Falha ao salvar: {st.session_state['_persist_erro_cloud']}")
                else:
                    st.toast("Dados gravados na nuvem (GitHub)!", icon="☁️")
                    st.rerun()
        else:
            txt_hr_l = f" · último save local: `{ult_local.replace('T', ' ')}`" if ult_local else ""
            sc1.info(
                f"🟡 **Salvamento automático local ativo**{txt_hr_l}. "
                "Como o Streamlit Cloud reinicia a memória quando hiberna, adicione `GITHUB_TOKEN` nos **Secrets** do Streamlit Cloud "
                "para gravar **para sempre** automaticamente no branch `dados` do seu GitHub (sem reiniciar o app)."
            )
            if sc2.button("💾 Salvar local", use_container_width=True, key="btn_salvar_local_agora"):
                _salvar_dados_persistidos(_montar_pacote_dados(cfg), forcar_cloud=True)
                st.toast("Dados salvos localmente!", icon="💾")
            with st.expander("🔑 Como ativar a gravação permanente no Streamlit Cloud (1 minuto, grátis)"):
                st.markdown(
                    "1. No GitHub, vá em **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.\n"
                    f"2. Selecione apenas o repositório **`{cfg_gh_info['repo']}`** e marque **Repository permissions → Contents: Read and write**.\n"
                    "3. No Streamlit Cloud (**Manage app → Settings → Secrets**), adicione:\n"
                    "```toml\n"
                    'GITHUB_TOKEN = "github_pat_SEU_TOKEN_AQUI"\n'
                    "```\n"
                    "Pronto! O site cria automaticamente o branch **`dados`** com o arquivo **`dados_salvos.json`** e passa a salvar tudo para sempre (veículo, preços, consumos, manutenção, agenda, notas, favoritos e histórico)."
                )

        nome_arq = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(cfg["veiculo"])).strip("_") or "meu_carro"
        bytes_json = json.dumps(pacote, ensure_ascii=False, indent=2).encode("utf-8")
        cfg_excel = {**cfg, "km_viagem": km_v, "pedagios": ped}
        bytes_xlsx = gerar_excel_completo(cfg_excel, df_resumo_export, df_manut_calc, df_agenda_calc)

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
                    _aplicar_pacote_estado(raw)
                    _salvar_dados_persistidos(_montar_pacote_dados(st.session_state["cfg"]), forcar_cloud=True)
                    st.session_state["wseq"] += 1
                    st.session_state["_ultimo_bkp_carro"] = sig
                    st.toast("Backup restaurado e salvo!", icon="✅")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Erro ao ler o backup: {exc}")

        rb_c1, rb_c2 = st.columns([1.4, 1.4])
        if rb_c1.button("🗑️ Zerar todos os dados (começar do zero)", use_container_width=True, key="btn_zerar_dados_conta"):
            st.session_state["cfg"] = dict(CONFIG_NOVA_CONTA)
            st.session_state["df_manut"] = pd.DataFrame(columns=COLUNAS_MANUT_PADRAO)
            st.session_state["df_agenda"] = pd.DataFrame(columns=COLUNAS_AGENDA_PADRAO)
            _salvar_enderecos_usuario([], [])
            st.session_state["_persist_sig_local"] = ""
            st.session_state["_persist_sig_cloud"] = ""
            st.session_state.pop("_undo_stack", None)
            st.session_state.pop("_ultimo_veiculo_inmetro_aplicado", None)
            _salvar_dados_persistidos(_montar_pacote_dados(st.session_state["cfg"]), forcar_cloud=True)
            st.session_state["wseq"] += 1
            st.session_state["_manut_col_seq"] = int(st.session_state.get("_manut_col_seq") or 0) + 1
            st.session_state["_agenda_col_seq"] = int(st.session_state.get("_agenda_col_seq") or 0) + 1
            st.session_state.pop("_ultimo_bkp_carro", None)
            st.toast("Todos os dados desta conta foram zerados!", icon="🗑️")
            st.rerun()
        if rb_c2.button("↺ Carregar exemplo do Ford Focus 2013", use_container_width=True, key="btn_carregar_focus_exemplo"):
            st.session_state["cfg"] = dict(CONFIG_PADRAO)
            st.session_state["df_manut"] = pd.DataFrame(MANUTENCAO_PADRAO)
            st.session_state["df_agenda"] = pd.DataFrame(AGENDA_PADRAO)
            st.session_state["_persist_sig_local"] = ""
            st.session_state["_persist_sig_cloud"] = ""
            _salvar_dados_persistidos(_montar_pacote_dados(st.session_state["cfg"]), forcar_cloud=True)
            st.session_state["wseq"] += 1
            st.session_state["_manut_col_seq"] = int(st.session_state.get("_manut_col_seq") or 0) + 1
            st.session_state["_agenda_col_seq"] = int(st.session_state.get("_agenda_col_seq") or 0) + 1
            st.session_state.pop("_ultimo_bkp_carro", None)
            st.toast("Dados de exemplo do Ford Focus 2013 carregados!", icon="↺")
            st.rerun()

    # Atualiza histórico de Desfazer e só reescreve o cabeçalho se algum dado dele tiver mudado
    _registrar_snapshot_undo()
    _html_hdr_fim, _sig_hdr_fim = _gerar_html_header(st.session_state["cfg"])
    if _sig_hdr_fim != _sig_hdr_ini:
        ph_header.markdown(_html_hdr_fim, unsafe_allow_html=True)

    components.html(
        """
        <script>
        (function () {
          try {
            var pWin = window.parent;
            var pDoc = pWin && pWin.document;
            if (!pWin || !pDoc) return;
            if (pWin.__cgUndoKeyHookV1) return;
            pWin.__cgUndoKeyHookV1 = true;

            var lastTs = 0;
            pDoc.addEventListener('keydown', function (ev) {
              var key = (ev.key || '').toLowerCase();
              var isUndo = (ev.ctrlKey || ev.metaKey) && !ev.shiftKey && !ev.altKey && key === 'z';
              if (!isUndo) return;

              var ae = pDoc.activeElement;
              var tag = ae && ae.tagName ? ae.tagName.toLowerCase() : '';
              if (tag === 'textarea' || (ae && ae.isContentEditable)) return;

              var btn = pDoc.querySelector('div[class*="st-key-btn_desfazer_global"] button');
              if (!btn || btn.disabled) return;

              var agora = Date.now();
              if (agora - lastTs < 260) {
                ev.preventDefault();
                ev.stopPropagation();
                return;
              }
              lastTs = agora;
              ev.preventDefault();
              ev.stopPropagation();
              btn.click();
            }, true);
          } catch (_) {}
        })();
        </script>
        """,
        height=0,
    )

    components.html(
        """
        <script>
        (function () {
          try {
            var pWin = window.parent;
            var pDoc = pWin && pWin.document;
            if (!pWin || !pDoc) return;

            function acharScrollerInterno(root) {
              if (!root) return null;
              var dvn = root.querySelector('.dvn-scroller, [class*="dvn-scroller"]');
              if (dvn) return dvn;
              var all = root.querySelectorAll('div');
              for (var i = 0; i < all.length; i++) {
                var el = all[i];
                if (el.classList && el.classList.contains('cg-top-scroll')) continue;
                if (el.scrollWidth > el.clientWidth + 4 && el.clientWidth > 50) {
                  var cs = pWin.getComputedStyle(el);
                  if (cs.overflowX === 'auto' || cs.overflowX === 'scroll') return el;
                }
              }
              return null;
            }

            pWin.__cgEdScrollMap = pWin.__cgEdScrollMap || {};

            function obterChaveScrollEditor(ed) {
              var el = ed;
              for (var d = 0; el && d < 3; d++) {
                var cls = (el.className && typeof el.className === 'string') ? el.className : '';
                var m = cls.match(/\bst-key-([^\s]+)/);
                if (m && m[1]) {
                  var kRaw = m[1];
                  if (/^ed_agenda_\d+_\d+_\d+$/.test(kRaw)) {
                    kRaw = kRaw.replace(/_\d+$/, '');
                  }
                  return 'key:' + kRaw;
                }
                el = el.parentElement;
              }
              var tp = ed.closest ? ed.closest('[role="tabpanel"], [data-baseweb="tab-panel"]') : null;
              var scope = tp || pDoc;
              var list = Array.prototype.slice.call(scope.querySelectorAll('div[data-testid="stDataEditor"], div[data-testid="stDataFrame"]'));
              var idx = list.indexOf(ed);
              var tpIdx = 0;
              if (tp) {
                var tps = Array.prototype.slice.call(pDoc.querySelectorAll('[role="tabpanel"], [data-baseweb="tab-panel"]'));
                tpIdx = Math.max(0, tps.indexOf(tp));
              }
              return 'idx:' + tpIdx + ':' + Math.max(0, idx);
            }

            function obterEstadoScroll(ed) {
              var k = obterChaveScrollEditor(ed);
              var map = pWin.__cgEdScrollMap;
              if (!map[k]) {
                map[k] = {
                  key: k,
                  savedX: 0,
                  savedY: 0,
                  userXTs: 0,
                  userYTs: 0,
                  dragX: false,
                  dragY: false,
                  editCommitTs: 0,
                  restoring: false,
                  retryTimers: []
                };
              }
              return map[k];
            }

            function scrollerVisivel(sc) {
              if (!sc || !sc.isConnected) return false;
              if (sc.clientWidth <= 20 || sc.clientHeight <= 20) return false;
              var r = sc.getBoundingClientRect();
              return r.width > 20 && r.height > 20;
            }

            function usuarioScrollouX(st, agora) {
              return st.dragX || (agora - st.userXTs < 750);
            }

            function usuarioScrollouY(st, agora) {
              return st.dragY || (agora - st.userYTs < 750);
            }

            function restaurarScrollEditor(ed, scroller, topBar, st) {
              if (!st || st.restoring || !scrollerVisivel(scroller)) return false;
              var agora = Date.now();
              var maxX = Math.max(0, scroller.scrollWidth - scroller.clientWidth);
              var maxY = Math.max(0, scroller.scrollHeight - scroller.clientHeight);
              var topAtivo = topBar && (topBar._cgDragging || (agora - (topBar._cgLastUserScroll || 0) < 450));
              var mudouX = false;
              var mudouY = false;
              var alvoX = Math.min(st.savedX, maxX);
              var alvoY = Math.min(st.savedY, maxY);

              if (st.savedX > 2 && maxX >= 2 && !topAtivo && !usuarioScrollouX(st, agora)) {
                var resetX = (scroller.scrollLeft <= 1 && st.savedX > 8) || ((agora - st.editCommitTs < 3500) && Math.abs(scroller.scrollLeft - alvoX) > 24);
                if (resetX && Math.abs(scroller.scrollLeft - alvoX) > 1) {
                  mudouX = true;
                }
              }
              if (st.savedY > 2 && maxY >= 2 && !usuarioScrollouY(st, agora)) {
                var resetY = (scroller.scrollTop <= 1 && st.savedY > 8) || ((agora - st.editCommitTs < 3500) && Math.abs(scroller.scrollTop - alvoY) > 24);
                if (resetY && Math.abs(scroller.scrollTop - alvoY) > 1) {
                  mudouY = true;
                }
              }
              if (!mudouX && !mudouY) return false;

              st.restoring = true;
              var natL = pWin.__cgNativeScrollLeftDesc;
              var natT = pWin.__cgNativeScrollTopDesc;
              if (mudouX) {
                if (natL && typeof natL.set === 'function') {
                  natL.set.call(scroller, alvoX);
                } else {
                  scroller.scrollLeft = alvoX;
                }
                if (topBar && !topBar._cgDragging) {
                  topBar._cgOwner = 'bot';
                  topBar._cgOwnerTs = agora;
                  topBar.scrollLeft = alvoX;
                }
              }
              if (mudouY) {
                if (natT && typeof natT.set === 'function') {
                  natT.set.call(scroller, alvoY);
                } else {
                  scroller.scrollTop = alvoY;
                }
              }
              pWin.requestAnimationFrame(function () {
                st.restoring = false;
              });
              return true;
            }

            function obterEstadoScrollDeScroller(el) {
              if (!el || el.nodeType !== 1) return null;
              if (el._cgEdEl && el._cgEdEl._cgScrollState) return el._cgEdEl._cgScrollState;
              var cls = (el.className && typeof el.className === 'string') ? el.className : '';
              if (cls.indexOf('dvn-scroller') === -1) return null;
              var edEl = el.closest ? el.closest('div[data-testid="stDataEditor"], div[data-testid="stDataFrame"]') : null;
              if (!edEl) return null;
              el._cgEdEl = edEl;
              return edEl._cgScrollState || obterEstadoScroll(edEl);
            }

            function deveBloquearScrollX(el, st, valX, agora) {
              if (!st || st.restoring || !scrollerVisivel(el)) return null;
              var tb = el._cgTopBar;
              var topAtivo = tb && (tb._cgDragging || (tb._cgOwner === 'top' && agora - tb._cgOwnerTs < 450));
              if (topAtivo || usuarioScrollouX(st, agora)) return null;
              var maxX = Math.max(0, el.scrollWidth - el.clientWidth);
              if (st.savedX <= 2 || maxX < 2) return null;
              var alvoX = Math.min(st.savedX, maxX);
              var vNum = Number(valX);
              if (isNaN(vNum)) return null;
              var bloquear = (vNum <= 1 && st.savedX > 8) || ((agora - st.editCommitTs < 3500) && Math.abs(vNum - alvoX) > 24);
              return bloquear ? alvoX : null;
            }

            function deveBloquearScrollY(el, st, valY, agora) {
              if (!st || st.restoring || !scrollerVisivel(el)) return null;
              if (usuarioScrollouY(st, agora)) return null;
              var maxY = Math.max(0, el.scrollHeight - el.clientHeight);
              if (st.savedY <= 2 || maxY < 2) return null;
              var alvoY = Math.min(st.savedY, maxY);
              var vNum = Number(valY);
              if (isNaN(vNum)) return null;
              var bloquear = (vNum <= 1 && st.savedY > 8) || ((agora - st.editCommitTs < 3500) && Math.abs(vNum - alvoY) > 24);
              return bloquear ? alvoY : null;
            }

            pWin.__cgEdScrollHelpers = {
              obterEstadoScroll: obterEstadoScroll,
              obterEstadoScrollDeScroller: obterEstadoScrollDeScroller,
              deveBloquearScrollX: deveBloquearScrollX,
              deveBloquearScrollY: deveBloquearScrollY,
              usuarioScrollouX: usuarioScrollouX,
              usuarioScrollouY: usuarioScrollouY
            };

            function agendarRetriesScroll(ed, st) {
              if (!st) return;
              if (Array.isArray(st.retryTimers)) {
                st.retryTimers.forEach(function (id) { pWin.clearTimeout(id); });
              }
              st.retryTimers = [];
              var kAlvo = st.key;
              [30, 100, 220, 420, 750, 1200].forEach(function (ms) {
                var tid = pWin.setTimeout(function () {
                  var edAtual = (ed && ed.isConnected) ? ed : null;
                  if (!edAtual) {
                    var eds = pDoc.querySelectorAll('div[data-testid="stDataEditor"], div[data-testid="stDataFrame"]');
                    for (var i = 0; i < eds.length; i++) {
                      if (obterChaveScrollEditor(eds[i]) === kAlvo) {
                        edAtual = eds[i];
                        break;
                      }
                    }
                  }
                  if (!edAtual) return;
                  var sc = acharScrollerInterno(edAtual);
                  if (!sc) return;
                  restaurarScrollEditor(edAtual, sc, sc._cgTopBar || null, st);
                }, ms);
                st.retryTimers.push(tid);
              });
            }

            function bindInteracaoEditor(ed, st) {
              if (!ed) return;
              ed._cgScrollState = st;
              if (ed.dataset.cgScrollKeepBound === '1') return;
              ed.dataset.cgScrollKeepBound = '1';

              var onPtrDown = function (ev) {
                var s = ed._cgScrollState || obterEstadoScroll(ed);
                pWin.__cgLastEdScrollKey = s.key;
                var sc = acharScrollerInterno(ed);
                if (!sc) return;
                var r = sc.getBoundingClientRect();
                var classicH = sc.offsetHeight > sc.clientHeight + 2;
                var classicV = sc.offsetWidth > sc.clientWidth + 2;
                var onH = classicH
                  ? (ev.clientY >= r.top + sc.clientHeight - 1 && ev.clientY <= r.bottom + 4)
                  : (ev.target === sc && ev.clientY >= r.top + sc.clientHeight - 16 && ev.clientY <= r.bottom + 4);
                var onV = classicV
                  ? (ev.clientX >= r.left + sc.clientWidth - 1 && ev.clientX <= r.right + 4)
                  : (ev.target === sc && ev.clientX >= r.left + sc.clientWidth - 16 && ev.clientX <= r.right + 4);
                if (onH) {
                  s.dragX = true;
                  s.userXTs = Date.now();
                  s.editCommitTs = 0;
                }
                if (onV) {
                  s.dragY = true;
                  s.userYTs = Date.now();
                  s.editCommitTs = 0;
                }
              };
              ed.addEventListener('pointerdown', onPtrDown, true);
              ed.addEventListener('mousedown', onPtrDown, true);

              ed.addEventListener('wheel', function (ev) {
                var s = ed._cgScrollState || obterEstadoScroll(ed);
                var ag = Date.now();
                if (Math.abs(ev.deltaX) > 0 || ev.shiftKey) {
                  s.userXTs = ag;
                  s.editCommitTs = 0;
                }
                if (Math.abs(ev.deltaY) > 0 && !ev.shiftKey) {
                  s.userYTs = ag;
                  s.editCommitTs = 0;
                }
              }, { passive: true, capture: true });

              ed.addEventListener('touchstart', function () {
                var s = ed._cgScrollState || obterEstadoScroll(ed);
                s.dragX = true;
                s.dragY = true;
                var ag = Date.now();
                s.userXTs = ag;
                s.userYTs = ag;
                s.editCommitTs = 0;
              }, { passive: true, capture: true });

              // Restaura na mesma microtask (antes do paint) caso o React substitua o .dvn-scroller
              if (pWin.MutationObserver && !ed._cgScrollMO) {
                ed._cgScrollMO = new pWin.MutationObserver(function () {
                  var s = ed._cgScrollState || obterEstadoScroll(ed);
                  var sc = acharScrollerInterno(ed);
                  if (sc) {
                    sc._cgEdEl = ed;
                    restaurarScrollEditor(ed, sc, sc._cgTopBar || null, s);
                  }
                });
                ed._cgScrollMO.observe(ed, { childList: true, subtree: true });
              }
            }

            if (!pWin.__cgEdScrollGlobalV1) {
              pWin.__cgEdScrollGlobalV1 = true;
              var limparDrags = function () {
                var map = pWin.__cgEdScrollMap || {};
                var ag = Date.now();
                Object.keys(map).forEach(function (k) {
                  var s = map[k];
                  if (s.dragX) { s.dragX = false; s.userXTs = ag; }
                  if (s.dragY) { s.dragY = false; s.userYTs = ag; }
                });
              };
              pWin.addEventListener('pointerup', limparDrags, { passive: true });
              pWin.addEventListener('mouseup', limparDrags, { passive: true });
              pWin.addEventListener('pointercancel', limparDrags, { passive: true });
              pWin.addEventListener('touchend', limparDrags, { passive: true });

              pDoc.addEventListener('keydown', function (ev) {
                var k = ev.key || '';
                var ae = pDoc.activeElement;
                var tag = ae && ae.tagName ? ae.tagName.toLowerCase() : '';
                var emInput = tag === 'input' || tag === 'textarea' || (ae && ae.isContentEditable);
                var emPortalGdg = !!(ae && ae.closest && (ae.closest('#portal') || ae.closest('[class*="gdg-"]')));
                var edRef = (ae && ae.closest) ? ae.closest('div[data-testid="stDataEditor"], div[data-testid="stDataFrame"]') : null;
                var map = pWin.__cgEdScrollMap || {};
                var s = edRef ? obterEstadoScroll(edRef) : ((emPortalGdg && pWin.__cgLastEdScrollKey) ? map[pWin.__cgLastEdScrollKey] : null);
                if (!s) return;

                var ag = Date.now();
                if (k === 'Enter' || k === 'Tab') {
                  if (emInput || emPortalGdg || edRef) {
                    s.editCommitTs = ag;
                    agendarRetriesScroll(edRef, s);
                  }
                } else if (!emInput) {
                  if (k === 'ArrowLeft' || k === 'ArrowRight' || k === 'Home' || k === 'End') {
                    s.userXTs = ag;
                    s.editCommitTs = 0;
                  } else if (k === 'ArrowUp' || k === 'ArrowDown' || k === 'PageUp' || k === 'PageDown') {
                    s.userYTs = ag;
                    s.editCommitTs = 0;
                  }
                }
              }, true);

              // Detecta commit por clique fora / blur no editor flutuante do Glide Data Grid
              pDoc.addEventListener('blur', function (ev) {
                var tg = ev && ev.target;
                if (!tg || tg.nodeType !== 1) return;
                var tag = tg.tagName ? tg.tagName.toLowerCase() : '';
                if (tag !== 'input' && tag !== 'textarea' && !tg.isContentEditable) return;
                var emPortalGdg = !!(tg.closest && (tg.closest('#portal') || tg.closest('[class*="gdg-"]')));
                var edRef = tg.closest ? tg.closest('div[data-testid="stDataEditor"], div[data-testid="stDataFrame"]') : null;
                var map = pWin.__cgEdScrollMap || {};
                var s = edRef ? obterEstadoScroll(edRef) : ((emPortalGdg && pWin.__cgLastEdScrollKey) ? map[pWin.__cgLastEdScrollKey] : null);
                if (!s) return;
                s.editCommitTs = Date.now();
                agendarRetriesScroll(edRef, s);
              }, true);
            }

            // Intercepta de forma síncrona scrollLeft/scrollTop/scrollTo/scroll/scrollBy/focus no .dvn-scroller
            // para impedir que o Glide/Streamlit chegue a pintar o frame no scroll 0 (zero pisca-pisca).
            if (!pWin.__cgEdScrollProtoGuardV1) {
              pWin.__cgEdScrollProtoGuardV1 = true;

              var acharDesc = function (prop) {
                var protos = [pWin.Element && pWin.Element.prototype, pWin.HTMLElement && pWin.HTMLElement.prototype];
                for (var i = 0; i < protos.length; i++) {
                  if (!protos[i]) continue;
                  var d = pWin.Object.getOwnPropertyDescriptor(protos[i], prop);
                  if (d && d.get && d.set && d.configurable) return { proto: protos[i], desc: d };
                }
                return null;
              };

              var infoL = acharDesc('scrollLeft');
              if (infoL) {
                pWin.__cgNativeScrollLeftDesc = infoL.desc;
                pWin.Object.defineProperty(infoL.proto, 'scrollLeft', {
                  configurable: true,
                  enumerable: infoL.desc.enumerable,
                  get: function () { return infoL.desc.get.call(this); },
                  set: function (val) {
                    try {
                      var h = pWin.__cgEdScrollHelpers;
                      var st = h && h.obterEstadoScrollDeScroller(this);
                      if (st) {
                        var alvoX = h.deveBloquearScrollX(this, st, val, Date.now());
                        if (alvoX !== null) {
                          return infoL.desc.set.call(this, alvoX);
                        }
                      }
                    } catch (_) {}
                    return infoL.desc.set.call(this, val);
                  }
                });
              }

              var infoT = acharDesc('scrollTop');
              if (infoT) {
                pWin.__cgNativeScrollTopDesc = infoT.desc;
                pWin.Object.defineProperty(infoT.proto, 'scrollTop', {
                  configurable: true,
                  enumerable: infoT.desc.enumerable,
                  get: function () { return infoT.desc.get.call(this); },
                  set: function (val) {
                    try {
                      var h = pWin.__cgEdScrollHelpers;
                      var st = h && h.obterEstadoScrollDeScroller(this);
                      if (st) {
                        var alvoY = h.deveBloquearScrollY(this, st, val, Date.now());
                        if (alvoY !== null) {
                          return infoT.desc.set.call(this, alvoY);
                        }
                      }
                    } catch (_) {}
                    return infoT.desc.set.call(this, val);
                  }
                });
              }

              var wrapScrollAbs = function (origFn) {
                return function (arg0, arg1) {
                  try {
                    var h = pWin.__cgEdScrollHelpers;
                    var st = h && h.obterEstadoScrollDeScroller(this);
                    if (st) {
                      var agora = Date.now();
                      var isObj = arg0 && typeof arg0 === 'object';
                      var reqX = isObj ? arg0.left : arg0;
                      var reqY = isObj ? arg0.top : arg1;
                      var blqX = (typeof reqX === 'number') ? h.deveBloquearScrollX(this, st, reqX, agora) : null;
                      var blqY = (typeof reqY === 'number') ? h.deveBloquearScrollY(this, st, reqY, agora) : null;
                      if (blqX !== null || blqY !== null) {
                        if (isObj) {
                          var opts = Object.assign({}, arg0);
                          if (blqX !== null) opts.left = blqX;
                          if (blqY !== null) opts.top = blqY;
                          opts.behavior = 'auto';
                          return origFn.call(this, opts);
                        }
                        return origFn.call(this, blqX !== null ? blqX : reqX, blqY !== null ? blqY : reqY);
                      }
                    }
                  } catch (_) {}
                  return origFn.apply(this, arguments);
                };
              };

              if (pWin.Element && pWin.Element.prototype) {
                if (typeof pWin.Element.prototype.scrollTo === 'function') {
                  pWin.__cgNativeScrollTo = pWin.Element.prototype.scrollTo;
                  pWin.Element.prototype.scrollTo = wrapScrollAbs(pWin.__cgNativeScrollTo);
                }
                if (typeof pWin.Element.prototype.scroll === 'function') {
                  pWin.__cgNativeScroll = pWin.Element.prototype.scroll;
                  pWin.Element.prototype.scroll = wrapScrollAbs(pWin.__cgNativeScroll);
                }
                if (typeof pWin.Element.prototype.scrollBy === 'function') {
                  var origScrollBy = pWin.Element.prototype.scrollBy;
                  pWin.__cgNativeScrollBy = origScrollBy;
                  pWin.Element.prototype.scrollBy = function (arg0, arg1) {
                    try {
                      var h = pWin.__cgEdScrollHelpers;
                      var st = h && h.obterEstadoScrollDeScroller(this);
                      if (st) {
                        var agora = Date.now();
                        var isObj = arg0 && typeof arg0 === 'object';
                        var dx = isObj ? Number(arg0.left || 0) : Number(arg0 || 0);
                        var dy = isObj ? Number(arg0.top || 0) : Number(arg1 || 0);
                        var curX = pWin.__cgNativeScrollLeftDesc ? pWin.__cgNativeScrollLeftDesc.get.call(this) : this.scrollLeft;
                        var curY = pWin.__cgNativeScrollTopDesc ? pWin.__cgNativeScrollTopDesc.get.call(this) : this.scrollTop;
                        var blqX = (dx !== 0) ? h.deveBloquearScrollX(this, st, curX + dx, agora) : null;
                        var blqY = (dy !== 0) ? h.deveBloquearScrollY(this, st, curY + dy, agora) : null;
                        if (blqX !== null || blqY !== null) {
                          if (isObj) {
                            var opts = Object.assign({}, arg0);
                            if (blqX !== null) opts.left = blqX - curX;
                            if (blqY !== null) opts.top = blqY - curY;
                            opts.behavior = 'auto';
                            return origScrollBy.call(this, opts);
                          }
                          return origScrollBy.call(this, blqX !== null ? (blqX - curX) : dx, blqY !== null ? (blqY - curY) : dy);
                        }
                      }
                    } catch (_) {}
                    return origScrollBy.apply(this, arguments);
                  };
                }
              }

              // Impede auto-scroll nativo do navegador ao focar input oculto dentro de stDataEditor/stDataFrame
              if (pWin.HTMLElement && pWin.HTMLElement.prototype && typeof pWin.HTMLElement.prototype.focus === 'function') {
                var origFocus = pWin.HTMLElement.prototype.focus;
                pWin.__cgNativeFocus = origFocus;
                pWin.HTMLElement.prototype.focus = function (opts) {
                  try {
                    var h = pWin.__cgEdScrollHelpers;
                    if (h && this && this.closest) {
                      var edEl = this.closest('div[data-testid="stDataEditor"], div[data-testid="stDataFrame"]');
                      if (edEl) {
                        var st = edEl._cgScrollState || h.obterEstadoScroll(edEl);
                        var agora = Date.now();
                        if (st && (st.savedX > 8 || st.savedY > 8) && !h.usuarioScrollouX(st, agora) && !h.usuarioScrollouY(st, agora)) {
                          var nOpts = (opts && typeof opts === 'object') ? Object.assign({}, opts, { preventScroll: true }) : { preventScroll: true };
                          return origFocus.call(this, nOpts);
                        }
                      }
                    }
                  } catch (_) {}
                  return origFocus.apply(this, arguments);
                };
              }
            }

            function sincronizarPar(shell, topBar, scroller, larguraConteudo, larguraVisivel, topPx, leftPx, largShell) {
              var inner = topBar.firstElementChild;
              if (!inner) {
                inner = pDoc.createElement('div');
                inner.className = 'cg-top-scroll-inner';
                topBar.appendChild(inner);
              }
              var precisa = larguraConteudo > larguraVisivel + 2 && larguraVisivel > 40;
              var dispVal = precisa ? 'block' : 'none';
              if (shell._lastDisp !== dispVal) {
                shell._lastDisp = dispVal;
                shell.style.display = dispVal;
              }
              if (precisa) {
                if (shell._lastTop !== topPx) {
                  shell._lastTop = topPx;
                  shell.style.top = topPx + 'px';
                }
                if (shell._lastLeft !== leftPx) {
                  shell._lastLeft = leftPx;
                  shell.style.left = leftPx + 'px';
                }
                var wShell = Math.max(40, largShell);
                if (shell._lastW !== wShell) {
                  shell._lastW = wShell;
                  shell.style.width = wShell + 'px';
                }
                var wTop = Math.max(40, larguraVisivel);
                if (topBar._lastW !== wTop) {
                  topBar._lastW = wTop;
                  topBar.style.width = wTop + 'px';
                }
                if (inner._lastW !== larguraConteudo) {
                  inner._lastW = larguraConteudo;
                  inner.style.width = larguraConteudo + 'px';
                }
                // Nunca sobrescreve scrollLeft enquanto o usuário estiver interagindo com a barra
                var agoraSync = Date.now();
                if (!topBar._cgDragging && agoraSync - (topBar._cgLastUserScroll || 0) > 350) {
                  if (Math.abs(topBar.scrollLeft - scroller.scrollLeft) > 1) {
                    topBar._cgOwner = 'bot';
                    topBar._cgOwnerTs = agoraSync;
                    topBar.scrollLeft = scroller.scrollLeft;
                  }
                }
              }

              topBar._cgScroller = scroller;
              scroller._cgTopBar = topBar;

              if (!topBar._cgSyncBound) {
                topBar._cgSyncBound = true;
                topBar._cgOwner = '';
                topBar._cgOwnerTs = 0;
                topBar._cgLastUserScroll = 0;
                topBar._cgDragging = false;
                topBar._cgRafTop = 0;
                topBar._cgRafBot = 0;
                topBar._cgPendingTop = 0;
                topBar._cgPendingBot = 0;

                var setDragTop = function (ativo) {
                  topBar._cgDragging = ativo;
                  shell.classList.toggle('cg-top-scroll-dragging', ativo);
                  var stEd = topBar._cgScroller && topBar._cgScroller._cgEdEl ? topBar._cgScroller._cgEdEl._cgScrollState : null;
                  if (ativo) {
                    topBar._cgOwner = 'top';
                    topBar._cgOwnerTs = Date.now();
                    if (stEd) {
                      stEd.dragX = true;
                      stEd.userXTs = topBar._cgOwnerTs;
                      stEd.editCommitTs = 0;
                    }
                  } else if (stEd) {
                    stEd.dragX = false;
                    stEd.userXTs = Date.now();
                  }
                };
                topBar.addEventListener('pointerdown', function () { setDragTop(true); }, { passive: true });
                topBar.addEventListener('mousedown', function () { setDragTop(true); }, { passive: true });

                var endDragTop = function () {
                  if (!topBar.isConnected) {
                    pWin.removeEventListener('pointerup', endDragTop);
                    pWin.removeEventListener('mouseup', endDragTop);
                    pWin.removeEventListener('pointercancel', endDragTop);
                    return;
                  }
                  if (topBar._cgDragging) setDragTop(false);
                };
                pWin.addEventListener('pointerup', endDragTop, { passive: true });
                pWin.addEventListener('mouseup', endDragTop, { passive: true });
                pWin.addEventListener('pointercancel', endDragTop, { passive: true });

                topBar.addEventListener('scroll', function () {
                  var agora = Date.now();
                  pWin.__cgLastScrollTs = agora;
                  if (topBar._cgOwner === 'bot' && agora - topBar._cgOwnerTs < 120) return;
                  topBar._cgOwner = 'top';
                  topBar._cgOwnerTs = agora;
                  topBar._cgLastUserScroll = agora;
                  topBar._cgPendingTop = topBar.scrollLeft;
                  var stEd = topBar._cgScroller && topBar._cgScroller._cgEdEl ? topBar._cgScroller._cgEdEl._cgScrollState : null;
                  if (stEd && !stEd.restoring) {
                    stEd.savedX = topBar.scrollLeft;
                    stEd.userXTs = agora;
                    stEd.editCommitTs = 0;
                  }
                  if (!topBar._cgRafTop) {
                    topBar._cgRafTop = pWin.requestAnimationFrame(function () {
                      topBar._cgRafTop = 0;
                      var sc = topBar._cgScroller;
                      if (!sc) return;
                      if (Math.abs(sc.scrollLeft - topBar._cgPendingTop) >= 1) {
                        sc.scrollLeft = topBar._cgPendingTop;
                      }
                    });
                  }
                }, { passive: true });
              }

              if (scroller.dataset.cgSyncBot !== '1') {
                scroller.dataset.cgSyncBot = '1';
                scroller.addEventListener('scroll', function () {
                  var tb = scroller._cgTopBar;
                  var edEl = scroller._cgEdEl || (scroller.closest ? scroller.closest('div[data-testid="stDataEditor"], div[data-testid="stDataFrame"]') : null);
                  var stEd = edEl ? (edEl._cgScrollState || obterEstadoScroll(edEl)) : null;
                  var agora = Date.now();
                  if (stEd && scrollerVisivel(scroller)) {
                    if (!stEd.restoring) {
                      var maxX = Math.max(0, scroller.scrollWidth - scroller.clientWidth);
                      var maxY = Math.max(0, scroller.scrollHeight - scroller.clientHeight);
                      var topAtivo = tb && (tb._cgDragging || (tb._cgOwner === 'top' && agora - tb._cgOwnerTs < 450));
                      var usrX = topAtivo || usuarioScrollouX(stEd, agora);
                      var usrY = usuarioScrollouY(stEd, agora);
                      var resetX = !usrX && stEd.savedX > 2 && maxX >= 2 && (
                        (scroller.scrollLeft <= 1 && stEd.savedX > 8) ||
                        ((agora - stEd.editCommitTs < 3500) && Math.abs(scroller.scrollLeft - Math.min(stEd.savedX, maxX)) > 24)
                      );
                      var resetY = !usrY && stEd.savedY > 2 && maxY >= 2 && (
                        (scroller.scrollTop <= 1 && stEd.savedY > 8) ||
                        ((agora - stEd.editCommitTs < 3500) && Math.abs(scroller.scrollTop - Math.min(stEd.savedY, maxY)) > 24)
                      );
                      if (resetX || resetY) {
                        if (restaurarScrollEditor(edEl, scroller, tb, stEd)) {
                          agendarRetriesScroll(edEl, stEd);
                          return;
                        }
                      }
                      if (maxX >= 2 && (usrX || Math.abs(scroller.scrollLeft - stEd.savedX) <= 120 || scroller.scrollLeft > stEd.savedX)) {
                        stEd.savedX = scroller.scrollLeft;
                      }
                      if (maxY >= 2 && (usrY || Math.abs(scroller.scrollTop - stEd.savedY) <= 120 || scroller.scrollTop > stEd.savedY)) {
                        stEd.savedY = scroller.scrollTop;
                      }
                    }
                  }
                  if (!tb) return;
                  pWin.__cgLastScrollTs = agora;
                  if (tb._cgDragging || (tb._cgOwner === 'top' && agora - tb._cgOwnerTs < 120)) return;
                  tb._cgOwner = 'bot';
                  tb._cgOwnerTs = agora;
                  tb._cgPendingBot = scroller.scrollLeft;
                  if (!tb._cgRafBot) {
                    tb._cgRafBot = pWin.requestAnimationFrame(function () {
                      tb._cgRafBot = 0;
                      if (tb._cgDragging) return;
                      if (Math.abs(tb.scrollLeft - tb._cgPendingBot) >= 1) {
                        tb.scrollLeft = tb._cgPendingBot;
                      }
                    });
                  }
                }, { passive: true });
              }
            }

            function prepararAbasFixas() {
              var mainTabs = pDoc.querySelector('div[data-testid="stTabs"]');
              if (!mainTabs) return;
              if (!mainTabs.classList.contains('cg-sticky-tabs')) {
                mainTabs.classList.add('cg-sticky-tabs');
              }
              var tabList = mainTabs.querySelector('[role="tablist"], [data-baseweb="tab-list"]');
              if (!tabList) return;
              if (!tabList.classList.contains('cg-sticky-tablist')) {
                tabList.classList.add('cg-sticky-tablist');
              }

              // Salva aba clicada pelo usuário e restaura automaticamente ao dar F5 / atualizar a página
              var tabsArr = Array.prototype.slice.call(tabList.querySelectorAll('[role="tab"], button[data-baseweb="tab"]'));
              tabsArr.forEach(function (tabBtn, idxTab) {
                if (tabBtn.dataset.cgTabSaveHook !== '1') {
                  tabBtn.dataset.cgTabSaveHook = '1';
                  tabBtn.addEventListener('click', function (ev) {
                    if (ev && ev.isTrusted === false) return;
                    pWin.__cgAbaRestaurada = true;
                    try {
                      if (pWin.localStorage) pWin.localStorage.setItem('cg_aba_ativa', String(idxTab));
                    } catch (_) {}
                  }, true);
                }
              });
              if (!pWin.__cgAbaRestaurada && tabsArr.length > 1) {
                var savedTabIdx = 0;
                try {
                  savedTabIdx = parseInt((pWin.localStorage && pWin.localStorage.getItem('cg_aba_ativa')) || '0', 10);
                } catch (_) { savedTabIdx = 0; }
                if (isNaN(savedTabIdx) || savedTabIdx <= 0 || savedTabIdx >= tabsArr.length) {
                  pWin.__cgAbaRestaurada = true;
                } else {
                  var alvoTab = tabsArr[savedTabIdx];
                  var jaAtiva = alvoTab.getAttribute('aria-selected') === 'true' || alvoTab.getAttribute('data-selected') === 'true';
                  if (jaAtiva) {
                    pWin.__cgAbaRestaurada = true;
                  } else {
                    pWin.__cgAbaRestTries = (pWin.__cgAbaRestTries || 0) + 1;
                    alvoTab.click();
                    if (pWin.__cgAbaRestTries >= 6) {
                      pWin.__cgAbaRestaurada = true;
                    }
                  }
                }
              }

              // Oculta qualquer barra/linha indicadora fina (<= 6px) abaixo da aba selecionada
              mainTabs.querySelectorAll('*').forEach(function (node) {
                if (!node.closest || !node.matches) return;
                if (node.closest('[role="tabpanel"], [data-baseweb="tab-panel"]')) return;
                if (node.matches('[role="tab"], button, [role="tablist"], [data-baseweb="tab-list"]')) return;
                if (node.querySelector && node.querySelector('[role="tab"], button, [role="tabpanel"]')) return;
                var ncs = pWin.getComputedStyle(node);
                if (node.closest('[role="tab"], button') && ncs.position !== 'absolute') return;
                var rect = node.getBoundingClientRect ? node.getBoundingClientRect() : null;
                if (rect && rect.width > 20 && rect.height > 0 && rect.height <= 6) {
                  node.style.setProperty('display', 'none', 'important');
                }
              });

              // Remove overflow: hidden/clip/auto apenas nos ancestrais diretos da barra de abas para permitir position: sticky
              var el = tabList.parentElement;
              while (el && el !== pDoc.body && el !== pDoc.documentElement) {
                var tid = el.getAttribute ? (el.getAttribute('data-testid') || '') : '';
                if (tid === 'stAppViewContainer' || tid === 'stMain' || el.tagName === 'SECTION') break;
                var cs = pWin.getComputedStyle(el);
                if (cs.overflowY !== 'visible' || cs.overflowX !== 'visible') {
                  el.style.setProperty('overflow', 'visible', 'important');
                }
                el = el.parentElement;
              }
            }

            function aplicarBarrasDuplas() {
              if (pWin.__cgLastScrollTs && (Date.now() - pWin.__cgLastScrollTs) < 220) {
                return;
              }

              // 1) Tabelas HTML (.cg-tbl-card) — remove barras de scroll avulsas inseridas antes
              pDoc.querySelectorAll('.cg-top-scroll-tbl').forEach(function (bar) {
                if (bar.parentNode) bar.parentNode.removeChild(bar);
              });

              // 2) Tabelas editáveis / dataframe (stDataEditor e stDataFrame)
              pDoc.querySelectorAll('div[data-testid="stDataEditor"], div[data-testid="stDataFrame"]').forEach(function (ed) {
                // Garante que nunca exista barra injetada dentro da árvore React de ed
                ed.querySelectorAll('.cg-top-scroll-ed, .cg-top-scroll-shell').forEach(function (antiga) {
                  if (antiga.parentNode) antiga.parentNode.removeChild(antiga);
                });

                // Remove barras antigas avulsas (sem moldura .cg-top-scroll-shell)
                var prev = ed.previousElementSibling;
                while (prev && prev.classList.contains('cg-top-scroll-ed')) {
                  var rm = prev;
                  prev = prev.previousElementSibling;
                  if (rm.parentNode) rm.parentNode.removeChild(rm);
                }

                var cont = ed.parentNode;
                if (!cont) return;
                if (!cont.classList.contains('cg-has-top-scroll')) {
                  cont.classList.add('cg-has-top-scroll');
                }

                var scroller = acharScrollerInterno(ed);
                var shell = (prev && prev.classList.contains('cg-top-scroll-shell')) ? prev : null;

                if (!scroller) {
                  if (shell && shell._lastDisp !== 'none') {
                    shell._lastDisp = 'none';
                    shell.style.display = 'none';
                  }
                  return;
                }

                if (!shell) {
                  shell = pDoc.createElement('div');
                  shell.className = 'cg-top-scroll-shell';
                  var novaBar = pDoc.createElement('div');
                  novaBar.className = 'cg-top-scroll cg-top-scroll-ed';
                  shell.appendChild(novaBar);
                  cont.insertBefore(shell, ed);
                }
                var topBar = shell.querySelector('.cg-top-scroll-ed');
                if (!topBar) {
                  topBar = pDoc.createElement('div');
                  topBar.className = 'cg-top-scroll cg-top-scroll-ed';
                  shell.appendChild(topBar);
                }

                var dvnInner = scroller.querySelector('.dvn-scroll-inner, [class*="dvn-scroll-inner"]');
                var largCont = Math.max(scroller.scrollWidth, dvnInner ? dvnInner.offsetWidth : 0);
                var resz = ed.querySelector('div[data-testid="stDataFrameResizable"]');
                var refEl = resz || scroller;
                var contRect = cont.getBoundingClientRect();
                var stEd = obterEstadoScroll(ed);
                bindInteracaoEditor(ed, stEd);
                scroller._cgEdEl = ed;
                restaurarScrollEditor(ed, scroller, topBar, stEd);

                var refRect = refEl.getBoundingClientRect();
                var topPx = Math.round(refRect.top - contRect.top) + (resz ? 1 : 0);
                var leftPx = Math.round(refRect.left - contRect.left) + (resz ? 1 : 0);
                var largShell = Math.round(refRect.width) - (resz ? 2 : 0);
                sincronizarPar(shell, topBar, scroller, largCont, scroller.clientWidth, topPx, leftPx, largShell);

                // Se houver atualização pendente de Status Geral / Próx. Troca na Agenda e o usuário
                // voltou para a esquerda (ou a tela mostra todas as colunas sem rolagem horizontal),
                // recalcula automaticamente sem nunca atrapalhar quem está editando mais à direita.
                var btnRef = pDoc.querySelector('div[class*="st-key-btn_ag_refresh_status"] button:not([disabled])');
                if (btnRef && scrollerVisivel(scroller)) {
                  var tpEd = ed.closest ? ed.closest('[role="tabpanel"], [data-baseweb="tab-panel"]') : null;
                  var tpBtn = btnRef.closest ? btnRef.closest('[role="tabpanel"], [data-baseweb="tab-panel"]') : null;
                  var kEd = obterChaveScrollEditor(ed);
                  var mesmaAgenda = (tpEd && tpBtn && tpEd === tpBtn) || (kEd.indexOf('key:ed_agenda_') === 0);
                  if (mesmaAgenda) {
                    // Ignora o textarea oculto (clipboard/teclado) do Glide Data Grid — só bloqueia se
                    // houver editor flutuante visível (#portal) ou input/textarea real com dimensões visíveis.
                    var editandoCelula = !!pDoc.querySelector('#portal input, #portal textarea');
                    if (!editandoCelula) {
                      var aeRef = pDoc.activeElement;
                      if (aeRef && aeRef.nodeType === 1) {
                        var tagRef = aeRef.tagName ? aeRef.tagName.toLowerCase() : '';
                        if (tagRef === 'input' || tagRef === 'textarea' || aeRef.isContentEditable) {
                          var rAe = aeRef.getBoundingClientRect();
                          var csAe = pWin.getComputedStyle(aeRef);
                          var visAe = rAe.width > 20 && rAe.height > 12 && csAe.opacity !== '0' && csAe.visibility !== 'hidden';
                          if (visAe) editandoCelula = true;
                        }
                      }
                    }
                    var maxXRef = Math.max(0, scroller.scrollWidth - scroller.clientWidth);
                    var agoraRef = Date.now();
                    if (!editandoCelula && !stEd.dragX && (maxXRef < 2 || scroller.scrollLeft <= 16)) {
                      if (!pWin.__cgAgAutoRefTs || (agoraRef - pWin.__cgAgAutoRefTs >= 650)) {
                        pWin.__cgAgAutoRefTs = agoraRef;
                        btnRef.click();
                      }
                    }
                  }
                }
              });
            }

            function prepararTabelasInterativas() {
              pDoc.querySelectorAll('table.cg-tbl[data-cg-interactive="1"]').forEach(function (tbl) {
                if (tbl.dataset.cgIntHooked === '1') return;
                tbl.dataset.cgIntHooked = '1';

                var tblId = tbl.getAttribute('data-cg-tbl-id') || 'tbl';
                var lsKey = 'cg_col_widths_' + tblId;
                var thead = tbl.querySelector('thead');
                var tbody = tbl.querySelector('tbody');
                if (!thead || !tbody) return;
                var ths = Array.prototype.slice.call(thead.querySelectorAll('tr th'));

                // Restaura larguras salvas no navegador
                try {
                  var savedW = pWin.localStorage ? JSON.parse(pWin.localStorage.getItem(lsKey) || 'null') : null;
                  if (Array.isArray(savedW) && savedW.length === ths.length) {
                    tbl.style.tableLayout = 'fixed';
                    tbl.classList.add('cg-fixed-cols');
                    var totW = 0;
                    ths.forEach(function (th, i) {
                      var w = parseInt(savedW[i], 10);
                      if (w >= 60) {
                        th.style.width = w + 'px';
                        totW += w;
                      }
                    });
                    if (totW > 0) tbl.style.width = totW + 'px';
                  }
                } catch (_) {}

                var justResized = false;

                ths.forEach(function (th, colIdx) {
                  th.classList.add('cg-sortable');
                  if (!th.querySelector('.cg-sort-ind')) {
                    var ind = pDoc.createElement('span');
                    ind.className = 'cg-sort-ind';
                    th.appendChild(ind);
                  }
                  if (!th.querySelector('.cg-col-resizer')) {
                    var resizer = pDoc.createElement('span');
                    resizer.className = 'cg-col-resizer';
                    resizer.title = 'Arraste para ajustar a largura · Duplo clique para resetar';
                    th.appendChild(resizer);

                    resizer.addEventListener('click', function (ev) {
                      ev.stopPropagation();
                    });

                    resizer.addEventListener('dblclick', function (ev) {
                      ev.preventDefault();
                      ev.stopPropagation();
                      tbl.style.tableLayout = '';
                      tbl.style.width = '';
                      tbl.classList.remove('cg-fixed-cols');
                      ths.forEach(function (t) { t.style.width = ''; });
                      try { if (pWin.localStorage) pWin.localStorage.removeItem(lsKey); } catch (_) {}
                      aplicarBarrasDuplas();
                    });

                    resizer.addEventListener('mousedown', function (ev) {
                      ev.preventDefault();
                      ev.stopPropagation();
                      resizer.classList.add('active');

                      // Congela larguras atuais antes de redimensionar
                      var widths = ths.map(function (t) { return Math.max(60, Math.round(t.getBoundingClientRect().width)); });
                      tbl.style.tableLayout = 'fixed';
                      tbl.classList.add('cg-fixed-cols');
                      ths.forEach(function (t, i) { t.style.width = widths[i] + 'px'; });

                      var startX = ev.clientX;
                      var startW = widths[colIdx];
                      var moved = false;

                      function onMove(mv) {
                        var dx = mv.clientX - startX;
                        if (Math.abs(dx) > 2) moved = true;
                        var novaW = Math.max(65, startW + dx);
                        widths[colIdx] = Math.round(novaW);
                        th.style.width = widths[colIdx] + 'px';
                        var sumW = widths.reduce(function (a, b) { return a + b; }, 0);
                        tbl.style.width = sumW + 'px';
                        aplicarBarrasDuplas();
                      }

                      function onUp() {
                        resizer.classList.remove('active');
                        pDoc.removeEventListener('mousemove', onMove, true);
                        pDoc.removeEventListener('mouseup', onUp, true);
                        if (moved) {
                          justResized = true;
                          pWin.setTimeout(function () { justResized = false; }, 120);
                          try { if (pWin.localStorage) pWin.localStorage.setItem(lsKey, JSON.stringify(widths)); } catch (_) {}
                        }
                      }

                      pDoc.addEventListener('mousemove', onMove, true);
                      pDoc.addEventListener('mouseup', onUp, true);
                    });
                  }

                  th.addEventListener('click', function (ev) {
                    if (justResized) return;
                    if (ev.target && ev.target.classList && ev.target.classList.contains('cg-col-resizer')) return;

                    var prevIdx = parseInt(tbl.dataset.sortCol || '-1', 10);
                    var prevDir = tbl.dataset.sortDir || 'asc';
                    var asc = (prevIdx === colIdx) ? (prevDir !== 'asc') : true;
                    tbl.dataset.sortCol = String(colIdx);
                    tbl.dataset.sortDir = asc ? 'asc' : 'desc';

                    ths.forEach(function (t, i) {
                      var sp = t.querySelector('.cg-sort-ind');
                      if (sp) sp.textContent = (i === colIdx) ? (asc ? '▲' : '▼') : '';
                    });

                    var sortType = th.getAttribute('data-sort-type') || 'text';
                    var rows = Array.prototype.slice.call(tbody.querySelectorAll('tr'));
                    rows.sort(function (ra, rb) {
                      var ca = ra.children[colIdx];
                      var cb = rb.children[colIdx];
                      var va = ca ? (ca.getAttribute('data-sort-val') !== null ? ca.getAttribute('data-sort-val') : (ca.textContent || '').trim()) : '';
                      var vb = cb ? (cb.getAttribute('data-sort-val') !== null ? cb.getAttribute('data-sort-val') : (cb.textContent || '').trim()) : '';

                      var vazioA = (va === '' || va === '—' || va === '__EMPTY__');
                      var vazioB = (vb === '' || vb === '—' || vb === '__EMPTY__');
                      if (vazioA && vazioB) return 0;
                      if (vazioA) return 1;
                      if (vazioB) return -1;

                      if (sortType === 'num') {
                        var na = parseFloat(va);
                        var nb = parseFloat(vb);
                        var badA = isNaN(na), badB = isNaN(nb);
                        if (badA && badB) return 0;
                        if (badA) return 1;
                        if (badB) return -1;
                        return asc ? (na - nb) : (nb - na);
                      }
                      var cmp = va.localeCompare(vb, 'pt-BR', { sensitivity: 'base', numeric: true });
                      return asc ? cmp : -cmp;
                    });
                    rows.forEach(function (r) { tbody.appendChild(r); });
                    aplicarBarrasDuplas();
                  });
                });
              });
            }

            pWin.__cgAplicarBarrasDuplas = aplicarBarrasDuplas;
            pWin.__cgPrepararAbasFixas = prepararAbasFixas;
            if (!pWin.__cgDualScrollV10) {
              pWin.__cgDualScrollV10 = true;
              if (pWin.__cgDualScrollTimer) {
                pWin.clearInterval(pWin.__cgDualScrollTimer);
              }
              pWin.__cgDualScrollTimer = pWin.setInterval(function () {
                if (typeof pWin.__cgPrepararAbasFixas === 'function') {
                  pWin.__cgPrepararAbasFixas();
                }
                if (typeof pWin.__cgAplicarBarrasDuplas === 'function') {
                  pWin.__cgAplicarBarrasDuplas();
                }
                prepararTabelasInterativas();
              }, 300);
              if (!pWin.__cgDualScrollResizeHooked) {
                pWin.__cgDualScrollResizeHooked = true;
                pWin.addEventListener('resize', function () {
                  if (typeof pWin.__cgAplicarBarrasDuplas === 'function') {
                    pWin.__cgAplicarBarrasDuplas();
                  }
                }, { passive: true });
              }
            }
            prepararAbasFixas();
            aplicarBarrasDuplas();
            prepararTabelasInterativas();
            if (!pWin.__cgExpanderAnimGuardV2) {
              pWin.__cgExpanderAnimGuardV2 = true;
              if (pWin.Element && pWin.Element.prototype && typeof pWin.Element.prototype.animate === 'function') {
                var origAnimExp = pWin.__cgAnimateOrigExp || pWin.Element.prototype.animate;
                pWin.__cgAnimateOrigExp = origAnimExp;
                pWin.Element.prototype.animate = function () {
                  var anim = origAnimExp.apply(this, arguments);
                  try {
                    if (this && this.matches && this.matches('div[data-testid="stExpander"], div[data-testid="stExpander"] details, div[data-testid="stExpander"] details > div, div[data-testid="stExpander"] [data-testid="stExpanderDetails"]')) {
                      pWin.setTimeout(function () {
                        try {
                          if (anim && anim.playState === 'running' && typeof anim.finish === 'function') {
                            anim.finish();
                          }
                        } catch (_) {}
                      }, 16);
                    }
                  } catch (_) {}
                  return anim;
                };
              }
              pDoc.addEventListener('toggle', function (ev) {
                var dt = ev && ev.target;
                if (dt && dt.tagName === 'DETAILS' && dt.open) {
                  pWin.setTimeout(function () {
                    ['height', 'min-height', 'max-height', 'overflow', 'overflow-y'].forEach(function (pr) {
                      try { if (dt.style && dt.style.getPropertyValue(pr)) dt.style.removeProperty(pr); } catch (_) {}
                    });
                  }, 32);
                }
              }, true);
            }
          } catch (_) {}
        })();
        </script>
        """,
        height=0,
    )


if __name__ == "__main__":
    main()
