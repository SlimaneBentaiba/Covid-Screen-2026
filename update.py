"""Rebuild data.json from WHO (cases, deaths) and Our World in Data (population, vaccination)."""
import csv, datetime, io, json, re, sys, urllib.request
from pathlib import Path

WHO_URL = "https://srhdpeuwpubsa.blob.core.windows.net/whdh/COVID/WHO-COVID-19-global-data.csv"
OWID_URL = "https://catalog.ourworldindata.org/garden/covid/latest/compact/compact.csv"
ISO2 = {"ABW":"AW","AFG":"AF","AGO":"AO","AIA":"AI","ALA":"AX","ALB":"AL","AND":"AD","ARE":"AE","ARG":"AR","ARM":"AM","ASM":"AS","ATA":"AQ","ATF":"TF","ATG":"AG","AUS":"AU","AUT":"AT","AZE":"AZ","BDI":"BI","BEL":"BE","BEN":"BJ","BES":"BQ","BFA":"BF","BGD":"BD","BGR":"BG","BHR":"BH","BHS":"BS","BIH":"BA","BLM":"BL","BLR":"BY","BLZ":"BZ","BMU":"BM","BOL":"BO","BRA":"BR","BRB":"BB","BRN":"BN","BTN":"BT","BVT":"BV","BWA":"BW","CAF":"CF","CAN":"CA","CCK":"CC","CHE":"CH","CHL":"CL","CHN":"CN","CIV":"CI","CMR":"CM","COD":"CD","COG":"CG","COK":"CK","COL":"CO","COM":"KM","CPV":"CV","CRI":"CR","CUB":"CU","CUW":"CW","CXR":"CX","CYM":"KY","CYP":"CY","CZE":"CZ","DEU":"DE","DJI":"DJ","DMA":"DM","DNK":"DK","DOM":"DO","DZA":"DZ","ECU":"EC","EGY":"EG","ERI":"ER","ESH":"EH","ESP":"ES","EST":"EE","ETH":"ET","FIN":"FI","FJI":"FJ","FLK":"FK","FRA":"FR","FRO":"FO","FSM":"FM","GAB":"GA","GBR":"GB","GEO":"GE","GGY":"GG","GHA":"GH","GIB":"GI","GIN":"GN","GLP":"GP","GMB":"GM","GNB":"GW","GNQ":"GQ","GRC":"GR","GRD":"GD","GRL":"GL","GTM":"GT","GUF":"GF","GUM":"GU","GUY":"GY","HKG":"HK","HMD":"HM","HND":"HN","HRV":"HR","HTI":"HT","HUN":"HU","IDN":"ID","IMN":"IM","IND":"IN","IOT":"IO","IRL":"IE","IRN":"IR","IRQ":"IQ","ISL":"IS","ISR":"IL","ITA":"IT","JAM":"JM","JEY":"JE","JOR":"JO","JPN":"JP","KAZ":"KZ","KEN":"KE","KGZ":"KG","KHM":"KH","KIR":"KI","KNA":"KN","KOR":"KR","KWT":"KW","LAO":"LA","LBN":"LB","LBR":"LR","LBY":"LY","LCA":"LC","LIE":"LI","LKA":"LK","LSO":"LS","LTU":"LT","LUX":"LU","LVA":"LV","MAC":"MO","MAF":"MF","MAR":"MA","MCO":"MC","MDA":"MD","MDG":"MG","MDV":"MV","MEX":"MX","MHL":"MH","MKD":"MK","MLI":"ML","MLT":"MT","MMR":"MM","MNE":"ME","MNG":"MN","MNP":"MP","MOZ":"MZ","MRT":"MR","MSR":"MS","MTQ":"MQ","MUS":"MU","MWI":"MW","MYS":"MY","MYT":"YT","NAM":"NA","NCL":"NC","NER":"NE","NFK":"NF","NGA":"NG","NIC":"NI","NIU":"NU","NLD":"NL","NOR":"NO","NPL":"NP","NRU":"NR","NZL":"NZ","OMN":"OM","PAK":"PK","PAN":"PA","PCN":"PN","PER":"PE","PHL":"PH","PLW":"PW","PNG":"PG","POL":"PL","PRI":"PR","PRK":"KP","PRT":"PT","PRY":"PY","PSE":"PS","PYF":"PF","QAT":"QA","REU":"RE","ROU":"RO","RUS":"RU","RWA":"RW","SAU":"SA","SDN":"SD","SEN":"SN","SGP":"SG","SGS":"GS","SHN":"SH","SJM":"SJ","SLB":"SB","SLE":"SL","SLV":"SV","SMR":"SM","SOM":"SO","SPM":"PM","SRB":"RS","SSD":"SS","STP":"ST","SUR":"SR","SVK":"SK","SVN":"SI","SWE":"SE","SWZ":"SZ","SXM":"SX","SYC":"SC","SYR":"SY","TCA":"TC","TCD":"TD","TGO":"TG","THA":"TH","TJK":"TJ","TKL":"TK","TKM":"TM","TLS":"TL","TON":"TO","TTO":"TT","TUN":"TN","TUR":"TR","TUV":"TV","TWN":"TW","TZA":"TZ","UGA":"UG","UKR":"UA","UMI":"UM","URY":"UY","USA":"US","UZB":"UZ","VAT":"VA","VCT":"VC","VEN":"VE","VGB":"VG","VIR":"VI","VNM":"VN","VUT":"VU","WLF":"WF","WSM":"WS","YEM":"YE","ZAF":"ZA","ZMB":"ZM","ZWE":"ZW","OWID_KOS":"XK"}

here = Path(__file__).parent
html = (here / "index.html").read_text(encoding="utf-8")
base = json.loads(re.search(r'<script id="D" type="application/json">(.*?)</script>', html, re.S).group(1))


def download(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (pulse-atlas)"})
    with urllib.request.urlopen(request, timeout=300) as response:
        return io.StringIO(response.read().decode("utf-8-sig"))


def number(text):
    return int(float(text)) if text else None


def read_owid():
    """Population and monthly people vaccinated, keyed by two-letter code ("" = world)."""
    reader = csv.DictReader(download(OWID_URL))
    fields = reader.fieldnames or []
    code_field = "code" if "code" in fields else "iso_code"
    missing = {code_field, "date", "population", "people_vaccinated"} - set(fields)
    if missing:
        raise ValueError(f"missing columns {missing}; found {fields}")
    out = {}
    for row in reader:
        code = "" if row[code_field] == "OWID_WRL" else ISO2.get(row[code_field])
        if code is None:
            continue
        item = out.setdefault(code, {"p": None, "v": {}})
        item["p"] = number(row["population"]) or item["p"]
        value = number(row["people_vaccinated"])
        if value is not None:
            month = row["date"][:7]
            item["v"][month] = max(value, item["v"].get(month, 0))
    return out


def vaccinated(code, months, owid, old_series):
    """Carry the last known value forward; fall back to the built-in snapshot."""
    fresh = owid.get(code, {}).get("v")
    known = fresh or dict(zip(base["months"], old_series or []))
    series, last = [], 0
    for month in months:
        last = known.get(month) or last
        series.append(last)
    return series


rows = sorted(csv.DictReader(download(WHO_URL)), key=lambda r: r["Date_reported"])
by, all_months = {}, set()
for r in rows:
    month = r["Date_reported"][:7]
    all_months.add(month)
    country = by.setdefault(r["Country_code"], {"n": r["Country"], "m": {}})
    entry = country["m"].setdefault(month, [None, None])
    for i, key in enumerate(("Cumulative_cases", "Cumulative_deaths")):
        if r[key]:
            entry[i] = number(r[key])
months = sorted(all_months)
if len(months) < 12 or len(by) < 100:
    sys.exit("WHO file looks incomplete; keeping the old data")

try:
    owid = read_owid()
except Exception as error:  # cases and deaths should still update
    print("::warning::Our World in Data unavailable:", error)
    owid = {}

countries, world_c, world_d = {}, [0] * len(months), [0] * len(months)
for code, info in by.items():
    prev, new = [0, 0], [[], []]
    for i, month in enumerate(months):
        entry = info["m"].get(month, [None, None])
        for k, total in enumerate((world_c, world_d)):
            value = prev[k] if entry[k] is None else entry[k]
            new[k].append(value - prev[k])
            total[i] += value - prev[k]
            prev[k] = value
    old = base["c"].get(code, {})
    countries[code] = {"n": old.get("n", info["n"]),
                       "p": owid.get(code, {}).get("p") or old.get("p"),
                       "v": vaccinated(code, months, owid, old.get("v")),
                       "c": new[0], "d": new[1]}

world = {"c": world_c, "d": world_d,
         "p": owid.get("", {}).get("p") or base["world"]["p"],
         "v": vaccinated("", months, owid, base["world"]["v"])}
result = {"updated": datetime.date.today().isoformat(), "months": months, "world": world, "c": countries}
(here / "data.json").write_text(json.dumps(result, separators=(",", ":")))
print("data.json updated through", months[-1])
