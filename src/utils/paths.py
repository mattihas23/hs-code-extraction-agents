from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


#Standard directories


CONFIG_DIR = ROOT / "config"

DATA_DIR = ROOT / "data"

BIN_DIR = ROOT / "bin"

EVAL_DIR = DATA_DIR / "eval"

VALIDATION_DATA_DIR = DATA_DIR / "validation"




#Individual files

ENV_FILE = ROOT / ".env"



#starting urls for different countries

SWISS_URL = "https://www.bazg.admin.ch/bazg/de/home/dokumentation/richtlinien/d4-entscheide-ueber-warentarifierungen.html"

CANADA_URL = "https://www.cbsa-asfc.gc.ca/trade-commerce/tariff-tarif/2024/menu-eng.html"

USA_URL = "https://hts.usitc.gov/"

JAPAN_URL = "https://www.customs.go.jp/english/tariff/index.htm"

AUSTRALIA_URL = "https://www.abs.gov.au/statistics/classifications/australian-harmonized-export-commodity-classification-ahecc/latest-release?utm_source=chatgpt.com"

EU_URL = "https://eur-lex.europa.eu/eli/reg_impl/2024/2522/oj"

#download dir 

DOWNLOAD_DIR = Path.home()/ "Downloads"



#langsmith tracking projects

LS_JAPAN = "japan-tariff-scraper"

LS_EU = "eu-agent"

LS_CANADA = "canada_agent"