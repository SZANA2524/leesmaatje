# PROJECT_STATUS.md — GOLD MASTER SCALPER AI

*Laatste update: 2026-12-06*

## Status in één oogopslag

| Onderdeel | Status |
|---|---|
| Onderzoek bestaande bots | ✅ Klaar (RESEARCH.md) |
| Tick-backtest-engine (Python, numba) | ✅ Klaar + unit tests geslaagd |
| 5 kandidaatstrategieën + random-controle | ✅ Geïmplementeerd |
| Walk-forward / OOS / stress-test-framework | ✅ Klaar, gevalideerd op null-model |
| MQL5 Expert Advisor (volledig, met dashboard) | ✅ Geschreven. ⚠️ **Nog niet gecompileerd**: MetaEditor draait niet in deze Linux-cloudomgeving |
| TradingView Pine Script-versie (backtest op echte koersen) | ✅ Geschreven, ⚠️ nog niet in TradingView geladen. Zie INSTALL.md §F |
| Test op ECHTE XAUUSD-tickdata | ❌ **Geblokkeerd**: Dukascopy gaf eerst HTTP 429 (rate limit) en reset daarna elke verbinding vanuit deze omgeving |
| Strategieselectie op basis van echte OOS-resultaten | ❌ Wacht op echte data |
| Demo-forward-test | ❌ Moet op jouw MT5 (Mac/VPS) gebeuren |
| Live trading | 🔒 Niet geactiveerd. EA weigert echte accounts tenzij `InpAllowLiveTrading=true` |

## Eerlijke tussenconclusie
- Er is **nog geen strategie bewezen winstgevend**. Ik presenteer niets als winstgevend zonder OOS-resultaten op echte data.
- De null-modeltest laat zien wat er nodig is: bij een netto doel van €1 kost elke trade ca. €0,30–0,35. Een strategie moet dus een substantiële, robuuste voorspellende edge hebben. Ik heb geen onafhankelijk bewijs gevonden dat zo'n edge op tickniveau voor retail bestaat (RESEARCH.md §4–5).
- 100–1000 trades per dag is technisch mogelijk: de EA kan het, de frequentie is via `InpMaxTradesPerDay` begrensd en de koers beweegt vaak genoeg \$1,23. Maar elke extra trade zonder edge verliest gemiddeld ca. €0,30.

## Wat er in de map staat
```
gold-master-scalper/
  mql5/Experts/GoldMasterScalperAI.mq5   EA (installeren in MT5)
  mql5/Presets/*.set                     testinstellingen
  tradingview/GoldMasterScalperAI.pine   TradingView-strategie (backtest)
  research/engine.py                     tick-simulator + kostenmodel
  research/strategies.py                 S1–S5 + random-controle (1:1 met EA-logica)
  research/run_research.py               walk-forward + OOS + stress-test
  research/download_ticks.py             Dukascopy-downloader (gratis tickdata)
  research/mt5_csv.py                    MT5-tick-export -> onderzoeksformaat
  research/synthetic.py                  null-model-generator
  research/test_engine.py                unit tests
  results/                               alle runs (JSON + logs)
  INSTALL.md, RESEARCH.md, BACKTEST_RESULTS.md, DECISIONS.md, NEXT_STEPS.md
```
