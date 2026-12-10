# NI rent

Aplikacja do rozliczania najmowanych mieszkań.

## Getting started

- Używając *Python3.12* utwórz *venv* i zainstaluj zależności

```sh
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Uruchomienie

```sh
# podsumowanie wszystkich mieszkań i najemców
python main.py

# rozliczenie jednego mieszkania za dany miesiąc: <klucz_mieszkania> <rok> <miesiąc>
python main.py apart-polanka 2025 1
```

## Testy

```sh
pytest -v
```
