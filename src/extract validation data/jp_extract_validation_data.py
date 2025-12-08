from bs4 import BeautifulSoup
import requests
import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from src.utils.paths import VALIDATION_DATA_DIR


path_1 = "https://www.customs.go.jp/english/tariff/2025_04_01/data/e_61.htm"

path_2 = "https://www.customs.go.jp/english/tariff/2025_04_01/data/e_62.htm"


path_3 = "https://www.customs.go.jp/english/tariff/2025_04_01/data/e_64.htm"

path_4 = "https://www.customs.go.jp/english/tariff/2025_04_01/data/e_65.htm"


#save all the df in one

lst = [path_1, path_2, path_3, path_4]

all_dfs = []

for url in lst:
    response = requests.get(url)
    soup = BeautifulSoup(response.content, "html.parser")
    
    # Deine Extraktions-Logik
    tables = soup.find_all("table")
    table = tables[4]
    
    data = []
    for row in table.find_all("tr"):
        cols = row.find_all(["td", "th"])
        cols_text = [col.get_text(strip=True) for col in cols[:3]]
        if cols_text:
            data.append(cols_text)
    
    df = pd.DataFrame(data[1:], columns=data[0])  # Header aus erster Zeile

    #rename the columns
    df.columns = ["Code1", "Code2", "Description"]

    #replace "" with na so that ffill wil work
    df["Code1"] = df["Code1"].replace("", pd.NA)

    #fill up first column
    df["Code1"] = df["Code1"].ffill()

    #code2 clean up replace "" with na
    df["Code2"] = df["Code2"].replace("", pd.NA)

    #merge the code together
    def merge_codes(row):
        code1 = str(row["Code1"]) if pd.notna(row["Code1"]) else ""
        code2 = str(row["Code2"]) if pd.notna(row["Code2"]) else ""

        #if code empty or only

        if not code2 or code2 == "nan" :
            return code1
        else:
            return f"{code1}.{code2}"
        
    df["HS_Code"] = df.apply(merge_codes, axis=1)

    #only keep hscodes and description

    df = df[["HS_Code", "Description"]]



    all_dfs.append(df)



final_df = pd.concat(all_dfs, ignore_index=True)

#delete duplicates

final_df = final_df.drop_duplicates(subset=["HS_Code"], keep="first")

final_df.to_excel(VALIDATION_DATA_DIR / "jp_validation.xlsx", index=False)

print(final_df)
