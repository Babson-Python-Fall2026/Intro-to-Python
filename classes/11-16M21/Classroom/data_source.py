"""
Check every example in free-data-sources.html.

Install first (terminal):
    pip install requests wbgapi sodapy geopy holidays pokebase wikipedia-api nba_api pycountry

Run (terminal):
    python check_data_sources.py

PASS = request worked AND the page's "Data is in" path found the data.
FAIL = something broke; the line shows the error.
SKIP = API key environment variable not set, or library not installed.
"""

import os
import time
import requests

EMAIL = "user@babson.edu"
HEADERS = {"User-Agent": f"Mozilla/5.0 (OIM3600 student; {EMAIL})"}
TIMEOUT = 20

results = []   # (status, section, name, detail)


def report(status, section, name, detail):
    detail = str(detail).replace("\n", " ")[:90]
    results.append((status, section, name, detail))
    print(f"{status:5} {section:4} {name:28} {detail}")


def run_get(section, name, url, extract, extra_headers=None):
    headers = dict(HEADERS)
    if extra_headers:
        headers.update(extra_headers)
    try:
        r = requests.get(url, headers=headers, timeout=TIMEOUT)
        if r.status_code != 200:
            raise RuntimeError(f"HTTP {r.status_code}: {r.text[:120]}")
        data = r.json()
    except Exception as e:
        report("FAIL", section, name, e)
        return
    try:
        report("PASS", section, name, extract(data))
    except Exception as e:
        shape = list(data.keys())[:8] if isinstance(data, dict) else f"list of {len(data)}"
        report("FAIL", section, name, f"path failed ({type(e).__name__}: {e}); top level = {shape}")


# ---------------------------------------------------------------- section 1: GET, no key
GET_TESTS = [
    ("Open-Meteo current",
     "https://api.open-meteo.com/v1/forecast?latitude=42.36&longitude=-71.06&current=temperature_2m,wind_speed_10m&temperature_unit=fahrenheit",
     lambda d: d["current"]["temperature_2m"]),
    ("Open-Meteo Boston 16-day",
     "https://api.open-meteo.com/v1/forecast?latitude=42.36&longitude=-71.06"
     "&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max"
     "&temperature_unit=fahrenheit&timezone=America/New_York&forecast_days=16",
     lambda d: f'{len(d["daily"]["time"])} days, first max {d["daily"]["temperature_2m_max"][0]}'),
    ("USGS earthquakes",
     "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson",
     lambda d: (d["features"][0]["properties"]["mag"], d["features"][0]["properties"]["place"])),
    ("World Bank",
     "https://api.worldbank.org/v2/country/USA;BRA/indicator/SP.POP.TOTL?format=json&date=2015:2019",
     lambda d: (d[1][0]["country"]["value"], d[1][0]["date"], d[1][0]["value"])),
    ("SEC EDGAR",
     "https://data.sec.gov/submissions/CIK0000320193.json",
     lambda d: (d["filings"]["recent"]["form"][0], d["filings"]["recent"]["filingDate"][0])),
    ("US Treasury",
     "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/debt_to_penny?sort=-record_date&page[size]=5",
     lambda d: (d["data"][0]["record_date"], d["data"][0]["tot_pub_debt_out_amt"])),
    ("openFDA",
     "https://api.fda.gov/drug/event.json?limit=5",
     lambda d: f'{len(d["results"])} reports'),
    ("PubChem",
     "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/caffeine/property/MolecularWeight,MolecularFormula/JSON",
     lambda d: d["PropertyTable"]["Properties"][0]),
    ("NYC Open Data 311",
     "https://data.cityofnewyork.us/resource/erm2-nwe9.json?$limit=5",
     lambda d: (d[0]["complaint_type"], d[0]["created_date"])),
    ("MBTA predictions",
     "https://api-v3.mbta.com/predictions?filter[stop]=place-sstat",
     lambda d: d["data"][0]["attributes"]["departure_time"] if d["data"] else "(none right now; structure OK)"),
    ("Bluebikes",
     "https://gbfs.bluebikes.com/gbfs/en/station_status.json",
     lambda d: d["data"]["stations"][0]["num_bikes_available"]),
    ("Nominatim",
     "https://nominatim.openstreetmap.org/search?q=Babson+College&format=json",
     lambda d: (d[0]["lat"], d[0]["lon"])),
    ("Nager.Date holidays",
     "https://date.nager.at/api/v3/PublicHolidays/2026/US",
     lambda d: (d[0]["date"], d[0]["name"])),
    ("PokeAPI",
     "https://pokeapi.co/api/v2/pokemon/pikachu",
     lambda d: (d["height"], len(d["types"]))),
    ("Open Library",
     "https://openlibrary.org/search.json?q=the+hobbit",
     lambda d: (d["docs"][0]["title"], d["docs"][0]["author_name"])),
    ("The Met",
     "https://collectionapi.metmuseum.org/public/collection/v1/objects/436535",
     lambda d: (d["title"], d["artistDisplayName"], bool(d["primaryImage"]))),
    ("iTunes Search",
     "https://itunes.apple.com/search?term=taylor+swift&entity=album",
     lambda d: d["results"][0]["collectionName"]),
    ("TVmaze",
     "https://api.tvmaze.com/search/shows?q=the+office",
     lambda d: (d[0]["show"]["name"], d[0]["show"]["rating"])),
    ("TheMealDB",
     "https://www.themealdb.com/api/json/v1/1/search.php?s=Arrabiata",
     lambda d: (d["meals"][0]["strMeal"], len(d["meals"][0]["strInstructions"]))),
    ("Open Food Facts",
     "https://world.openfoodfacts.org/api/v2/product/737628064502.json",
     lambda d: (d["product"]["product_name"], len(d["product"]["nutriments"]))),
    ("Jolpica F1",
     "https://api.jolpi.ca/ergast/f1/current/last/results.json",
     lambda d: d["MRData"]["RaceTable"]["Races"][0]["Results"][0]["Driver"]["familyName"]),
    ("Wikipedia summary",
     "https://en.wikipedia.org/api/rest_v1/page/summary/Babson_College",
     lambda d: d["extract"]),
    ("Hacker News item",
     "https://hacker-news.firebaseio.com/v0/item/8863.json",
     lambda d: (d["title"], d["score"])),
    ("Hugging Face rows",
     "https://datasets-server.huggingface.co/rows?dataset=stanfordnlp/imdb&config=plain_text&split=train&offset=0&length=5",
     lambda d: (len(d["rows"]), d["rows"][0]["row"]["label"], d["rows"][0]["row"]["text"][:30])),
    ("Crossref",
     "https://api.crossref.org/works?query=computational+thinking&rows=5",
     lambda d: d["message"]["items"][0]["title"][0]),
    ("Nobel Prize",
     "https://api.nobelprize.org/2.1/laureates?limit=5",
     lambda d: d["laureates"][0]["knownName"]["en"]),
    ("Open Trivia DB",
     "https://opentdb.com/api.php?amount=10&category=18",
     lambda d: (d["results"][0]["question"], d["results"][0]["correct_answer"])),
    ("Dog CEO",
     "https://dog.ceo/api/breeds/list/all",
     lambda d: f'{len(d["message"])} breeds'),
]

print("\n=== Section 1: GET, no key ===")
for name, url, extract in GET_TESTS:
    run_get("§1", name, url, extract)
    time.sleep(1)   # Nominatim allows 1 request per second


# ---------------------------------------------------------------- section 2: libraries
def t_wbgapi():
    import wbgapi as wb
    rows = list(wb.data.fetch("SP.POP.TOTL", economy=["USA", "BRA"], time=range(2015, 2020)))
    return (rows[0]["economy"], rows[0]["time"], rows[0]["value"])

def t_sodapy():
    from sodapy import Socrata
    rows = Socrata("data.cityofnewyork.us", None).get("erm2-nwe9", limit=5)
    return rows[0]["complaint_type"]

def t_geopy():
    from geopy.geocoders import Nominatim
    loc = Nominatim(user_agent=f"OIM3600 {EMAIL}").geocode("Babson College")
    return (loc.latitude, loc.longitude)

def t_holidays():
    import holidays
    us = holidays.US(years=2026)
    day, name = next(iter(us.items()))
    return (len(us), day, name)

def t_pokebase():
    import pokebase as pb
    pika = pb.pokemon("pikachu")
    return (pika.height, len(pika.types))

def t_wikipediaapi():
    import wikipediaapi
    wiki = wikipediaapi.Wikipedia(user_agent=f"OIM3600 {EMAIL}", language="en")
    return wiki.page("Babson_College").summary

def t_nba_api():
    from nba_api.stats.static import players
    found = players.find_players_by_full_name("LeBron James")
    return (found[0]["id"], found[0]["full_name"], found[0]["is_active"])

def t_pycountry():
    import pycountry
    peru = pycountry.countries.get(alpha_2="PE")
    return (peru.name, peru.alpha_3)


LIB_TESTS = [
    ("wbgapi", "wbgapi", t_wbgapi),
    ("sodapy", "sodapy", t_sodapy),
    ("geopy", "geopy", t_geopy),
    ("holidays", "holidays", t_holidays),
    ("pokebase", "pokebase", t_pokebase),
    ("wikipedia-api", "wikipedia-api", t_wikipediaapi),
    ("nba_api", "nba_api", t_nba_api),
    ("pycountry", "pycountry", t_pycountry),
]

print("\n=== Section 2: libraries ===")
for name, pip_name, test in LIB_TESTS:
    try:
        report("PASS", "§2", name, test())
    except ImportError:
        report("SKIP", "§2", name, f"not installed: pip install {pip_name}")
    except Exception as e:
        report("FAIL", "§2", name, f"{type(e).__name__}: {e}")
    time.sleep(1)


# ---------------------------------------------------------------- section 3: GET with key
# (env var, name, url template using {key}, extractor, header name or None)
KEY_TESTS = [
    ("NASA_API_KEY", "NASA APOD",
     "https://api.nasa.gov/planetary/apod?api_key={key}",
     lambda d: d["title"], None),
    ("FRED_API_KEY", "FRED",
     "https://api.stlouisfed.org/fred/series/observations?series_id=UNRATE&api_key={key}&file_type=json",
     lambda d: (d["observations"][-1]["date"], d["observations"][-1]["value"]), None),
    ("ALPHAVANTAGE_API_KEY", "Alpha Vantage",
     "https://www.alphavantage.co/query?function=TIME_SERIES_DAILY&symbol=IBM&apikey={key}",
     lambda d: next(iter(d["Time Series (Daily)"].values()))["4. close"], None),
    ("COINGECKO_API_KEY", "CoinGecko",
     "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd",
     lambda d: d["bitcoin"]["usd"], "x-cg-demo-api-key"),
    ("CENSUS_API_KEY", "US Census",
     "https://api.census.gov/data/2022/acs/acs5?get=NAME,B01003_001E&for=state:*&key={key}",
     lambda d: (d[0], d[1]), None),
    ("DATA_GOV_API_KEY", "College Scorecard",
     "https://api.data.gov/ed/collegescorecard/v1/schools?school.name=Babson&fields=school.name,latest.student.size&api_key={key}",
     lambda d: (d["results"][0]["school.name"], d["results"][0]["latest.student.size"]), None),
    ("DATA_GOV_API_KEY", "Congress.gov",
     "https://api.congress.gov/v3/bill?api_key={key}&format=json",
     lambda d: d["bills"][0]["title"], None),
    ("DATA_GOV_API_KEY", "USDA FoodData Central",
     "https://api.nal.usda.gov/fdc/v1/foods/search?query=apple&api_key={key}",
     lambda d: (d["foods"][0]["description"], len(d["foods"][0]["foodNutrients"])), None),
    ("OPENWEATHER_API_KEY", "OpenWeatherMap",
     "https://api.openweathermap.org/data/2.5/weather?q=Boston&units=imperial&appid={key}",
     lambda d: (d["main"]["temp"], d["weather"][0]["description"]), None),
    ("TMDB_API_KEY", "TMDB",
     "https://api.themoviedb.org/3/search/movie?query=Dune&api_key={key}",
     lambda d: (d["results"][0]["title"], d["results"][0]["release_date"]), None),
    ("OMDB_API_KEY", "OMDb",
     "https://www.omdbapi.com/?t=Inception&apikey={key}",
     lambda d: (d["Title"], d["Year"], d["imdbRating"]), None),
    ("RAWG_API_KEY", "RAWG",
     "https://api.rawg.io/api/games?search=zelda&key={key}",
     lambda d: (d["results"][0]["name"], d["results"][0]["rating"]), None),
    ("LASTFM_API_KEY", "Last.fm",
     "https://ws.audioscrobbler.com/2.0/?method=artist.gettopalbums&artist=cher&api_key={key}&format=json",
     lambda d: (d["topalbums"]["album"][0]["name"], d["topalbums"]["album"][0]["playcount"]), None),
    ("BALLDONTLIE_API_KEY", "balldontlie",
     "https://api.balldontlie.io/v1/teams",
     lambda d: (d["data"][0]["full_name"], d["data"][0]["city"]), "Authorization"),
    ("NEWSAPI_KEY", "NewsAPI",
     "https://newsapi.org/v2/top-headlines?country=us&apiKey={key}",
     lambda d: (d["articles"][0]["title"], d["articles"][0]["source"]["name"]), None),
]

print("\n=== Section 3: GET with API key ===")
for env, name, url, extract, header in KEY_TESTS:
    key = os.environ.get(env)
    if key is None:
        report("SKIP", "§3", name, f"set {env} to test")
        continue
    extra = {header: key} if header else None
    run_get("§3", name, url.format(key=key), extract, extra)
    time.sleep(1)


# ---------------------------------------------------------------- summary
print("\n=== Summary ===")
for status in ("PASS", "FAIL", "SKIP"):
    print(f"{status}: {sum(1 for r in results if r[0] == status)}")
fails = [r for r in results if r[0] == "FAIL"]
if fails:
    print("\nFailures:")
    for _, section, name, detail in fails:
        print(f"  {section} {name}: {detail}")