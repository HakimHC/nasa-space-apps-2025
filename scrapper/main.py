import requests
import os
import time
import csv
from playwright.sync_api import sync_playwright


with open("SB_publication_PMC.csv", "r", newline="") as file:
    reader = csv.reader(file)
    rows = list(reader)


i = 0
length = len(rows)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    while i < length:
        url = rows[i][1]
        document_id = [x for x in url.split("/") if x][-1]
        print(f'Document ID: {document_id} ({i}/{length - 1})', end='')
        page.goto(f'{url}/pdf', wait_until='domcontentloaded', timeout=60000)
        response = page.request.get(page.url)
        if response.status == 200:
            content = response.body()
            save_path = os.path.join(os.getcwd(), f'data/{document_id}.pdf')
            with open(save_path, 'wb') as f:
                f.write(content)
            print("(OK)")
        elif response.status == 429:
            time.sleep(2)
            continue
        else:
            print("(ERROR)")
        i += 1
        time.sleep(1)

    browser.close()