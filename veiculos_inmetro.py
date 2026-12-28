"""Catálogo de referência de consumo urbano/rodoviário (PBEV / INMETRO) para carros vendidos no Brasil."""

from __future__ import annotations

import json
import re
import time
import unicodedata
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple


def _norm(txt: Any) -> str:
    s = str(txt or "").strip().lower()
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"[^a-z0-9.,/]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _v(
    marca: str,
    modelo: str,
    versao: str,
    ano_ini: int,
    ano_fim: int,
    combustivel: str,
    cid_gas: float,
    rod_gas: float,
    cid_eta: float = 0.0,
    rod_eta: float = 0.0,
) -> Dict[str, Any]:
    anos_lbl = str(ano_ini) if ano_ini == ano_fim else f"{ano_ini}–{ano_fim}"
    nome = f"{marca} {modelo} {versao} ({anos_lbl})".strip()
    return {
        "nome": nome,
        "marca": marca,
        "modelo": modelo,
        "versao": versao,
        "ano_ini": int(ano_ini),
        "ano_fim": int(ano_fim),
        "combustivel": combustivel,
        "cid_gas": float(cid_gas),
        "rod_gas": float(rod_gas),
        "cid_eta": float(cid_eta),
        "rod_eta": float(rod_eta),
    }


VEICULOS_INMETRO: List[Dict[str, Any]] = [
    # --- FORD ---
    _v("Ford", "Focus Hatch", "1.6 16V Flex Manual", 2009, 2013, "Flex", 9.7, 12.9, 6.5, 8.7),
    _v("Ford", "Focus Hatch", "2.0 16V Flex Manual", 2009, 2013, "Flex", 9.0, 12.2, 6.1, 8.4),
    _v("Ford", "Focus Hatch", "2.0 16V Flex Automático", 2009, 2013, "Flex", 8.5, 11.4, 5.8, 7.9),
    _v("Ford", "Focus Sedan", "1.6 16V Flex Manual", 2009, 2013, "Flex", 9.9, 13.1, 6.7, 8.9),
    _v("Ford", "Focus Sedan", "2.0 16V Flex Automático", 2009, 2013, "Flex", 8.6, 11.6, 5.9, 8.0),
    _v("Ford", "Focus Hatch", "1.6 SE/S Flex Manual", 2014, 2019, "Flex", 10.3, 13.6, 7.0, 9.3),
    _v("Ford", "Focus Hatch", "1.6 SE Flex Powershift", 2014, 2019, "Flex", 10.0, 12.5, 6.8, 8.7),
    _v("Ford", "Focus Hatch", "2.0 Titanium Flex Powershift", 2014, 2019, "Flex", 9.7, 12.7, 6.7, 8.9),
    _v("Ford", "Focus Fastback", "2.0 Flex Powershift", 2015, 2019, "Flex", 9.9, 13.0, 6.8, 9.1),
    _v("Ford", "Ka", "1.0 12V Flex Manual", 2015, 2021, "Flex", 13.4, 15.5, 9.2, 10.7),
    _v("Ford", "Ka", "1.5 16V Flex Manual", 2015, 2021, "Flex", 11.5, 13.6, 7.9, 9.5),
    _v("Ford", "Ka", "1.5 12V Flex Automático", 2019, 2021, "Flex", 10.7, 13.6, 7.5, 9.4),
    _v("Ford", "Ka Sedan", "1.0 12V Flex Manual", 2015, 2021, "Flex", 13.4, 15.7, 9.3, 10.8),
    _v("Ford", "New Fiesta", "1.5 16V Flex Manual", 2013, 2016, "Flex", 11.2, 13.7, 7.8, 9.5),
    _v("Ford", "New Fiesta", "1.6 16V Flex Manual", 2013, 2019, "Flex", 11.4, 13.9, 7.9, 9.6),
    _v("Ford", "New Fiesta", "1.6 16V Flex Powershift", 2014, 2018, "Flex", 11.2, 14.0, 7.8, 9.9),
    _v("Ford", "Fiesta Rocam", "1.0 8V Flex Manual", 2008, 2014, "Flex", 10.5, 12.6, 7.2, 8.7),
    _v("Ford", "Fiesta Rocam", "1.6 8V Flex Manual", 2008, 2014, "Flex", 9.6, 12.4, 6.6, 8.5),
    _v("Ford", "EcoSport", "1.6 16V Flex Manual", 2013, 2017, "Flex", 9.9, 11.8, 6.9, 8.3),
    _v("Ford", "EcoSport", "1.5 12V Flex Manual", 2018, 2021, "Flex", 11.6, 13.1, 7.9, 9.0),
    _v("Ford", "EcoSport", "1.5 12V Flex Automático", 2018, 2021, "Flex", 10.4, 12.8, 7.1, 8.9),
    _v("Ford", "Fusion", "2.5 Flex Automático", 2013, 2018, "Flex", 8.5, 11.5, 5.9, 8.0),
    _v("Ford", "Fusion", "2.0 EcoBoost AWD Gasolina", 2013, 2019, "Gasolina", 8.6, 11.7, 0.0, 0.0),
    _v("Ford", "Ranger", "2.2 Diesel 4x4 Automática", 2016, 2023, "Diesel", 9.4, 11.0, 0.0, 0.0),
    _v("Ford", "Ranger", "3.0 V6 Diesel 4x4 Automática", 2024, 2026, "Diesel", 8.9, 10.2, 0.0, 0.0),
    _v("Ford", "Territory", "1.5 Turbo EcoBoost Gasolina AT", 2024, 2026, "Gasolina", 9.5, 11.8, 0.0, 0.0),
    _v("Ford", "Maverick", "2.5 Hybrid Gasolina CVT", 2023, 2026, "Híbrido", 15.7, 13.6, 0.0, 0.0),

    # --- CHEVROLET ---
    _v("Chevrolet", "Onix Hatch", "1.0 8V Flex Manual", 2013, 2019, "Flex", 12.9, 15.3, 8.8, 10.5),
    _v("Chevrolet", "Onix Hatch", "1.4 8V Flex Manual", 2013, 2019, "Flex", 11.9, 14.3, 8.3, 10.1),
    _v("Chevrolet", "Onix Hatch", "1.4 8V Flex Automático", 2014, 2019, "Flex", 11.2, 13.8, 7.8, 9.7),
    _v("Chevrolet", "Onix Hatch", "1.0 12V Flex Manual", 2020, 2026, "Flex", 13.8, 16.9, 9.6, 11.9),
    _v("Chevrolet", "Onix Hatch", "1.0 Turbo Flex Manual", 2020, 2026, "Flex", 13.5, 16.7, 9.4, 11.7),
    _v("Chevrolet", "Onix Hatch", "1.0 Turbo Flex Automático", 2020, 2026, "Flex", 11.6, 14.9, 8.2, 10.4),
    _v("Chevrolet", "Onix Plus", "1.0 12V Flex Manual", 2020, 2026, "Flex", 13.9, 17.4, 9.7, 12.2),
    _v("Chevrolet", "Onix Plus", "1.0 Turbo Flex Manual", 2020, 2026, "Flex", 13.4, 16.9, 9.3, 11.8),
    _v("Chevrolet", "Onix Plus", "1.0 Turbo Flex Automático", 2020, 2026, "Flex", 12.0, 15.7, 8.4, 10.9),
    _v("Chevrolet", "Prisma", "1.0 8V Flex Manual", 2013, 2019, "Flex", 12.9, 15.6, 8.9, 10.8),
    _v("Chevrolet", "Prisma", "1.4 8V Flex Manual", 2013, 2019, "Flex", 12.5, 15.1, 8.7, 10.6),
    _v("Chevrolet", "Celta", "1.0 8V Flex Manual", 2006, 2015, "Flex", 10.7, 13.0, 7.5, 9.2),
    _v("Chevrolet", "Classic", "1.0 8V Flex Manual", 2008, 2016, "Flex", 10.8, 13.1, 7.4, 9.2),
    _v("Chevrolet", "Cruze", "1.8 16V Flex Automático", 2012, 2016, "Flex", 8.9, 11.5, 6.2, 8.1),
    _v("Chevrolet", "Cruze", "1.4 Turbo Flex Automático", 2017, 2023, "Flex", 11.2, 14.0, 7.6, 9.6),
    _v("Chevrolet", "Tracker", "1.0 Turbo Flex Automático", 2020, 2026, "Flex", 11.2, 13.6, 7.8, 9.6),
    _v("Chevrolet", "Tracker", "1.2 Turbo Flex Automático", 2020, 2026, "Flex", 10.4, 13.2, 7.2, 9.2),
    _v("Chevrolet", "Spin", "1.8 8V Flex Manual", 2013, 2024, "Flex", 10.3, 12.0, 7.1, 8.4),
    _v("Chevrolet", "Spin", "1.8 8V Flex Automático", 2019, 2026, "Flex", 9.8, 12.3, 6.9, 8.6),
    _v("Chevrolet", "Montana", "1.2 Turbo Flex Automático", 2023, 2026, "Flex", 11.1, 13.3, 7.7, 9.3),
    _v("Chevrolet", "S10", "2.8 Diesel 4x4 Automática", 2017, 2026, "Diesel", 9.2, 11.4, 0.0, 0.0),

    # --- VOLKSWAGEN ---
    _v("Volkswagen", "Gol", "1.0 8V Flex Manual (G5/G6)", 2009, 2016, "Flex", 10.9, 13.4, 7.6, 9.4),
    _v("Volkswagen", "Gol", "1.0 12V MPI Flex Manual", 2017, 2023, "Flex", 13.3, 14.4, 9.1, 10.1),
    _v("Volkswagen", "Gol", "1.6 8V Flex Manual", 2009, 2022, "Flex", 11.0, 13.6, 7.6, 9.5),
    _v("Volkswagen", "Voyage", "1.0 12V MPI Flex Manual", 2017, 2023, "Flex", 13.4, 15.6, 9.3, 10.8),
    _v("Volkswagen", "Voyage", "1.6 8V Flex Manual", 2009, 2022, "Flex", 11.1, 13.9, 7.7, 9.7),
    _v("Volkswagen", "Fox", "1.0 8V Flex Manual", 2009, 2015, "Flex", 10.8, 13.1, 7.5, 9.1),
    _v("Volkswagen", "Fox", "1.6 8V Flex Manual", 2010, 2021, "Flex", 10.7, 13.0, 7.4, 9.0),
    _v("Volkswagen", "Up!", "1.0 12V MPI Flex Manual", 2014, 2021, "Flex", 14.2, 15.3, 9.6, 10.6),
    _v("Volkswagen", "Up!", "1.0 TSI Flex Manual", 2015, 2021, "Flex", 13.8, 16.1, 9.6, 11.1),
    _v("Volkswagen", "Polo", "1.0 12V MPI Flex Manual", 2018, 2026, "Flex", 13.7, 15.2, 9.5, 10.8),
    _v("Volkswagen", "Polo", "1.0 TSI 170 Flex Manual", 2023, 2026, "Flex", 13.9, 16.1, 9.6, 11.3),
    _v("Volkswagen", "Polo", "1.0 TSI 200 Flex Automático", 2018, 2026, "Flex", 12.1, 14.8, 8.4, 10.4),
    _v("Volkswagen", "Virtus", "1.0 TSI 170 Flex Manual", 2023, 2026, "Flex", 13.8, 16.3, 9.6, 11.4),
    _v("Volkswagen", "Virtus", "1.0 TSI 200 Flex Automático", 2018, 2026, "Flex", 11.9, 14.7, 8.3, 10.3),
    _v("Volkswagen", "Nivus", "1.0 200TSI Flex Automático", 2020, 2026, "Flex", 12.1, 14.2, 8.3, 10.1),
    _v("Volkswagen", "T-Cross", "1.0 200TSI Flex Automático", 2019, 2026, "Flex", 11.8, 14.2, 8.2, 10.0),
    _v("Volkswagen", "T-Cross", "1.4 250TSI Flex Automático", 2019, 2026, "Flex", 11.2, 13.7, 7.8, 9.6),
    _v("Volkswagen", "Taos", "1.4 250TSI Flex Automático", 2021, 2026, "Flex", 10.9, 13.0, 7.6, 9.1),
    _v("Volkswagen", "Jetta", "1.4 TSI Flex Automático", 2016, 2021, "Flex", 10.9, 13.8, 7.6, 9.6),
    _v("Volkswagen", "Saveiro", "1.6 16V MSI Flex Manual", 2015, 2026, "Flex", 11.3, 12.9, 7.8, 9.0),
    _v("Volkswagen", "Tera", "1.0 TSI Flex Automático", 2025, 2026, "Flex", 12.2, 14.5, 8.5, 10.2),

    # --- FIAT ---
    _v("Fiat", "Mobi", "1.0 Drive 6V Flex Manual", 2017, 2020, "Flex", 13.7, 16.1, 9.6, 11.3),
    _v("Fiat", "Mobi", "1.0 Like/Trekking 8V Flex Manual", 2021, 2026, "Flex", 13.5, 15.0, 9.6, 10.4),
    _v("Fiat", "Argo", "1.0 6V Firefly Flex Manual", 2018, 2026, "Flex", 13.6, 14.5, 9.6, 10.2),
    _v("Fiat", "Argo", "1.3 8V Firefly Flex Manual", 2018, 2026, "Flex", 12.6, 14.1, 8.9, 9.9),
    _v("Fiat", "Argo", "1.3 8V Firefly Flex CVT", 2023, 2026, "Flex", 12.6, 13.9, 9.1, 10.1),
    _v("Fiat", "Cronos", "1.0 6V Firefly Flex Manual", 2023, 2026, "Flex", 13.4, 15.6, 9.6, 11.0),
    _v("Fiat", "Cronos", "1.3 8V Firefly Flex CVT", 2023, 2026, "Flex", 12.9, 14.6, 9.3, 10.5),
    _v("Fiat", "Uno", "1.0 8V Fire/Evo Flex Manual", 2011, 2021, "Flex", 12.4, 14.5, 8.7, 10.2),
    _v("Fiat", "Palio", "1.0 8V Fire Flex Manual", 2010, 2017, "Flex", 11.4, 13.4, 7.9, 9.4),
    _v("Fiat", "Palio", "1.4 8V Fire Flex Manual", 2010, 2017, "Flex", 10.8, 12.9, 7.5, 9.0),
    _v("Fiat", "Grand Siena", "1.4 8V Flex Manual", 2013, 2021, "Flex", 11.0, 13.2, 7.6, 9.2),
    _v("Fiat", "Pulse", "1.3 8V Firefly Flex CVT", 2022, 2026, "Flex", 12.5, 14.7, 8.9, 10.5),
    _v("Fiat", "Pulse", "1.0 T200 Turbo Flex CVT", 2022, 2026, "Flex", 12.0, 14.6, 8.4, 10.2),
    _v("Fiat", "Fastback", "1.0 T200 Turbo Flex CVT", 2023, 2026, "Flex", 11.9, 14.6, 8.4, 10.2),
    _v("Fiat", "Fastback", "1.3 T270 Turbo Flex Automático", 2023, 2026, "Flex", 11.3, 13.6, 7.9, 9.7),
    _v("Fiat", "Strada", "1.3 8V Firefly Flex Manual", 2021, 2026, "Flex", 12.8, 14.2, 8.9, 9.9),
    _v("Fiat", "Strada", "1.0 T200 Turbo Flex CVT", 2024, 2026, "Flex", 12.1, 13.2, 8.3, 9.4),
    _v("Fiat", "Toro", "1.3 T270 Turbo Flex Automática", 2022, 2026, "Flex", 9.6, 11.2, 6.6, 7.9),
    _v("Fiat", "Toro", "2.0 Diesel 4x4 Automática", 2016, 2024, "Diesel", 10.3, 12.5, 0.0, 0.0),

    # --- HYUNDAI ---
    _v("Hyundai", "HB20", "1.0 12V Flex Manual", 2013, 2019, "Flex", 12.5, 14.1, 8.6, 9.9),
    _v("Hyundai", "HB20", "1.6 16V Flex Manual", 2013, 2019, "Flex", 11.5, 13.5, 8.0, 9.5),
    _v("Hyundai", "HB20", "1.0 12V Flex Manual", 2020, 2026, "Flex", 13.3, 14.6, 9.6, 10.2),
    _v("Hyundai", "HB20", "1.0 TGDI Turbo Flex Automático", 2020, 2026, "Flex", 11.8, 14.0, 8.2, 9.9),
    _v("Hyundai", "HB20S", "1.0 12V Flex Manual", 2020, 2026, "Flex", 13.7, 15.2, 10.0, 10.6),
    _v("Hyundai", "HB20S", "1.0 TGDI Turbo Flex Automático", 2020, 2026, "Flex", 12.0, 14.4, 8.3, 10.2),
    _v("Hyundai", "Creta", "1.6 16V Flex Automático", 2017, 2024, "Flex", 10.1, 11.4, 7.1, 8.2),
    _v("Hyundai", "Creta", "1.0 TGDI Turbo Flex Automático", 2022, 2026, "Flex", 11.6, 12.5, 8.2, 8.9),
    _v("Hyundai", "Creta", "1.6 TGDI Turbo Gasolina DCT", 2025, 2026, "Gasolina", 11.9, 13.5, 0.0, 0.0),

    # --- TOYOTA ---
    _v("Toyota", "Corolla", "1.8 GLi 16V Flex CVT", 2015, 2019, "Flex", 10.7, 13.2, 7.3, 9.1),
    _v("Toyota", "Corolla", "2.0 XEi/Altis 16V Flex CVT", 2015, 2019, "Flex", 10.6, 12.6, 7.2, 8.8),
    _v("Toyota", "Corolla", "2.0 Dynamic Force Flex CVT", 2020, 2026, "Flex", 12.3, 14.9, 8.6, 10.7),
    _v("Toyota", "Corolla Hybrid", "1.8 Flex CVT", 2020, 2026, "Híbrido Flex", 17.5, 15.7, 12.5, 10.7),
    _v("Toyota", "Corolla Cross", "2.0 Flex CVT", 2022, 2026, "Flex", 11.6, 13.3, 8.2, 9.3),
    _v("Toyota", "Corolla Cross Hybrid", "1.8 Flex CVT", 2022, 2026, "Híbrido Flex", 17.7, 14.6, 12.5, 10.1),
    _v("Toyota", "Yaris Hatch", "1.5 16V Flex CVT", 2019, 2025, "Flex", 12.6, 13.8, 8.8, 9.9),
    _v("Toyota", "Yaris Sedan", "1.5 16V Flex CVT", 2019, 2025, "Flex", 12.7, 14.9, 8.9, 10.5),
    _v("Toyota", "Etios Hatch", "1.3/1.5 16V Flex Manual", 2013, 2021, "Flex", 12.6, 14.0, 8.6, 9.7),
    _v("Toyota", "Hilux", "2.8 Diesel 4x4 Automática", 2016, 2026, "Diesel", 10.1, 11.3, 0.0, 0.0),

    # --- HONDA ---
    _v("Honda", "Civic", "1.8 16V Flex Automático", 2012, 2016, "Flex", 10.1, 12.8, 7.0, 8.9),
    _v("Honda", "Civic", "2.0 16V Flex CVT", 2017, 2021, "Flex", 10.5, 13.0, 7.2, 8.9),
    _v("Honda", "Civic Hybrid", "2.0 e:HEV Gasolina", 2023, 2026, "Híbrido", 18.3, 15.9, 0.0, 0.0),
    _v("Honda", "Fit", "1.5 16V Flex CVT", 2015, 2021, "Flex", 12.3, 14.1, 8.3, 9.9),
    _v("Honda", "City Hatch", "1.5 16V DI Flex CVT", 2022, 2026, "Flex", 13.2, 15.0, 9.2, 10.5),
    _v("Honda", "City Sedan", "1.5 16V DI Flex CVT", 2022, 2026, "Flex", 13.4, 15.5, 9.3, 10.7),
    _v("Honda", "HR-V", "1.8 16V Flex CVT", 2016, 2021, "Flex", 11.0, 12.3, 7.7, 8.6),
    _v("Honda", "HR-V", "1.5 DI Flex CVT", 2023, 2026, "Flex", 12.5, 13.9, 8.8, 9.9),
    _v("Honda", "HR-V", "1.5 Turbo Flex CVT", 2023, 2026, "Flex", 11.3, 12.6, 7.9, 8.8),

    # --- RENAULT ---
    _v("Renault", "Kwid", "1.0 12V SCe Flex Manual", 2018, 2026, "Flex", 14.6, 15.5, 10.4, 10.8),
    _v("Renault", "Sandero", "1.0 12V SCe Flex Manual", 2017, 2022, "Flex", 13.5, 14.2, 9.5, 10.0),
    _v("Renault", "Sandero", "1.6 16V SCe Flex Manual", 2017, 2022, "Flex", 12.1, 13.4, 8.4, 9.4),
    _v("Renault", "Logan", "1.0 12V SCe Flex Manual", 2017, 2025, "Flex", 13.6, 14.2, 9.3, 10.0),
    _v("Renault", "Logan", "1.6 16V SCe Flex CVT", 2020, 2025, "Flex", 11.6, 12.9, 8.0, 9.0),
    _v("Renault", "Duster", "1.6 16V SCe Flex Manual", 2017, 2025, "Flex", 11.2, 11.5, 7.7, 8.0),
    _v("Renault", "Duster", "1.3 Turbo TCe Flex CVT", 2022, 2026, "Flex", 11.1, 11.7, 7.7, 8.1),
    _v("Renault", "Kardian", "1.0 Turbo TCe Flex EDC", 2024, 2026, "Flex", 12.8, 13.9, 8.8, 9.7),

    # --- NISSAN ---
    _v("Nissan", "Kicks", "1.6 16V Flex CVT", 2017, 2025, "Flex", 11.4, 13.9, 7.8, 9.6),
    _v("Nissan", "Versa", "1.6 16V Flex CVT", 2021, 2026, "Flex", 11.8, 14.7, 8.1, 10.1),
    _v("Nissan", "March", "1.0 12V Flex Manual", 2015, 2020, "Flex", 12.9, 15.1, 8.8, 10.4),
    _v("Nissan", "Sentra", "2.0 16V Gasolina CVT", 2023, 2026, "Gasolina", 11.0, 13.9, 0.0, 0.0),
    _v("Nissan", "Frontier", "2.3 Diesel 4x4 Automática", 2017, 2026, "Diesel", 9.3, 11.0, 0.0, 0.0),

    # --- JEEP ---
    _v("Jeep", "Renegade", "1.8 16V Flex Automático", 2015, 2021, "Flex", 9.5, 10.9, 6.5, 7.6),
    _v("Jeep", "Renegade", "1.3 T270 Turbo Flex AT6", 2022, 2026, "Flex", 11.0, 12.8, 7.7, 9.0),
    _v("Jeep", "Compass", "2.0 16V Flex Automático", 2017, 2021, "Flex", 8.8, 10.8, 6.1, 7.5),
    _v("Jeep", "Compass", "1.3 T270 Turbo Flex AT6", 2022, 2026, "Flex", 10.4, 12.1, 7.3, 8.6),
    _v("Jeep", "Compass", "2.0 Diesel 4x4 Automático", 2017, 2024, "Diesel", 10.3, 13.5, 0.0, 0.0),
    _v("Jeep", "Commander", "1.3 T270 Turbo Flex AT6", 2022, 2026, "Flex", 9.8, 11.8, 6.9, 8.3),

    # --- PEUGEOT / CITROËN ---
    _v("Peugeot", "208", "1.0 Firefly Flex Manual", 2023, 2026, "Flex", 13.3, 15.8, 9.6, 11.1),
    _v("Peugeot", "208", "1.0 T200 Turbo Flex CVT", 2024, 2026, "Flex", 12.0, 13.6, 8.3, 9.8),
    _v("Peugeot", "208", "1.6 16V Flex Automático", 2014, 2024, "Flex", 11.1, 12.9, 7.7, 9.1),
    _v("Peugeot", "2008", "1.0 T200 Turbo Flex CVT", 2024, 2026, "Flex", 12.3, 13.7, 8.6, 9.8),
    _v("Citroën", "C3", "1.0 Firefly Flex Manual", 2023, 2026, "Flex", 13.2, 14.5, 9.3, 10.5),
    _v("Citroën", "C3 Aircross", "1.0 T200 Turbo Flex CVT", 2024, 2026, "Flex", 10.6, 12.0, 7.4, 8.6),
    _v("Citroën", "Basalt", "1.0 T200 Turbo Flex CVT", 2025, 2026, "Flex", 11.9, 13.7, 8.3, 9.6),

    # --- CAOA CHERY / MITSUBISHI / KIA / SUZUKI ---
    _v("Caoa Chery", "Tiggo 5x", "1.5 Turbo Flex CVT", 2022, 2026, "Flex", 9.9, 11.5, 6.9, 8.1),
    _v("Caoa Chery", "Tiggo 7", "1.5 Turbo Flex CVT", 2022, 2026, "Flex", 10.0, 11.6, 7.0, 8.2),
    _v("Mitsubishi", "L200 Triton", "2.4 Diesel 4x4 Automática", 2017, 2026, "Diesel", 9.9, 11.8, 0.0, 0.0),
    _v("Mitsubishi", "Eclipse Cross", "1.5 Turbo Gasolina CVT", 2020, 2026, "Gasolina", 10.3, 11.8, 0.0, 0.0),
    _v("Kia", "Sportage", "1.6 Turbo MHEV Gasolina DCT", 2023, 2026, "Híbrido", 11.5, 12.1, 0.0, 0.0),
    _v("Suzuki", "Jimny Sierra", "1.5 16V Gasolina Automático", 2020, 2026, "Gasolina", 9.8, 10.2, 0.0, 0.0),
]
    # --- CHEVROLET CLÁSSICOS & DIVERSOS ---
    _v("Chevrolet", "Vectra", "2.0 / 2.2 8V/16V Gasolina Manual", 1997, 2005, "Gasolina", 8.4, 11.8, 0.0, 0.0),
    _v("Chevrolet", "Vectra", "2.0 8V FlexPower Manual", 2006, 2011, "Flex", 8.2, 11.6, 5.7, 8.1),
    _v("Chevrolet", "Vectra", "2.0 8V FlexPower Automático", 2006, 2011, "Flex", 7.4, 10.8, 5.2, 7.6),
    _v("Chevrolet", "Vectra GT / GTX", "2.0 8V FlexPower Manual", 2007, 2011, "Flex", 8.3, 11.5, 5.8, 8.0),
    _v("Chevrolet", "Astra Hatch/Sedan", "1.8 / 2.0 8V Gasolina Manual", 1999, 2004, "Gasolina", 8.8, 12.1, 0.0, 0.0),
    _v("Chevrolet", "Astra Hatch/Sedan", "2.0 8V FlexPower Manual", 2004, 2011, "Flex", 8.5, 11.8, 6.0, 8.3),
    _v("Chevrolet", "Astra Hatch/Sedan", "2.0 8V FlexPower Automático", 2004, 2011, "Flex", 7.6, 10.9, 5.3, 7.7),
    _v("Chevrolet", "Corsa", "1.0 / 1.4 / 1.6 Gasolina Manual", 1996, 2005, "Gasolina", 11.0, 14.0, 0.0, 0.0),
    _v("Chevrolet", "Corsa", "1.4 / 1.8 Econo.Flex Manual", 2006, 2012, "Flex", 10.4, 13.4, 7.3, 9.4),
    _v("Chevrolet", "Meriva", "1.4 / 1.8 Flex Manual", 2004, 2012, "Flex", 9.4, 12.2, 6.6, 8.6),
    _v("Chevrolet", "Zafira", "2.0 8V FlexPower Manual", 2004, 2012, "Flex", 8.1, 11.0, 5.7, 7.8),
    _v("Chevrolet", "Cobalt", "1.4 / 1.8 Flex Manual", 2012, 2020, "Flex", 11.1, 14.2, 7.7, 9.9),
    _v("Chevrolet", "Cobalt", "1.8 8V Flex Automático", 2014, 2020, "Flex", 10.2, 13.1, 7.1, 9.2),
    _v("Chevrolet", "Agile", "1.4 Econo.Flex Manual", 2010, 2014, "Flex", 10.5, 13.1, 7.3, 9.1),
    _v("Chevrolet", "Montana", "1.4 Econo.Flex Manual", 2008, 2021, "Flex", 10.3, 12.6, 7.2, 8.8),
    _v("Chevrolet", "Monza", "1.8 / 2.0 Gasolina Manual", 1988, 1996, "Gasolina", 8.3, 11.4, 0.0, 0.0),
    _v("Chevrolet", "Kadett", "1.8 / 2.0 Gasolina Manual", 1989, 1998, "Gasolina", 8.6, 11.7, 0.0, 0.0),
    _v("Chevrolet", "Omega", "2.0 / 2.2 / 4.1 Gasolina", 1993, 1998, "Gasolina", 7.2, 10.2, 0.0, 0.0),
    _v("Chevrolet", "Chevette", "1.6 Gasolina Manual", 1983, 1993, "Gasolina", 9.2, 12.2, 0.0, 0.0),
    _v("Chevrolet", "Opala", "2.5 4cil / 4.1 6cil Gasolina", 1975, 1992, "Gasolina", 6.5, 9.2, 0.0, 0.0),
    _v("Chevrolet", "Equinox", "1.5 Turbo Gasolina Automático", 2018, 2025, "Gasolina", 9.8, 11.9, 0.0, 0.0),

    # --- CITROËN & PEUGEOT CLÁSSICOS ---
    _v("Citroën", "Xsara", "1.6 / 1.8 / 2.0 16V Gasolina Manual", 1998, 2004, "Gasolina", 9.3, 12.5, 0.0, 0.0),
    _v("Citroën", "Xsara Picasso", "2.0 16V Gasolina Manual/AT", 2001, 2011, "Gasolina", 8.4, 11.3, 0.0, 0.0),
    _v("Citroën", "Xsara Picasso", "1.6 16V Flex Manual", 2006, 2012, "Flex", 9.6, 12.4, 6.7, 8.7),
    _v("Citroën", "C3", "1.4 / 1.5 / 1.6 16V Flex Manual", 2004, 2020, "Flex", 11.2, 13.8, 7.8, 9.6),
    _v("Citroën", "C4 Hatch / Pallas", "1.6 / 2.0 16V Flex Manual", 2008, 2014, "Flex", 9.2, 12.3, 6.4, 8.6),
    _v("Citroën", "C4 Hatch / Pallas", "2.0 16V Flex Automático", 2008, 2014, "Flex", 8.0, 11.2, 5.6, 7.8),
    _v("Citroën", "C4 Cactus", "1.6 16V Flex Automático", 2019, 2024, "Flex", 10.6, 12.8, 7.4, 9.0),
    _v("Citroën", "C4 Cactus", "1.6 THP Turbo Flex Automático", 2019, 2024, "Flex", 10.4, 12.6, 7.2, 8.8),
    _v("Peugeot", "206", "1.0 / 1.4 / 1.6 Flex/Gasolina Manual", 2000, 2009, "Flex", 11.2, 13.9, 7.8, 9.7),
    _v("Peugeot", "207", "1.4 / 1.6 16V Flex Manual", 2009, 2015, "Flex", 11.0, 13.7, 7.6, 9.5),
    _v("Peugeot", "307", "1.6 / 2.0 16V Flex Manual", 2004, 2012, "Flex", 9.4, 12.4, 6.5, 8.7),
    _v("Peugeot", "308", "1.6 / 2.0 16V Flex Manual/AT", 2012, 2019, "Flex", 9.3, 12.2, 6.5, 8.6),
    _v("Peugeot", "408", "2.0 Flex / 1.6 THP Automático", 2012, 2019, "Flex", 9.1, 12.0, 6.3, 8.4),

    # --- VOLKSWAGEN CLÁSSICOS & SUVS ---
    _v("Volkswagen", "Golf", "1.6 / 2.0 Flex Manual (MK4/MK4.5)", 2002, 2013, "Flex", 9.5, 12.4, 6.6, 8.7),
    _v("Volkswagen", "Golf", "1.4 TSI / 1.0 TSI Automático (MK7)", 2014, 2019, "Flex", 12.1, 14.8, 8.4, 10.4),
    _v("Volkswagen", "Bora", "2.0 8V Flex/Gasolina Manual/AT", 2001, 2011, "Flex", 8.8, 11.9, 6.2, 8.4),
    _v("Volkswagen", "Passat", "2.0 TSI Gasolina DSG", 2009, 2019, "Gasolina", 9.6, 12.8, 0.0, 0.0),
    _v("Volkswagen", "Santana", "1.8 / 2.0 Gasolina/Álcool Manual", 1990, 2006, "Gasolina", 8.5, 11.5, 0.0, 0.0),
    _v("Volkswagen", "Parati", "1.6 / 1.8 Flex/Gasolina Manual", 1996, 2012, "Flex", 10.2, 12.9, 7.1, 9.0),
    _v("Volkswagen", "SpaceFox / CrossFox", "1.6 8V/16V Flex Manual", 2006, 2019, "Flex", 10.4, 12.7, 7.2, 8.9),
    _v("Volkswagen", "Tiguan", "2.0 TSI / 1.4 TSI Automático", 2010, 2025, "Gasolina", 9.2, 11.7, 0.0, 0.0),
    _v("Volkswagen", "Amarok", "2.0 / 3.0 V6 Diesel 4x4 AT", 2011, 2025, "Diesel", 8.8, 10.4, 0.0, 0.0),
    _v("Volkswagen", "Fusca", "1.3 / 1.5 / 1.6 Gasolina Manual", 1970, 1996, "Gasolina", 8.8, 11.5, 0.0, 0.0),
    _v("Volkswagen", "Kombi", "1.4 Flex / 1.6 Gasolina Manual", 1998, 2013, "Flex", 8.4, 10.4, 5.9, 7.3),

    # --- FIAT CLÁSSICOS & DIVERSOS ---
    _v("Fiat", "Siena", "1.0 / 1.4 Fire Flex Manual", 2004, 2016, "Flex", 11.2, 13.5, 7.8, 9.5),
    _v("Fiat", "Palio Weekend", "1.4 / 1.6 / 1.8 Flex Manual", 2004, 2020, "Flex", 10.0, 12.3, 7.0, 8.6),
    _v("Fiat", "Punto", "1.4 / 1.6 / 1.8 Flex Manual", 2008, 2017, "Flex", 10.3, 12.7, 7.2, 8.9),
    _v("Fiat", "Stilo", "1.8 8V/16V Flex Manual", 2003, 2011, "Flex", 9.1, 12.0, 6.4, 8.4),
    _v("Fiat", "Bravo", "1.8 16V E.torQ Flex Manual", 2011, 2016, "Flex", 9.3, 12.1, 6.5, 8.5),
    _v("Fiat", "Linea", "1.8 16V Flex Manual/Dualogic", 2009, 2016, "Flex", 9.4, 12.3, 6.6, 8.6),
    _v("Fiat", "Idea", "1.4 / 1.6 / 1.8 Flex Manual", 2006, 2016, "Flex", 9.8, 12.1, 6.8, 8.5),
    _v("Fiat", "Doblò", "1.4 / 1.8 Flex Manual", 2004, 2021, "Flex", 8.9, 10.9, 6.2, 7.6),
    _v("Fiat", "Fiorino", "1.3 / 1.4 Fire Flex Manual", 2011, 2026, "Flex", 11.2, 12.5, 7.9, 8.8),
    _v("Fiat", "Marea", "1.8 / 2.0 / 2.4 20V Gasolina", 1999, 2007, "Gasolina", 7.8, 11.1, 0.0, 0.0),
    _v("Fiat", "Tempra", "2.0 8V/16V Gasolina Manual", 1992, 1999, "Gasolina", 8.0, 11.0, 0.0, 0.0),

    # --- FORD CLÁSSICOS & DIVERSOS ---
    _v("Ford", "Focus Hatch/Sedan", "1.6 / 1.8 / 2.0 Zetec/Duratec (MK1)", 2001, 2008, "Gasolina", 9.3, 12.6, 0.0, 0.0),
    _v("Ford", "Escort", "1.6 / 1.8 Zetec/AP Gasolina Manual", 1993, 2003, "Gasolina", 9.5, 12.5, 0.0, 0.0),
    _v("Ford", "Ka", "1.0 / 1.6 Zetec Rocam Flex Manual", 2000, 2013, "Flex", 11.2, 13.5, 7.8, 9.5),
    _v("Ford", "Edge", "3.5 V6 Gasolina AWD Automático", 2010, 2019, "Gasolina", 6.8, 9.4, 0.0, 0.0),

    # --- HONDA / TOYOTA / NISSAN / RENAULT CLÁSSICOS & SUVS ---
    _v("Honda", "Civic", "1.6 / 1.7 / 1.8 Gasolina/Flex (1996–2011)", 1996, 2011, "Flex", 9.7, 12.7, 6.7, 8.8),
    _v("Honda", "Fit", "1.4 / 1.5 Gasolina/Flex Manual/CVT", 2004, 2014, "Flex", 11.6, 13.8, 8.1, 9.6),
    _v("Honda", "CR-V", "2.0 16V Gasolina/Flex Automático", 2008, 2021, "Flex", 9.1, 11.4, 6.4, 8.0),
    _v("Honda", "WR-V", "1.5 16V Flex CVT", 2018, 2022, "Flex", 11.7, 12.4, 8.1, 8.8),
    _v("Toyota", "Corolla", "1.6 / 1.8 Gasolina/Flex (1998–2014)", 1998, 2014, "Flex", 10.1, 12.8, 7.0, 8.9),
    _v("Toyota", "Corolla Fielder", "1.8 16V Gasolina/Flex", 2005, 2008, "Flex", 9.8, 12.5, 6.8, 8.7),
    _v("Toyota", "Hilux SW4", "2.7 Flex / 2.8 Diesel 4x4 AT", 2016, 2026, "Diesel", 9.6, 11.2, 0.0, 0.0),
    _v("Toyota", "RAV4", "2.0 / 2.5 Hybrid Automático", 2014, 2025, "Híbrido", 14.5, 13.5, 0.0, 0.0),
    _v("Renault", "Clio", "1.0 / 1.6 16V Flex Manual", 2004, 2016, "Flex", 12.8, 14.9, 8.9, 10.4),
    _v("Renault", "Mégane / Grand Tour", "1.6 / 2.0 16V Flex Manual/AT", 2007, 2013, "Flex", 9.8, 12.6, 6.8, 8.8),
    _v("Renault", "Scénic", "1.6 / 2.0 16V Flex/Gasolina", 2000, 2010, "Flex", 9.3, 11.8, 6.5, 8.2),
    _v("Renault", "Fluence", "2.0 16V Flex CVT", 2011, 2018, "Flex", 9.5, 12.3, 6.6, 8.6),
    _v("Renault", "Captur", "1.6 CVT / 1.3 Turbo TCe CVT", 2018, 2023, "Flex", 10.8, 12.0, 7.5, 8.4),
    _v("Renault", "Oroch", "1.6 / 2.0 Flex Manual", 2016, 2026, "Flex", 10.4, 11.5, 7.2, 8.0),
    _v("Nissan", "Tiida", "1.8 16V Flex Manual/AT", 2008, 2013, "Flex", 9.9, 12.6, 6.9, 8.8),
    _v("Nissan", "Livina", "1.6 / 1.8 Flex Manual/AT", 2010, 2014, "Flex", 10.0, 12.4, 7.0, 8.7),

    # --- HYUNDAI / KIA / MITSUBISHI / PREMIUM / HÍBRIDOS ---
    _v("Hyundai", "i30", "2.0 16V Gasolina / 1.6 / 1.8 Flex", 2009, 2016, "Gasolina", 9.4, 12.2, 0.0, 0.0),
    _v("Hyundai", "ix35", "2.0 16V Flex Automático", 2011, 2022, "Flex", 8.8, 10.7, 6.1, 7.5),
    _v("Hyundai", "Tucson", "2.0 16V Flex Automático", 2006, 2018, "Flex", 8.2, 10.1, 5.7, 7.1),
    _v("Hyundai", "Azera", "3.0 / 3.3 V6 Gasolina Automático", 2008, 2017, "Gasolina", 7.4, 10.4, 0.0, 0.0),
    _v("Hyundai", "Elantra", "1.8 / 2.0 Flex Automático", 2012, 2019, "Flex", 9.8, 12.6, 6.8, 8.8),
    _v("Hyundai", "Santa Fe", "2.7 / 3.3 / 3.5 V6 Gasolina AT", 2008, 2019, "Gasolina", 6.9, 9.5, 0.0, 0.0),
    _v("Kia", "Cerato", "1.6 / 2.0 Flex Automático", 2010, 2022, "Flex", 10.1, 13.0, 7.0, 9.1),
    _v("Kia", "Soul", "1.6 16V Flex Manual/Automático", 2010, 2019, "Flex", 10.4, 12.6, 7.2, 8.8),
    _v("Kia", "Picanto", "1.0 12V Flex Manual/Automático", 2012, 2018, "Flex", 12.6, 14.8, 8.8, 10.3),
    _v("Mitsubishi", "Pajero TR4", "2.0 16V Flex 4x4 Manual/AT", 2007, 2015, "Flex", 7.8, 9.4, 5.4, 6.6),
    _v("Mitsubishi", "ASX", "2.0 16V Gasolina/Flex CVT", 2011, 2021, "Flex", 9.2, 11.4, 6.4, 8.0),
    _v("Mitsubishi", "Lancer", "2.0 16V Gasolina Manual/CVT", 2012, 2019, "Gasolina", 9.4, 12.1, 0.0, 0.0),
    _v("Caoa Chery", "Tiggo 2 / Tiggo 3x", "1.5 / 1.0 Turbo Flex", 2019, 2023, "Flex", 10.8, 12.4, 7.5, 8.7),
    _v("Caoa Chery", "Tiggo 8", "1.6 Turbo Gasolina DCT", 2021, 2026, "Gasolina", 9.8, 12.0, 0.0, 0.0),
    _v("Caoa Chery", "Arrizo 6", "1.5 Turbo Flex CVT", 2021, 2026, "Flex", 10.8, 13.2, 7.5, 9.2),
    _v("BYD", "Song Plus", "1.5 DM-i Híbrido Plug-in", 2023, 2026, "Híbrido", 15.1, 13.5, 0.0, 0.0),
    _v("BYD", "King", "1.5 DM-i Híbrido Plug-in", 2024, 2026, "Híbrido", 16.8, 15.0, 0.0, 0.0),
    _v("GWM", "Haval H6", "1.5 Turbo Híbrido HEV/PHEV", 2023, 2026, "Híbrido", 14.4, 12.3, 0.0, 0.0),
    _v("BMW", "320i", "2.0 Turbo Gasolina/Flex Automático", 2013, 2026, "Flex", 10.8, 13.7, 7.5, 9.6),
    _v("BMW", "X1", "2.0 Turbo Gasolina/Flex Automático", 2013, 2026, "Flex", 10.2, 12.6, 7.1, 8.8),
    _v("Audi", "A3", "1.4 TFSI / 2.0 TFSI Automático", 2014, 2025, "Gasolina", 11.8, 14.6, 0.0, 0.0),
    _v("Audi", "Q3", "1.4 TFSI / 2.0 TFSI Automático", 2014, 2025, "Gasolina", 10.2, 12.4, 0.0, 0.0),
    _v("Mercedes-Benz", "C180", "1.6 / 1.5 Turbo Gasolina Automático", 2013, 2025, "Gasolina", 10.9, 14.1, 0.0, 0.0),
    _v("Volvo", "XC60", "2.0 T5/T8 Gasolina/Híbrido AT", 2015, 2026, "Híbrido", 11.5, 12.8, 0.0, 0.0),
]


def _formatar_label_veiculo(v: Dict[str, Any]) -> str:
    cg = f"{v['cid_gas']:.1f}".replace(".", ",")
    rg = f"{v['rod_gas']:.1f}".replace(".", ",")
    if v["cid_eta"] > 0 and v["rod_eta"] > 0:
        ce = f"{v['cid_eta']:.1f}".replace(".", ",")
        re_ = f"{v['rod_eta']:.1f}".replace(".", ",")
        return f"{v['nome']} — Gas: {cg}/{rg} · Eta: {ce}/{re_} km/L"
    return f"{v['nome']} — {v['combustivel']}: {cg}/{rg} km/L"


def buscar_veiculos_inmetro(termo: str, limite: int = 12) -> List[Tuple[str, str]]:
    """Retorna lista (label_amigavel, nome_exato) para uso no autocomplete de veículos."""
    q = _norm(termo)
    if not q:
        iniciais = VEICULOS_INMETRO[: min(limite, 10)]
        return [(_formatar_label_veiculo(v), v["nome"]) for v in iniciais]

    tokens = [t for t in q.split(" ") if t]
    anos_q = [int(t) for t in tokens if re.fullmatch(r"(19|20)\d{2}", t)]
    tokens_texto = [t for t in tokens if not re.fullmatch(r"(19|20)\d{2}", t)]

    ranqueados: List[Tuple[int, str, Dict[str, Any]]] = []
    for v in VEICULOS_INMETRO:
        hay = _norm(f"{v['marca']} {v['modelo']} {v['versao']} {v['combustivel']} {v['ano_ini']} {v['ano_fim']}")
        ok_texto = all(t in hay for t in tokens_texto)
        if not ok_texto:
            continue
        ok_ano = all(v["ano_ini"] <= a <= v["ano_fim"] for a in anos_q) if anos_q else True
        if anos_q and not ok_ano:
            continue

        score = 0
        if hay.startswith(q):
            score += 60
        marca_n = _norm(v["marca"])
        modelo_n = _norm(v["modelo"])
        for t in tokens_texto:
            if modelo_n.startswith(t):
                score += 25
            elif t in modelo_n:
                score += 16
            elif marca_n.startswith(t):
                score += 12
            elif t in hay:
                score += 5
        if anos_q:
            score += 20
        score += 1 if v["combustivel"] == "Flex" else 0
        ranqueados.append((-score, v["nome"], v))

    ranqueados.sort(key=lambda item: (item[0], item[1]))
    return [(_formatar_label_veiculo(v), v["nome"]) for _, _, v in ranqueados[:limite]]


def obter_veiculo_inmetro_exato(nome: str) -> Optional[Dict[str, Any]]:
    alvo = _norm(nome)
    if not alvo:
        return None
    for v in VEICULOS_INMETRO:
        if _norm(v["nome"]) == alvo:
            return v
    return None


def _arredondar_brl(valor: float) -> float:
    if valor <= 0.0:
        return 0.0
    if valor < 100.0:
        return float(round(valor / 5.0) * 5.0)
    if valor < 600.0:
        return float(round(valor / 10.0) * 10.0)
    if valor < 2000.0:
        return float(round(valor / 20.0) * 20.0)
    return float(round(valor / 50.0) * 50.0)


def classificar_perfil_manutencao(v: Dict[str, Any]) -> Dict[str, Any]:
    """Determina porte, fator de marca, câmbio, tipo de correia e direção do veículo."""
    marca_n = _norm(v.get("marca"))
    modelo_n = _norm(v.get("modelo"))
    versao_n = _norm(v.get("versao"))
    comb_n = _norm(v.get("combustivel"))
    ano_ini = int(v.get("ano_ini") or 2015)
    tudo = f"{marca_n} {modelo_n} {versao_n} {comb_n}"

    diesel = "diesel" in comb_n
    hibrido = "hibrido" in comb_n or "hybrid" in versao_n or "e hev" in versao_n
    turbo = any(k in versao_n for k in ("turbo", "tsi", "tgdi", "t200", "t270", "ecoboost", "tce"))
    automatico = any(
        k in versao_n
        for k in ("automatico", "automatica", "cvt", "powershift", "dct", "edc", "at6", " at")
    )
    dupla_emb = any(k in versao_n for k in ("powershift", "dct", "edc"))

    # Porte / categoria (base de referência: Focus Hatch 1.6 = 1.00)
    if modelo_n in ("kwid", "mobi", "uno", "celta", "up!", "up", "march", "classic"):
        categoria = "subcompacto"
        cat_lbl = "Subcompacto"
        mult_porte = 0.80
        mult_pneu = 0.72
        mult_susp = 0.80
        mult_freio = 0.82
    elif modelo_n in ("fusion",):
        categoria = "seda_grande"
        cat_lbl = "Sedã grande"
        mult_porte = 1.38
        mult_pneu = 1.55
        mult_susp = 1.45
        mult_freio = 1.35
    elif any(k in tudo for k in ("strada", "saveiro", "montana", "fiorino", "oroch")):
        categoria = "picape_compacta"
        cat_lbl = "Picape compacta"
        mult_porte = 1.06
        mult_pneu = 1.15
        mult_susp = 1.12
        mult_freio = 1.05
    elif any(k in tudo for k in ("toro", "ranger", "s10", "hilux", "frontier", "l200", "amarok", "maverick", "sw4")):
        categoria = "picape_media"
        cat_lbl = "Picape / SUV grande"
        mult_porte = 1.55 if diesel else 1.38
        mult_pneu = 2.05 if diesel else 1.70
        mult_susp = 1.65 if diesel else 1.42
        mult_freio = 1.50 if diesel else 1.35
    elif any(k in tudo for k in ("compass", "commander", "taos", "corolla cross", "territory", "tiggo 5", "tiggo 7", "tiggo 8", "eclipse cross", "sportage", "jimny", "equinox", "tiguan", "edge", "cr-v", "rav4", "ix35", "tucson", "santa fe", "outlander", "tr4", "song plus", "haval", "xc60", "q3", "x1")):
        categoria = "suv_medio"
        cat_lbl = "SUV médio"
        mult_porte = 1.34
        mult_pneu = 1.62
        mult_susp = 1.38
        mult_freio = 1.32
    elif any(k in tudo for k in ("ecosport", "tracker", "nivus", "t-cross", "pulse", "fastback", "creta", "hr-v", "kicks", "duster", "kardian", "renegade", "2008", "c3 aircross", "basalt", "tera", "captur", "cactus", "tiggo 2", "tiggo 3", "wr-v", "asx", "soul")):
        categoria = "suv_compacto"
        cat_lbl = "SUV compacto"
        mult_porte = 1.14
        mult_pneu = 1.30
        mult_susp = 1.18
        mult_freio = 1.12
    elif any(k in tudo for k in ("fusion", "omega", "azera", "accord", "passat", "320i", "c180", "king")):
        categoria = "seda_grande"
        cat_lbl = "Sedã médio/grande"
        mult_porte = 1.38
        mult_pneu = 1.50
        mult_susp = 1.40
        mult_freio = 1.32
    elif any(k in tudo for k in ("focus", "cruze", "corolla", "civic", "sentra", "jetta", "virtus", "vectra", "astra", "xsara", "c4", "307", "308", "408", "golf", "bora", "santana", "zafira", "cobalt", "stilo", "bravo", "linea", "marea", "tempra", "monza", "kadett", "opala", "fluence", "megane", "scenic", "i30", "elantra", "cerato", "tiida", "livina", "lancer", "arrizo", "a3", "fielder")):
        categoria = "medio"
        cat_lbl = "Médio"
        mult_porte = 1.02
        mult_pneu = 1.05
        mult_susp = 1.04
        mult_freio = 1.02
    elif any(k in tudo for k in ("kwid", "mobi", "uno", "celta", "up!", "march", "classic", "chevette", "fusca", "picanto")):
        categoria = "subcompacto"
        cat_lbl = "Subcompacto"
        mult_porte = 0.80
        mult_pneu = 0.72
        mult_susp = 0.80
        mult_freio = 0.82
    else:
        categoria = "compacto"
        cat_lbl = "Compacto"
        mult_porte = 0.92
        mult_pneu = 0.88
        mult_susp = 0.90
        mult_freio = 0.90

    # Fator de custo médio de peças/mão de obra da marca no Brasil
    mult_marca_map = {
        "fiat": 0.93,
        "chevrolet": 0.96,
        "gm - chevrolet": 0.96,
        "volkswagen": 1.00,
        "vw - volkswagen": 1.00,
        "renault": 0.98,
        "ford": 1.02,
        "hyundai": 1.06,
        "nissan": 1.08,
        "toyota": 1.10,
        "honda": 1.14,
        "peugeot": 1.12,
        "citroen": 1.10,
        "jeep": 1.24,
        "caoa chery": 1.18,
        "chery": 1.18,
        "kia": 1.20,
        "kia motors": 1.20,
        "mitsubishi": 1.25,
        "suzuki": 1.24,
        "byd": 1.25,
        "gwm": 1.25,
        "bmw": 1.75,
        "audi": 1.70,
        "mercedes-benz": 1.80,
        "volvo": 1.75,
        "land rover": 1.85,
        "subaru": 1.45,
        "dodge": 1.55,
    }
    mult_marca = mult_marca_map.get(marca_n, 1.00)

    # Tipo de sincronismo (corrente de comando vs correia dentada vs banhada a óleo)
    corrente_modelos = (
        "corolla", "corolla hybrid", "corolla cross", "corolla cross hybrid", "corolla fielder",
        "yaris hatch", "yaris sedan", "etios hatch", "hilux", "hilux sw4", "rav4",
        "civic", "civic hybrid", "fit", "city hatch", "city sedan", "hr-v", "wr-v", "cr-v", "accord",
        "hb20", "hb20s", "creta", "i30", "ix35", "elantra", "azera", "santa fe",
        "kicks", "versa", "march", "sentra", "frontier", "tiida", "livina",
        "kwid", "kardian", "fluence",
        "fusion", "maverick", "territory", "edge",
        "cerato", "soul", "picanto", "sportage", "sorento",
        "asx", "lancer", "outlander", "l200 triton",
        "320i", "x1", "c180", "xc60", "haval h6",
    )
    corrente_por_regra = (
        any(m in tudo for m in corrente_modelos)
        or ("focus" in tudo and "2.0" in versao_n)
        or (any(m in tudo for m in ("argo", "cronos", "pulse", "strada")) and ("firefly" in versao_n or "1.0" in versao_n or "1.3" in versao_n) and "t200" not in versao_n)
        or ("mobi" in tudo and "drive" in versao_n)
        or (any(m in tudo for m in ("sandero", "logan")) and "sce" in versao_n)
        or ("duster" in tudo and "1.3" in versao_n)
        or (any(m in tudo for m in ("compass", "commander", "renegade", "toro", "fastback")) and ("t270" in versao_n or ("2.0" in versao_n and not diesel)))
        or ("208" in tudo and "firefly" in versao_n)
        or ("c3" in tudo and "firefly" in versao_n)
        or ("ka" in tudo and "1.0" in versao_n and ano_ini >= 2015)
        or ("ecosport" in tudo and "1.5" in versao_n)
        or ("thp" in versao_n)
        or ("tsi" in versao_n and any(k in versao_n for k in ("1.4", "2.0", "1.8")))
        or any(k in tudo for k in ("opala", "chevette", "fusca", "kombi"))
    )
    banhada_oleo = (
        (any(m in tudo for m in ("onix hatch", "onix plus")) and ano_ini >= 2020)
        or ("tracker" in tudo and ano_ini >= 2020)
        or ("montana" in tudo and ano_ini >= 2023)
        or ("ka" in tudo and "1.5" in versao_n and ano_ini >= 2019)
    )
    tem_correia_dentada = not corrente_por_regra
    if not tem_correia_dentada:
        nota_correia = "Motor usa corrente/engrenagem de comando (sem troca periódica por km; apenas inspeção preventiva)."
    elif banhada_oleo:
        nota_correia = "Correia dentada banhada a óleo: usar estritamente o óleo especificado no manual!"
    else:
        nota_correia = "Trocar junto com tensor/rolamento. Rompimento pode causar dano grave ao motor."

    # Direção elétrica vs hidráulica
    hidraulica = (
        ("focus" in tudo and ano_ini <= 2013)
        or any(m in tudo for m in (
            "fiesta rocam", "celta", "classic", "palio", "uno", "grand siena", "siena",
            "gol", "voyage", "fox", "saveiro", "parati", "santana", "bora", "spacefox",
            "sandero", "logan", "duster", "s10", "hilux", "frontier", "l200", "amarok",
            "vectra", "astra", "corsa", "meriva", "zafira", "agile", "monza", "kadett", "omega", "opala",
            "xsara", "206", "207", "307", "c4", "stilo", "punto", "bravo", "linea", "idea", "doblo", "fiorino", "marea", "tempra",
            "escort", "tucson", "pajero", "scenic", "megane",
        ))
        or (any(m in tudo for m in ("onix hatch", "prisma", "cobalt")) and ano_ini <= 2016)
        or ("ecosport" in tudo and ano_ini <= 2012)
        or ("strada" in tudo and ano_ini <= 2020)
        or ("civic" in tudo and ano_ini <= 2011)
        or ("corolla" in tudo and ano_ini <= 2008)
    )
    if "duster" in tudo and ano_ini >= 2022:
        hidraulica = False
    if any(m in tudo for m in ("sandero", "logan")) and ano_ini >= 2020:
        hidraulica = False
    if "c4 cactus" in tudo:
        hidraulica = False
    direcao_eletrica = not hidraulica

    resumo_partes = [
        cat_lbl,
        v.get("combustivel", "Flex"),
        "Dupla embreagem" if dupla_emb else ("Automático/CVT" if automatico else "Manual"),
        "Corrente de comando" if not tem_correia_dentada else ("Correia banhada a óleo" if banhada_oleo else "Correia dentada"),
        "Dir. elétrica" if direcao_eletrica else "Dir. hidráulica",
    ]
    return {
        "nome": v.get("nome", ""),
        "categoria": categoria,
        "mult_porte": mult_porte,
        "mult_pneu": mult_pneu,
        "mult_susp": mult_susp,
        "mult_freio": mult_freio,
        "mult_marca": mult_marca,
        "turbo": turbo,
        "diesel": diesel,
        "hibrido": hibrido,
        "automatico": automatico,
        "dupla_emb": dupla_emb,
        "tem_correia_dentada": tem_correia_dentada,
        "banhada_oleo": banhada_oleo,
        "nota_correia": nota_correia,
        "direcao_eletrica": direcao_eletrica,
        "resumo": " · ".join(resumo_partes),
    }


def estimar_manutencao_por_veiculo(
    v: Dict[str, Any],
    base_itens: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Retorna lista de manutenção com preços, intervalos e observações estimados para o modelo."""
    pf = classificar_perfil_manutencao(v)
    fator_geral = pf["mult_porte"] * pf["mult_marca"]
    fator_motor = fator_geral * (1.22 if pf["turbo"] else 1.0)
    fator_pneu = pf["mult_pneu"] * (0.97 + (pf["mult_marca"] - 1.0) * 0.25)
    fator_susp = pf["mult_susp"] * pf["mult_marca"]
    fator_freio = pf["mult_freio"] * pf["mult_marca"]
    marca_lbl = str(v.get("marca") or "")
    modelo_lbl = str(v.get("modelo") or "")

    resultado: List[Dict[str, Any]] = []
    for raw in base_itens:
        it = dict(raw)
        nome = str(it.get("Item") or "").strip()
        n = _norm(nome)
        preco_base = float(it.get("Preço (R$)") or 0.0)
        km_base = float(it.get("Intervalo (km)") or 10000.0)
        obs = str(it.get("Observação") or "")
        novo_preco = preco_base
        novo_km = km_base

        if preco_base <= 0.0:
            novo_preco = 0.0
        elif "calibragem" in n:
            novo_preco = 0.0
        elif "agua/fluido do limpador" in n:
            novo_preco = 25.0
        elif "lavagem tecnica" in n or "enceramento" in n or "hidratacao de bancos" in n or "polimento e vitrificacao" in n:
            novo_preco = _arredondar_brl(preco_base * (0.92 if pf["categoria"] == "subcompacto" else (1.22 if pf["categoria"] in ("suv_medio", "picape_media") else 1.0)))
        elif "oleo do motor" in n:
            if pf["diesel"]:
                novo_preco = _arredondar_brl(760.0 * pf["mult_marca"])
                obs = "Motor Diesel (7–9 L de óleo sintético específico p/ DPF). Seguir manual rigorosamente."
            elif pf["turbo"]:
                novo_preco = _arredondar_brl(390.0 * pf["mult_marca"] * (0.95 if pf["categoria"] == "compacto" else 1.05))
                obs = "Motor turbo exige óleo sintético específico (troca rigorosa no prazo)."
            else:
                novo_preco = _arredondar_brl(preco_base * (0.86 if pf["categoria"] == "subcompacto" else 1.0) * pf["mult_marca"])
                if pf["banhada_oleo"]:
                    obs = "ATENÇÃO: correia banhada a óleo — use apenas o óleo exato homologado!"
        elif "filtro de combustivel" in n:
            if pf["diesel"]:
                novo_preco = _arredondar_brl(180.0 * pf["mult_marca"])
                obs = "Filtro de combustível diesel (separador de água). Essencial p/ proteger bicos e bomba."
            else:
                novo_preco = _arredondar_brl(preco_base * pf["mult_marca"])
        elif "filtro de ar do motor" in n:
            novo_preco = _arredondar_brl(preco_base * fator_motor)
        elif "filtro do ar-condicionado" in n:
            novo_preco = _arredondar_brl(preco_base * pf["mult_marca"])
        elif "alinhamento, balanceamento" in n or "geometria traseira" in n:
            novo_preco = _arredondar_brl(preco_base * (0.90 if pf["categoria"] == "subcompacto" else (1.28 if pf["categoria"] in ("suv_medio", "picape_media") else 1.0)))
        elif "pneus (4 pneus" in n:
            novo_preco = _arredondar_brl(1800.0 * fator_pneu)
            if pf["categoria"] == "picape_media":
                novo_km = 50000.0
                obs = "Jogo de pneus A/T ou H/T para picape média. Acompanhar TWI e validade DOT (5 anos)."
        elif "pastilhas de freio" in n:
            novo_preco = _arredondar_brl(preco_base * fator_freio)
            if pf["hibrido"]:
                novo_km = 60000.0
                obs = "Híbrido: frenagem regenerativa dobra a vida útil média das pastilhas."
        elif "discos de freio" in n:
            novo_preco = _arredondar_brl(preco_base * fator_freio)
            if pf["hibrido"]:
                novo_km = 100000.0
                obs = "Híbrido: discos sofrem bem menos desgaste graças à frenagem regenerativa."
        elif "lonas / sapatas" in n or "mangueiras e flexiveis de freio" in n or "cabo e regulagem do freio de mao" in n or "fluido de freio" in n:
            novo_preco = _arredondar_brl(preco_base * (0.95 + (fator_freio - 1.0) * 0.6))
        elif "velas de ignicao" in n:
            if pf["diesel"]:
                novo_preco = 0.0
                obs = "Não aplicável em motor Diesel (ignição por compressão; possui velas aquecedoras)."
            elif pf["turbo"]:
                novo_preco = _arredondar_brl(460.0 * pf["mult_marca"])
                obs = "Motor turbo costuma usar velas de irídio/platina específicas (checar intervalo do manual)."
            else:
                novo_preco = _arredondar_brl(preco_base * pf["mult_marca"])
        elif "cabos de vela e bobina" in n:
            if pf["diesel"]:
                novo_preco = 0.0
                obs = "Não aplicável em motor Diesel."
            elif pf["turbo"]:
                novo_preco = _arredondar_brl(520.0 * pf["mult_marca"])
                obs = "Geralmente utiliza bobinas individuais por cilindro; avaliar falhas em scanner."
            else:
                novo_preco = _arredondar_brl(preco_base * pf["mult_marca"])
        elif "limpeza de bicos injetores" in n:
            if pf["diesel"]:
                novo_preco = _arredondar_brl(650.0 * pf["mult_marca"])
                obs = "Injeção direta diesel: usar diesel S10 e verificar bicos em bancada especializada."
            elif pf["turbo"]:
                novo_preco = _arredondar_brl(360.0 * pf["mult_marca"])
                obs = "Injeção direta/turbo: priorizar combustível de boa procedência."
            else:
                novo_preco = _arredondar_brl(preco_base * pf["mult_marca"])
        elif "corpo de borboleta" in n:
            if pf["diesel"]:
                novo_preco = _arredondar_brl(260.0 * pf["mult_marca"])
            else:
                novo_preco = _arredondar_brl(preco_base * pf["mult_marca"])
        elif "bateria automotiva" in n:
            if pf["diesel"]:
                novo_preco = _arredondar_brl(840.0 * (0.98 + (pf["mult_marca"] - 1.0) * 0.3))
                obs = "Bateria de alta capacidade (70–90 Ah) indicada para motor Diesel."
            elif pf["categoria"] in ("suv_medio", "picape_media", "seda_grande"):
                novo_preco = _arredondar_brl(640.0 * (0.98 + (pf["mult_marca"] - 1.0) * 0.3))
            elif pf["categoria"] == "subcompacto":
                novo_preco = _arredondar_brl(380.0)
            else:
                novo_preco = _arredondar_brl(preco_base * (0.95 + (pf["mult_marca"] - 1.0) * 0.3))
        elif "kit correia dentada" in n:
            if not pf["tem_correia_dentada"]:
                novo_preco = 0.0
                obs = pf["nota_correia"]
            elif pf["banhada_oleo"]:
                novo_preco = _arredondar_brl(1950.0 * pf["mult_marca"])
                novo_km = 100000.0
                obs = pf["nota_correia"]
            else:
                novo_preco = _arredondar_brl(preco_base * fator_motor)
                obs = pf["nota_correia"]
        elif "correia de acessorios" in n:
            novo_preco = _arredondar_brl(preco_base * fator_motor)
        elif "oleo do cambio" in n:
            if pf["dupla_emb"]:
                novo_preco = _arredondar_brl(1550.0 * pf["mult_marca"])
                novo_km = 60000.0
                obs = "Câmbio automatizado de dupla embreagem: exige fluido e mão de obra específicos."
            elif pf["automatico"]:
                novo_preco = _arredondar_brl(1150.0 * pf["mult_marca"] * (1.2 if pf["diesel"] else 1.0))
                novo_km = 60000.0
                obs = "Troca completa do fluido de câmbio automático/CVT (por diálise/máquina) evita trancos."
            else:
                novo_preco = _arredondar_brl(340.0 * pf["mult_marca"])
                obs = "Câmbio manual: troca preventiva evita engates duros e desgaste de sincronizadores."
        elif "kit embreagem" in n:
            if pf["automatico"] and not pf["dupla_emb"]:
                novo_preco = 0.0
                obs = "Não aplicável em câmbio automático convencional/CVT (conversor de torque/polias)."
            elif pf["dupla_emb"]:
                novo_preco = _arredondar_brl(3800.0 * pf["mult_marca"])
                novo_km = 100000.0
                obs = "Conjunto de dupla embreagem tem custo mais elevado; verificar ruídos/trepidações."
            else:
                novo_preco = _arredondar_brl(preco_base * fator_geral * (1.18 if pf["turbo"] else 1.0))
        elif "fluido da direcao hidraulica" in n:
            if pf["direcao_eletrica"]:
                novo_preco = 0.0
                obs = "Veículo com direção elétrica (não utiliza fluido hidráulico)."
            else:
                novo_preco = _arredondar_brl(preco_base * pf["mult_marca"])
        elif "amortecedores (jogo" in n or "kits de amortecedor" in n or "molas da suspensao" in n or "buchas de bandeja" in n or "terminais de direcao" in n or "coifas e reparo da caixa de direcao" in n:
            novo_preco = _arredondar_brl(preco_base * fator_susp)
        elif "bomba d'agua" in n or "valvula termostatica" in n or "reservatorio de expansao" in n or "radiador / eletroventilador" in n or "fluido de arrefecimento" in n:
            novo_preco = _arredondar_brl(preco_base * fator_motor)
        elif "bomba de combustivel" in n:
            if pf["diesel"]:
                novo_preco = _arredondar_brl(980.0 * pf["mult_marca"])
                obs = "Sistema de alta pressão diesel requer atenção redobrada à água e sujeira no tanque."
            else:
                novo_preco = _arredondar_brl(preco_base * fator_geral)
        elif "sonda lambda" in n:
            if pf["diesel"]:
                novo_preco = _arredondar_brl(560.0 * pf["mult_marca"])
                obs = "Sensor de NOx/oxigênio em veículos diesel tem custo mais elevado."
            else:
                novo_preco = _arredondar_brl(preco_base * pf["mult_marca"])
        elif "catalisador" in n:
            if pf["diesel"]:
                novo_preco = _arredondar_brl(3200.0 * pf["mult_marca"])
                obs = "Filtro de partículas (DPF) / catalisador diesel; evitar uso apenas em trechos curtos."
            else:
                novo_preco = _arredondar_brl(preco_base * fator_geral)
        elif "rolamentos de roda" in n or "juntas homocineticas" in n or "coxins do motor" in n or "escapamento" in n or "retentores" in n:
            novo_preco = _arredondar_brl(preco_base * fator_geral)
        elif "junta da tampa de valvulas" in n or "sensores de rotacao" in n:
            novo_preco = _arredondar_brl(preco_base * fator_motor)
        else:
            novo_preco = _arredondar_brl(preco_base * (0.94 + (fator_geral - 1.0) * 0.55))

        it["Preço (R$)"] = round(float(novo_preco), 2)
        it["Intervalo (km)"] = float(novo_km)
        if obs:
            it["Observação"] = obs
        resultado.append(it)

    pf["obs_resumo"] = f"{marca_lbl} {modelo_lbl} ({pf['resumo']})"
    return resultado, pf


# ==============================================================================
# INTEGRAÇÃO COM TABELA FIPE (COBRE TODOS OS MODELOS VENDIDOS NO BRASIL)
# ==============================================================================
_FIPE_BASE_URL = "https://parallelum.com.br/fipe/api/v1/carros"
_FIPE_CACHE_MARCAS: Dict[str, Any] = {"ts": 0.0, "data": []}
_FIPE_CACHE_MODELOS: Dict[str, Dict[str, Any]] = {}
_FIPE_TTL_SEG = 86400.0

# Mapa auxiliar para permitir busca direta pelo nome do modelo mesmo sem digitar a marca
_MODELO_PARA_MARCA_FIPE: Dict[str, List[str]] = {
    "vectra": ["gm - chevrolet"],
    "astra": ["gm - chevrolet"],
    "corsa": ["gm - chevrolet"],
    "meriva": ["gm - chevrolet"],
    "zafira": ["gm - chevrolet"],
    "cobalt": ["gm - chevrolet"],
    "omega": ["gm - chevrolet"],
    "monza": ["gm - chevrolet"],
    "kadett": ["gm - chevrolet"],
    "opala": ["gm - chevrolet"],
    "chevette": ["gm - chevrolet"],
    "captiva": ["gm - chevrolet"],
    "cruze": ["gm - chevrolet"],
    "onix": ["gm - chevrolet"],
    "prisma": ["gm - chevrolet"],
    "tracker": ["gm - chevrolet"],
    "s10": ["gm - chevrolet"],
    "xsara": ["citroen"],
    "picasso": ["citroen"],
    "c3": ["citroen"],
    "c4": ["citroen"],
    "c5": ["citroen"],
    "aircross": ["citroen"],
    "206": ["peugeot"],
    "207": ["peugeot"],
    "208": ["peugeot"],
    "307": ["peugeot"],
    "308": ["peugeot"],
    "408": ["peugeot"],
    "3008": ["peugeot"],
    "focus": ["ford"],
    "fiesta": ["ford"],
    "ka": ["ford"],
    "ecosport": ["ford"],
    "fusion": ["ford"],
    "escort": ["ford"],
    "ranger": ["ford"],
    "golf": ["vw - volkswagen"],
    "gol": ["vw - volkswagen"],
    "polo": ["vw - volkswagen"],
    "virtus": ["vw - volkswagen"],
    "nivus": ["vw - volkswagen"],
    "t-cross": ["vw - volkswagen"],
    "tcross": ["vw - volkswagen"],
    "jetta": ["vw - volkswagen"],
    "bora": ["vw - volkswagen"],
    "passat": ["vw - volkswagen"],
    "santana": ["vw - volkswagen"],
    "parati": ["vw - volkswagen"],
    "fusca": ["vw - volkswagen"],
    "kombi": ["vw - volkswagen"],
    "tiguan": ["vw - volkswagen"],
    "amarok": ["vw - volkswagen"],
    "uno": ["fiat"],
    "palio": ["fiat"],
    "siena": ["fiat"],
    "argo": ["fiat"],
    "cronos": ["fiat"],
    "mobi": ["fiat"],
    "punto": ["fiat"],
    "stilo": ["fiat"],
    "bravo": ["fiat"],
    "linea": ["fiat"],
    "marea": ["fiat"],
    "tempra": ["fiat"],
    "toro": ["fiat"],
    "strada": ["fiat"],
    "pulse": ["fiat"],
    "fastback": ["fiat"],
    "corolla": ["toyota"],
    "hilux": ["toyota"],
    "yaris": ["toyota"],
    "etios": ["toyota"],
    "sw4": ["toyota"],
    "rav4": ["toyota"],
    "civic": ["honda"],
    "fit": ["honda"],
    "city": ["honda"],
    "hr-v": ["honda"],
    "hrv": ["honda"],
    "cr-v": ["honda"],
    "accord": ["honda"],
    "hb20": ["hyundai"],
    "creta": ["hyundai"],
    "i30": ["hyundai"],
    "ix35": ["hyundai"],
    "tucson": ["hyundai"],
    "azera": ["hyundai"],
    "elantra": ["hyundai"],
    "clio": ["renault"],
    "sandero": ["renault"],
    "logan": ["renault"],
    "kwid": ["renault"],
    "duster": ["renault"],
    "megane": ["renault"],
    "scenic": ["renault"],
    "fluence": ["renault"],
    "kicks": ["nissan"],
    "versa": ["nissan"],
    "sentra": ["nissan"],
    "march": ["nissan"],
    "tiida": ["nissan"],
    "frontier": ["nissan"],
    "renegade": ["jeep"],
    "compass": ["jeep"],
    "commander": ["jeep"],
    "cerato": ["kia motors"],
    "sportage": ["kia motors"],
    "soul": ["kia motors"],
    "pajero": ["mitsubishi"],
    "lancer": ["mitsubishi"],
    "asx": ["mitsubishi"],
    "l200": ["mitsubishi"],
    "tiggo": ["caoa chery", "chery"],
    "arrizo": ["caoa chery", "chery"],
    "troller": ["troller"],
    "impreza": ["subaru"],
    "forester": ["subaru"],
    "legacy": ["subaru"],
    "xc60": ["volvo"],
    "xc40": ["volvo"],
    "evoque": ["land rover"],
    "discovery": ["land rover"],
    "dolphin": ["byd"],
    "song": ["byd"],
    "haval": ["gwm"],
    "320i": ["bmw"],
    "x1": ["bmw"],
    "a3": ["audi"],
    "q3": ["audi"],
    "c180": ["mercedes-benz"],
    "journey": ["dodge"],
}


def _fipe_get_json(url: str, timeout: float = 2.5) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "CalculadoraKmCarro/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _fipe_listar_marcas() -> List[Dict[str, str]]:
    agora = time.time()
    if _FIPE_CACHE_MARCAS["data"] and (agora - float(_FIPE_CACHE_MARCAS["ts"])) < _FIPE_TTL_SEG:
        return _FIPE_CACHE_MARCAS["data"]
    try:
        dados = _fipe_get_json(f"{_FIPE_BASE_URL}/marcas", timeout=2.5)
        if isinstance(dados, list) and dados:
            _FIPE_CACHE_MARCAS["ts"] = agora
            _FIPE_CACHE_MARCAS["data"] = dados
            return dados
    except Exception:
        pass
    return _FIPE_CACHE_MARCAS["data"] or []


def _fipe_listar_modelos(cod_marca: str) -> List[Dict[str, Any]]:
    agora = time.time()
    ent = _FIPE_CACHE_MODELOS.get(cod_marca)
    if ent and ent.get("data") and (agora - float(ent.get("ts") or 0.0)) < _FIPE_TTL_SEG:
        return ent["data"]
    try:
        dados = _fipe_get_json(f"{_FIPE_BASE_URL}/marcas/{cod_marca}/modelos", timeout=2.8)
        modelos = dados.get("modelos") if isinstance(dados, dict) else []
        if isinstance(modelos, list) and modelos:
            _FIPE_CACHE_MODELOS[cod_marca] = {"ts": agora, "data": modelos}
            return modelos
    except Exception:
        pass
    return (ent or {}).get("data") or []


def _estimar_veiculo_de_fipe(marca_fipe: str, modelo_fipe: str) -> Dict[str, Any]:
    """Cria registro compatível com estimativa realista de consumo a partir do nome FIPE."""
    marca_limpa = re.sub(r"^(GM|VW)\s*-\s*", "", str(marca_fipe or "")).strip()
    if str(marca_fipe or "").upper().startswith("VW"):
        marca_limpa = "Volkswagen"
    elif str(marca_fipe or "").upper().startswith("GM"):
        marca_limpa = "Chevrolet"

    m_norm = _norm(modelo_fipe)
    diesel = "diesel" in m_norm or "tdi" in m_norm
    hibrido = any(k in m_norm for k in ("hibrid", "hybrid", "hev", "phev", "dm-i", "e hev"))
    eletrico = any(k in m_norm for k in ("eletric", "ev ", " e-", "bev")) and not hibrido
    flex = ("flex" in m_norm) or ("totalflex" in m_norm) or ("flexpower" in m_norm) or ("hi-flex" in m_norm) or ("bi-fuel" in m_norm)
    turbo = any(k in m_norm for k in ("turbo", "tsi", "tfsi", "thp", "tgdi", "t200", "t270", "ecoboost", "tce", "biturbo"))
    aut = any(k in m_norm for k in ("aut", "cvt", "dsg", "dct", "tiptronic", "powershift", "s-tronic", "multitronic"))

    cil_m = re.search(r"\b([1-6][.,][0-9])\b", m_norm)
    cil = float(cil_m.group(1).replace(",", ".")) if cil_m else (2.0 if any(k in m_norm for k in ("v6", "v8")) else 1.6)
    if "v6" in m_norm and cil < 2.5:
        cil = 3.0
    if "v8" in m_norm and cil < 3.5:
        cil = 4.2

    # Base urbana gasolina pela cilindrada e peso estimado
    if hibrido:
        cid_g, rod_g = 15.8, 14.5
    elif eletrico:
        cid_g, rod_g = 25.0, 22.0
    elif diesel:
        cid_g = 10.2 if cil <= 2.2 else 9.0
        rod_g = 12.6 if cil <= 2.2 else 11.0
    else:
        if cil <= 1.05:
            cid_g, rod_g = (12.8, 15.2) if turbo else (12.6, 14.8)
        elif cil <= 1.45:
            cid_g, rod_g = (11.5, 14.2) if turbo else (11.4, 13.8)
        elif cil <= 1.65:
            cid_g, rod_g = (10.6, 13.4) if turbo else (10.2, 13.1)
        elif cil <= 1.85:
            cid_g, rod_g = 9.6, 12.5
        elif cil <= 2.25:
            cid_g, rod_g = (9.4, 12.4) if turbo else (8.6, 11.7)
        elif cil <= 2.85:
            cid_g, rod_g = 7.8, 10.6
        else:
            cid_g, rod_g = 6.8, 9.5
        if aut:
            cid_g = round(cid_g * 0.93, 1)
            rod_g = round(rod_g * 0.96, 1)
        if any(k in m_norm for k in ("suv", "4x4", "sw4", "pajero", "compass", "tucson", "sportage", "picasso", "zafira", "duster", "captiva", "ranger", "s10", "hilux")):
            cid_g = round(cid_g * 0.90, 1)
            rod_g = round(rod_g * 0.89, 1)

    cid_g = round(max(4.5, cid_g), 1)
    rod_g = round(max(6.0, rod_g), 1)
    if flex:
        cid_e = round(cid_g * 0.70, 1)
        rod_e = round(rod_g * 0.70, 1)
        comb_lbl = "Flex"
    else:
        cid_e, rod_e = 0.0, 0.0
        comb_lbl = "Híbrido" if hibrido else ("Elétrico" if eletrico else ("Diesel" if diesel else "Gasolina"))

    nome_comp = f"{marca_limpa} {modelo_fipe}".strip()
    return {
        "nome": nome_comp,
        "marca": marca_limpa,
        "modelo": str(modelo_fipe or "").strip(),
        "versao": str(modelo_fipe or "").strip(),
        "ano_ini": 2012,
        "ano_fim": 2025,
        "combustivel": comb_lbl,
        "cid_gas": cid_g,
        "rod_gas": rod_g,
        "cid_eta": cid_e,
        "rod_eta": rod_e,
        "fonte": "FIPE",
    }


def buscar_veiculos_completo(termo: str, limite: int = 15) -> List[Tuple[str, str]]:
    """Busca primeiro na base INMETRO/local e complementa ao vivo com todos os modelos da Tabela FIPE."""
    locais = buscar_veiculos_inmetro(termo, limite=limite)
    q = _norm(termo)
    if len(q) < 3 or len(locais) >= limite:
        return locais

    tokens = [t for t in q.split(" ") if t and not re.fullmatch(r"(19|20)\d{2}", t)]
    if not tokens:
        return locais

    marcas = _fipe_listar_marcas()
    if not marcas:
        return locais

    # Identifica quais marcas FIPE consultar (pelo nome da marca digitado ou pelo dicionário modelo->marca)
    marcas_alvo: List[Dict[str, str]] = []
    nomes_alvo_norm: set = set()
    for t in tokens:
        for kw, m_list in _MODELO_PARA_MARCA_FIPE.items():
            if t == kw or (len(t) >= 3 and kw.startswith(t)):
                for mn in m_list:
                    nomes_alvo_norm.add(mn)

    for m in marcas:
        mn = _norm(m.get("nome"))
        if any(t in mn for t in tokens if len(t) >= 3) or mn in nomes_alvo_norm:
            marcas_alvo.append(m)
        if len(marcas_alvo) >= 2:
            break

    if not marcas_alvo:
        return locais

    vistas = {_norm(v_nome) for _, v_nome in locais}
    extras_fipe: List[Tuple[str, str]] = []
    for m_obj in marcas_alvo:
        cod_m = str(m_obj.get("codigo") or "")
        nome_m = str(m_obj.get("nome") or "")
        mn_clean = _norm(re.sub(r"^(GM|VW)\s*-\s*", "", nome_m))
        modelos_m = _fipe_listar_modelos(cod_m)
        tokens_modelo = [t for t in tokens if t not in mn_clean and not mn_clean.startswith(t)]
        if not tokens_modelo:
            tokens_modelo = tokens
        for mod in modelos_m:
            mod_nome = str(mod.get("nome") or "").strip()
            if not mod_nome:
                continue
            hay_m = _norm(f"{nome_m} {mod_nome}")
            if not all(t in hay_m for t in tokens_modelo):
                continue
            est = _estimar_veiculo_de_fipe(nome_m, mod_nome)
            if _norm(est["nome"]) in vistas:
                continue
            vistas.add(_norm(est["nome"]))
            lbl_f = f"[FIPE] {_formatar_label_veiculo(est)}"
            val_f = f"__CG_FIPE__:{nome_m}||{mod_nome}"
            extras_fipe.append((lbl_f, val_f))
            if len(locais) + len(extras_fipe) >= limite:
                break
        if len(locais) + len(extras_fipe) >= limite:
            break

    return locais + extras_fipe


def resolver_veiculo_selecionado(valor: str) -> Optional[Dict[str, Any]]:
    s = str(valor or "").strip()
    if not s:
        return None
    if s.startswith("__CG_FIPE__:"):
        resto = s.split(":", 1)[1]
        if "||" in resto:
            marca_f, mod_f = resto.split("||", 1)
            return _estimar_veiculo_de_fipe(marca_f, mod_f)
    local = obter_veiculo_inmetro_exato(s)
    if local is not None:
        copia = dict(local)
        copia.setdefault("fonte", "INMETRO")
        return copia
    return None