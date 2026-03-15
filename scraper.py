# scraper.py
import os
import time
import re
from datetime import datetime
import pandas as pd
import requests
from bs4 import BeautifulSoup
from google.colab import drive

# 1. Mount Google Drive
drive.mount('/content/drive')

# 2. Define Roles
roles = [
    "data analyst",
    "data scientist",
    "machine learning engineer",
    "ml intern",
    "analytics intern"
]

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# --- THE SMART EXPERIENCE FILTER ---
def is_experience_trap(description_text):
    text = description_text.lower()
    matches = re.finditer(r'(\d+)\s*(?:\+|-|to|–)?\s*(\d+)?\s*(?:years?|yrs?)', text)
    
    for match in matches:
        num1 = int(match.group(1))
        num2 = int(match.group(2)) if match.group(2) else num1
        if num1 >= 2 or num2 >= 2:
            return True 
            
    if "minimum two years" in text or "minimum three years" in text:
        return True
    return False 
# -----------------------------------

# --- TWO SEPARATE FILES ---
file_path_easy = "/content/drive/MyDrive/easy_apply_jobs.csv"
file_path_regular = "/content/drive/MyDrive/regular_apply_jobs.csv"

existing_links = set()

for path in [file_path_easy, file_path_regular]:
    if os.path.exists(path):
        existing_df = pd.read_csv(path)
        if 'Link' in existing_df.columns:
            valid_links = existing_df['Link'].dropna().tolist()
            existing_links.update([link for link in valid_links if "---" not in link])

if len(existing_links) > 0:
    print(f"Loaded {len(existing_links)} past jobs from Drive. Will ignore these today.\n")

# -------------------------------------------------

easy_jobs = []
regular_jobs = []

print("Starting Future-Proof Job Search...\n")

for role in roles:
    print(f"🔍 Searching for: {role}...")
    
    search_query = role.replace(' ', '%20')
    url = f"https://www.linkedin.com/jobs/search/?keywords={search_query}&location=India&f_E=1%2C2"
    
    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.text, "html.parser")
    job_cards = soup.find_all("div", class_="base-card")
    
    for job in job_cards:
        link_tag = job.find("a", class_="base-card__full-link")
        
        if link_tag:
            job_link = link_tag.get("href").split('?')[0]
            
            if job_link in existing_links:
                continue 
            
            title_tag = job.find("h3", class_="base-search-card__title")
            company_tag = job.find("h4", class_="base-search-card__subtitle")
            
            if title_tag:
                job_title = title_tag.text.strip()
                company = company_tag.text.strip() if company_tag else "Unknown"

                try:
                    time.sleep(3) 
                    
                    desc_response = requests.get(job_link, headers=headers)
                    desc_soup = BeautifulSoup(desc_response.text, "html.parser")
                    desc_box = desc_soup.find("div", class_="show-more-less-html__markup")
                    
                    if desc_box:
                        if is_experience_trap(desc_box.text):
                            continue 
                    
                    # Check for Easy Apply
                    is_easy = False
                    if "easy apply" in job.text.lower() or "easy apply" in desc_soup.text.lower():
                        is_easy = True
                    
                    job_data = {
                        "Date": datetime.today().strftime("%Y-%m-%d"),
                        "Role": role,
                        "Company": company,
                        "Title": job_title,
                        "Link": job_link,
                        "Applied?": "FALSE"  
                    }

                    if is_easy:
                        print(f"  ⚡ EASY APPLY: {job_title} at {company}")
                        easy_jobs.append(job_data)
                    else:
                        print(f"  🏢 REGULAR: {job_title} at {company}")
                        regular_jobs.append(job_data)
                    
                    existing_links.add(job_link)
                    
                except Exception as e:
                    pass

# --- SMART MERGE SAVE SYSTEM ---
today_str = datetime.today().strftime("%d %b %Y")
separator_blank = {"Date": "", "Role": "", "Company": "", "Title": "", "Link": "", "Applied?": ""}
separator_date = {
    "Date": "-----------", "Role": "------------", "Company": "------------", 
    "Title": f"⬇️ NEW JOBS FOR {today_str} ⬇️", "Link": "----------------------", "Applied?": "-------"
}

def smart_save(new_jobs_list, file_path):
    final_list = [separator_blank, separator_date] + new_jobs_list
    df_new = pd.DataFrame(final_list)
    
    if os.path.exists(file_path):
        df_old = pd.read_csv(file_path)
        df_combined = pd.concat([df_old, df_new], ignore_index=True)
        df_combined.to_csv(file_path, index=False)
    else:
        df_new.to_csv(file_path, index=False)

if len(easy_jobs) > 0:
    smart_save(easy_jobs, file_path_easy)
    print(f"\n⚡ Saved {len(easy_jobs)} NEW Easy Apply jobs to easy_apply_jobs.csv!")

if len(regular_jobs) > 0:
    smart_save(regular_jobs, file_path_regular)
    print(f"🏢 Saved {len(regular_jobs)} NEW Regular jobs to regular_apply_jobs.csv!")

if len(easy_jobs) == 0 and len(regular_jobs) == 0:
    print("\n🤷‍♂️ No new valid fresher jobs posted today.")
