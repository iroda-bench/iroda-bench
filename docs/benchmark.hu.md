# Az IRODA benchmark futtatása

`IRODA / FUTTATÁSI ÚTMUTATÓ`

Készítsd elő a környezetet, futtasd a mintafeladatokat, és nézd meg a futtatási naplókat.

[English](benchmark.en.md) · [Projektáttekintés](../README.md)

## Telepítés és környezetellenőrzés

A parancsokat POSIX shellben, a projekt gyökerében futtasd. A benchmark Python 3.12-t igényel, amely SQLite 3.37-es vagy újabb verzióhoz kapcsolódik. Először telepítsd az uv-t. A CI az uv 0.7.12-es verzióját használja. A modellmód konténer nélkül fut. Az agentmódhoz futó Docker Engine vagy Docker Desktop és Docker Compose v2 kell. Az első telepítés Python-csomagokat tölt le, az első agentfutás pedig a Docker-image-et is megépíti. [uv telepítése](https://docs.astral.sh/uv/getting-started/installation/) · [Docker telepítése](https://docs.docker.com/get-docker/)

~~~sh
uv sync --locked
uv run --locked python -c 'import sqlite3, sys; print(sys.version.split()[0], sqlite3.sqlite_version)'
uv run --locked inspect list tasks benchmark.py
uv run --locked pytest -m 'not docker'
~~~

A feladatlista a `benchmark.py@model_benchmark` és a `benchmark.py@agent_benchmark` bejegyzéseket mutatja. A tesztparancs ellenőrzi a pontozást, és programozott modellválaszokkal, tényleges MCP-hívásokkal futtatja a modellmódot. Ehhez nem kell API-kulcs. A Dockeres ellenőrzéshez indítsd el a Dockert, majd futtasd:

~~~sh
docker info
docker compose version
uv run --locked pytest -m docker
~~~

A közzétett feladatokhoz a mellékelt `data/seed.db` fájlt használd. Az ellenőrzést és az újraépítést az [adatleírás](../ADATLEIRAS.md) ismerteti.

## Az első kiértékelés

A tesztelendő modell Inspect-azonosítóját a `--model` kapcsolóval add meg. Mindkét benchmarkmódban az Inspect kapcsolódik a modellhez a gazdagépről. Használhatsz helyi modellszervert, hosztolt modellt vagy átjárót. Ha a végpont hitelesítést igényel, állítsd be a gazdagép környezetében. [Az Inspect modellszolgáltatói](https://inspect.aisi.org.uk/providers)

| Szolgáltató | Inspect-modellazonosító | API-kulcs | Kiegészítő SDK-k |
| --- | --- | --- | --- |
| OpenAI | `openai/<modell>` | `OPENAI_API_KEY` | Az alaptelepítés része |
| Anthropic | `anthropic/<modell>` | `ANTHROPIC_API_KEY` | Az `uv run` kapcsolóihoz add hozzá a `--extra providers` opciót |
| Google Gemini | `google/<modell>` | `GOOGLE_API_KEY` | Az `uv run` kapcsolóihoz add hozzá a `--extra providers` opciót |
| OpenRouter | `openrouter/<gyártó>/<modell>` | `OPENROUTER_API_KEY` | Az alaptelepítés része |
| Hugging Face Inference Providers | `hf-inference-providers/<szervezet>/<modell>` | `HF_TOKEN` | Az alaptelepítés része |
| Azure OpenAI | `openai/azure/<telepítés>` | `AZURE_OPENAI_API_KEY` és `AZURE_OPENAI_ENDPOINT` | Az alaptelepítés része |
| Azure AI Foundry | `azureai/<modell>` | `AZUREAI_API_KEY` és `AZUREAI_BASE_URL` | Az `uv run` kapcsolóihoz add hozzá a `--extra providers` opciót |
| Mistral | `mistral/<modell>` | `MISTRAL_API_KEY` | Az `uv run` kapcsolóihoz add hozzá a `--extra providers` opciót |
| xAI | `grok/<modell>` | `XAI_API_KEY` | Az `uv run` kapcsolóihoz add hozzá a `--extra providers` opciót |
| AWS Bedrock | `bedrock/<modellazonosító>` | AWS-hitelesítés és `AWS_REGION` | Az alaptelepítés része |

Olyan modellt adj meg, amely a fiókodban elérhető. A példa egyetlen mintafeladattal kezd, majd a teljes feladatkészletet futtatja. A szolgáltatói modellhívások díjkötelesek lehetnek. [Inspect modellkonfiguráció](https://inspect.aisi.org.uk/models.html)

~~~sh
uv run --locked inspect eval benchmark.py@model_benchmark \
  --model openai/gpt-4.1-mini --sample-id office-date --display plain
uv run --locked inspect eval benchmark.py@model_benchmark \
  --model openai/gpt-4.1-mini --log-dir logs/openai_gpt-4.1-mini/iroda-loop
uv run --locked inspect eval benchmark.py@agent_benchmark \
  --model openai/gpt-4.1-mini --log-dir logs/openai_gpt-4.1-mini/reference
~~~

Az OpenRouter és a Hugging Face Inference Providers az alaptelepítés OpenAI-kliensét használja. Az előtag után a szolgáltató katalógusában szereplő modellazonosítót add meg, például `openrouter/qwen/qwen3-235b-a22b-2507` vagy `hf-inference-providers/openai/gpt-oss-120b`. A Hugging Face-nél a kiszolgáló szolgáltatót az azonosító végére írt `:<szolgáltató>` taggal rögzítheted. Eszközhívást támogató modellt válassz. Az eredmények közlésekor jelöld a ténylegesen kiszolgáló szolgáltatót, mert ugyanazt a modellazonosítót különböző háttérrendszerek is kiszolgálhatják. [Az Inspect modellszolgáltatói](https://inspect.aisi.org.uk/providers)

Azure OpenAI esetén az `openai/azure/` után a telepítés (deployment) nevét add meg. Az Azure AI Foundry ugyanabból az erőforrásból más modellcsaládokat is kiszolgál. A Bedrock a szokásos AWS-hitelesítési láncot használja, így AWS-profillal vagy szerepkörrel is működik. Régiók közötti következtetési profilhoz annak azonosítóját add meg, például `bedrock/eu.amazon.nova-pro-v1:0`. A fiókodnak hozzá kell férnie a modellhez a kiválasztott régióban. [Az Inspect modellszolgáltatói](https://inspect.aisi.org.uk/providers)

Az első két parancs az IRODA rögzített modellciklusát használja. A harmadik minden próbálkozásnál külön konténerben indítja a mellékelt referencia-agentet. Saját futtatható programhoz lásd az [agentintegrációs útmutatót](agent.hu.md).

### Helyi modellek és átjárók

Ha az Ollama az alapértelmezett porton fut, és a `qwen3:4b` modell telepítve van, próbáld ki az egyik mintafeladatot:

~~~sh
uv run --locked inspect eval benchmark.py@model_benchmark \
  --model ollama/qwen3:4b --sample-id office-date
~~~

OpenAI-kompatibilis szervernél, például vLLM vagy llama.cpp esetén a végponton elérhető modellnevet add meg. Ebben a példában a `local` a szolgáltató címkéje, a `my-model` a modell neve, a `LOCAL_API_KEY` pedig az Inspect által olvasott hitelesítési változó. Ha a szerver hitelesítés nélkül is fogad kéréseket, adj meg egy helyőrző értéket. [OpenAI-kompatibilis végpontok](https://inspect.aisi.org.uk/providers#openai-compatible)

~~~sh
uv run --locked inspect eval benchmark.py@model_benchmark \
  --model openai-api/local/my-model --model-base-url http://127.0.0.1:8000/v1 \
  --sample-id office-date
~~~

Meglévő LiteLLM proxyhoz a konfigurációban megadott modellálnevet használd. Állítsd be a `LITELLM_PROXY_API_KEY` változót a gazdagépen, és add meg a proxy alapcímét. [LiteLLM proxy az Inspectben](https://inspect.aisi.org.uk/providers#litellm-proxy)

~~~sh
uv run --locked inspect eval benchmark.py@model_benchmark \
  --model litellm-proxy/my-model --model-base-url http://127.0.0.1:4000 \
  --sample-id office-date
~~~

Ugyanezeket a modellbeállításokat használhatod a `benchmark.py@agent_benchmark` feladattal is. A konténer az Inspect hídján éri el a modellt, így a helyi végpont maradhat a gazdagép loopback interfészén. A feladatok eszközhívásokat igényelnek. Ha egy chatmodell végpontja nem támogatja ezeket natívan, próbáld ki az `-M emulate_tools=true` opciót olyan adapterrel, amely támogatja, például az `openai-api` vagy az `ollama` adapterrel. Az eredmények közlésekor jelöld az emulációt, mert megváltoztatja, hogyan kapja meg a modell az eszközök leírását. [Eszközhívások emulálása az Inspectben](https://inspect.aisi.org.uk/providers#tool-emulation)

Más háttérrendszerhez használj meglévő Inspect-adaptert, vagy adj hozzá Inspect Model API-bővítményt a háttérrendszer interfészéhez. [Az Inspect modellszolgáltatói](https://inspect.aisi.org.uk/providers)

### Futtatási kapcsolók

A Makefile ugyanezeket az Inspect-parancsokat futtatja. Ha az Ollama fut és a modell elérhető, próbáld ki az egyik mintafeladatot:

~~~sh
make eval-model MODEL=ollama/qwen3:4b SAMPLE=office-date
~~~

Agentmódhoz használd a `make eval-agent` parancsot. A teljes futtatáshoz hagyd el a `SAMPLE` változót. Egyedi végponthoz add meg a `BASE_URL` értékét. A `LOG_DIR` a naplók gyökérmappáját állítja át a `logs` helyett. Mellékelt harnesshez elég a `HARNESS=codex`, `claude-code`, `gemini-cli`, `opencode`, `qwen-code`, `goose`, `grok-build`, `dsh`, `pi` vagy `freehand` megadása, lásd [Mellékelt harness futtatása](agent.hu.md#mellékelt-harness-futtatása). Saját agenthez a `HARNESS` változóban adj neki nevet, a parancsot és a Compose-fájlt pedig a `COMMAND` és a `COMPOSE` változóval add meg az [agentintegrációs útmutató](agent.hu.md) szerint. További Inspect-kapcsolókat az `INSPECT_ARGS` változóval adhatsz meg, például `INSPECT_ARGS='--epochs 3 --display plain'`. Az opcionális szolgáltatói SDK-k betöltéséhez add meg az `UV_RUN_ARGS='--extra providers'` beállítást. A többi parancsot a `make help` listázza.

| Kapcsoló | Mire használható? |
| --- | --- |
| `--sample-id office-date` vagy `--sample-id quote-follow-up` | Egy eset kipróbálása a teljes futás előtt. |
| `--epochs 3` | Minden kiválasztott eset három ismétlése friss állapotból. Az eredmények közlésekor rögzítsd az összesítés módját. |
| `--max-samples 1` | Soros futtatás szolgáltatói limit vagy Docker-erőforrások vizsgálatához. |
| `--turn-limit` és `--time-limit` | A mintánkénti 20 modellforduló és 120 másodperc felülírása. A külső agentfolyamatnak külön 110 másodperces időkorlátja van. |
| `--display plain` | Egyszerű megjelenítés CI-ben vagy terminálban. |
| `--retry-on-error 2` | A futtatási hibával végződött próbálkozás legfeljebb kétszeri megismétlése a futtatás közben. A pontozott próbálkozások nem ismétlődnek. Már befejezett futtatás folytatásához lásd: [Befejezetlen próbálkozások újrafuttatása](#befejezetlen-próbálkozások-újrafuttatása). |

## Az eredmények megtekintése

~~~sh
uv run --locked inspect view --log-dir logs --recursive
# Cseréld az útvonalat az Inspect által kiírt naplófájléra.
uv run --locked inspect log dump --header-only logs/openai_gpt-4.1-mini/iroda-loop/your-run.eval
~~~

A naplók modell, azon belül harness szerint rendeződnek: `logs/<modell>/<harness>/`. A modell mappája az Inspect-modellazonosító, amelyben a betűkön, számjegyeken és a `.`, `_`, `-` jeleken kívül minden karakter `_` lesz, így az `openai/gpt-4.1-mini` mappája `openai_gpt-4.1-mini`. Modellmódban a harness mappája mindig `iroda-loop`. Agentmódban a harness neve adja: a referencia-agentnél `reference`, mellékelt harnessnél annak neve, például `codex`. A Makefile ezt az útvonalat állítja össze. Az `inspect eval` parancsnak ugyanezt az útvonalat add meg a `--log-dir` kapcsolóval.

Az alapértelmezett `.eval` naplók tartalmazzák a futtatási konfigurációt, az összesített pontokat, a minták párbeszédét, az eszközhívásokat, az időadatokat és az elérhető használati adatokat. A futtatás metaadatai (`eval.metadata`) rögzítik a módot, a harness nevét, az agent parancsát, a benchmark commitját és azt, hogy volt-e nem commitolt változás, a gazdagép platformját a Python és az SQLite verziójával, agentmódban pedig a Docker és a Compose verzióját. Agentmódban minden próbálkozás metaadatai tartalmazzák az agent kilépési állapotát, az stderr kimenetét és a futtatott image adatait: azonosító, név, címkék, lenyomatok (digest), címkézett metaadatok (label) és hálózati mód. Az Inspect View-ban nyisd meg a mintát, majd a pontozás indoklása mellett nézd meg az eszközeredményeket és a végső választ. A futtatási hibákat és a limit elérését a helytelen eredményektől elkülönítve rögzítsd. A sikeresen befejezett futtatásban is lehetnek helytelen válaszok. Lásd a [mérési és közlési módszertant](methodology.hu.md). [Inspect naplók](https://inspect.aisi.org.uk/eval-logs.html)

## Befejezetlen próbálkozások újrafuttatása

A futtatás félbeszakadhat, vagy futtatási hibákkal érhet véget, ha a szolgáltató hibázik, egy kérés túllépi az időkorlátot, vagy az agentfolyamat összeomlik, illetve túllépi a saját időkorlátját. Az Inspect alapbeállításával az első futtatási hiba leállítja a futtatást, így a későbbi próbálkozások el sem indulnak. Folytasd a naplóból, és csak ezeket a próbálkozásokat futtasd újra:

~~~sh
make eval-retry LOG=logs/openai_gpt-4.1-mini/iroda-loop/your-run.eval
uv run --locked python -m iroda_bench.retry logs/openai_gpt-4.1-mini/iroda-loop/your-run.eval --time-limit
~~~

Az újrafuttatás megismétli a futtatási hibával végződött próbálkozásokat, azokat, amelyekig a futtatás nem jutott el, és a leállított folyamat befejezetlen próbálkozásait. A pontszámot kapott próbálkozás megmarad, akár helyes, akár helytelen. Az időkorlát miatt leállt próbálkozást a pontozó helytelennek értékelte, mert a naplóban a lassú modell és az elakadt szolgáltató ugyanúgy látszik. Ezeket a `--time-limit` kapcsolóval, make esetén a `RETRY_ARGS=--time-limit` beállítással futtathatod újra. Minden újrafuttatott próbálkozás friss adatbázismásolatból indul.

Az újrafuttatás a naplóban rögzített modellt, harnesst, mintaválasztást, ismétlésszámot és limiteket használja, és ugyanabba a mappába új naplót ír. Az eredeti napló változatlan marad. Az új naplót közöld, mert az tartalmazza az összes próbálkozást. A `retry` metaadat felsorolja az újrafuttatott próbálkozásokat az okukkal, az időkorlátra vonatkozó választást, valamint a futtató commitot és gazdagépet. Az újrafuttatás leáll, ha a `data/seed.db` vagy a feladatfájl eltér a naplóban rögzített lenyomattól. Akkor is leáll, ha a munkapéldány nem a naplóban rögzített commiton áll, vagy bármelyikben nem commitolt változás van. Az `--allow-source-change` kapcsolót csak akkor add meg, ha a változás nem érintheti a próbálkozásokat, és ezt jelöld az eredmények közlésekor. Az `--retry-on-error 2` ugyanabban az újrafuttatásban megismétli az ismét hibázó próbálkozást, korlátozott szolgáltatónál pedig használd a `--max-samples 1` kapcsolót. Ha az eredeti futtatáshoz kellettek az opcionális SDK-k, a make parancsnak add meg az `UV_RUN_ARGS='--extra providers'` beállítást. Ha az újrafuttatás is idő előtt véget ér, futtasd újra az új naplóból.

## Hibakeresés

| Tünet | Ellenőrzés |
| --- | --- |
| Hiányzik az `uv`, vagy eltér a Python-verzió | Telepítsd az uv-t, futtasd az `uv python install 3.12` parancsot, majd ellenőrizd a verziót az `uv run` alatt. |
| A lockfájl ellenőrzése sikertelen | Ellenőrizd, hogy a `pyproject.toml` és az `uv.lock` ugyanabból a revízióból származik. Kiértékeléshez használd az `uv sync --locked` parancsot. |
| Túl régi az SQLite | Olyan Python 3.12-t használj, amely SQLite 3.37-hez vagy újabbhoz kapcsolódik. A Python SQLite-verziója eltérhet a `sqlite3` parancsétól. |
| Hiányzik az SDK vagy az API-kulcs | Ellenőrizd a szolgáltatói előtagot, a kulcsot és szükség esetén a `--extra providers` opciót. Szolgáltatói hibánál a státuszt és a hozzáférést ellenőrizd a további próbálkozások előtt. |
| Az Azure vagy a Bedrock elutasítja a modellt | Azure OpenAI esetén a telepítés nevét és ugyanannak az erőforrásnak a végpontját add meg. Bedrocknál ellenőrizd az `AWS_REGION` értékét, az aktív AWS-profilt és a modellhozzáférést az adott régióban. |
| Az eszközhívás sikertelen | Ellenőrizd az adott modell és végpont eszközhívási támogatását. Az API-kulcs nélküli tesztek elkülönítik a helyi hibát a szolgáltató viselkedésétől. |
| A Docker nem érhető el, vagy a build hibázik | Ellenőrizd a `docker info`, a `docker compose version` és a `docker compose -f environment/compose.yaml build` kimenetét. Mellékelt harnesshez futtasd a `make docker-build HARNESS=<név>` parancsot. A buildhez el kell érni az image-regisztereket és a csomagtárat. |
| Az agent kilép, üres választ ad, vagy nem talál eszközt | Nézd meg a minta hibáját és a standard hibakimenetet. Ellenőrizd a parancsot, a bemeneti és kimeneti formátumot, az MCP URL-t és a fejléceket. [Agentintegráció](agent.hu.md) |
| Hiányzik az íróeszköz, vagy az írás hibázik | A válaszfeladat olvasási módú. Kézi tesztnél készíts seedmásolatot, és add meg az `--irhato` kapcsolót. Újrapróbálás előtt olvasd el az üzleti validációs hibát. [MCP-referencia](mcp.hu.md) |
| A futás befejeződik, de alacsony a pontszám | Olvasásnál ellenőrizd a JSON-mezők nevét és típusát. Írásnál nézd meg a mentett műveletet, a pontos mezőket és a mellékhatásokat az eszköznaplóban. [Pontozási szabályok](methodology.hu.md) |
