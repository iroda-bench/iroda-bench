# Agent integrálása

`IRODA / AGENTINTEGRÁCIÓ`

Ez az útmutató az `agent_benchmark` módban értékelt futtatható agentekhez szól. A repót módosító agentek az [AGENTS.md](../AGENTS.md#magyar) fájllal kezdjenek.

[English](agent.en.md) · [Futtatási útmutató](benchmark.hu.md) · [MCP-referencia](mcp.hu.md)

## Build és futtatás

1. Telepítsd a gazdagép függőségeit, majd az `uv run --locked pytest -m docker` paranccsal ellenőrizd a mellékelt Docker-agentet.
2. Építsd a futtatható programot, függőségeit és statikus fájljait Linux-image-be. Kiindulásként használd a [Dockerfile-t](../environment/Dockerfile) és a [Compose-fájlt](../environment/compose.yaml). Ha bővíted a mellékelt buildkörnyezetet, engedélyezd az új forrásfájlokat a [`.dockerignore`](../.dockerignore) fájlban, vagy használj külön buildkörnyezetet. A benchmarkadatok, elvárt válaszok és kulcsok maradjanak az agent image-én és fájlrendszer-csatolásain kívül. Az `org.opencontainers.image.revision` metaadatban (label) add meg az agent forrásrevízióját. A napló az image azonosítójával együtt rögzíti ezeket a metaadatokat.
3. A Compose-fájlban adj meg egy futó `default` szolgáltatást tartós paranccsal, például `sleep infinity`-vel. Összehasonlítható izolált futáshoz tartsd meg a `network_mode: none` beállítást. A modellproxy és az MCP-proxy a konténer loopback felületén elérhető marad.
4. Add meg a modellt a `--model` kapcsolóval a [futtatási útmutató](benchmark.hu.md) szerint. A harnesst a `-T harness=<név>` kapcsolóval nevezd el, és ezt a nevet használd a napló útvonalában is: `logs/<modell>/<név>/`. Minden összehasonlított image vagy parancs kapjon saját nevet. Először az olvasási esetet, majd az írási esetet és a teljes benchmarkot futtasd.

~~~sh
uv run --locked inspect eval benchmark.py@agent_benchmark \
  --model openai/gpt-4.1-mini --sample-id office-date \
  --sandbox docker:/abszolut/utvonal/compose.yaml \
  -T harness=my-agent --log-dir logs/openai_gpt-4.1-mini/my-agent \
  -T 'command=python /app/my_agent.py'
~~~

A Makefile ugyanezt a parancsot és naplóútvonalat állítja össze:

~~~sh
make eval-agent MODEL=openai/gpt-4.1-mini SAMPLE=office-date HARNESS=my-agent \
  COMPOSE=path/compose.yaml COMMAND='python /app/my_agent.py'
~~~

A futtató argumentumokra bontja a parancsot, és közvetlenül indítja el. Shellszkriptet vagy CLI-adaptert az image-be telepíts. Teljes példát a [referencia-agent](../environment/example_agent.py) ad.

## Mellékelt harness futtatása

Tíz kész agent-CLI saját image nélkül is futtatható. Mindegyiknek saját image-e van, amely rögzített CLI-verzióval a [harness-Dockerfile-ból](../harnesses/Dockerfile) épül, és saját Compose-fájlja. A harness neve mindkettőt kiválasztja, a naplóútvonalat pedig a Makefile állítja össze.

~~~sh
make eval-agent MODEL=openai/gpt-4.1-mini SAMPLE=office-date HARNESS=codex
uv run --locked inspect eval benchmark.py@agent_benchmark \
  --model openai/gpt-4.1-mini --sample-id office-date \
  -T harness=codex --log-dir logs/openai_gpt-4.1-mini/codex
~~~

| Harness | CLI | Modellfelület a hídon át | Telepítés a gazdagépen |
| --- | --- | --- | --- |
| `codex` | `@openai/codex` 0.174.0 | OpenAI Responses | Alaptelepítés |
| `claude-code` | `@anthropic-ai/claude-code` 2.1.337 | Anthropic Messages | `--extra providers` |
| `gemini-cli` | `@google/gemini-cli` 0.72.0 | Google Gemini | `--extra providers` |
| `opencode` | `opencode-ai` 1.19.6 | OpenAI Chat Completions | Alaptelepítés |
| `qwen-code` | `@qwen-code/qwen-code` 0.29.4 | OpenAI Chat Completions | Alaptelepítés |
| `goose` | `@aaif/goose-acp` 1.61.1 | OpenAI Chat Completions | Alaptelepítés |
| `grok-build` | `@xai-official/grok` 1.0.104 | OpenAI Chat Completions | Alaptelepítés |
| `dsh` | `@deepseek-ai/dsh` 0.2.2-rc.5 | OpenAI Chat Completions | Alaptelepítés |
| `pi` | `@earendil-works/pi-coding-agent` 1.8.0 | OpenAI Chat Completions | Alaptelepítés |
| `freehand` | `freehand-ai` 0.1.2 | OpenAI Chat Completions | Alaptelepítés |

A `claude-code` és a `gemini-cli` harnesshez a hídnak szüksége van az Anthropic és a Google SDK-ra a gazdagépen. A Makefile ezekhez hozzáadja a `--extra providers` kapcsolót. A Claude Code zárt forráskódú szoftver, ezért az image-ét helyben építsd, és ne tedd közzé.

A közös [wrapper](../harnesses/run.mjs) csak összeköti a CLI-t a benchmarkkal. A feladatpromptot változatlanul adja át, és nem ad hozzá instrukciót. A CLI-t a modellproxyhoz és az IRODA MCP-szerveréhez irányítja, minden próbálkozásnak új home könyvtárat ad, és kikapcsolja a telemetriát és a frissítésellenőrzést. Eltávolítja azokat a beépített eszközöket, amelyek a beszélgetésen kívül hatnak: shell, fájlok, web, képek, skillek és subagentek. Minden CLI megtartja a saját rendszerpromptját, vezérlését és a beszélgetésen belüli eszközeit, például a tervezést és a teendőlistát. A [harnesstesztek](../tests/test_harnesses.py) felsorolják, milyen további eszközöket kínálhatnak az egyes CLI-k, és hibát jeleznek, ha egy frissítés újat hoz.

Néhány CLI másképp éri el az IRODA eszközeit. A Grok Build az MCP-eszközöket csak a saját `search_tool` és `use_tool` metaeszközén át kínálja, ezért a modell előbb megkeresi az eszközt, majd meghívja. A Qwen Code és a pi beállítása szerint az IRODA eszközei a többi CLI-hez hasonlóan közvetlenül szerepelnek, nem eszközkeresés mögött. A Goose megtartja a `load_skill` eszközét, mert az 1.61.1-es verzióban nem kapcsolható ki, és csak instrukciót ad vissza. A DeepSeek Harness (`dsh`) fejlesztői előzetes, ezért a verzióját gondosan rögzítsd és vesd össze. A Freehand az egyetlen harness, amely megtartja a shellt: egyetlen eszköze a bash, és az MCP-szervereket a bashből, a `freehand mcp` paranccsal hívja, ahogy azt saját első üzenete közli a modellel. A konténernek nincs hálózata, a futási adatbázis és az elvárt eredmények pedig kívül maradnak, de a Freehand-futtatások összevetésekor ezt a különbséget vedd figyelembe. A wrapper minden CLI indítása előtt megvárja, hogy az MCP-port fogadja a kapcsolatot, mert egyes CLI-k csak indításkor csatlakoznak egyszer, és nem próbálkoznak újra.

CLI frissítéséhez írd át a verziót a Dockerfile-ban (a Freehandnél a `requirements.txt` fájlt is generáld újra), majd futtasd az `uv run --locked --extra providers pytest -m harness` parancsot. Az image metaadatai rögzítik a CLI verzióját és az alap-image-et, ezért a futtatásokat ezek alapján is vesd össze, ne csak a harness neve szerint. Registry-tükörhöz vagy más alap-image-hez állítsd be a `NODE_IMAGE` környezeti változót. A Node-image-ben nincs Python és rendszerszintű CA-tár, ezért a Freehand a Python-futtatókörnyezetét, a Goose és a Grok Build pedig a CA-tárát a `PYTHON_IMAGE` image-ből veszi, amelynek a `NODE_IMAGE` image-dzsel azonos Debian-kiadásra kell épülnie. A Freehand Python-csomagjai a [`harnesses/freehand/requirements.txt`](../harnesses/freehand/requirements.txt) fájlban vannak rögzítve. A nem commitolt harnesseket a `harnesses/local/` könyvtárba tedd, amelyet a git figyelmen kívül hagy, és a `COMPOSE`, illetve `COMMAND` változóval futtasd.

## A futtatható program szerződése

| Felület | Szerződés |
| --- | --- |
| stdin | Egy magyar feladatprompt UTF-8 kódolással, a végén EOF. |
| stdout | A végső válasz UTF-8 kódolással. A futtató levágja a szélső szóközöket és sortöréseket. Ha a feladat JSON objektumot kér, egyetlen objektumot írj ki. |
| stderr és kilépési állapot | A diagnosztikát az stderr-re írd. A napló minden próbálkozásnál megőrzi az stderr utolsó egymillió karakterét és a kilépési állapotot. A nem nulla kilépés futtatási hiba, amelynek üzenetébe az stderr vége is bekerül. |
| `IRODA_MCP_CONFIG` | JSON objektum a helyi Streamable HTTP MCP-szerverhez. Kapcsolódáskor használd a `url` értékét és a megadott `headers` mezőt. Inicializáld a munkamenetet, majd a `tools/list` hívással kérd le az eszközöket. A konfiguráció próbálkozásonként eltérhet. |
| `IRODA_MODEL` | A modell `inspect` aliasa. Ezt add meg a proxynak küldött kérésekben. A tényleges szolgáltatói modellt a gazdagép futtatója választja ki. |
| `OPENAI_BASE_URL` | A helyi modellproxy alap URL-je, `/v1` végződéssel. |
| `ANTHROPIC_BASE_URL` | A helyi Anthropic-kompatibilis proxy alap URL-je. |
| `GOOGLE_GEMINI_BASE_URL` | A helyi Google-kompatibilis proxy alap URL-je, `/v1beta` végződéssel. Az API-verziót maguk hozzáadó SDK-khoz, például a Gemini SDK-hoz, hagyd el a `/v1beta` végződést. |

Ha az SDK kulcsot kér a helyi proxyhoz, adj meg helyőrzőt. A szolgáltatói kulcsok a mellékelt konfigurációban a gazdagépen maradnak. A referencia-agent a Chat Completions felületet és az MCP Python-klienst használja. Más kliensnél használd a futtató által megadott végpontokat, és vedd figyelembe a híd korlátait. A saját bejelentkezést vagy közvetlen külső szolgáltatásokat igénylő CLI-hez adapter kellhet. [Inspect Agent Bridge](https://inspect.aisi.org.uk/agent-bridge.html)

## Az irodai eszközök használata

- Olvasd el a feladatot, és az élő MCP-munkamenetben derítsd fel az eszközöket. Íróeszközök csak az írási esetekben jelennek meg. A magyar eszköz- és enumneveket pontosan add meg.
- A szimulált dátumot az `irodai_kornyezet` adja meg. További hívásokhoz használd a visszaadott azonosítókat, lapozáshoz a `kovetkezo_eltolas` mezőt. Összegek vagy kapcsolatok ellenőrzéséhez olvasd be a részleteket.
- Csak a kért műveletet végezd el. Elveszett válasz után írási újrapróbálás előtt olvasd vissza az állapotot. A megismételt létrehozás két rekordot hagyhat, és helytelen eredményt adhat.
- Az eszközök eredménye szövegként érkezik, amely egyetlen JSON objektumot tartalmaz, ahogy modellmódban is.
- A futás közbeni napló az stderr-re kerüljön. A kért végső választ az stdout-ra írd akkor is, ha a pontszámot az adatbázis állapota adja.

A híd az agentprogram közvetlen MCP-hívásait is átengedi. A fordulólimit a modellkérésekre vonatkozik. Az eszközhívások a futási időt terhelik. A gazdagép pontozza az esetet az adatbázismásolat törlése előtt. A pontozó, az elvárt értékek és ez az útmutató a futási prompton kívül maradnak. További instrukciók vagy feladatspecifikus válaszok beillesztése megváltoztatja a mért konfigurációt. Eredményközléskor rögzítsd az egyedi promptokat és eszközöket.
