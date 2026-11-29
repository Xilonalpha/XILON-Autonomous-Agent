import os
import urllib.parse
import requests
import tweepy
from dotenv import load_dotenv
from crewai import Agent, Task, Crew, Process, LLM
from crewai.tools import tool

load_dotenv()

# --- CONFIGURARE CREIER AI GRATUIT (GOOGLE GEMINI FREE TIER) ---
free_llm = LLM(
    model="gemini/gemini-2.5-flash",
    api_key=os.getenv("GEMINI_API_KEY")
)

# --- 1. UNELTE DE DATE REALE (100% GRATUITE) ---

@tool("Fetch Recent Earthquakes USGS")
def get_usgs_earthquakes() -> str:
    """Preia cutremurele recente (magnitudine > 4.5) din ultimele 24h de la USGS."""
    url = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson"
    try:
        res = requests.get(url, timeout=10).json()
        features = res.get("features", [])[:3]
        if not features:
            return "Niciun cutremur major în ultimele 24h."
        return "\n".join([f"- M{f['properties']['mag']} în {f['properties']['place']}" for f in features])
    except Exception as e:
        return f"Eroare USGS: {e}"

@tool("Fetch Near Earth Asteroids NASA")
def get_nasa_asteroids() -> str:
    """Preia asteroizii care trec azi pe lângă Pământ folosind NASA NeoWs API."""
    api_key = os.getenv("NASA_API_KEY", "DEMO_KEY")
    url = f"https://api.nasa.gov/neo/rest/v1/feed/today?detailed=false&api_key={api_key}"
    try:
        res = requests.get(url, timeout=10).json()
        count = res.get("element_count", 0)
        neos = res.get("near_earth_objects", {})
        lista = []
        for date_key in neos:
            for ast in neos[date_key][:3]:
                name = ast.get("name")
                haz = "PERICULOS" if ast.get("is_potentially_hazardous_asteroid") else "Sigur"
                dist = float(ast["close_approach_data"][0]["miss_distance"]["kilometers"])
                lista.append(f"- Asteroid {name} ({haz}) la {dist:,.0f} km distanță")
        return f"Total asteroizi azi: {count}\n" + "\n".join(lista)
    except Exception as e:
        return f"Eroare NASA: {e}"

@tool("Search Reddit Opportunities")
def search_reddit_leads() -> str:
    """Caută postări recente pe Reddit unde utilizatorii cer recomandări relevante."""
    queries = ["starlink tracker app", "osint dashboard app", "sci fi tower defense android"]
    headers = {"User-Agent": "XilonDevGrowthBot/1.0"}
    leads = []
    for q in queries:
        url = f"https://www.reddit.com/search.json?q={urllib.parse.quote(q)}&sort=new&limit=2"
        try:
            res = requests.get(url, headers=headers, timeout=10).json()
            for p in res.get("data", {}).get("children", []):
                d = p["data"]
                leads.append(f"[{q}] r/{d['subreddit']}: {d['title']} -> https://www.reddit.com{d['permalink']}")
        except Exception:
            continue
    return "\n".join(leads) if leads else "Nicio postare nouă relevantă."

# --- 2. DEFINIREA AGENȚILOR (RULEAZĂ PE GEMINI GRATUIT) ---

scout_agent = Agent(
    role="Data & Community Scout",
    goal="Colectează evenimente reale NASA/USGS și oportunități pe Reddit.",
    backstory="Analist de date al studioului XilonDev. Caută doar fapte reale.",
    tools=[get_usgs_earthquakes, get_nasa_asteroids, search_reddit_leads],
    llm=free_llm,
    verbose=True
)

growth_agent = Agent(
    role="Autonomous Social Media & Visual Director",
    goal="Scrie postări scurte cu impact maxim, prompturi vizuale și rapoarte interne.",
    backstory=(
        "Administrezi canalele oficiale XilonDev:\n"
        "- SkyMond (Starlink, Marte, Asteroizi): https://play.google.com/store/apps/details?id=com.skymond.space.engine\n"
        "- World OS (Cutremure, OSINT, Monitorizare Globală): https://play.google.com/store/apps/details?id=com.worldos.intelligence\n"
        "- Memristori (Joc Sci-Fi Tower Defense): https://play.google.com/store/apps/details?id=com.biomemristor.defense\n"
        "Scrii în engleză, profesionist, captivant, fără spam."
    ),
    llm=free_llm,
    verbose=True
)

# --- 3. SARCINI SEPARATE ---

task_cercetare = Task(
    description="Verifică cutremurele USGS, asteroizii NASA de azi și postările noi pe Reddit.",
    expected_output="Rezumatul datelor reale găsite azi + link-urile Reddit.",
    agent=scout_agent
)

task_postare_publica = Task(
    description=(
        "Scrie UN SINGUR tweet/postare publică (strict sub 250 de caractere, incluzând link-ul complet Google Play și 2 hashtag-uri) "
        "despre cel mai interesant eveniment real găsit azi (asteroid NASA sau cutremur USGS), "
        "invitând cititorii să îl urmărească live pe SkyMond sau World OS. "
        "Returnează DOAR textul exact al postării, fără ghilimele sau explicații."
    ),
    expected_output="Textul brut al postării publice, sub 250 caractere.",
    agent=growth_agent
)

task_prompt_imagine = Task(
    description=(
        "Scrie un prompt vizual scurt în engleză (maxim 20 de cuvinte) care să ilustreze "
        "postarea publică creată anterior. Stil futuristic, radar satelitar sci-fi, fără text sau litere."
    ),
    expected_output="Promptul vizual scurt.",
    agent=growth_agent
)

task_raport_privat = Task(
    description=(
        "Pregătește un mesaj privat pentru fondatorul XilonDev care să conțină:\n"
        "1. O idee de video scurt (TikTok/Shorts) pentru una dintre cele 3 aplicații (inclusiv Memristori).\n"
        "2. Link-urile Reddit găsite azi + comentariile sugerate pentru fiecare."
    ),
    expected_output="Raport scurt gata de citit pe telefon.",
    agent=growth_agent
)

# --- 4. GENERARE IMAGINE 100% GRATUITĂ (POLLINATIONS AI + BACKUP NASA APOD) ---

def generate_free_image(prompt: str, output_path: str = "post_image.png") -> str | None:
    try:
        encoded_prompt = urllib.parse.quote(prompt)
        url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=1024&nologo=true"
        res = requests.get(url, timeout=30)
        if res.status_code == 200 and len(res.content) > 5000:
            with open(output_path, "wb") as f:
                f.write(res.content)
            return output_path
    except Exception as e:
        print(f"⚠️ Pollinations indisponibil, încerc NASA APOD: {e}")

    try:
        api_key = os.getenv("NASA_API_KEY", "DEMO_KEY")
        apod_res = requests.get(f"https://api.nasa.gov/planetary/apod?api_key={api_key}", timeout=10).json()
        if apod_res.get("media_type") == "image" and apod_res.get("url"):
            img_data = requests.get(apod_res["url"], timeout=15).content
            with open(output_path, "wb") as f:
                f.write(img_data)
            return output_path
    except Exception as e:
        print(f"❌ Eroare backup NASA APOD: {e}")

    return None

# --- 5. PUBLICARE AUTOMATĂ PE X ȘI TELEGRAM ---

def post_to_x(text: str, image_path: str | None = None) -> str:
    api_key = os.getenv("X_API_KEY")
    api_secret = os.getenv("X_API_SECRET")
    access_token = os.getenv("X_ACCESS_TOKEN")
    access_secret = os.getenv("X_ACCESS_SECRET")
    
    if not all([api_key, api_secret, access_token, access_secret]):
        return "⚠️ Cheile API pentru X (Twitter) lipsesc."
    
    try:
        client_v2 = tweepy.Client(
            consumer_key=api_key,
            consumer_secret=api_secret,
            access_token=access_token,
            access_token_secret=access_secret
        )
        
        media_ids = None
        if image_path and os.path.exists(image_path):
            auth_v1 = tweepy.OAuth1UserHandler(api_key, api_secret, access_token, access_secret)
            api_v1 = tweepy.API(auth_v1)
            media = api_v1.media_upload(filename=image_path)
            media_ids = [media.media_id]

        tweet_text = text.strip()[:280]
        response = client_v2.create_tweet(text=tweet_text, media_ids=media_ids)
        return f"✅ Publicat pe X! ID Tweet: {response.data['id']}"
    except Exception as e:
        return f"❌ Eroare publicare X: {e}"

def send_telegram_photo_or_text(chat_id: str, text: str, image_path: str | None = None) -> bool:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token or not chat_id:
        return False
    
    if image_path and os.path.exists(image_path):
        url = f"https://api.telegram.org/bot{token}/sendPhoto"
        with open(image_path, "rb") as img:
            res = requests.post(url, data={"chat_id": chat_id, "caption": text[:1024]}, files={"photo": img})
        return res.status_code == 200
    else:
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        for i in range(0, len(text), 4000):
            res = requests.post(url, data={"chat_id": chat_id, "text": text[i:i+4000]})
            if res.status_code != 200:
                return False
        return True

if __name__ == "__main__":
    crew = Crew(
        agents=[scout_agent, growth_agent],
        tasks=[task_cercetare, task_postare_publica, task_prompt_imagine, task_raport_privat],
        process=Process.sequential
    )
    
    crew.kickoff()
    
    postare_publica = str(task_postare_publica.output).strip()
    prompt_imagine = str(task_prompt_imagine.output).strip()
    raport_privat = str(task_raport_privat.output).strip()
    
    cale_imagine = generate_free_image(prompt_imagine)
    status_img = "✅ Imagine generată gratuit!" if cale_imagine else "⚠️ Postare doar text."
    
    status_x = post_to_x(postare_publica, cale_imagine)
    
    canal_public = os.getenv("TELEGRAM_PUBLIC_CHANNEL")
    status_tg_public = "⚠️ Canal public neconfigurat."
    if canal_public:
        ok = send_telegram_photo_or_text(canal_public, postare_publica, cale_imagine)
        status_tg_public = "✅ Publicat pe Canalul Telegram!" if ok else "❌ Eroare Canal Telegram."
    
    admin_id = os.getenv("TELEGRAM_CHAT_ID")
    mesaj_admin = (
        f"🤖 RAPORT XILONDEV (COST ZERO)\n\n"
        f"{status_img}\n"
        f"{status_x}\n"
        f"{status_tg_public}\n\n"
        f"📢 CE S-A POSTAT PUBLIC:\n{postare_publica}\n\n"
        f"📋 SARCINI PENTRU TINE (REDDIT & VIDEO):\n{raport_privat}"
    )
    send_telegram_photo_or_text(admin_id, mesaj_admin, cale_imagine)
