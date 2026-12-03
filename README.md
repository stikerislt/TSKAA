# TSKAA – Techninių specifikacijų kūrimo AI agentas

Go Vilnius Dify chatflow „Viešųjų pirkimų AI agentas v2“: pokalbiu surenka informaciją apie pirkimą, parengia techninės specifikacijos (TS) juodraštį ir per Power Automate sugeneruoja Word dokumentą pagal kainodaros šabloną.

Dabartinė laida: **12-03 nr. 11** (`dist/`). Auditas ir pakeitimų istorija – [`docs/AUDITAS.md`](docs/AUDITAS.md).

## Kaip įdiegti

1. Dify → *Import DSL* → `dist/Viesuju_pirkimu_AI_agentas_v2.ifpkg`.
2. Programos redaktoriuje **Env** įrašykite slaptas reikšmes (jos į paketą neįrašomos ir po kiekvieno importo būna tuščios):

   | Kintamasis | Būtinas | Reikšmė |
   |---|---|---|
   | `PA_FLOW_URL` | taip | Power Automate srauto trigerio „When an HTTP request is received“ URL (su `sig=`) |
   | `GRAPH_CLIENT_SECRET` | taip – automatinei numeracijai | App Registration client secret. Be jo Word sugeneruojamas, bet punktų numeriai lieka įrašyti tekstu (ne Word sąrašas) ir punktai nesuskaidomi į pastraipas; agentas apie tai įspėja šalia nuorodos |
   | `GRAPH_TENANT_ID`, `GRAPH_CLIENT_ID` | – | jau įrašyti |
   | `GRAPH_SSL_VERIFY` | – | palikti tuščią |
   | `MAZOS_VERTES_RIBA_*`, `TARPT_RIBA_*` | – | jau įrašyti; keisti pasikeitus riboms |

3. Paspauskite **Publish**.
4. SharePoint šablonų aplanke turi būti `tpl/out/*.docx` šablonai (failų vardai tie patys, kuriuos naudoja Power Automate srautas). Power Automate srautas nekeičiamas.

## Kaip vartotojas gauna Word failą

1. Agentas klausimais surenka informaciją apie pirkimą.
2. Kai privalomos informacijos pakanka, agentas parodo pagrindinius duomenis (vertė, pirkimo būdas, kainodara, užsakymas, vieta, skaidymas) ir paklausia: „Informacijos turiu pakankamai. Ar norite pirminį juodraštį gauti Word formatu?“
3. **taip** – tame pačiame žingsnyje parengiamas juodraštis, sugeneruojamas Word ir pateikiama nuoroda į failą SharePoint'e. **ne** – juodraštis parodomas pokalbyje; Word gaunamas vėliau parašius `generuok`.
4. `generuok` (arba `word`) bet kuriuo metu baigiasi Word nuoroda tame pačiame žingsnyje, net jei juodraščio dar nėra. Vienintelė išankstinė sąlyga – kainodaros būdas: jei jis nežinomas, agentas paklausia raidėmis a–d ir gavęs atsakymą iš karto sugeneruoja Word.

Kokybės patikra Word generavimo nestabdo – jos pastabos pateikiamos šalia nuorodos, kartu su į dokumentą įrašyta sutarties verte ir rengėjo pastabomis (kas pažymėta ⚠️, klausimai pirkimo specialistui).

Neaiškiai užrašytos vertės (pvz. „90 00“) agentas neįrašo spėdamas – paklausia, kuris skaičius teisingas.

## Numeracija ir kabutės Word dokumente

- **Punktų numeracija – automatinė** (Word daugiapakopis sąrašas): įterpus ar pašalinus punktą, kiti persinumeruoja patys. Ją pritaiko formatavimo žingsnis po Power Automate (per Microsoft Graph), todėl reikalingas `GRAPH_CLIENT_SECRET`. Šalia nuorodos agentas visada parašo, ar numeracija automatinė; jei ne – kodėl.
- Tekstu lieka įrašyti: nuorodos tekste („6.3 punkte“, „7.2–7.4 papunkčiuose“) ir lentelių „Eil. Nr.“ stulpelio numeriai. Perkeliant juodraštį, nuorodos pernumeruojamos pagal Word dokumento numeraciją (taip pat nuorodos į skyrius, jei juodraščio skyrių skaičius kitoks nei šablono).
- **Programų, operacinių sistemų, gaminių modelių ir testų pavadinimai rašomi lietuviškose kabutėse**: „macOS“, „Windows 11 Pro“, „Microsoft Intune“. To reikalauja promptas, o žinomus pavadinimus ir tuos, kuriuos modelis bent kartą parašė kabutėse, kodas sutvarko išsaugodamas juodraštį (`KABUTES_SRC` faile `v2/robust_src.py` – ten ir pavadinimų sąrašas). Standartų žymenys (LST EN, IEC), sąsajos (USB, Bluetooth) ir santrumpos kabutėse nerašomi.
- Prekių reikalavimų lentelė su atskiru stulpeliu kiekvienai prekių grupei („I grupė“, „II grupė“) Word dokumente išdėstoma dalimis – po vieną kiekvienai grupei, nes šablono lentelėje yra vienas reikšmės stulpelis ir stulpelis Tiekėjo siūlomai specifikacijai.

## Vartotojo komandos

| Komanda | Kada |
|---|---|
| `generuok` arba `word` | gauti Word dokumentą – nuorodą į failą (veikia ir be „tvirtinu“, ir kai juodraščio dar nėra) |
| `rašyk juodraštį` | jei dalies informacijos dar nėra, o juodraštį norima pamatyti pokalbyje (trūkstamos vietos pažymimos ⚠️) |
| `rodyk juodraštį` | parodyti išsaugotą juodraštį pokalbyje |
| `tvirtinu` | juodraštis tinka |
| `naujas pirkimas` | pradėti kitą pirkimą tame pačiame pokalbyje |

Pakeitimai rašomi laisva forma.

## Struktūra

| Kelias | Turinys |
|---|---|
| `pkg/app.yaml` | pirminis Dify eksportas – pagrindas, iš kurio renkama v2 (srauto URL pakeistas vietos žyme) |
| `v2/build.py` | surenka `app_v2.yml` iš `pkg/app.yaml`: mazgai, kodas, promptai, aplinkos kintamieji, laida (`LAIDA`) |
| `v2/code_nodes.py` | kodo mazgai: konteksto paruošimas, būsena ir sprendimas, juodraščio išskyrimas, atsakymo tvarkymas, patikra |
| `v2/prompts.py` | LLM promptai (analizė, pokalbis, juodraštis, taisymas, atnaujinimas, kokybės patikra) |
| `v2/validate_v3.py` | juodraščio perkėlimas į Word laukus pažodžiui (skyriai, numeracija, nuorodos) |
| `v2/format_src.py` | Word formatavimas po Power Automate (pastraipos, automatinė numeracija) |
| `v2/robust_src.py`, `v2/assemble.py` | atsparumas rašybos klaidoms, skaičių ir mėnesių atpažinimas, pavadinimų kabutės; šablonų sakinių „pirštų atspaudai“ |
| `v2/pack.py` | `.ifpkg` paketo sudarymas ir griežta patikra (kaip Dify paketo skaitytuvas) |
| `v2/test_*.py`, `scenarios.py`, `fuzz*.py`, `sim.py`, `verify.py` | testai ir simuliacija (`test_r7.py` ir `scenarios.py` F–H – laidų nr. 7–9 atvejai: Word klausimas, juodraštis ir Word viename žingsnyje, „word“ be juodraščio, TS pokalbyje, kelios kiekių lentelės; `test_r11.py` – laida nr. 11: kabutės, automatinės numeracijos patikra ir pranešimai, kelių grupių lentelė, nuorodų pernumeravimas) |
| `tpl/` | Word šablonų paruošimas: `originalai/` → `make.sh` → `out/`; `pa_sim.py` imituoja Power Automate |
| `fixtures/pa_flow_definition.json` | Power Automate srauto apibrėžtis (testams) |
| `dist/` | paskutinė pateikta laida (`.ifpkg` importui ir `.yml` peržiūrai) |
| `docs/AUDITAS.md` | agento auditas: pradinė būklė, spragos, visos peržiūros ir laidų pakeitimai (iki nr. 11), atviri klausimai |

## Kaip surinkti ir patikrinti

Reikia Python 3.11+ ir `pyyaml`, `lxml`.

```bash
bash tpl/make.sh            # šablonai (nebūtina – tpl/out jau yra)
bash v2/run_all.sh          # surinkimas, paketas ir visi testai
```

`run_all.sh` sukuria `v2/app_v2.yml` ir `v2/app_v2.ifpkg`. Naujai laidai: padidinkite `LAIDA` faile `v2/build.py`, paleiskite `run_all.sh`, nukopijuokite paketą į `dist/`.

Mazgų ID (UUID) generuojami kiekvieno surinkimo metu, todėl `app_v2.yml` tarp surinkimų skiriasi tik jais.

## Kas į repozitoriją neįtraukta

- Power Automate srauto URL su `sig=` raktu ir kitos slaptos reikšmės.
- Realūs pokalbiai ir sugeneruoti dokumentai (pvz. Connect2 atvejis, kompiuterių pirkimo TS prieš ir po Viešųjų pirkimų vadovo taisymų). Todėl 4 `test_v3.py` patikros, kurios naudoja `r5/approved_draft.txt`, praleidžiamos, jei failo nėra.
