# Py Scraper API

FastAPI-põhine scraper ja AI-l põhinev küsimuste vastamise rakendus, mis kogub tehisintellekt.ee veebilehelt infot ja vastab küsimustele OpenAI GPT-4o-mini mudeli abil.

## a. Kuidas rakendust käivitada

### Eeltingimused

- OpenAI API võti (loo .env fail .env.example põhjal)
- Docker

### Käivitamine

```bash
docker-compose up --build
```

Rakendus on kättesaadav:
- API: http://localhost:8000
- API dokumentatsioon ja katsetamine (Swagger): http://localhost:8000/docs

**Märkus:** `.env` fail peab olema projektikaustas. Docker Compose laeb keskkonnamuutujad `.env` failist.

## b. Rakenduse tööpõhimõte

1. **Käivitamise faas:**
   - Rakendus käivitab FastAPI serveri
   - Käivitatakse OpenAI teenus API võtmega
   - Crawler käib rekusriivselt läbi tehisintellekt.ee leheküljed
   - Crawlimine toimub kuni 3 taseme sügavuselt (maksimaalselt 50 lehte)
   - Iga lehe HTML sisu kogutakse asünkroonsete HTTP päringutega

2. **Sisu töötlemine:**
   - HTML sisu parsitakse BeautifulSoup4 abil
   - Eemaldatakse skriptid, stiilid, navigatsioon ja jalus
   - Filtreeritakse välja põhisisu
   - Normaliseeritakse tühikud
   - Puhastatud sisu salvestatakse mälus (maksimaalselt 200 000 tähemärki)

3. **Küsimuste vastamine:**
   - Kasutaja esitab küsimuse POST `/ask` endpointi kaudu
   - Salvestatud sisust valitakse asjakohane kontekst
   - Kontekst saadetakse OpenAI GPT-4o-mini mudelile struktureeritud väljunditega
   - LLM genereerib vastuse ainult esitatud sisu põhjal
   - Vastus sisaldab vastust, tokenite kasutust ja allikate URL-e

## c. Miks valisid kasutatud package-id?

### httpx
- **Miks:** Modernne asünkroonne HTTP kliendi teek
- **Eelised:** Async/await tugi, HTTP/2 tugi, parem jõudlus kui `requests`
- **Alternatiiv:** requests (kuid see on sünkroonne ja aeglasem)

### BeautifulSoup4
- **Miks:** Standardne HTML parsimise teek
- **Eelised:** Robustne HTML parsimine, töötab vigaste HTML-idega, lihtne kasutada
- **Parser:** lxml (kiirem kui html.parser)

## d. Mis täiendused oleks veel vaja production ready jaoks?

### 1. RAG
- **Praegune:** Kogu sisu liidetakse kokku üheks suureks kontekstiks (max 200k tähemärki), mis saadetakse LLM-ile
- **Täiendus:** RAG-i kasutamine, jagades sisu(mis pidevalt ei muutu) chunkideks ja salvestades vektorandmebaasi
- **Eelis:** Täpsemad vastused, suuremate sisumahtude töötlemine, parem kuluefektiivsus (ainult asjakohane kontekst)

### 2. Vestluse ajaloo loomine
- **Praegune:** Hetkel vastab rakendus küsimustele ühe kaupa ning eelmisest küsimusest ei tea midagi
- **Täiendus:** Lisada vestluse ajalugu, et kasutaja saaks teemat arendada ja lisaküsimusi küsida
- **Eelis:** Kasutaja kogemus paraneb oluliselt

### 3. Monitooring ja logimine
- **Täiendus:** Logimine, mõõdikute kogumine
- **Eelis:** Parem jälgitavus, lihtsam debuggimine, saab analüüsida päringuid ja vastuseid

### 4. Rate limiting
- **Täiendus:** IP/kasutaja kohta päringute piirang
- **Eelis:** Väldib kuritarvitamist

### 5. Autentimine ja autoriseerimine
- **Täiendus:** API võtme autentimine, JWT tokenid kasutajate seansside jaoks, rollipõhine juurdepääsu kontroll (olenevalt täpsemast kasutusviisist)
- **Eelis:** Turvaline API juurdepääs

### 6. Prompti täiustamine vastavalt vajadusele
- **Täiendus:** Prompti põhjalikum kirjeldamine
- **Eelis:** Parandab vastuste sisu ja tooni

## e. Kuidas ehitaksid üles rakenduse CI/CD pipeline?

### Soovitatud CI/CD süsteem: GitHub Actions

```yaml
name: CI/CD Pipeline

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Seadista Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - name: Paigalda sõltuvused
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-cov
      - name: Käivita testid
        run: pytest tests/ --cov=. --cov-report=xml

  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Seadista Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - name: Paigalda lintimise tööriistad
        run: pip install black flake8 mypy
      - name: Käivita linter
        run: |
          black --check .
          flake8 .
          mypy .

  build:
    needs: [test, lint]
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Ehita Docker image
        run: docker build -t py-scraper:${{ github.sha }} .
      - name: Pushi Container Registry'i
        run: |
          docker tag py-scraper:${{ github.sha }} myregistry.azurecr.io/py-scraper:latest
          docker push myregistry.azurecr.io/py-scraper:latest

  deploy:
    needs: [build]
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - name: Deployi Azure'isse
        run: |
          # Azure juurutamise käsud
```

### Pipeline'i etapid

1. **Lähtekood:** Git repository koos branchide strateegiaga
2. **Build:** Docker image'i ehitamine
3. **Test:** Ühiktestid, integratsioonitestid, lintimine
4. **Turvalisuse skaneerimine:** Sõltuvuste haavatavuse skaneerimine
5. **Deploy:** Esmalt staging keskkond, seejärel production

## f. Kuidas püstitaksid rakenduse Azure pilvekeskkonnas?

### Azure Container Apps

1. **Loo Container Registry:**
   ```bash
   az acr create --resource-group myResourceGroup --name myregistry --sku Basic
   ```

2. **Ehita ja pushi image:**
   ```bash
   az acr build --registry myregistry --image py-scraper:latest .
   ```

3. **Loo Container App Environment:**
   ```bash
   az containerapp env create \
     --name myenv \
     --resource-group myResourceGroup \
     --location westeurope
   ```

4. **Deployeri Container App:**
   ```bash
   az containerapp create \
     --name py-scraper \
     --resource-group myResourceGroup \
     --environment myenv \
     --image myregistry.azurecr.io/py-scraper:latest \
     --target-port 8000 \
     --ingress external \
     --env-vars OPENAI_API_KEY=your-key-here
   ```
