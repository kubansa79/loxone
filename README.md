# Smart Home Quote MVP

Szkielet aplikacji Streamlit do wyceny instalacji elektrycznych i automatyki Loxone.

## Struktura

```text
.
├── app.py              # formularz Streamlit i prezentacja wynikow
├── engine.py           # model domenowy, kalkulacja i warianty ofert
├── config.yaml         # cenniki kabli, robocizny i sprzetu
├── requirements.txt
└── README.md
```

## Uruchomienie

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Silnik jest niezależny od interfejsu. Kolejne moduły mogą użyć `Project` jako stabilnego modelu wejściowego, a `QuoteVariant.to_dataframe()` jako punktu wyjścia dla listy kablowej CSV. `fetch_current_hardware_prices()` jest placeholderem pod przyszły importer API/JSON oraz audyt MCP.

Ceny są przykładowe i wymagają weryfikacji z aktualnym cennikiem, projektem wykonawczym oraz wymaganiami lokalnych norm.
