import os
import sys
import json
import math
import random
import time
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

FINNHUB_KEY = os.environ.get("FINNHUB_API_KEY")
BASE_URL = "https://finnhub.io/api/v1"

# Where the app's exported watchlist lives. The front-end writes this file
# (Watchlist tab → EXPORT), you commit it, and this script reads it on the next
# run. It is the ONLY link between the UI and the fetch job.
WATCHLIST_FILE = "data/watchlist.json"

# Pseudo-sector for tickers that exist ONLY because they are on a watchlist.
# Deliberately excluded from sector summaries and rankings — it is a personal
# bucket, not an industry, and averaging it would corrupt the cyclical-bottom
# signal that the Sectors tab depends on.
WATCHLIST_SECTOR = "Watchlist"

# ── UNIVERSE ──────────────────────────────────────────────────────────────────

SECTORS = {
    "AI Hardware": [
        "NVDA", "AMD", "INTC", "MU", "AMAT", "LRCX", "AVGO", "ASML", "TSM",
        "DELL", "SMCI", "VRT", "ETN", "ATKR", "MOD", "NVT", "FORM", "COHR", "ATSK",
        "CRWV", "NBIS"   # AI cloud / neocloud
    ],
    "AI Software": [
        "NET", "DDOG", "DT", "FSLY", "CRWD", "PANW", "ZS", "SNOW", "PLTR",
        "PATH", "OKTA", "MDB", "WDAY", "FTNT", "TEAM", "NOW", "CRM"
    ],
    "Robotics": [
        "ISRG", "CGNX", "AVAV", "SYM", "PATH", "TER", "NOVT", "IPGP", "ROK",
        "ZBRA", "KEYS", "SERV", "OLL", "HSYDF", "PEGA", "JBTM", "EMR", "HON"
    ],
    "Homebuilders": [
        "DHI", "LEN", "PHM", "NVR", "TOL", "KBH", "MDC", "MHO", "TMHC",
        "BLDR", "BLD", "TREX", "OC", "MAS", "CARR", "TT", "LII", "SHW", "LOW", "HD"
    ],
    "Fintech": [
        "SOFI", "PYPL", "CRCL", "SQ", "XYZ", "AFRM", "UPST", "NU", "SEZL",
        "V", "MA", "AXP", "COF", "DFS", "COIN"
    ],
    "Nuclear Energy": [
        "OKLO", "SMR", "CEG", "VST", "CCJ", "LEU", "GEV", "SO", "BE",
        "NRG", "DYN", "LMT", "BWXT"
    ],
    "Drones": [
        "AVAV", "KTOS", "JOBY", "ACHR", "TXT", "NOC", "LMT", "RCAT",
        "ONDS", "UMAC", "BA", "HII"
    ],
    "Mining & Materials": [
        "VALE", "RIO", "FCX", "NEM", "GOLD", "MP", "LTHM", "ALB", "NUE",
        "AA", "X", "CLF", "STLD", "RS"
    ],
    "Energy": [
        "OXY", "DVN", "COP", "HES", "EOG", "SLB", "HAL", "MPC", "VLO",
        "PSX", "XOM", "CVX", "PXD", "FANG", "APA"
    ],
    "S&P500 Core": [
        "AAPL", "MSFT", "AMZN", "GOOGL", "GOOG", "META", "TSLA", "BRK.B",
        "JPM", "LLY", "UNH", "XOM", "V", "MA", "COST", "HD", "PG", "JNJ",
        "ABBV", "MRK", "CVX", "CRM", "BAC", "NFLX", "AMD", "PEP", "KO",
        "TMO", "ORCL", "ACN", "MCD", "LIN", "ABT", "CSCO", "WMT", "DHR",
        "TXN", "PM", "NEE", "ADBE", "RTX", "HON", "QCOM", "GE", "IBM",
        "AMGN", "CAT", "SPGI", "INTU", "LOW", "GS", "MS", "BLK", "AXP",
        "AMAT", "ELV", "MDT", "SYK", "ISRG", "VRTX", "GILD", "REGN",
        "ZTS", "CB", "PLD", "AMT", "SCHW", "C", "WFC", "USB", "MMC",
        "TJX", "MDLZ", "CI", "SO", "DUK", "CL", "ITW", "PNC", "AON",
        "MO", "BSX", "EOG", "SLB", "BDX", "HCA", "MCO", "ICE", "CME",
        "NOC", "LMT", "GD", "DE", "EMR", "FDX", "UPS", "NSC", "CSX",
        "WM", "ECL", "APD", "SHW", "NUE", "FCX", "DOW", "NEM", "COP",
        "OXY", "DVN", "HES", "PGR", "ALL", "TRV", "HIG", "MET", "PRU",
        "AFL", "HUM", "CVS", "MCK", "A", "BAX", "IDXX", "IQV", "LH",
        "DGX", "ALGN", "DXCM", "F", "GM", "AAL", "DAL", "UAL", "LUV",
        "CCL", "RCL", "MAR", "HLT", "SBUX", "YUM", "CMG", "NKE", "TGT",
        "AMZN", "EBAY", "ETSY", "DG", "DLTR", "KR"
    ],
    "Nasdaq100 Core": [
        "AAPL", "MSFT", "NVDA", "AMZN", "META", "TSLA", "GOOGL", "GOOG",
        "AVGO", "COST", "NFLX", "TMUS", "AMD", "PEP", "CSCO", "ADBE",
        "TXN", "QCOM", "INTU", "AMAT", "MU", "LRCX", "KLAC", "SNPS",
        "CDNS", "MRVL", "WDAY", "CRWD", "PANW", "FTNT", "MNST", "ORLY",
        "CTAS", "PAYX", "FAST", "ROST", "ODFL", "VRSK", "ANSS", "DXCM",
        "IDXX", "ILMN", "REGN", "VRTX", "BIIB", "GILD", "AMGN", "ISRG",
        "ALGN", "MRNA", "ZM", "DOCU", "OKTA", "ZS", "DDOG", "SNOW",
        "MDB", "TEAM", "EBAY", "KHC", "MDLZ", "SBUX", "LULU", "ABNB",
        "BKNG", "EXPE", "INTC", "MCHP", "ADI", "NXPI", "ON", "MPWR",
        "ENPH", "FSLR", "PDD", "JD", "BIDU"
    ]
}

SECTOR_KEYWORDS = {
    "AI Hardware": ["nvidia", "semiconductor", "chip", "gpu", "tsmc", "asml"],
    "AI Software": ["artificial intelligence", "ai software", "cloud", "cybersecurity"],
    "Robotics": ["robotics", "automation", "robot", "autonomous", "humanoid"],
    "Homebuilders": ["homebuilder", "housing", "mortgage", "home sales", "construction"],
    "Fintech": ["fintech", "payments", "crypto", "banking", "stablecoin"],
    "Nuclear Energy": ["nuclear", "uranium", "energy", "smr", "reactor"],
    "Drones": ["drone", "uav", "unmanned", "aerospace", "defense"],
    "Mining & Materials": ["mining", "copper", "gold", "lithium", "metals"],
    "Energy": ["oil", "gas", "energy", "petroleum", "opec"],
    "S&P500 Core": ["market", "s&p", "fed", "economy", "earnings"],
    "Nasdaq100 Core": ["nasdaq", "tech", "technology", "growth stocks"]
}

BOTTLENECKS = {
    "AI Hardware": [
        "HBM memory suppliers: MU, Samsung",
        "EUV lithography monopoly: ASML",
        "Advanced packaging: AMAT, LRCX",
        "Liquid cooling: VRT, MOD, NVT",
        "Power delivery/PDUs: ETN, ATKR"
    ],
    "Robotics": [
        "Harmonic/strain-wave reducers: HSYDF",
        "Rare-earth magnets: MP, LTHM",
        "Force/torque sensors: NOVT",
        "Robot vision/LIDAR: CGNX, KEYS"
    ],
    "Nuclear Energy": [
        "Enriched uranium supply: CCJ, LEU",
        "Specialized turbines: GEV",
        "SMR components: BWXT"
    ],
    "Drones": [
        "LiDAR sensors: COHR",
        "RF/comms chips: QCOM, KEYS",
        "Counter-drone systems: KTOS, AVAV"
    ],
    "Fintech": [
        "Stablecoin infrastructure: CRCL, COIN",
        "Buy-now-pay-later rails: AFRM, UPST"
    ],
    "Mining & Materials": [
        "Rare-earth processing: MP",
        "Lithium supply: ALB, LTHM",
        "Copper smelting capacity: FCX"
    ]
}

# ── WATCHLIST ─────────────────────────────────────────────────────────────────

def normalize_ticker(raw):
    """Uppercase, strip anything that isn't a legal ticker character."""
    t = "".join(c for c in str(raw).strip().upper() if c.isalnum() or c in ".-")
    return t if 1 <= len(t) <= 8 else ""


SYNC_CONFIG_FILE = "data/sync-config.json"

# Stocks added from the app's "+ Add ticker" panel travel through the same sync
# store as reserved lists named "Tracked · <sector>". They are NOT watchlists:
# each ticker joins the tracked universe under that sector (a new sector name
# simply creates the sector). Keep in sync with TRACK_PREFIX in index.html.
TRACK_PREFIX = "Tracked · "
# "Tracked · (auto)" holds tickers whose sector the data job picks itself
# (see resolve_auto_sector). Keep in sync with TRACK_AUTO in index.html.
AUTO_SECTOR = "(auto)"


def fetch_watchlist_from_sync():
    """
    Pull the canonical watchlist from the Cloudflare Worker, if one is set up.

    Without this the sync would be cosmetic: your phone and laptop would agree
    with each other, but the nightly job would still read a stale file and
    never fetch the ticker you added on the couch.

    Returns the parsed payload, or None when sync isn't configured/reachable —
    in which case the caller falls back to data/watchlist.json.
    """
    if not os.path.exists(SYNC_CONFIG_FILE):
        return None
    try:
        with open(SYNC_CONFIG_FILE) as f:
            url = (json.load(f).get("url") or "").rstrip("/")
    except Exception as e:
        print(f"  ⚠ Could not read {SYNC_CONFIG_FILE}: {e}")
        return None
    if not url:
        return None

    key = os.environ.get("SYNC_KEY")
    if not key:
        print("  ⚠ Sync endpoint configured but SYNC_KEY is not set — using the local file.")
        return None

    try:
        r = requests.get(f"{url}/watchlist", headers={"X-Sync-Key": key}, timeout=15)
        if r.status_code == 401:
            print("  ⚠ Sync rejected the key — using the local file.")
            return None
        if r.status_code != 200:
            print(f"  ⚠ Sync returned HTTP {r.status_code} — using the local file.")
            return None
        data = r.json()
        print(f"  ✓ Pulled watchlist from sync (revision {data.get('rev')})")
        return data
    except Exception as e:
        print(f"  ⚠ Sync unreachable ({e}) — using the local file.")
        return None


def load_watchlist():
    """
    Read the watchlist — from the sync Worker when configured, otherwise from
    data/watchlist.json.

    When sync answers, its copy is written back to data/watchlist.json so the
    repo always holds a readable snapshot of what the run actually fetched, and
    so the app still works if the Worker is ever taken down.

    Expected shape:
        {"version": 1,
         "updated": "2026-08-28T...",
         "lists": [{"name": "Semis", "tickers": ["ASML", "TSM"]}, ...]}

    Returns (lists, ticker_to_lists):
        lists          — cleaned list definitions, echoed into cache.json so the
                         front-end can tell which lists the data was fetched for
        ticker_to_lists— {"ASML": ["Semis", "Core"], ...}

    A missing or malformed file is NOT fatal: the core universe still fetches.
    """
    data = fetch_watchlist_from_sync()

    if data is not None:
        # Mirror the live copy into the repo so the committed file always shows
        # what this run actually used.
        try:
            os.makedirs("data", exist_ok=True)
            snapshot = {
                "version": 1,
                "updated": data.get("updated") or datetime.now(
                    ZoneInfo("America/Los_Angeles")).isoformat(),
                "rev": data.get("rev"),
                "source": "sync",
                "lists": data.get("lists") or [],
            }
            with open(WATCHLIST_FILE, "w") as f:
                json.dump(snapshot, f, indent=2)
        except Exception as e:
            print(f"  ⚠ Could not mirror the synced watchlist to disk: {e}")
    else:
        if not os.path.exists(WATCHLIST_FILE):
            print(f"  No {WATCHLIST_FILE} found — core universe only.")
            return [], {}, {}
        try:
            with open(WATCHLIST_FILE) as f:
                data = json.load(f)
        except Exception as e:
            print(f"  ⚠ Could not parse {WATCHLIST_FILE}: {e} — core universe only.")
            return [], {}, {}

    raw_lists = data.get("lists") or []
    if not isinstance(raw_lists, list):
        print(f"  ⚠ {WATCHLIST_FILE} has no 'lists' array — core universe only.")
        return [], {}, {}

    clean_lists = []
    ticker_to_lists = {}
    tracked = {}    # ticker -> sector, from "Tracked · <sector>" lists

    for entry in raw_lists:
        if not isinstance(entry, dict):
            continue
        name = (entry.get("name") or "").strip()
        if not name:
            continue
        if name.startswith(TRACK_PREFIX):
            sector = name[len(TRACK_PREFIX):].strip()
            if sector and sector != WATCHLIST_SECTOR:
                for raw in (entry.get("tickers") or []):
                    t = normalize_ticker(raw)
                    # A sector you picked by hand beats "(auto)" if both exist.
                    if t and not (sector == AUTO_SECTOR and t in tracked):
                        tracked[t] = sector
            continue
        tickers = []
        for raw in (entry.get("tickers") or []):
            t = normalize_ticker(raw)
            if not t or t in tickers:
                continue
            tickers.append(t)
            ticker_to_lists.setdefault(t, [])
            if name not in ticker_to_lists[t]:
                ticker_to_lists[t].append(name)
        clean_lists.append({"name": name, "tickers": tickers})

    total = len(ticker_to_lists)
    print(f"  Watchlist: {len(clean_lists)} list(s), {total} unique ticker(s)")
    for lst in clean_lists:
        print(f"    · {lst['name']}: {len(lst['tickers'])} ticker(s)")
    if tracked:
        print(f"  Added from the app: {len(tracked)} ticker(s) in "
              f"{len(set(tracked.values()))} sector(s)")
    return clean_lists, ticker_to_lists, tracked


SYMBOLS_FILE = "data/symbols.json"
# 30 days, not 7: the file is ~1 MB and is committed to the repo, so a
# weekly rebuild would add ~50 MB of git history a year for a list that
# barely changes. New listings show up within the month.
SYMBOLS_MAX_AGE_DAYS = 30

# ── BIG DROP thresholds ───────────────────────────────────────────────────────
# A drop of 6% or worse within the last 3 trading sessions (~72 hours), counted
# either as a single session or as the combined move across them.
DROP_THRESHOLD = -6.0
DROP_SESSIONS = 3

# ── SPILLED MILK (overreaction) rule ──────────────────────────────────────────
# A real one-day flush, judged on the day it happened, not on whatever day the
# job happens to run. Old rule required today's change, today's volume and
# today's RSI to line up at once — it almost never fired, and missed every
# drop the laptop wasn't awake for.
# 52-week-low tiers (keep in sync with AT_LOW_PCT / NEAR_LOW_PCT in index.html)
AT_LOW_PCT = 5.0            # at the 52w low: within 5%
NEAR_LOW_PCT = 10.0         # near the 52w low: 5-10%
RSI_CHANGE_DAYS = 10        # Momentum tab: RSI now vs this many sessions ago
# Trend sub-tab: 3-month and 12-1 momentum, compared with SPY and RSP.
TREND_3M_DAYS = 63          # ~3 months of sessions
TREND_SKIP_DAYS = 21        # 12-1 skips the most recent ~1 month
TREND_12M_DAYS = 252        # ~12 months of sessions
TREND_BENCHMARKS = ["SPY", "RSP"]   # cap-weighted and equal-weight S&P 500

OVR_DROP_PCT = -8.0        # worst single session within DROP_SESSIONS
OVR_DROP_DAY_VOL = 2.0     # volume on that drop day vs. prior 30-day average
OVR_MAX_RSI = 40           # RSI(14) now
OVR_MIN_MCAP = 2000        # $M (Finnhub reports market cap in millions)

# ── BROAD UNIVERSE (S&P 500 + Nasdaq-100) ─────────────────────────────────────
# Built by scripts/build_universe.py. Themed sectors above always win the
# sector label; index-only names get their GICS sector ("Health Care", ...).
UNIVERSE_FILE = "data/universe.json"
UNIVERSE_MAX_AGE_DAYS = 30
# The old hand-made index lists are only used if universe.json can't be built.
LEGACY_INDEX_SECTORS = ("S&P500 Core", "Nasdaq100 Core")

# Liquidity floor for index-only names. Themed names (your picks, including
# deliberate small caps like RCAT/UMAC/SERV) and watchlist names are exempt.
FLOOR_MIN_MCAP = 2000          # $M  → $2B
FLOOR_MIN_DOLLAR_VOL = 20e6    # 30-day average shares × price → $20M/day

# Company profile + fundamentals change slowly, so they're cached for a week
# instead of costing 2 extra API calls per stock every night.
FUND_CACHE_FILE = "data/fundamentals.json"
FUND_MAX_AGE_DAYS = 7
PROFILE_KEYS = ("name", "finnhubIndustry", "exchange", "country", "ipo",
                "weburl", "currency", "logo")
METRIC_KEYS = ("marketCapitalization", "peBasicExclExtraTTM", "epsTTM", "beta",
               "currentDividendYieldTTM", "revenueGrowthTTMYoy",
               "52WeekHigh", "52WeekLow")


def refresh_universe_if_stale():
    """Run build_universe.py when universe.json is missing or a month old."""
    import subprocess
    if os.path.exists(UNIVERSE_FILE):
        age_days = (time.time() - os.path.getmtime(UNIVERSE_FILE)) / 86400
        if age_days < UNIVERSE_MAX_AGE_DAYS:
            print(f"  Index universe is {age_days:.1f} days old — still fresh.")
            return
        print(f"  Index universe is {age_days:.1f} days old — rebuilding.")
    else:
        print("  No index universe yet — building it.")
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_universe.py")
    result = subprocess.run([sys.executable, script], capture_output=True, text=True)
    print("  " + (result.stdout.strip().replace("\n", "\n  ") or "(no output)"))
    if result.returncode != 0:
        print(f"  ⚠ Universe build failed — using the existing list if there is one. "
              f"{result.stderr.strip()[-200:]}")


def load_universe():
    """
    ([{ticker, name, sector, indexes}], {"sp500": n, "nasdaq100": n})
    or (None, {}) if no universe file exists.
    """
    if not os.path.exists(UNIVERSE_FILE):
        return None, {}
    try:
        with open(UNIVERSE_FILE, encoding="utf-8") as f:
            data = json.load(f)
        return (data.get("tickers") or None), (data.get("counts") or {})
    except Exception as e:
        print(f"  ⚠ Could not read {UNIVERSE_FILE}: {e}")
        return None, {}


def load_fund_cache():
    try:
        with open(FUND_CACHE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_fund_cache(cache):
    os.makedirs("data", exist_ok=True)
    with open(FUND_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(sanitize(cache), f, separators=(",", ":"), sort_keys=True)


def get_cached_fundamentals(ticker, fund_cache, price):
    """
    Profile + basic financials, refreshed weekly. Market cap is scaled by the
    price move since the cache was written, so it stays current in between.
    """
    entry = fund_cache.get(ticker)
    fresh = False
    if entry:
        age = time.time() - entry.get("ts", 0)
        fresh = age < FUND_MAX_AGE_DAYS * 86400
    if not fresh:
        profile = get_company_profile(ticker) or {}
        fins = get_basic_financials(ticker) or {}
        metric = fins.get("metric") or {}
        if profile or metric:
            # Keep only the fields we use (the full metric payload is ~5 KB per
            # stock). Back-date the timestamp by up to 3 days so 650 entries
            # don't all expire on the same night and make one run very slow.
            entry = {"ts": time.time() - random.uniform(0, 3 * 86400),
                     "price": price,
                     "profile": {k: profile.get(k) for k in PROFILE_KEYS if k in profile},
                     "metric": {k: metric.get(k) for k in METRIC_KEYS if k in metric}}
            fund_cache[ticker] = entry
    if not entry:
        return {}, {}
    metric = dict(entry.get("metric") or {})
    cap = metric.get("marketCapitalization")
    then = entry.get("price")
    if cap and then and price:
        metric["marketCapitalization"] = round(cap * price / then, 2)
    return entry.get("profile") or {}, metric


def refresh_symbols_if_stale():
    """
    Rebuild data/symbols.json when it's missing or older than a week.

    The browser searches this file to validate tickers and to look companies up
    by name, so it has to exist — but it changes slowly, and rebuilding it every
    night would waste a call for nothing.
    """
    import subprocess

    needs_build = True
    if os.path.exists(SYMBOLS_FILE):
        age_days = (time.time() - os.path.getmtime(SYMBOLS_FILE)) / 86400
        if age_days < SYMBOLS_MAX_AGE_DAYS:
            print(f"  Symbol index is {age_days:.1f} days old — still fresh.")
            needs_build = False
        else:
            print(f"  Symbol index is {age_days:.1f} days old — rebuilding.")
    else:
        print("  No symbol index yet — building it.")

    if not needs_build:
        return

    script = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "build_symbols.py")
    result = subprocess.run([sys.executable, script], capture_output=True, text=True)
    if result.returncode == 0:
        print("  ✓ Symbol index rebuilt.")
    else:
        print(f"  ⚠ Symbol index build failed: {result.stderr.strip()[-200:]}")


# ── FINNHUB API ───────────────────────────────────────────────────────────────

def finnhub_get(endpoint, params={}, retries=2):
    p = dict(params)
    p["token"] = FINNHUB_KEY
    for attempt in range(retries):
        try:
            r = requests.get(f"{BASE_URL}{endpoint}", params=p, timeout=10)
            time.sleep(0.8)
            if r.status_code == 200:
                return r.json()
            elif r.status_code == 429:
                print("  Rate limited, waiting 15s...")
                time.sleep(15)
            else:
                return None
        except Exception as e:
            print(f"  Request error: {e}")
            time.sleep(2)
    return None

def get_quote(ticker):
    return finnhub_get("/quote", {"symbol": ticker})

def get_basic_financials(ticker):
    return finnhub_get("/stock/metric", {"symbol": ticker, "metric": "all"})

def get_company_profile(ticker):
    return finnhub_get("/stock/profile2", {"symbol": ticker})

def get_stock_news(ticker):
    today = datetime.now(ZoneInfo("America/Los_Angeles")).strftime("%Y-%m-%d")
    week_ago = (datetime.now(ZoneInfo("America/Los_Angeles")) - timedelta(days=7)).strftime("%Y-%m-%d")
    data = finnhub_get("/company-news", {"symbol": ticker, "from": week_ago, "to": today})
    if data and len(data) > 0:
        return [{"headline": n.get("headline"), "url": n.get("url"),
                 "datetime": n.get("datetime"), "source": n.get("source", "")}
                for n in data[:5]]
    return []

def get_sector_news(sector):
    keywords = SECTOR_KEYWORDS.get(sector, [])
    if not keywords:
        return []
    data = finnhub_get("/news", {"category": "general"})
    if not data:
        return []
    relevant = []
    for item in data:
        headline = (item.get("headline") or "").lower()
        summary = (item.get("summary") or "").lower()
        text = headline + " " + summary
        if any(kw.lower() in text for kw in keywords):
            relevant.append({
                "headline": item.get("headline"),
                "url": item.get("url"),
                "datetime": item.get("datetime"),
                "source": item.get("source", ""),
                "summary": (item.get("summary") or "")[:200]
            })
        if len(relevant) >= 8:
            break
    return relevant

# ── YFINANCE FOR CANDLES / RSI ────────────────────────────────────────────────

def yf_symbol(ticker):
    """Yahoo writes share classes with a dash: BRK.B → BRK-B, BF.B → BF-B."""
    return ticker.replace(".", "-")


def _series_from_hist(hist):
    """Closes/volumes from a yfinance frame, with the old extreme-range guard."""
    hist = hist.dropna(subset=["Close"])
    if hist.empty:
        return None
    closes = [float(x) for x in hist["Close"].tolist()]
    volumes = [float(x) if x == x else 0.0 for x in hist["Volume"].tolist()]
    if len(closes) > 10:
        price_min, price_max = min(closes), max(closes)
        if price_min > 0 and (price_max - price_min) / price_min * 100 > 500:
            # Same guard as before (reverse splits, bad history): keep ~6 months.
            print(f"  ⚠ Extreme price range — using 6 month window")
            closes, volumes = closes[-126:], volumes[-126:]
    return {"closes": closes, "volumes": volumes}


def batch_yfinance(tickers, chunk=100):
    """
    Download 2 years of daily candles for many tickers in a few big requests
    instead of one request per stock. Anything missing from a batch is simply
    absent from the result; process_ticker falls back to a single fetch.
    """
    import yfinance as yf
    out = {}
    syms = {yf_symbol(t): t for t in tickers}
    keys = list(syms)
    for i in range(0, len(keys), chunk):
        part = keys[i:i + chunk]
        print(f"  yfinance batch {i // chunk + 1}/{(len(keys) + chunk - 1) // chunk} "
              f"({len(part)} tickers)...")
        try:
            df = yf.download(part, period="2y", auto_adjust=True, group_by="ticker",
                             threads=True, progress=False)
        except Exception as e:
            print(f"  ⚠ batch failed ({e}) — those tickers will be fetched one by one")
            continue
        if df is None or df.empty:
            continue
        for sym in part:
            try:
                if hasattr(df.columns, "levels") and sym in df.columns.get_level_values(0):
                    sub = df[sym]
                elif len(part) == 1:
                    sub = df
                else:
                    continue
                data = _series_from_hist(sub)
                if data:
                    out[syms[sym]] = data
            except Exception:
                continue
    print(f"  ✓ yfinance batch: {len(out)}/{len(tickers)} tickers")
    return out


def get_yfinance_data(ticker):
    try:
        import yfinance as yf
        hist = yf.Ticker(yf_symbol(ticker)).history(period="2y", auto_adjust=True)
        if hist.empty:
            return None
        return _series_from_hist(hist)
    except Exception as e:
        print(f"  yfinance error for {ticker}: {e}")
        return None

def trend_returns(closes):
    """Trend sub-tab returns in %, or None when history is too short.
    ret_3m:   last ~63 sessions, no skip.
    ret_12_1: from ~252 sessions ago to ~21 sessions ago (skips the latest month)."""
    out = {"ret_3m": None, "ret_12_1": None}
    if closes and len(closes) > TREND_3M_DAYS and closes[-1 - TREND_3M_DAYS] > 0:
        out["ret_3m"] = round((closes[-1] / closes[-1 - TREND_3M_DAYS] - 1) * 100, 2)
    if closes and len(closes) > TREND_12M_DAYS and closes[-1 - TREND_12M_DAYS] > 0:
        out["ret_12_1"] = round(
            (closes[-1 - TREND_SKIP_DAYS] / closes[-1 - TREND_12M_DAYS] - 1) * 100, 2)
    return out


# ── Market indices strip (top of the Screener tab) ──────────────────────────
# Real index levels, not ETFs. yfinance quotes Yahoo's ^ symbols directly.
# The 4:30 PM run is after the 1:00 PM Pacific close, so the last row is that
# day's final close; on a weekend/holiday it's simply the last session.
MARKET_INDICES = [
    ("^DJI",  "DOW JONES"),
    ("^GSPC", "S&P 500"),
    ("^IXIC", "NASDAQ"),
]


def fetch_market_indices():
    """Last close, change and % change for each index. Never raises: a failure
    here must not cost the whole run, the strip just shows dashes."""
    out = []
    try:
        import yfinance as yf
    except Exception as e:
        print(f"  ⚠ yfinance unavailable for indices ({e})")
        return out
    for sym, label in MARKET_INDICES:
        try:
            hist = yf.Ticker(sym).history(period="7d", auto_adjust=False)
            hist = hist.dropna(subset=["Close"])
            if len(hist) < 2:
                print(f"  ⚠ not enough history for {sym}")
                continue
            last, prev = float(hist["Close"].iloc[-1]), float(hist["Close"].iloc[-2])
            out.append({
                "symbol": sym,
                "label": label,
                "close": round(last, 2),
                "change": round(last - prev, 2),
                "change_pct": round((last / prev - 1) * 100, 2) if prev else None,
                "date": hist.index[-1].strftime("%Y-%m-%d"),
            })
            print(f"  {label}: {last:,.2f} ({(last / prev - 1) * 100:+.2f}%)")
        except Exception as e:
            print(f"  ⚠ index {sym} failed ({e})")
    return out


def compute_rsi(closes, period=14):
    if not closes or len(closes) < period + 1:
        return None
    try:
        import pandas as pd
        s = pd.Series(closes)
        delta = s.diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)
        avg_gain = gain.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        result = round(float(rsi.iloc[-1]), 1)
        return max(1.0, min(99.0, result))
    except Exception as e:
        print(f"  RSI calculation error: {e}")
        return None

def rsi_label(rsi):
    if rsi is None: return "N/A"
    if rsi < 30: return "Extremely Oversold"
    if rsi <= 35: return "Oversold"
    if rsi >= 70: return "Overbought"
    return "Neutral"

# ── SANITIZE: replace float NaN/Inf with None ─────────────────────────────────

def sanitize(obj):
    """
    Recursively walk the data structure and replace any float NaN or Infinity
    with None so json.dump() never writes invalid JSON tokens.
    This is the permanent fix — NaN values from pandas/yfinance calculations
    are caught here before they ever reach cache.json.
    """
    if isinstance(obj, dict):
        return {k: sanitize(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [sanitize(v) for v in obj]
    elif isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    return obj

# ── PROCESS ONE TICKER ────────────────────────────────────────────────────────

def process_ticker(ticker, sector, force_news=False, yf_data=None, fund_cache=None):
    """
    yf_data: candles already pulled by batch_yfinance (None → fetch singly).
    fund_cache: weekly profile/fundamentals cache (None → fetch live).

    force_news: watchlist tickers always get news attached, regardless of RSI
    or drop flags. You put them on a list because you care about them, so the
    headlines should be there when you open the row.
    """
    record = {
        "ticker": ticker,
        "sector": sector,
        "updated": datetime.now(ZoneInfo("America/Los_Angeles")).isoformat()
    }

    quote = get_quote(ticker)
    if not quote or quote.get("c", 0) == 0:
        return None
    record["price"] = quote.get("c")
    record["prev_close"] = quote.get("pc")

    # ── Cross-reference Finnhub's "dp" (percent change) against our own
    # calculation from price/prev_close. Finnhub's dp field can be stale
    # or wrong (e.g. HON showing -50.95% when actual move was ~-12%).
    # When they disagree by more than 3%, trust the calculated value
    # and flag the record so it can be reviewed.
    finnhub_change_pct = round(quote.get("dp", 0), 2)
    calc_change_pct = None
    if record["price"] and record["prev_close"]:
        calc_change_pct = round(
            (record["price"] - record["prev_close"]) / record["prev_close"] * 100, 2)

    if calc_change_pct is not None and abs(finnhub_change_pct - calc_change_pct) > 3:
        print(f"  ⚠ change_pct mismatch: Finnhub dp={finnhub_change_pct} vs calculated={calc_change_pct} — using calculated")
        record["change_pct"] = calc_change_pct
        record["change_pct_flag"] = "finnhub_dp_mismatch"
    else:
        record["change_pct"] = finnhub_change_pct

    if fund_cache is None:
        fund_cache = {}
    profile, metric = get_cached_fundamentals(ticker, fund_cache, record["price"])
    if profile and profile.get("name"):
        name = profile.get("name", "")
        industry = profile.get("finnhubIndustry", "")
        exchange = profile.get("exchange", "")
        country = profile.get("country", "")
        ipo = profile.get("ipo", "")
        weburl = profile.get("weburl", "")
        currency = profile.get("currency", "USD")

        record["company_name"] = name
        record["industry"] = industry
        record["website"] = weburl
        record["logo"] = profile.get("logo", "")
        record["country"] = country
        record["exchange"] = exchange
        record["currency"] = currency

        desc_parts = []
        if name:
            desc_parts.append(f"{name} ({ticker})")
        if industry:
            desc_parts.append(f"is a company in the {industry} industry")
        if exchange and country:
            desc_parts.append(f"listed on {exchange} ({country})")
        elif exchange:
            desc_parts.append(f"listed on {exchange}")
        if currency and currency != "USD":
            desc_parts.append(f"trades in {currency}")
        if ipo:
            desc_parts.append(f"IPO date: {ipo}")
        if weburl:
            desc_parts.append(f"Website: {weburl}")
        record["description"] = ". ".join(desc_parts) + "." if desc_parts else ""

    if yf_data is None:
        yf_data = get_yfinance_data(ticker)
    if yf_data:
        closes = yf_data["closes"]
        volumes = yf_data["volumes"]
        current_price = record.get("price", 0)
        # 52 weeks ≈ 252 trading sessions. The 2-year history is still used
        # for RSI/MA200; it used to leak into the "52W" high/low as well.
        year = closes[-252:]
        raw_low = min(year)
        raw_high = max(year)

        is_foreign_price_series = (
            current_price > 0 and (
                raw_low > current_price * 3 or
                raw_high < current_price * 0.1
            )
        )

        if is_foreign_price_series:
            print(f"  ⚠ Foreign price series detected — RSI/52W skipped")
            record["rsi14"] = None
            record["rsi_label"] = "Foreign stock — RSI not calculated"
            record["rsi_note"] = "foreign_exchange"
        else:
            record["low_52w"] = round(raw_low, 2)
            record["high_52w"] = round(raw_high, 2)
            if current_price and record["low_52w"] and record["high_52w"]:
                record["pct_from_52w_low"] = round(
                    (current_price - record["low_52w"]) / record["low_52w"] * 100, 2)
                record["pct_from_52w_high"] = round(
                    (current_price - record["high_52w"]) / record["high_52w"] * 100, 2)
                # Momentum tab: 5-session price change, so fast moves count
                # before the slower RSI catches up.
                if len(closes) >= 6 and closes[-6]:
                    record["ret_5d"] = round((closes[-1] / closes[-6] - 1) * 100, 2)
                # Where price sits in its 52-week range: 0 = at the low, 1 = at the high.
                rng = record["high_52w"] - record["low_52w"]
                if rng > 0:
                    record["range_pos_52w"] = round(
                        max(0.0, min(1.0, (current_price - record["low_52w"]) / rng)), 3)

            # Trend sub-tab: absolute returns; the app subtracts SPY/RSP.
            tr = trend_returns(closes)
            if tr["ret_3m"] is not None:
                record["ret_3m"] = tr["ret_3m"]
            if tr["ret_12_1"] is not None:
                record["ret_12_1"] = tr["ret_12_1"]

            rsi = compute_rsi(closes)
            if rsi is not None and (rsi < 5 or rsi > 95):
                print(f"  ⚠ Extreme RSI {rsi} — likely bad data, skipping")
                record["rsi14"] = None
                record["rsi_label"] = "RSI calculation error"
                record["rsi_note"] = "extreme_value"
            else:
                record["rsi14"] = rsi
                record["rsi_label"] = rsi_label(rsi)
                # RSI trajectory. Wilder smoothing only looks backward, so RSI on
                # the series cut short by N sessions IS the RSI from N sessions ago.
                if rsi is not None and len(closes) > RSI_CHANGE_DAYS + 30:
                    rsi_prev = compute_rsi(closes[:-RSI_CHANGE_DAYS])
                    if rsi_prev is not None and 5 <= rsi_prev <= 95:
                        record["rsi14_prev"] = rsi_prev
                        record["rsi_change"] = round(rsi - rsi_prev, 1)

        if len(volumes) >= 30:
            avg_vol_30 = sum(volumes[-30:]) / 30
            record["volume_today"] = volumes[-1]
            record["volume_avg_30d"] = round(avg_vol_30, 0)
            record["volume_ratio"] = round(
                volumes[-1] / avg_vol_30, 2) if avg_vol_30 > 0 else None
            # Liquidity in dollars — what the universe floor is judged on.
            record["dollar_volume_avg_30d"] = round(avg_vol_30 * (current_price or closes[-1]), 0)

        if len(closes) >= 200:
            record["ma200"] = round(sum(closes[-200:]) / 200, 2)
        if len(closes) >= 50:
            record["ma50"] = round(sum(closes[-50:]) / 50, 2)

        # ── BIG DROP ────────────────────────────────────────────────────────
        # Fires on a drop of DROP_THRESHOLD% or worse inside the last
        # DROP_SESSIONS trading sessions — EITHER in a single session, OR as a
        # combined slide across them. A stock that falls 3%, 2%, 2% never has a
        # headline down-day but is still down 7%, and that's the setup worth
        # seeing.
        #
        # The old rule scanned 30 days for a single -8% day, which meant 46 of
        # 49 flagged names were flagged on a drop weeks old — several of them
        # up on the day they were flagged.
        sessions = closes[-(DROP_SESSIONS + 1):]
        daily = []
        for i in range(1, len(sessions)):
            prev = sessions[i - 1]
            if prev:
                daily.append((sessions[i] - prev) / prev * 100)

        if daily:
            worst = min(daily)
            # 0 = most recent session, 1 = the one before it, and so on.
            days_ago = (len(daily) - 1) - daily.index(worst)
            cum = ((sessions[-1] - sessions[0]) / sessions[0] * 100) if sessions[0] else 0.0

            single_hit = worst <= DROP_THRESHOLD
            cum_hit = cum <= DROP_THRESHOLD

            record["drop_worst_1d"] = round(worst, 2)
            record["drop_worst_1d_days_ago"] = days_ago

            # Volume ON the worst day vs. the 30 sessions before it. A flush
            # comes with its volume spike that day; by the next run, "today's"
            # volume has usually calmed down and the old rule missed it.
            drop_idx = len(closes) - 1 - days_ago
            prior = volumes[max(0, drop_idx - 30):drop_idx]
            prior_avg = (sum(prior) / len(prior)) if prior else 0
            record["drop_day_volume_ratio"] = (
                round(volumes[drop_idx] / prior_avg, 2)
                if prior_avg > 0 and drop_idx < len(volumes) else None)
            record["drop_cum_3d"] = round(cum, 2)
            record["abrupt_drop_flag"] = single_hit or cum_hit
            record["drop_trigger"] = (
                "both" if single_hit and cum_hit
                else "single" if single_hit
                else "cumulative" if cum_hit
                else None
            )
        else:
            record["abrupt_drop_flag"] = False
            record["drop_trigger"] = None

        # Kept for reference in the detail view — not what drives the flag.
        recent = closes[-31:]
        worst_day = 0
        for i in range(1, len(recent)):
            prev = recent[i - 1]
            if prev:
                pct = (recent[i] - prev) / prev * 100
                if pct < worst_day:
                    worst_day = pct
        record["worst_day_30d"] = round(worst_day, 2)

    else:
        if metric:
            m = metric
            high_52w = m.get("52WeekHigh")
            low_52w = m.get("52WeekLow")
            if high_52w and low_52w and record.get("price"):
                price = record["price"]
                if low_52w > price * 0.1 and high_52w < price * 10:
                    record["high_52w"] = high_52w
                    record["low_52w"] = low_52w
                    record["pct_from_52w_low"] = round(
                        (price - low_52w) / low_52w * 100, 2)
                    record["pct_from_52w_high"] = round(
                        (price - high_52w) / high_52w * 100, 2)

    if metric:
        m = metric
        record["market_cap"] = m.get("marketCapitalization")
        record["pe_ratio"] = m.get("peBasicExclExtraTTM")
        record["eps_ttm"] = m.get("epsTTM")
        record["beta"] = m.get("beta")
        record["dividend_yield"] = m.get("currentDividendYieldTTM")
        record["revenue_growth"] = m.get("revenueGrowthTTMYoy")

    needs_news = force_news or (
        record.get("rsi14") is not None and record["rsi14"] <= 35
    ) or record.get("abrupt_drop_flag")
    if needs_news:
        record["news"] = get_stock_news(ticker)

    return record

# ── SECTOR SUMMARIES ──────────────────────────────────────────────────────────

def build_sector_summaries(stocks):
    from collections import defaultdict
    sector_map = defaultdict(list)
    for s in stocks:
        sector_map[s["sector"]].append(s)

    summaries = []
    for sector, members in sector_map.items():
        # "Watchlist" is a personal bucket, not an industry. Including it would
        # put a meaningless row in the Sectors tab and skew the downtrodden
        # ranking, so it never gets a summary.
        if sector == WATCHLIST_SECTOR:
            continue
        with_rsi = [m for m in members if m.get("rsi14") is not None]
        with_low = [m for m in members if m.get("pct_from_52w_low") is not None]
        # Tiers match index.html: at = within AT_LOW_PCT, near = AT_LOW_PCT..NEAR_LOW_PCT
        at_low = [m for m in with_low if m["pct_from_52w_low"] <= AT_LOW_PCT]
        near_low = [m for m in with_low
                    if AT_LOW_PCT < m["pct_from_52w_low"] <= NEAR_LOW_PCT]

        avg_rsi = round(
            sum(m["rsi14"] for m in with_rsi) / len(with_rsi), 1
        ) if with_rsi else None
        avg_from_low = round(
            sum(m["pct_from_52w_low"] for m in with_low) / len(with_low), 1
        ) if with_low else None
        at_low_pct = round(
            len(at_low) / len(with_low) * 100, 1
        ) if with_low else 0
        near_low_pct = round(
            len(near_low) / len(with_low) * 100, 1
        ) if with_low else 0

        print(f"  Fetching news for: {sector}")
        sector_news = get_sector_news(sector)

        summaries.append({
            "sector": sector,
            "stock_count": len(members),
            "avg_rsi": avg_rsi,
            "pct_at_52w_low": at_low_pct,
            "pct_near_52w_low": near_low_pct,
            "avg_pct_from_52w_low": avg_from_low,
            # at the low counts fully, near it counts half (matches index.html)
            "downtrodden_score": round(at_low_pct + 0.5 * near_low_pct, 1),
            "momentum_score": avg_from_low or 0,
            "bottlenecks": BOTTLENECKS.get(sector, []),
            "news": sector_news,
            "news_count": len(sector_news)
        })

    summaries.sort(key=lambda x: x["downtrodden_score"], reverse=True)
    return summaries

# ── AUTO SECTOR ──────────────────────────────────────────────────────────────

def industry_to_sector_map(index_rows, fund_cache):
    """
    Finnhub industry -> sector, learned from our own data: for every index
    stock we know both its GICS sector (universe.json) and its Finnhub industry
    (fundamentals cache), so each industry maps to the sector most of its
    stocks are in ("Semiconductors" -> Information Technology, "Machinery" ->
    Industrials). No hand-made table to keep up to date.
    """
    from collections import Counter
    gics = {r["ticker"]: r.get("sector") for r in (index_rows or [])}
    votes = {}
    for t, entry in (fund_cache or {}).items():
        ind = ((entry or {}).get("profile") or {}).get("finnhubIndustry")
        sec = gics.get(t)
        if ind and sec:
            votes.setdefault(ind, Counter())[sec] += 1
    return {ind: c.most_common(1)[0][0] for ind, c in votes.items()}


def resolve_auto_sector(ticker, seen, themed, industry_map, fund_cache):
    """
    Pick a sector for a ticker added from the app with "Auto".
      1) Peers: Finnhub's list of similar companies. If 2+ of them sit in one
         of your themed sectors (Nuclear Energy, Drones, ...), use that — the
         themed sectors are what an industry code can't see.
      2) Industry: map its Finnhub industry to a sector (industry_to_sector_map).
      3) An industry no index stock shares becomes its own sector name.
    Returns (sector, reason).
    """
    from collections import Counter
    peers = finnhub_get("/stock/peers", {"symbol": ticker}) or []
    if isinstance(peers, list):
        hits = Counter(seen[p] for p in peers
                       if isinstance(p, str) and p != ticker and p in themed)
        if hits:
            sec, n = hits.most_common(1)[0]
            if n >= 2:
                return sec, f"{n} similar companies are in {sec}"
    prof = ((fund_cache.get(ticker) or {}).get("profile")) or (get_company_profile(ticker) or {})
    ind = (prof or {}).get("finnhubIndustry")
    if ind and ind in industry_map:
        return industry_map[ind], f"industry: {ind}"
    if ind:
        return str(ind)[:40], f"industry: {ind} (no matching sector, so it gets its own)"
    return "Other", "no company profile found"


# ── MAIN ──────────────────────────────────────────────────────────────────────

def main():
    # Hard fail, loudly. Previously this printed a message and returned 0, so a
    # CI run with missing deps looked like a success and silently committed
    # nothing — the nightly job appeared to work for weeks while doing nothing.
    try:
        import yfinance as yf
        import pandas  # noqa: F401  — required by compute_rsi
        print("✓ yfinance + pandas available")
    except ImportError as e:
        raise SystemExit(
            f"✗ Missing dependency: {e}\n"
            "  Install with: pip install requests yfinance pandas"
        )

    if not FINNHUB_KEY:
        raise SystemExit("✗ FINNHUB_API_KEY is not set — nothing can be fetched.")

    print("Starting Non-Cents Market Filter data fetch...")
    print("Finnhub: quotes + company profiles + news + fundamentals")
    print("yfinance: candles + true RSI(14) + 52W high/low + volume")

    print("\nLoading watchlist...")
    wl_lists, ticker_to_lists, tracked = load_watchlist()

    # Keep the browser-side symbol index fresh. One API call, and only when the
    # file is missing or over a week old. Wrapped because a stale symbol index
    # is a minor inconvenience — a failed market-data run is not.
    try:
        refresh_symbols_if_stale()
    except Exception as e:
        print(f"  ⚠ Symbol index refresh skipped: {e}")

    print("\nLoading index universe (S&P 500 + Nasdaq-100)...")
    try:
        refresh_universe_if_stale()
    except Exception as e:
        print(f"  ⚠ Universe refresh skipped: {e}")
    index_rows, index_counts = load_universe()
    # Built-in lists stand in for whichever index the universe file lacks.
    replaced = set()
    if index_rows and index_counts.get("sp500"):
        replaced.add("S&P500 Core")
    if index_rows and index_counts.get("nasdaq100"):
        replaced.add("Nasdaq100 Core")

    # Order matters: the first sector a ticker is seen in is its label.
    # 1) your themed sectors, 2) index names by GICS sector, 3) watchlist-only.
    seen = {}
    themed = set()
    for sector, tickers in SECTORS.items():
        if sector in replaced:
            continue   # replaced by the real index lists below
        for t in tickers:
            if t not in seen:
                seen[t] = sector
                if sector not in LEGACY_INDEX_SECTORS:
                    themed.add(t)
    # 1b) Stocks you added from the app, under the sector you picked. They beat
    #     the index GICS label (you chose it on purpose) and, like themed names,
    #     are exempt from the liquidity floor. A themed sector still wins.
    user_added = set()
    auto_reason = {}
    if any(sec == AUTO_SECTOR for sec in tracked.values()):
        _fc = load_fund_cache()
        _imap = industry_to_sector_map(index_rows, _fc)
    for t, sector in tracked.items():
        if t in seen:
            continue
        if sector == AUTO_SECTOR:
            sector, why = resolve_auto_sector(t, seen, themed, _imap, _fc)
            auto_reason[t] = why
            print(f"  auto sector: {t} -> {sector} ({why})")
        seen[t] = sector
        user_added.add(t)
    if user_added:
        print(f"  + {len(user_added)} ticker(s) added from the app: "
              f"{', '.join(sorted(user_added))}")
    index_only = set()
    if index_rows:
        for row in index_rows:
            t = row["ticker"]
            if t not in seen:
                seen[t] = row.get("sector") or "Other"
                index_only.add(t)
        print(f"  ✓ {len(index_rows)} index names loaded "
              f"({len(index_only)} not already in your themed sectors)")
    else:
        print("  ⚠ No universe.json — falling back to the built-in S&P/Nasdaq core lists.")

    # Watchlist tickers already in the core universe keep their real sector —
    # they just gain a `watchlists` tag. Only names that exist nowhere else get
    # the Watchlist pseudo-sector.
    watchlist_only = [t for t in ticker_to_lists if t not in seen]
    for t in watchlist_only:
        seen[t] = WATCHLIST_SECTOR
    if watchlist_only:
        print(f"  + {len(watchlist_only)} watchlist-only ticker(s): "
              f"{', '.join(sorted(watchlist_only))}")

    universe = list(seen.items())
    print(f"\nUniverse: {len(universe)} unique tickers "
          f"({len(themed)} themed + {len(index_only)} index + "
          f"{len(watchlist_only)} watchlist-only)\n")

    print("Downloading price history in batches...")
    yf_batch = batch_yfinance([t for t, _ in universe])
    fund_cache = load_fund_cache()
    print(f"  Fundamentals cache: {len(fund_cache)} entries "
          f"(refreshed every {FUND_MAX_AGE_DAYS} days)\n")

    results = []
    errors = []
    # Watchlist tickers the provider returned nothing for (common with OTC/ADR
    # symbols like HSYDF). Surfaced in cache.json so the UI can say "we tried,
    # no data" instead of leaving them looking un-fetched forever.
    watchlist_unresolved = []

    for i, (ticker, sector) in enumerate(universe):
        on_watchlist = ticker in ticker_to_lists
        tag = " ⭐" if on_watchlist else ""
        print(f"[{i+1}/{len(universe)}] {ticker} ({sector}){tag}...")
        try:
            record = process_ticker(ticker, sector, force_news=on_watchlist,
                                    yf_data=yf_batch.get(ticker), fund_cache=fund_cache)
            if record:
                # Empty list for non-watchlist names keeps the field's shape
                # stable so the front-end never has to null-check it.
                record["watchlists"] = ticker_to_lists.get(ticker, [])
                if ticker in user_added:
                    record["user_added"] = True
                    if ticker in auto_reason:
                        record["sector_auto"] = auto_reason[ticker]
                results.append(record)
                rsi_str = f"RSI:{record['rsi14']}" if record.get('rsi14') else "RSI:—"
                low_str = f"52wL:${record['low_52w']}" if record.get('low_52w') else "52wL:—"
                high_str = f"52wH:${record['high_52w']}" if record.get('high_52w') else "52wH:—"
                desc_str = "✓ desc" if record.get('description') else "✗ no desc"
                print(f"  ✓ ${record['price']} {rsi_str} {low_str} {high_str} {desc_str}")
            else:
                print(f"  ✗ No data returned")
                if on_watchlist:
                    watchlist_unresolved.append(ticker)
        except Exception as e:
            errors.append({"ticker": ticker, "error": str(e)})
            print(f"  ✗ ERROR: {e}")
            if on_watchlist:
                watchlist_unresolved.append(ticker)

    try:
        save_fund_cache(fund_cache)
    except Exception as e:
        print(f"  ⚠ Could not save fundamentals cache: {e}")

    # ── Liquidity floor for index-only names ─────────────────────────────────
    # Themed and watchlist names are always kept. A name missing market cap or
    # volume data is kept rather than silently dropped.
    below_floor = []
    kept = []
    for r in results:
        t = r["ticker"]
        if t in index_only and t not in ticker_to_lists:
            cap = r.get("market_cap")
            dvol = r.get("dollar_volume_avg_30d")
            if (cap is not None and cap < FLOOR_MIN_MCAP) or \
               (dvol is not None and dvol < FLOOR_MIN_DOLLAR_VOL):
                below_floor.append({"ticker": t, "market_cap": cap,
                                    "dollar_volume_avg_30d": dvol})
                continue
        kept.append(r)
    results = kept
    if below_floor:
        print(f"\n  Floor ($2B cap, $20M/day): dropped {len(below_floor)} index name(s): "
              f"{', '.join(b['ticker'] for b in below_floor)}")

    print(f"\nBuilding sector summaries and fetching news...")
    sector_summaries = build_sector_summaries(results)

    # Spilled milk: a ≥8% one-day flush within the last 3 sessions, on ≥2×
    # volume that day, RSI still ≤40, and a real company (≥$2B).
    overreaction = sorted([
        r for r in results
        if (r.get("drop_worst_1d") or 0) <= OVR_DROP_PCT
        and (r.get("drop_day_volume_ratio") or 0) >= OVR_DROP_DAY_VOL
        and r.get("rsi14") is not None and r["rsi14"] <= OVR_MAX_RSI
        and (r.get("market_cap") or 0) >= OVR_MIN_MCAP
    ], key=lambda r: r.get("drop_worst_1d") or 0)

    near_lows = sorted(
        [r for r in results if r.get("pct_from_52w_low", 100) <= NEAR_LOW_PCT],
        key=lambda x: x.get("pct_from_52w_low", 100)
    )

    # Refuse to overwrite a good cache with an empty one. If every ticker
    # failed, the problem is the network or the API key, not the market.
    if not results:
        raise SystemExit(
            "✗ No stocks resolved — leaving the existing cache.json untouched. "
            "Check FINNHUB_API_KEY and network access."
        )

    # -- SAFETY GUARD: don't publish a half-empty run --
    # Catch-up runs fire right after the laptop is turned on, sometimes before
    # Wi-Fi is fully up. If most tickers came back empty, keep the last good
    # cache.json instead of overwriting it. Exit 1 makes run_non_cents.bat skip
    # the commit/push.
    MIN_SUCCESS = 0.70
    if universe and len(results) < MIN_SUCCESS * len(universe):
        print(f"\nABORT: only {len(results)}/{len(universe)} tickers returned data "
              f"(need {MIN_SUCCESS:.0%}). Network problem? Keeping the existing cache.json.")
        sys.exit(1)

    # Trend sub-tab benchmarks. Same windows as each stock's ret_3m / ret_12_1.
    print("\nTrend benchmarks (SPY, RSP)...")
    benchmarks = {}
    try:
        bm_batch = batch_yfinance(TREND_BENCHMARKS)
    except Exception as e:
        print(f"  ⚠ benchmark batch failed ({e})")
        bm_batch = {}
    for b in TREND_BENCHMARKS:
        data = bm_batch.get(b) or get_yfinance_data(b)
        if data and data.get("closes"):
            benchmarks[b] = trend_returns(data["closes"])
            print(f"  {b}: 3M {benchmarks[b]['ret_3m']}%  12-1 {benchmarks[b]['ret_12_1']}%")
        else:
            print(f"  ⚠ no data for {b}")

    print("\nMarket indices (Dow, S&P 500, Nasdaq)...")
    market_indices = fetch_market_indices()

    os.makedirs("data", exist_ok=True)
    cache = {
        "benchmarks": benchmarks,
        "market_indices": market_indices,
        "generated": datetime.now(ZoneInfo("America/Los_Angeles")).isoformat(),
        "count": len(results),
        "stocks": results,
        "sector_summaries": sector_summaries,
        "overreaction_candidates": overreaction,
        "near_52w_lows": near_lows[:50],
        "errors": errors,
        "below_floor": below_floor,
        "universe_counts": {"themed": len(themed), "index": len(index_only),
                            "watchlist_only": len(watchlist_only)},

        # ── Watchlist contract with the front-end ────────────────────────────
        # watchlist_lists      the list definitions this run fetched against.
        #                      The app diffs its local lists against these to
        #                      tell you when an export is pending.
        # watchlist_tickers    every ticker this run KNEW about. A ticker in
        #                      here but missing from `stocks` was attempted and
        #                      came back empty — that's `watchlist_unresolved`.
        # watchlist_unresolved attempted, no provider data (usually OTC/ADR).
        "watchlist_lists": wl_lists,
        "watchlist_tickers": sorted(ticker_to_lists.keys()),
        "watchlist_unresolved": sorted(set(watchlist_unresolved)),
    }

    # ── SANITIZE before writing ───────────────────────────────────────────────
    # Replace any float NaN/Infinity values with None (JSON null).
    # pandas and yfinance calculations can produce NaN for missing data,
    # which json.dump() writes as the bare token NaN — invalid JSON.
    clean_cache = sanitize(cache)

    with open("data/cache.json", "w") as f:
        json.dump(clean_cache, f, indent=2)

    rsi_count = sum(1 for r in results if r.get("rsi14") is not None)
    low_count = sum(1 for r in results if r.get("low_52w") is not None)
    desc_count = sum(1 for r in results if r.get("description"))
    flagged_count = sum(1 for r in results if r.get("change_pct_flag"))

    print(f"\n✓ {len(results)} stocks processed")
    print(f"✓ {rsi_count}/{len(results)} stocks have RSI data")
    print(f"✓ {low_count}/{len(results)} stocks have 52W data")
    print(f"✓ {desc_count}/{len(results)} stocks have company descriptions")
    print(f"✓ {len(sector_summaries)} sector summaries with news")
    print(f"✓ {len(overreaction)} overreaction candidates")
    print(f"✓ {len(near_lows)} stocks near 52W lows")
    print(f"⚠ {flagged_count} stocks had Finnhub change_pct corrected")
    print(f"✗ {len(errors)} errors")

    if ticker_to_lists:
        resolved = len([r for r in results if r.get("watchlists")])
        print(f"⭐ {resolved}/{len(ticker_to_lists)} watchlist tickers resolved "
              f"across {len(wl_lists)} list(s)")
        if watchlist_unresolved:
            print(f"⭐ no provider data for: {', '.join(sorted(set(watchlist_unresolved)))}")

    print("Cache written to data/cache.json")

if __name__ == "__main__":
    main()
