import requests
from pprint import pprint as pp

EMAIL = "yourname@babson.edu"
HEADERS = {"User-Agent": "Mozilla/5.0 (OIM3600 student; " + EMAIL + ")"}

url = "https://date.nager.at/api/v3/PublicHolidays/2026/US"

url = "https://date.nager.at/api/v3/AvailableCountries/?utm_source=chatgpt.com"
r = requests.get(url, headers=HEADERS, timeout=20)
print(r.status_code)        # should be 200
d = r.json()
print(type(d))              # dict or list?
pp(len(d))    
for data in d:
    print(data['name'])             # look at ONE item before going further