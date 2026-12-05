# IRODA arculati és stílusútmutató · A labornapló

`IRODA / ARCULAT / v2.0`

Használd ezt az útmutatót az IRODA új és frissített webes felületeihez, dokumentációjához, mérési jelentéseihez, prezentációihoz, közleményeihez és a közreműködőknek szóló anyagokhoz.

[English](design-system.en.md) · [CSS-tokenek](design/tokens.css) · [Jel](design/mark.svg) · [Arculati mintalap](design/specimen.hu.png) · [A mintalap forrása](design/specimen.html)

**2.0-s verzió · 2026. december 5.** [Változásnapló](#07--változásnapló)

## 01 / Arculat

Az IRODA nyílt forráskódú magyar nagyvállalati benchmark AI-modellek és agentek mérésére magyar nyelvű üzleti feladatokon. A *nagyvállalati* szó a célközönséget és a felhasználást jelöli, nem a lefedettséget: az eredményekből csak annyit állíts, amennyit a közölt feladatok alátámasztanak. A név feloldása *Intelligent Reasoning for Office Decisions and Actions*. Ezt elég a bemutatkozó szövegben egyszer kiírni. A labornapló úgy mutatja be a benchmarkot, ahogy egy gondos kutató a jegyzeteit vezeti. Az oldal fehér, négyzethálós papír, a címek kézírásosak és szövegkiemelővel jelöltek, az olvasnivaló visszafogott talpas betűvel szól, az ötleteket pedig ceruzarajz mutatja. Egy piros karika jelöli a lényeges szót, és egy szivárványszínű ceruzavonás húzza alá azt a néhány linket, amelyet az olvasónak követnie érdemes.

![A labornapló arculati mintalapja az IRODA jellel, a palettával, a betűtípusokkal, a próbálkozás három lépésével és az eredménycímkékkel](design/specimen.hu.png)

- **A jelet az IRODA névvel használd.** A behajtott sarkú lap három vonala a kiinduló adatokra, a végrehajtásra és az ellenőrzésre utal. Az utolsó vonal és a behajtott sarok tollszínű. A mellékelt SVG 32–48 px méretben kerüljön a talpas, 700-as vastagságú, .06em betűközű IRODA felirat mellé. A két elem körül hagyj legalább a jel szélességének negyedével megegyező szabad helyet. Webhelyikonként és profilképként 24 px-től önállóan is használd. Ha a szomszédos felirat már megadja a nevet, a kép alternatív szövege legyen üres. A jelet ne színezd át, ne nyújtsd el, és ne tegyél rá árnyékot vagy szöveget. Saját tintaszínű hátterével világos és sötét felületen is használható.
- **Jegyzetelj tollal.** A szakaszjelölés rövid, tollszínű, kézírásos jegyzet a cím fölött, például `módszertan / ellenőrzés` vagy `01 / futtatási módok`, kisbetűvel és `tilt-note` dőléssel. A jelölés tájékozódást segít, alatta beszédes cím álljon. Egyszerű szövegben és Markdownban maradjon a fix szélességű forma: `IRODA / MÓDSZERTAN`.
- **Nézetenként egy dolgot jelölj.** Egy oldalon egy bekarikázott szó van, a főcímben. Minden szakaszcím szövegkiemelő-csíkon áll. A szivárványvonás a nézet fő linkjeinek, a lépésszámoknak és a rajzsor utolsó képaláírásának jár. Ha minden ki van emelve, semmi sincs.

## 02 / Alapok

A weben használd a `--iroda-*` tokeneket, és ne írj színkódot a stíluslapba. Nyomtatáshoz, diákhoz és egyéb eszközökben vedd át ugyanezeket az értékeket. A 2.x verziókban egyetlen, világos paletta van, mert a ceruza és a szövegkiemelő csak fehér papíron olvasható. [CSS-tokenek](design/tokens.css)

| Szerep | Előtér | Háttér |
| --- | --- | --- |
| Törzsszöveg és másodlagos szöveg | Tinta `#25282E` (`ink`) vagy tompa tinta `#636872` (`muted`) | Papír `#FFFFFF` (`paper`), 26 px-enként (`grid-size`) `#E3EBF6` színű rácsvonallal (`grid`) |
| Linkek, jegyzetek, lépésszámok, kiemelt értékek | Toll `#C8254F` (`pen`) | Papír és rács |
| A bekarikázott szó | Karika `#E5383F` (`circle`), legalább 32 px méretben, azonos színű érdes ellipszissel | Papír és rács |
| Szakaszcímek | Tinta | Szövegkiemelő `#FFE872` (`highlight`) a sor alsó 45%-án |
| Fő linkek és lépésszámok | Szivárvány `#FF8A2A` → `#FF4A4A` → `#FF4D8D` → `#D43DD0` → `#7A4DFF` → `#3A78FF` (`spectrum`, `spectrum-1`–`6`) 7 px-es ceruzavonásként vagy nagy kézírásos szövegként | Papír |
| Vonalak | Tintaceruza 2,4 px-es vonallal (`pen-width`) a rajzolt keretekhez és vázlatokhoz, hajszálvonal `#D5D9DF` (`hair`) az elválasztókhoz és táblázatsorokhoz | A vonal felülete |

**Mért kontraszt.** A táblázat a megengedett párok legkisebb értékét mutatja. A szöveg keresztezi a rácsvonalakat, ezért a szövegpárokat a rács színéhez is mérjük. A [tesztek](../tests/test_docs.py) ezeket a tokenekből számolják újra.

| Pár | Arány | Követelmény |
| --- | --- | --- |
| Tompa tinta a rácson | 4,66:1 | 4,5:1 |
| Toll a rácson | 4,56:1 | 4,5:1 |
| Tinta a szövegkiemelőn | 11,98:1 | 4,5:1 |
| Karika a rácson | 3,52:1 | 3:1, csak nagy szöveg |
| Tinta a hajszálvonalon | 10,42:1 | 3:1 |

A karikapiros fehéren is csak 4,23:1 kontrasztot ér el, ezért csak a bekarikázott szóhoz és rajzokhoz használd, törzsszöveghez és linkhez soha. A tollszín ne kerüljön szövegkiemelőre, ott a kontrasztja 4,44:1. A `hair` és a `grid` díszítő szín, vezérlő határa vagy adat nem lehet.

**Tipográfia.** A főcímhez, a szakaszcímekhez, a jegyzetekhez, a képaláírásokhoz és a fő linkekhez Caveatot használj. Az olvasnivalóhoz, a táblázatokhoz és az űrlapokhoz Newsreadert. A feladatazonosítókhoz, lenyomatokhoz, parancsokhoz és állapotjelölésekhez a rendszer fix szélességű betűjét. Azonos oszlopban azonos szélességű számjegyeket használj. A betűtípusokat az „Árvíztűrő tükörfúrógép” szöveggel ellenőrizd. A webhely a Caveatot és a Newsreadert a Google Fontsról tölti be, a tokenekben megadott tartalékbetűkkel.

| Szint | Token | Méret | Stílus |
| --- | --- | --- | --- |
| Főcím | `type-display` | 54–116 px | Caveat 700, sormagasság `leading-display`, `tilt-display` dőlés, középre zárva |
| Szakaszcím | `type-section` | 36–52 px | Caveat 700 szövegkiemelőn, középre zárva, mondatkezdő nagybetűvel |
| Jegyzet és kisebb cím | `type-note` | 32 px | Caveat 700. A jegyzet tollszínű. |
| Törzsszöveg | `type-body` | 19 px | Newsreader 400, sormagasság `leading-body`, legfeljebb 720 px széles sor (`measure`), balra zárva |
| Másodlagos szöveg | `type-small` | 15 px | Newsreader, tompa tinta |
| Jelölés, verzió, feladatazonosító, lenyomat, kód | `type-label` | 13–14 px | Fix szélességű, sormagasság `leading-label` |

**Papír, ceruza és térköz.** A rács az oldal hátterén legyen, lapon vagy kódblokkon belül soha. Dolgozz 4 px-es alapon a `space-*` lépésekkel: a címkék között 8 px, a sorok között 16 px, a lapok belsejében 26 px (egy rácsnégyzet), a fő szakaszok között 64–84 px. A kereteket a tartalom mögötti álelemre rajzold `pen-width` vastag tintavonallal, a közös SVG-szűrővel érdesítve (`feTurbulence`, alapfrekvencia .035, két oktáv, seed 7, elmozdítás 3,2). Szövegre soha ne tegyél szűrőt. A lapok `radius-sheet`, a címkék és kis vezérlők `radius-pill` lekerekítést kapnak. A tartalom legfeljebb 1080 px (`container`) széles, 20 px, keskeny kijelzőn 16 px oldalmargóval. A címek, ábrák és tényszámsorok középre, a bekezdések balra zártak. A lapok legfeljebb .6°-kal dőljenek, keskeny kijelzőn dőlés nélkül. 760 px alatt helyezd az oszlopokat egymás alá az olvasási sorrend megőrzésével.

**Akadálymentesség.** A cél a WCAG 2.2 AA. A normál szöveg kontrasztja legalább 4,5:1 legyen, a nagy szövegé és a vezérlők fontos határvonalaié legalább 3:1 a szomszédos színekhez képest, a rácsot is beleértve. A fókuszjelző 2 px vastag, tollszínű, 3 px távolságra a vezérlőtől, a fő linkeknél 6 px-re. Ellenőrizd a billentyűzetes sorrendet, a nagyítást és a tördelést 320 CSS px szélességen. Az önálló vezérlőkhöz tervezz 44 × 44 CSS px-es célterületet (`target`). A szín mellé adj szöveget vagy alakjelet. A vázlatot csak akkor rejtsd el a kisegítő technológiák elől, ha mellette képaláírás vagy bekezdés mondja el ugyanazt. Címkézd a mezőket, az ikonból álló műveleteket és az adatábrákat. [WCAG 2.2](https://www.w3.org/TR/WCAG22/)

**Mozgás.** A mozgás a benchmark működését mutatja, díszítésre nem használjuk. A jellegzetes mozdulat a kirajzolódó ceruzavonal és a kipipált sor. Csak a meglévő tokeneket használd: a kirajzolódó vonalhoz a `motion-draw` (800 ms), a rámutatáskor bekövetkező változáshoz, például a vastagodó szivárványvonáshoz a `motion-feedback` (150 ms) értéket. Az animáció egyszer fusson le, amikor az elem láthatóvá válik, majd a végállapot maradjon a képernyőn, így egy állókép is hordozza a teljes üzenetet. Ami 5 másodpercnél tovább mozog, annak látható szüneteltető vezérlő kell. Csökkentett mozgásnál vagy JavaScript nélkül statikus állapot jelenjen meg ugyanazzal az üzenettel, tartalomvesztés nélkül. Előre foglald le a helyet, hogy semmi ne ugorjon el. Az idővonal az idő tiszta függvénye, ezért visszatekerhető. Ne használj ismétlődő vagy mozgó hátteret, parallaxist, görgetést átvevő hatást, részecskéket, ragyogást vagy mozgási elmosódást.

## 03 / Felületi minták

| Minta | Felépítés és működés |
| --- | --- |
| Fejléc | Ugrólink a tartalomra, jel, IRODA felirat rövid leírással, visszafogott talpas navigáció és kézírásos nyelvváltó, amelyben az aktuális nyelv szövegkiemelőn áll. Használd a megfelelő `lang`, `hreflang` és `aria-current` attribútumokat. |
| Nyitókép | Középre zárva, közel teljes képernyőn: a kézírásos főcím egy bekarikázott szóval, tompa színű kézírásos alcím, egy bekezdésnyi kontextus, a szerző a verzióval és a dátummal, majd legfeljebb három fő link. |
| Szakaszfejléc | Tollszínű kézírásos jegyzet a jelöléshez, a cím szövegkiemelőn, majd egy bekezdésnyi kontextus. Szakaszonként egy fő művelet. A cím végére ne tegyél pontot. |
| Fő linkek | Nagy Caveat linkszöveg, opcionális 29 px-es ikonnal és alatta 7 px-es szivárványszínű ceruzavonással. A vonás rámutatáskor vastagodik. Arra a néhány linkre használd, amelyet az olvasónak követnie érdemes, folyószövegben soha. |
| Vázlat | Legfeljebb három ceruzarajz egymás mellett, mindegyik kézírásos képaláírással és bekarikázott lépésszámmal. Az utolsó képaláírás lehet szivárványszínű. `pen-width` vastag tintával rajzolj, ami változik, az tollszínű legyen, a feliratok pedig rövidek. |
| Jegyzetek | Kétoszlopos rácsba rendezett definíciós lista: a fogalom tollszínű kézírásos jegyzet, alatta az érték talpas betűvel. Keskeny nézetben egy oszlop. |
| Ceruzakeret | Rajzolt tintakeretes lap 26 px belső margóval, azonos rangú lehetőségek egymás mellé rendeléséhez, például a két benchmarkmódhoz. A keretek enyhén ellentétes irányba dőlhetnek. |
| Feltűzött lap | Az élő ügyirat: egy próbálkozás egyszeri lejátszása ceruzakeretes lapon, amelyet egy szövegkiemelő-színű ragasztócsík tart. Az eszközhívások, a pontozó ellenőrzései, majd az eredménycímkék. „Szemléltető példa” felirat kell hozzá, valódi eszköznevekkel és szöveges összefoglalóval a képernyőolvasóknak. Soha ne tüntesd fel mért eredményként. |
| Tényszámsor | Legfeljebb négy valós, forrással igazolható szám Newsreader 600 betűvel, szakaszcím méretben, felváltva tinta és toll színnel, mindegyik alatt tompa képaláírással. Szemléltető vagy becsült számot nem tartalmazhat, és a korlátokat is mutassa, például a feladatok számát. |
| Lenyitható részlet | Natív `details` és `summary`, tollszínű kézírásos felirattal. A lényeg zárt állapotban is legyen látható. |
| Kódblokk | Fehér, ceruzakeretes lap, fix szélességű betű, tördelhető sorok. Csak parancsot közöl. |
| Mezők és vezérlők | Állandó talpas mezőcímke, szükség esetén súgó és konkrét hibaüzenet. A kis vezérlők tintakeretes, kézírásos feliratú kapszulák, rámutatáskor szövegkiemelő hátteret kapnak. Művelethez natív gombot, navigációhoz linket használj. A folyószövegben a link legyen aláhúzott. |
| Rekordok és táblázatok | Talpas táblázat fehér alapon, fölötte és alatta 1,5 px-es tintavonallal, a fejléc alatt vékony tintavonallal, a sorok között hajszálvonallal. Használj valódi oszlopfejléceket és táblázatcímet. Az azonosítók legyenek másolhatók, a számok jobbra igazítottak, a mértékegység az oszlopfejlécben szerepeljen. Jelezd a rendezés változását. A széles táblázatot tedd elnevezett, görgethető területre. |
| Betöltés, üres állapot és hiba | Nevezd meg, mi töltődik be. Üres nézetnél írd le az okot, ha ismert, és adj meg egy következő lépést; az üres eredményterület szaggatott ceruzakeretes lap. Hibánál mondd meg, mi hiúsult meg, és hogyan lehet folytatni, ha erre van mód. Részleges hiba esetén tartsd meg a használható adatokat. Jelezd a fontos aszinkron változásokat. |
| Lábléc | Tintavonal, alatta középre zárva az IRODA felirat, rövid leírás, licenclink és fix szélességű állapotjelölés. |

Az eredménycímkékhez a tokenek összetartozó előtér- és háttérszíneit használd, az előtér színével megegyező 1,5 px-es kerettel. Az ikon mellé is kerüljön szöveges címke. [CSS-tokenek](design/tokens.css)

| Jelentés | Címke | Színpár | Előtér / háttér |
| --- | --- | --- | --- |
| A pontozó `C` értéket adott | Helyes | `correct` | `#315443` / `#E0EADC` |
| A pontozó `I` értéket adott | Helytelen | `incorrect` | `#8D3029` / `#F6DFD9` |
| Futtatási hiba vagy befejezetlen próbálkozás | Futtatási hiba / Befejezetlen | `attention` | `#68480F` / `#F5E8C9` |
| Közzétételi vagy ütemtervi állapot, hiányzó érték | Előzetes / Elérhető / Hamarosan / Tervezett / Nem érhető el | `neutral` | `#636872` / `#EEF0F3` |

Az eredményállapotokat különítsd el az ütemterv címkéitől. Hiányzó értéknél a „Nem érhető el” címkét, mért nullánál a „0” értéket jelenítsd meg. Őrizd meg a pontozó eredeti értékét és a futtatás állapotát.

## 04 / Hangnem és lokalizáció

Úgy írj, ahogy egy kolléga a labornaplóját vezeti: egyszerűen, konkrétan és ellenőrizhetően. Azzal kezdd, mit tehet az olvasó, mi változott, vagy mit figyeltünk meg. Használj konkrét igéket és mondatkezdő nagybetűt, a magyar és az angol címekben, feliratokban és leírásokban is. Az eredmények leírásában mondatonként egy állítást tegyél. Az általános közönségnek szóló anyagokban első előforduláskor oldd fel a rövidítéseket. A projekt neve mindkét nyelven `IRODA`. A fiktív vállalat neve Rézrigó Élelmiszer-nagykereskedelmi Kft.

| Magyar | English |
| --- | --- |
| Nyílt forráskódú magyar nagyvállalati benchmark | Open-source Hungarian enterprise benchmark |
| Modellbenchmark | Model benchmark |
| Agentbenchmark | Agent benchmark |
| A benchmark előzetese | Benchmark preview |
| Futtatási napló megtekintése | View the run log |
| A futtatás a pontozás előtt leállt. A részleteket a futtatási naplóban találod. | The run stopped before grading. View the run log for details. |
| Még nincsenek közzétett eredmények. | No published results yet. |

- A projektoldalakat, az alapvető dokumentációt és a kiadási anyagokat magyarul és angolul is tedd közzé, azonos állításokkal és a megfelelő nyelvi párra mutató linkekkel. Magyarul fogalmazz természetesen, az útmutatókban tegező formában. Őrizd meg az ékezeteket és a magyar idézőjelet („…”).
- A feladatazonosítókat, a kódot, a gépi időbélyegeket és az MCP-azonosítókat változatlanul közöld. A benchmark promptjai és az MCP-azonosítók magyarul maradnak. A prompt fordítását jelöld az olvasóknak.
- Megjelenítéskor igazítsd a dátumot, az elválasztókat és a pénznemet a nyelvhez. Példa magyarul `2026. november 8.` és `1 250 Ft`, angolul `8 November 2026` és `HUF 1,250`. A magyar számcsoportokat nem törhető szóköz válassza el, az exportált dátum maradjon ISO-formátumú.

### Szójegyzék

Egy fogalomra mindig ugyanazt a szót használd, hogy a két nyelv állításai és a közölt eredmények összevethetők maradjanak.

| Magyar | English | Jelentés és használat |
| --- | --- | --- |
| nagyvállalati benchmark, üzleti feladat | enterprise benchmark, business task | A projekt pozicionálása. Az *irodai* szót tartsd meg a szimulált irodára és az MCP-eszközökre, például *irodai eszközök*, *irodai fordulónap*. |
| feladat | case | A benchmark egysége, stabil azonosítóval. Ahol a szöveg üzleti feladatrekordról is szól, vagy a `kind` típusát nevezi meg, használd az *eset* szót, például *olvasási eset*. |
| mintafeladat | starter case | A két nyilvános, közzétett elvárt eredményű feladat. |
| követési feladat, feladatrekord | follow-up task, task record | Üzleti rekord az adatbázis `feladat` táblájában. |
| Inspect-feladat | Inspect task | `model_benchmark` vagy `agent_benchmark`. |
| modellmód, agentmód | model mode, agent mode | A két futtatási mód. Az eredmények közlésekor *modellbenchmark* és *agentbenchmark*. |
| próbálkozás | trial | Egy feladat egyszeri végrehajtása friss adatbázis-másolaton. |
| futtatás | run | Egy `inspect eval` parancs teljes végrehajtása. Jelzőként *futtatási*: futtatási hiba, napló, beállítás. A *futási* szó csak a futásidejű dolgokra való: futási idő, futási adatbázis. |
| kiértékelés | evaluation | Modellel végzett, pontozott futtatás, szemben a helyi tesztekkel. |
| pontozó | grader | A determinisztikus ellenőrző. A *scorer* szót csak az Inspect API nevében használd. |
| helyes, helytelen | correct, incorrect | Pontozott eredmény (`C`, `I`). A *hiba* és a *hibás* szót, angolul az *error* szót tartsd fenn a futtatási hibákra. |
| befejezetlen | incomplete | Pontszám nélkül maradt próbálkozás. |
| seed, kiinduló adatbázis | seed | A verziózott `data/seed.db`. Első előforduláskor írd ki: *kiinduló adatbázis (seed)*. |
| lenyomat | hash | SHA-256 érték. A Docker-image *digest* neve kivétel. |
| fordulónap | reference date | Az iroda szimulált mai napja. |
| agent, referencia-agent | agent, reference agent | Nem fordítjuk *ügynöknek*. |
| olvasóeszköz, íróeszköz | read tool, write tool | MCP-eszközök. Módként: olvasási mód, írható munkamenet. |

## 05 / Jelentések és kommunikáció

| Anyag | Felépítés |
| --- | --- |
| README vagy dokumentáció | Egymondatos cél, állapot, futtatható következő lépés és kapcsolódó hivatkozások. A kód legyen kijelölhető, a címek rövidek. |
| Kiadási jegyzet, közlemény vagy e-mail | A cím nevezze meg a kiadást vagy változást. Kezdd azzal, mi változott az olvasó számára, add meg a változás hatókörét, majd egy következő lépést. Hivatkozz a kiadásra vagy az alapjául szolgáló anyagra. E-mailben a lényeg az üzenet törzsébe kerüljön. |
| Dia, közösségi kártya és nyomtatott anyag | Használj négyzethálós papírt, a jelet a felirattal, legfeljebb egy bekarikázott szót tartalmazó kézírásos címet és egy vázlatot, ábrát vagy néhány fő pontot. A verzió vagy a forrás tollszínű jegyzetként szerepeljen. Képként exportálva az állítás és a fő számok a kísérőszövegben vagy az alternatív szövegben is szerepeljenek. |
| Eredményoldal vagy jelentés | Kezdd azzal, mit futtattunk és mit pontoztunk. Különítsd el a modell- és agentmódot. Tüntesd fel az arányok nevezőjét, a pontozott próbálkozások, a hibák és a befejezetlen futások számát. Add meg a feladatkészlet és a seed verzióját, a pontos modell- és agentbeállításokat, a dátumot és a reprodukáláshoz szükséges hivatkozást. [Mérési módszertan](methodology.hu.md) |

Összehasonlításhoz használj közvetlenül feliratozott vízszintes sávokat vagy tömör táblázatot. A sávdiagram tengelye nulláról induljon. A százalék mellett szerepeljen a darabszám és a nevező. Különítsd el a hiányzó próbálkozást a helytelen választól. Az összevethető panelek azonos skálát kapjanak, az értékek szövegben vagy táblázatban is elérhetők legyenek. A példaadatokat jelöld szemléltető adatként. A teljesítmény értékelése előtt írd le, mit fednek le a nyilvános mintafeladatok.

**Ábraszínek.** A sávokat kézzel rajzold: 1,6 px-es tintakörvonal a közös érdesítő szűrővel, az összehasonlító adatsorok tompa tinta vagy hajszálvonal kitöltéssel, a kiemelt adatsor tollszínű kitöltéssel. Az értékek talpas betűvel a sávok fölé kerüljenek, az alapvonalhoz mért változás pedig tollszínű kézírásos jegyzetként. A diagramon túlnyúló sávot látható töréssel vágd el, fölötte a valódi érték maradjon. Az eredmények megoszlásánál az eredménycímkék előtérszíneit használd, és a szomszédos szakaszokat 2 px-es papírszínű rés válassza el. A modell- és agentmódot külön panelben mutasd, ne színnel különítsd el. Minden szakasz kapjon közvetlen szöveges címkét.

### Szövegminták

**Kiadási közlemény**

> **Az IRODA benchmark előzetese**
>
> Futtass két nyilvános mintafeladatot egy szimulált magyar irodában. Az egyik strukturált választ ellenőriz. A másik azt vizsgálja, hogy az agent létrehozza-e a kért követési feladatot a meglévő rekordok módosítása nélkül.
>
> Futtasd a mintafeladatokat.

Az utolsó sor a futtatási útmutatóra mutasson. Közösségi kártyán a cím és az első mondat szerepeljen, a hatókör és a link a bejegyzés szövegébe kerüljön.

**Futtatási összefoglaló**

> **MODELL / MINTAFELADATOK · SZEMLÉLTETŐ ADATOK**
>
> A 10 tervezett próbálkozásból 8 kapott pontszámot. Hat helyes és kettő helytelen volt, így a pontozott próbálkozások 75%-a volt helyes. Egy próbálkozás futtatási hibával zárult, egy pedig befejezetlen maradt.

Az összefoglaló után közöld a feladatonkénti eredményeket és a futtatás beállításait. Az arányszám mellett mindenhol nevezd meg a nevezőt.

### Markdown

Markdownban a labornapló szerkezetét használd. A színeket és a tipográfiát a megjelenítő adja, a GitHub sötét módban is, ezért minden állapothoz használj olvasható szöveges címkét, és ne építs a háttérszínre. Meglévő dokumentum újraformázásakor tartsd meg a címsorok hivatkozási azonosítóit.

Minden dokumentum így kezdődik, ebben a sorrendben:

1. A címsor. A projekt README-jében fölötte a mellékelt jel áll, a projektnév és a főcím pedig kijelölhető szöveg marad.
2. Rövid, fix szélességű dokumentumjelölés, például `IRODA / MÓDSZERTAN`. Verziózott anyagnál a verzió is bekerül: `IRODA / ADATKÉSZLET / v0.1.0`.
3. Egy mondat arról, mire jó a dokumentum.
4. Linksor: a másik nyelvi változat első helyen, utána a kapcsolódó dokumentumok, ` · ` elválasztóval.

| Elem | Szabály |
| --- | --- |
| Nyelvi párok | Önálló dokumentumnál `név.hu.md` és `név.en.md`. Kivétel a `README.md` (magyar) és `README.en.md`, valamint az `ADATLEIRAS.md` és `DATASET.md`. A `CONTRIBUTING.md` és az `AGENTS.md` egy fájlban hordozza a két nyelvet, a magyar rész `## Magyar` alatt áll, saját jelöléssel és a parancsokkal együtt. |
| Kódblokk | `~~~sh` kerítéssel, nyelvi jelöléssel, és csak a parancsot tartalmazza, kiírt kimenet és `$` nélkül. A kitöltendő értéket beszédes helyőrzővel jelöld. |
| Forráslink | A bekezdés végén, önálló szövegként: `[Mérési módszertan](methodology.hu.md)`. Több link ` · ` elválasztóval követi egymást. |
| Promptrészlet | Jelölt idézetben, a forrásra mutató linkkel. Angol szövegben jelöld, hogy fordítás. |
| Ellenőrzés és eredmény | Táblázatban, szöveges állapotcímkével. |

## 06 / Használat és változtatás

1. Indulj ebből az útmutatóból és a mellékelt arculati elemekből. A webhely minden oldala ugyanazokat a tokeneket és ugyanazt a jelet tölti be a `site/dist/` mappából, a stíluslap pedig csak `--iroda-*` tokeneket használ. A központi fájlok módosítása után a repó gyökeréből futtasd a `cp docs/design/tokens.css docs/design/mark.svg site/dist/` parancsot, majd a `node site/og/render.js` paranccsal rajzold újra a megosztási képeket és a mintalapokat. Minden oldalon a `tokens.css` kerüljön a `style.css` elé.
2. Ellenőrizd a legkeskenyebb és legtágasabb nézetet, a hosszú magyar címkéket, a fókuszsorrendet, a csökkentett mozgást, a fontos felületi állapotokat és az exportált vagy nyomtatott anyagot. A két nyelv állításai és címkéi egyezzenek. Az `uv run --locked pytest tests/test_docs.py` parancs ellenőrzi a kontrasztpárokat, a dokumentumok felépítését, a nyelvi párok egyezését, a relatív linkeket és a tokenek másolatát.
3. Új közös szabály bevezetésekor ugyanabban a módosításban frissítsd mindkét útmutatót, az érintett tokent vagy arculati elemet és a változásnaplót. Új szabály vagy token a kisebb verziószámot növeli. A nagyobb verziószám akkor nő, ha meglévő token értéke vagy jelentése úgy változik, hogy a korábbi anyagokat is át kell dolgozni. A verziózott jelentések alapján azonosítható maradjon a futtatás konfigurációja és az arculati rendszer verziója.

## 07 / Változásnapló

| Verzió | Dátum | Változás |
| --- | --- | --- |
| 2.0 | 2026. december 5. | A labornapló váltja az ügyiratot: négyzethálós papír, Caveat és Newsreader, toll, karika, szövegkiemelő és szivárvány. Az új paletta- és betűtokenek váltják a világos felület, a réz, a petrolkék panel és a vonalak tokenjeit. Új minták: nyitókép, fő linkek, vázlat, jegyzetek, ceruzakeret, feltűzött lap és kézzel rajzolt ábrák. A jel tinta és toll színt kap. A mintalap HTML-ből készül. |
| 1.2 | 2026. november 8. | Mozgási szabályok, élő ügyirat minta és a `motion-draw` token. |
| 1.1 | 2026. november 8. | Szójegyzék, dokumentumfelépítés és nyelvi párok szabályai. Tokennevek, mért kontrasztok, ábraszínek, új felületi minták. Új tokenek: `rule-on-ledger`, `leading-*`, `tracking-*`. Kétnyelvű mintalap és automatikus ellenőrzés. Nagyvállalati pozicionálás, tényszámsor. |
| 1.0 | 2026. november 8. | Első kiadás. |
