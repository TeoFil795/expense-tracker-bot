import os, gspread, re
from dotenv import load_dotenv
from datetime import datetime, date

load_dotenv()

# === Categorie canoniche (espandibili) ===
CANON = {
    "alimentari": {"spesa", "spesa alimentare", "spesa al supermercato", "supermercato", "alimentari"},
    "ristorazione": {"ristorante", "ristoranti", "cibo", "takeaway", "consegna cibo", "pizzeria", "bar", "caffè", "colazione"},
    "trasporti": {"trasporti", "metro", "autobus", "treno", "taxi", "atm", "navigli", "bus", "trasporto pubblico"},
    "carburante": {"carburante", "benzina", "gasolio"},
    "abitazione": {"abitazione", "casa", "affitto", "mutuo", "affitto casa", "spese casa","condiminio"},
    "utenze": {"utenze", "bollette", "energia", "gas", "luce", "internet", "telefono"},
    "shopping": {"shopping", "abbigliamento", "abbigliamento e accessori", "acquisti", "acquisti vari", "acquisto"},
    "abbonamenti": {"abbonamenti", "subscription", "ricorrenza"},
    "salute": {"salute", "farmacia", "parafarmacia", "medico"},
    "svago": {"svago", "intrattenimento", "cinema", "eventi"},
    "tecnologia": {"elettronica", "tech", "tecnologia"},
    "banche": {"banche", "spese bancarie", "spese finanziarie", "banche e servizi finanziari"},
    "fumo": {"fumo", "tabacchi","tabacco","svapo","vapor8"},
    "bambini": {"bambini", "prenatal"},
    "viaggi": {"viaggi", "hotel", "alloggio"},
    "altro": {"altro"},
}

# Merchant → categoria (override forte)
MERCHANT_TO_CAT = {
     # GDO
    "CONAD": "alimentari",
    "ESSELUNGA": "alimentari",
    "COOP": "alimentari",
    "LIDL": "alimentari",
    "CARREFOUR": "alimentari",
    # Delivery / ristorazione
    "DELIVEROO": "food delivery",
    "JUSTEAT": "food delivery",
    "GLOVO": "food delivery",
    # Carburante
    "KUWAIT PETROLEUM": "carburante",
    "ENI": "carburante",
    "ESSO": "carburante",
    "IP": "carburante",
    "SHELL": "carburante",
    # Trasporti
    "ATM": "trasporti",
    "TRENITALIA": "trasporti",
    "ITALO": "trasporti",
    # Shopping / abbigliamento
    "AMAZON": "shopping",
    "ZALANDO": "shopping",
    "PRENATAL": "bambini",
    "BRUNELLO CUCINELLI": "shopping",
    "LOVABLE": "shopping",
    # Abbonamenti / servizi online
    "SPOTIFY": "abbonamenti",
    "NETFLIX": "abbonamenti",
    "PADDLE": "abbonamenti",
    "DIGITALOCEAN": "abbonamenti",
    # Fumo
    "SMOKE": "fumo"
}

# Keyword (descrizione) → categoria (fallback)
KEYWORD_TO_CAT = {
    r"\bcaff[eè]\b": "ristorazione",
    r"\bbar\b": "ristorazione",
    r"\bpasticceria\b": "ristorazione",
    r"\bmetro\b": "trasporti",
    r"\bpos\b": "shopping",  # generico POS -> shopping come fallback
    r"\bpompa\b": "carburante",
    r"\bbolletta|utenza|energia|gas|luce|fibra|telefono\b": "utenze",
    r"\baffitto|abitazione|mutuo\b": "abitazione",
}

# Quick lookup sinonimi → canonico
SINONIMI = {}
for canon, variants in CANON.items():
    for v in variants:
        SINONIMI[v.lower()] = canon

def _to_float(x):
    if x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    s = str(x).strip().replace("€", "").replace(" ", "")
    s = s.replace(",", ".")
    try:
        return float(s)
    except Exception:
        return None

def _norm_date(d):
    if not d:
        return datetime.now().date().isoformat()
    if isinstance(d, (date, datetime)):
        return (d.date() if isinstance(d, datetime) else d).isoformat()
    s = str(d).strip()
    # tenta parse dd/mm/yyyy
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except Exception:
            pass
    return s  # ultima spiaggia: passa com'è

def _normalize_category(categoria: str | None, descrizione: str | None, merchant: str | None) -> str:
    # 1) Merchant override
    m = (merchant or "").upper()
    for key, cat in MERCHANT_TO_CAT.items():
        if key in m:
            return cat

    # 2) Sinonimi diretti
    if categoria:
        cat_lower = categoria.strip().lower()
        if cat_lower in SINONIMI:
            return SINONIMI[cat_lower]

    # 3) Keyword dalla descrizione
    d = (descrizione or "").lower()
    for pattern, cat in KEYWORD_TO_CAT.items():
        if re.search(pattern, d):
            return cat

    # 4) Fallback
    return (categoria or "altro").strip().lower()

def log_expense(entry: dict):
    """Scrive la spesa su Google Sheets con normalizzazione e DATA in prima colonna."""
    # Normalizza
    descrizione = (entry.get("descrizione") or entry.get("Spesa") or "").strip()
    merchant = (entry.get("merchant") or entry.get("Merchant") or "").strip()
    categoria_raw = (entry.get("categoria") or entry.get("Categoria") or "").strip()
    importo = _to_float(entry.get("importo") or entry.get("Importo"))
    confidence = entry.get("confidence") or entry.get("Confidence")
    data_in = entry.get("data") or entry.get("data_valuta") or entry.get("Data") or entry.get("Data_Valuta")

    categoria = _normalize_category(categoria_raw, descrizione, merchant)
    data_iso = _norm_date(data_in)

    # Connessione Sheets
    gc = gspread.service_account(filename="credentials.json")
    sh = gc.open_by_key(os.getenv("GOOGLE_SHEET_ID"))
    ws = sh.worksheet(os.getenv("GOOGLE_SHEET_TAB"))

    # Scrittura: Data | Descrizione | Categoria | Importo | Merchant | Confidence
    ws.append_row(
        [
            data_iso,
            descrizione or "N/D",
            categoria,
            importo if importo is not None else "",
            merchant or "",
            float(str(confidence).replace(",", ".")) if confidence not in (None, "") else "",
        ],
        value_input_option="USER_ENTERED",
    )

def get_existing_categories() -> list[str]:
    """Ritorna l'elenco di categorie uniche dal Google Sheet."""
    gc = gspread.service_account(filename="credentials.json")
    sh = gc.open_by_key(os.getenv("GOOGLE_SHEET_ID"))
    ws = sh.worksheet(os.getenv("GOOGLE_SHEET_TAB"))
    cats = ws.col_values(3)[1:]  # colonna 3 = Categoria (salta header)
    unique = sorted(set(c for c in cats if c.strip()))
    return unique
