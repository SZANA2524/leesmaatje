# RESEARCH.md — GOLD MASTER SCALPER AI: onderzoek naar bestaande gold-bots en strategieën

*Onderzoeksdatum: december 2026. Verkoperscijfers (winrates, ratings, groeipercentages) zijn claims van de verkopers zelf. Ze zijn niet onafhankelijk geverifieerd, tenzij dat er expliciet bij staat.*

---

## 1. Bekende gold-EA's en gold-bots: methode en rode vlaggen

### 1.1 MQL5 Market (betaalde EA's)

| EA / categorie | Geclaimde methode | Rode vlaggen / opmerkingen |
|---|---|---|
| **Quantum Queen MT5** ([listing](https://www.mql5.com/en/market/product/118805)) | Gold-EA. De verkoper noemt hem de "best verkochte EA in de geschiedenis van MQL5", met een rating van 4,98 uit ca. 428 reviews en een winrate van meer dan 75% ([verkopersprofiel](https://mql5.com/en/users/weredeu)). | Een kritische communitypost beoordeelt hem als "bad". Die post schat ~4000 verkopen en tot ~$2,5M omzet, en stelt dat er voor goud mogelijk "simpelweg geen betrouwbare strategie" is ([MQL5 blog](https://www.mql5.com/en/blogs/post/765783)). Dat is een mening, geen test. Het grootste deel van het verdienmodel ligt in de verkoop van licenties, niet in de trading zelf. |
| **Gold Reaper** (Wim Schrynemakers) ([profiel](https://www.mql5.com/zh/users/strueli)) | Gold-EA, gepromoot via "gevestigde forex-YouTubekanalen". | Claimt +105% groei in 2025. Ik heb geen onafhankelijke bevestiging gevonden. |
| **Generieke "AI"/"Quantum"/"Neural"-gold-EA's** (bijv. [AI Gold Prime](https://www.mql5.com/en/market/product/164820), [Gold Neural Network Scalper Pro](https://www.mql5.com/en/market/product/153370), [Deep Genesis AI](https://www.mql5.com/en/market/product/181180), [Gold Quantum King](https://www.mql5.com/en/market/product/140102)) | "AI", "neural network", "quantum". Meestal is onduidelijk wat het model werkelijk doet. | Het "AI"-label is marketing zonder verifieerbare uitleg. Een MQL5-post waarschuwt dat sommige "AI EA"-verkopers nepbrokers gebruiken om controleerbaar ogende nep-accounts te tonen ([MQL5 blog](https://www.mql5.com/en/blogs/post/769042)). |
| **Openlijke grid/martingale-gold-EA's** (bijv. [XANDER Grid XAUUSD](https://www.mql5.com/en/forum/508176/60014391), [Gold Martingale Hedge X](https://www.mql5.com/en/market/product/186182), [Gold Divergence BOS Martingale](https://www.mql5.com/en/market/product/184645), [Adaptive Martingale](https://www.mql5.com/en/market/product/166400)) | Grid / martingale / hedge. De positie wordt vergroot als de koers tegen de trade in loopt. | In één test maakte een martingale-grid-EA 13.208 orders in 23 maanden. De lotgrootte groeide daarbij van 0,01 naar meer dan 0,4 ([MQL5 blog](https://www.mql5.com/en/blogs/post/781928)). Op het forum heet martingale op XAUUSD een "mathematical ticking time bomb" ([forum](https://www.mql5.com/en/forum/502291)). |
| **"Tick scalpers" / M1-scalpers** (bijv. [Super Scalping EA Gold Tick Scalper](https://www.mql5.com/en/market/product/175365), [M1 Gold Scalper EA](https://www.mql5.com/en/market/product/163733)) | Tick momentum, M1-breakouts. | Hiervoor is een backtest met echte ticks, echte spread en vertraging nodig. Zonder dat zijn de resultaten vrijwel zinloos (zie 1.4). |

**Over "top sellers":** ik heb geen openbare, verifieerbare verkoopranking gevonden. Dat Quantum Queen de best verkochte EA is, zegt alleen de verkoper.

### 1.2 GitHub / open source

- GitHub-topic [`gold-ea`](https://github.com/topics/gold-ea): onder meer een gratis MT5-gold-EA op basis van Fair Value Gap en Order Block. De auteur meldt zelf 45% winrate en +48,7% in een backtest van 6 maanden. Dat is een korte periode, er is geen live track record en het is niet geverifieerd.
- [Stochastic Scalper XAUUSD (forge.mql5.io)](https://forge.mql5.io/360485339/Stochastic-Scalper-XAUUSD-MQL5): een scalper op stochastic-crossovers, met bronbestand (.mq5) en een limiet tegen overtrading.
- [MQL5 Code Base: GSLP Active Research EA](https://www.mql5.com/en/code/75652): een onderzoekstool, geen tradingsysteem. De documentatie raadt aan te testen op XAUUSD M5 met echte ticks.
- Van geen van deze repo's heb ik licentievoorwaarden of live resultaten kunnen verifiëren.

### 1.3 YouTube / TikTok / Telegram / Reddit

- Group-IB beschrijft campagnes met tientallen YouTube-kanalen en netwerken van nep-reviewsites die mensen naar frauduleuze platforms leiden ([Group-IB](https://www.group-ib.com/blog/exposing-investment-scams/)).
- Forumberichten noemen YouTube-EA's die alleen Bitcoin accepteren en "resultaten" laten zien via Telegram ([FPA](https://www.forexpeacearmy.com/community/threads/youtube-forex-expert-advisor.69523/latest)). Er zijn ook meldingen van ingehuurde spammers die een gold-EA promoten ([FPA: Aureum Quant](https://www.forexpeacearmy.com/community/threads/hired-spammers-asking-about-aureum-quant-ea.88175/post-485240)).
- Supergoldbot heeft Trustpilot-reviews die het een scam noemen omdat terugbetaling uitblijft ([Trustpilot](https://au.trustpilot.com/review/supergoldbot.com)). Dit zijn niet-geverifieerde gebruikersclaims.

### 1.4 Algemene rode vlaggen (checklist)

1. **Grid/martingale/averaging**: lees "recovery mode" en "smart averaging" als signalen. Let op veel open posities in dezelfde richting en floating drawdown die wekenlang oploopt ([MQL5](https://www.mql5.com/en/blogs/post/766446)).
2. **Grote SL tegenover kleine TP**, bijvoorbeeld SL $10–30 tegen TP $1–2. Dat geeft een hoge winrate en een verborgen staartrisico.
3. **Curve fitting**: honderd of meer inputs, een backtest zonder drawdown, of een equity curve die "te glad" is.
4. **"99% modelling quality"**: dat getal meet hoe dicht de tester de ticks heeft ingevuld, niet hoe nauwkeurig de data zijn ([MQL5](https://www.mql5.com/en/blogs/post/762517)). Gebruikers melden EA's die winst maken in "Every tick" en verlies in "Every tick based on real ticks" ([MQL5 forum](https://www.mql5.com/en/forum/226277)). Ook binnen MT5 hangen resultaten sterk af van de spread- en kostenaannames ([MQL5](https://www.mql5.com/en/blogs/post/773496)).
5. **Myfxbook-trucs**: screenshots in plaats van een klikbare link, accounts die maanden geleden zijn gestopt, en selectief tonen van alleen de winnende accounts. Een "Track record verified"-badge bevestigt dat de trades hebben plaatsgevonden, niet hoe riskant ze waren. "Trading privileges verified" is een aparte controle ([Myfxbook help](https://www.myfxbook.com/help/verification), [FPA](https://www.forexpeacearmy.com/forex-books/205/fake-myfxbook-accounts-scam), [dev.to](https://dev.to/xauusdrobot/how-to-read-a-myfxbook-record-before-trusting-any-trading-ea-cc7)).
6. **Signal-accounts die ineens leeglopen of verdwijnen.** Dit is typisch voor martingale. Ik heb voor specifieke gold-EA's geen gedocumenteerde, geverifieerde "blown account"-gevallen kunnen vinden, maar het patroon wordt op fora veel genoemd.

---

## 2. Waarom "veel kleine winsten" vaak negatieve expectancy betekent

**Expectancy** = P(win) × gemiddelde winst − P(verlies) × gemiddeld verlies − kosten.

- **Een winrate zegt niets zonder de R:R.** Met TP = $1 en SL = $10 ligt het break-evenpunt op 91% winrate. Daar komen de kosten nog bij.
- **Bij random-walk-gedrag** hangt de kans dat de TP vóór de SL wordt geraakt ongeveer af van de afstanden: P(TP eerst) ≈ SL / (TP + SL). Een kleine TP met een grote SL geeft dus automatisch een hoge winrate, ook zonder edge. Kosten (spread, commissie, slippage) maken de expectancy dan negatief.
- **Staartrisico.** Bij grid/martingale of een zeer ruime SL zie je maandenlang winst en daarna één event (NFP, FOMC, een weekendgap) dat alles terugneemt. Een SL helpt niet bij gaps: de order wordt gevuld op de eerste beschikbare prijs ([MQL5](https://www.mql5.com/en/blogs/post/781405)).
- **Hoe eerlijk bewijs eruitziet:**
  - Live (geen demo) en minstens 6–12 maanden, met beide Myfxbook-badges.
  - Gepubliceerde max drawdown, gemiddelde winst en verlies, profit factor na kosten en het aantal trades.
  - Backtest met echte ticks, echte variabele spread en commissie, en gesimuleerde vertraging.
  - Out-of-sample- en walk-forward-test, met weinig parameters.
  - Robuustheidstests: Monte Carlo en parameters verschuiven.
  - Vooraf vastgelegde regels en een vergelijking met een simpele benchmark.

---

## 3. Realistische XAUUSD-kosten (retail, 2025–2026)

| Item | Typische waarde | Bron / opmerking |
|---|---|---|
| Contractgrootte | 100 oz per lot (standaard bij de meeste brokers) | **Controleer `SYMBOL_TRADE_CONTRACT_SIZE` per broker.** Ik heb dit voor IC Markets niet kunnen bevestigen ([spec sheet](https://cdn.icmarkets.com/uploads/Commodity+Specification+Sheet.pdf)). |
| Waarde van een $1,00-beweging bij 0,01 lot | 1 oz × $1 = **$1** | Volgt uit 100 oz per lot. |
| Raw/ECN-spread | Adverteerd "vanaf" 0,05–0,08. Realistisch gemiddeld ca. **$0,10–0,30** per oz buiten nieuws | IC Markets "vanaf 0,05" ([IC](https://icmarkets.com.au/en/trade-gold)), Pepperstone Razor "vanaf 0,08" ([Pepperstone](https://pepperstone.com/en-eu/go/trade-gold-on-razor/)). Officiële gemiddelden heb ik niet gevonden, dus de range is een schatting. |
| Standaardaccount-spread | Ca. **$0,20–0,50**, commissie zit in de spread | Pepperstone Standard: "costs included in the spread" ([Pepperstone](https://pepperstone.com/en/go/ways-to-trade-gold)). |
| Commissie | **$3,50 per lot per kant = $7 round turn** (IC Markets MT, Pepperstone Razor). Dat is **$0,07 per 0,01 lot** | [IC Markets](https://www.icmarkets.com/trading-accounts/overview), [Pepperstone](https://pepperstone.com/en-eu/go/trade-gold-on-razor/) |
| Slippage | Normaal ca. $0,00–0,20. Rond nieuws vaak $0,50 tot enkele dollars | Brokers publiceren dit zelden onafhankelijk. Exness-cijfers zijn eigen marketing ([dailyforex PR](https://www.dailyforex.com/press-release/2025/11/exness-redefines-trading-conditions-with-better-than-market-conditions/237118)). **Niet geverifieerd.** |
| Stops level | Vaak 0, of 20–50 points (= $0,20–0,50 bij 2 decimalen) | [MQL5](https://www.mql5.com/en/blogs/post/776956), [fxnx](https://fxnx.com/en/blog/xauusd-contract-specifications-mt5-every-field-explained). Controleer `SYMBOL_TRADE_STOPS_LEVEL` en `SYMBOL_TRADE_FREEZE_LEVEL`. |

**Totale round-trip-kosten bij 0,01 lot (ECN):** ca. $0,17–0,40 per trade (spread + $0,07 commissie + slippage). Op een standaardaccount is dat ca. $0,20–0,60.

### Regels voor scalping en HFT

- **Retailbrokers** verbieden vooral latency-arbitrage en het uitbuiten van prijsfeeds. Ze kunnen trades terugdraaien of winst schrappen ([FinanceFeeds](https://financefeeds.com/price-right-can-broker-cancel-profitable-trades/), [Fusion Markets](https://fusionmarkets.freshdesk.com/support/solutions/articles/51000308112-do-you-allow-arbitrage-)). Een vaste minimale houdtijd heb ik bij grote ECN-brokers niet in de voorwaarden gevonden. Wel kan een broker bij "toxic flow" naar B-book-limieten gaan, extra vertraging toevoegen of het account sluiten.
- **Propfirms** hanteren vaak een minimale houdtijd van 5 seconden tot 2–3 minuten. Winst uit te kort aangehouden trades kan vervallen. Voor goud worden soms strengere limieten gebruikt ([BabyPips](https://www.babypips.com/news/explainer-prop-firm-minimum-hold-time-rules), [Xpert Funding](https://intercom.help/xpert-funding-64f3f57feafd/en/articles/12788608-is-there-a-minimum-time-i-must-hold-my-trades-1-min-holding-rule), [fxnx](https://fxnx.com/en/blog/why-some-prop-firms-stopped-offering-gold-how-check)).
- **Lees altijd de actuele Client Agreement en Order Execution Policy van je eigen broker.**

---

## 4. Academische en praktijkbevindingen over korte-termijn voorspelbaarheid van goud

- **Nieuws (NFP, CPI, GDP, FOMC):**
  - Werkgelegenheid, GDP, CPI en persoonlijk inkomen hebben de grootste impact op de intraday volatiliteit van COMEX-goud (Cai, Cheung & Wong 2001, [RePEc](https://ideas.repec.org/a/wly/jfutmk/v21y2001i3p257-278.html)).
  - De handel reageert binnen ca. 90 seconden. Werkloosheids- en GDP-verrassingen hebben het grootste effect, en dat effect is groter bij meer onenigheid tussen voorspellers (Smales & Yang 2015, [RePEc](https://econpapers.repec.org/RePEc:eee:finana:v:41:y:2015:i:c:p:292-302)).
  - Hogere volatiliteit rond nieuws gaat samen met **hogere handelskosten** (Smales, O'Grady & Yang 2015, [Curtin PDF](https://espace.curtin.edu.au/bitstream/handle/20.500.11937/28039/227202_227202.pdf?sequence=2)).
  - Er zijn aanwijzingen dat de aanpassing na FOMC-schokken langer dan 5 minuten doorloopt ([CESifo WP](https://cesifo.org/DocDL/cesifo1_wp8445.pdf)). Of dat na retailkosten exploiteerbaar is, is niet aangetoond.
- **Sessie-effecten:**
  - Er is sterke intraday periodiciteit rond het openen en sluiten van de grote markten (Batten et al., [Brunel](https://bura.brunel.ac.uk/bitstream/2438/21825/6/FullText.pdf); Batten & Lucey, [TCD](https://www.tcd.ie/triss/assets/PDFs/iiis/iiisdp225.pdf)).
  - Sessiestudie Tokyo/Londen/New York (Iwatsubo, Watkins & Xu, [Kobe](https://www.econ.kobe-u.ac.jp/wp/wp-content/uploads/2023/06/1715.pdf)).
  - New Yorkse futures domineren gemiddeld de prijsvorming (Hauptfleisch, Putniņš & Lucey, [UTS](https://opus.lib.uts.edu.au/bitstream/10453/41414/4/GoldILS%20JFutMkt%20Forthcoming.pdf)).
  - Een masterscriptie vindt een "hat-shaped" patroon: stijging tijdens de Aziatische uren en daling in de rest van de dag ([CBS](https://research-api.cbs.dk/ws/portalfiles/portal/59803241/651553_Thesis_Contract_13383.pdf)). Dit is studentenwerk.
- **Volatiliteitsclustering** is robuust aangetoond (GARCH; [NYU V-Lab](https://vlab.stern.nyu.edu/volatility/VOL.gold:com-r.garch)). Volatiliteit is dus beter voorspelbaar dan richting. Dat helpt bij het kiezen van SL-afstand en positiegrootte, maar levert niet direct een edge in de richting op.
- **Momentum tegenover mean reversion:** op dagbasis vonden Caporale & Plastun een contrarian-effect voor goud. Op tickniveau heb ik **geen** peer-reviewed bewijs gevonden voor een robuuste, na kosten winstgevende tick-momentum- of mean-reversion-edge voor retail. Microstructuurruis zoals bid-ask bounce lijkt op mean reversion, maar valt grotendeels binnen de spread.

---

## 5. Haalbaarheid: 100–1000 trades per dag, $1 netto per trade, 0,01 lot

- **$1 netto** bij 0,01 lot betekent dat de koers ca. **$1,20–1,40 in jouw richting** moet bewegen, omdat de kosten ca. $0,20–0,40 zijn. De kosten zijn dus **20–40% van de beoogde winst**.
- **Break-even-voorbeelden** (kosten $0,30, symmetrische afstanden):
  - TP = SL = $1,30 bruto geeft winst +$1,00 en verlies −$1,60. Break-even ligt bij ca. **61,5% winrate**. Een random walk geeft ~50%, dus ca. −$0,30 per trade.
  - SL = $6, TP = $1,30 geeft winst +$1,00 en verlies −$6,30. Break-even ligt bij ca. **86% winrate**.
- **Kostenlast per dag:**
  - 100 trades ≈ $20–40 aan kosten.
  - 1000 trades ≈ $200–400 aan kosten.
  - Bij 1000 trades moet de bruto edge per trade structureel groter zijn dan ca. $0,30. Ik heb daar geen bewijs voor gevonden.
- **Frequentie:** 1000 trades in ~23 handelsuren is ongeveer één trade per 80 seconden. Dat betekent:
  - houdtijden van seconden tot minuten, waardoor je botst met propfirm-houdtijden en de "toxic flow"-detectie van brokers;
  - gevoeligheid voor latency (retail-MT5 via VPS, requotes, slippage);
  - veel trades in illiquide uren of nieuwsuren met brede spreads.
- **Realistischer ontwerp:**
  - Weinig trades met een hogere verwachte beweging per trade, zoals sessie-breakouts of nieuwsvolatiliteit met een volatiliteitsfilter.
  - Een vaste SL en geen grid of martingale. Een TP/SL-verhouding die past bij de gemeten hit rate.
  - Een spreadfilter (niet traden als de spread boven de drempel ligt) en een nieuwsfilter.
  - Testen met echte ticks, broker-specifieke spread, commissie en vertraging, gevolgd door minimaal 1–3 maanden forward test op een klein live account.
- **Conclusie:** 100–1000 trades per dag met $1 netto per trade bij 0,01 lot is onder retailkosten **zeer waarschijnlijk niet haalbaar** met een positieve expectancy. Ik heb geen onafhankelijk geverifieerd systeem gevonden dat dit aantoonbaar doet. Systemen die het lijken te doen, verbergen het risico meestal in een grote SL, grid of martingale, of in optimistische backtests.

---

### Wat niet geverifieerd kon worden
- Actuele gemiddelde (in plaats van minimale) XAUUSD-spreads per broker.
- Onafhankelijke slippage-statistieken.
- De officiële verkoopranking van MQL5.
- Concrete, gedocumenteerde "blown signal"-gevallen van specifieke gold-EA's.
- Bindende houdtijdregels bij grote retail-ECN-brokers.

