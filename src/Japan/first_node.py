

url = "https://www.customs.go.jp/english/tariff/index.htm"



from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from dotenv import load_dotenv
import os
import time
import anthropic
from datetime import datetime
import pandas as pd
import polars as pl
from pathlib import Path


BASEPATH = Path(__file__).resolve().parent
jp_excel = BASEPATH / "jp_customs.xlsx"
#load dotenv
load_dotenv(dotenv_path="../../.env")



# download webdriver via https://storage.googleapis.com/chrome-for-testing-public/140.0.7339.207/win64/chromedriver-win64.zip
def scrape_website(website):
    print("Launching chrome browser...")

    chrome_driver_path = "../chromedriver.exe"
    options = webdriver.ChromeOptions()
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)




    try:
        driver.get(website)
        print("Page loaded ...")
        html = driver.page_source
        time.sleep(10)


        return driver, html
    except Exception as e:
        print(f"Couldnt open the page ther was an exception {e}")
        driver.quit()
        raise



def extract_tariff_link(html_content):
    """
    Uses Ai to extract the newest link 
    """

    print("Extract tariff link with AI...")

    current_year = datetime.now().year

    api_key = os.environ.get("ANTHROPIC_API_KEY")

    if not api_key:
        raise ValueError("Anthropic key not found!")
    
    client = anthropic.Anthropic(api_key=api_key)

    message = client.messages.create(
        model = "claude-3-5-haiku-20241022",
        max_tokens=500,
        messages=[
            {
                "role":"user",
                 "content": f"""You are analyzing HTML from the Japan Customs Tariff website (www.customs.go.jp/english/tariff/).

Current date: Year {current_year}

TASK:
1. Look for all <a> tags with href attributes that contain dates (years and months)
2. Find the MOST RECENT link - the one with the latest year AND month
3. The links follow patterns like: /english/tariff/2025_04_01/index.htm or /english/tariff/2025_01_01/index.htm
4. Return ONLY the complete URL starting with https://www.customs.go.jp

EXAMPLE:
If you see:
- /english/tariff/2025_04_01/index.htm (April 1, 2025) <- This is the newest!
- /english/tariff/2025_01_01/index.htm (January 1, 2025)
- /english/tariff/2024_04_01/index.htm (April 1, 2024)

You should return: https://www.customs.go.jp/english/tariff/2025_04_01/index.htm

IMPORTANT: Return ONLY the URL, nothing else. No explanations.

HTML Content:
{html_content[:10000]}

URL:"""
                
            }
        ]
    )
    url = message.content[0].text.strip()
    print(f"AI found the link of the latest year: {url}")
    return url



def open_link_with_selenium(url, driver=None):
    """
    opens the link with selenium
    """

    print("Opens the new link")
    print(f"URL: {url}")

        # Falls kein Driver übergeben wurde, erstelle einen neuen
    if driver is None:
        print("Starte neuen Chrome Browser...")
        options = webdriver.ChromeOptions()
        driver = webdriver.Chrome(
            service=Service(ChromeDriverManager().install()), 
            options=options
        )

    try:
        driver.get(url)
        time.sleep(5)

        html_content = driver.page_source

        return driver, html_content
    

    except Exception as e:
        print(f"An Error occured while opening the link: {e}")
        raise

def extract_tables(url, driver=None):
    """
    opens new_page with tariff code
    
    """
    try:
        driver.get(url)
        time.sleep(5)

        #get html
        html = driver.page_source

        #extract all the tables
        tables = pd.read_html(html)

        return driver, tables
    except Exception as e:
        print(f"there is an exception: {e}")
        raise


def main():
    try:
        #node1
        driver, html = scrape_website(url)
        print(f"this is the html to analyse: {html}")
        #node2
        link = extract_tariff_link(html)
        #node3
        driver, tariff_html = open_link_with_selenium(link,driver)
        #node4 
        print(f"this is the html : {tariff_html}")

        #node5
        driver, tables = extract_tables(tariff_html)
        print(f"these are the tables: {tables}")

           # OPTION 1: Alle Tabellen in EINEM Excel mit verschiedenen Sheets
        with pd.ExcelWriter(jp_excel, engine='openpyxl') as writer:
            for i, table in enumerate(tables, 1):
                table.to_excel(writer, sheet_name=f'Table_{i}', index=False)
        print(f"✓ Saved {len(tables)} tables to tariff_tables.xlsx")

    except Exception as e:
        print(f"error in the main: {e}")
    finally:
        driver.quit()


if __name__ == "__main__":
    main()