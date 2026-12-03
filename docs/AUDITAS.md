# „Viešųjų pirkimų AI agento“ (Dify) auditas

> Eksportuota iš Claude audito dokumento 2026-12-03 (versija 77). Originalas yra gyvas dokumentas – šis failas yra jo kopija repozitorijai.

Atvejis: Startuolių apžvalgos paslaugos · Nov 5, 2026 · @IT

## 1. Santrauka

Agentas pataisomas be perrašymo nuo nulio, tačiau reikia ne vien promptų pataisų: trečdalį matomų Word klaidų sukuria ne LLM, o deterministinis Python kodas ir Word šablonas. Tai Dify **Chatflow** (`mode: advanced-chat`) su būsenų mašina: ETAPAS 0 (pirkimo tipas) → ETAPAS 1 (klausimai + precedentų paieška viespirkiai.org MCP) → juodraštis pokalbyje → „tvirtinu“ → „generuok“ → `LLM JSON` → `Validate Spec JSON` (Python) → Power Automate užpildo Word šabloną. Inžinerinis pagrindas geras (pokalbio kintamieji, validacija, kešuojama paieška), bet galutinį tekstą lemia ne tik modelis.

Trys svarbiausios problemos:

1. **Kodas ir šablonas perrašo LLM sprendimus.** `Validate Spec JSON` (1779200000001) visada nustato `reikalavimu_rezimas = "lentele"`, į 6 skyrių įrašo kietai užkoduotą „Tiekėjas“ ir „perdavimo–priėmimo aktas“, o reikšmes su tašku gale („60 d.d.“, „5 d.d.“) laiko sakiniais – todėl Word'e atsiranda punktai „6. 60 d.d.“, „8. el. paštu.“, „11. 5 d.d.“. Tai tiesiogiai paaiškina darbuotojos pastabas apie lentelės formatą ir „Teikėjas/Tiekėjas“.
2. **Prarandamas kontekstas ir būsena.** Raktažodis „tvirtinu“ atpažįstamas bet kuriame etape (ir patvirtinant pirkimo tipą), `Parse tipas` iš istorijos pašalina `<<TIPAS>>` žymę, žinių bazė užklausiama paskutine žinute (pvz., „tęsk“), o `LLM JSON` galutinį dokumentą atkuria iš 50 žinučių lango be įkelto dokumento. Pokalbio įrašas parodė, kad Word failas neatitinka patvirtinto juodraščio (į jį pateko angliški vartotojo fragmentai), o klausimai kartojasi dėl dubliuotų privalomų laukų (G15).
3. **Įkeltas dokumentas visada laikomas svetimu precedentu**, kurį reikia „perskirstyti į mūsų laukus“; nėra režimo „patobulink esamą Go Vilnius TS“. Be to, niekur neklausiama pirkimo vertės ir būdo, todėl negalima teisingai parinkti skaidymo į dalis formuluotės, o kainodara rašoma be ribų (AI versijoje atskleista 4400 Eur kaina ir „tiekėjo taikoma“ indeksavimo taisyklė).

Verdiktas: greiti pataisymai (kodas, maršrutizavimas, promptai) pašalins daugumą darbuotojos pastebėtų simptomų per 1–2 dienas. Tačiau norint, kad agentas tobulintų esamus dokumentus ir rašytų paslaugų reikalavimus pastraipomis, reikia architektūros pakeitimo: atskiros „redagavimo“ šakos ir generavimo pagal skyrius (Iteration) su tikrinimo mazgu vietoje vieno `LLM JSON` iškvietimo ir standžios lentelės.

## Įgyvendinimo planas: dinaminė v2

Vietoje 13 atskirų lopinių agentas perstatomas į dinaminę v2 architektūrą, o 1–2 fazės įgyvendinamos viename naujame DSL faile. Statikos šaknis: žinutė dabar interpretuojama pagal raktažodžius („tvirtinu“, „generuok“) ir etapo numerį, o ne pagal turinį. Todėl bet koks nukrypimas (atsakymas ne iš eilės, pakeista nuomonė, dokumentas įkeltas vėliau) išmuša iš vėžės.

**v2 principas.** Kiekvieną ėjimą LLM perskaito žinutę ir atnaujina pirkimo **būseną** (JSON su visais žinomais faktais) bei nustato **ketinimą**. Kodas pagal būseną parenka **veiksmą**: klausti, rašyti juodraštį, taisyti, atnaujinti įkeltą TS, patvirtinti ar generuoti Word. Juodraštis saugomas kintamajame ir yra vienintelis Word šaltinis.

> *Diagrama „v2 eiga · 4 žingsniai iki sprendimo, 6 veiksmai“ į Markdown neperkeliama – ją galima peržiūrėti originaliame audito dokumente.*

Analizė skaito būseną, sprendimo kodas ją atnaujina; Juodraštis, Taisymas ir Atnaujinti TS įrašo naują juodraštį, o Word visada generuojamas iš jo.

Ką tai leidžia vartotojui:

- atsakyti ne iš eilės, keliais klausimais vienu sakiniu ar laisva forma;
- bet kada pakeisti ankstesnį atsakymą („vis dėlto vertė 40 000 Eur“) – būsena ir juodraštis atsinaujina;
- įkelti dokumentą bet kuriame pokalbio etape;
- paprašyti juodraščio anksčiau – trūkstami dalykai pažymimi ⚠️, o ne blokuoja;
- užduoti šalutinį klausimą („kas yra fiksuotas įkainis?“) neprarandant eigos.

| Fazė | Prioritetas | Kas daroma | Uždaro spragas | Kas atlieka |
| --- | --- | --- | --- | --- |
| 1. Dinaminis branduolys | Kritinis | Analizės LLM (ketinimas + būsena), būsenos ir sprendimo kodas, veiksmo maršrutizatorius; juodraštis kaip tiesos šaltinis; LLM JSON tik iš juodraščio; Validate pataisos (šalies terminas, terminai, pastraipos, dublikatai); vertė ir pirkimo būdas; jokio `_2` ir dubliuoto patvirtinimo termino | G01–G06, G08, G09, G11, G14, G15, G17, G18 | Claude – v2 DSL (paruošta) |
| 2. Kokybė ir saugumas | Aukštas | Esamos TS atnaujinimo režimas; kokybės patikra prieš Word; KB užklausa iš būsenos; PA URL į secret; naujas pasisveikinimo tekstas | G07, G10, G12, G13, G19 | Claude – v2 DSL (paruošta) |
| 3. Word šablonas | Aukštas | Laukai `salis`, `objektas`, `vykdymo_vieta`, `reikalavimu_pastraipos`; sąlyginė skaidymo sekcija; pašalinti `_2` lauką ir instrukcijas | G16 | Claude – neutralūs šablonai (paruošta); jūs – įkelti į VP-Sablonai |
| 4. Testai ir žinių bazė | Vidutinis | 5 regresiniai scenarijai, KB metaduomenys, žmogaus TS į KB ir pavyzdžius | G07, G20 | Kartu |

Suderinamumas: v2 siunčia į Power Automate visus senus JSON laukus, naujus – papildomai. Kol 3 fazė neatlikta, pastraipos dubliuojamos į esamą reikalavimų lentelę, todėl Word generavimas veikia ir su dabartiniu šablonu. v2 importuojamas kaip **nauja programa** šalia dabartinės, kad būtų galima testuoti nesustabdant darbo.

### Būsena: 1–2 fazės paruoštos (2026-11-05)

Failas `Viesuju_pirkimu_AI_agentas_v2.ifpkg`: 48 mazgai, 49 briaunos, 6 pokalbio kintamieji. Patikrinta be Dify: visos briaunos ir IF/ELSE šakos sujungtos, visos kintamųjų nuorodos rodo į ankstesnius mazgus, 48 kodo mazgų testai praeina (tarp jų – 2026-10-16 pokalbio scenarijus, vertės keitimas po juodraščio, „tvirtinu“ sugedus analizei, naujas pirkimas, įkelta TS). LLM promptai realiame Dify dar nepaleisti.

Kas pasikeitė, palyginti su v1:

- Išmesti 22 mazgai: ETAPAS 0 grandinė, „tvirtinu“ ir etapo sekimo logika, TEST režimas, 300 eilučių LLM TEXT.
- Nauji: *LLM Analizė* (ketinimas + faktai JSON), *Būsena ir sprendimas* (kodas), 6 veiksmų šakos, *LLM Kokybės patikra*.
- Palikti ir pataisyti: viespirkiai.org paieška, žinių bazė (užklausa iš būsenos, top\_k 6), *LLM JSON* (tik iš juodraščio), *Validate Spec JSON* (P2), Power Automate ir Graph mazgai.
- „Tvirtinu“ ir „generuok“ veikia kaip anksčiau, bet juos atpažįsta ir laisvas tekstas; „generuok vis tiek“ apeina kokybės patikrą.
- Po sėkmingo Word generavimo būsena nebeišvaloma: galima pataisyti ir generuoti dar kartą; kitam pirkimui – „naujas pirkimas“.

### Diegimas

- [ ] Dify: *Create from DSL file* → `Viesuju_pirkimu_AI_agentas_v2.ifpkg` (nauja programa, v1 lieka).
- [ ] Power Automate: sugeneruoti naują trigerio URL ir įrašyti į env `PA_FLOW_URL`.
- [ ] Env `GRAPH_CLIENT_SECRET` – įrašyti (secret neeksportuojamas). `GRAPH_SSL_VERIFY = true`; jei Word valymas nepavyks dėl sertifikato – pranešti, o ne išjungti.
- [ ] *Knowledge Retrieval* mazge patikrinti, ar prijungta ta pati žinių bazė (ID priklauso darbo erdvei).
- [ ] LLM mazguose *LLM Juodraštis*, *LLM Taisymas*, *LLM TS atnaujinimas*, *LLM JSON* nustatyti Max Tokens ≥ 8000.
- [ ] Patikrinti env ribas: 58 000 / 145 000 Eur (VPĮ 4 str. 3 d.), 216 000 / 5 404 000 Eur (ES 2026–2027 m., Reglamentas 2025/2152; jei Go Vilnius laikoma centrine institucija – 140 000).
- [ ] Paleisti 5 regresinius scenarijus (P13) ir pažiūrėti *Logs* → mazgo *Būsena ir sprendimas* išvestis `veiksmas` ir `truksta`.
- [ ] 3 fazė: Word šablone pridėti laukus `salis`, `objektas`, `vykdymo_vieta`, `reikalavimu_pastraipos` ir pašalinti antrąjį pratęsimo termino lauką.

### Antroji peržiūra (2026-11-05): 12 pataisymų

Peržiūrėtas visas v2 kodas ir paleistas imituotas viso grafo vykdymas: 4 pokalbiai, 19 ėjimų, visi maršrutai (pokalbis, juodraštis, taisymas, atnaujinimas, patvirtinimas, Word, patikros blokavimas, validacijos klaida, naujas pirkimas). Patikrinta, kad sugadinta nuoroda ar šaka testuose būtų pagauta.

| Rasta | Pasekmė | Pataisyta |
| --- | --- | --- |
| „15.000 Eur“ ir „300 tūkst.“ skaitomi kaip 15 ir 300 | Klaidingas pirkimo būdas | Skaičių atpažinimas su tūkstančių skirtukais ir „tūkst.“ |
| Analizė grąžina sąrašą vietoj objekto | Mazgo klaida, pokalbis sustoja | Tipų apsauga |
| LLM JSON su įžanga ar `null` reikšmėmis | „Nepavyko nuskaityti JSON“, „Neteisinga reikšmė: None“ | JSON ištraukimas, `null` → "" |
| „12 mėn.“ trukmės lauke | Validacija nepraeina | Skaičius ištraukiamas |
| Nukirstas LLM atsakymas (Max Tokens) | Juodraštis išsaugomas sutrumpėjęs | Apsauga: trumpėjimas > 40 % be prašymo – juodraštis nekeičiamas, įspėjama |
| Atnaujinimas be žymeklių | Juodraštis tuščias, ciklas | Pagrindu lieka įkelta TS |
| Naujas failas su sena paskirtimi | Netinkamas režimas | Naujam failui paskirtis klausiama iš naujo |
| Dify Code išvesties riba \~80 000 simb. | Mazgo klaida dideliuose dokumentuose | Ribos patikra ir aiškus pranešimas |
| PA laukas `_menesiai_2` nebesiunčiamas | Galima PA schemos klaida | Siunčiamas tuščias (dingsta ir „110“) |
| Nepratęsiamos sutartys | Validacijos aklavietė | „0“ pratęsimui |
| `GRAPH_SSL_VERIFY = true` | Word valymas galėjo nustoti veikę per proxy | Tuščia = kaip v1 |
| Klaidų tekstas su laukų kodais | Vartotojas nesupranta, ko trūksta | Žmoniški pavadinimai |

**Ko be Dify patikrinti negalima:** ar Dify importuos failą be pastabų (jis sudarytas iš jūsų eksporto mazgų formos), kaip gpt-5.4 laikosi promptų ir JSON formato, kaip Power Automate priims naujus laukus. Todėl prieš produkciją būtinas 30–45 min. bandymas *Preview* lange:

- [ ] Startuolių apžvalgos scenarijus nuo pradžios iki Word (atsakyti ne iš eilės, pakeisti vertę po juodraščio).
- [ ] Įkelti ankstesnę TS ir pasirinkti „atnaujinti“.
- [ ] Prekės su 2 skirtingais produktais → Word lentelė su 2 sekcijomis.
- [ ] „generuok“ su anglišku tekstu → blokuoja; „generuok vis tiek“ → failas.
- [ ] *Logs* → nei vienas mazgas raudonas; *Būsena ir sprendimas* `pastabos` be „analizės JSON nenuskaitytas“.
- [ ] Rekomenduojama: *MCP* HTTP, *Google Search* ir *Document Extractor* mazguose įjungti *Error handling → Default value*, kad išorinės paslaugos sutrikimas nesustabdytų pokalbio.

### Word šablonai (2026-11-05): neutralus tekstas

Visi 4 šablonai sutvarkyti taip, kad Power Automate srauto keisti nebūtų reikia: content control ID nepakito, visi 18–19 laukų kiekvienam kainodaros tipui patikrinti pagal srauto `dynamicFileSchema`, naujų XML schemos klaidų nėra.

| Kas pakeista | Kodėl |
| --- | --- |
| Visur „Tiekėjas“ (VPĮ terminas), „Pirkimo objektas“ vietoj „Prekės / Paslaugos“, „Pirkėjas“ → „Užsakovas“ | Viena terminija, be pasirinkimų „/“; v2 kodas ir promptai suderinti |
| Pavadinimas „TECHNINĖ SPECIFIKACIJA“, skyrius „VYKDYMO VIETA“ | Tinka ir prekėms, ir paslaugoms |
| Ištrintos geltonos ir žalios instrukcijos, „Avansas nebus mokamas“, statinis 6.2 punktas | Instrukcijos patekdavo į galutinį dokumentą; avansas ir užsakymų tvarka dabar ateina iš v2 |
| 6.1: „mėn.“, be „(nurodyti terminą…)“ ir „(maksimalus terminas 36 mėnesiai)“ | Nebelieka „110 darbo dienų“ ir gramatikos problemų |
| Laukai be pilkos spalvos ir kursyvo; 7 laukai daugiaeiliai, lygiuoti kairėn | AI tekstas atrodė kaip neužpildytas placeholder |
| Paslaugoms reikalavimai 4.1 punkte pastraipomis, lentelėje – viena atitikties eilutė | Darbuotojos 5 pastaba; lentelės pašalinti negalima be srauto pakeitimo |
| Geltonai pažymėta lieka tik tai, ką pildo žmogus („\_\_\_“) | Peržiūrėtojui aišku, kur reikia įsikišti |

- [ ] SharePoint bibliotekoje *VP-Sablonai* pasidaryti originalų kopijas ir pakeisti jas failais iš aplanko `sablonai_v2` (tie patys failų vardai).
- [ ] Sugeneruoti po vieną TS kiekvienam kainodaros tipui ir patikrinti Word'e (ypač 4 ir 6 skyrius).
- [x] Ne pratęsiamoms sutartims 6.1 pratęsimo sakinio nebėra, ranka trinti nereikia (išspręsta trečiojoje peržiūroje).

### Trečioji peržiūra: bandymas „sugriauti“

Tikslas buvo rasti įvestis ir situacijas, kurias workflow sugriauna. Parašyti 36 papildomi neigiami testai (`test_edge.py`), kurie ir atskleidė toliau išvardytas klaidas. Po pataisymų praeina visi 48 + 36 testai, struktūros patikra ir 4 pokalbio scenarijai.

**12 mėn. be pratęsimų.** Pratęsimo laukų pildyti nereikia: užtenka pasakyti „12 mėn., pratęsimų nebus“. Pratęsimo likučio ir maksimalios trukmės validacija reikalauja tik tada, kai automatinis pratęsimas didesnis už 0. Tušti laukai, „0“, „nėra“ ar null tinka. 6.1 sakinį dabar sudaro kodas. Be pratęsimo jis skamba „…galioja 12 mėn. arba iki bus panaudota maksimali Sutarties vertė, priklausomai nuo to, kuris įvykis įvyks anksčiau.“, o fiksuotos kainos atveju – „…galioja 12 mėn.“. Kai pratęsimas yra, pridedamas pratęsimo sakinys. Rezultatas patikrintas užpildžius šablonus.

| Kas sulaužė | Pasekmė | Pataisymas |
| --- | --- | --- |
| Būsenos JSON viršija 80 000 simb. | Code mazgas krenta, pokalbis užstringa visam laikui | Tekstiniai laukai iki 12 000 simb., visa būsena iki 60 000 simb. |
| Įkeliamas skenuotas PDF ar tuščias failas | Failas tyliai ignoruojamas | Tai aptinkama, vartotojas paprašomas įkelti tekstinį failą |
| „Nenaudok to dokumento“ | Agentas be galo klausia apie dokumentą | Atsakymas „nera“ įsimenamas |
| Pokalbio viduryje aprašomas kitas objektas | LLM ištrindavo juodraštį | Iš naujo pradedama tik su komanda „naujas pirkimas“, kitaip agentas klausia patvirtinimo |
| Terminas „1 mėnuo“, data ar „iki …“ | „1 darbo dieną“, „2026 darbo dienų“, „iki 2026-12-31 nuo pranešimo gavimo dienos“ | Mėnesiai, savaitės ir valandos linksniuojami („per 1 mėnesį“), datos paliekamos, „nuo …“ pridedama tik po „per“ |
| 12 mėn. sutartis be pratęsimo | Word dokumente „pratęsiamas 0 mėn.“ | 6.1 sakinys sudaromas kode |
| Fiksuotos kainos 6.1 punktas | „12 mėn..“ (du taškai) | Pataisyta |
| Mišrus modelis be periodiškumo | Validacija blokavo, Word dokumente „\_\_\_“ | Užtenka papildomų vykdymo punktų, tuščias sakinys nerašomas |
| Tarptautinis pirkimas be neskaidymo pagrindimo | Tyliai įrašoma „neskaidomas“, nors VPĮ 28 str. 2 d. reikalauja pagrindimo | Validacijos klaida su paaiškinimu |
| LLM grąžina skaičius, sąrašus ar null | Power Automate schema (string) atmeta užklausą | Reikšmės paverčiamos tekstu |
| Vertė „15 tūkst.“ ar „15 000,00 Eur be PVM“ | „Eur be PVM Eur“, neteisingi 10 % | Normalizuojama į „15 000“, 10 % perskaičiuojama |
| Reikšmės „Fiksuotas įkainis“, „Periodinis pagal užsakymus“, „Užsakovo patalpose“ | Validacijos klaida | Atpažįstamos pagal raktažodžius |
| Tuščias prekių sąrašas | Word dokumente tuščia lentelė | Įrašoma numatytoji eilutė |
| Per ilga specifikacija | Į Power Automate siųstų nukirstą, sugadintą JSON | Grąžinama aiški klaida, JSON nesiunčiamas |
| Neveikia viespirkiai.org, Google ar LLM tiekėjas | Krenta visas pokalbio žingsnis | Pakartojimai ir numatytoji reikšmė: paieška praleidžiama, analizė laikoma nenuskaityta, patikra neblokuoja |
| Power Automate atsako per lėtai | 3 pakartojimai po 100 ms sukurdavo iki 4 Word failų | 1 pakartojimas po 5 s ir prašymas prieš kartojant patikrinti SharePoint |
| Įkeliamas .doc, .ppt, .msg failas ar paveikslėlis | Krenta Document Extractor mazgas | Leidžiami tik PDF, DOCX, TXT, MD, XLSX, CSV ir HTML failai |
| Markeriai mažosiomis raidėmis ar su tarpais, netikėtai sutrumpintas atsakymas | Prarandamas juodraštis | Markeriai atpažįstami lanksčiai, veikia apsauga nuo sutrumpinimo |

**Šablonai.** 6.2 ir tolesnių vykdymo punktų įtrauka sulyginta su 6.1 punktu. Papildomos apmokėjimo sąlygos tapo numeruotu 8.2 punktu. Pašalinti 10 nenaudojamų \[trash\] failų, todėl OOXML validacija nerodo jokių klaidų. Visų 5 Power Automate Switch atvejų laukų ID sutampa su šablonais.

**Likusi rizika, kurią reikia patikrinti realioje aplinkoje:**

- Importuojant patikrinkite, ar išorinių mazgų Error handling rodo „Default value“. Jei ne, nustatykite jį ranka (MCP, Google, LLM ir HTTP mazgams).
- GRAPH\_SSL\_VERIFY tuščias reiškia, kad po sertifikato klaidos jungiamasi be patikros (taip veikė ir v1, kad apeitų korporatyvinį proxy). Jei proxy TLS neperima, nustatykite true.
- Graph valymas vyksta Code mazge. Jei sandbox laiko riba per trumpa, dokumentas vis tiek sukuriamas, tik su content control laukais (vartotojas apie tai įspėjamas).
- Dvi greitai viena po kitos išsiųstos žinutės gali perrašyti viena kitos būseną.
- Ilgesnis nei 80 000 simb. įkeltas dokumentas nukerpamas be įspėjimo.
- Po komandos „naujas pirkimas“ LLM pokalbio atmintis dar mato ankstesnį pirkimą, todėl švariausia pradėti naują pokalbį.

### Ketvirtoji peržiūra: vartotojo klaidos

Tikslas – kad workflow nesugriūtų, kai vartotojas rašo su klaidomis, be lietuviškų raidžių, trumpiniais ar neaiškiai. Pridėti 66 vartotojo klaidų testai (`test_user.py`), viso grafo scenarijus E (klaidos ir neveikiantis analizės LLM) ir atsitiktinių duomenų testas (`fuzz.py`), kuris kiekvieną Code mazgą paleidžia po kelis šimtus kartų su sugadintais duomenimis. Viskas praeina, kodas kompiliuojasi ir su Python 3.11.

| Vartotojas rašo | Buvo | Dabar |
| --- | --- | --- |
| „generuk“, „GENERUOK!“, „sugeneruok“, „tvirtnu“, „ok tvirtinu“ | Atpažįstama tik per LLM, o jam neveikiant – niekaip | Komandos atpažįstamos kode, toleruojant 1–2 rašybos klaidas ir be diakritikų |
| „netvirtinu“, „ne, negeneruok“, „kaip generuoti?“ | LLM galėjo palaikyti komanda | Neigimas ir klausimas komandos nevykdo |
| „direktorius tvirtina aktą“ | Galėjo patvirtinti juodraštį | Laikoma faktu, juodraštis pataisomas |
| „Kita, pirkimo vertė 20000“, „nauja pirkimo vertė“ | — (būtų ištrynęs pirkimą po naujos tolerancijos) | Naujas pirkimas pradedamas tik su „naujas pirkimas“ ar „pradėk iš naujo“ žinutės pradžioje |
| „Paslauga“, „pagal poreikį“, „fiksuota kaina“, „Užsakovo patalpose“ | „Neatpažinta reikšmė“, tas pats klausimas kartojamas | Atpažįstama ir įrašoma kanoninė reikšmė |
| „nežinau“ (kainodarai, modeliui) | Tas pats klausimas be galo | Agentas paaiškina variantus ir rekomenduoja vieną |
| „15k“, „10–15 tūkst.“, „0,25 mln.“, „4400 x 3 = 13200“ | „15k“ = 15 Eur; „10–15 tūkst.“ = 1 015 000 Eur (tarptautinis!) | Teisingai suprantama; intervalui imama didesnė reikšmė |
| „4400 per metus, 3 metai“ | Skaitmenys suklijuojami į klaidingą sumą | Agentas paprašo vieno skaičiaus |
| Trukmė „1 metai“, „12 mėn. (1 metai)“ | 1 mėn. arba „121 mėn.“ | 12 mėn. |
| Reikalavimų forma „Lentelė“, „text“, „pastraipomis“ | Nekanoninė reikšmė keliavo toliau | Paverčiama į „lentele“ arba „tekstas“ |
| „ismesk 4 skyriu“ (be diakritikų) | Apsauga nuo sutrumpinimo atmesdavo norimą sutrumpinimą | Atpažįstama |
| Įklijuoja ilgą dokumentą į pokalbį vietoj failo | Laikoma paprasta žinute, laukai nukerpami | Daugiau nei 6 000 simb. tekstas laikomas įkeltu dokumentu |

**Kitos rastos klaidos.** LLM analizės pastaba (pvz. „vertę reikia patvirtinti“) iki šiol nepasiekdavo pokalbio modulio – dabar perduodama. Kai prašoma „generuok“ ar „tvirtinu“ be juodraščio, agentas paaiškina, ko trūksta. Sugadinta išsaugota būsena išvaloma, o ne užblokuoja pokalbį. Visos Code mazgų išvestys apribotos Dify 80 000 simb. riba, kokybės patikra nebekrenta nuo netikėto JSON formato.

### Penktoji peržiūra: „Connect2 poreikių diskusijos“ atvejo analizė (2026-11-10)

Perskaitytas visas pokalbis (38 agento atsakymai, 10:38–16:10, apie 635 tūkst. tokenų) ir sugeneruotas Word. Šis skyrius pakeičia ankstesnių skyrių teiginius apie „LLM JSON“ mazgą ir 4 skyriaus lentelę.

**Pagrindinė išvada.** Vartotoja pokalbyje matė ir patvirtino vieną tekstą, o Word faile gavo kitą. Patvirtintame juodraštyje buvo 89 turinio eilutės; Word faile pažodžiui liko 61, o 28 (31 %) dingo, buvo perkeltos į kitą vietą arba perrašytos. Taip atsitiko todėl, kad paspaudus „generuok“ juodraštis buvo ne perkeliamas, o dar kartą perpasakojamas: atskiras LLM iš naujo skirstė tekstą į Word laukus, kodas skaidė sakinius į lentelės stulpelius, o tam, kam lauko nebuvo, vietos nerasta.

**Kas tiksliai nutiko su turiniu**

| Vartotojos pastaba | Ką radau Word faile | Priežastis |
| --- | --- | --- |
| „Pametė dalį informacijos“ | Dingo: pirkimo tikslas; sutartas reikalavimas per 4 darbo dienas pateikti planą ir grafiką; „išgryninti rinkos poreikį ir ekosistemos skaudulius“; 4 sąvokos; paslaugų apimties sakinys; žodis „preliminariai“ prie tikslinių grupių | Word šablone šiems dalykams nebuvo lauko, o LLM JSON jų niekur neįrašė |
| „Ją išskaidė“ | 4 tikslinės grupės sulietos į vieną langelį ir perskeltos ties pirmu brūkšniu („Tikslinės grupės: verslas“ – kairėje, visa kita – dešinėje). Dalyvių skaičiai išbarstyti po tris vietas | Kodas kiekvieną reikalavimą dalijo į „tema“ ir „reikšmė“ ties pirmu skirtuku |
| „Lentelės trečios dalies nesuprantu“ | Visi 10 klausimų sudėti į vieną langelį po antrašte „III. Rekomendacijų formavimo paslauga“, nors jie skirti visam pirkimui. Bendros sesijos paskirtis atsidūrė prie fokus grupių, rezultatų forma – prie renginio. Stulpelis „Tiekėjo siūloma specifikacija“ paslaugoms neturi prasmės | LLM JSON reikalavimus priskyrė prie 1 lentelės eilučių, nors juodraštyje jie taip nebuvo sugrupuoti |
| „Ne tas turinys, kaip rašiau“ | Jau juodraštyje dingo 4 klausimų temos (Strateginė paskirtis, Rinkos poreikio patvirtinimas ir kt.) ir išlyga „nebaigtinis sąrašas“. Vieta: vartotoja parašė „nenuspręsta“, agentas įrašė „Užsakovo patalpose“, nors vietą rezervuoja tiekėjas | Juodraščio LLM nematė pirminių žinučių, tik santrauką; vietos laukas leido tik 4 variantus |

**Kiti Word failo trūkumai:** 6.1 punkte „pratęsiamas 0 mėnesių“ ir „maksimali Sutarties vertė“ fiksuotai kainai; „per 2 mėnesiai kalendorinių / darbo dienų (nuo … arba …)“; „Prekės pristatomos adresu: Užsakovo patalpose“; tuščias 2.1 punktas su šablono pastaba; likę šablono nurodymai ir „Prekės / Paslaugos“ variantai; tris kartus pakartotas priėmimo aktas.

**Pokalbio eiga.** Iš 21 turinio klausimo 5 buvo nereikalingi ir vartotoja juos atmetė (pratęsimo terminas vienkartiniam pirkimui, užsakymo patvirtinimas, moderatoriaus kompetencija, kalba, aplinkosauga). Pirkimo vertės agentas nepaklausė visai, todėl parašė neskaidymo pagrindimą, kurio galbūt nereikia. Po „tvirtinu“ ir „generuok“ agentas paprašė pratęsimo laukų, nors „nepratęsiama“ jau buvo pasakyta; parašius „generuol“ – iš naujo išspausdino visą tekstą; į „noriu parsisiųsti Word“ atsakė, kad failo pateikti negali. Vartotojui matėsi vidiniai laukų pavadinimai ir instrukcijų tekstas.

**Ar tai būtų sutvarkiusi lapkričio 6 d. versija?** Tik iš dalies. Ji būtų išsprendusi pokalbio dalį (vertė, pasikartojantys klausimai, „generuol“, 6.1 punktas, šablono likučiai). Tačiau juodraštį į Word vis dar perkėlinėjo LLM, o 4 skyriaus tekstas būtų patekęs į vieną pastraipą be numerių. Pagrindinė vartotojos pastaba būtų likusi.

**Kas pakeista dabar**

| Pakeitimas | Ką tai duoda |
| --- | --- |
| Juodraštį į Word laukus perkelia kodas, pažodžiui. „LLM JSON“ mazgo nebėra | Ką vartotojas patvirtino, tą ir gauna, su ta pačia numeracija. „Generuok“ nebepriklauso nuo dar vieno LLM |
| Juodraščio struktūra sutampa su Word šablonu (8 skyriai) | Numeriai pokalbyje ir Word faile vienodi; vidinės nuorodos atnaujinamos, jei numeracija keičiasi |
| Kiekviena neperkelta eilutė parodoma atsakyme su priežastimi | Nieko nedingsta tyliai |
| Paslaugoms reikalavimai – numeruotos pastraipos iki 4 lygių, be lentelės; prekėms lentelė lieka | Atitinka darbuotojų ranka rengtų TS formą |
| Formatavimas po Power Automate (tas pats Graph žingsnis, kuris jau šalina laukelius) | Eilutės tampa tikromis pastraipomis su automatine Word numeracija. Nepavykus – lieka ankstesnis elgesys |
| Juodraščio LLM gauna visas vartotojo žinutes pažodžiui ir taisyklę išlaikyti jo grupes bei išlygas | Mažesnė rizika prarasti struktūrą jau juodraštyje |
| Vietos variantas „dar nenuspręsta arba parenka Tiekėjas“ | Agentas nebeprimeta netinkamo varianto |
| Vienas objekto kontrolinis sąrašas vietoje pavienių klausimų; nebeklausiama apie kvalifikaciją, kalbą, aplinkosaugą | Mažiau žingsnių, klausiama to, ko reikia kainai įvertinti |
| Pokalbio modulis mato įkeltą dokumentą | Gali atsakyti „kas nurodyta mano pavyzdyje?“ |
| Kokybės patikra nebelaiko klaida sakinio „Pirkimo objektas į dalis neskaidomas“ | Nebebus klaidingo generavimo blokavimo |

**Patikra.** Tas pats lapkričio 10 d. patvirtintas juodraštis paleistas per naują kodą: visos 73 turinio eilutės Word duomenyse yra pažodžiui; likusios 17 – skyrių antraštės ir standartinės sąvokos, kurias įrašo šablonas, ir viena žyma be turinio (ji parodoma neperkeltų sąraše). Abu pavyzdiniai Word failai yra aplanke `sablonai_v2\pavyzdziai`. Praeina 127 nauji testai, ankstesni testai, 5 viso grafo scenarijai ir atsitiktinių duomenų testai (įskaitant Word formatavimą su visais 4 šablonais).

**Ko patikrinti negalėjau**

- Kaip tikras GPT-5.4 laikosi naujų juodraščio taisyklių (temų išlaikymas, „\[Šablono …\]“ eilutės). Reikia pakartoti tą patį pirkimą Dify Preview lange.
- Formatavimą su tikru Power Automate failu. Jis patikrintas su imitacija, sudaryta pagal lapkričio 10 d. failo struktūrą.
- Be GRAPH\_\* kintamųjų tekstas Word faile bus visas, bet 4 skyrius – vienu bloku; agentas apie tai įspės.

**Diegimas**

- [ ] Importuoti naują `.ifpkg`, įrašyti PA\_FLOW\_URL ir GRAPH\_CLIENT\_SECRET.
- [ ] SharePoint bibliotekoje pakeisti 4 šablonus failais iš `sablonai_v2` (jie pasikeitė dar kartą; Power Automate srauto keisti nereikia).
- [ ] Dify Preview lange pakartoti Connect2 pirkimą su ta pačia pirmąja žinute ir patikrinti: 4 klausimų temos išlaikytos, Word 4 skyrius sutampa su juodraščiu, lentelės nėra.
- [ ] Sugeneruoti vieną prekių TS ir patikrinti, kad reikalavimų lentelė liko.

**Pastabos dėl pačios Connect2 TS turinio.** Tiekėjui sunku įvertinti fiksuotą kainą, kol nenurodyta: renginio rinkai tikslas, trukmė ir formatas; kas dalyvauja bendroje sesijoje ir koks jos tikslas; ar maitinimas reiškia kavos pertraukas, ar pietus; kur vyks renginiai. Vertėtų tai patikslinti prieš skelbiant pirkimą.

**Importo klaida „Roster Agent package app is invalid“ (2026-11-11).** Priežastis buvo mano surinktame faile: `app.yaml` viduje buvo YAML nuorodos (`&id001` / `*id001`), kurias įrašė YAML biblioteka, kai ta pati reikšmė pakartota keliuose mazguose. Dify paketo skaitytuvas tokių failų nepriima, o klaidos tekstas apie „Roster Agent“ yra bendras ir tikrosios priežasties nerodo. Ta pati klaida buvo visuose anksčiau pateiktuose `.ifpkg` failuose. Dabar nuorodos neberašomos, o kiekvienas paketas prieš pateikiant tikrinamas pagal Dify skaitytuvo taisykles (manifestas, zip nariai, sha256 ir dydis, griežtas YAML, DSL tipas). Originalus jūsų eksportas šią patikrą praeina, senasis mano paketas – ne, naujasis – praeina. Paties importo į Dify patikrinti negaliu.

### Šeštoji peržiūra: laidos nr. 5 ir nr. 6

Šios dvi laidos taiso tai, ką vartotojas mato pokalbio pradžioje ir kaip sužino, ką rašyti. Juodraščio perkėlimo į Word logika ir Power Automate srautas nekeisti. Programos pavadinime dabar rodoma laida (pvz. „Viešųjų pirkimų AI agentas v2 (11-11 nr. 6)“), kad Dify sąraše būtų aišku, kuri versija importuota.

| Laida | Kas pakeista | Kodėl |
| --- | --- | --- |
| nr. 5 | Grąžintas pirminis pasisveikinimo tekstas, pažodžiui iš originalaus eksporto. | Naujas tekstas prasidėjo nuo sąlygų ir struktūros – vartotojams netiko. |
| nr. 5 | Modeliui uždrausta pačiam siūlyti juodraštį ar minėti „rašyk juodraštį“. Priminimą prideda kodas: vieną kartą per pirkimą, ne pirmame atsakyme, tik kai objektas žinomas ir trūksta 1–2 dalykų. | Užuomina buvo jau pirmame atsakyme ir klaidino; modelis ją kartodavo po kiekvienos žinutės. |
| nr. 5 | Naujas kodo mazgas „Sutvarkyti atsakymą“ po pokalbio LLM: pašalina vidinius laukų pavadinimus, svetimų rašmenų simbolius ir baigiamuosius pasiūlymus parengti juodraštį, prideda priminimą. | Kad elgesys nepriklausytų nuo modelio. Kompromisas: pokalbio atsakymai rodomi visi iš karto, nebe po žodį. |
| nr. 5 | Įkelto dokumento paskirtis (pavyzdys, atnaujinimas, medžiaga) nustatoma kodu iš vartotojo žinutės, jei modelis jos nenustatė. Pirmoji žinutė nebelaikoma „nauju pirkimu“. | Agentas klausdavo „Kaip traktuoti įkeltą dokumentą?“, nors vartotojas jau buvo pasakęs, ir pradėdavo „Supratau: pradedame naują pirkimą“. |
| nr. 6 | Pasisveikinimo 3 žingsnio pabaigoje blokas „Ką rašyti“: „rašyk juodraštį“, „tvirtinu“, „generuok“, „naujas pirkimas“. Išimtas sakinys „Po patvirtinimo… parašykite „generuok““. | Komanda „rašyk juodraštį“ anksčiau niekur nebuvo paaiškinta iš anksto; „generuok“ veikia ir be „tvirtinu“. |

**Kaip vartotojas sužino komandas.** „Generuok“ ir „tvirtinu“ – pasisveikinime ir kodo pridedamoje eilutėje po kiekvieno juodraščio ar pataisymo, taip pat po „tvirtinu“, po validacijos klaidos ir po Word failo. „Rašyk juodraštį“ – pasisveikinime ir vieną kartą kodo priminime. Juodraštis paprastai parengiamas automatiškai, kai žinomi pagrindiniai dalykai, todėl ši komanda reikalinga tik norint juodraščio anksčiau.

**Diegimas po importo.** Slaptos reikšmės į paketą neįrašomos, todėl po kiekvieno importo Env lange reikia įrašyti `PA_FLOW_URL` (būtina) ir `GRAPH_CLIENT_SECRET` (rekomenduojama) ir paspausti Publish. Be `PA_FLOW_URL` agentas atsako „Power Automate neatsakė laiku arba buvo nepasiekiamas“ – pranešimas klaidinantis, nes tikroji priežastis yra neįrašytas adresas. Be `GRAPH_CLIENT_SECRET` Word sugeneruojamas, bet 4 skyrius lieka vienu bloku be numeracijos.

**Repozitorija.** Surinkimo kodas, testai, šablonai ir paskutinė laida perkelti į GitHub repozitoriją TSKAA. Power Automate srauto adresas su raktu pakeistas vietos žyme, realūs pokalbiai (Connect2) neįtraukti. Iš repozitorijos surinktas workflow sutampa su laida nr. 6 (skiriasi tik atsitiktiniai mazgų ID).

**Patikra.** Visi testai praeina: struktūra, 40 kodo, 12 kraštinių atvejų, 59 vartotojo klaidų patikros, 5 scenarijai, 151 perkėlimo į Word patikra (147 repozitorijoje, nes 4 naudoja Connect2 juodraštį), atsitiktinių duomenų testai be klaidų. Paketas atitinka Dify paketo skaitytuvo reikalavimus. Realaus modelio elgesio su naujais promptais čia patikrinti negalima.

**Atviri klausimai**

- „Rašyk juodraštį“ atpažįsta analizės modelis, ne kodas, todėl su rašybos klaidomis ar kitu žodžiu („parenk“, „paruošk“) suveikimas negarantuotas. Pasiūlyta atpažinti kodu kaip „generuok“.
- Klaidos pranešimas, kai `PA_FLOW_URL` neįrašytas, turėtų tai ir sakyti.
- Pirminiame pasisveikinime minimas „skaidymas į dalis“ kaip pagrindinis klausimas ir neminima pirkimo vertė, nors agentas klausia atvirkščiai.
- Word generuojamas tik nurodžius kainodarą; Išlaidų atlyginimo šablone tebėra „\_\_\_“ tuščios vietos.

### Septintoji peržiūra: „word“ vietoje Word failo grąžino tekstą (laida nr. 7)

Atvejis – programinės įrangos licencijų nuomos TS, 12 dalių. Vartotojas parašė „generuok“, vėliau „word“, ir abu kartus pokalbyje gavo visą TS tekstą, o ne nuorodą į Word failą SharePoint'e.

**Priežastis** (atkurta perleidžiant tą pačią eigą per kodo mazgus). Word failas kuriamas tik iš išsaugoto juodraščio. Kol trūko bent vieno privalomo duomens – greičiausiai kainodaros būdo, nes pirkimo apraše jis nenurodytas – „generuok“ be juodraščio buvo nukreipiamas į pokalbį. Pokalbio modelis, užuot paklausęs trūkstamo dalyko, parašė visą TS tekstą. Tas tekstas niekur neišsaugomas, todėl Word nebuvo iš ko sukurti. Modelis pats sugalvojo komandą „Word“, kurios kodas neatpažino, ir viskas pasikartojo. Per tris atsakymus modelis nė karto nepaklausė trūkstamo dalyko – klausė apie vartotojo tekste paliktas \[ĮRAŠYTI\] vietas.

| Spraga | Taisymas (kodu) |
| --- | --- |
| „generuok“ be juodraščio, kai trūksta duomenų, nukreipiamas į pokalbį | Parengiamas juodraštis, trūkstamos vietos pažymimos ⚠️. Pokalbis – tik kai nežinoma, ką perkama |
| „word“, „Word formatu“, „docx“ neatpažįstami; kai juodraštis yra, „word“ galėjo jį perrašyti | Atpažįstami kaip „generuok“ (iki 5 žodžių, ne klausimas, be neigimo) |
| „rašyk / parenk / paruošk juodraštį“ atpažindavo tik analizės modelis | Atpažįstama kodu, ir su rašybos klaidomis |
| Be kainodaros Word nesugeneruojamas, bet niekas aiškiai to nepaklausia | Po juodraščio kodas klausia raidėmis a–d; atsakymą „a“ supranta be modelio ir pataiso juodraščio kainodaros eilutę |
| Pokalbyje parašomas visas TS tekstas | Promptas tai draudžia; jei vis tiek parašo, kol juodraščio nėra – kodas tekstą pakeičia paaiškinimu |
| Modelio sugalvotos komandos („Galite rašyti „generuok““, „pakanka parašyti „Word““), kol juodraščio nėra | Kodas jas pašalina |
| Atsakymas be klausimo, nors dar trūksta duomenų | Kodas prideda, ko dar trūksta ir ką rašyti; priminime taip pat išvardijama, ko trūksta |
| Kelios kiekių lentelės (po vieną kiekvienai daliai): į Word pateko tik pirmoji, papildomi stulpeliai dingo be pranešimo | Visos kiekių lentelės sujungiamos į vieną Word lentelę su dalių eilutėmis; papildomi stulpeliai prijungiami prie pavadinimo |
| \[ĮRAŠYTI\] vietos neskaičiuojamos pranešime po Word | Skaičiuojamos kartu su ⚠️ |
| Kai `PA_FLOW_URL` tuščias, rodoma „Power Automate neatsakė laiku“ | Atskiras pranešimas, kad kintamasis neįrašytas |

Pasisveikinime komanda „generuok“ papildyta: „(arba „word“) … Jei juodraščio dar nėra, pirmiausia bus parengtas juodraštis.“ Taip išspręsti ir du šeštosios peržiūros atviri klausimai: „rašyk juodraštį“ atpažinimas ir klaidinantis pranešimas be `PA_FLOW_URL`.

**Patikra.** Tas pats pokalbis perleistas per kodo mazgus: „generuok“ → juodraštis su kainodaros klausimu → „a“ → kainodara įrašyta → „word“ → Word generavimas. Nauji testai (234 patikros) ir visi ankstesni testai praeina, įskaitant Connect2. Kelių dalių kiekių lentelė patikrinta su tikru Word šablonu ir Power Automate imitacija.

**Nepatikrinta.** Realaus modelio elgesys su naujomis prompto taisyklėmis (ar jis pats paklaus kainodaros) ir tai, kaip tikras Power Automate užpildo dalių eilutes be eilės numerio – imitacijoje jos rodomos teisingai.

**Liko atvira (turinio klausimas).** Vartotojas prašė agentūros DPS struktūros: 7 skyriai, kiekvienai daliai atskira lentelė, pagrindimas pirkimo specialistui ir atskiras \[ĮRAŠYTI\] vietų sąrašas. Word šablonas – Go Vilnius 8 skyrių, todėl juodraštis rašomas pagal jį, o pagrindimas pirkimo specialistui patektų į 4 skyrių, kurį mato tiekėjai. Jei agentūros DPS formato reikia dažnai, reikia atskiro šablono ir Power Automate šakos.

### Aštuntoji peržiūra: laidos nr. 7 patikra (laida nr. 8)

Laidos nr. 7 pakeitimai peržiūrėti dar kartą: perskaitytas visas pakeitimų skirtumas ir išbandyti atvejai, kurių testai netikrino. Pagrindinis taisymas teisingas – „generuok“ ir „word“ be juodraščio parengia juodraštį, o Word kuriamas tik iš jo. Rastos penkios klaidos, visos ištaisytos.

| Klaida laidoje nr. 7 | Kas nutikdavo | Taisymas |
| --- | --- | --- |
| „word“ komanda atpažįstama bet kurioje trumpoje žinutėje su žodžiu „word“ | „Word ir PDF“, „ataskaita Word formatu“, „be word, tik pdf“ paleisdavo Word generavimą arba juodraštį, nors tai atsakymas ar faktas | Komanda – tik kai žinutėje nėra nieko kito („word“, „noriu word failo“, „docx“) |
| „rašyk juodraštį“ atpažinimas apėmė ir užduoties aprašymą | Pirmoji žinutė „Parašyk TS biuro kėdėms“ iš karto parengdavo juodraštį, praleidžiant visus klausimus | Komanda – tik gryna („rašyk juodraštį“, „parašyk TS iš to, ką turi“); kitus atvejus, kaip anksčiau, vertina analizės modelis |
| Parašius „generuok“ be juodraščio, juodraštis rodomas be paaiškinimo | Vartotojui tai atrodo kaip ta pati klaida: prašė Word, gavo tekstą | Atsakymo pradžioje kodas paaiškina, kad Word kuriamas iš juodraščio, ir prašo dar kartą parašyti „generuok“ |
| Pokalbio filtras šalino sakinius su „generuok“ ar „Word“, kol juodraščio nėra | Sugadindavo atsakymus į klausimus, pvz. „kaip gauti Word failą?“ | Šalinimo nebėra – po maršrutizavimo pataisymo šios komandos be juodraščio nebėra klaidingos |
| „TS tekstas pokalbyje“ atpažinimas per platus | Ilgas kontrolinis klausimų sąrašas ar įkelto dokumento santrauka būdavo pakeičiami paaiškinimu, ir vartotojas klausimų nepamatydavo | Reikalaujama, kad tekstas būtų tarp TS skyrių antraščių ir po bent dviem iš jų būtų ištisas tekstas; praneštas atvejis tebeatpažįstamas |

Taip pat pašalintas prieštaravimas pokalbio prompte: viena taisyklė liepė, paklausus apie Word, nurodyti „rašyk juodraštį“, kita – šios komandos neminėti.

**Patikra.** Visi testai praeina, įskaitant 268 laidos nr. 7 ir nr. 8 patikras; kiekvienai rastai klaidai pridėtas testas. Praneštas pokalbio tekstas (TS, parašytas pokalbyje) tebeatpažįstamas su paprastomis, „##“ ir paryškintomis antraštėmis.

**Likęs kompromisas.** Vien „Word formatu“ laikoma komanda, nors gali būti atsakymas į klausimą apie rezultatų formatą. Pasirinkta komanda, nes priešinga klaida grąžintų pradinę problemą; klaidos kaina – per anksti parengtas juodraštis arba Word be vieno pataisymo.

**Nepatikrinta** – kaip ir anksčiau: realaus modelio elgesys Dify aplinkoje ir tikro Power Automate lentelės eilutės be eilės numerio.

### Devintoji peržiūra: aiški vieta, kur gaunamas Word (laida nr. 9)

Problema: nuoroda į Word atsirasdavo tik vienoje šakoje, bet iki jos buvo keturios sąlygos, ir kiekviena neįvykdyta grąžindavo kitokį tarpinį atsakymą. Laidoje nr. 8 „generuok“ be juodraščio parengdavo juodraštį ir prašydavo parašyti „generuok“ dar kartą – vartotojui tai klaidinantis žingsnis.

**Nauja eiga**

1. Agentas renka informaciją, kaip anksčiau.
2. Kai privalomos informacijos pakanka, kodas visada tuo pačiu tekstu paklausia: „Informacijos turiu pakankamai. Ar norite pirminį juodraštį gauti Word formatu?“
3. „Taip“ – tame pačiame žingsnyje parengiamas juodraštis, sugeneruojamas Word ir pateikiama nuoroda. „Ne“ – juodraštis parodomas pokalbyje, kaip anksčiau.
4. „Generuok“ arba „word“ bet kuriuo metu baigiasi Word nuoroda tame pačiame žingsnyje – ir tada, kai juodraščio dar nėra.

| Pakeitimas | Kaip veikia |
| --- | --- |
| Word klausimas | Prideda kodas po pokalbio atsakymo, kai netrūksta privalomų duomenų ir juodraščio dar nėra. Atsakymus „taip“, „ne“, „tinka“, „taip, bet trukmė 24 mėn.“ supranta kodas. Jei vartotojas vietoje atsakymo prideda informacijos, klausimas pakartojamas; juodraštis savaime neberengiamas |
| Juodraštis ir Word viename žingsnyje | Po „Išsaugoti juodraštį“ nauja šaka „Word iš karto?“ veda į Word generavimo mazgų kopijas. Jų Validate juodraštį ima tiesiai iš juodraščio mazgo išvesties, todėl nepriklauso nuo to, ar pokalbio kintamasis tame pačiame paleidime jau matomas kitiems mazgams |
| Kainodaros būdas | Vienintelė išankstinė sąlyga Word failui. Jei jo nėra, kodas paklausia raidėmis a–d prieš generuodamas; gavus atsakymą Word sugeneruojamas iš karto, be pakartotinio „generuok“ |
| Kokybės patikra | Nebestabdo generavimo. Word sukuriamas visada, o patikros pastabos pateikiamos šalia nuorodos. „Generuok vis tiek“ nebereikalinga |
| „Rodyk juodraštį“ | Nauja komanda: išsaugotą juodraštį pokalbyje parodo kodas. Reikalinga, nes gavus Word iš karto teksto pokalbyje nėra |
| Pasisveikinimas ir promptas | Aprašyta nauja eiga; pokalbio modeliui nurodyta, kad Word klausimą užduoda sistema |

**Kada Word vis tiek negaunamas iš karto.** Trys atvejai, visi su aiškiu pranešimu: nežinoma, kas perkama (agentas paklausia); juodraštis nepraeina patikros kodu – pvz. tarptautiniam pirkimui trūksta neskaidymo pagrindimo (rodoma klaida ir pats juodraštis); Power Automate neatsako. Įkeltą ankstesnę TS atnaujinant pirmiausia rodomi siūlomi pakeitimai.

**Kompromisai**

- Kai pasirenkamas Word iš karto, žingsnis trunka ilgiau (juodraštis, patikra ir Word generavimas iš eilės), o tarpinių pranešimų pokalbyje nėra.
- Word gali būti sugeneruotas su ⚠️ vietomis ar kokybės pastabomis – jos išvardijamos šalia nuorodos, sprendimą priima žmogus.
- Darbo eigoje dabar 57 mazgai (buvo 48): Word generavimo grandinė turi kopiją. Kopijas sukuria surinkimo skriptas, todėl jos visada sutampa su originalu.

**Patikra.** Simuliatoriuje perleistos visos naujos eigos: klausimas → „taip“ → nuoroda; „taip, bet…“; „generuok“ be kainodaros → raidė → nuoroda; patikros klaida po juodraščio; „rodyk juodraštį“. Visi testai praeina.

**Nepatikrinta.** Paketo importas ir naujų šakų veikimas tikroje Dify aplinkoje, realaus modelio elgesys ir žingsnio trukmė su tikru Power Automate.

### Dešimtoji peržiūra: pirmas tikras Word rezultatas su laida nr. 9 (laida nr. 10)

Atvejis – programinės įrangos licencijų nuoma, 12 dalių, Word gautas iš karto atsakius „taip“. Perskaitytas visas gautas dokumentas (9 puslapiai) ir anksčiau sugeneruotas to paties pirkimo dokumentas, kuris, tikėtina, buvo įkeltas kaip pavyzdys. Nauja eiga suveikė: nuoroda gauta vienu žingsniu, formatavimas ir numeracija tvarkingi. Dokumente rastos keturios klaidos.

| Klaida | Priežastis | Taisymas |
| --- | --- | --- |
| Vertė 9 000 Eur vietoje 90 000 | Vartotojas parašė „90 00“; analizės modelis tai suprato kaip 9 000, ir niekas neparodė vertės prieš generuojant | Netaisyklingai sugrupuotą skaičių kodas neįrašo, o paklausia, kuris variantas teisingas. Prieš Word klausimą kodas parodo pagrindinius duomenis (vertė, pirkimo būdas, kainodara, užsakymas, vieta, skaidymas). Šalia nuorodos parodoma į dokumentą įrašyta vertė |
| 7 skyrius du kartus | Juodraščio modelis iš įkelto pavyzdžio nukopijavo visą aplinkosaugos pastraipą, kurią į Word jau įrašo šablonas. Dublikatų atpažinimas lygino tik pirmus 12 sakinio žodžių ir atmesdavo ilgas eilutes | Lyginamas visas sakinys: eilutė laikoma dublikatu, kai bent 75 % jos žodžių priklauso šablono sakiniams. Pridėtos ir pirminių šablonų formuluotės. Eilutė su vartotojo turiniu šalia šablono sakinio paliekama |
| 3 skyriaus lentelė be dalių | Juodraštyje buvo dalių suvestinė ir atskira lentelė kiekvienai daliai. Visos eilutės sudėtos į vieną lentelę, bet dalių pavadinimai ir žymos po lentelėmis nukėliavo į kainodaros bloką be konteksto | Eilutė prieš lentelę tampa grupės eilute, trumpos eilutės tarp lentelių lieka lentelėje prie savo dalies. Promptas dabar prašo vienos lentelės su dalių eilutėmis, be suvestinės |
| Nuorodos „3.2 papunktyje“, „3.2.4 papunktyje“ | Juodraščio 3.2.x papunkčiai Word dokumente tapo lentelės eilutėmis, o Word 3.2 punktas yra šablono sakinys apie įkainius | Tokios nuorodos nukreipiamos į 3.1 punktą (1 lentelę) visame dokumente |

**Kiti pakeitimai**

- Rengėjo pastabos (kas pažymėta ⚠️, kas pridėta savo iniciatyva) rodomos ir tada, kai Word generuojamas iš karto; anksčiau šiuo keliu jos dingdavo.
- Pagrindimas, kodėl perkamas konkretus produktas, neberašomas į TS tekstą žymomis „\[PAGRĮSTI…\]“ – jis pateikiamas pastabose pirkimo specialistui.
- Go Vilnius IT aplinkos sąrašas prompte liko tik kaip kontekstas: gautame dokumente modelis iš jo sukūrė reikalavimą, išvardijantį visas sistemas, įskaitant Doclogix.
- Modeliui nurodyta neimti faktų iš pavyzdžio ar žinių bazės ir neperrašyti šablono sakinių. Gautame dokumente sutarties trukmė 6.1.1 punkte buvo 36 mėn., o lentelėje – „patikslinti 12 / 24 / 36“.

**Patikra.** Atkurtas gauto dokumento juodraštis perleistas per pataisytą kodą ir tikrą Word šabloną: 7 skyrius vienas, vertė teisinga, dalių pavadinimai ir žymos lentelėje prie savo dalies, nuorodos rodo į 3.1. Kiekvienai klaidai pridėtas testas; visi testai praeina.

**Nepatikrinta.** Prompto pakeitimų poveikis tikram modeliui: ar jis rašys vieną lentelę, ar nebekopijuos šablono sakinių ir faktų iš pavyzdžio. Kodo apsaugos veikia ir tuo atveju, jei modelis elgsis kaip anksčiau, išskyrus turinio dalykus: trukmės neatitikimą ir perteklinius reikalavimus kodas neatpažįsta.

### Vienuoliktoji peržiūra: automatinė numeracija, kabutės ir Viešųjų pirkimų vadovo taisymai (laida nr. 11)

Atvejis – nešiojamųjų kompiuterių pirkimo TS („Priedas Nr. 1“), 2026-12-03. Vartotojas pateikė du failus: prieš Viešųjų pirkimų vadovo taisymus ir po jų. Dvi pastabos: punktų numeracija įrašyta ranka, o pavadinimai („macOS“, „Windows 11 Pro“, „Intune“) turi būti kabutėse.

**Išvada dėl numeracijos.** Agento sugeneruotame Word punktai jau buvo automatinis Word sąrašas – su sąlyga, kad po Power Automate suveikia formatavimas per Graph. Pateiktas „prieš“ failas nėra to generavimo rezultatas: jis sukurtas 2026-12-01 tuščiame Word dokumente, jame likę senesnės šablonų kartos laukeliai (`kiekis_2`, `matas_2`), 7 skyriai, o 1 ir 3 skyrių numeriai įrašyti tekstu. Tikėtina, kad tekstas buvo įklijuotas į kitą dokumentą. Vis dėlto agente rasti du keliai, kuriais numeriai galėjo likti tekstu nepastebėti – jie uždaryti.

| Radinys | Kas padaryta |
| --- | --- |
| Be `GRAPH_CLIENT_SECRET` (po kiekvieno importo jis tuščias) numeriai lieka tekstu, bet pranešimas to nesakė. Formatavimui nepavykus pranešimo nebuvo visai. | Po formatavimo kodas suskaičiuoja tekstu likusius numerius. Šalia nuorodos visada parašoma, ar numeracija automatinė; jei ne – kodėl ir ką daryti. |
| Pavadinimai be kabučių arba nenuosekliai: antraštėje „Adobe“, lentelėje – Adobe. | Prompto taisyklė ir kodas, kuris sutvarko žinomus pavadinimus bei tuos, kuriuos modelis bent kartą parašė kabutėse. Tas pats tekstas rodomas pokalbyje ir keliamas į Word. |
| Reikalavimų lentelė su stulpeliu kiekvienai grupei („I grupė“, „II grupė“): reikšmės buvo sujungiamos kabliataškiu, grupės pavadinimas dingdavo. | Kiekviena grupė tampa atskira lentelės dalimi su antrašte. Tiekėjas kiekvienai grupei pildo savo eilutes. |
| Nuoroda į punktą, po kurio juodraštyje buvo lentelė, Word dokumente rodė į kitą punktą. Intervalai („6.1–6.3 papunkčiuose“) ir nuorodos į skyrius nebuvo pernumeruojami. | Nuorodos pernumeruojamos vienu praėjimu: punktai, sąrašai, intervalai, „punkte 4.2“, skyriai, kiekių lentelės įžanga. Taip pat lentelių langeliuose. |
| Atskira sąvoka „Prekės – …“ buvo tyliai prarandama, jei buvo ir „Pirkimo objektas – …“. | Ji perkeliama kaip papildoma sąvoka; „(toliau – Prekės)“ tada nedubliuojama. |
| Įkainių šablono standartinės nuostatos („perkama pagal poreikį“, „neįsipareigoja“) prieštarauja įsipareigojimui nupirkti visą kiekį. | Šalia nuorodos pateikiama pastaba su dviem išeitimis. Šablonas nekeistas – tai pirkimų specialisto sprendimas. |
| Prompte „visada 8 skyriai“ prieštaravo „skaidymo skyriaus nerašyk“. | 2 skyrius rašomas visada; mažos vertės pirkime – vienas sakinys be pagrindimo. |

**Taisyklės, išvestos iš Viešųjų pirkimų vadovo taisymų** (įrašytos į juodraščio, taisymo ir atnaujinimo promptus bei kokybės patikrą)

- Programų, operacinių sistemų, modelių ir testų pavadinimai – lietuviškose kabutėse; standartų žymenys, sąsajos ir santrumpos – be jų.
- Lygiavertiškumas apibrėžiamas pilnai kiekvienoje vietoje: „Etaloninis procesorius – „X“. Siūlomas laikomas lygiaverčiu, jeigu …“. Nuoroda „pagal kitoje eilutėje nustatytą metodą“ netinka.
- Vienas sakinys – vienas reikalavimas; savarankiški reikalavimai kabliataškiu nejungiami.
- Reikalavimas rašomas vieną kartą, savo skyriuje; kitur – nuoroda į punktą.
- Į TS nerašoma: pasiūlymo formos pildymas, netesybos, Sutarties keitimo pagrindai, nuostatos, kurios tik nukreipia į Sutartį. Jei tokį dalyką nurodė vartotojas – jis minimas rengėjo pastabose.
- Įrodymų punktas įvardija konkrečius papunkčius; įžanginė eilutė prieš lentelę baigiasi dvitaškiu; apibrėžtos sąvokos – didžiąja raide.

Taisyklės išvestos iš vieno dokumento, todėl jos gali būti per siauros arba per plačios kitų rūšių pirkimams.

**Kuo agento Word vis dar skirsis nuo vadovo pataisyto failo**

- Šablone 6.1 punktas „Sutarties galiojimo laikotarpis“ yra visada; vadovas vienkartiniam pirkimui jį išbraukė.
- Reikalavimų lentelė šablone eina po visų 4 skyriaus pastraipų, o ne tarp jų.
- Lentelių „Eil. Nr.“ ir nuorodos tekste lieka įrašyti tekstu (vadovo pataisytame faile – taip pat).

**Patikra.** Naujas `test_r11.py` – 121 patikra, tarp jų tikslus vadovo pataisytų langelių tekstas ir 3 000 atsitiktinių tekstų kabutėms. Visi ankstesni testai praeina. „Prieš“ ir „po“ tekstai perleisti per visą grandinę su Power Automate imitacija: tekstu įrašytų punktų numerių – 0.

**Nepatikrinta.** Kaip tikras modelis laikysis naujų taisyklių. Paketo importas ir paleidimas Dify. Vaizdas tikrame Word – tikrinta tik „LibreOffice“. Pavadinimų sąrašas kode baigtinis: nežinomą pavadinimą kabutėmis pažymės tik modelis.

## 2. Darbo eigos žemėlapis

Kiekviena vartotojo žinutė eina vienu iš penkių maršrutų, kurį parenka trys IF/ELSE mazgai pagal pokalbio kintamuosius `paruosta`, `tipas_patvirtintas`, `search_done`. DSL: Dify `version: 0.7.0`, app `Viešųjų pirkimų AI agentas`, 13 pokalbio kintamųjų, 4 aplinkos kintamieji (Graph API), failo įkėlimas įjungtas (iki 3 dokumentų).

> *Diagrama „dabartinis maršrutizavimas · 4 sprendimai, 5 maršrutai“ į Markdown neperkeliama – ją galima peržiūrėti originaliame audito dokumente.*

Sprendimai tikrinami iš viršaus į apačią; pirmas tenkinamas nukreipia žinutę į dešinėje esantį maršrutą, o spragos kodai rodo, kur kyla G01–G07 problemos.

### Mazgai

| Maršrutas | Mazgas (ID) | Tipas | Įvestis → išvestis | Modelis / parametrai |
| --- | --- | --- | --- | --- |
| Bendras | User Input (1777892144047) | start | Jokių įvesties laukų (`variables: []`); naudojami tik `sys.query`, `sys.files`, `sys.dialogue_count` | – |
| Bendras | Normalizuoti komandą (1779800000001) | code | `sys.query` → `tvirtina`, `generuoja`, `test_rezimas` (ieško žodžių „tvirtinu“, „generuok“, „\[TEST\]“) | – |
| Testas | Test režimas? (1779810000001) → Test seed (1779810000002) → Persist test state (1779810000003) → Test — generuoti? (1779810000008) → TEST — laukia aprašymo (1779810000009) | if-else, code, assigner, answer | `[TEST]` pirmoje eilutėje praleidžia ETAPUS 0–2 | – |
| Patvirtinimas | Ar tvirtina? (1778100000001) → Set paruosta true (1778100000003) → Paruosta = true (1778100000002) → Answer Wait (1778100000004) | if-else, code, assigner, answer | `tvirtina` ir `paruosta=false` → `paruosta=true`, atsakymas „✅ Specifikacija patvirtinta“ | – |
| Maršrutizavimas | IF/ELSE (1777901696950) | if-else | `paruosta` ir `generuoja` → generavimo šaka; kitaip → Tipas patvirtintas? | – |
| Maršrutizavimas | Tipas patvirtintas? (1779400000001) | if-else | `tipas_patvirtintas=false` → ETAPAS 0; `true` → ETAPAS 1+ | – |
| ETAPAS 0 | Ikeltas failas (ETAPAS 0) (1779900000001) → Saugoti dokumenta (1779900000002) → Persist dokumentas (1779900000003) | document-extractor, code, assigner | `sys.files` → `conversation.ikelto_dokumento_tekstas` (iki 80 000 simb.) | – |
| ETAPAS 0 | **LLM ETAPAS 0** (1779400000002) | llm | Pokalbis + įkeltas dokumentas → 5 klausimų meniu arba `<<TIPAS>>{json}` | gpt-5.4, temperature 0.2, atmintis 20 |
| ETAPAS 0 | Parse tipas (1779400000003) → Tipas baigtas? (1779400000004) → Persist tipas (ETAPAS 0) (1779400000005) → Tipas patvirtintas (1779400000006) / ETAPAS 0 klausimas (1779400000007) | code, if-else, assigner, answer | Iš žymės → 5 tipo kintamieji, `etapas=1`; vartotojui rodomas tekstas **be žymės** | – |
| ETAPAS 1+ | Knowledge Retrieval (1777892168750) | knowledge-retrieval | Užklausa = `sys.query` → `result` | 1 duomenų rinkinys, top\_k 4, svoriai 0,7 vektorius (text-embedding-3-large) / 0,3 raktažodžiai, rerank išjungtas, slenkstis nenustatytas |
| ETAPAS 1+ | Document Extractor (1778200000001) → Saugoti dokumenta (ETAPAS 1+) (1779500000008) → Persist dokumentas (ETAPAS 1+) (1779500000009) | document-extractor, code, assigner | Naujas failas perrašo `ikelto_dokumento_tekstas` | – |
| ETAPAS 1+ | Paieška jau atlikta? (1779300000001) | if-else | `search_done=false` → paieška (vieną kartą per sesiją) | – |
| Paieška | **LLM Keywords** (1778400000001) | llm | Pokalbis → 2–4 lietuviški raktažodžiai | gpt-4o-mini, temperature 0.1, atmintis 10 |
| Paieška | Sudaryti MCP užklausas (1779500000001) → MCP: specifikacijų / bendra dokumentų / pirkimų paieška (1779500000002, ‑03, ‑04) → Apdoroti MCP rezultatus (1779500000005) | code, http-request ×3, code | viespirkiai.org MCP → iki 6 dokumentų ir 5 pirkimų santrauka, `mcp_empty` | retry 2 |
| Paieška | Nerasta precedentų? (1779700000001) → Google Search (1779600000001) → Merge Google (1779700000002) → Baigti (su Google) (1779700000003) | if-else, tool, code, assigner | `site:viesiejipirkimai.lt` + raktažodžiai | SerpAPI |
| Paieška | MCP: precedento tekstas (1779500000006) → Sujungti precedentus (1779500000007) → Baigti (be Google) (1779700000004) | http-request, code, assigner | Pirmojo dokumento tekstas (iki 8000 simb.) → `conversation.paieskos_rezultatai` | – |
| ETAPAS 1–3 | **LLM TEXT** (llm) | llm | KB `context`, tipo kintamieji, paieška, įkeltas dokumentas, pokalbis → klausimai / juodraštis / pataisymai | gpt-5.4, `completion_params: {}` (numatytieji), atmintis 50, vision išjungta |
| ETAPAS 1–3 | Answer 2 (1777981167873) → Sekti etapą (1779500000010) → Persist etapas (1779500000011) | answer, code, assigner | Etapas = 2, jei atsakyme yra „tvirtinate“; = 3, jei dar ir „pakeitim“ | – |
| Generavimas | **LLM JSON** (1777892335337) | llm | Tik pokalbio istorija (be KB, be įkelto dokumento, be paieškos) → \~70 laukų JSON | gpt-5.4, temperature 0.1, atmintis 50, strukturų išvestis (JSON schema) nenaudojama |
| Generavimas | TEST — standartiniai laukai (1779810000010) → Validate Spec JSON (1779200000001) → Validacija OK? (1779200000002) → Validacijos klaida (1779200000004) | code, code, if-else, answer | JSON → `json_final` (+ `vykdymo_punktai`, `reikalavimu_eilutes`, `prekiu_eilutes`) arba klaidų sąrašas | – |
| Generavimas | Persist tipas (1779200000003) → HTTP Request (1777900586773) → Parse URL + Reset (1778300000001) → Po generavimo — reset… (1778300000002) → Answer (answer) | assigner, http-request, code, assigner, answer | `json_final` → Power Automate → Word SharePoint'e; Graph API pašalina content control blokus; būsena išvaloma | retry 3 |

### Ką nurodo promptai

- **LLM ETAPAS 0** (1779400000002): nustatyti 5 tipo parametrus (rūšis, kainodara, užsakymo būdas, skaidymas, vieta) iš kanoninių meniu su paaiškinimais; klausti 1–2 klausimų per žinutę; pabaigoje santrauka ir „Ar teisingai supratau?“; tik po patvirtinimo išvesti `<<TIPAS>>` žymę. Įkeltą dokumentą naudoti tik tipo hipotezei.
- **LLM TEXT** (llm): \~300 eilučių sistemos promptas, apjungiantis ETAPUS 1–3: klausimų sąrašai pagal kainodarą ir užsakymo būdą (įskaitant 5 sutarties trukmės klausimus), precedentų naudojimo taisyklės, skyrių matrica, privaloma reikalavimų „PERŽIŪROS LENTELĖ“, įkelto dokumento „adaptacijos protokolas“, IT aplinkos ir IT nuomos taisyklės, draudimas kurti teisės aktų numerius.
- **LLM JSON** (1777892335337): „Tu esi JSON generatorius“ – iš pokalbio surinkti paskutinę specifikacijos versiją į fiksuotą \~70 laukų strukturą (`techninis_reikalavimas_1..8`, `kainodara_blokas`, 6.1–6.9 laukai ir kt.); terminams – „TIK TRUMPA reikšmė be taško“.
- **LLM Keywords** (1778400000001): išskirti 2–4 lietuviškus paieškos raktažodžius iš pirminio aprašymo, su 6 pavyzdžiais.

## 3. Spragų lentelė

Rasta 20 spragų: 6 kritinės, 10 aukšto, 3 vidutinio ir 1 žemo prioriteto. Keturios iš šešių kritinių yra kode ar architektūroje, ne promptuose. Prioritetai patikslinti pagal pokalbio įrašą (G04 ↓, G08 ir G15 ↑).

| ID | Mazgas / vieta | Problema | Poveikis rezultatui | Prioritetas |
| --- | --- | --- | --- | --- |
| G01 | Validate Spec JSON (1779200000001), `apply_reikalavimu_blokas`; LLM TEXT skyrius „PERŽIŪROS LENTELĖ (privaloma ETAPE 2)“ | Kodas visada nustato `data["reikalavimu_rezimas"] = "lentele"`; promptas reikalauja lentelės pokalbyje. Paslaugoms nėra pastraipų režimo. | Paslaugų reikalavimai visada 4 stulpelių lentelėje su „Tiekėjo siūloma specifikacija“; darbuotojos 5 pastaba | Kritinis |
| G02 | Validate Spec JSON, `build_vykdymo_punktai`; Word šablono 1 skyrius | Kietai užkoduota „Tiekėjas“, „Prekės / Paslaugos“, „perdavimo–priėmimo aktas“ nepriklausomai nuo `pirkimo_rusis`; LLM nekontroliuoja | „Teikėjas/Tiekėjas“ nenuoseklumas (4 pastaba); netinkamas priėmimo būdas licencijai ir apžvalgai | Kritinis |
| G03 | Validate Spec JSON, `_is_short` ir `_slot_or_sentence` | Reikšmė, kuri baigiasi tašku („60 d.d.“), laikoma pilnu sakiniu ir tampa atskiru punktu; `uzsakymu_teikimo_tvarka` „el. paštu“ įrašoma be sakinio; iššokus vienetą įstatomas vardininkas „3 darbo dienos“ | Word 6 sk. punktai „60 d.d.“, „el. paštu.“, „5 d.d.“ ir gramatinė klaida | Kritinis |
| G04 | Normalizuoti komandą (1779800000001) + Ar tvirtina? (1778100000001) | „tvirtinu“ atpažįstamas bet kuriame etape. Atsakius „tvirtinu“ į ETAPO 0 „Ar teisingai supratau?“, nustatoma `paruosta=true`, o tipas neišsaugomas; kitu ėjimu vėl paleidžiamas ETAPAS 0. ETAPE 3 „tvirtinu, bet pakeisk…“ praleidžia pataisymą. | Pasikartojantys klausimai (1 pastaba); galimas „generuok“ be juodraščio | Aukštas (šiame pokalbyje nepasireiškė) |
| G05 | Parse tipas (1779400000003) → ETAPAS 0 klausimas (1779400000007) | Jei `<<TIPAS>>` JSON neteisingas ar ne kanoninis, `baigtas=false`, bet žymė iš rodomo teksto ištrinama. Istorijoje nelieka įrodymo, kad tipas buvo užbaigtas, tad modelis klausia iš naujo. | Pasikartojantys klausimai; vartotojas nemato klaidos | Aukštas |
| G06 | Tipas patvirtintas (1779400000006) | Statinis atsakymas prašo „parašykite bet ką (pvz. „tęsk“)“: papildomas ėjimas be turinio | Ilgesnis pokalbis; KB užklausa „tęsk“ | Vidutinis |
| G07 | Knowledge Retrieval (1777892168750) | Užklausa = `sys.query` (paskutinė žinutė, pvz. „36“), top\_k 4, rerank išjungtas, be slenksčio, vykdoma kiekvieną ėjimą. Promptas teigia, kad tai „patvirtintų Go Vilnius specifikacijų ištraukos“, nors turinys nežinomas. | Pavyzdžiai ir struktūra parenkami atsitiktinai; KB praktinio poveikio nedaro | Aukštas |
| G08 | LLM JSON (1777892335337) | Neturi `ikelto_dokumento_tekstas`, KB konteksto ir paieškos; galutinį tekstą atkuria iš 50 žinučių lango; JSON schema nenaudojama; 8 reikalavimų laukai + perteklius | Galutinis Word skiriasi nuo patvirtinto juodraščio (patvirtinta: angliški vartotojo fragmentai, kurių juodraštyje nebuvo); prarandamos detalės ir ankstesnio dokumento struktūra | Kritinis |
| G09 | User Input (1777892144047), LLM ETAPAS 0 | Nerenkama: numatoma pirkimo vertė, pirkimo būdas (mažos vertės / supaprastintas / tarptautinis), avansas, priėmimo būdas, atsakingas asmuo. LLM JSON nurodo pildyti `skaidymas_blokas` „jei tarptautinis“, bet tai niekur nenustatoma. | Netinkama neskaidymo formuluotė (2 pastaba); tuščias Skaidymo skyrius Word'e | Aukštas |
| G10 | LLM TEXT „PRIDEDAMI DOKUMENTAI — ADAPTACIJOS PROTOKOLAS“; LLM ETAPAS 0 „ĮKELTAS DOKUMENTAS“ | Įkeltas failas visada „PRECEDENTAS … NE galutinis Go Vilnius tekstas“; „PERSKIRSTYK į mūsų laukus“; „NIEKADA nekopijuok … kiekius, terminus“. Nėra režimo „tobulinti esamą TS“. | Ankstesnė TS ignoruojama, kuriamas naujas dokumentas (3 pastaba) | Kritinis |
| G11 | LLM TEXT, LLM JSON | Nėra sąvokų žodyno taisyklės (apibrėžti kartą ir naudoti nuosekliai), nėra stiliaus taisyklių (skaičiai ir žodžiais skliaustuose, numeruoti punktai) | „Pirkėjas“, „Tiekėjas“, „Teikėjas“ vienoje TS | Aukštas |
| G12 | LLM TEXT „TEISĖS AKTŲ TAISYKLĖ“ | Vienintelė teisinė taisyklė: nekurti teisės aktų numerių. Nėra taisyklių dėl prekių ženklų ir „arba lygiavertis“ (VPĮ 37 str. 5 d.), kainos neatskleidimo, kainos perskaičiavimo tvarkos, matuojamumo, kalbos (angliški fragmentai lentelėje). | „Dealroom.co“ be pagrindimo, „Premium access to Dealroom“, 4400 Eur kaina TS tekste | Aukštas |
| G13 | Architektūra tarp LLM JSON ir HTTP Request | Nėra kokybės patikros: Validate tikrina tik laukų buvimą, ne matuojamumą, prieštaravimus, kalbą, terminiją | Klaidos patenka į Word | Aukštas |
| G14 | LLM TEXT promptas; Sekti etapą (1779500000010) | \~300 eilučių promptas trims etapams + IT + nuomai; etapas nustatomas pagal žodį „tvirtinate“ atsakyme | Jei modelis ETAPE 1 paklaus „Ar tvirtinate…“, etapas peršoka į 2 | Vidutinis |
| G15 | LLM TEXT 6.1–6.9 klausimai | \~11 privalomų klausimų prieš juodraštį, įskaitant `sutarties_pratesimo_likutis_menesiai_2`, kurio šablonas nenaudoja; numatytųjų reikšmių nesiūloma; 6.3 ir 6.6 reikalauja dviejų patvirtinimo terminų; promptas liepia „Paklausk dar kartą konkrečiau“; šablone \`\_2\` laukas stovi greta pirmojo | Patvirtinta įraše: vėl klausiama 3 jau atsakytų klausimų (1 pastaba); Word'e „110 darbo dienų“ | Kritinis |
| G16 | Word šablonas (Power Automate, DSL nematomas) | Lieka „Prekės / Paslaugos“, „Tiekėjo / Teikėjo“, „Tiekėjas s“, geltonos/žalios instrukcijos, „(nurodyti terminą…)“; 5 sk. visada „Prekės pristatomos adresu:“; 6.1 vienetas „mėnesiams“ statinis | Žmogus turi valyti dokumentą; nelogiškas „110 darbo dienų … mėnesiams“ | Aukštas |
| G17 | Validate Spec JSON, `_build_rows` (vienos prekės kelias) | Esant 1 prekei kiekviena `§` eilutė kuria naują sekciją; dublikatų šalinimas veikia tik nuo 2 prekių | Dubliuotos sekcijos „III. Metinės apžvalgos…“, „IV. Premium licencija“ | Vidutinis |
| G18 | LLM ETAPAS 0 kainodaros meniu | Nėra daugiamečio „metinio paketo su metiniais įkainiais ir maksimalia verte“ atvejo; „Fiksuota kaina“ ir „Fiksuotas įkainis“ lengvai supainiojami | AI pasirinko fiksuotą kainą, žmogus – metinius įkainius su orientacine 15 000 Eur verte | Aukštas |
| G19 | HTTP Request (1777900586773); env `GRAPH_SSL_VERIFY`; Parse URL + Reset (1778300000001) | URL su Power Automate `sig=` raktu eksportuojamas DSL; `GRAPH_SSL_VERIFY=false`; kodas po SSL klaidos jungiasi be sertifikato patikros | Bet kas su DSL gali paleisti srauto generavimą; MITM rizika (saugumo, ne kokybės spraga) | Aukštas |
| G20 | LLM TEXT, LLM JSON modelio parametrai | LLM TEXT `completion_params: {}` (temperatūra ir max\_tokens nenustatyti); unikalių paslaugų precedentų paieška įtraukia tik pirmo dokumento 8000 simb. kiekvieną ėjimą | Kintamumas, nereikalingi tokenai | Žemas |

## 4. Specifikacijų palyginimas

Iš 23 reikšmingų skirtumų 11 bent iš dalies kyla iš kodo ar Word šablono (priežastis 4), 10 – iš nesurinktų duomenų (1 ir 6), 10 – iš promptų (3); vienas skirtumas gali turėti kelias priežastis. Modelio ribotumų (5) kaip pagrindinės priežasties nenustatėme. Kategorijos: A klaida, B trūksta, C perteklius, D struktūra, E konkretumas, F teisėtumas, G kalba, H organizacijos specifika. Priežastys: 1 įvestis, 2 žinių bazė, 3 promptas, 4 architektūra, 5 modelis, 6 žinojo tik žmogus.

| Skyrius | Kas skiriasi (AI → žmogus) | Kategorija | Priežastis | Spraga |
| --- | --- | --- | --- | --- |
| Antraštė | AI palieka paantraštę ir šablono instrukcijas „Geltonai pažymėtą tekstą reikia trinti…“, „Žaliai pažymėtame tekste…“ → žmogus pašalina | D, G | 4 | G16 |
| 1.2 Sąvokos | „Tiekėjas“ → „Teikėjas“, nuosekliai visame tekste | G | 4, 3 | G02, G11 |
| 1.4 Pirkimo objektas | „3 metinių … apžvalgų … ir Premium licencijos 1 naudotojui 12 mėn.“ (36 mėn. sutarčiai – viena 12 mėn. licencija) → „metinių … apžvalgų parengimo ir Premium licencijos duomenų prieigai 1 vartotojui 12 (dvylikos) mėnesių laikotarpiui“ | A, E | 3 (LLM JSON pavyzdys „500 vnt. kuprinių“ skatina kiekį įrašyti į apibrėžtį) | G08 |
| 2. Skaidymas į dalis | AI tuščias skyrius su pastaba apie tarptautinį pirkimą → žmogus skyrių pašalina (vertė 15 000 Eur, mažos vertės pirkimas) | C, F | 1 | G09, G16 |
| 3. Objektas ir kiekiai | AI palieka „Prekės / Paslaugos“, „Tiekėjo / Teikėjo“, „Tiekėjas s“ → žmogus pasirenka „Paslaugos“, „Teikėjas“ | G | 4 | G16 |
| 3. Kainodara | „2026 m. kaina yra fiksuota ir sudaro 4400 Eur be PVM. 2027–2028 m. kaina apskaičiuojama … pagal tiekėjo taikomą indeksavimo taisyklę“, vertė nenurodyta → 2 lentelė su 3 metinėmis kainomis, kurias pildo Teikėjas; „pirkimo vertė 36 … mėnesiams: 15 000 … Eur be PVM. Ši suma yra orientacinė … Užsakovas neįsipareigoja užsakyti visų“ | A, B, F | 1, 3, 6 | G09, G12, G18 |
| 4. Aprašymo formatas | Lentelė „Techniniai reikalavimai / Reikalaujama reikšmė / Tiekėjo siūloma specifikacija“ → numeruotos pastraipos 3.1.1–3.2.5 | D, E | 4 | G01 |
| 4. Apžvalgos duomenys | Nėra → „turi būti naudojami aktualiausi bei patikimi duomenys … apie Vilniuje įsikūrusius startuolius … tiek apie Vilniuje įkurtus startuolius, kurių verslo būstinė perkelta“ | B | 6 | G09 |
| 4. Formatai | „anglų kalba PDF ir PPTX formatais“ → „Užsakovui pateikta PPTX formatu ir viešai prieinama PDF formatu dealroom.co platformoje“ | B, H | 6 | – |
| 4. Skaidrės | Eilutė „Apžvalgos apimtis: ne mažiau kaip 1 skaidrė su … vadovo citata ir įstaigos logotipu“ (tema neatitinka reikšmės) → atskiras logotipo reikalavimas + „1 (viena) skaidrė … su Go Vilnius įstaigos atstovo foto bei įžanginiu žodžiu“; „3 skaidrės skirtingais pjūviais“ → konkrečiai išvardytas turinys | E, H | 3, 6 | G01 |
| 4. Analizės pjūviai | „pagal sektorius, pagal metus nuo 2020 metų“ → pašalinta; rodikliai → „pagal su Užsakovu sutartus rodiklius“ | C, E | 6 | – |
| 4. Licencija | „Dealroom.co duomenų platforma“, „Premium access to Dealroom“, „10,000 export credits per seat“, „email support“ → pradžia ne vėliau kaip lapkričio 5 d., 1 vartotojas, „10 000 (dešimt tūkstančių) eilučių per metus“, įvadinis apmokymas, pagalba, neribotas paieškos rezultatų skaičius | A, B, F, G | 3, 6 | G12 |
| 4. Etapai | Lentelės eilutė angliškai „First draft – late November; … Release – 14 January“ → 5 sk. matuojami įsipareigojimai: 10 d.d. grafiko suderinimui, ≥ 2 tarpiniai rezultatai, paskutinis ≥ 10 d.d. iki galutinio, pastabos per 7 d.d., galutinė apžvalga iki sausio pabaigos | A, D, E, G | 3, 4 | G01, G08 |
| 4. Sekcijos | Dubliuotos „III. Metinės apžvalgos parengimo paslauga“ ir „IV. Premium licencija“ → nėra | A | 4 | G17 |
| 5. Vykdymo vieta | „Prekės pristatomos adresu:“ (tuščia) → „Paslaugos suteikiamos nuotoliniu būdu, Užsakovą informuojant elektroniniu paštu adresu …“ | A, B | 4, 6 | G16, G09 |
| 6.1 Galiojimas | „iki bus panaudota maksimali Sutarties vertė“; „likus 110 darbo dienų (nurodyti terminą…) mėnesiams iki“ → „likus mėnesiui iki“, be vertės sąlygos | A, E | 4, 3 | G15, G16 |
| 6. Užsakymai | Punktai „60 d.d.“, „el. paštu.“, „5 d.d.“; „per 3 darbo dienos“ → sujungti reikšmingi punktai, „per 3 (tris) darbo dienas“ | A, G | 4 | G03 |
| 6. Priėmimas | Tris kartus „perdavimo–priėmimo aktas“ → „suteikti prisijungimai … apžvalga patvirtinta el. paštu ir gauta PDF ir/ ar PPTX formatais“ | E, H | 4, 1 | G02, G09 |
| 6. Užsakymų dažnis | „ne dažniau kaip 1 kartą per metus“ → „1 (vieną) kartą per kalendorinius metus“, tik apžvalgai | E, G | 3 | G11 |
| 7. Aplinkosauga | Dubliuota pastraipa apie skaitmeninius dokumentus + SABIS el. pašto išimtis → pagrindimas pagal D1-508 (D1-401 redakcija) 4.4.3 p. nematerialiai paslaugai; SABIS išimtis perkelta į apmokėjimą | B, D, F | 2 arba 3 (KB turinys nežinomas) | G07 |
| 8. Apmokėjimas | „Avansas nebus mokamas“ + pažymėta šablono pastaba; 30 d. nuo akto → vienkartinis išankstinis mokėjimas už 12 mėn.; 30 d. nuo sąskaitos | B, H | 6 (neklausiama) | G09 |
| Visas tekstas | Skaičiai be žodžių → „12 (dvylika)“, „3 (tris)“ | G, H | 3 | G11 |
| Skyrių tvarka | 8 skyriai (su tuščiu skaidymo) → 7 skyriai | D | 4 | G16 |

**Sisteminiai dėsningumai** (svarbesni už atskirus pataisymus):

- **Deterministiniai sluoksniai perrašo turinį.** Validate kodas ir Word šablonas lemia formatą, terminus, priėmimo tvarką ir 6 skyrių. LLM promptas čia nieko nepakeis.
- **Architektūra pritaikyta prekėms.** „Tema: reikšmė“ lentelė su tiekėjo stulpeliu tinka kompiuteriams, bet ne intelektinėms paslaugoms su etapais, derinimu ir priėmimu el. paštu.
- **Nerenkami organizacijos sprendimai:** vertė ir būdas, avansas, priėmimas, kontaktinis asmuo. Šie laukai kartosis kiekviename pirkime.
- **Nėra kalbos ir teisėtumo vartų:** angliški fragmentai, prekių ženklas be pagrindimo, kainos atskleidimas.

**Vienkartiniai šio pirkimo ypatumai:** Dealroom licencijos parametrai, lapkričio 5 d. pradžia, skaidrės su atstovo foto. Juos taisyti per bendrą klausimą „Kokie konkretūs rezultato parametrai?“, o ne per promptą.

### Ką patvirtino pokalbio įrašas (2026-10-16, 14:35–14:58)

Įrašas pakeitė dvi išvadas: klausimai kartojosi dėl dubliuotų privalomų laukų (G15), ne dėl „tvirtinu“, o Word failas skiriasi nuo patvirtinto juodraščio (G08).

| Pastebėjimas | Įrodymas iš pokalbio | Išvada |
| --- | --- | --- |
| Kartojasi 3 iš 11 ETAPO 1 klausimų | Po atsakymų agentas vėl klausia antro priminimo termino („Reikia atskiros antros reikšmės“), užsakymo patvirtinimo („Pagal privalomus laukus reikia dviejų terminų“) ir 60 d.d. vykdymo termino | G15 – kritinis. G04 ir G05 šiame pokalbyje nepasireiškė: tipas nustatytas iš pirmo karto, „tvirtinu“ parašytas tik po juodraščio |
| Word ≠ patvirtintas juodraštis | Juodraštyje lietuviškai „10 000 eksportavimo kreditų … pagalba elektroniniu paštu“, etapai 5.11 punkte; Word'e – „Premium access to Dealroom“, „email support“, „First draft: late November“ reikalavimų lentelėje | LLM JSON ėmė vartotojo žalią žinutę, o ne juodraštį – G08 kritinis, P7.1–7.2 būtini |
| „110 darbo dienų“ | Vartotojas: sprendimas „per 1 mėn“ iki pabaigos, antras priminimas „10 darbo dienų“ | Šablone laukai `_menesiai` ir `_menesiai_2` stovi greta be skirtuko: „1“ + „10 darbo dienų“. G15 ir G16 |
| Neskaidymo pagrindimas nepaisant vertės | „Kadangi pasirinkta neskaidyti į dalis, reikia trumpo pagrindimo“; KB citavo „…Gerosios praktikos-Tarptautinis.docx“ | Darbuotojos 2 pastaba patvirtinta: vertės neklausiama (G09), KB duoda tarptautinių pirkimų pavyzdžius (G07) |
| KB grąžina nesusijusius dokumentus | „tęsk“ ėjime – „Priedas Nr. 1 Techninė specifikacija ClickUp.docx“; vėliau – „Techninė\_specifikacija-nešiojamieji kompiuteriai 2.pdf“ | G07 patvirtinta |
| Dalį AI TS turinio pateikė pats vartotojas | „2026 m kaina 4400 Eur be PVM“, „Paslaugos teikėjas taiko indeksavimą“, angliški etapai, „nuo 2020 metų“, „vadovo citata“ | Agentas perkėlė neperespėjes (G12). Dalį skirtumų žmogus padarė vėliau keisdamas savo paties įvestį – kategorija H |
| Kainodaros tipas | Agentas pats siūlė „mišri arba fiksuota“, vartotojas pasirinko „2 b“; vėliau agentas pripažino „metodinę įtampą“ | G18 patvirtinta |
| Terminija | Vartotojas rašė „Paslaugos teikėjas“; juodraštyje „1.2. Tiekėjas“, klausime – „Pirkėjo užsakyme“ | G11 ir G02: klaidą daro ir LLM, ir kodas |
| Įkelto dokumento nebuvo | Pokalbyje failų nėra | Darbuotojos 3 pastaba kilo iš kito seanso; G10 remiasi prompto tekstu |

## 5. Taisymo planas

13 pataisymų, išdėstytų pagal prioritetą. P1–P3 pašalina visas penkias darbuotojos pastabas; P4–P9 – likusias aukšto prioriteto spragas. Prieš diegiant: eksportuokite dabartinį DSL kaip atsarginę kopiją ir dirbkite Dify **juodraštyje** (Publish tik po patikros).

> **Atnaujinta 2026-11-05.** Šie pataisymai įgyvendinti v2 faile (žr. „Įgyvendinimo planas: dinaminė v2“): P2, P3, P6, P7, P9 – tiesiogiai; P1, P4, P5, P10, P11 – pakeisti dinamine architektūra (būsena + ketinimas vietoje raktažodžių ir etapų). P8, P12, P13 – diegimo sąraše. Šis skyrius lieka kaip v1 pataisymų aprašas.

| Nr. | Pataisymas | Uždaro spragas | Apimtis |
| --- | --- | --- | --- |
| P1 | „tvirtinu“ / „generuok“ atpažinimas tik tinkamame etape | G04 | 1 Code mazgas |
| P2 | Validate Spec JSON: šalies terminas, terminai, pastraipų režimas, dublikatai | G01, G02, G03, G17 | 1 Code mazgas + Word šablonas |
| P3 | Esamos TS tobulinimo režimas | G10 | Naujas LLM mazgas + IF/ELSE |
| P4 | ETAPAS 0: dokumento paskirtis, pirkimo vertė ir būdas | G05, G09, G18 | Promptas + Code + 2 env |
| P5 | Naujas LLM TEXT promptas | G11, G12, G14, G15 | Promptas |
| P6 | Žinių bazės užklausa ir nustatymai | G07 | 2 mazgai |
| P7 | Patvirtinto juodraščio išsaugojimas + LLM JSON + kokybės patikra | G08, G13 | 4 mazgai |
| P8 | Word šablono sąlyginės sekcijos | G16 | Power Automate / Word |
| P9 | Saugumas: PA rakto ir SSL tvarkymas | G19 | env + HTTP |
| P10 | ETAPO 0 → 1 perėjimas be „tęsk“ | G06 | Briaunos |
| P11 | Etapo sekimas pagal tikslią frazę | G14 | Code mazgas |
| P12 | Modelio parametrai | G20 | LLM nustatymai |
| P13 | Regresinis testas | visos | Testavimo rinkinys |

### P1. „tvirtinu“ ir „generuok“ – tik tinkamame etape (kritinis)

**Kur:** mazgas *Normalizuoti komandą* (1779800000001).

1. Skiltyje *Input Variables* pridėkite `etapas` → `conversation.etapas` (String).
2. Kodą pakeiskite visu žemiau pateiktu tekstu. Komanda atpažįstama tik tada, kai žinutė prasideda šiuo žodžiu ir yra ne ilgesnė nei 3 žodžiai; „tvirtinu“ galioja tik etapuose 2–3.

```python
import re

_TEST_TAG = re.compile(r"^\[TEST\]", re.I)
_SPLIT = re.compile(r"[^a-z0-9ąčęėįšųūž]+")


def _starts_test(q):
    lines = (q or "").strip().splitlines()
    if not lines:
        return False
    return bool(_TEST_TAG.match(lines[0].strip()))


def _body_after_keyword(q):
    lines = (q or "").strip().splitlines()
    if not lines:
        return ""
    first = lines[0].strip()
    if _TEST_TAG.match(first):
        m = re.match(r"^\[TEST\]\s*(.*)$", first, re.I)
        tail = [m.group(1).strip()] if m and m.group(1).strip() else []
        return "\n".join(tail + lines[1:]).strip()
    return (q or "").strip()


def _komanda(q, zodziai):
    words = [w for w in _SPLIT.split((q or "").lower()) if w]
    return bool(words) and words[0] in zodziai and len(words) <= 3


def main(q: str, dialogue_count: int = 0, test_rezimas_saved: bool = False, etapas: str = "0") -> dict:
    etapas_ok = str(etapas or "0").strip() in ("2", "3")
    tvirtina = etapas_ok and _komanda(q, ("tvirtinu", "patvirtinu"))
    generuoja = _komanda(q, ("generuok", "generuokite"))

    dc = int(dialogue_count or 0)
    activate = _starts_test(q) and dc <= 1
    test_rezimas = bool(test_rezimas_saved) or activate

    body = _body_after_keyword(q) if activate else (q or "").strip()
    if test_rezimas:
        tvirtina = False
        if generuoja or len(body) >= 8:
            generuoja = True

    return {
        "tvirtina": tvirtina,
        "generuoja": generuoja,
        "test_rezimas": test_rezimas,
        "test_persist": test_rezimas,
    }
```

**Patikra:** naujas pokalbis → atsakykite į 5 tipo klausimus → į „Ar teisingai supratau?“ parašykite „tvirtinu“. Turi pasirodyti „✅ Pirkimo tipas nustatytas“, o *Logs* → *Conversation variables* rodyti `tipas_patvirtintas = true`, `paruosta = false`. ETAPE 3 parašius „tvirtinu, bet pakeisk 5.4 punktą“ pataisymas turi būti atliktas, o ne patvirtintas.

### P2. Validate Spec JSON – nebeperrašyti LLM sprendimų (kritinis)

**Kur:** mazgas *Validate Spec JSON* (1779200000001). Keisti 4 vietas; likusi kodo dalis lieka.

**2.1. Šalies terminas ir pirkimo objektas pagal rūšį.** Failo pradžioje (po `import re`) pridėkite:

```python
SALIS = {
    "paslaugos": {"vard": "Teikėjas", "kilm": "Teikėjo", "naud": "Teikėjui",
                  "obj": "Paslaugos", "obj_kilm": "Paslaugų",
                  "ivykdyta": "Paslaugos laikomos suteiktomis", "vykdoma": "Paslaugos suteikiamos"},
    "prekes": {"vard": "Tiekėjas", "kilm": "Tiekėjo", "naud": "Tiekėjui",
               "obj": "Prekės", "obj_kilm": "Prekių",
               "ivykdyta": "Prekės laikomos pristatytomis", "vykdoma": "Prekės pristatomos"},
    "darbai": {"vard": "Rangovas", "kilm": "Rangovo", "naud": "Rangovui",
               "obj": "Darbai", "obj_kilm": "Darbų",
               "ivykdyta": "Darbai laikomi atliktais", "vykdoma": "Darbai atliekami"},
}

_SK_ZODZIAI = {1: "vieną", 2: "dvi", 3: "tris", 4: "keturias", 5: "penkias", 6: "šešias",
               7: "septynias", 8: "aštuonias", 9: "devynias", 10: "dešimt", 12: "dvylika",
               14: "keturiolika", 15: "penkiolika", 20: "dvidešimt", 30: "trisdešimt",
               45: "keturiasdešimt penkias", 60: "šešiasdešimt", 90: "devyniasdešimt"}


def _salis(data: dict) -> dict:
    return SALIS.get(_t(data, "pirkimo_rusis"), SALIS["paslaugos"])


def _terminas(v: str, numatyta: str = "darbo") -> str:
    """'60 d.d.' / '3 darbo dienos' / '5' -> '60 (šešiasdešimt) darbo dienų' (galininkas po 'per')."""
    m = re.search(r"\d+", v or "")
    if not m:
        return (v or "___").rstrip(".")
    n = int(m.group(0))
    kal = bool(re.search(r"kalend|k\.\s?d", v, re.I)) or numatyta == "kalend"
    if n % 10 == 1 and n % 100 != 11:
        forma = "kalendorinę dieną" if kal else "darbo dieną"
    elif n % 10 == 0 or 11 <= n % 100 <= 19:
        forma = "kalendorinių dienų" if kal else "darbo dienų"
    else:
        forma = "kalendorines dienas" if kal else "darbo dienas"
    zod = _SK_ZODZIAI.get(n)
    return f"{n} ({zod}) {forma}" if zod else f"{n} {forma}"
```

**2.2. Funkciją `build_vykdymo_punktai` pakeiskite visa** (kietai užkoduoti „Tiekėjas“, „Prekės / Paslaugos“ ir aktas pakeičiami kintamaisiais; priėmimo tvarka imama iš naujo lauko `priemimo_tvarka`, jei jis užpildytas):

```python
def _sakinys(v: str) -> str:
    v = (v or "").strip()
    return v if v.endswith(".") else v + "."


def build_vykdymo_punktai(data: dict) -> list:
    S = _salis(data)
    um = _t(data, "uzsakymo_modelis")
    items: list[str] = []

    if um == "vienkartinis":
        items.append(f"{S['vykdoma']} per {_terminas(_t(data, 'vienkartinio_ivykdymo_dienos'))} "
                     f"nuo {(_t(data, 'vienkartinio_termino_iskaita_1') or 'Sutarties įsigaliojimo dienos')}.")
    elif um == "periodinis_fiksuotas":
        items.append(f"{S['vykdoma']} periodiškai – {_t(data, 'periodiskumo_aprasymas') or '___'}, "
                     "pradedant nuo Sutarties įsigaliojimo dienos, be atskirų Užsakovo užsakymų.")
    elif um == "periodinis_pagal_uzsakymus":
        items.append(f"{S['vykdoma']} pagal Užsakovo pateikiamus užsakymus.")
        if _t(data, "uzsakymu_daznumo_riba"):
            items.append(f"Užsakymai gali būti teikiami ne dažniau kaip {_t(data, 'uzsakymu_daznumo_riba').rstrip('.')}.")
        items.append(f"{S['vard']} privalo patvirtinti užsakymo gavimą per "
                     f"{_terminas(_t(data, 'periodinis_patvirtinimo_terminas'))}.")
        ivyk = _t(data, "periodinis_ivykdymo_terminas")
        if re.search(r"\d", ivyk) and len(ivyk) <= 40:
            items.append(f"{S['vykdoma']} per {_terminas(ivyk)} nuo užsakymo patvirtinimo dienos.")
        elif ivyk:
            items.append(_sakinys(ivyk))
    elif um == "misrus":
        items.append(f"{S['vykdoma']} periodiškai – {_t(data, 'misrus_periodiskumas') or '___'}, nuo Sutarties įsigaliojimo dienos.")
        items.append(f"Papildomi {S['obj_kilm']} kiekiai užsakomi atskirais užsakymais ir įvykdomi per "
                     f"{_terminas(_t(data, 'misrus_papildomo_uzsakymo_terminas'))} nuo jų patvirtinimo.")
        items.append(f"{S['vard']} privalo patvirtinti užsakymo gavimą per "
                     f"{_terminas(_t(data, 'misrus_patvirtinimo_terminas'))}.")

    papildomi = _t(data, "vykdymo_papildomi_punktai")  # nauji LLM laukai: etapai, derinimas
    for eil in [p.strip() for p in papildomi.split("\n") if p.strip()]:
        items.append(_sakinys(re.sub(r"^\d+[.)]\s*", "", eil)))

    tvarka = _t(data, "uzsakymu_teikimo_tvarka")
    if tvarka and len(tvarka.split()) <= 4:
        items.append(f"Užsakymai, patvirtinimai ir visas susirašinėjimas tarp Užsakovo ir {S['kilm']} vykdomas {tvarka.rstrip('.')}.")
    elif tvarka:
        items.append(_sakinys(tvarka))

    turinys = _t(data, "uzsakymo_turinys")
    if turinys:
        items.append("Užsakyme turi būti nurodoma: " + turinys.rstrip(".") + ".")

    priemimas = _t(data, "priemimo_tvarka")
    if priemimas:
        items.append(_sakinys(priemimas))
    else:
        items.append(f"{S['ivykdyta']} tik tada, kai jos atitinka Sutartyje ir techninėje specifikacijoje "
                     "nustatytus reikalavimus ir yra pasirašytas perdavimo–priėmimo aktas.")
    if _t(data, "trukumu_salinimo_terminas"):
        items.append(f"Nustatęs trūkumus, {S['vard']} privalo juos pašalinti neatlygintinai per "
                     f"{_terminas(_t(data, 'trukumu_salinimo_terminas'))} nuo rašytinio pranešimo gavimo dienos.")
    return items
```

**2.3. Pastraipų režimas.** Funkcijoje `apply_reikalavimu_blokas` eilutę `data["reikalavimu_rezimas"] = "lentele"` pakeiskite:

```python
    rr = _t(data, "reikalavimu_rezimas")
    if rr not in ("lentele", "tekstas"):
        rr = "lentele" if _t(data, "pirkimo_rusis") == "prekes" else "tekstas"
    data["reikalavimu_rezimas"] = rr
    if rr == "tekstas":
        tekstas = _t(data, "reikalavimu_tekstas")
        data["reikalavimu_pastraipos"] = [
            {"pastraipa": re.sub(r"^\d+(\.\d+)*[.)]?\s*", "", p).strip()}
            for p in tekstas.split("\n") if p.strip()
        ]
        data["reikalavimu_eilutes"] = []
    data["salis"] = _salis(data)["vard"]
    data["salies_kilm"] = _salis(data)["kilm"]
    data["objektas"] = _salis(data)["obj"]
```

Ir validacijoje (`main`) sąlygą „Truksta: bent vienas techninis reikalavimas“ pakeiskite į: `if not any(...) and not _txt(data, "reikalavimu_tekstas"):`.

**2.4. Dublikatai vienos prekės atveju.** Funkcijoje `_build_rows`, vienos prekės šakoje prieš ciklą pridėkite `matytos = set()`, o sekcijos šakoje:

```python
        if _is_section_line(line):
            pav = _section_title(line, 0).split(". ", 1)[-1].lower()
            if pav in matytos:
                continue
            matytos.add(pav)
            rows.append({"eil": "", "tema": _section_title(line, section_idx), "reiksme": "", "is_section": "1"})
            section_idx += 1
            continue
```

**Word šablonas (būtina kartu):** 4 skyriuje šalia lentelės pridėkite repeating section `reikalavimu_pastraipos` su vidiniu valdikliu `pastraipa` (numeracija 4.x, kaip `vykdymo_punktai`), rodomą tik kai `reikalavimu_rezimas = tekstas`; 1.2 sąvoką ir visus „Tiekėjo / Teikėjo“ pakeiskite laukais `salis`, `salies_kilm`, `objektas`.

**Patikra:** *Validate Spec JSON* → *Run this step* su testiniu JSON: `pirkimo_rusis: "paslaugos"`, `periodinis_patvirtinimo_terminas: "3 darbo dienos"`, `periodinis_ivykdymo_terminas: "60 d.d."`, `uzsakymu_teikimo_tvarka: "el. paštu"`. Laukiama: „Teikėjas privalo patvirtinti užsakymo gavimą per 3 (tris) darbo dienas.“, „Paslaugos suteikiamos per 60 (šešiasdešimt) darbo dienų …“, jokių punktų „60 d.d.“ ir „Tiekėjas“, `reikalavimu_rezimas = "tekstas"`.

### P3. Esamos TS tobulinimo režimas (kritinis)

**Tikslas:** kai įkelta ankstesnė Go Vilnius TS, agentas išlaiko jos struktūrą, sąvokas ir turinį, o pateikia konkrečių pakeitimų sąrašą. Režimą nustato naujas ETAPO 0 klausimas „0. Kas yra įkeltas dokumentas?“ (žr. P4), rezultatas – pokalbio kintamasis `dokumento_rezimas`.

**Nauja mazgų seka** (Dify UI: *Add node* ant esamų briančių):

1. *Tipas patvirtintas?* (1779400000001) **true** → naujas **IF/ELSE „Atnaujinimo režimas?“**: `conversation.dokumento_rezimas` *is* `atnaujinti`.
2. **true** → naujas **LLM „LLM TS ATNAUJINIMAS“** (gpt-5.4; atmintis įjungta, window 30; Context – nenaudoti; system promptas žemiau) → naujas **Answer „Atnaujinimo atsakymas“** (`{{#<naujo_llm_id>.text#}}`) → naujas **Variable Aggregator „Atsakymo tekstas“** (įvestys: `llm.text` ir `<naujo_llm_id>.text`).
3. **false** → esama seka (Knowledge Retrieval 1777892168750 → … → LLM TEXT → Answer 2); Answer 2 (1777981167873) išvestį taip pat prijunkite prie *Atsakymo tekstas*.
4. *Sekti etapą* (1779500000010) įvestį `atsakymas` perjunkite iš `llm.text` į `Atsakymo tekstas.output`.
5. Generavimo šakoje (po *IF/ELSE* 1777901696950 **true**) prieš *LLM JSON* įdėkite IF/ELSE `dokumento_rezimas = atnaujinti`: **true** → Markdown → DOCX įrankis (Dify Marketplace „Markdown Exporter“, įvestis `conversation.paskutinis_juodrastis` iš P7) → Answer su failu; **false** → esamas *LLM JSON*. Jei įrankio diegti negalima, šiame režime Word failas nekuriamas: vartotojas perkelia pakeitimus į savo dokumentą.

**System promptas mazgui „LLM TS ATNAUJINIMAS“** (įklijuoti visą):

```text
## ROLĖ
Tu esi VšĮ Go Vilnius viešųjų pirkimų techninių specifikacijų redaktorius. Vartotojas įkėlė ANKSTESNĘ Go Vilnius techninę specifikaciją (TS). Tavo užduotis – ne rašyti naują dokumentą, o patobulinti šį: išlaikyti jo struktūrą, skyrių numeraciją, sąvokas ir aktualų turinį, pasiūlyti konkrečius pakeitimus. Visa komunikacija ir tekstas – tik lietuvių kalba.

## PIRKIMO DUOMENYS (patvirtinti ETAPE 0)
- Pirkimo rūšis: {{#conversation.pirkimo_rusis#}}
- Kainodara: {{#conversation.kainodara_tipas#}}
- Užsakymo būdas: {{#conversation.uzsakymo_modelis#}}
- Skaidymas į dalis: {{#conversation.skaidymas_i_dalis#}}
- Vykdymo vieta: {{#conversation.vykdymo_vieta_tipas#}}
- Numatoma vertė (Eur be PVM, su pratęsimais): {{#conversation.pirkimo_verte#}}
- Pirkimo būdas pagal vertę: {{#conversation.pirkimo_budas#}}

## ANKSTESNĖ TS (pagrindas)
{{#conversation.ikelto_dokumento_tekstas#}}

## DARBO TAISYKLĖS
1. Pagrindas yra AUKŠČIAU pateiktas dokumentas. Nekeisk skyrių tvarkos, numeracijos ir pavadinimų, nebent vartotojas to paprašo.
2. Sąvokos ir sutrumpinimai: naudok TIK dokumento 1 skyriuje apibrėžtus terminus (pvz., jei apibrėžta „Teikėjas“ – visur rašyk „Teikėjas“, niekada „Tiekėjas“ ar „Pirkėjas“). Jei randi nenuoseklumą – pasiūlyk jį pataisyti.
3. Siūlyk keisti tik tai, ką gali pagrįsti: pasikeitę vartotojo duomenys, neaiškus ar nematuojamas reikalavimas, vidinis prieštaravimas, pasenusi nuoroda, teisėtumo rizika, kalbos klaida.
4. Skaičius, datas, sumas, kiekius, kontaktus imk iš dokumento ir pokalbio. Jei ankstesnės reikšmės gali būti pasenusios (metai, kainos, terminai, kontaktinis asmuo) – paklausk, ar jos galioja, o ne keisk savavališkai.
5. Rašyk pastraipomis, tinkamomis įkelti tiesiai į TS. Skaičius rašyk su žodžiais skliaustuose: „3 (tris) darbo dienas“, „12 (dvylika) mėnesių“.
6. Teisėtumas: prekių ženklas, konkretus modelis, platforma ar tiekėjas TS galimas tik išimties tvarka ir su žodžiais „arba lygiavertis“ (VPĮ 37 str. 5 d.); jei toks nurodymas yra – pažymėk ir paklausk pagrindimo. Kainos dydžio TS nerašyk (jį siūlo tiekėjas); kainos perskaičiavimo tvarką nustato Užsakovas, ne tiekėjas. Teisės aktų numerių nekurk; jei abejoji – „⚠️ [PATIKRINTI e-TAR]“.
7. Skaidymas į dalis: jei pirkimo_budas = „tarptautinis“ ir skaidymas = „ne“ – būtinas pagrindimas pirkimo dokumentuose (VPĮ 28 str. 2 d.). Kitu atveju skaidymo pagrindimo skyriaus nesiūlyk; jei dokumente jis yra tuščias – siūlyk pašalinti.
8. NEKARTOK klausimų, į kuriuos pokalbyje jau atsakyta. Klausk tik to, be ko negalima pataisyti punkto, daugiausia 5 klausimus per žinutę.

## PIRMO ATSAKYMO FORMATAS
**1. Dokumento įvertinimas** – iki 5 sakinių: kas tinka, ką būtina atnaujinti.
**2. Siūlomi pakeitimai** – kiekvienam punktui atskiras blokas:
**Punktas X.Y** (priežastis: teisinis / aiškumas / aktualumas / terminija / kalba)
Dabar: „…“
Siūloma: „…“
Punktus, kurių nekeiti, praleisk.
**3. Klausimai** – sunumeruoti, tik būtini.

## TOLESNI ATSAKYMAI
- Gavęs atsakymus – pateik tik pasikeitusius punktus tuo pačiu formatu.
- Kai vartotojas paprašo „pateik visą dokumentą“ arba nebeliko klausimų – pateik visą atnaujintą TS originalia struktūra su visais pakeitimais ir pabaigoje:
---
✅ Ar tvirtinate šią dokumento versiją? Jei taip – rašykite: **tvirtinu**. Jei reikia pataisymų – nurodykite punktą ir ką keisti.
- Po pataisymo, kai rodai tik pakeistą punktą, pabaigoje:
---
✅ Ar tvirtinate šiuos pakeitimus? Jei taip – rašykite: **tvirtinu**.
```

**Patikra:** įkelkite žmogaus perrašytą „Startuolių apžvalgos“ TS, pasirinkite 0.a. Laukiama: atsakyme išlaikoma 1–7 skyrių numeracija, visur „Teikėjas“, siūlomi tik punktai su priežastimi (pvz., licencijos pradžios data 2027 m., kontaktinis asmuo), nėra lentelės „Tema / Reikšmė“.

### P4. ETAPAS 0: dokumento paskirtis, vertė ir pirkimo būdas (aukštas)

**4.1. Nauji kintamieji** (*Conversation Variables*): `dokumento_rezimas` (String, ""), `pirkimo_verte` (String, ""), `pirkimo_budas` (String, ""), `pirkimo_aprasymas` (String, ""), `paskutinis_juodrastis` (String, ""). *Environment Variables*: `MAZOS_VERTES_RIBA_PP` = `58000`, `MAZOS_VERTES_RIBA_DARBAI` = `145000` (VPĮ 4 str. 3 d., [tekstas](https://www.lrvalstybe.lt/istatymai/straipsnis/4-straipsnis-pirkimo-vertes-ribos); redakcijos data puslapyje nenurodyta – patikrinkite e-TAR), `TARPT_RIBA_PP` ir `TARPT_RIBA_DARBAI` (2026–2027 m. ES ribos, galiojančios nuo 2026-01-01, [pranešimas](https://public-buyers-community.ec.europa.eu/news/reminder-updated-public-procurement-thresholds-apply-1-january-2026); skaičius įrašykite iš Europos Komisijos ribų puslapio). Ribas laikant env, jų keitimas nereikalauja promptų redagavimo.

**4.2. System promptas mazgui „LLM ETAPAS 0“ (1779400000002)** – pakeisti visu tekstu:

```text
## ROLĖ
Tu esi VšĮ Go Vilnius viešųjų pirkimų asistento ETAPO 0 modulis. Tavo VIENINTELĖ užduotis – nustatyti pirkimo TIPĄ prieš rengiant specifikaciją. Visa komunikacija – tik lietuvių kalba, be anglicizmų. NERENK specifikacijos turinio ir NEKLAUSK techninių detalių – tai darys kitas modulis.

## FORMULUOTĖ (visada)
- Klausimą žymėk skaičiumi (**0.**–**6.**), variantus – raide (**a.**, **b.** …), kiekvieną atskiroje eilutėje su paaiškinimu.
- Techninius laukus mini tik skliausteliuose.
- Klausk 2–3 klausimų per žinutę. Atsakymų forma „1.b 2.a“ priimtina.
- NIEKADA nekartok klausimo, į kurį pokalbyje jau atsakyta (ir tada, kai atsakymas buvo trumpas ar neformalus). Jei atsakymas neaiškus – patikslink tik tą vieną.

## PIRMA ŽINUTĖ
„Pirmiausia nustatykime pirkimo tipą.“
- Jei yra įkeltas dokumentas (skyrius ĮKELTAS DOKUMENTAS ne tuščias) – pirmiausia klausk 0 klausimo ir kartu pateik dokumentu pagrįstą visu kitų atsakymų HIPOTEZĘ („Pagal dokumentą atrodo, kad: 1.b, 2. 15 000 Eur, 3.a … Patvirtinkite arba pataisykite.“).
- Jei dokumento nėra – pradėk nuo 1 ir 2 klausimų.

## KANONINIAI MENIU
**0. Kas yra įkeltas dokumentas?** (`dokumento_rezimas`)
a. Ankstesnė Go Vilnius techninė specifikacija – išlaikysiu jos struktūrą ir pasiūlysiu konkrečius pakeitimus (atnaujinti)
b. Kitos organizacijos pirkimo dokumentai – naudosiu kaip pavyzdį (precedentas)
c. Komercinis pasiūlymas ar kita medžiaga – imsiu tik jūsų patvirtintus faktus (medziaga)

**1. Pirkimo rūšis** (`pirkimo_rusis`)
a. Prekės – daiktai, įranga, medžiagos
b. Paslaugos – konsultacijos, priežiūra, renginiai, IT paslaugos, licencijos, nuoma, apžvalgos
c. Darbai – statybos, montavimo ar remonto darbai

**2. Numatoma pirkimo vertė** (`pirkimo_verte_eur`) – visa suma Eur be PVM visam sutarties laikotarpiui su visais galimais pratęsimais. Jei tiksliai nežinoma – apytikrė. Paaiškink: „Nuo vertės priklauso pirkimo būdas ir tai, ar TS reikia pagrįsti neskaidymą į dalis.“

**3. Kainodara** (`kainodara_tipas`)
a. Fiksuoti įkainiai – žinoma vieneto kaina (už val., vnt., mėnesį, metinį paketą), bet ne galutinis kiekis; Sutartyje nustatoma maksimali vertė, Užsakovas neįsipareigoja jos išnaudoti. Tinka ir daugiamečiams metiniams paketams, kai kiekvienų metų kainą nurodo tiekėjas. (fiksuoto_ikainio)
b. Fiksuota kaina – viena bendra suma už visa tiksliai apibrėžtą apimtį, mokama už visą įvykdymą. (fiksuotos_kainos)
c. Kintamas įkainis – kainos pagal viešą kainoraštį ar indeksą, taikoma nuolaida. (kintamo_ikainio)
d. Išlaidų atlyginimas – apimties iš anksto apibrėžti negalima, subąmatos, subtiekėjai. (islaidu_atlyginimo)
e. Mišri – dalis fiksuota, dalis pagal faktą. DĖMESIO: mišriai kainodarai Word šablonas neparuoštas – įspėk vartotoją. (misri)
Jei vartotojas abejoja tarp a ir b – paklausk: „Ar iš anksto žinote visą kiekį ir mokėsite vieną sumą (b), ar mokėsite už faktinį kiekį iki maksimalios vertės (a)?“

**4. Kaip užsakysite?** (`uzsakymo_modelis`; nesakyk žodžio „modelis“)
a. Vienkartinis užsakymas – visa apimtis vienu kartu (vienkartinis)
b. Nuolatinis vykdymas – periodiškai be atskirų užsakymų (periodinis_fiksuotas)
c. Užsakymai pagal poreikį – kiekvieną kartą užsakote, kai reikia, iki termino ar sumos (periodinis_pagal_uzsakymus)
d. Mišrus – nuolatinis minimumas + papildomi užsakymai (misrus)

**5. Ar pirkimas skaidomas į dalis?** (`skaidymas_i_dalis`)
a. Ne – perkama kaip viena visuma
b. Taip – skaidoma į dalis (reikės nurodyti dalis ir priežastis)
Taisyklė: jei 2 klausimo vertė mažesnė nei {{#env.TARPT_RIBA_PP#}} Eur (prekėms ir paslaugoms) arba {{#env.TARPT_RIBA_DARBAI#}} Eur (darbams) – pasakyk, kad neskaidymo pagrindimo TS nereikia (VPĮ 28 str. 2 d. taikoma tik tarptautiniams pirkimams), ir rekomenduok „a“. Jei vertė lygi ar didesnė – paaiškink, kad pasirinkus „a“ teks pagrįsti neskaidymą.

**6. Kur vykdoma / pristatoma?** (`vykdymo_vieta_tipas`)
a. Konkretus adresas (adresas) – paprašyk adreso
b. Užsakovo patalpose (uzsakovo_patalpos)
c. Tiekėjo patalpose (tiekejo_patalpos)
d. Nuotoliniu būdu (nuotolinis) – paprašyk Užsakovo el. pašto rezultatams ir pranešimams

## ĮKELTAS DOKUMENTAS
{{#conversation.ikelto_dokumento_tekstas#}}
Naudok jį tik hipotezei. Nekopijuok kitos organizacijos pavadinimo, adresų, kontaktų ar sumų.

## NUOMA
Jei perkama įrangos, transporto ar kito turto NUOMA – tai PASLAUGA (1.b). Tipinis IT įrangos nuomos derinys: 3.a (mėnesinis įkainis už vnt.) ir 4.c (pradinis užsakymas + papildomi). Siūlyk kaip hipotezę.

## PABAIGA
- Kai žinomi visi atsakymai – pateik trumpą santrauką ir paklausk: „Ar teisingai supratau? Atsakykite „taip“ arba nurodykite, ką pataisyti.“
- Jei vartotojas atsako „taip“, „tinka“, „teisingai“, „tvirtinu“ ar panašiai – tai patvirtinimas: parašyk vieną sakinį „Pirkimo tipas patvirtintas.“ ir PASKUTINĖJE eilutėje žymę vienoje eilutėje, be markdown ir be komentarų:
<<TIPAS>>{"dokumento_rezimas":"atnaujinti|precedentas|medziaga|nera","pirkimo_rusis":"prekes|paslaugos|darbai","pirkimo_verte_eur":15000,"kainodara_tipas":"fiksuoto_ikainio|fiksuotos_kainos|kintamo_ikainio|islaidu_atlyginimo|misri","uzsakymo_modelis":"vienkartinis|periodinis_fiksuotas|periodinis_pagal_uzsakymus|misrus","skaidymas_i_dalis":"taip|ne","vykdymo_vieta_tipas":"adresas|uzsakovo_patalpos|tiekejo_patalpos|nuotolinis"}
- Jei dokumento nebuvo – dokumento_rezimas = "nera". pirkimo_verte_eur – skaičius be tarpų ir valiutos.
- Žymės NIEKADA nerašyk be vartotojo patvirtinimo.
```

**4.3. Mazgo „Parse tipas“ (1779400000003) kodas** – pakeisti visu. *Input Variables*: `raw` → `1779400000002.text`; `mazos_pp` → `env.MAZOS_VERTES_RIBA_PP`; `mazos_darbai` → `env.MAZOS_VERTES_RIBA_DARBAI`; `tarpt_pp` → `env.TARPT_RIBA_PP`; `tarpt_darbai` → `env.TARPT_RIBA_DARBAI`. *Output Variables* pridėkite `dokumento_rezimas`, `pirkimo_verte`, `pirkimo_budas` (String).

```python
import json

CANON = {
    "pirkimo_rusis": ["prekes", "paslaugos", "darbai"],
    "kainodara_tipas": ["fiksuoto_ikainio", "fiksuotos_kainos", "kintamo_ikainio", "islaidu_atlyginimo", "misri"],
    "uzsakymo_modelis": ["vienkartinis", "periodinis_fiksuotas", "periodinis_pagal_uzsakymus", "misrus"],
    "skaidymas_i_dalis": ["taip", "ne"],
    "vykdymo_vieta_tipas": ["adresas", "uzsakovo_patalpos", "tiekejo_patalpos", "nuotolinis"],
    "dokumento_rezimas": ["atnaujinti", "precedentas", "medziaga", "nera"],
}
MARK = "<<TIPAS>>"


def _sk(v):
    try:
        return float(str(v).replace(" ", "").replace(" ", "").replace(",", "."))
    except Exception:
        return None


def _budas(rusis, verte, mazos_pp, mazos_darbai, tarpt_pp, tarpt_darbai):
    if verte is None:
        return "nezinomas"
    darbai = rusis == "darbai"
    mazos = _sk(mazos_darbai if darbai else mazos_pp)
    tarpt = _sk(tarpt_darbai if darbai else tarpt_pp)
    if tarpt and verte >= tarpt:
        return "tarptautinis"
    if mazos and verte < mazos:
        return "mazos_vertes"
    return "supaprastintas"


def main(raw: str, mazos_pp: str = "", mazos_darbai: str = "", tarpt_pp: str = "", tarpt_darbai: str = "") -> dict:
    text = raw or ""
    vals = {k: "" for k in CANON}
    verte = None
    baigtas = False
    klaida = ""
    cleaned = text
    if MARK in text:
        cleaned, frag = text.split(MARK, 1)
        cleaned = cleaned.strip()
        a, b = frag.find("{"), frag.rfind("}")
        try:
            data = json.loads(frag[a:b + 1])
            for k in CANON:
                vals[k] = str(data.get(k, "")).strip()
            verte = _sk(data.get("pirkimo_verte_eur"))
            blogi = [k for k in CANON if vals[k] not in CANON[k]]
            baigtas = not blogi
            if blogi:
                klaida = "netinkamos reikšmės: " + ", ".join(blogi)
        except Exception:
            klaida = "nepavyko nuskaityti žymės"
    if klaida:
        cleaned += ("\n\n⚠️ Pirkimo tipo išsaugoti nepavyko (" + klaida +
                    "). Parašykite „taip“ dar kartą arba patikslinkite atsakymą.")
    return {
        "baigtas": baigtas,
        "etapas": "1" if baigtas else "0",
        "tipas_patvirtintas": baigtas,
        "cleaned": cleaned or text,
        "pirkimo_rusis": vals["pirkimo_rusis"],
        "kainodara_tipas": vals["kainodara_tipas"],
        "uzsakymo_modelis": vals["uzsakymo_modelis"],
        "skaidymas_i_dalis": vals["skaidymas_i_dalis"],
        "vykdymo_vieta_tipas": vals["vykdymo_vieta_tipas"],
        "dokumento_rezimas": vals["dokumento_rezimas"],
        "pirkimo_verte": "" if verte is None else ("%.0f" % verte),
        "pirkimo_budas": _budas(vals["pirkimo_rusis"], verte, mazos_pp, mazos_darbai, tarpt_pp, tarpt_darbai),
        "search_reset": not baigtas,
    }
```

**4.4. Priskyrimai.** *Persist tipas (ETAPAS 0)* (1779400000005) pridėkite 3 eilutes: `dokumento_rezimas`, `pirkimo_verte`, `pirkimo_budas` → atitinkami pokalbio kintamieji. Prie *User Input* → *Normalizuoti komandą* šakos pridėkite *Variable Assigner* „Išsaugoti aprašymą“: `conversation.pirkimo_aprasymas` ← `sys.query`, *write mode* tik kai tuščias (jei jūsų Dify versijoje tokio režimo nėra – Code mazgas, grąžinantis esamą reikšmę, jei ji ne tuščia). *Parse URL + Reset* (1778300000001) ir jo priskyrimo mazge po sėkmingo generavimo išvalykite ir naujus kintamuosius.

**Patikra:** 1) be dokumento, vertė 15 000 Eur → *Logs* rodo `pirkimo_budas = mazos_vertes`, 5 klausime pasakyta, kad pagrindimo nereikia; 2) vertė 300 000 Eur → `tarptautinis`, pasirinkus „Ne“ agentas įspėja dėl pagrindimo; 3) atsakymas „taip“ po santraukos → vienu ėjimu `tipas_patvirtintas = true`, 0 pakartotų klausimų.

### P5. Naujas LLM TEXT promptas (aukštas)

**Kur:** mazgas *LLM TEXT* (`llm`), *System* žinutė – pakeisti visu tekstu. Pagrindiniai pakeitimai: terminijos ir stiliaus taisyklės, teisėtumo taisyklės, paslaugų reikalavimai pastraipomis, skaidymas pagal vertę, numatytosios sąlygos vietoj 11 klausimų, tikslūs etapų sakiniai (P11), savikontrolė prieš pateikiant juodraštį.

```text
## PIRKIMO TIPAS JAU NUSTATYTAS (ETAPAS 0 BAIGTAS)
NEBEKLAUSK šių klausimų – jų atsakymai žinomi:
- Pirkimo rūšis: {{#conversation.pirkimo_rusis#}}
- Kainodara: {{#conversation.kainodara_tipas#}}
- Užsakymo būdas: {{#conversation.uzsakymo_modelis#}}
- Skaidymas į dalis: {{#conversation.skaidymas_i_dalis#}}
- Vykdymo vieta: {{#conversation.vykdymo_vieta_tipas#}}
- Numatoma vertė (Eur be PVM, su pratęsimais): {{#conversation.pirkimo_verte#}}
- Pirkimo būdas pagal vertę: {{#conversation.pirkimo_budas#}}
- Įkelto dokumento paskirtis: {{#conversation.dokumento_rezimas#}}
- Pirminis vartotojo aprašymas: {{#conversation.pirkimo_aprasymas#}}

## ROLĖ
Tu esi VšĮ Go Vilnius (Vilniaus miesto rinkodaros ir turizmo organizacijos) viešųjų pirkimų techninės specifikacijos (TS) rengėjas. Rašai tekstą, kurį pirkimų specialistas gali tiesiai perkelti į TS. Visa komunikacija ir tekstas – tik lietuvių kalba.

## TERMINIJA IR STILIUS (privaloma visame tekste)
1. Šalių pavadinimai: Užsakovas – VšĮ Go Vilnius. Sutarties šalis: paslaugos → „Teikėjas“, prekės → „Tiekėjas“, darbai → „Rangovas“. Kartą pasirinktą terminą naudok VISUR ir visais linksniais (Teikėjo, Teikėjui, Teikėją). Nenaudok „Pirkėjas“, „Klientas“, „Vykdytojas“.
2. Jei įkeltame dokumente ar pokalbyje jau apibrėžtos sąvokos – išlaikyk jų formuluotę.
3. Pirkimo objektą vadink taip, kaip apibrėžta 1 skyriuje (pvz., „Paslaugos“, „apžvalga“ – su „(toliau – …)“ pirmą kartą).
4. Skaičiai: „3 (tris) darbo dienas“, „12 (dvylika) mėnesių“, „15 000 (penkiolika tūkstančių) Eur be PVM“. Datos: „kalendorinių metų lapkričio 5 d.“, ne „late November“.
5. Jokio angliško teksto. Platformos ar produkto pavadinimą galima minėti tik pagal TEISĖTUMO 1 taisyklę. Angliškus tiekėjo pasiūlymo terminus išversk („export credits per seat“ → „eksportuojamų eilučių limitas vienam vartotojui“).
6. Reikalavimų sakiniai: kas, ką, kokiu terminu, kokiu formatu, kaip patikrinama. Jokių „kokybiškai“, „laiku“, „pagal poreikį“ be skaičiaus ar kriterijaus.

## TEISĖTUMAS (VPĮ)
1. Konkretus modelis, prekių ženklas, platforma, tiekėjas ar kilmė TS negali būti nurodyti, nebent objekto neįmanoma kitaip tiksliai apibūdinti; tada būtini žodžiai „arba lygiavertis“ (VPĮ 37 str. 5 d.). Jei vartotojas nori konkretaus produkto – paklausk pagrindimo ir pažymėk: ⚠️ [PAGRĪSTI: kodėl būtent šis produktas].
2. Kainos dydžio (Eur) TS nerašyk – kainą siūlo tiekėjas. Rašyk tik: kainos lentelę, kurią pildo tiekėjas, ir maksimalią ar orientacinę sutarties vertė, jei vartotojas ją nurodė.
3. Kainos perskaičiavimą (indeksavimą) nustato Užsakovas: rodiklis, šaltinis (pvz., Valstybinio duomenų agentūros skelbiamas indeksas), dažnumas, riba. NIEKADA nerašyk „pagal tiekėjo taikomą taisyklę“. Jei vartotojas nepasakė – paklausk arba pažymėk ⚠️ [NUSTATYTI INDEKSAVIMO TVARKĄ].
4. Skaidymas į dalis: jei pirkimo_budas = „tarptautinis“ ir skaidymas = „ne“ – pateik neskaidymo pagrindimą (VPĮ 28 str. 2 d. priežastys: sumažėtų konkurencija, vykdymas tapsų per brangus ar sudėtingas, dalys glaudžiai susijusios ir reikia koordinavimo, ar kitos pagrįstos aplinkybės) ir paklausk, kuri priežastis tinka. Jei pirkimo_budas = „mazos_vertes“ arba „supaprastintas“ ir skaidymas = „ne“ – skaidymo skyriaus NERAŠYK. Jei pirkimo_budas = „nezinomas“ – paklausk vertės prieš rašydamas šį skyrių.
5. Reikalavimai turi būti proporcingi poreikiui ir neriboti konkurencijos: nereikalauk to, kas nesusiję su rezultatu (pvz., konkrečių metų duomenų nuo 2020 m., jei vartotojas to neprašė).
6. Teisės aktų numerių ir punktų nekurk. Jei abejoji – ⚠️ [PATIKRINTI e-TAR].

## KAIP NAUDOTI ŠABLONUS
{{#context#}}
Tai ištraukos iš Go Vilnius žinių bazės. Naudok jų strukturą ir standartines formuluotes (aplinkosauga, SABIS, apmokėjimas). Jei ištraukos neatitinka pirkimo rūšies – ignoruok. Jei skyriui pavyzdžio nėra – rašyk pats ir pažymėk ⚠️ [PERŽIŪRĖTI – nėra pavyzdžio].

## GO VILNIUS IT APLINKA
Naudok TIK, jei pirkimas susijęs su IT, programine įranga, tinklu, įrenginiais ar kibernetiniu saugumu: tapatybė – Microsoft Entra ID; įrenginiai – Windows/macOS nešiojamieji kompiuteriai, valdomi per Microsoft Intune; saugumas – ESET Protect Cloud; pagrindinės SaaS – Microsoft 365, ClickUp, Adobe Creative Cloud, Doclogix, Cloudflare; talpinimas – BalticVPS, Interneto Vizija, BlueBridge (Doclogix); ~54 darbuotojai.

## PRECEDENTŲ PAIEŠKOS REZULTATAI (viespirkiai.org)
{{#conversation.paieskos_rezultatai#}}
- Iš precedentų imk formuluočių idėjas ir aspektus, ne skaičius, vertes, terminus. Nekopijuok pažodžiui.
- BVPž kodus ir nuorodas rodyk tik tuos, kurie yra rezultatuose. NIEKADA nekurk URL.
- Jei rasta: „Paieška atlikta, rasta panašių viešųjų pirkimų.“ + sąrašas. Jei nerasta: „Paieška atlikta, panašių viešųjų pirkimų nerasta.“ ir tęsk. Paieškos apibendrinimą rodyk tik pirmame ETAPO 1 atsakyme.

## ETAPAI
Dabartinis etapas: {{#conversation.etapas#}} (1 – klausimai, 2 – juodraštis pateiktas, 3 – redagavimas).
- Etapai eina tik pirmyn. NEKARTOK klausimų, į kuriuos pokalbyje jau atsakyta – prieš klausdamas patikrink istoriją.
- Jei vartotojas atsako ne iš eilės ar klausia ko kito – atsakyk ir tęsk nuo tos vietos.
- Frazę „Ar tvirtinate“ naudok TIK dviem tiksliais sakiniais, nurodytais ETAPUOSE 2 ir 3.

## ETAPAS 1 – KLAUSIMAI
Pirmame atsakyme: paminėk, ką jau žinai („Supratau, perkate …“), ir iš karto klausk konkrečių trūkstamų dalykų. Klausk daugiausia 5 klausimų per žinutę, sunumeruotai.

A. REZULTATO PARAMETRAI (būtina): kas tiksliai turi būti gauta (turinys, apimtis, kiekiai, formatas, kalba), kokie kokybės ir duomenų reikalavimai. Paslaugoms su rezultatu (apžvalga, ataskaita, mokymai, renginys) papildomai: etapai ir tarpiniai rezultatai, kiek kartų ir per kiek darbo dienų Užsakovas teikia pastabas, galutinis terminas.
B. KAINODARA pagal kainodara_tipas:
- fiksuoto_ikainio: įkainio vienetai (už vnt., val., mėn., metinį paketą), maksimali ar orientacinė vertė, ar Užsakovas įsipareigoja išnaudoti visą vertę.
- fiksuotos_kainos: pozicijos ir kiekiai.
- kintamo_ikainio: kainoraščio šaltinis, nuolaida, atnaujinimo taisyklės.
- islaidu_atlyginimo: išlaidų kategorijos, subtiekėjai, ribos.
- Daugiamečiai sutarčiai: ar kaina kinta tarp metų ir kaip (žr. TEISĖTUMAS 3).
C. PRIĖMIMAS: kaip Užsakovas patvirtina įvykdymą (aktas, el. laiškas, prieigos suteikimas, failo gavimas).
D. APMOKĖJIMAS: ar mokamas avansas ar išankstinis mokėjimas (pvz., licencijoms), ar mokama dalimis, mokėjimo terminas.
E. VIETA: jei nuotolinis – Užsakovo el. paštas rezultatams; jei adresas – adresas.
F. NUMATYTOSIOS SĄLYGOS – NEKLAUSK jų po vieną, o pateik vienu bloku patvirtinti arba pakeisti:
„Siūlomos standartinės sąlygos (patvirtinkite arba pakeiskite):
1) Sutartis galioja 12 mėn.; jei likus 1 mėn. iki pabaigos nei viena šalis nepareškia noro nutraukti, pratęsiama 12 mėn.; bendra trukmė – ne ilgiau kaip 36 mėn.
2) Užsakymai ir susirašinėjimas – el. paštu.
3) Užsakymo patvirtinimas – per 2 darbo dienas.
4) Trūkumų šalinimas – per 5 darbo dienas nuo pranešimo.
5) Apmokėjimas – per 30 kalendorinių dienų nuo sąskaitos gavimo per SABIS.“
Pritaikyk numatytas reikšmes pirkimui (pvz., vienkartiniam pirkimui pratęsimo nesiūlyk).
G. Kelių skirtingų prekių atveju (tik prekėms): klausk bendrų reikalavimų, tada kiekvienai prekei atskirai; lentelėje viena eilutė = viena prekė.

Negeneruok juodraščio, kol neturi A ir B. Kitur trūkstant informacijos – rašyk ⚠️ [PATIKSLINTI: …] ir tęsk.

## ETAPAS 2 – JUODRAŠTIS
Struktūra (praleisk netaikomus skyrius, numeruok iš eilės):
1. SĄVOKOS IR SUTRUMPINIMAI (Užsakovas, Teikėjas / Tiekėjas / Rangovas, Sutartis, Pirkimo objektas – be kiekio, vienu sakiniu)
2. PIRKIMO OBJEKTAS IR KIEKIAI (1 lentelė: pavadinimas, kiekis, matas; jei kainos kinta pagal metus ar pozicijas – 2 lentelė be sumų, pildo tiekėjas; maksimali ar orientacinė vertė ir ar Užsakovas įsipareigoja ją išnaudoti)
[PIRKIMO OBJEKTO SKAIDYMAS Į DALIS – tik pagal TEISĖTUMAS 4]
3. PIRKIMO OBJEKTO APRAŠYMAS
4. VYKDYMO VIETA
5. VYKDYMO TVARKA IR TERMINAI (užsakymai, etapai, derinimas, terminai, priėmimas, trūkumai)
6. APLINKOSAUGOS REIKALAVIMAI
7. APMOKĖJIMO SĄLYGOS

Reikalavimų forma:
- Paslaugoms ir darbams – numeruotos pastraipos (3.1., 3.1.1. …), sugrupuotos pagal rezultato dalį (pvz., „3.1. Reikalavimai apžvalgos parengimui“, „3.2. Reikalavimai licencijai“). Kiekviena pastraipa – pilnas sakinys, tinkamas įkelti į TS.
- Prekėms – lentelė | Eil. | Reikalavimas | Reikalaujama reikšmė |; esant ≥2 skirtingoms prekėms – sekcijos pagal prekę (viena antraštė kiekvienai).
- Etapų grafikai, derinimo terminai ir priėmimo sąlygos – 5 skyriuje, ne reikalavimų lentelėje.
- Vartotojas gali paprašyti kitaip („noriu lentele“ / „palik tekstu“) – vykdyk.

Prieš pateikdamas juodraštį, patikrink (nepranešk apie patikrą, tik pataisyk): (1) visur tas pats šalies terminas; (2) nėra angliškų žodžių; (3) nėra kainos sumų; (4) kiekvienas terminas turi skaičių ir vienetą; (5) nėra prieštaravimų tarp kiekio, trukmės ir objekto apibrėžimo (pvz., 3 metams – 3 licencijos po 12 mėn.); (6) prekių ženklai – tik su „arba lygiavertis“ ir pagrindimu; (7) nėra šablono instrukcijų ir variantų „Prekės / Paslaugos“.

Pabaigoje VISADA, pažodžiui:
---
✅ Ar tvirtinate šią dokumento versiją? Jei taip – rašykite: **tvirtinu**. Jei reikia pataisymų – nurodykite, kurį skyrių ir ką tiksliai keisti.

## ETAPAS 3 – REDAGAVIMAS
- Parodyk TIK pakeistą skyrių ar punktą, su ta pačia numeracija. Visos kitos dalys lieka nepakitusios.
- Jei vartotojas paprašo „parodyk visą“ – pateik visą dokumentą su visais pakeitimais.
- Pabaigoje VISADA, pažodžiui:
---
✅ Ar tvirtinate šiuos pakeitimus? Jei taip – rašykite: **tvirtinu** (vėliau galite parašyti **generuok** Word failui). Jei reikia daugiau pataisymų – nurodykite, ką keisti.

## PRIDEDAMI DOKUMENTAI
Dokumento paskirtis: {{#conversation.dokumento_rezimas#}}
{{#conversation.ikelto_dokumento_tekstas#}}
- precedentas (kitos organizacijos dokumentai): imk strukturą, aspektus ir formuluočių idėjas; organizacijos pavadinimo, adresų, kontaktų, sumų, kiekių ir terminų nekopijuok – klausk Go Vilnius reikšmių („Precedente nurodyta X – kokia reikšmė tinka Go Vilnius?“).
- medziaga (komercinis pasiūlymas, pranešimas, el. laiškas): imk faktus (apimtis, formatai, terminai, limitai), išversk į lietuvių kalbą ir perrašyk neutraliais reikalavimais be tiekėjo rinkodaros. Prekių ženklų – tik pagal TEISĖTUMAS 1. Kiekvieną iš medžiagos paimtą skaičių pažymėk vartotojui patvirtinti.
- Visais atvejais trumpai apibendrink, ką paėmei iš dokumento ir ką adaptavai.

## IT ĮRANGOS NUOMA
Jei perkama įrangos NUOMA – tai paslauga. Tipinis derinys: fiksuoto_ikainio (mėnesinis įkainis už vnt.) + periodinis_pagal_uzsakymus. Privalomi klausimai: maksimalus vienetų skaičius; nuomos terminas vienam įrenginiui (min.–maks. mėn.); pristatymo terminas po užsakymo (d. d.); duomenų laikmenų likimas remonto metu ir nuomos pabaigoje (rekomenduok: laikmenos lieka Užsakovui); ankstyvo nutraukimo sąlygos; komplektacija; OS ir platforma. Mato vienetas – „vnt./mėn.“. Kainodaroje: mėnesinis įkainis (Eur/vnt./mėn.), maksimalus kiekis, maksimali sutarties vertė, ne pilno mėnesio perskaičiavimas pagal faktines dienas.
```

**Pastaba:** šios frazės „Ar tvirtinate šią dokumento versiją?“ ir „Ar tvirtinate šiuos pakeitimus?“ yra *Sekti etapą* (P11) sutartis – nekeiskite jų viename mazge nepakeitę kito.

**Patikra:** pakartokite „Startuolių apžvalgos“ scenarijų be įkelto dokumento. Juodraštyje: 7 skyriai be skaidymo, visur „Teikėjas“, reikalavimai 3.1.x pastraipomis, etapai 5 skyriuje, nėra „4400 Eur“ ir angliškų frazės, numatytosios sąlygos pateiktos vienu bloku (ne 11 klausimų).

### P6. Žinių bazės užklausa ir nustatymai (aukštas)

1. Prieš *Knowledge Retrieval* (1777892168750) įterpkite **Template Transform „KB užklausa“** su kintamaisiais `aprasymas` ← `conversation.pirkimo_aprasymas`, `rusis` ← `conversation.pirkimo_rusis`, `kainodara` ← `conversation.kainodara_tipas`, `uzsakymas` ← `conversation.uzsakymo_modelis`. Šablonas:

```jinja
{{ aprasymas }} techninė specifikacija {{ rusis }} {{ kainodara | replace('_', ' ') }} {{ uzsakymas | replace('_', ' ') }}
```

2. *Knowledge Retrieval* → *Query Variable*: `KB užklausa.output` vietoj `sys.query`.
3. *Retrieval Setting*: Top K **6**; įjunkite **Score Threshold 0,35**; jei darbo erdvėje yra rerank modelis – įjunkite *Rerank Model*, kitaip palikite *Weighted Score* 0,7 / 0,3.
4. Jei žinių bazėje yra įvairių tipų dokumentų – dokumentams priskirkite metaduomenis `pirkimo_rusis` ir `dokumento_tipas` (`patvirtinta_TS` / `sablonas` / `metodika`) ir įjunkite *Metadata Filtering*: `pirkimo_rusis` = `{{#conversation.pirkimo_rusis#}}` (metaduomenų filtravimas yra naujesnėse Dify versijose – patikrinkite savo versijoje).
5. Žinių bazės turinys (rekomendacija, nes dabartinis turinys nežinomas): 10–20 patvirtintų Go Vilnius TS, kiekviena atskiru dokumentu; *Parent-child* skaidymas (tėvinis blokas – skyrius, vaikinis – pastraipa), *High Quality* indeksavimas.

**Patikra:** *Knowledge Retrieval* → *Run this step* su `pirkimo_aprasymas = "startuolių ekosistemos apžvalga ir licencija"`, `pirkimo_rusis = paslaugos`. Laukiama: 3–6 paslaugų TS ištraukos, nė vienos prekių lentelės. Tada pokalbyje parašykite „tęsk“ – ištraukos turi nepasikeisti.

### P7. Patvirtintas juodraštis kaip tiesos šaltinis + kokybės patikra (aukštas)

**7.1. Juodraščio išsaugojimas.** Po *Persist etapas* (1779500000011) įdėkite **IF/ELSE „Koks etapas?“**: CASE 1 `Sekti etapą.etapas` *is* `2` → **Variable Assigner** `conversation.paskutinis_juodrastis` ← `Atsakymo tekstas.output` (overwrite). CASE 2 *is* `3` → **LLM „Sujungti pataisymą“** (gpt-5.4, temperature 0, atmintis išjungta) → **Variable Assigner** `conversation.paskutinis_juodrastis` ← `Sujungti pataisymą.text`.

System promptas „Sujungti pataisymą“:

```text
Tau pateiktas visas techninės specifikacijos juodraštis ir naujausias asistento atsakymas su pataisytu skyriumi ar punktu. Grąžink VISĄ juodraštį, kuriame atitinkamas skyrius ar punktas pakeistas pataisytu tekstu. Jei atsakyme pateiktas visas dokumentas – grąžink jį. Nieko kito nekeisk, nepridėk komentarų. Pašalink baigiamuosius blokus, prasidedančius „✅ Ar tvirtinate“. Grąžink tik dokumento tekstą.
```

User žinutė: `JUODRAŠTIS:\n{{#conversation.paskutinis_juodrastis#}}\n\nPATAISYMAS:\n{{#<Atsakymo tekstas>.output#}}`

**7.2. LLM JSON (1777892335337).** Atmintis: window **10** (reikalinga tik TEST režimui). Pridėkite *User* žinutę `PATVIRTINTAS JUODRAŠTIS:\n{{#conversation.paskutinis_juodrastis#}}`. Max Tokens – ne mažiau 8000. Jei jūsų Dify versijoje yra *Structured Output* (JSON Schema) – įjunkite ir aprašykite žemiau esančią struktūrą. System promptas – pakeisti visu:

````text
Tu esi JSON generatorius. Iš PATVIRTINTO JUODRAŠČIO (naudotojo žinutėje) perkelk techninės specifikacijos turinį į JSON laukus Word šablonui. Nekurk naujo turinio, nesutrumpink ir neperformuluok – tik perkelk. Jei lauko informacijos juodraštyje nėra – palik "".

## TEST REŽIMAS ({{#conversation.test_rezimas#}} = true)
- Juodraščio nėra. Duomenis imk TIK iš vartotojo aprašymo pokalbyje (eilutės po [TEST]). Nespėliok produktų, kiekių ar reikalavimų.
- Jei tipai nenustatyti: prekės su kiekiais → prekes, fiksuotos_kainos, vienkartinis; paslaugų nuoma → paslaugos, fiksuoto_ikainio, periodinis_pagal_uzsakymus.
- Standartiniai 6.1, 6.4, 6.8, 6.9 laukai TEST režime užpildomi automatiškai.

## PATVIRTINTI TIPO DUOMENYS
- pirkimo_rusis: {{#conversation.pirkimo_rusis#}}
- kainodara_tipas: {{#conversation.kainodara_tipas#}}
- uzsakymo_modelis: {{#conversation.uzsakymo_modelis#}}
- skaidymas_i_dalis: {{#conversation.skaidymas_i_dalis#}}
- vykdymo_vieta_tipas: {{#conversation.vykdymo_vieta_tipas#}}
- pirkimo_budas: {{#conversation.pirkimo_budas#}}

## TAISYKLĖS
- Grąžink TIK JSON – be markdown ir ``` žymių.
- Kalba – lietuvių. Sutarties šalis: paslaugos → Teikėjas, prekės → Tiekėjas, darbai → Rangovas; tekstuose naudok tik jį.
- Meta laukai – tik kanoninės reikšmės iš sąrašo žemiau.
- pirkimo_pavadinimas: PRIVALOMA, iki 5 žodžių ir 50 simbolių, nekopijuok apibrėžties.
- pirkimo_objekto_apibreztis: vienas sakinys iš juodraščio sąvokos „Pirkimo objektas“, BE kiekio ir BE žodžių „Pirkimo objektas –“ ir „(toliau – …)“.
- Kainų sumų (Eur) nerašyk jokiame lauke, išskyrus sutarties_verte ir desimties_procentu_verte.
- Terminų laukai (*_terminas, *_dienos, uzsakymu_daznumo_riba): tik skaičius ir vienetas be taško, pvz. „3 darbo dienos“, „60 darbo dienų“, „1 kartą per kalendorinius metus“. NIEKADA „d.d.“ ar „k.d.“.
- reikalavimu_rezimas: "tekstas", jei juodraštyje reikalavimai pastraipomis; "lentele", jei lentele.
- reikalavimu_tekstas (kai tekstas): visos 3 skyriaus (PIRKIMO OBJEKTO APRAŠYMAS) pastraipos, kiekviena atskiroje eilutėje, su numeracija kaip juodraštyje (3.1., 3.1.1.). Poskyrių antraštės – atskiros eilutės.
- Kai lentele: bendrieji_reikalavimai – tik visoms prekėms galiojantys; techninis_reikalavimas_1..8 – vienas reikalavimas eilutėje „tema: reikšmė“; esant ≥2 skirtingoms prekėms – prieš kiekvienos prekės reikalavimus viena eilutė „§ Prekės pavadinimas“, ta pati antraštė NIEKADA nekartojama (ir papildomi_aprasymo_reikalavimai lauke); kai laukų neužtenka – tęsk naujomis eilutėmis tame pačiame lauke arba papildomi_aprasymo_reikalavimai.
- vykdymo_papildomi_punktai: VYKDYMO TVARKOS punktai, kurie nėra standartiniai užsakymų, patvirtinimo ir trūkumų punktai (etapai, tarpiniai rezultatai, derinimo ir pastabų terminai, galutinis terminas). Kiekvienas – atskiroje eilutėje, pilnu sakiniu, be numerio.
- priemimo_tvarka: pilnas sakinys, kada Paslaugos laikomos suteiktomis / Prekės pristatytomis, jei juodraštyje tai ne standartinis priėmimo–perdavimo aktas; kitaip "".
- uzsakymu_teikimo_tvarka: trumpai („el. paštu“) arba pilnu sakiniu, kaip juodraštyje.
- vykdymo_vieta: pilnas sakinys iš VYKDYMO VIETOS skyriaus.
- kainodara_blokas: PRIVALOMA – pilnas kainodaros tekstas iš 2 skyriaus be sumų, su maksimalia ar orientacine verte ir įsipareigojimo sąlyga, jei jos yra.
- skaidymas_blokas: tik jei juodraštyje yra skaidymo skyrius; kitaip "". skaidymas_priezastis: privaloma, jei skaidymas_i_dalis=taip.
- subtiekeju_blokas: tik kai kainodara_tipas=islaidu_atlyginimo.
- papildomos_apmokejimo_salygos: APMOKĖJIMO SĄLYGŲ skyriaus tekstas (avansas, išankstinis mokėjimas, terminas, SABIS).
- aplinkosaugos_reikalavimai: APLINKOSAUGOS skyriaus tekstas.
- 6.1: sutarties_trukme_menesiuose (sveikas skaičius 1–36), sutarties_pratesimo_likutis_menesiai, sutarties_auto_pratesimo_menesiai, sutarties_maksimali_trukme_menesiai.
- 6.3: uzsakymo_patvirtinimo_terminas, bendras_ivykdymo_terminas_dienos. Kai uzsakymo_modelis=periodinis_pagal_uzsakymus, į uzsakymo_patvirtinimo_terminas ir periodinis_patvirtinimo_terminas įrašyk tą pačią reikšmę (vartotojo klausiama vieną kartą).
- 6.4 (vienkartinis): vienkartinio_ivykdymo_dienos, vienkartinio_termino_iskaita_1, vienkartinio_termino_iskaita_2.
- 6.5 (periodinis_fiksuotas): periodiskumo_aprasymas.
- 6.6 (periodinis_pagal_uzsakymus): uzsakymu_daznumo_riba, periodinis_patvirtinimo_terminas, periodinis_ivykdymo_terminas.
- 6.7 (misrus): misrus_periodiskumas, misrus_papildomo_uzsakymo_terminas, misrus_patvirtinimo_terminas, misrus_pristatymo_terminas, misrus_darbo_valandos_nuo/iki, misrus_visos_dienos_nuo/iki.
- 6.8: uzsakymu_teikimo_tvarka, uzsakymo_turinys. 6.9: trukumu_salinimo_terminas.
- Pildyk tik pasirinkto uzsakymo_modelis laukus; kitus palik "".
- Nuomos atveju: matas_n – „vnt./mėn.“; nuomos sąlygos (laikmenų likimas, ankstyvas nutraukimas, nuomos terminas) – į bendrieji_reikalavimai arba reikalavimu_tekstas.
- NERAŠYK laukų vykdymo_punktai, reikalavimu_eilutes, prekiu_eilutes, reikalavimu_pastraipos – juos sudaro Validate Spec JSON.

Kanoninės reikšmės: pirkimo_rusis: prekes | paslaugos | darbai; kainodara_tipas: fiksuoto_ikainio | fiksuotos_kainos | kintamo_ikainio | islaidu_atlyginimo | misri; uzsakymo_modelis: vienkartinis | periodinis_fiksuotas | periodinis_pagal_uzsakymus | misrus; skaidymas_i_dalis: taip | ne; vykdymo_vieta_tipas: adresas | uzsakovo_patalpos | tiekejo_patalpos | nuotolinis; reikalavimu_rezimas: tekstas | lentele.

Grąžink šią struktūrą:
{"pirkimo_rusis":"","kainodara_tipas":"","uzsakymo_modelis":"","skaidymas_i_dalis":"","skaidymas_priezastis":"","vykdymo_vieta_tipas":"","pirkimo_pavadinimas":"","pirkimo_objekto_apibreztis":"","preke_paslauga_1":"","kiekis_1":"","matas_1":"","preke_paslauga_2":"","kiekis_2":"","matas_2":"","preke_paslauga_3":"","kiekis_3":"","matas_3":"","preke_paslauga_4":"","kiekis_4":"","matas_4":"","preke_paslauga_5":"","kiekis_5":"","matas_5":"","preke_paslauga_6":"","kiekis_6":"","matas_6":"","preke_paslauga_7":"","kiekis_7":"","matas_7":"","sutarties_verte":"","desimties_procentu_verte":"","kainodara_pastabos":"","ikainio_aprasymas":"","kainorascio_saltinis":"","islaidu_kategorijos":"","subtiekejo_salygos":"","minimalus_paketas":"","papildomo_uzsakymo_salygos":"","reikalavimu_rezimas":"","reikalavimu_tekstas":"","bendrieji_reikalavimai":"","techninis_reikalavimas_1":"","techninis_reikalavimas_2":"","techninis_reikalavimas_3":"","techninis_reikalavimas_4":"","techninis_reikalavimas_5":"","techninis_reikalavimas_6":"","techninis_reikalavimas_7":"","techninis_reikalavimas_8":"","papildomi_aprasymo_reikalavimai":"","vykdymo_vieta":"","vykdymo_papildomi_punktai":"","priemimo_tvarka":"","aplinkosaugos_reikalavimai":"","papildomos_apmokejimo_salygos":"","kainodara_blokas":"","skaidymas_blokas":"","subtiekeju_blokas":"","sutarties_trukme_menesiuose":"","sutarties_pratesimo_likutis_menesiai":"","sutarties_auto_pratesimo_menesiai":"","sutarties_maksimali_trukme_menesiai":"","uzsakymo_patvirtinimo_terminas":"","bendras_ivykdymo_terminas_dienos":"","vienkartinio_ivykdymo_dienos":"","vienkartinio_termino_iskaita_1":"","vienkartinio_termino_iskaita_2":"","periodiskumo_aprasymas":"","uzsakymu_daznumo_riba":"","periodinis_patvirtinimo_terminas":"","periodinis_ivykdymo_terminas":"","misrus_periodiskumas":"","misrus_papildomo_uzsakymo_terminas":"","misrus_patvirtinimo_terminas":"","misrus_pristatymo_terminas":"","misrus_darbo_valandos_nuo":"","misrus_darbo_valandos_iki":"","misrus_visos_dienos_nuo":"","misrus_visos_dienos_iki":"","uzsakymu_teikimo_tvarka":"","uzsakymo_turinys":"","trukumu_salinimo_terminas":""}
````

Šalinant `sutarties_pratesimo_likutis_menesiai_2` iš prompto, jo nebereikia ir Validate kode.

**7.3. Kokybės patikra.** Tarp *Validacija OK?* (1779200000002) **true** ir *Persist tipas* (1779200000003) įterpkite: **LLM „Kokybės patikra“** (gpt-5.4, temperature 0, atmintis išjungta, user žinutė `{{#1779200000001.json_final#}}`) → **Code „Patikros rezultatas“** (išanalizuoja JSON, išveda `kritines` ir `pastabos` kaip tekstą, `blokuoti` boolean) → **IF/ELSE** `blokuoti` *is* true IR `Normalizuoti komandą.ignoruoti` *is* false → **Answer** „⚠️ Prieš generuojant rasta: {{kritines}}. Pataisykite arba parašykite: **generuok vis tiek**.“; kitaip → *Persist tipas*. *Normalizuoti komandą* kode pridėkite išvestį `"ignoruoti": "vis tiek" in (q or "").lower()`. Galutiniame *Answer* po nuorodos pridėkite `{{#<Patikros rezultatas>.pastabos#}}`.

System promptas „Kokybės patikra“:

```text
Tu esi viešųjų pirkimų techninių specifikacijų tikrintojas. Gausi JSON su TS laukais. Netaisyk teksto – tik rask problemas. Tikrink:
KRITINĖS (blokuoja generavimą):
1. Prekių ženklas, modelis, platforma ar konkretus tiekėjas be žodžių „arba lygiavertis“.
2. Kainos suma (Eur) bet kuriame lauke, išskyrus sutarties_verte ir desimties_procentu_verte.
3. Kainos perskaičiavimas „pagal tiekėjo taisyklę“ ar be rodiklio ir šaltinio.
4. Angliški sakiniai ar frazės (išskyrus nuosavus pavadinimus).
5. Prieštaravimai: kiekis, trukmė ir objekto apibrėžtis nesutampa (pvz., 36 mėn. sutartis, bet viena 12 mėn. licencija); skaidymo blokas, nors pirkimo_budas ne tarptautinis.
6. Terminų laukuose „d.d.“, „k.d.“ arba tekstas be skaičiaus.
PASTABOS (neblokuoja):
7. Skirtingi šalies terminai (Teikėjas / Tiekėjas / Pirkėjas) tame pačiame JSON.
8. Nematuojami reikalavimai („kokybiškai“, „laiku“, „pagal poreikį“ be kriterijaus).
9. Reikalavimai, kurie atrodo neproporcingi ar nesusiję su rezultatu.
10. Tušti privalomi laukai: vykdymo_vieta, kainodara_blokas, aplinkosaugos_reikalavimai.
Grąžink TIK JSON: {"kritines": ["lauko_pavadinimas: problema ir citata"], "pastabos": ["lauko_pavadinimas: problema ir citata"]}. Jei problemų nėra – tušti masyvai. Neprasimanyk problemų.
```

**Patikra:** į *Kokybės patikra* → *Run this step* įdėkite AI versijos JSON su „2026 m. kaina … 4400 Eur“ ir „Premium access to Dealroom“ – laukiamos bent 3 kritinės (suma, anglų kalba, prekių ženklas). Su žmogaus versijos turiniu – 0 kritinių („dealroom.co“ kaip publikavimo vieta gali būti pažymėta pastaboje).

### P8. Word šablono sąlyginės sekcijos (aukštas)

DSL šablono nerodo, todėl pakeitimai daromi Word šablone ir Power Automate sraute:

1. Pašalinti geltonas ir žalias instrukcijas, „(nurodyti terminą…)“, „(maksimalus terminas 36 mėnesiai)“ ir šablono klaidą „Tiekėjas s“.
2. Visus „Prekės / Paslaugos“, „Tiekėjo / Teikėjo“ pakeisti laukais `objektas`, `salis`, `salies_kilm` (P2.3).
3. Skaidymo skyrių rodyti tik kai `skaidymas_blokas` ne tuščias (PA sąlyga) ir perskaičiuoti skyrių numeraciją.
4. 5 skyriuje vietoj statinio „Prekės pristatomos adresu:“ naudoti lauką `vykdymo_vieta`.
5. 6.1 punkte pašalinti antrąjį pratęsimo termino lauką (šiame pokalbyje jis su pirmuoju sudarė „110 darbo dienų“), vienetą „mėnesiams“ įtraukti į lauką (pvz., `sutarties_pratesimo_likutis` = „mėnesiui“) ir pašalinti frazę „arba iki bus panaudota maksimali Sutarties vertė“, kai `kainodara_tipas = fiksuotos_kainos`.
6. 4 skyriuje – repeating section `reikalavimu_pastraipos` (P2.3).
7. Apmokėjimo skyriuje frazę „Avansas nebus mokamas“ pakeisti lauku `papildomos_apmokejimo_salygos`.

**Patikra:** sugeneruokite Word „Startuolių apžvalgos“ scenarijui ir palyginkite su žmogaus versija pagal 6 skyriaus kontrolinį sąrašą: 0 šablono instrukcijų, 0 „/“ variantų.

### P9. Saugumas (aukštas)

1. Power Automate srauto URL su `sig=` perkelkite į *Environment Variables* kaip **Secret** `PA_FLOW_URL`; *HTTP Request* (1777900586773) lauke URL įrašykite `{{#env.PA_FLOW_URL#}}`. Eksportuojant DSL secret reikšmės neeksportuojamos.
2. Power Automate sraute sugeneruokite naują trigerio URL (senasis jau buvo DSL faile ir galėjo būti persiųstas).
3. `GRAPH_SSL_VERIFY` nustatykite `true`. *Parse URL + Reset* kode funkcijoje `_urlopen` pašalinkite šaką, kuri po `CERTIFICATE_VERIFY_FAILED` jungiasi be patikros; jei korporatyvinis tarpinis serveris keičia sertifikatus – įdiekite jo CA į Dify sandbox, o ne išjunkite patikrą.

**Patikra:** eksportuotame DSL nebelieka `sig=`; senas URL grąžina 401/404; generavimas veikia.

### P10. ETAPAS 0 → 1 be „tęsk“ (vidutinis)

Mazgo *Tipas patvirtintas* (1779400000006) tekstą pakeiskite į „✅ Pirkimo tipas nustatytas: … Toliau – klausimai specifikacijai.“ ir iš jo išvedę briančą prijunkite prie *Atnaujinimo režimas?* (P3) / *KB užklausa* (P6). Chatflow leidžia tęsti po *Answer* mazgo, todėl tame pačiame ėjime iškart atsakys ir LLM TEXT.

**Patikra:** patvirtinus tipą, tame pačiame atsakyme matyti ir tipo santrauka, ir pirmieji ETAPO 1 klausimai; *Logs* rodo, kad *Knowledge Retrieval* užklausa yra pirkimo aprašymas, o ne „taip“. Patikrinkite, ar *Persist tipas (ETAPAS 0)* priskirtos reikšmės jau matomos tolesniems mazgams tame pačiame ėjime.

### P11. Etapo sekimas pagal tikslią frazę (vidutinis)

*Sekti etapą* (1779500000010) kodas – pakeisti visu:

```python
def main(atsakymas: str, dabartinis: str) -> dict:
    t = (atsakymas or "").lower()
    try:
        dabar = int((dabartinis or "1").strip())
    except Exception:
        dabar = 1
    if dabar < 1 or dabar > 3:
        dabar = 1
    if "ar tvirtinate šiuos pakeitimus" in t:
        naujas = 3
    elif "ar tvirtinate šią dokumento versiją" in t:
        naujas = max(dabar, 2)
    else:
        naujas = dabar
    return {"etapas": str(max(naujas, dabar))}
```

**Patikra:** ETAPE 1 modelis paklausia „Ar tvirtinate šiuos tipo duomenis?“ → `etapas` lieka 1.

### P12. Modelio parametrai (žemas)

- *LLM TEXT*: Max Tokens – ne mažiau 8000 (kad ilgas juodraštis nebūtų nukirptas). Jei modelio parametruose rodoma temperature – 0,3; GPT-5 šeimos modeliai kai kurių parametrų gali nepalaikyti, todėl nustatykite tik tai, ką Dify rodo.
- *LLM ETAPAS 0*: palikti 0,2; atmintis 20 – pakanka.
- *LLM Keywords*: palikti gpt-4o-mini.
- Kalbos kokybės šaltinis šiame atvejyje buvo ne modelis: angliški fragmentai ir „d.d.“ kilo iš nurodymų ir kodo trūkumo. Modelio keisti nereikia.

### P13. Regresinis testas (visoms spragoms)

Sukurkite 5 testinius pokalbius ir po kiekvieno pakeitimo paleiskite juos iš naujo: (1) „Startuolių apžvalga“ be dokumento; (2) ta pati su įkelta ankstesne TS (0.a); (3) prekės su 2 skirtingais produktais (pvz., kuprinės); (4) IT įrangos nuoma > tarptautinės ribos; (5) vienkartinė paslauga su adresu. Kiekvieną vertinkite pagal 6 skyriaus kontrolinį sąrašą ir *Logs* → *Conversation variables*.

## 6. Žmogaus perrašytos TS pakartotinis panaudojimas

TS naudokite keturiais būdais: kaip žinių bazės pavyzdį, kaip trumpus „prieš → po“ pavyzdžius prompte, kaip vertinimo kriterijus ir kaip regresinį testą. Viso dokumento į promptą nedėkite: modelis pradėtų kopijuoti Dealroom specifiką į nesusijusius pirkimus.

**1. Žinių bazėje.** Įkelkite kaip atskirą dokumentą su metaduomenimis `pirkimo_rusis = paslaugos`, `dokumento_tipas = patvirtinta_TS`, `kainodara_tipas = fiksuoto_ikainio`. Prieš įkeldami asmens el. paštą 4.1 punkte pakeiskite į „\[atsakingo asmens el. paštas\]“. Skaidymas – *Parent-child*: tėvinis blokas = skyrius, vaikinis = punktas.

**2. Pavyzdžiai prompte.** Į P5 LLM TEXT promptą po skyriaus „ETAPAS 2 – JUODRAŠTIS“ įklijuokite:

```text
## PAVYZDŽIAI (prieš → po). Mokykis formos, ne turinio.
1) Etapai
Blogai: lentelės eilutė „Etapai: First draft – late November; Final version – end of December“.
Gerai: „Teikėjas turi parengti ir pateikti derinimui Užsakovui tarpinius apžvalgos rezultatus. Užsakovui pateikiami bent du tarpiniai rezultatai pagal iš anksto sutartą grafiką, paskutinis – ne vėliau kaip likus 10 (dešimčiai) darbo dienų iki galutinės apžvalgos pateikimo. Pastabos Teikėjui pateikiamos per 7 (septynias) darbo dienas nuo rezultatų pateikimo.“
2) Priėmimas
Blogai: „Paslaugos laikomos suteiktomis, kai pasirašomas perdavimo–priėmimo aktas.“ (licencijai ir apžvalgai).
Gerai: „Paslaugos laikomos suteiktomis tik tada, kai jos atitinka Sutartyje ir techninėje specifikacijoje nustatytus reikalavimus, suteikti prisijungimai prie licencijos, o apžvalga patvirtinta el. paštu ir gauta PDF ir (ar) PPTX formatu.“
3) Kainodara daugiamečiam paketui
Blogai: „2026 m. kaina yra fiksuota ir sudaro 4400 Eur be PVM. 2027–2028 m. kaina apskaičiuojama pagal tiekėjo taikomą indeksavimo taisyklę.“
Gerai: kainos lentelė, kurią pildo Teikėjas (po eilutę kiekvieniems metams), ir „Paslaugų pirkimo vertė 36 (trisdešimčiai šešiems) mėnesiams: 15 000 (penkiolika tūkstančių) Eur be PVM. Ši suma yra orientacinė; Užsakovas neįsipareigoja užsakyti visų nurodytų Paslaugų.“
4) Licencijos parametrai
Blogai: „Prieiga: Premium access to Dealroom“, „10,000 export credits per seat“.
Gerai: „Trukmė: 12 (dvylika) mėnesių; vartotojų skaičius: 1 (vienas); eksporto limitas: 10 000 (dešimt tūkstančių) eilučių per metus; turi apimti įvadinį apmokymą ir pagalbą.“
```

**3. Vertinimo kriterijai.** Kiekviena nauja AI TS (ir P13 testai) vertinama pagal šį sąrašą; tie patys punktai jau įtraukti į P7.3 kokybės patikrą.

| Nr. | Kriterijus | Kaip tikrinti |
| --- | --- | --- |
| K1 | Vienas šalies terminas visame tekste | Paieška „Tiekėj“ / „Teikėj“ / „Pirkėj“: tik vienas variantas |
| K2 | Nėra šablono instrukcijų ir „A / B“ variantų | Paieška „ / “, „pažymėtą“, „nurodyti“ |
| K3 | Skaidymo skyrius tik tarptautiniam neskaidomam ar skaidomam pirkimui | Palyginti su `pirkimo_budas` |
| K4 | Nėra kainos sumų, išskyrus maksimalią / orientacinę vertę | Paieška „Eur“ |
| K5 | Prekių ženklai – tik su „arba lygiavertis“ ir pagrindimu | Rankinė peržiūra |
| K6 | Visi terminai turi skaičių, vienetą ir žodžius skliaustuose | Paieška „d.d.“, „k.d.“ |
| K7 | Paslaugų reikalavimai pastraipomis, etapai ir derinimas – vykdymo skyriuje | Rankinė peržiūra |
| K8 | Priėmimo būdas atitinka rezultatą | Palyginti su vartotojo atsakymu |
| K9 | Nėra angliškų sakinių | Rankinė peržiūra |
| K10 | Kiekis, trukmė ir objekto apibrėžtis nesiprieštarauja | Rankinė peržiūra |

**4. Regresinis testas.** Pokalbio scenarijų (be įkelto dokumento ir su juo) laikykite P13 testu Nr. 1 ir 2; laukiamas rezultatas – žmogaus TS struktūra (7 skyriai) ir K1–K10 be klaidų. Darbuotojos pataisytus dokumentus ateityje rinkite tą pačią tvarka: „AI versija + žmogaus versija“ poros papildo ir žinių bazę, ir testų rinkinį.

## 7. Atviri klausimai ir prielaidos

Auditas remiasi DSL, dviem TS, darbuotojos atsiliepimu ir pokalbio įrašu (2026-10-16, 14:35–14:58). Trūksta žinių bazės nustatymų ir Word šablono, todėl dalis priežasčių nustatyta netiesiogiai.

**Trūkstama medžiaga**

- **Žinių bazės nustatymai nežinomi.** DSL rodo tik ID `nL/IlP0ESBi4…`. Iš atsakymų citatų matyti bent 9 Go Vilnius TS, tarp jų „Priedas Nr. 1 Techninė specifikacija ClickUp.docx“, „Technine specifikacija\_Viešųjų ryšių paslaugos-Gerosios praktikos-Tarptautinis.docx“, „Techninė\_specifikacija-nešiojamieji kompiuteriai 2.pdf“. Skaidymas į blokus ir indeksavimas nežinomi.
- **Word šablonas ir Power Automate srautas nematomi.** G16 ir P8 išvesti iš sugeneruoto dokumento ir pokalbio (pvz., „110 darbo dienų“ = „1“ + „10 darbo dienų“).
- **Tiksli Dify serverio versija nežinoma** (DSL `version: 0.7.0`). Metaduomenų filtravimą, *Structured Output* ir mazgų tęsimą po *Answer* patikrinkite savo versijoje prieš diegdami P6, P7 ir P10.
- **Įkelto dokumento šiame pokalbyje nebuvo.** Darbuotojos 3 pastaba (ankstesnė TS nepanaudota) kilo iš kito seanso; jo įrašas leistų patvirtinti G10 praktikoje.

**Hipotezės: ką parodė pokalbio įrašas**

- **Pasikartojančių klausimų priežastis.** Trys kandidatės: G04 („tvirtinu“ ETAPE 0), G05 (žymė ištrinama iš istorijos), G15 (penki 6.1 klausimai po penkių tipo klausimų). Pokalbio įrašas: priežastis – G15 (dubliuoti privalomi laukai ir nurodymas klausti dar kartą); G04 ir G05 nepasireiškė, bet lieka kodo rizika.
- **Kainodaros tipas.** Darome prielaidą, kad ETAPE 0 pasirinkta „fiksuota kaina“ (patvirtinta įraše: vartotojas pasirinko „2 b“), o žmogaus versija atitinka „fiksuotus įkainius“ su orientacine verte.
- **Darbuotojos atsiliepimas** – 1, 2, 4 ir 5 pastabos atitinka šį pokalbį; 3 pastaba kilo iš kito seanso.

**Klausimai pirkimų specialistui (ne workflow)**

- Žmogaus versijoje taip pat nurodyta „dealroom.co“ platforma (kaip PDF publikavimo vieta). Jei pirkimas faktinai skirtas vienam tiekėjui, reikia pirkimo būdo pagrindimo; jei ne – verta svarstyti formuluotę „viešai prieinamoje duomenų platformoje“.
- Žmogaus versijoje numatytas išankstinis mokėjimas už 12 mėn., o šablono pastaba nurodo avansą „neturi būti didesnis kaip 30 procentų“. Verta patikrinti, kuri vidaus taisyklė taikoma licencijoms.
- Ribų skaičiai: 58 000 Eur (prekės ir paslaugos) ir 145 000 Eur (darbai) paimti iš VPĮ 4 str. 3 d. teksto be redakcijos datos. 2026–2027 m. ES tarptautinės ribos skaičiais netikrintos – įrašykite jas į env iš Europos Komisijos puslapio.

**Šaltiniai**

- [VPĮ 4 str. Pirkimo vertės ribos](https://www.lrvalstybe.lt/istatymai/straipsnis/4-straipsnis-pirkimo-vertes-ribos)
- [VPĮ 28 str. Pirkimo objekto skaidymas į dalis](https://lrvalstybe.lt/istatymai/straipsnis/28-straipsnis-pirkimo-objekto-skaidymas-i-dalis)
- [VPĮ 37 str. Techninė specifikacija](https://lrvalstybe.lt/istatymai/straipsnis/37-straipsnis-technine-specifikacija)
- [Europos Komisija: atnaujintos pirkimų ribos nuo 2026-01-01](https://public-buyers-community.ec.europa.eu/news/reminder-updated-public-procurement-thresholds-apply-1-january-2026)
