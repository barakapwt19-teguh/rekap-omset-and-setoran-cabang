import os
import json
from datetime import datetime, timedelta
from typing import Optional
import gspread
from google.oauth2.service_account import Credentials
from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from pathlib import Path
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI, Request, Header, HTTPException

BASE_DIR = Path(__file__).resolve().parent.parent
app = FastAPI(title="Baraka Express Executive Controller")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

SPREADSHEET_ID = "1RopoqGAtSgZl5UGURcBZyhorEfV1ZzhoZ2SGc6-2Sqo"

DAFTAR_CABANG = [
    "PURWOKERTO", "CILACAP", "PURBALINGGA",
    "BANJARNEGARA", "KEBUMEN", "BANYUMAS SELATAN"
]

BRANCH_MAP = {
    "PURWOKERTO":       {"tunai": 1,  "tujuan": 2,  "va": 3,  "total": 4},
    "KEBUMEN":          {"tunai": 5,  "tujuan": 6,  "va": 7,  "total": 8},
    "CILACAP":          {"tunai": 9,  "tujuan": 10, "va": 11, "total": 12},
    "PURBALINGGA":      {"tunai": 13, "tujuan": 14, "va": 15, "total": 16},
    "BANJARNEGARA":     {"tunai": 17, "tujuan": 18, "va": 19, "total": 20},
    "BANYUMAS SELATAN": {"tunai": 21, "tujuan": 22, "va": 23, "total": 24},
}

GUDANG_BRANCH_MAP = {
    "PURWOKERTO":       {"msk": 1,  "bbm": 2,  "lb": 3,  "tot_setor": 4,  "lokalan": 6,  "tag_msk": 7,  "tag_dist": 8,  "s_cash": 9,  "s_tf": 10},
    "KEBUMEN":          {"msk": 11, "bbm": 12, "lb": 13, "tot_setor": 14, "lokalan": 16, "tag_msk": 17, "tag_dist": 18, "s_cash": 19, "s_tf": 20},
    "CILACAP":          {"msk": 21, "bbm": 22, "lb": 23, "tot_setor": 24, "lokalan": 26, "tag_msk": 27, "tag_dist": 28, "s_cash": 29, "s_tf": 30},
    "PURBALINGGA":      {"msk": 31, "bbm": 32, "lb": 33, "tot_setor": 34, "lokalan": 36, "tag_msk": 37, "tag_dist": 38, "s_cash": 39, "s_tf": 40},
    "BANJARNEGARA":     {"msk": 41, "bbm": 42, "lb": 43, "tot_setor": 44, "lokalan": 46, "tag_msk": 47, "tag_dist": 48, "s_cash": 49, "s_tf": 50},
    "BANYUMAS SELATAN": {"msk": 51, "bbm": 52, "lb": 53, "tot_setor": 54, "lokalan": 56, "tag_msk": 57, "tag_dist": 58, "s_cash": 59, "s_tf": 60},
}

PENGELUARAN_GUDANG_MAP = {
    "PURWOKERTO":       {"tgl": 0,  "rincian": 1,  "nom": 2,  "ket": 3},
    "KEBUMEN":          {"tgl": 5,  "rincian": 6,  "nom": 7,  "ket": 8},
    "CILACAP":          {"tgl": 10, "rincian": 11, "nom": 12, "ket": 13},
    "PURBALINGGA":      {"tgl": 15, "rincian": 16, "nom": 17, "ket": 18},
    "BANJARNEGARA":     {"tgl": 20, "rincian": 21, "nom": 22, "ket": 23},
    "BANYUMAS SELATAN": {"tgl": 25, "rincian": 26, "nom": 27, "ket": 28},
}

FEE_OMSET_MAP = {
    "PURWOKERTO":       {"t_tunai": 1,  "t_tujuan": 2,  "t_va": 3,  "t_tot": 4,  "k_tunai": 5,  "k_tujuan": 6,  "k_va": 7,  "k_tot": 8,  "fee_terima": 9,  "fee_kirim": 10, "kewajiban": 11, "estimasi": 12, "setor_pusat": 13},
    "KEBUMEN":          {"t_tunai": 15, "t_tujuan": 16, "t_va": 17, "t_tot": 18, "k_tunai": 19, "k_tujuan": 20, "k_va": 21, "k_tot": 22, "fee_terima": 23, "fee_kirim": 24, "kewajiban": 25, "estimasi": 26, "setor_pusat": 27},
    "CILACAP":          {"t_tunai": 29, "t_tujuan": 30, "t_va": 31, "t_tot": 32, "k_tunai": 33, "k_tujuan": 34, "k_va": 35, "k_tot": 36, "fee_terima": 37, "fee_kirim": 38, "kewajiban": 39, "estimasi": 40, "setor_pusat": 41},
    "PURBALINGGA":      {"t_tunai": 43, "t_tujuan": 44, "t_va": 45, "t_tot": 46, "k_tunai": 47, "k_tujuan": 48, "k_va": 49, "k_tot": 50, "fee_terima": 51, "fee_kirim": 52, "kewajiban": 53, "estimasi": 54, "setor_pusat": 55},
    "BANJARNEGARA":     {"t_tunai": 57, "t_tujuan": 58, "t_va": 59, "t_tot": 60, "k_tunai": 61, "k_tujuan": 62, "k_va": 63, "k_tot": 64, "fee_terima": 65, "fee_kirim": 66, "kewajiban": 67, "estimasi": 68, "setor_pusat": 69},
    "BANYUMAS SELATAN": {"t_tunai": 71, "t_tujuan": 72, "t_va": 73, "t_tot": 74, "k_tunai": 75, "k_tujuan": 76, "k_va": 77, "k_tot": 78, "fee_terima": 79, "fee_kirim": 80, "kewajiban": 81, "estimasi": 82, "setor_pusat": 83},
}

# --- KONEKSI GOOGLE SHEETS ---
def get_spreadsheet():
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    creds_json = os.environ.get("GOOGLE_CREDENTIALS")
    if not creds_json:
        raise ValueError("Environment variable GOOGLE_CREDENTIALS belum diatur di Vercel!")
    
    creds_dict = json.loads(creds_json)
    creds = Credentials.from_service_account_info(creds_dict, scopes=scopes)
    client = gspread.authorize(creds)
    return client.open_by_key(SPREADSHEET_ID)

def fetch_all_sheets_batch(ss) -> dict:
    """Membaca seluruh sheet dalam 1x API call (values_batch_get)."""
    sheet_names = [
        "SETORAN CABANG",
        "SETORAN_CABANG",
        "SETOR_TUNAI_BANK",
        "PENGELUARAN",
        "OMSET_TERIMA",
        "OMSET_KIRIM",
        "PENGELUARAN_GUDANG",
        "KAS_Gudang",
        "CONTROL_GUDANG",
        "FEE_OMSET",
        "SETORAN_PEMILIK",
    ]
    existing_titles = {ws.title for ws in ss.worksheets()}
    valid_names = [name for name in sheet_names if name in existing_titles]
    if not valid_names:
        return {}

    ranges = [f"'{name}'!A:DZ" for name in valid_names]
    res = ss.values_batch_get(ranges)
    value_ranges = res.get("valueRanges", [])

    data_map = {}
    for name, vr in zip(valid_names, value_ranges):
        data_map[name] = vr.get("values", [])
    return data_map

# --- HELPER PARSE ANGKA & TANGGAL ---
def parse_num(val) -> float:
    if val is None or val == "":
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    clean = str(val).replace("Rp", "").replace(".", "").replace(",", "").strip()
    try:
        return float(clean)
    except ValueError:
        return 0.0

def parse_date_slash(raw_tgl) -> Optional[datetime]:
    if not raw_tgl:
        return None
    s = str(raw_tgl).strip().split(" ")[0]
    for fmt in ("%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y", "%d-%m-%y"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None

def parse_date_matrix(raw_tgl) -> Optional[datetime]:
    if not raw_tgl:
        return None
    s = str(raw_tgl).strip().split(" ")[0]
    dt = parse_date_slash(s)
    if dt:
        return dt

    months = {
        "jan": 1, "feb": 2, "mar": 3, "apr": 4, "mei": 5, "may": 5,
        "jun": 6, "jul": 7, "agu": 8, "aug": 8, "sep": 9,
        "okt": 10, "oct": 10, "nov": 11, "nop": 11, "des": 12, "dec": 12
    }

    for sep in ("-", "/", " "):
        parts = [p.strip() for p in s.split(sep) if p.strip()]
        if len(parts) == 3:
            m_str = parts[1].lower()[:3]
            m = months.get(m_str)
            if m:
                try:
                    day = int(parts[0])
                    yr_raw = int(parts[2])
                    year = 2000 + yr_raw if yr_raw < 100 else yr_raw
                    return datetime(year, m, day)
                except ValueError:
                    pass
        elif len(parts) == 2:
            try:
                day = int(parts[0])
                m = int(parts[1]) if parts[1].isdigit() else months.get(parts[1].lower()[:3])
                if m and 1 <= m <= 12 and 1 <= day <= 31:
                    return datetime(datetime.now().year, m, day)
            except ValueError:
                pass
    return None

def parse_periode_bulan_tahun(raw_val) -> Optional[tuple]:
    if not raw_val:
        return None
    s = str(raw_val).strip()
    for sep in ("/", "-"):
        parts = s.split(sep)
        if len(parts) == 2:
            try:
                p1, p2 = int(parts[0]), int(parts[1])
                if 1 <= p1 <= 12 and p2 >= 2000:
                    return (p1, p2)
                if p1 >= 2000 and 1 <= p2 <= 12:
                    return (p2, p1)
            except ValueError:
                pass
    dt = parse_date_matrix(s)
    if dt:
        return (dt.month, dt.year)
    return None

# --- AUTO SYNC BIAYA ADMIN BANK DARI SHEET FEE_OMSET ---
def sync_admin_bank_from_fee(ss, rows_fee=None, rows_keluar=None):
    try:
        if rows_fee is None:
            rows_fee = ss.worksheet("FEE_OMSET").get_all_values()
        if rows_keluar is None:
            rows_keluar = ss.worksheet("PENGELUARAN").get_all_values()
    except gspread.WorksheetNotFound:
        return

    cabang_per_tgl = {}
    if len(rows_fee) >= 3:
        for r in rows_fee[2:]:
            if not r or not r[0]:
                continue
            d = parse_date_matrix(r[0])
            if not d:
                continue
            tgl_str = d.strftime("%d/%m/%Y")
            for cab, m in FEE_OMSET_MAP.items():
                if len(r) > m["setor_pusat"]:
                    realisasi = parse_num(r[m["setor_pusat"]])
                    if realisasi > 0:
                        cabang_per_tgl.setdefault(tgl_str, set()).add(cab)

    baris_admin = {}
    if len(rows_keluar) > 1:
        for idx, r in enumerate(rows_keluar[1:], start=2):
            if len(r) >= 5:
                tgl_str = str(r[1]).strip()
                kat = str(r[4])
                if "Biaya Admin Bank" in kat:
                    baris_admin[tgl_str] = {"row": idx, "nominal": parse_num(r[3])}

    sheet_keluar = None
    for tgl, set_cb in cabang_per_tgl.items():
        jml_cb = len(set_cb)
        total_admin = jml_cb * 2500
        ket_baru = f"Biaya Admin Transfer Setoran Pusat ({jml_cb} Cabang x Rp 2.500)"
        if tgl in baris_admin:
            if baris_admin[tgl]["nominal"] != total_admin:
                if sheet_keluar is None:
                    sheet_keluar = ss.worksheet("PENGELUARAN")
                sheet_keluar.update_cell(baris_admin[tgl]["row"], 4, total_admin)
                sheet_keluar.update_cell(baris_admin[tgl]["row"], 6, ket_baru)
        else:
            if sheet_keluar is None:
                sheet_keluar = ss.worksheet("PENGELUARAN")
            no = len(rows_keluar) if len(rows_keluar) > 1 else 1
            now_str = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
            sheet_keluar.append_row([no, tgl, "REKENING BANK", total_admin, "Biaya Admin Bank", ket_baru, now_str])

# --- PYDANTIC SCHEMAS UNTUK INPUT ---
class SetorBankInput(BaseModel):
    tanggal: str
    nominal: float
    bank: str
    keterangan: Optional[str] = ""

class SetorPusatInput(BaseModel):
    tanggal: str
    cabang: str
    estimasi: float
    setoran: float
    keterangan: Optional[str] = ""

class PengeluaranInput(BaseModel):
    tanggal: str
    sumberDana: str
    nominal: float
    kategori: str
    keterangan: str

PIN_PENAMPUNG = os.environ.get("PIN_PENAMPUNG", "32123")
PIN_PEMILIK = os.environ.get("PIN_PEMILIK", "112345")

class LoginInput(BaseModel):
    passcode: str

def verify_penampung_access(x_passcode: Optional[str] = Header(None)):
    if not x_passcode or x_passcode != PIN_PENAMPUNG:
        raise HTTPException(status_code=403, detail="Akses ditolak: Mode Pemilik hanya dapat melihat data (Read-Only).")

@app.post("/api/login")
async def login_passcode(data: LoginInput):
    code = data.passcode.strip()
    if code == PIN_PENAMPUNG:
        return {"success": True, "role": "PENAMPUNG", "token": code, "message": "Login berhasil sebagai Penampung (Akses Penuh)"}
    elif code == PIN_PEMILIK:
        return {"success": True, "role": "PEMILIK", "token": code, "message": "Login berhasil sebagai Pemilik (Mode Pantau)"}
    return JSONResponse({"success": False, "message": "Passcode salah! Silakan coba lagi."}, status_code=401)

# --- ROUTES ---
@app.get("/", response_class=HTMLResponse)
@app.get("/api/main", response_class=HTMLResponse)
async def serve_dashboard():
    return FileResponse(str(BASE_DIR / "templates" / "index.html"))

@app.get("/api/dashboard")
async def get_dashboard(bulan: int, tahun: int):
    try:
        ss = get_spreadsheet()
        sheets_data = fetch_all_sheets_batch(ss)

        rows_fee = sheets_data.get("FEE_OMSET", [])
        raw_keluar = sheets_data.get("PENGELUARAN", [])
        sync_admin_bank_from_fee(ss, rows_fee, raw_keluar)

        start_date = datetime(tahun, bulan, 1)

        # Variabel Kas Penampung
        saldo_awal_cash = 0.0
        saldo_awal_bank = 0.0
        cash_masuk = 0.0
        tf_masuk = 0.0
        setor_bank = 0.0
        keluar_cash = 0.0
        keluar_bank = 0.0
        setor_pusat_tf = 0.0
        total_setoran_cabang = 0.0

        riwayat_setoran = []
        riwayat_bank = []
        riwayat_keluar = []
        riwayat_pusat = []

        # --- 0A. BACA SETORAN CABANG (TAMBAHAN SALDO PEMILIK / SALDO AWAL / NON-GUDANG) ---
        rows_setoran_manual = (
            sheets_data.get("SETORAN CABANG")
            or sheets_data.get("SETORAN_CABANG")
            or []
        )[1:]
        for r in rows_setoran_manual:
            if not r:
                continue
            d_col0 = parse_date_matrix(r[0]) if len(r) > 0 else None
            d_col1 = parse_date_matrix(r[1]) if len(r) > 1 else None

            if d_col1 and len(r) >= 4:
                d = d_col1
                cb = str(r[2]).replace(" .", "").strip().upper() or "TAMBAHAN DARI PEMILIK"
                nom = parse_num(r[3])
                jenis = str(r[4]).strip().upper() if len(r) > 4 else "TRANSFER"
                ket = str(r[5]).strip() if len(r) > 5 else ""
            elif d_col0 and len(r) >= 3:
                d = d_col0
                cb = str(r[1]).replace(" .", "").strip().upper() or "TAMBAHAN DARI PEMILIK"
                nom = parse_num(r[2])
                jenis = str(r[3]).strip().upper() if len(r) > 3 else "TRANSFER"
                ket = str(r[4]).strip() if len(r) > 4 else ""
            else:
                continue

            if d and nom != 0:
                is_cash = "CASH" in jenis or "TUNAI" in jenis
                jenis_clean = "CASH" if is_cash else "TRANSFER"
                tgl_fmt = d.strftime("%d/%m/%Y")

                if d < start_date:
                    if is_cash:
                        saldo_awal_cash += nom
                    else:
                        saldo_awal_bank += nom
                elif d.month == bulan and d.year == tahun:
                    if is_cash:
                        cash_masuk += nom
                    else:
                        tf_masuk += nom
                    total_setoran_cabang += nom
                    riwayat_setoran.insert(0, {
                        "tanggal": tgl_fmt,
                        "cabang": cb,
                        "nominal": nom,
                        "jenis": jenis_clean,
                        "keterangan": ket,
                        "is_manual": True
                    })

        # --- 1. MODUL KAS GUDANG (SEKALIGUS SUMBER SETORAN CABANG OTOMATIS KE PENAMPUNG) ---
        rekap_gudang_cab = {
            cab: {
                "msk": 0.0, "bbm": 0.0, "lb": 0.0, "tot_setor": 0.0,
                "lokalan": 0.0, "tag_msk": 0.0, "tag_dist": 0.0,
                "s_cash": 0.0, "s_tf": 0.0, "keluar_lain": 0.0,
                "sisa_kas": 0.0
            } for cab in DAFTAR_CABANG
        }
        riwayat_gudang_harian = []
        riwayat_keluar_gudang = []

        rows_kg = sheets_data.get("PENGELUARAN_GUDANG", [])
        if len(rows_kg) >= 2:
            mode_single_table = False
            for idx_r, r in enumerate(rows_kg):
                if not r:
                    continue
                h_cek = [str(c).strip().upper() for c in r[:5]]
                # Deteksi jika baris ini adalah header tabel gabungan baru (misalnya di baris 1 atau baris 193)
                if len(h_cek) >= 4 and h_cek[0] == "CABANG" and h_cek[1] == "TANGGAL":
                    mode_single_table = True
                    continue

                if mode_single_table:
                    # Format Baru (1 Tabel Gabungan: Kolom A=CABANG, B=TANGGAL, C=RINCIAN, D=NOMINAL, E=KETERANGAN)
                    if len(r) < 4:
                        continue
                    cab_raw = str(r[0]).replace(" .", "").strip().upper()
                    if cab_raw == "BANYUMAS":
                        cab_raw = "BANYUMAS SELATAN"
                    if not cab_raw or cab_raw not in DAFTAR_CABANG:
                        continue

                    tgl_str_raw = str(r[1]).strip()
                    d = parse_date_matrix(tgl_str_raw)
                    if not d:
                        try:
                            d = datetime.strptime(tgl_str_raw[:10], "%Y-%m-%d")
                        except Exception:
                            d = None

                    nom = parse_num(r[3])
                    if d and d.month == bulan and d.year == tahun and nom != 0:
                        rekap_gudang_cab[cab_raw]["keluar_lain"] += nom
                        riwayat_keluar_gudang.insert(0, {
                            "tanggal": d.strftime("%d/%m/%Y"),
                            "cabang": cab_raw,
                            "nominal": nom,
                            "kategori": str(r[2]).strip() if len(r) > 2 and str(r[2]).strip() else "Operasional",
                            "keterangan": str(r[4]).strip() if len(r) > 4 and str(r[4]).strip() else "-"
                        })
                elif idx_r >= 2:
                    # Format Lama (Baris 3 s/d sebelum tabel baru): Multi-blok per cabang
                    for cab, m in PENGELUARAN_GUDANG_MAP.items():
                        if len(r) > m["nom"]:
                            d = parse_date_matrix(r[m["tgl"]])
                            nom = parse_num(r[m["nom"]])
                            if d and d.month == bulan and d.year == tahun and nom > 0:
                                rekap_gudang_cab[cab]["keluar_lain"] += nom
                                riwayat_keluar_gudang.insert(0, {
                                    "tanggal": d.strftime("%d/%m/%Y"),
                                    "cabang": cab,
                                    "nominal": nom,
                                    "kategori": r[m["rincian"]] if len(r) > m["rincian"] and r[m["rincian"]] else "Operasional",
                                    "keterangan": r[m["ket"]] if len(r) > m["ket"] and r[m["ket"]] else "-"
                                })

        rows_gdg = sheets_data.get("KAS_Gudang", [])
        if len(rows_gdg) >= 3:
            # Auto-deteksi posisi kolom cabang berdasarkan header baris 1 & 2 di KAS_Gudang
            dynamic_gudang_map = {cab: dict(m) for cab, m in GUDANG_BRANCH_MAP.items()}
            header_r1 = [str(c).replace(" .", "").strip().upper() for c in rows_gdg[0]]
            header_r2 = [str(c).strip().upper() for c in rows_gdg[1]]

            # Cari kolom awal masing-masing cabang dari baris 1
            cab_start_cols = {}
            for idx_c, title_c in enumerate(header_r1):
                for cab in DAFTAR_CABANG:
                    if cab in title_c and cab not in cab_start_cols:
                        cab_start_cols[cab] = idx_c

            sorted_cabs = sorted(cab_start_cols.items(), key=lambda x: x[1])
            for i_cab, (cab, start_c) in enumerate(sorted_cabs):
                end_c = sorted_cabs[i_cab + 1][1] if i_cab + 1 < len(sorted_cabs) else len(header_r2)
                m = dynamic_gudang_map[cab]
                for c_idx in range(start_c, end_c):
                    sub_h = header_r2[c_idx] if c_idx < len(header_r2) else ""
                    if "MASUK" in sub_h and "TAGIHAN" not in sub_h:
                        m["msk"] = c_idx
                    elif "BBM" in sub_h:
                        m["bbm"] = c_idx
                    elif "LEBIH" in sub_h or "LB" in sub_h:
                        m["lb"] = c_idx
                    elif "TOTAL" in sub_h and "SETOR" in sub_h:
                        m["tot_setor"] = c_idx
                    elif "LOKAL" in sub_h:
                        m["lokalan"] = c_idx
                    elif "TAGIHAN" in sub_h and "MASUK" in sub_h:
                        m["tag_msk"] = c_idx
                    elif "DISTRIBUSI" in sub_h or ("TAGIHAN" in sub_h and "DIST" in sub_h):
                        m["tag_dist"] = c_idx
                    elif "CASH" in sub_h:
                        m["s_cash"] = c_idx
                    elif "TRANSFER" in sub_h or "TF" in sub_h:
                        m["s_tf"] = c_idx

            for r in rows_gdg[2:]:
                if not r or not r[0]:
                    continue
                if "TOTAL" in str(r[0]).upper() or "TAGIHAN" in str(r[0]).upper():
                    continue
                d = parse_date_matrix(r[0])
                if not d:
                    continue
                tgl_fmt = d.strftime("%d/%m/%Y")

                for cab, m in dynamic_gudang_map.items():
                    max_col_needed = max(m.values())
                    if len(r) > m["msk"]:
                        v_msk  = parse_num(r[m["msk"]]) if len(r) > m["msk"] else 0.0
                        v_bbm  = parse_num(r[m["bbm"]]) if len(r) > m["bbm"] else 0.0
                        v_lb   = parse_num(r[m["lb"]]) if len(r) > m["lb"] else 0.0
                        v_tot  = parse_num(r[m["tot_setor"]]) if len(r) > m["tot_setor"] else 0.0
                        if v_tot == 0 and (v_msk > 0 or v_bbm > 0 or v_lb > 0):
                            v_tot = v_msk - v_bbm + v_lb
                        v_lok  = parse_num(r[m["lokalan"]]) if len(r) > m["lokalan"] else 0.0
                        v_tmsk = parse_num(r[m["tag_msk"]]) if len(r) > m["tag_msk"] else 0.0
                        v_tdst = parse_num(r[m["tag_dist"]]) if len(r) > m["tag_dist"] else 0.0
                        v_cash = parse_num(r[m["s_cash"]]) if len(r) > m["s_cash"] else 0.0
                        v_tf   = parse_num(r[m["s_tf"]]) if len(r) > m["s_tf"] else 0.0

                        if v_cash > 0:
                            if d < start_date:
                                saldo_awal_cash += v_cash
                            elif d.month == bulan and d.year == tahun:
                                cash_masuk += v_cash
                                total_setoran_cabang += v_cash
                                riwayat_setoran.insert(0, {
                                    "tanggal": tgl_fmt,
                                    "cabang": cab,
                                    "nominal": v_cash,
                                    "jenis": "CASH",
                                    "keterangan": "",
                                    "is_manual": False
                                })

                        tf_ke_penampung = 0.0 if cab == "PURWOKERTO" else v_tf
                        if tf_ke_penampung > 0:
                            if d < start_date:
                                saldo_awal_bank += tf_ke_penampung
                            elif d.month == bulan and d.year == tahun:
                                tf_masuk += tf_ke_penampung
                                total_setoran_cabang += tf_ke_penampung
                                riwayat_setoran.insert(0, {
                                    "tanggal": tgl_fmt,
                                    "cabang": cab,
                                    "nominal": tf_ke_penampung,
                                    "jenis": "TRANSFER",
                                    "keterangan": "",
                                    "is_manual": False
                                })

                        if d.month == bulan and d.year == tahun:
                            if any([v_msk, v_bbm, v_lb, v_tot, v_lok, v_tmsk, v_tdst, v_cash, v_tf]):
                                rec = rekap_gudang_cab[cab]
                                rec["msk"] += v_msk
                                rec["bbm"] += v_bbm
                                rec["lb"] += v_lb
                                rec["tot_setor"] += v_tot
                                rec["lokalan"] += v_lok
                                rec["tag_msk"] += v_tmsk
                                rec["tag_dist"] += v_tdst
                                rec["s_cash"] += v_cash
                                rec["s_tf"] += v_tf

                                riwayat_gudang_harian.append({
                                    "tanggal": tgl_fmt,
                                    "cabang": cab,
                                    "msk": v_msk, "bbm": v_bbm, "lb": v_lb, "tot_setor": v_tot,
                                    "lokalan": v_lok, "tag_msk": v_tmsk, "tag_dist": v_tdst,
                                    "s_cash": v_cash, "s_tf": v_tf
                                })

        ctrl_gudang = {
            cab: {
                "saldo_awal": 0.0, "aktual_cash": 0.0,
                "kasbon_lama": 0.0, "kasbon_baru": 0.0, "cicilan_masuk": 0.0,
                "tf_cust_cabang": 0.0, "setor_pemilik": 0.0, "tagihan_dist_retur": 0.0,
                "penyesuaian_pusat": 0.0
            }
            for cab in DAFTAR_CABANG
        }
        rows_ctrl = sheets_data.get("CONTROL_GUDANG", [])[1:]
        for r in rows_ctrl:
            if len(r) < 3:
                continue
            per = parse_periode_bulan_tahun(r[0])
            if per and per == (bulan, tahun):
                cb = str(r[1]).replace(" .", "").strip().upper()
                if cb in ctrl_gudang:
                    ctrl_gudang[cb]["saldo_awal"] = parse_num(r[2]) if len(r) > 2 else 0.0
                    ctrl_gudang[cb]["aktual_cash"] = parse_num(r[3]) if len(r) > 3 else 0.0
                    ctrl_gudang[cb]["kasbon_lama"] = parse_num(r[4]) if len(r) > 4 else 0.0
                    ctrl_gudang[cb]["kasbon_baru"] = parse_num(r[5]) if len(r) > 5 else 0.0
                    ctrl_gudang[cb]["cicilan_masuk"] = parse_num(r[6]) if len(r) > 6 else 0.0
                    ctrl_gudang[cb]["tf_cust_cabang"] = parse_num(r[7]) if len(r) > 7 else 0.0
                    ctrl_gudang[cb]["setor_pemilik"] = parse_num(r[8]) if len(r) > 8 else 0.0
                    ctrl_gudang[cb]["tagihan_dist_retur"] = parse_num(r[9]) if len(r) > 9 else 0.0
                    ctrl_gudang[cb]["penyesuaian_pusat"] = parse_num(r[10]) if len(r) > 10 else 0.0

                    # Gunakan nilai Tagihan Dist+Retur dari CONTROL_GUDANG untuk kartu ringkasan
                    rekap_gudang_cab[cb]["tag_dist"] = ctrl_gudang[cb]["tagihan_dist_retur"]

        # --- 1B. BACA SETORAN LANGSUNG KE PEMILIK (CASH & TRANSFER) ---
        pemilik_per_cab = {
            cab: {"cash": 0.0, "transfer": 0.0, "total": 0.0}
            for cab in DAFTAR_CABANG
        }
        riwayat_pemilik = []
        rows_pemilik = sheets_data.get("SETORAN_PEMILIK", [])[1:]
        for r in rows_pemilik:
            if len(r) < 5:
                continue
            d = parse_date_matrix(r[1])
            cb = str(r[2]).replace(" .", "").strip().upper()
            metode = str(r[3]).strip().upper()
            nom = parse_num(r[4])
            ket = str(r[5]).strip() if len(r) > 5 and r[5] else "-"

            if not d or nom == 0:
                continue

            is_cash = "CASH" in metode or "TUNAI" in metode
            metode_clean = "CASH" if is_cash else "TRANSFER"
            tgl_fmt = d.strftime("%d/%m/%Y")

            if d < start_date:
                # Potong saldo awal bulan berikutnya
                if is_cash:
                    saldo_awal_cash -= nom
                elif cb != "PURWOKERTO":
                    saldo_awal_bank -= nom
            elif d.month == bulan and d.year == tahun:
                if cb in pemilik_per_cab:
                    if is_cash:
                        pemilik_per_cab[cb]["cash"] += nom
                    else:
                        pemilik_per_cab[cb]["transfer"] += nom
                    pemilik_per_cab[cb]["total"] += nom

                # Potong Kas Penampung bulan berjalan
                if is_cash:
                    cash_masuk -= nom
                    total_setoran_cabang -= nom
                    riwayat_setoran.insert(0, {
                        "tanggal": tgl_fmt,
                        "cabang": cb,
                        "nominal": -nom,
                        "jenis": "CASH",
                        "keterangan": f"Diambil Pemilik ({ket})",
                        "is_manual": False
                    })
                elif cb != "PURWOKERTO":
                    tf_masuk -= nom
                    total_setoran_cabang -= nom
                    riwayat_setoran.insert(0, {
                        "tanggal": tgl_fmt,
                        "cabang": cb,
                        "nominal": -nom,
                        "jenis": "TRANSFER",
                        "keterangan": f"Diambil Pemilik ({ket})",
                        "is_manual": False
                    })

                riwayat_pemilik.insert(0, {
                    "tanggal": tgl_fmt,
                    "cabang": cb,
                    "metode": metode_clean,
                    "nominal": nom,
                    "keterangan": ket
                })

        for cab, rec in rekap_gudang_cab.items():
            c_data = ctrl_gudang[cab]
            rec["saldo_awal"] = c_data["saldo_awal"]
            rec["aktual_cash"] = c_data["aktual_cash"]
            rec["kasbon_lama"] = c_data["kasbon_lama"]
            rec["kasbon_baru"] = c_data["kasbon_baru"]
            rec["cicilan_masuk"] = c_data["cicilan_masuk"]
            rec["tf_cust_cabang"] = c_data["tf_cust_cabang"]

            # ---> UBAH BARIS INI <---
            pemilik_bulan_ini = pemilik_per_cab[cab]["total"]
            rec["setor_pemilik"] = pemilik_bulan_ini if pemilik_bulan_ini != 0 else c_data["setor_pemilik"]

            rec["sisa_kasbon"] = c_data["kasbon_lama"] + c_data["kasbon_baru"] - c_data["cicilan_masuk"]

            tot_pemasukan = rec["msk"] + rec["lb"] + rec["lokalan"] + rec["tag_msk"] + rec["cicilan_masuk"]
            rec["total_pemasukan"] = tot_pemasukan

            if cab == "PURWOKERTO":
                tot_pengeluaran = rec["bbm"] + rec["keluar_lain"] + rec["s_cash"] + rec["kasbon_baru"]
            else:
                tot_pengeluaran = rec["bbm"] + rec["keluar_lain"] + rec["s_cash"] + rec["s_tf"] + rec["kasbon_baru"]

            rec["total_pengeluaran"] = tot_pengeluaran
            rec["sisa_kas"] = rec["saldo_awal"] + tot_pemasukan - tot_pengeluaran
            rec["selisih_aktual"] = rec["aktual_cash"] - rec["sisa_kas"] 

        # --- 2. SETOR_TUNAI_BANK & PENGELUARAN KAS PENAMPUNG ---
        rows_bank = sheets_data.get("SETOR_TUNAI_BANK", [])[1:]
        for r in rows_bank:
            if len(r) < 3:
                continue
            d = parse_date_slash(r[1])
            nom = parse_num(r[2])
            if d and nom > 0:
                if d < start_date:
                    saldo_awal_cash -= nom
                    saldo_awal_bank += nom
                elif d.month == bulan and d.year == tahun:
                    setor_bank += nom
                    riwayat_bank.insert(0, {
                        "tanggal": d.strftime("%d/%m/%Y"),
                        "nominal": nom,
                        "bank": r[3] if len(r) > 3 else "MANDIRI",
                        "keterangan": r[4] if len(r) > 4 else "-"
                    })

        for r in raw_keluar[1:]:
            if len(r) < 4:
                continue
            d = parse_date_slash(r[1])
            sumber = str(r[2]).upper()
            nom = parse_num(r[3])
            if d and nom > 0:
                is_cash = "CASH" in sumber
                if d < start_date:
                    if is_cash:
                        saldo_awal_cash -= nom
                    else:
                        saldo_awal_bank -= nom
                elif d.month == bulan and d.year == tahun:
                    if is_cash:
                        keluar_cash += nom
                    else:
                        keluar_bank += nom
                    riwayat_keluar.insert(0, {
                        "tanggal": d.strftime("%d/%m/%Y"),
                        "sumber": sumber,
                        "nominal": nom,
                        "keterangan": r[5] if len(r) > 5 else "-"
                    })

        # --- 3. MODUL OMSET MATRIKS (4 SUB-KOLOM, TERMASUK BARIS SISA BULAN SEBELUMNYA) ---
        def baca_matriks_omset(nama_sheet):
            rekap_cb = {
                cab: {
                    "tunai": 0.0, "tujuan": 0.0, "va": 0.0, "total": 0.0,
                    "sisa_lalu": 0.0, "bulan_ini": 0.0
                } for cab in DAFTAR_CABANG
            }
            total_all = 0.0
            riwayat = []
            rows = sheets_data.get(nama_sheet, [])
            if len(rows) >= 4:
                data_rows = rows[3:]
                parsed_dates = [
                    parse_date_matrix(r[0]) if (r and r[0]) else None
                    for r in data_rows
                ]

                for idx, r in enumerate(data_rows):
                    if not r or not r[0]:
                        continue
                    label_col0 = str(r[0]).strip()
                    upper_col0 = label_col0.upper()
                    if "TOTAL" in upper_col0:
                        continue

                    d = parsed_dates[idx]
                    is_sisa_row = False
                    target_bulan, target_tahun = None, None
                    tgl_fmt = ""

                    if d:
                        target_bulan, target_tahun = d.month, d.year
                        tgl_fmt = d.strftime("%d/%m/%Y")
                    elif "SISA" in upper_col0:
                        is_sisa_row = True
                        context_dt = None
                        for next_d in parsed_dates[idx + 1:]:
                            if next_d:
                                context_dt = next_d
                                break
                        if not context_dt:
                            for prev_d in reversed(parsed_dates[:idx]):
                                if prev_d:
                                    context_dt = prev_d
                                    break
                        if context_dt:
                            target_bulan, target_tahun = context_dt.month, context_dt.year
                        else:
                            target_bulan, target_tahun = bulan, tahun
                        tgl_fmt = f"00/00 ({upper_col0})"
                    else:
                        continue

                    if target_bulan == bulan and target_tahun == tahun:
                        for cab, m in BRANCH_MAP.items():
                            if len(r) > m["total"]:
                                t_val = parse_num(r[m["tunai"]])
                                tuj_val = parse_num(r[m["tujuan"]])
                                va_val = parse_num(r[m["va"]])
                                tot_val = parse_num(r[m["total"]])
                                if tot_val == 0:
                                    tot_val = t_val + tuj_val + va_val
                                if tot_val > 0:
                                    rekap_cb[cab]["tunai"] += t_val
                                    rekap_cb[cab]["tujuan"] += tuj_val
                                    rekap_cb[cab]["va"] += va_val
                                    rekap_cb[cab]["total"] += tot_val
                                    if is_sisa_row:
                                        rekap_cb[cab]["sisa_lalu"] += tot_val
                                    else:
                                        rekap_cb[cab]["bulan_ini"] += tot_val
                                    total_all += tot_val
                                    riwayat.append({
                                        "tanggal": tgl_fmt,
                                        "is_sisa": is_sisa_row,
                                        "label_sisa": upper_col0 if is_sisa_row else "",
                                        "cabang": cab,
                                        "tunai": t_val,
                                        "tujuan": tuj_val,
                                        "va": va_val,
                                        "jumlah": tot_val
                                    })
            return total_all, rekap_cb, riwayat

        tot_terima, rekap_terima, riw_terima = baca_matriks_omset("OMSET_TERIMA")
        tot_kirim, rekap_kirim, riw_kirim = baca_matriks_omset("OMSET_KIRIM")

        # --- 4. MODUL FEE TERIMA, FEE KIRIM, ESTIMASI & SETORAN PUSAT (DARI SHEET FEE_OMSET) ---
        rekap_fee_cab = {
            cab: {
                "omset_terkirim": 0.0,
                "omset_kirim_fee": 0.0,
                "fee_terima": 0.0,
                "fee_kirim": 0.0,
                "total_fee": 0.0,
                "kewajiban": 0.0,
                "estimasi": 0.0,
                "penyesuaian": 0.0,
                "setor_pusat": 0.0,
                "kekurangan_setor": 0.0,
                "selisih_setor_pusat": 0.0
            } for cab in DAFTAR_CABANG
        }
        riwayat_fee_harian = []
        estimasi_kewajiban = {cab: 0.0 for cab in DAFTAR_CABANG}
        rincian_estimasi_tanggal = []

        if len(rows_fee) >= 3:
            dynamic_fee_map = {cab: dict(m) for cab, m in FEE_OMSET_MAP.items()}
            header_rows = rows_fee[:2]
            for cab, m in dynamic_fee_map.items():
                start_col = m["t_tunai"]
                end_col = min(start_col + 15, max((len(hr) for hr in header_rows), default=0))
                for c_idx in range(start_col, end_col):
                    h_text = " ".join(
                        str(hr[c_idx]).strip().upper()
                        for hr in header_rows if len(hr) > c_idx
                    )
                    if "ESTIMASI" in h_text or "EST" in h_text:
                        m["estimasi"] = c_idx
                    elif "KEWAJIBAN" in h_text:
                        m["kewajiban"] = c_idx
                    elif "SETOR" in h_text and "PUSAT" in h_text:
                        m["setor_pusat"] = c_idx

            # Kumpulkan seluruh baris tanggal untuk pemetaan H+4 otomatis (lintas bulan)
            fee_by_date_cab = {}
            for r in rows_fee[2:]:
                if not r or not r[0] or "TOTAL" in str(r[0]).upper():
                    continue
                d = parse_date_matrix(r[0])
                if not d:
                    continue

                if d < start_date:
                    for cab, m in dynamic_fee_map.items():
                        if len(r) > m["setor_pusat"]:
                            v_pusat_prev = parse_num(r[m["setor_pusat"]])
                            if v_pusat_prev > 0:
                                saldo_awal_bank -= v_pusat_prev

                for cab, m in dynamic_fee_map.items():
                    if len(r) > m["fee_kirim"]:
                        v_ttot = parse_num(r[m["t_tot"]])
                        if v_ttot == 0:
                            v_ttot = parse_num(r[m["t_tunai"]]) + parse_num(r[m["t_tujuan"]]) + parse_num(r[m["t_va"]])

                        v_ktot = parse_num(r[m["k_tot"]])
                        if v_ktot == 0:
                            v_ktot = parse_num(r[m["k_tunai"]]) + parse_num(r[m["k_tujuan"]]) + parse_num(r[m["k_va"]])

                        v_terima = parse_num(r[m["fee_terima"]])
                        v_kirim  = parse_num(r[m["fee_kirim"]])
                        v_tot_fee = v_terima + v_kirim
                        v_kew    = parse_num(r[m["kewajiban"]]) if len(r) > m["kewajiban"] else 0.0
                        if v_kew == 0 and (v_ttot > 0 or v_ktot > 0):
                            v_kew = (v_ttot + v_ktot) - v_tot_fee
                        v_est    = parse_num(r[m["estimasi"]]) if len(r) > m["estimasi"] else 0.0
                        v_pusat  = parse_num(r[m["setor_pusat"]]) if len(r) > m["setor_pusat"] else 0.0

                        fee_by_date_cab[(d.date(), cab)] = {
                            "date": d,
                            "v_ttot": v_ttot,
                            "v_ktot": v_ktot,
                            "v_terima": v_terima,
                            "v_kirim": v_kirim,
                            "v_tot_fee": v_tot_fee,
                            "v_kew": v_kew,
                            "v_est": v_est,
                            "v_pusat": v_pusat
                        }

            # 1. Isi otomatis tagihan H+4 dari kewajiban omset 4 hari sebelumnya (termasuk lintas akhir bulan)
            all_dates_to_check = set(k[0] for k in fee_by_date_cab.keys())
            for (dt_asal, cab), item_asal in list(fee_by_date_cab.items()):
                if item_asal["v_kew"] != 0:
                    dt_tempo = dt_asal + timedelta(days=4)
                    all_dates_to_check.add(dt_tempo)
                    if (dt_tempo, cab) not in fee_by_date_cab:
                        fee_by_date_cab[(dt_tempo, cab)] = {
                            "date": datetime(dt_tempo.year, dt_tempo.month, dt_tempo.day),
                            "v_ttot": 0.0, "v_ktot": 0.0, "v_terima": 0.0,
                            "v_kirim": 0.0, "v_tot_fee": 0.0, "v_kew": 0.0,
                            "v_est": item_asal["v_kew"], "v_pusat": 0.0
                        }
                    elif fee_by_date_cab[(dt_tempo, cab)]["v_est"] == 0:
                        fee_by_date_cab[(dt_tempo, cab)]["v_est"] = item_asal["v_kew"]

            # 2. Proses rekap bulan & tahun yang dipilih
            for dt_cur in sorted(all_dates_to_check):
                if dt_cur.month == bulan and dt_cur.year == tahun:
                    tgl_fmt = dt_cur.strftime("%d/%m/%Y")
                    for cab in DAFTAR_CABANG:
                        item = fee_by_date_cab.get((dt_cur, cab))
                        if not item:
                            continue
                        v_ttot = item["v_ttot"]
                        v_ktot = item["v_ktot"]
                        v_terima = item["v_terima"]
                        v_kirim = item["v_kirim"]
                        v_tot_fee = item["v_tot_fee"]
                        v_kew = item["v_kew"]
                        v_est = item["v_est"]
                        v_pusat = item["v_pusat"]

                        if any([v_ttot, v_ktot, v_terima, v_kirim, v_kew, v_est, v_pusat]):
                            rec = rekap_fee_cab[cab]
                            rec["omset_terkirim"] += v_ttot
                            rec["omset_kirim_fee"] += v_ktot
                            rec["fee_terima"] += v_terima
                            rec["fee_kirim"] += v_kirim
                            rec["total_fee"] += v_tot_fee
                            rec["kewajiban"] += v_kew
                            rec["estimasi"] += v_est
                            rec["setor_pusat"] += v_pusat

                            if v_pusat > 0:
                                setor_pusat_tf += v_pusat
                                riwayat_pusat.insert(0, {
                                    "tanggal": tgl_fmt,
                                    "cabang": cab,
                                    "estimasi": v_est,
                                    "setoran": v_pusat
                                })

                            if v_est != 0 and v_pusat == 0:
                                estimasi_kewajiban[cab] += v_est
                                rincian_estimasi_tanggal.append({
                                    "tanggal": tgl_fmt,
                                    "cabang": cab,
                                    "nominal": v_est
                                })

                            riwayat_fee_harian.append({
                                "tanggal": tgl_fmt,
                                "cabang": cab,
                                "omset_terkirim": v_ttot,
                                "omset_kirim": v_ktot,
                                "fee_terima": v_terima,
                                "fee_kirim": v_kirim,
                                "total_fee": v_tot_fee,
                                "kewajiban": v_kew,
                                "estimasi": v_est,
                                "setor_pusat": v_pusat
                            })

            # 3. Khusus Kas Penampung: tambahkan kewajiban dari omset 4 hari terakhir bulan tersebut
            # yang jatuh tempo di awal bulan berikutnya & belum tersetor
            for (dt_asal, cab), item_asal in fee_by_date_cab.items():
                if dt_asal.month == bulan and dt_asal.year == tahun and item_asal["v_kew"] != 0:
                    dt_tempo = dt_asal + timedelta(days=4)
                    if (dt_tempo.month != bulan or dt_tempo.year != tahun):
                        item_tempo = fee_by_date_cab.get((dt_tempo, cab), {})
                        if (item_tempo.get("v_pusat", 0.0)) == 0:
                            tgl_tempo_fmt = dt_tempo.strftime("%d/%m/%Y") + " (Tempo Bln Dpn)"
                            estimasi_kewajiban[cab] += item_asal["v_kew"]
                            rincian_estimasi_tanggal.append({
                                "tanggal": tgl_tempo_fmt,
                                "cabang": cab,
                                "nominal": item_asal["v_kew"]
                            })

        tgl_estimasi_terakhir = ""
        for cab in DAFTAR_CABANG:
            f_rec = rekap_fee_cab[cab]
            penyesuaian_cab = ctrl_gudang[cab]["penyesuaian_pusat"]
            f_rec["penyesuaian"] = penyesuaian_cab
            target_setor = f_rec["estimasi"] + penyesuaian_cab
            f_rec["kekurangan_setor"] = target_setor - f_rec["setor_pusat"]
            f_rec["selisih_setor_pusat"] = f_rec["setor_pusat"] - target_setor

        def _sort_key_tgl_est(tgl_str):
            clean = str(tgl_str).split(" ")[0]
            dt = parse_date_matrix(clean)
            return dt if dt else datetime.min

        if rincian_estimasi_tanggal:
            tgl_estimasi_terakhir = sorted(
                [x["tanggal"] for x in rincian_estimasi_tanggal],
                key=_sort_key_tgl_est
            )[-1]
        elif riwayat_fee_harian:
            tgl_estimasi_terakhir = sorted(
                [x["tanggal"] for x in riwayat_fee_harian],
                key=_sort_key_tgl_est
            )[-1]

        saldo_cash_akhir = saldo_awal_cash + cash_masuk - setor_bank - keluar_cash
        saldo_bank_akhir = saldo_awal_bank + tf_masuk + setor_bank - keluar_bank - setor_pusat_tf

        return JSONResponse({
            "kas": {
                "saldoAwal": {
                    "cash": saldo_awal_cash,
                    "rekening": saldo_awal_bank,
                    "total": saldo_awal_cash + saldo_awal_bank
                },
                "saldoAkhir": {
                    "cashGudang": saldo_cash_akhir,
                    "rekeningBank": saldo_bank_akhir,
                    "totalSaldo": saldo_cash_akhir + saldo_bank_akhir
                },
                "rekapMutasi": {
                    "totalSetoranCabang": total_setoran_cabang,
                    "totalSetoranPusat": setor_pusat_tf,
                    "totalPengeluaran": keluar_cash + keluar_bank
                },
                "estimasiKewajiban": estimasi_kewajiban,
                "tanggalEstimasiTerakhir": tgl_estimasi_terakhir,
                "rincianEstimasiTanggal": rincian_estimasi_tanggal,
                "riwayatSetoran": riwayat_setoran,
                "riwayatSetorBank": riwayat_bank,
                "riwayatPusat": riwayat_pusat,
                "riwayatPengeluaran": riwayat_keluar
            },
            "omset": {
                "totalTerima": tot_terima,
                "totalKirim": tot_kirim,
                "totalGabungan": tot_terima + tot_kirim,
                "terimaPerCabang": rekap_terima,
                "kirimPerCabang": rekap_kirim,
                "riwayatTerima": riw_terima,
                "riwayatKirim": riw_kirim
            },
            "gudang": {
                "rekapPerCabang": rekap_gudang_cab,
                "riwayatHarian": riwayat_gudang_harian,
                "riwayatPengeluaran": riwayat_keluar_gudang
            },
            "fee": {
                "rekapPerCabang": rekap_fee_cab,
                "riwayatHarian": riwayat_fee_harian
            },
            "pemilik": {
                "perCabang": pemilik_per_cab,
                "riwayat": riwayat_pemilik
            },
        })
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

@app.post("/api/setor-bank")
async def post_setor_bank(data: SetorBankInput, x_passcode: Optional[str] = Header(None)):
    verify_penampung_access(x_passcode)
    try:
        ss = get_spreadsheet()
        ws = ss.worksheet("SETOR_TUNAI_BANK")
        tgl_fmt = datetime.strptime(data.tanggal, "%Y-%m-%d").strftime("%d/%m/%Y")
        no = len(ws.get_all_values())
        ws.append_row([no, tgl_fmt, data.nominal, data.bank, data.keterangan or "Setor Tunai ke Rekening", datetime.now().strftime("%d/%m/%Y %H:%M:%S")])
        return {"success": True, "message": "Setor tunai bank berhasil dicatat!"}
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.post("/api/setor-pusat")
async def post_setor_pusat(data: SetorPusatInput, x_passcode: Optional[str] = Header(None)):
    verify_penampung_access(x_passcode)
    try:
        ss = get_spreadsheet()
        ws = ss.worksheet("FEE_OMSET")
        cabang = data.cabang.strip().upper()
        if cabang not in FEE_OMSET_MAP:
            return {"success": False, "message": "Cabang tidak valid!"}

        target_dt = datetime.strptime(data.tanggal, "%Y-%m-%d")
        all_rows = ws.get_all_values()
        target_row_idx = None

        for idx, r in enumerate(all_rows[2:], start=3):
            if r and r[0]:
                d = parse_date_matrix(r[0])
                if d and d.year == target_dt.year and d.month == target_dt.month and d.day == target_dt.day:
                    target_row_idx = idx
                    break

        col_pusat = FEE_OMSET_MAP[cabang]["setor_pusat"] + 1  # 1-indexed gspread
        if target_row_idx:
            existing_val = parse_num(all_rows[target_row_idx - 1][col_pusat - 1]) if len(all_rows[target_row_idx - 1]) >= col_pusat else 0.0
            ws.update_cell(target_row_idx, col_pusat, existing_val + data.setoran)
        else:
            next_row = len(all_rows) + 1
            tgl_str = target_dt.strftime("%d-%b-%y")
            ws.update_cell(next_row, 1, tgl_str)
            ws.update_cell(next_row, col_pusat, data.setoran)

        return {"success": True, "message": f"Setoran pusat cabang {cabang} berhasil dicatat ke FEE_OMSET!"}
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.post("/api/pengeluaran")
async def post_pengeluaran(data: PengeluaranInput, x_passcode: Optional[str] = Header(None)):
    verify_penampung_access(x_passcode)
    try:
        ss = get_spreadsheet()
        ws = ss.worksheet("PENGELUARAN")
        tgl_fmt = datetime.strptime(data.tanggal, "%Y-%m-%d").strftime("%d/%m/%Y")
        no = len(ws.get_all_values())
        ws.append_row([no, tgl_fmt, data.sumberDana, data.nominal, data.kategori, data.keterangan, datetime.now().strftime("%d/%m/%Y %H:%M:%S")])
        return {"success": True, "message": "Pengeluaran berhasil dicatat!"}
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.post("/api/pengeluaran-gudang")
async def tambah_pengeluaran_gudang(request: Request, x_passcode: Optional[str] = Header(None)):
    verify_penampung_access(x_passcode)
    try:
        body = await request.json()
        ss = get_spreadsheet()
        ws = ss.worksheet("PENGELUARAN_GUDANG")
        cabang = str(body.get("cabang", "")).strip().upper()
        if cabang not in PENGELUARAN_GUDANG_MAP:
            return JSONResponse({"success": False, "message": "Cabang tidak valid"}, status_code=400)

        tgl_input = str(body.get("tanggal", "")).strip()
        tgl_str = datetime.strptime(tgl_input, "%Y-%m-%d").strftime("%d/%m/%Y")
        rincian = str(body.get("kategori", "Operasional Gudang")).strip()
        nominal = float(body.get("nominal", 0) or 0)
        ket = str(body.get("keterangan", "")).strip()

        # Cari apakah ada header tabel gabungan (CABANG | TANGGAL) di kolom A & B
        all_vals = ws.get_all_values()
        single_table_header_row = -1
        for idx_r, r in enumerate(all_vals):
            if len(r) >= 2 and str(r[0]).strip().upper() == "CABANG" and str(r[1]).strip().upper() == "TANGGAL":
                single_table_header_row = idx_r + 1  # 1-based row index

        if single_table_header_row != -1:
            # Cari baris kosong terakhir setelah header tabel gabungan baru
            last_filled = single_table_header_row
            for idx_r in range(single_table_header_row, len(all_vals)):
                r = all_vals[idx_r]
                if any(str(c).strip() for c in r[:5]):
                    last_filled = idx_r + 1
            next_row = last_filled + 1
            ws.update(
                f"A{next_row}:E{next_row}",
                [[cabang, tgl_str, rincian, nominal, ket]],
                value_input_option="USER_ENTERED"
            )
        else:
            # Fallback jika tidak ada header tabel gabungan
            col_idx = PENGELUARAN_GUDANG_MAP[cabang]["tgl"] + 1
            col_values = ws.col_values(col_idx)
            next_row = max(3, len(col_values) + 1)
            start_col_letter = gspread.utils.rowcol_to_a1(next_row, col_idx)
            end_col_letter = gspread.utils.rowcol_to_a1(next_row, col_idx + 3)
            ws.update(
                f"{start_col_letter}:{end_col_letter}",
                [[tgl_str, rincian, nominal, ket]],
                value_input_option="USER_ENTERED"
            )

        return JSONResponse({"success": True, "message": f"Pengeluaran gudang {cabang} berhasil dicatat!"})
    except Exception as e:
        return JSONResponse({"success": False, "message": f"Gagal menyimpan: {str(e)}"}, status_code=500)

class SetorPemilikInput(BaseModel):
    tanggal: str
    cabang: str
    metode: str  # CASH atau TRANSFER
    nominal: float
    keterangan: Optional[str] = ""

@app.post("/api/setor-pemilik")
async def post_setor_pemilik(data: SetorPemilikInput, x_passcode: Optional[str] = Header(None)):
    verify_penampung_access(x_passcode)
    try:
        ss = get_spreadsheet()
        try:
            ws = ss.worksheet("SETORAN_PEMILIK")
        except gspread.WorksheetNotFound:
            ws = ss.add_worksheet(title="SETORAN_PEMILIK", rows=1000, cols=7)
            ws.append_row(["NO", "TANGGAL", "CABANG", "METODE", "NOMINAL", "KETERANGAN", "TIMESTAMP"])

        tgl_fmt = datetime.strptime(data.tanggal, "%Y-%m-%d").strftime("%d/%m/%Y")
        no = len(ws.get_all_values())
        ws.append_row([
            no,
            tgl_fmt,
            data.cabang.strip().upper(),
            data.metode.strip().upper(),
            data.nominal,
            data.keterangan or "Setoran Langsung ke Pemilik",
            datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        ])
        return {"success": True, "message": f"Setoran ke pemilik ({data.cabang} - {data.metode}) berhasil dicatat!"}
    except Exception as e:
        return {"success": False, "message": str(e)}
