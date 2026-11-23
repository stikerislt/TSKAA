# TSKAA – Techninių specifikacijų kūrimo AI agentas

Go Vilnius Dify chatflow „Viešųjų pirkimų AI agentas v2“: pokalbiu surenka informaciją apie pirkimą, parengia techninės specifikacijos (TS) juodraštį ir per Power Automate sugeneruoja Word dokumentą pagal kainodaros šabloną.

Dabartinė laida: **11-23 nr. 8** (`dist/`). Auditas ir pakeitimų istorija – [`docs/AUDITAS.md`](docs/AUDITAS.md).

## Kaip įdiegti

1. Dify → *Import DSL* → `dist/Viesuju_pirkimu_AI_agentas_v2.ifpkg`.
2. Programos redaktoriuje **Env** įrašykite slaptas reikšmes (jos į paketą neįrašomos ir po kiekvieno importo būna tuščios):

   | Kintamasis | Būtinas | Reikšmė |
   |---|---|---|
   | `PA_FLOW_URL` | taip | Power Automate srauto trigerio „When an HTTP request is received“ URL (su `sig=`) |
   | `GRAPH_CLIENT_SECRET` | rekomenduojamas | App Registration client secret. Be jo Word generuojamas, bet 4 skyrius neformatuojamas |
   | `GRAPH_TENANT_ID`, `GRAPH_CLIENT_ID` | – | jau įrašyti |
   | `GRAPH_SSL_VERIFY` | – | palikti tuščią |
   | `MAZOS_VERTES_RIBA_*`, `TARPT_RIBA_*` | – | jau įrašyti; keisti pasikeitus riboms |

3. Paspauskite **Publish**.
4. SharePoint šablonų aplanke turi būti `tpl/out/*.docx` šablonai (failų vardai tie patys, kuriuos naudoja Power Automate srautas). Power Automate srautas nekeičiamas.

## Vartotojo komandos

| Komanda | Kada |
|---|---|
| `rašyk juodraštį` | jei dalies informacijos dar nėra, o juodraščio norima iš karto (trūkstamos vietos pažymimos ⚠️) |
| `tvirtinu` | juodraštis tinka |
| `generuok` arba `word` | gauti Word dokumentą (veikia ir be „tvirtinu“). Jei juodraščio dar nėra – pirmiausia parengiamas juodraštis (tai paaiškinama atsakymo pradžioje), tada reikia dar kartą parašyti `generuok`; jei nežinomas kainodaros būdas, jo klausiama raidėmis a–d |
| `generuok vis tiek` | generuoti, nors kokybės patikra rado problemų |
| `naujas pirkimas` | pradėti kitą pirkimą tame pačiame pokalbyje |

Pakeitimai rašomi laisva forma. Juodraštis paprastai parengiamas automatiškai, kai žinomi pagrindiniai dalykai.

## Struktūra

| Kelias | Turinys |
|---|---|
| `pkg/app.yaml` | pirminis Dify eksportas – pagrindas, iš kurio renkama v2 (srauto URL pakeistas vietos žyme) |
| `v2/build.py` | surenka `app_v2.yml` iš `pkg/app.yaml`: mazgai, kodas, promptai, aplinkos kintamieji, laida (`LAIDA`) |
| `v2/code_nodes.py` | kodo mazgai: konteksto paruošimas, būsena ir sprendimas, juodraščio išskyrimas, atsakymo tvarkymas, patikra |
| `v2/prompts.py` | LLM promptai (analizė, pokalbis, juodraštis, taisymas, atnaujinimas, kokybės patikra) |
| `v2/validate_v3.py` | juodraščio perkėlimas į Word laukus pažodžiui (skyriai, numeracija, nuorodos) |
| `v2/format_src.py` | Word formatavimas po Power Automate (pastraipos, automatinė numeracija) |
| `v2/robust_src.py`, `v2/assemble.py` | atsparumas rašybos klaidoms, skaičių ir mėnesių atpažinimas; šablonų sakinių „pirštų atspaudai“ |
| `v2/pack.py` | `.ifpkg` paketo sudarymas ir griežta patikra (kaip Dify paketo skaitytuvas) |
| `v2/test_*.py`, `scenarios.py`, `fuzz*.py`, `sim.py`, `verify.py` | testai ir simuliacija (`test_r7.py` – laidų nr. 7–8 atvejai: „word“ be juodraščio, TS pokalbyje, kelios kiekių lentelės) |
| `tpl/` | Word šablonų paruošimas: `originalai/` → `make.sh` → `out/`; `pa_sim.py` imituoja Power Automate |
| `fixtures/pa_flow_definition.json` | Power Automate srauto apibrėžtis (testams) |
| `dist/` | paskutinė pateikta laida (`.ifpkg` importui ir `.yml` peržiūrai) |
| `docs/AUDITAS.md` | agento auditas: pradinė būklė, spragos, visos peržiūros ir laidų pakeitimai (iki nr. 8), atviri klausimai |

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
- Realūs pokalbiai ir sugeneruoti dokumentai (pvz. Connect2 atvejis). Todėl 4 `test_v3.py` patikros, kurios naudoja `r5/approved_draft.txt`, praleidžiamos, jei failo nėra.
