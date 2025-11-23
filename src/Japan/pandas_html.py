import pandas as pd

# Extrahiere ALLE Tabellen von einer Seite
url = "https://www.customs.go.jp/english/tariff/2025_04_01/index.htm"
tables = pd.read_html(url)

print(f"Found {len(tables)} tables")

# Erste Tabelle anschauen
df = tables[0]
print(df.head())

# Alle Tabellen speichern
for i, table in enumerate(tables):
    table.to_excel(f"table_{i}.xlsx", index=False)
    print(f"✓ Saved table_{i}.xlsx")



