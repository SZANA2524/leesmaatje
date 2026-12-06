# NEXT_STEPS.md

## 1. Echte tickdata verkrijgen (blokkerend)
Kies één van de drie routes. Route A of B is het beste: dan test je op data van je eigen broker.

**0. TradingView (snelste route).** Laad `tradingview/GoldMasterScalperAI.pine` (INSTALL.md §F), test alle 5 strategieën en stuur de resultaten.

**A. MT5-export van je eigen broker (aanbevolen)**
1. Open in MT5 **Bekijken → Symbolen → Ticks**.
2. Kies XAUUSD en een periode van minimaal 3, liefst 6–12 maanden.
3. Klik op **Exporteren** en sla het CSV-bestand op.
4. Zet het bestand in de projectmap en draai:
   `python research/mt5_csv.py ticks.csv data --utc-offset 2`
   Gebruik de offset van je broker.

**B. Dukascopy vanaf je eigen computer** (gratis, werkt meestal wel vanaf een thuis-IP)
`python research/download_ticks.py 2025-06-01 2026-11-30 data`
Dit duurt ca. 30 seconden per dag door de beleefde vertraging.

**C. Een volgende cloudsessie** probeert Dukascopy opnieuw. De omgeving "leesmaatje (XAUUSD tick data)" heeft die host al toegestaan.

## 2. Onderzoek op echte data (zelfstandig, zodra de data er is)
1. `python research/run_research.py --data data --out results/real`
2. Vul BACKTEST_RESULTS.md Run 2 in.
3. Accepteer een strategie alleen als ze aan ALLE criteria voldoet:
   - OOS-expectancy > 0 na kosten;
   - PF > 1,15;
   - positief in ≥ 60% van de testweken;
   - stress-test nog positief;
   - beter dan de random-controle;
   - minimaal 300 OOS-trades.
4. Voldoet er niets? Dan volgen gerichte hypotheses, telkens één wijziging met een hertest:
   - alleen London-open en NY-open (07–09 en 13–16 UTC);
   - een hogere min-volatiliteit;
   - TP groter dan €1 (bijvoorbeeld €3), zodat de kosten relatief kleiner worden;
   - entries alleen bij een smalle spread (≤ \$0,20).
5. Zet de winnende parameters in een `.set`-preset en in de EA-standaardwaarden.

## 3. Compileren en testen in MT5 (op jouw Mac of een Windows-VPS)
1. Compileer in MetaEditor (F7). Meld eventuele compilerfouten, dan los ik ze op.
2. Draai de Strategy Tester met de modus **"Every tick based on real ticks"**, XAUUSD, en de periode uit stap 2. Gebruik ook **Forward 1/3** in de tester.
3. Vergelijk de uitkomst met de Python-resultaten. Grote verschillen wijzen op broker-specifieke kosten of uitvoering.

## 4. Demo-forward-test: minimaal 4 weken
Draai op een demo-account bij dezelfde broker, met een VPS dicht bij de brokerserver. Daarna volgt de beoordeling. Alleen bij positieve resultaten vraag ik je toestemming voor live trading.
