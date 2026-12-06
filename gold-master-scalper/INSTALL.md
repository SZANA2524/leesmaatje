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

## F. TradingView (backtest op echte goudkoersen, zonder downloaden)
1. Open op tradingview.com een chart van **OANDA:XAUUSD** (of de XAUUSD van je eigen broker) met timeframe **1 minuut**.
   Seconden-charts (1s/5s) geven een nauwkeuriger beeld, maar vereisen een Premium-abonnement.
2. Open de **Pine Editor** onderin.
3. Plak de inhoud van `tradingview/GoldMasterScalperAI.pine` en klik op **Opslaan** en daarna op **Toevoegen aan grafiek**.
4. Controleer bij ⚙️ → **Eigenschappen**:
   - Commissie = **0,16 per contract**. Dat is (spread $0,25 + commissie $0,07) / 2 per order. Wijkt jouw spread af? Neem dan de waarde over die het dashboard toont bij "Commissie in Eigenschappen".
   - Margin = 1% (al ingesteld).
5. Open de **Strategy Tester** onderin en bekijk:
   - Overzicht: netto winst, profit factor, max drawdown;
   - Lijst met trades.
   Het dashboard rechtsboven toont dezelfde cijfers in EUR.
6. **Test eerlijk:**
   - Kies bij "Test vanaf/tot" eerst een periode om in te stellen, bijvoorbeeld de eerste 2 maanden.
   - Test daarna met dezelfde instellingen op de maanden erna, zonder nog iets te veranderen.
   - Alleen dat tweede resultaat telt.
7. **Stuur mij de resultaten**, dan analyseer ik ze en kies ik de beste strategie. Je kunt de lijst met trades exporteren (Strategy Tester → ⤓ Exporteren) of een screenshot van het overzicht sturen.

**Beperkingen van TradingView:**
- TradingView test op bars, niet op losse ticks. Bij een kleine TP van $1,48 kan TP én SL binnen één minuut-bar vallen. Zonder Premium ("bar magnifier") gokt TradingView dan de volgorde. Resultaten op een 1-minuut-chart kunnen daardoor te optimistisch of te pessimistisch zijn.
- Chartprijzen bevatten geen echte spread. Die zit daarom in de commissie.
- TradingView kan zelf **geen orders plaatsen in MT5**. Automatisch handelen vanuit TradingView kan alleen via webhook-alerts (betaald abonnement) plus een betaalde bridge zoals PineConnector. Dat doe ik niet zonder jouw toestemming. De aanbevolen route is: in TradingView testen, en de MT5-EA laten handelen.
