# BACKTEST_RESULTS.md

Alle resultaten zijn **na kosten**: spread (in de bid/ask-ticks), commissie $7 per lot round-turn ($0,07 per 0,01 lot), slippage $0,02 per oz op market-fills, en EUR/USD 1,16.
Doel per winsttrade: **€1,00 netto**. Bij 0,01 lot is daarvoor een koersbeweging van **$1,23** nodig, gemeten aan de exit-zijde.

## Run 1 (2026-12-06): engine-validatie op het NULL-model (synthetische random walk)

> **Let op:** dit zijn GEEN resultaten van de echte goudmarkt. De echte tickdata (Dukascopy) was in deze sessie niet bereikbaar (zie PROJECT_STATUS.md). Deze run controleert of de engine en de walk-forward-methode eerlijk werken.

**Data**
- 60 synthetische handelsdagen (juni–aug 2026, gegenereerd).
- Ca. 195.000 ticks per dag, dagrange ca. $65.
- Spread gemiddeld $0,26, bij rollover tot $0,55.
- Volatiliteitsclustering en sessie-afhankelijke tickfrequentie.
- De richting is per definitie **niet voorspelbaar**.

**Methode**
- Walk-forward: 3 weken optimaliseren, daarna de week erna testen met bevroren parameters. Dat herhaalt zich rollend (12 testweken).
- Grid: 4–12 entry-parameters × 6 exit-varianten. De SL is 1×, 2× of 4× de TP; de tijdsexit is 5 of 30 minuten.
- Sessie 07–20 UTC, maximale spread $0,40.

| Strategie | Gem. IS-netto per fold (€) | OOS trades | trades/dag | winrate | PF | expectancy €/trade | OOS netto € | max DD € | stress netto € (+$0,10 spread, 3× slip) |
|---|---|---|---|---|---|---|---|---|---|
| momentum | -11.2 | 272 | 6.0 | 71.3% | 0.75 | -0.242 | -65.9 | 79.9 | -99.1 |
| mean_reversion | -79.5 | 739 | 16.4 | 49.8% | 0.55 | -0.408 | -301.3 | 319.4 | -397.0 |
| breakout | -209.7 | 2007 | 44.6 | 65.5% | 0.67 | -0.318 | -639.1 | 646.2 | -933.6 |
| trend_pullback | -139.9 | 1403 | 31.2 | 57.8% | 0.62 | -0.341 | -479.0 | 487.3 | -650.4 |
| momentum_trend | -180.1 | 1677 | 37.3 | 62.3% | 0.63 | -0.366 | -613.9 | 620.3 | -781.4 |
| random (sl_mult_1.0) | – | 3921 | 65.3 | 39.8% | 0.56 | -0.315 | -1233.7 | 1236.5 | – |
| random (sl_mult_4.0) | – | 2871 | 47.9 | 75.8% | 0.73 | -0.281 | -807.0 | 820.8 | – |

**Conclusies Run 1**
1. **De engine is correct.**
   - Op een random walk verliest elke strategie ongeveer de kosten per trade: −€0,24 tot −€0,41.
   - De random-controle zit precies op de theoretische waarde. Met TP = SL = $1,23 en spread $0,26 is de kans op winst (SL − spread)/(TP + SL) ≈ 0,40. Gemeten: 39,8%.
2. **Een hoge winrate betekent niets.**
   - Met SL = 4× TP haalt random 75,8% winrate en verliest toch €0,28 per trade.
   - Precies dit mechanisme laten veel verkochte gold-EA's zien (zie RESEARCH.md).
3. **De walk-forward vangt overfitting.**
   - In sommige folds was het in-sample-resultaat positief, bijvoorbeeld momentum met +€12. Out-of-sample verdween dat elke keer.
   - Er komt dus geen "winnaar" uit die alleen op ruis is gebaseerd.
4. **De kostenlast is de kern van het probleem.**
   - Per trade kost het ca. $0,26 spread + $0,07 commissie + slippage. Dat is ongeveer **€0,30–0,35 per trade, tegenover een doel van €1**.
   - Een strategie heeft dus een echte voorspellende edge van ruim 25% van de TP-afstand nodig om break-even te draaien.

## Run 2: ECHTE XAUUSD-tickdata
*Nog niet uitgevoerd: de data is nog niet beschikbaar. Zie NEXT_STEPS.md. Draai na het downloaden:*
`python research/run_research.py --data data --out results/real`
