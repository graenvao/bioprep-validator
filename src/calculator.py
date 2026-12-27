"""Wet-lab calculators for BioPrep Validator.

Functions read molecular weights from ``data/reagents_db.csv`` (PROMPT 1)
wherever possible, instead of hard-coding them. The only hard-coded masses
are for recipe components that are *not* in the CSV (phosphate salts,
tryptone, yeast extract) — those are documented in ``get_buffer_recipe``.

Concentration units supported:
    M, mM, uM (also µM / μM), nM, mg/mL, ug/mL (also µg/mL), % (w/v)
    % (w/v) means grams per 100 mL, i.e. 1% = 10 mg/mL = 10 g/L.

Volume units supported: L, mL, uL (also µL / μL).
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

_DEFAULT_CSV = Path(__file__).resolve().parent.parent / "data" / "reagents_db.csv"

# Reagents whose molecular weight must NOT be used for a molarity mass
# calculation: proteins / enzymes (category Protein/Enzyme, formula
# "protein") and polymers / proprietary mixtures (formula "polymer" or
# "proprietary mixture"). Their CSV molecular_weight_g_mol is an approximate
# average for a mixture, not a single-molecule MW, so a molarity-based
# mass is misleading. load_reagents() still returns the CSV value; the
# mass functions below refuse these explicitly.
_NON_MOLAR_FORMULAS = {"protein", "polymer", "proprietary mixture"}
_NON_MOLAR_CATEGORIES = {"protein", "enzyme"}


def _parse_mw(raw: str | None) -> float | None:
    """Parse a molecular_weight_g_mol CSV cell to float, or None for N/A."""
    if raw is None:
        return None
    raw = str(raw).strip()
    if raw == "" or raw.upper() == "N/A":
        return None
    try:
        value = float(raw)
    except ValueError:
        raise ValueError(f"Invalid molecular weight in reagents database: {raw!r}")
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"Invalid molecular weight in reagents database: {raw!r}")
    return value


def load_reagents(csv_path: str | Path | None = None) -> dict[str, dict]:
    """Load ``reagents_db.csv`` into ``{reagent_name: info_dict}``.

    Each info dict contains:
    ``reagent_name``, ``formula``, ``molecular_weight`` (float or None),
    ``molecular_weight_g_mol`` (same value, for CSV-column compatibility),
    ``category``, ``solubility_water``, ``storage_temp``,
    ``ghs_hazard_codes`` and ``safety_notes``.

    Args:
        csv_path: Path to the CSV. Defaults to
            ``<project>/data/reagents_db.csv`` relative to this file.

    Raises:
        FileNotFoundError: If the CSV does not exist.
    """
    path = Path(csv_path) if csv_path is not None else _DEFAULT_CSV
    if not path.exists():
        raise FileNotFoundError(f"Reagents database not found: {path}")
    reagents: dict[str, dict] = {}
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            name = (row.get("reagent_name") or "").strip()
            if not name:
                continue
            if any(existing.lower() == name.lower() for existing in reagents):
                raise ValueError(f"Duplicate reagent name in database: {name}")
            mw = _parse_mw(row.get("molecular_weight_g_mol"))
            reagents[name] = {
                "reagent_name": name,
                "formula": (row.get("formula") or "").strip(),
                "molecular_weight": mw,
                "molecular_weight_g_mol": mw,
                "category": (row.get("category") or "").strip(),
                "solubility_water": (row.get("solubility_water") or "").strip(),
                "storage_temp": (row.get("storage_temp") or "").strip(),
                "ghs_hazard_codes": (row.get("ghs_hazard_codes") or "").strip(),
                "safety_notes": (row.get("safety_notes") or "").strip(),
            }
    return reagents


def get_reagent_info(reagent_name: str, csv_path: str | Path | None = None) -> dict | None:
    """Return the info dict for *reagent_name*, or None if not found.

    Matching is case-insensitive and ignores surrounding whitespace.
    """
    if not reagent_name or not str(reagent_name).strip():
        return None
    reagents = load_reagents(csv_path)
    wanted = str(reagent_name).strip().lower()
    for name, info in reagents.items():
        if name.lower() == wanted:
            return info
    return None


def get_molecular_weight(reagent_name: str, csv_path: str | Path | None = None) -> float | None:
    """Return the molecular weight (g/mol) for *reagent_name*, or None.

    Returns None when the reagent is unknown or its CSV MW is ``N/A``.
    """
    info = get_reagent_info(reagent_name, csv_path)
    if info is None:
        return None
    return info["molecular_weight"]


def _is_molarity_unsuitable(info: dict) -> bool:
    """True if a reagent must not be used for molarity mass calculations."""
    formula = (info.get("formula") or "").strip().lower()
    category = (info.get("category") or "").strip().lower()
    return formula in _NON_MOLAR_FORMULAS or category in _NON_MOLAR_CATEGORIES


# ---------------------------------------------------------------------------
# Unit conversion
# ---------------------------------------------------------------------------

# Factors to mol/L for the purely molar units.
_MOLAR_FACTORS = {"M": 1.0, "mM": 1e-3, "uM": 1e-6, "nM": 1e-9}

# Factors to litres.
_VOLUME_FACTORS = {"L": 1.0, "mL": 1e-3, "uL": 1e-6}


def _normalise_conc_unit(unit: str) -> str:
    """Canonicalise a concentration unit string.

    Accepts ``µM``/``μM`` -> ``uM``, ``µg/mL`` -> ``ug/mL``, case-insensitive
    spellings of the mass units, and ``%``, ``% w/v`` / ``% (w/v)`` -> ``%``.
    Raises ValueError for unknown units.
    """
    if unit is None:
        raise ValueError("Concentration unit is required")
    u = str(unit).strip().replace("µ", "u").replace("μ", "u")
    if u in _MOLAR_FACTORS or u in ("mg/mL", "ug/mL", "%"):
        return u
    low = u.lower()
    if low == "mol/l":
        return "M"
    if low in ("mg/ml", "mg/ml ", "mg per ml"):
        return "mg/mL"
    if low in ("ug/ml", "µg/ml"):
        return "ug/mL"
    if low in ("%", "% w/v", "% (w/v)", "%w/v", "percent"):
        return "%"
    raise ValueError(f"Unknown concentration unit: {unit!r}")


def _normalise_volume_unit(unit: str) -> str:
    """Canonicalise a volume unit string to ``L``, ``mL`` or ``uL``."""
    if unit is None:
        raise ValueError("Volume unit is required")
    u = str(unit).strip().replace("µ", "u").replace("μ", "u")
    if u in _VOLUME_FACTORS:
        return u
    low = u.lower()
    if low in ("litre", "liter", "litres", "liters"):
        return "L"
    if low in ("millilitre", "milliliter", "millilitres", "milliliters"):
        return "mL"
    if low in ("microlitre", "microliter", "microlitres", "microliters"):
        return "uL"
    raise ValueError(f"Unknown volume unit: {unit!r}")


def _require_positive(value: float, label: str) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a number, got {value!r}")
    if not math.isfinite(v):
        raise ValueError(f"{label} must be a finite number, got {v}")
    if v < 0:
        raise ValueError(f"{label} must not be negative, got {v}")
    return v


def to_molar(value: float, unit: str, molecular_weight: float | None = None) -> float:
    """Convert a concentration to mol/L (M).

    Mass-based units (mg/mL, ug/mL, %) require ``molecular_weight`` in
    g/mol and raise ValueError when it is missing. Pure molar units
    (M, mM, uM, nM) need no molecular weight.
    """
    v = _require_positive(value, "Concentration value")
    u = _normalise_conc_unit(unit)
    if u in _MOLAR_FACTORS:
        return v * _MOLAR_FACTORS[u]
    # Mass-based units: value -> g/L, then / MW -> mol/L.
    if molecular_weight is None:
        raise ValueError(
            f"Converting {u} to molar requires a molecular weight, "
            "but none was given (MW is N/A for this reagent)."
        )
    mw = float(molecular_weight)
    if not math.isfinite(mw) or mw <= 0:
        raise ValueError("Molecular weight must be positive")
    if u == "mg/mL":
        grams_per_litre = v  # 1 mg/mL == 1 g/L
    elif u == "ug/mL":
        grams_per_litre = v * 1e-3  # 1 ug/mL == 0.001 g/L
    elif u == "%":
        grams_per_litre = v * 10.0  # 1% w/v == 10 g/L
    else:  # pragma: no cover - normaliser prevents this
        raise ValueError(f"Unknown concentration unit: {unit!r}")
    return grams_per_litre / mw


def from_molar(molar_value: float, unit: str, molecular_weight: float | None = None) -> float:
    """Convert a concentration in mol/L (M) to the requested unit.

    Mass-based target units require ``molecular_weight`` and raise
    ValueError when it is missing.
    """
    m = _require_positive(molar_value, "Molar concentration")
    u = _normalise_conc_unit(unit)
    if u in _MOLAR_FACTORS:
        return m / _MOLAR_FACTORS[u]
    if molecular_weight is None:
        raise ValueError(
            f"Converting molar to {u} requires a molecular weight, "
            "but none was given (MW is N/A for this reagent)."
        )
    mw = float(molecular_weight)
    if not math.isfinite(mw) or mw <= 0:
        raise ValueError("Molecular weight must be positive")
    grams_per_litre = m * mw
    if u == "mg/mL":
        return grams_per_litre  # g/L == mg/mL
    if u == "ug/mL":
        return grams_per_litre * 1e3
    if u == "%":
        return grams_per_litre / 10.0
    raise ValueError(f"Unknown concentration unit: {unit!r}")  # pragma: no cover


def convert_concentration(
    value: float,
    from_unit: str,
    to_unit: str,
    molecular_weight: float | None = None,
) -> float:
    """Convert a concentration between any two supported units.

    Examples: 1 M -> 1000 mM; 58.44 mg/mL NaCl (MW 58.44) -> 1 M;
    10% w/v -> 100 mg/mL. Mass <-> molar conversions require
    ``molecular_weight`` and raise ValueError without it.
    """
    from_u = _normalise_conc_unit(from_unit)
    to_u = _normalise_conc_unit(to_unit)
    # Mass-to-mass conversions (% / mg/mL / ug/mL) need no MW: go via g/L.
    _mass_to_g_per_l = {"mg/mL": 1.0, "ug/mL": 1e-3, "%": 10.0}
    if from_u in _mass_to_g_per_l and to_u in _mass_to_g_per_l:
        _require_positive(value, "Concentration value")
        grams_per_litre = float(value) * _mass_to_g_per_l[from_u]
        return grams_per_litre / _mass_to_g_per_l[to_u]
    molar = to_molar(value, from_unit, molecular_weight)
    return from_molar(molar, to_unit, molecular_weight)


# ---------------------------------------------------------------------------
# Dilution: C1 * V1 = C2 * V2
# ---------------------------------------------------------------------------

def calculate_dilution(
    c1: float,
    c1_unit: str,
    c2: float,
    c2_unit: str,
    v2: float,
    v2_unit: str,
    molecular_weight: float | None = None,
) -> dict:
    """Calculate the stock volume V1 needed for a dilution (C1*V1 = C2*V2).

    Returns a dict with the stock volume in mL (``v1_ml``) and in litres,
    the final volume in mL, and both concentrations in M for verification,
    plus the inputs echoed back. When both concentrations are mass-based,
    the normalization basis is g/L, and c1_M/c2_M are None.

    Raises ValueError when any value is negative, V2 <= 0, C1 <= 0, or
    C2 > C1 (after conversion to M — you cannot dilute to a concentration
    higher than the stock).
    """
    mass_factors = {"mg/mL": 1.0, "ug/mL": 1e-3, "%": 10.0}
    c1_u, c2_u = _normalise_conc_unit(c1_unit), _normalise_conc_unit(c2_unit)
    mass_only = c1_u in mass_factors and c2_u in mass_factors
    basis = "g/L" if mass_only else "mol/L"
    if mass_only:
        c1_m = _require_positive(c1, "Stock concentration (C1)") * mass_factors[c1_u]
        c2_m = _require_positive(c2, "Target concentration (C2)") * mass_factors[c2_u]
    else:
        c1_m = to_molar(c1, c1_unit, molecular_weight)
        c2_m = to_molar(c2, c2_unit, molecular_weight)
    v2_unit_n = _normalise_volume_unit(v2_unit)
    v2_l = _require_positive(v2, "Final volume (V2)") * _VOLUME_FACTORS[v2_unit_n]
    if not all(math.isfinite(x) for x in (c1_m, c2_m, v2_l, v2_l * 1000.0)):
        raise ValueError("Dilution inputs are outside the supported numerical range")
    if v2_l <= 0:
        raise ValueError("Final volume (V2) must be greater than 0")
    if c1_m <= 0:
        raise ValueError("Stock concentration (C1) must be greater than 0")
    if c2_m <= 0:
        raise ValueError("Target concentration (C2) must be greater than 0")
    if c2_m > c1_m and not math.isclose(c2_m, c1_m, rel_tol=1e-12):
        raise ValueError(
            f"Target concentration ({c2_m} {basis}) is higher than the stock "
            f"concentration ({c1_m} {basis}); dilution cannot concentrate a solution."
        )
    v1_l = min(v2_l, (c2_m / c1_m) * v2_l)
    if not math.isfinite(v1_l) or v1_l <= 0:
        raise ValueError("Dilution result is outside the supported numerical range")
    v1_ml = v1_l * 1000.0
    if not math.isfinite(v1_ml):
        raise ValueError("Dilution result is outside the supported numerical range")
    return {
        "c1": float(c1),
        "c1_unit": _normalise_conc_unit(c1_unit),
        "c2": float(c2),
        "c2_unit": _normalise_conc_unit(c2_unit),
        # Mass-only dilution uses g/L; do not mislabel these as mol/L.
        "c1_M": None if mass_only else c1_m,
        "c2_M": None if mass_only else c2_m,
        "c1_normalized": c1_m,
        "c2_normalized": c2_m,
        "concentration_basis": basis,
        "v2": float(v2),
        "v2_unit": v2_unit_n,
        "v2_ml": v2_l * 1000.0,
        "v2_L": v2_l,
        "v1_ml": v1_ml,
        "v1_L": v1_l,
        # Aliases so callers can use whichever name reads best.
        "v1": v1_ml,
        "v1_unit": "mL",
        "stock_volume_ml": v1_ml,
        "volume_stock_ml": v1_ml,
    }


# ---------------------------------------------------------------------------
# Mass from molarity
# ---------------------------------------------------------------------------

def calculate_mass(
    molarity: float,
    molarity_unit: str,
    volume: float,
    volume_unit: str,
    molecular_weight: float,
) -> dict:
    """Calculate the solid mass needed for a solution.

    mass (g) = molarity (mol/L) * volume (L) * MW (g/mol).

    Returns ``{"mass_g": ..., "mass_mg": ..., "molarity_M": ...,
    "volume_L": ..., "molecular_weight": ...}``.

    Raises ValueError when MW is None / <= 0, or molarity / volume are
    negative or zero.
    """
    if molecular_weight is None:
        raise ValueError(
            "Molecular weight is required to calculate mass, but it is "
            "N/A for this reagent (e.g. a protein, polymer or proprietary "
            "mixture has no single-molecule MW)."
        )
    mw = float(molecular_weight)
    if not math.isfinite(mw) or mw <= 0:
        raise ValueError("Molecular weight must be positive")
    molar = to_molar(molarity, molarity_unit, molecular_weight)
    vol_unit = _normalise_volume_unit(volume_unit)
    vol_l = _require_positive(volume, "Volume") * _VOLUME_FACTORS[vol_unit]
    if molar <= 0:
        raise ValueError("Molarity must be greater than 0")
    if vol_l <= 0:
        raise ValueError("Volume must be greater than 0")
    mass_g = molar * vol_l * mw
    if not math.isfinite(mass_g) or mass_g <= 0 or not math.isfinite(mass_g * 1000.0):
        raise ValueError("Mass result is outside the supported numerical range")
    return {
        "mass_g": mass_g,
        "mass_mg": mass_g * 1000.0,
        "grams": mass_g,
        "milligrams": mass_g * 1000.0,
        "molarity_M": molar,
        "molarity": float(molarity),
        "molarity_unit": _normalise_conc_unit(molarity_unit),
        "volume_L": vol_l,
        "volume": float(volume),
        "volume_unit": vol_unit,
        "molecular_weight": mw,
    }


def calculate_mass_for_reagent(
    reagent_name: str,
    molarity: float,
    molarity_unit: str,
    volume: float,
    volume_unit: str,
    csv_path: str | Path | None = None,
) -> dict:
    """Calculate mass for a named reagent, taking MW automatically from CSV.

    Returns the ``calculate_mass`` dict plus ``reagent_name``.
    Raises ValueError when the reagent is unknown, when its MW is N/A,
    or when it is a protein / enzyme / polymer / proprietary mixture
    (BSA, Lysozyme, Proteinase K, Agarose, SYBR Safe, Triton X-100,
    Tween 20, ...), for which a molarity-based mass is not meaningful.
    """
    info = get_reagent_info(reagent_name, csv_path)
    if info is None:
        raise ValueError(f"Unknown reagent: {reagent_name!r}")
    liquid_or_aqueous = {
        "hydrochloric acid", "sodium hypochlorite (bleach)", "ethanol",
        "methanol", "isopropanol", "acetic acid", "chloroform", "phenol",
        "temed", "beta-mercaptoethanol", "glycerol",
    }
    if info["reagent_name"].lower() in liquid_or_aqueous:
        raise ValueError(
            f"{info['reagent_name']} is normally supplied as a liquid or aqueous "
            "stock, so a solid-weighing mass is misleading. Use the actual "
            "product concentration with the dilution calculator instead."
        )
    if _is_molarity_unsuitable(info):
        raise ValueError(
            f"Cannot calculate a molarity-based mass for {info['reagent_name']}: "
            f"it is a {info['category']} ({info['formula']}) with no "
            "single-molecule molecular weight. Weigh it by mass/volume "
            "(e.g. % w/v or mg/mL) instead of by molarity."
        )
    mw = info["molecular_weight"]
    if mw is None:
        raise ValueError(
            f"Cannot calculate mass for {info['reagent_name']}: molecular "
            "weight is N/A in the reagents database."
        )
    result = calculate_mass(molarity, molarity_unit, volume, volume_unit, mw)
    result["reagent_name"] = info["reagent_name"]
    result["formula"] = info["formula"]
    result["category"] = info["category"]
    return result


# ---------------------------------------------------------------------------
# Standard buffer / media recipes (per 1 L, scaled linearly)
# ---------------------------------------------------------------------------

# Per-1-L recipes. Amounts are the standard lab values; components not in
# reagents_db.csv (phosphate salts, tryptone, yeast extract) are documented
# in each recipe's notes / steps, not silently taken from the CSV.
_BUFFER_RECIPES: dict[str, dict] = {
    "1X PBS": {
        "components": [
            {"name": "NaCl", "amount_per_L": 8.0, "unit": "g", "notes": "From CSV, MW 58.44"},
            {"name": "KCl", "amount_per_L": 0.2, "unit": "g", "notes": "Potassium chloride"},
            {"name": "Na2HPO4", "amount_per_L": 1.44, "unit": "g", "notes": "Anhydrous disodium hydrogen phosphate — not in reagents_db.csv; standard PBS component"},
            {"name": "KH2PO4", "amount_per_L": 0.24, "unit": "g", "notes": "Potassium dihydrogen phosphate — not in reagents_db.csv; standard PBS component"},
        ],
        "steps": [
            "Dissolve all salts in ~800 mL distilled water with stirring.",
            "Adjust pH to 7.4 with HCl (or NaOH if needed), then make up to the target volume with distilled water.",
            "Sterilise by autoclaving (121°C, 15 min) or filter-sterilise (0.22 µm). Store at room temperature.",
        ],
    },
    "1M Tris-HCl pH 8.0": {
        "components": [
            {"name": "Tris base", "amount_per_L": 121.14, "unit": "g", "notes": "From CSV, MW 121.14 — 1 mol per litre"},
        ],
        "steps": [
            "Dissolve Tris base in ~800 mL distilled water with stirring.",
            "Adjust pH to 8.0 with concentrated HCl (add slowly, in a fume hood — this is exothermic). Tris pH drifts with temperature, so set the pH at the temperature you will use it.",
            "Make up to the target volume with distilled water, then autoclave (121°C, 15 min). Store at room temperature.",
        ],
    },
    "0.5M EDTA pH 8.0": {
        "components": [
            {"name": "Na2EDTA.2H2O", "amount_per_L": 186.12, "unit": "g", "notes": "Disodium EDTA dihydrate, MW 372.24 g/mol (0.5 mol/L x 372.24). NOTE: this is the standard lab salt, NOT the EDTA free acid (292.24 g/mol) listed in reagents_db.csv — do not use 146.12 g of free acid here, it will not dissolve properly at pH 8.0."},
        ],
        "steps": [
            "Dissolve Na2EDTA.2H2O in ~800 mL distilled water with stirring.",
            "Adjust pH to 8.0 with NaOH pellets / 10 M NaOH (EDTA only dissolves fully near pH 8.0 — add base slowly, it takes time).",
            "Make up to the target volume with distilled water, then autoclave (121°C, 15 min). Store at room temperature.",
        ],
    },
    "1X TAE": {
        "components": [
            {"name": "Tris base", "amount_per_L": 4.84, "unit": "g", "notes": "From CSV, MW 121.14"},
            {"name": "Acetic Acid", "amount_per_L": 1.142, "unit": "mL", "notes": "Glacial acetic acid — corrosive, use in a fume hood"},
            {"name": "0.5M EDTA pH 8.0", "amount_per_L": 2.0, "unit": "mL", "notes": "Use the 0.5M EDTA pH 8.0 stock (see its recipe above)"},
        ],
        "steps": [
            "Dissolve Tris base in ~800 mL distilled water.",
            "Add glacial acetic acid and 0.5M EDTA pH 8.0, mix well.",
            "Make up to the target volume with distilled water. No pH adjustment needed (pH ~8.3). Store at room temperature.",
        ],
    },
    "LB Broth": {
        "components": [
            {"name": "Tryptone", "amount_per_L": 10.0, "unit": "g", "notes": "Not in reagents_db.csv; standard LB component"},
            {"name": "Yeast Extract", "amount_per_L": 5.0, "unit": "g", "notes": "Not in reagents_db.csv; standard LB component"},
            {"name": "NaCl", "amount_per_L": 10.0, "unit": "g", "notes": "From CSV, MW 58.44"},
        ],
        "steps": [
            "Dissolve all components in ~800 mL distilled water with stirring.",
            "Make up to the target volume with distilled water (pH is naturally ~7.0, no adjustment needed for most uses).",
            "Autoclave (121°C, 15 min). Store at room temperature; for LB agar add 15 g/L agar before autoclaving.",
        ],
    },
}

_BUFFER_ALIASES = {
    "1x pbs": "1X PBS",
    "pbs": "1X PBS",
    "1x phosphate buffered saline": "1X PBS",
    "phosphate buffered saline": "1X PBS",
    "1m tris-hcl ph 8.0": "1M Tris-HCl pH 8.0",
    "1m tris-hcl": "1M Tris-HCl pH 8.0",
    "tris-hcl": "1M Tris-HCl pH 8.0",
    "tris hcl": "1M Tris-HCl pH 8.0",
    "tris-hcl ph 8.0": "1M Tris-HCl pH 8.0",
    "1 m tris-hcl ph 8.0": "1M Tris-HCl pH 8.0",
    "0.5m edta ph 8.0": "0.5M EDTA pH 8.0",
    "0.5m edta": "0.5M EDTA pH 8.0",
    "edta": "0.5M EDTA pH 8.0",
    "0.5 m edta ph 8.0": "0.5M EDTA pH 8.0",
    "1x tae": "1X TAE",
    "tae": "1X TAE",
    "lb broth": "LB Broth",
    "lb": "LB Broth",
    "lb media": "LB Broth",
    "luria-bertani broth": "LB Broth",
    "luria bertani broth": "LB Broth",
}


def _canonical_buffer_name(buffer_name: str) -> str:
    """Resolve a user-typed buffer name to one of the 5 canonical names."""
    if buffer_name is None:
        raise ValueError("Buffer name is required")
    key = str(buffer_name).strip()
    if not key:
        raise ValueError("Buffer name is required")
    # Exact (case-insensitive) canonical match first.
    for canonical in _BUFFER_RECIPES:
        if key.lower() == canonical.lower():
            return canonical
    alias = _BUFFER_ALIASES.get(key.lower())
    if alias:
        return alias
    raise ValueError(
        f"Unknown buffer/media: {buffer_name!r}. "
        f"Available: {', '.join(_BUFFER_RECIPES)}"
    )


def get_buffer_recipe(buffer_name: str, target_volume_ml: float) -> dict:
    """Return a scaled recipe for one of the 5 standard buffers/media.

    Recipes are defined per 1 L and scaled linearly to
    ``target_volume_ml``. Returns::

        {"buffer_name": ..., "target_volume_ml": ...,
         "components": [{"name": ..., "amount": ..., "unit": ...,
                         "notes": ...}, ...],
         "steps": [...]}

    The 0.5M EDTA recipe uses 186.12 g/L of Na2EDTA.2H2O (disodium EDTA
    dihydrate, MW 372.24) — the standard lab salt — not the EDTA free
    acid (292.24 g/mol) from the CSV; this is stated in the component
    notes. Phosphate salts, tryptone and yeast extract are not in the
    CSV and are documented as such in their component notes.

    Raises ValueError for unknown buffers or target_volume_ml <= 0.
    """
    canonical = _canonical_buffer_name(buffer_name)
    try:
        volume_ml = float(target_volume_ml)
    except (TypeError, ValueError):
        raise ValueError(f"Target volume must be a number, got {target_volume_ml!r}")
    if not math.isfinite(volume_ml) or volume_ml <= 0:
        raise ValueError("Target volume must be a positive finite number of mL")
    scale = volume_ml / 1000.0
    recipe = _BUFFER_RECIPES[canonical]
    components = [
        {
            "name": comp["name"],
            "amount": comp["amount_per_L"] * scale,
            "unit": comp["unit"],
            "notes": comp["notes"],
        }
        for comp in recipe["components"]
    ]
    if not all(math.isfinite(comp["amount"]) and comp["amount"] > 0 for comp in components):
        raise ValueError("Recipe volume is outside the supported numerical range")
    return {
        "buffer_name": canonical,
        "target_volume_ml": volume_ml,
        "components": components,
        "steps": [
            step.replace("~800 mL", f"~{volume_ml * 0.8:g} mL")
                .replace("autoclaving (121°C, 15 min)", "a validated liquid autoclave cycle for the volume/container/load")
                .replace("autoclave (121°C, 15 min)", "sterilise using a validated liquid autoclave cycle for the volume/container/load")
                .replace("Autoclave (121°C, 15 min)", "Sterilise using a validated liquid autoclave cycle for the volume/container/load")
            for step in recipe["steps"]
        ],
    }


def list_buffer_names() -> list[str]:
    """Return the 5 canonical buffer/media names."""
    return list(_BUFFER_RECIPES)
