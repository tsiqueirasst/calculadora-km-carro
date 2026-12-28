"""Catálogo de referência de consumo urbano/rodoviário (PBEV / INMETRO) para carros vendidos no Brasil."""

from __future__ import annotations

import re
import unicodedata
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