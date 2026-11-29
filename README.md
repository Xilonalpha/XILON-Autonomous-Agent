# XILON Autonomous Agent

Baza originală CrewAI este păstrată în agent_xilon.py. Workflow-ul legacy nu publică automat.

## Core v0.2
SQLite, coadă de sarcini, deduplicare Telegram, recuperare explicită, clasificare Gemini și conectoare read-only Gmail/GitHub.
Rulează pe un host persistent, un singur worker: pip install -r requirements-core.txt; python -m xilon.worker.
Configurează prin variabile de mediu GEMINI_API_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID (ID privat al proprietarului), XILON_GITHUB_TOKEN, XILON_REPOSITORIES (listă separată prin virgule), XILON_GMAIL_CREDENTIALS (JSON OAuth autorizat read-only). XILON_DB trebuie să indice un volum persistent.
Nu publica tokenuri. Nu rula workerul simultan cu alt consumator Telegram.
Gmail returnează notificări candidate, nu confirmă autenticitatea sau starea actuală Play Console. GitHub returnează ultimele execuții CI. Nu există încă modificări autonome, publicare sau remedieri. Rezultatele lungi Telegram sunt trunchiate; starea completă rămâne în SQLite. Livrarea Telegram nu este garantată după o întrerupere.

## v0.3
Inventar GitHub read-only, filtrarea execuțiilor CI eșuate, clasificare preliminară a notificărilor și listarea abonamentelor Android Publisher. Configurează XILON_PACKAGES (allowlist separată prin virgule) și XILON_PLAY_CREDENTIALS (JSON service account cu permisiuni minime). Nu există încă upload AAB sau editare. Clasificarea Gmail folosește doar fragmentul disponibil și poate rata detalii. Nu este o verificare a stării Play Console.

## v0.4
Citire fișiere GitHub autorizate, diagnostic al joburilor CI după run ID și propuneri Gemini de corecții pentru un fișier. Propunerile rămân în SQLite, nu sunt aplicate. Codul autorizat este transmis către Gemini la cererea de remediere; nu folosi pe fișiere confidențiale. Filtrarea numelor sensibile nu garantează detectarea secretelor din conținut. Nu sunt executate teste Android de către agent.

## v0.5
Proprietarul poate folosi /apply ID pentru a transforma o propunere salvată într-un commit pe ramură separată și draft PR. Limitat la Kotlin/Java sub app/src sau src. Necesită token GitHub cu Contents și Pull requests write. Verifică SHA înainte de editare. Comanda naturală pull_status poate citi check runs. Nu există auto-merge sau auto-release. Eșecurile parțiale pot lăsa o ramură; inspectează manual înainte de retry. CI nu este declanșat explicit; depinde de workflow-ul proiectului țintă.
