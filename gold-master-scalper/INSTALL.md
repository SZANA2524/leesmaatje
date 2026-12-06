# INSTALL.md: GOLD MASTER SCALPER AI installeren (demo)

## A. MetaTrader 5 op je Mac
Er zijn twee opties:
1. **MT5 voor macOS.** Download het via metatrader5.com of via je broker. Het is een Wine-verpakte app. De EA, de Strategy Tester en de economische kalender werken daarin.
2. **Een Windows-VPS** (aanbevolen voor 24/5 scalping). Kies een VPS dicht bij de server van je broker, zodat de latency onder 10 ms blijft. Je Mac hoeft dan niet aan te staan.

## B. EA installeren
1. Kies in MT5 **Bestand → Open Data Folder**.
2. Kopieer `mql5/Experts/GoldMasterScalperAI.mq5` naar `MQL5/Experts/`.
3. Kopieer `mql5/Presets/*.set` naar `MQL5/Presets/`.
4. Open de **MetaEditor** (F4), open het bestand en compileer met **F7**. Je moet "0 errors" zien.
   Krijg je compilerfouten? Stuur de foutregels door, dan los ik ze op. Ik kon in de cloudomgeving niet compileren.
5. Ga terug naar MT5 en zet **AutoTrading** aan (knop "Algo Trading").

## C. Starten op een demo-account
1. Open een demo-account bij een ECN-/raw-spread-broker met lage XAUUSD-spreads.
2. Open een XAUUSD-chart. De timeframe maakt niet uit, want de EA werkt op ticks.
3. Sleep **GoldMasterScalperAI** op de chart. Zet bij de opties **Algo Trading toestaan** aan en laad de preset.
4. Stel deze waarden in:
   - `InpServerGMTOffset`: de servertijd van je broker min UTC. Vaak is dat 2 in de winter en 3 in de zomer.
   - `InpCommissionPerLotRT`: de commissie van je account in EUR per 1,0 lot round-turn. Bij een standaardaccount zonder commissie is dat 0.
5. Het dashboard verschijnt linksboven, met deze knoppen:
   - **START**: handel actief;
   - **PAUZE**: geen nieuwe trades, open trades lopen door;
   - **STOP + SLUIT**: sluit alles en stopt.
6. Het logbestand staat in `MQL5/Files/GoldMasterScalperAI_<symbool>_<login>.log`.

## D. Strategy Tester (backtest met echte ticks)
1. Open de tester met **Ctrl+R** en kies Expert `GoldMasterScalperAI` en symbool XAUUSD.
2. Kies **Modelling: "Every tick based on real ticks"**. Dit is cruciaal.
3. Kies **Forward: 1/3**. Dan wordt het laatste derde deel als out-of-sample gebruikt.
4. Kies **Deposit** in EUR. Leverage maakt weinig uit bij 0,01 lot.
5. Optimaliseer maximaal 2 tot 3 parameters tegelijk. Kijk vooral naar het **forward**-resultaat, niet naar de beste backtest.

## E. Veiligheid
- Op een echt account handelt de EA niet, zolang `InpAllowLiveTrading=false`. Dat is de standaardinstelling.
- Er is geen martingale, grid of bijkopen. Elke trade heeft een SL en TP bij de broker.
- Er zijn drie automatische stops:
  - de daglimiet (3%);
  - de maximale drawdown (10%, daarna HALT en alles sluiten);
  - 5 orderfouten op rij (daarna PAUZE).
