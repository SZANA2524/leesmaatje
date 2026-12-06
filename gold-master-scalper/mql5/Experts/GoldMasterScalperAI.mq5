//+------------------------------------------------------------------+
//|                                        GoldMasterScalperAI.mq5   |
//|  GOLD MASTER SCALPER AI - XAUUSD tick micro-scalper (MT5)        |
//|                                                                  |
//|  - One explicit, testable entry model per run (no random entries)|
//|  - Every trade has a broker-side stop-loss and take-profit       |
//|  - TP is computed from the desired NET profit in account currency|
//|    (spread, commission and currency conversion included)         |
//|  - NO martingale, NO grid, NO averaging down                     |
//|  - Demo-only by default (InpAllowLiveTrading = false)            |
//|                                                                  |
//|  Research, backtests and decisions: see project /docs            |
//+------------------------------------------------------------------+
#property copyright "GOLD MASTER SCALPER AI"
#property version   "1.00"
#property description "XAUUSD micro-scalper. Fixed SL/TP, no martingale/grid. Demo-only unless explicitly enabled."

#include <Trade/Trade.mqh>

//--------------------------------------------------------------------- enums
enum ENUM_GMS_STRATEGY
  {
   STRAT_MOMENTUM = 0,        // S1 Tick momentum
   STRAT_MEAN_REVERSION = 1,  // S2 Mean reversion (fade stretch from EMA)
   STRAT_BREAKOUT = 2,        // S3 Micro breakout of tight box
   STRAT_TREND_PULLBACK = 3,  // S4 Trend + pullback
   STRAT_MOMENTUM_TREND = 4   // S5 Momentum in slow-trend direction
  };

enum ENUM_GMS_STATE
  {
   STATE_RUNNING = 0,
   STATE_PAUSED  = 1,         // no new entries, open trades managed
   STATE_STOPPED = 2,         // everything closed, no trading
   STATE_HALTED  = 3          // risk limit hit (daily loss / drawdown)
  };

//--------------------------------------------------------------------- inputs
input group "=== Algemeen ==="
input ENUM_GMS_STRATEGY InpStrategy      = STRAT_TREND_PULLBACK; // Strategie
input long   InpMagic                    = 26120601;   // Magic number
input bool   InpAllowLiveTrading         = false;      // Live (echt geld) toestaan? (standaard NEE)
input bool   InpStartPaused              = false;      // Start in pauze-stand

input group "=== Winstdoel & lot ==="
input double InpLots                     = 0.01;       // Lotgrootte
input double InpNetTargetAccCcy          = 1.00;       // Netto winstdoel per trade (accountvaluta, bv. EUR)
input double InpCommissionPerLotRT       = 7.0;        // Commissie per 1.0 lot round-turn (accountvaluta; 0 bij standard account)
input double InpSLMultiple               = 1.0;        // SL-afstand = factor x TP-afstand
input double InpMaxSLPrice               = 5.0;        // Harde max SL-afstand in prijs (USD/oz)
input int    InpTimeExitSec              = 600;        // Tijdsexit na N seconden (0 = uit)
input int    InpCooldownSec              = 5;          // Wachttijd na elke trade (s)

input group "=== Strategie-parameters (tijd in seconden) ==="
input int    InpVolWindowSec             = 300;        // Volatiliteitsvenster (range van mid)
input double InpMinVol                   = 1.0;        // Min. range in venster (USD) om te handelen
input double InpMaxVol                   = 25.0;       // Max. range in venster (USD) - extreme volatiliteit filter
input int    InpLookbackSec              = 10;         // S1/S5: momentum lookback
input double InpMomentumK                = 0.6;        // S1/S5: beweging > K x vol
input int    InpEmaFastSec               = 30;         // S2/S4: snelle EMA tijdconstante
input double InpDevK                     = 0.3;        // S2/S4: afwijking > K x vol
input int    InpEmaSlowSec               = 900;        // S4/S5: trend EMA tijdconstante
input int    InpBoxSec                   = 120;        // S3: box venster
input double InpBoxMaxFrac               = 0.5;        // S3: box range < frac x vol

input group "=== Kosten- en marktfilters ==="
input double InpMaxSpreadPrice           = 0.40;       // Max spread (USD/oz)
input int    InpMaxSlippagePoints        = 30;         // Max slippage (points)
input int    InpServerGMTOffset          = 2;          // Server-tijd minus UTC in uren (bv. 2 winter / 3 zomer)
input int    InpSessionStartHour         = 7;          // Handelen vanaf uur (UTC)
input int    InpSessionEndHour           = 20;         // Handelen tot uur (UTC)
input bool   InpSkipFridayLate           = true;       // Geen nieuwe trades vrijdag na 19:00 UTC
input int    InpStaleTickSec             = 20;         // Geen trade als laatste tick ouder is (verbinding)

input group "=== Nieuwsfilter ==="
input bool   InpNewsFilter               = true;       // Gebruik MT5 economische kalender (USD, high impact)
input int    InpNewsMinutesBefore        = 15;         // Pauze minuten voor nieuws
input int    InpNewsMinutesAfter         = 15;         // Pauze minuten na nieuws
input double InpSpikeHaltPrice           = 8.0;        // Pauze als prijs > X USD beweegt in 60s
input int    InpSpikeHaltMinutes         = 10;         // ...voor N minuten

input group "=== Risicobeheer ==="
input int    InpMaxPositions             = 1;          // Max gelijktijdige posities (deze EA)
input int    InpMaxTradesPerDay          = 300;        // Max trades per dag
input double InpMaxRiskPctPerTrade       = 1.0;        // Max risico per trade (% equity) - verlaagt lot of blokkeert
input double InpDailyLossLimitPct        = 3.0;        // Daglimiet verlies (% van balans bij dagstart)
input double InpMaxDrawdownPct           = 10.0;       // Max drawdown vanaf equity-piek (%) -> HALT
input int    InpMaxConsecErrors          = 5;          // Max opeenvolgende orderfouten -> pauze

input group "=== Dashboard & logging ==="
input bool   InpShowDashboard            = true;       // Toon dashboard
input bool   InpLogToFile                = true;       // Log naar MQL5/Files/GoldMasterScalperAI_*.log
input int    InpDashX                    = 10;         // Dashboard X
input int    InpDashY                    = 25;         // Dashboard Y

//--------------------------------------------------------------------- globals
CTrade         g_trade;
ENUM_GMS_STATE g_state = STATE_RUNNING;
string         g_haltReason = "";

// tick ring buffer (time-based windows)
#define BUF_SIZE 65536
long   g_bufT[BUF_SIZE];
double g_bufMid[BUF_SIZE];
int    g_bufHead = 0;        // next write index
int    g_bufCount = 0;

double g_emaFast = 0, g_emaSlow = 0;
long   g_lastMsc = 0;
bool   g_emaInit = false;

// slow EMA history for slope (sampled every second)
#define SLOW_HIST 4096
double g_slowHist[SLOW_HIST];
long   g_slowHistT[SLOW_HIST];
int    g_slowHead = 0, g_slowCount = 0;

// stats
int      g_dayOfYear = -1;
double   g_dayStartBalance = 0;
int      g_tradesToday = 0;
double   g_equityPeak = 0;
datetime g_nextEntryTime = 0;
datetime g_spikeHaltUntil = 0;
int      g_consecErrors = 0;
string   g_lastSignal = "-";
string   g_blockReason = "";
int      g_logHandle = INVALID_HANDLE;

// cached symbol data
double g_point, g_tickSize, g_tickValue, g_contract;
int    g_digits;

// dashboard object prefix
const string PFX = "GMS_";

//+------------------------------------------------------------------+
//| Logging                                                          |
//+------------------------------------------------------------------+
void Log(const string msg)
  {
   string line = TimeToString(TimeCurrent(), TIME_DATE|TIME_SECONDS) + " | " + msg;
   Print(line);
   if(g_logHandle != INVALID_HANDLE)
     {
      FileWriteString(g_logHandle, line + "\r\n");
      FileFlush(g_logHandle);
     }
  }

//+------------------------------------------------------------------+
//| Init                                                             |
//+------------------------------------------------------------------+
int OnInit()
  {
   if(InpLogToFile)
     {
      string fn = "GoldMasterScalperAI_" + _Symbol + "_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + ".log";
      g_logHandle = FileOpen(fn, FILE_WRITE|FILE_READ|FILE_TXT|FILE_ANSI|FILE_SHARE_READ);
      if(g_logHandle != INVALID_HANDLE)
         FileSeek(g_logHandle, 0, SEEK_END);
     }

   // --- symbol sanity
   if(StringFind(_Symbol, "XAU") < 0 && StringFind(_Symbol, "GOLD") < 0)
      Log("WAARSCHUWING: EA is ontworpen voor XAUUSD, huidige symbool = " + _Symbol);

   g_point     = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   g_tickSize  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   g_tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   g_contract  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE);
   g_digits    = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   if(g_tickSize <= 0 || g_point <= 0)
     {
      Log("FOUT: ongeldige symboolgegevens");
      return INIT_FAILED;
     }

   // --- lot validation
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(InpLots < vmin || InpLots > vmax)
     {
      Log(StringFormat("FOUT: lot %.2f buiten broker-limieten [%.2f - %.2f]", InpLots, vmin, vmax));
      return INIT_PARAMETERS_INCORRECT;
     }

   // --- live-trading guard
   ENUM_ACCOUNT_TRADE_MODE mode = (ENUM_ACCOUNT_TRADE_MODE)AccountInfoInteger(ACCOUNT_TRADE_MODE);
   if(mode == ACCOUNT_TRADE_MODE_REAL && !InpAllowLiveTrading)
     {
      Log("GEBLOKKEERD: dit is een ECHT account en InpAllowLiveTrading=false. EA draait alleen op demo.");
      Alert("GOLD MASTER SCALPER AI: echt account gedetecteerd - trading uitgeschakeld (alleen demo).");
      g_state = STATE_STOPPED;
      g_haltReason = "Echt account (live niet toegestaan)";
     }
   else if(InpStartPaused)
      g_state = STATE_PAUSED;

   g_trade.SetExpertMagicNumber((ulong)InpMagic);
   g_trade.SetDeviationInPoints(InpMaxSlippagePoints);
   g_trade.SetTypeFillingBySymbol(_Symbol);
   g_trade.SetAsyncMode(false);

   g_equityPeak = AccountInfoDouble(ACCOUNT_EQUITY);
   ResetDay();

   Log(StringFormat("Start: %s | strategie=%s | lot=%.2f | netto doel=%.2f %s | TP-afstand=%.3f | SL-afstand=%.3f | stopslevel=%d pts | contract=%.0f",
                    _Symbol, EnumToString(InpStrategy), InpLots, InpNetTargetAccCcy,
                    AccountInfoString(ACCOUNT_CURRENCY), TpDistance(), SlDistance(),
                    (int)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL), g_contract));

   if(InpShowDashboard)
      CreateDashboard();
   EventSetTimer(1);
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   ObjectsDeleteAll(0, PFX);
   Log("Stop (reason " + IntegerToString(reason) + ")");
   if(g_logHandle != INVALID_HANDLE)
      FileClose(g_logHandle);
  }

//+------------------------------------------------------------------+
//| Cost model: price distance for the NET target                    |
//+------------------------------------------------------------------+
double MoneyPerPricePerLot()
  {
   // account-currency P/L for a 1.0 price move with 1.0 lot (MT5 converts currency)
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   if(tv <= 0) tv = g_tickValue;
   return tv / g_tickSize;
  }

double TpDistance()
  {
   // TP is measured on the exit side (BUY: bid >= ask_entry + d), so spread is included automatically
   double money = InpNetTargetAccCcy + InpCommissionPerLotRT * InpLots;
   double d = money / (MoneyPerPricePerLot() * InpLots);
   return NormalizeToTick(d);
  }

double SlDistance()
  {
   double d = MathMin(TpDistance() * InpSLMultiple, InpMaxSLPrice);
   double minStop = (SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) + 2) * g_point;
   return NormalizeToTick(MathMax(d, minStop));
  }

double NormalizeToTick(double price)
  {
   return MathRound(price / g_tickSize) * g_tickSize;
  }

//+------------------------------------------------------------------+
//| Tick buffer & features (identical to research/strategies.py)     |
//+------------------------------------------------------------------+
void PushTick(long msc, double mid)
  {
   g_bufT[g_bufHead] = msc;
   g_bufMid[g_bufHead] = mid;
   g_bufHead = (g_bufHead + 1) % BUF_SIZE;
   if(g_bufCount < BUF_SIZE) g_bufCount++;

   if(!g_emaInit)
     {
      g_emaFast = mid; g_emaSlow = mid; g_emaInit = true;
     }
   else
     {
      double dt = (msc - g_lastMsc) / 1000.0;
      if(dt < 0) dt = 0;
      g_emaFast += (1.0 - MathExp(-dt / (double)InpEmaFastSec)) * (mid - g_emaFast);
      g_emaSlow += (1.0 - MathExp(-dt / (double)InpEmaSlowSec)) * (mid - g_emaSlow);
     }
   g_lastMsc = msc;

   // sample slow EMA once per second for slope
   int last = (g_slowHead - 1 + SLOW_HIST) % SLOW_HIST;
   if(g_slowCount == 0 || msc - g_slowHistT[last] >= 1000)
     {
      g_slowHist[g_slowHead] = g_emaSlow;
      g_slowHistT[g_slowHead] = msc;
      g_slowHead = (g_slowHead + 1) % SLOW_HIST;
      if(g_slowCount < SLOW_HIST) g_slowCount++;
     }
  }

// mid at the first tick with time >= now - sec (causal window start)
bool MidAtLookback(int sec, double &out)
  {
   if(g_bufCount < 2) return false;
   long now = g_bufT[(g_bufHead - 1 + BUF_SIZE) % BUF_SIZE];
   long lim = now - (long)sec * 1000;
   int idx = -1;
   for(int k = 1; k <= g_bufCount; k++)
     {
      int p = (g_bufHead - k + BUF_SIZE) % BUF_SIZE;
      if(g_bufT[p] < lim) break;
      idx = p;
     }
   if(idx < 0) return false;
   // need history that actually covers the window
   int oldest = (g_bufHead - g_bufCount + BUF_SIZE) % BUF_SIZE;
   if(g_bufT[oldest] > lim) return false;
   out = g_bufMid[idx];
   return true;
  }

// max/min of mid over trailing window. skipLatest: exclude the newest tick
bool RangeOver(int sec, bool skipLatest, double &hi, double &lo)
  {
   if(g_bufCount < 3) return false;
   int start = skipLatest ? 2 : 1;
   long ref = g_bufT[(g_bufHead - start + BUF_SIZE) % BUF_SIZE];
   long lim = ref - (long)sec * 1000;
   int oldest = (g_bufHead - g_bufCount + BUF_SIZE) % BUF_SIZE;
   if(g_bufT[oldest] > lim) return false;   // window not filled yet
   hi = -DBL_MAX; lo = DBL_MAX;
   for(int k = start; k <= g_bufCount; k++)
     {
      int p = (g_bufHead - k + BUF_SIZE) % BUF_SIZE;
      if(g_bufT[p] < lim) break;
      double m = g_bufMid[p];
      if(m > hi) hi = m;
      if(m < lo) lo = m;
     }
   return (hi >= lo);
  }

bool SlowSlope(double &slope)
  {
   int back = MathMin(SLOW_HIST - 2, MathMax(1, InpEmaSlowSec / 3));
   if(g_slowCount <= back) return false;
   int cur = (g_slowHead - 1 + SLOW_HIST) % SLOW_HIST;
   int old = (g_slowHead - 1 - back + SLOW_HIST * 4) % SLOW_HIST;
   slope = g_slowHist[cur] - g_slowHist[old];
   return true;
  }

//+------------------------------------------------------------------+
//| Signal: +1 BUY, -1 SELL, 0 none                                  |
//+------------------------------------------------------------------+
int ComputeSignal(double mid)
  {
   double hi, lo;
   if(!RangeOver(InpVolWindowSec, false, hi, lo)) return 0;
   double vol = hi - lo;
   if(vol < InpMinVol) { g_blockReason = "Te weinig volatiliteit"; return 0; }
   if(vol > InpMaxVol) { g_blockReason = "Extreme volatiliteit";   return 0; }

   switch(InpStrategy)
     {
      case STRAT_MOMENTUM:
        {
         double past;
         if(!MidAtLookback(InpLookbackSec, past)) return 0;
         double mv = mid - past;
         if(mv >  InpMomentumK * vol) return 1;
         if(mv < -InpMomentumK * vol) return -1;
         return 0;
        }
      case STRAT_MEAN_REVERSION:
        {
         double dev = mid - g_emaFast;
         if(dev < -InpDevK * vol) return 1;
         if(dev >  InpDevK * vol) return -1;
         return 0;
        }
      case STRAT_BREAKOUT:
        {
         double bh, bl;
         if(!RangeOver(InpBoxSec, true, bh, bl)) return 0;
         if((bh - bl) >= InpBoxMaxFrac * vol) return 0;
         if(mid > bh) return 1;
         if(mid < bl) return -1;
         return 0;
        }
      case STRAT_TREND_PULLBACK:
        {
         double slope;
         if(!SlowSlope(slope)) return 0;
         double dev = mid - g_emaFast;
         if(slope >  0.1 * vol && dev < -InpDevK * vol) return 1;
         if(slope < -0.1 * vol && dev >  InpDevK * vol) return -1;
         return 0;
        }
      case STRAT_MOMENTUM_TREND:
        {
         double past, slope;
         if(!MidAtLookback(InpLookbackSec, past) || !SlowSlope(slope)) return 0;
         double mv = mid - past;
         if(mv >  InpMomentumK * vol && slope > 0) return 1;
         if(mv < -InpMomentumK * vol && slope < 0) return -1;
         return 0;
        }
     }
   return 0;
  }

//+------------------------------------------------------------------+
//| Risk / filters                                                   |
//+------------------------------------------------------------------+
void ResetDay()
  {
   MqlDateTime t; TimeToStruct(TimeCurrent(), t);
   g_dayOfYear = t.day_of_year;
   g_dayStartBalance = AccountInfoDouble(ACCOUNT_BALANCE);
   g_tradesToday = 0;
   if(g_state == STATE_HALTED && StringFind(g_haltReason, "Daglimiet") >= 0)
     {
      g_state = STATE_RUNNING;
      g_haltReason = "";
      Log("Nieuwe dag: daglimiet gereset, trading hervat");
     }
  }

int MyPositions()
  {
   int n = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic) n++;
     }
   return n;
  }

double TodayClosedProfit(int &countOut)
  {
   countOut = 0;
   MqlDateTime t; TimeToStruct(TimeCurrent(), t);
   t.hour = 0; t.min = 0; t.sec = 0;
   datetime from = StructToTime(t);
   if(!HistorySelect(from, TimeCurrent() + 60)) return 0;
   double sum = 0;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong d = HistoryDealGetTicket(i);
      if(HistoryDealGetInteger(d, DEAL_MAGIC) != InpMagic || HistoryDealGetString(d, DEAL_SYMBOL) != _Symbol) continue;
      long entry = HistoryDealGetInteger(d, DEAL_ENTRY);
      sum += HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_COMMISSION) + HistoryDealGetDouble(d, DEAL_SWAP)
             + HistoryDealGetDouble(d, DEAL_FEE);
      if(entry == DEAL_ENTRY_OUT || entry == DEAL_ENTRY_OUT_BY) countOut++;
     }
   return sum;
  }

bool CheckRiskLimits()
  {
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq > g_equityPeak) g_equityPeak = eq;

   if(g_equityPeak > 0 && (g_equityPeak - eq) / g_equityPeak * 100.0 >= InpMaxDrawdownPct)
     {
      Halt(StringFormat("Max drawdown %.1f%% bereikt", InpMaxDrawdownPct));
      return false;
     }
   double dayPL = eq - g_dayStartBalance;
   if(g_dayStartBalance > 0 && -dayPL / g_dayStartBalance * 100.0 >= InpDailyLossLimitPct)
     {
      Halt(StringFormat("Daglimiet verlies %.1f%% bereikt", InpDailyLossLimitPct));
      return false;
     }
   return true;
  }

void Halt(const string why)
  {
   if(g_state == STATE_HALTED) return;
   g_state = STATE_HALTED;
   g_haltReason = why;
   Log("HALT: " + why + " - alle posities sluiten");
   CloseAll();
  }

bool NewsBlocked()
  {
   if(!InpNewsFilter) return false;
   if(MQLInfoInteger(MQL_TESTER)) return false;       // calendar not available in tester
   MqlCalendarValue vals[];
   datetime now = TimeTradeServer();
   datetime from = now - InpNewsMinutesAfter * 60;
   datetime to   = now + InpNewsMinutesBefore * 60;
   int n = CalendarValueHistory(vals, from, to, NULL, "USD");
   for(int i = 0; i < n; i++)
     {
      MqlCalendarEvent ev;
      if(!CalendarEventById(vals[i].event_id, ev)) continue;
      if(ev.importance == CALENDAR_IMPORTANCE_HIGH)
        {
         g_blockReason = "Nieuws: " + ev.name;
         return true;
        }
     }
   return false;
  }

bool SpikeBlocked(double mid)
  {
   if(TimeCurrent() < g_spikeHaltUntil) { g_blockReason = "Spike-pauze"; return true; }
   double hi, lo;
   if(RangeOver(60, false, hi, lo) && (hi - lo) > InpSpikeHaltPrice)
     {
      g_spikeHaltUntil = TimeCurrent() + InpSpikeHaltMinutes * 60;
      Log(StringFormat("Spike gedetecteerd (%.2f USD in 60s) - pauze %d min", hi - lo, InpSpikeHaltMinutes));
      g_blockReason = "Spike-pauze";
      return true;
     }
   return false;
  }

bool SessionOk()
  {
   MqlDateTime t; TimeToStruct(TimeCurrent() - InpServerGMTOffset * 3600, t);   // UTC
   bool inHours = (InpSessionStartHour <= InpSessionEndHour)
                  ? (t.hour >= InpSessionStartHour && t.hour < InpSessionEndHour)
                  : (t.hour >= InpSessionStartHour || t.hour < InpSessionEndHour);
   if(!inHours) { g_blockReason = "Buiten sessie"; return false; }
   if(InpSkipFridayLate && t.day_of_week == 5 && t.hour >= 19) { g_blockReason = "Vrijdagavond"; return false; }
   return true;
  }

double RiskCheckedLots(double slDist)
  {
   double lots = InpLots;
   double riskMoney = slDist * MoneyPerPricePerLot() * lots + InpCommissionPerLotRT * lots;
   double maxRisk = AccountInfoDouble(ACCOUNT_EQUITY) * InpMaxRiskPctPerTrade / 100.0;
   if(riskMoney > maxRisk)
     {
      double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
      double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
      double perLot = slDist * MoneyPerPricePerLot() + InpCommissionPerLotRT;
      lots = MathFloor((maxRisk / perLot) / step) * step;
      if(lots < vmin) return 0;   // even min lot is too risky -> no trade
     }
   return lots;
  }

//+------------------------------------------------------------------+
//| Order execution                                                  |
//+------------------------------------------------------------------+
bool OpenTrade(int dir)
  {
   MqlTick tk;
   if(!SymbolInfoTick(_Symbol, tk)) return false;
   double tpD = TpDistance(), slD = SlDistance();
   double lots = RiskCheckedLots(slD);
   if(lots <= 0) { g_blockReason = "Risico per trade te groot voor min. lot"; return false; }

   // margin check
   double margin;
   ENUM_ORDER_TYPE ot = dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   double price = dir > 0 ? tk.ask : tk.bid;
   if(!OrderCalcMargin(ot, _Symbol, lots, price, margin) || margin > AccountInfoDouble(ACCOUNT_MARGIN_FREE) * 0.9)
     {
      g_blockReason = "Onvoldoende marge";
      return false;
     }

   double sl, tp;
   if(dir > 0) { sl = price - slD; tp = price + tpD; }
   else        { sl = price + slD; tp = price - tpD; }
   sl = NormalizeDouble(sl, g_digits); tp = NormalizeDouble(tp, g_digits);

   string cmt = "GMS " + IntegerToString((int)InpStrategy);
   bool ok = dir > 0 ? g_trade.Buy(lots, _Symbol, price, sl, tp, cmt)
                     : g_trade.Sell(lots, _Symbol, price, sl, tp, cmt);
   uint rc = g_trade.ResultRetcode();
   if(!ok || (rc != TRADE_RETCODE_DONE && rc != TRADE_RETCODE_PLACED && rc != TRADE_RETCODE_DONE_PARTIAL))
     {
      g_consecErrors++;
      Log(StringFormat("ORDER FOUT %s: retcode=%u %s (fout %d/%d)", dir > 0 ? "BUY" : "SELL", rc,
                       g_trade.ResultRetcodeDescription(), g_consecErrors, InpMaxConsecErrors));
      if(g_consecErrors >= InpMaxConsecErrors)
        {
         g_state = STATE_PAUSED;
         g_haltReason = "Te veel orderfouten";
         Log("PAUZE: te veel opeenvolgende orderfouten");
        }
      return false;
     }
   g_consecErrors = 0;
   g_tradesToday++;
   Log(StringFormat("OPEN %s %.2f @ %.2f SL=%.2f TP=%.2f spread=%.2f", dir > 0 ? "BUY" : "SELL", lots,
                    g_trade.ResultPrice(), sl, tp, tk.ask - tk.bid));
   return true;
  }

void ManageOpenPositions()
  {
   if(InpTimeExitSec <= 0) return;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol || PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      datetime opened = (datetime)PositionGetInteger(POSITION_TIME);
      if(TimeCurrent() - opened >= InpTimeExitSec)
        {
         if(g_trade.PositionClose(tk, (ulong)InpMaxSlippagePoints))
            Log(StringFormat("TIJDSEXIT ticket %I64u na %d s", tk, InpTimeExitSec));
         else
            Log(StringFormat("Tijdsexit mislukt ticket %I64u: %u", tk, g_trade.ResultRetcode()));
        }
     }
  }

void CloseAll()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol || PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      for(int attempt = 0; attempt < 3; attempt++)
        {
         if(g_trade.PositionClose(tk, (ulong)InpMaxSlippagePoints)) break;
         Log(StringFormat("Sluiten mislukt ticket %I64u poging %d: %u", tk, attempt + 1, g_trade.ResultRetcode()));
         Sleep(200);
        }
     }
  }

//+------------------------------------------------------------------+
//| Main tick                                                        |
//+------------------------------------------------------------------+
void OnTick()
  {
   MqlTick tk;
   if(!SymbolInfoTick(_Symbol, tk)) return;
   double mid = 0.5 * (tk.bid + tk.ask);
   PushTick(tk.time_msc, mid);

   MqlDateTime t; TimeToStruct(TimeCurrent(), t);
   if(t.day_of_year != g_dayOfYear) ResetDay();

   ManageOpenPositions();

   if(g_state == STATE_STOPPED) return;
   if(!CheckRiskLimits()) return;
   if(g_state != STATE_RUNNING) return;

   g_blockReason = "";
   // --- filters
   if(!TerminalInfoInteger(TERMINAL_CONNECTED) && !MQLInfoInteger(MQL_TESTER)) { g_blockReason = "Geen verbinding"; return; }
   if(!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) && !MQLInfoInteger(MQL_TESTER)) { g_blockReason = "AutoTrading uit"; return; }
   if(TimeCurrent() - (datetime)(tk.time_msc / 1000) > InpStaleTickSec) { g_blockReason = "Verouderde tick"; return; }
   if((tk.ask - tk.bid) > InpMaxSpreadPrice) { g_blockReason = "Spread te hoog"; return; }
   if(MyPositions() >= InpMaxPositions) { g_blockReason = "Max posities"; return; }
   if(g_tradesToday >= InpMaxTradesPerDay) { g_blockReason = "Max trades/dag"; return; }
   if(TimeCurrent() < g_nextEntryTime) { g_blockReason = "Cooldown"; return; }
   if(!SessionOk()) return;
   if(SpikeBlocked(mid)) return;
   if(NewsBlocked()) return;

   int sig = ComputeSignal(mid);
   if(sig == 0) return;
   g_lastSignal = (sig > 0 ? "BUY " : "SELL ") + TimeToString(TimeCurrent(), TIME_SECONDS);
   if(OpenTrade(sig))
      g_nextEntryTime = TimeCurrent() + InpCooldownSec;
  }

// cooldown starts when a position closes
void OnTradeTransaction(const MqlTradeTransaction &trans, const MqlTradeRequest &req, const MqlTradeResult &res)
  {
   if(trans.type != TRADE_TRANSACTION_DEAL_ADD) return;
   if(!HistoryDealSelect(trans.deal)) return;
   if(HistoryDealGetInteger(trans.deal, DEAL_MAGIC) != InpMagic) return;
   long entry = HistoryDealGetInteger(trans.deal, DEAL_ENTRY);
   if(entry == DEAL_ENTRY_OUT || entry == DEAL_ENTRY_OUT_BY)
     {
      double p = HistoryDealGetDouble(trans.deal, DEAL_PROFIT) + HistoryDealGetDouble(trans.deal, DEAL_COMMISSION)
                 + HistoryDealGetDouble(trans.deal, DEAL_SWAP) + HistoryDealGetDouble(trans.deal, DEAL_FEE);
      long reason = HistoryDealGetInteger(trans.deal, DEAL_REASON);
      string r = reason == DEAL_REASON_TP ? "TP" : (reason == DEAL_REASON_SL ? "SL" : "EXIT");
      Log(StringFormat("CLOSE %s netto %.2f %s", r, p, AccountInfoString(ACCOUNT_CURRENCY)));
      g_nextEntryTime = TimeCurrent() + InpCooldownSec;
     }
  }

void OnTimer()
  {
   if(InpShowDashboard) UpdateDashboard();
  }

//+------------------------------------------------------------------+
//| Dashboard                                                        |
//+------------------------------------------------------------------+
void MakeLabel(const string name, int x, int y, const string text, color c, int size = 9)
  {
   string n = PFX + name;
   if(ObjectFind(0, n) < 0)
     {
      ObjectCreate(0, n, OBJ_LABEL, 0, 0, 0);
      ObjectSetInteger(0, n, OBJPROP_CORNER, CORNER_LEFT_UPPER);
      ObjectSetString(0, n, OBJPROP_FONT, "Consolas");
      ObjectSetInteger(0, n, OBJPROP_SELECTABLE, false);
      ObjectSetInteger(0, n, OBJPROP_HIDDEN, true);
     }
   ObjectSetInteger(0, n, OBJPROP_XDISTANCE, x);
   ObjectSetInteger(0, n, OBJPROP_YDISTANCE, y);
   ObjectSetInteger(0, n, OBJPROP_FONTSIZE, size);
   ObjectSetInteger(0, n, OBJPROP_COLOR, c);
   ObjectSetString(0, n, OBJPROP_TEXT, text);
  }

void MakeButton(const string name, int x, int y, int w, const string text, color bg)
  {
   string n = PFX + name;
   if(ObjectFind(0, n) < 0)
      ObjectCreate(0, n, OBJ_BUTTON, 0, 0, 0);
   ObjectSetInteger(0, n, OBJPROP_CORNER, CORNER_LEFT_UPPER);
   ObjectSetInteger(0, n, OBJPROP_XDISTANCE, x);
   ObjectSetInteger(0, n, OBJPROP_YDISTANCE, y);
   ObjectSetInteger(0, n, OBJPROP_XSIZE, w);
   ObjectSetInteger(0, n, OBJPROP_YSIZE, 24);
   ObjectSetInteger(0, n, OBJPROP_BGCOLOR, bg);
   ObjectSetInteger(0, n, OBJPROP_COLOR, clrWhite);
   ObjectSetInteger(0, n, OBJPROP_FONTSIZE, 9);
   ObjectSetString(0, n, OBJPROP_TEXT, text);
   ObjectSetInteger(0, n, OBJPROP_SELECTABLE, false);
   ObjectSetInteger(0, n, OBJPROP_STATE, false);
  }

void CreateDashboard()
  {
   string bg = PFX + "BG";
   ObjectCreate(0, bg, OBJ_RECTANGLE_LABEL, 0, 0, 0);
   ObjectSetInteger(0, bg, OBJPROP_XDISTANCE, InpDashX - 5);
   ObjectSetInteger(0, bg, OBJPROP_YDISTANCE, InpDashY - 5);
   ObjectSetInteger(0, bg, OBJPROP_XSIZE, 330);
   ObjectSetInteger(0, bg, OBJPROP_YSIZE, 395);
   ObjectSetInteger(0, bg, OBJPROP_BGCOLOR, C'18,22,30');
   ObjectSetInteger(0, bg, OBJPROP_BORDER_TYPE, BORDER_FLAT);
   ObjectSetInteger(0, bg, OBJPROP_COLOR, C'212,175,55');
   ObjectSetInteger(0, bg, OBJPROP_SELECTABLE, false);
   ObjectSetInteger(0, bg, OBJPROP_HIDDEN, true);

   int by = InpDashY + 355;
   MakeButton("BTN_START", InpDashX, by, 100, "START", C'30,130,70');
   MakeButton("BTN_PAUSE", InpDashX + 107, by, 100, "PAUZE", C'190,130,20');
   MakeButton("BTN_STOP",  InpDashX + 214, by, 106, "STOP + SLUIT", C'170,40,40');
   UpdateDashboard();
  }

struct HistStats { int trades; int wins; double gross_win; double gross_loss; double net; double maxdd; };

void ComputeHistStats(HistStats &s)
  {
   s.trades = 0; s.wins = 0; s.gross_win = 0; s.gross_loss = 0; s.net = 0; s.maxdd = 0;
   if(!HistorySelect(0, TimeCurrent() + 60)) return;
   double eq = 0, peak = 0;
   // aggregate per position id so commission on the entry deal is attributed correctly
   ulong lastPos = 0; double posPL = 0; bool havePos = false;
   int total = HistoryDealsTotal();
   for(int i = 0; i < total; i++)
     {
      ulong d = HistoryDealGetTicket(i);
      if(HistoryDealGetInteger(d, DEAL_MAGIC) != InpMagic || HistoryDealGetString(d, DEAL_SYMBOL) != _Symbol) continue;
      double pl = HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_COMMISSION)
                  + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_FEE);
      long entry = HistoryDealGetInteger(d, DEAL_ENTRY);
      s.net += pl;
      eq += pl; if(eq > peak) peak = eq; if(peak - eq > s.maxdd) s.maxdd = peak - eq;
      if(entry == DEAL_ENTRY_IN) { posPL = pl; havePos = true; continue; }
      if(entry == DEAL_ENTRY_OUT || entry == DEAL_ENTRY_OUT_BY)
        {
         double tradePL = (havePos ? posPL : 0) + pl;
         havePos = false; posPL = 0;
         s.trades++;
         if(tradePL > 0) { s.wins++; s.gross_win += tradePL; } else s.gross_loss += -tradePL;
        }
     }
  }

void UpdateDashboard()
  {
   if(!InpShowDashboard) return;
   HistStats hs; ComputeHistStats(hs);
   string ccy = AccountInfoString(ACCOUNT_CURRENCY);
   double bal = AccountInfoDouble(ACCOUNT_BALANCE), eq = AccountInfoDouble(ACCOUNT_EQUITY);
   double floating = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic)
         floating += PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
     }
   MqlTick tk; SymbolInfoTick(_Symbol, tk);
   double dd = g_equityPeak > 0 ? (g_equityPeak - eq) / g_equityPeak * 100.0 : 0;
   double pf = hs.gross_loss > 0 ? hs.gross_win / hs.gross_loss : 0;
   double wr = hs.trades > 0 ? 100.0 * hs.wins / hs.trades : 0;

   string st = ""; color sc = clrRed;
   switch(g_state)
     {
      case STATE_RUNNING: st = "ACTIEF";   sc = clrLime;   break;
      case STATE_PAUSED:  st = "PAUZE";    sc = clrOrange; break;
      case STATE_STOPPED: st = "GESTOPT";  sc = clrRed;    break;
      default:            st = "HALT";     sc = clrRed;    break;
     }
   bool demo = AccountInfoInteger(ACCOUNT_TRADE_MODE) != ACCOUNT_TRADE_MODE_REAL;
   int x = InpDashX, y = InpDashY, h = 17;
   color w = C'225,225,225', gold = C'212,175,55';
   MakeLabel("T0", x, y, "GOLD MASTER SCALPER AI", gold, 11); y += h + 6;
   MakeLabel("T1", x, y, StringFormat("Status: %s  %s", st, demo ? "[DEMO]" : "[LIVE]"), sc); y += h;
   MakeLabel("T2", x, y, g_haltReason != "" ? "Reden: " + g_haltReason : (g_blockReason != "" ? "Wacht: " + g_blockReason : "Zoekt signaal..."), w); y += h;
   MakeLabel("T3", x, y, "Strategie: " + EnumToString(InpStrategy), w); y += h + 4;
   MakeLabel("A1", x, y, StringFormat("Saldo:          %10.2f %s", bal, ccy), w); y += h;
   MakeLabel("A2", x, y, StringFormat("Equity:         %10.2f %s", eq, ccy), w); y += h;
   MakeLabel("A3", x, y, StringFormat("Open winst:     %10.2f %s", floating, ccy), floating >= 0 ? clrLime : clrTomato); y += h;
   MakeLabel("A4", x, y, StringFormat("Netto (EA):     %10.2f %s", hs.net, ccy), hs.net >= 0 ? clrLime : clrTomato); y += h + 4;
   MakeLabel("B1", x, y, StringFormat("Trades totaal:  %6d   vandaag: %d", hs.trades, g_tradesToday), w); y += h;
   MakeLabel("B2", x, y, StringFormat("Winrate:        %6.1f %%", wr), w); y += h;
   MakeLabel("B3", x, y, StringFormat("Profit factor:  %6.2f", pf), w); y += h;
   MakeLabel("B4", x, y, StringFormat("Drawdown:       %6.2f %% (EA max %.2f)", dd, hs.maxdd), w); y += h;
   MakeLabel("B5", x, y, StringFormat("Open posities:  %6d / %d", MyPositions(), InpMaxPositions), w); y += h + 4;
   MakeLabel("C1", x, y, StringFormat("Spread:         %6.2f (max %.2f)", tk.ask - tk.bid, InpMaxSpreadPrice),
             (tk.ask - tk.bid) > InpMaxSpreadPrice ? clrTomato : w); y += h;
   MakeLabel("C2", x, y, StringFormat("TP / SL afst.:  %.2f / %.2f", TpDistance(), SlDistance()), w); y += h;
   MakeLabel("C3", x, y, "Laatste signaal: " + g_lastSignal, w); y += h;
   ChartRedraw();
  }

void OnChartEvent(const int id, const long &lparam, const double &dparam, const string &sparam)
  {
   if(id != CHARTEVENT_OBJECT_CLICK) return;
   if(sparam == PFX + "BTN_START")
     {
      ENUM_ACCOUNT_TRADE_MODE mode = (ENUM_ACCOUNT_TRADE_MODE)AccountInfoInteger(ACCOUNT_TRADE_MODE);
      if(mode == ACCOUNT_TRADE_MODE_REAL && !InpAllowLiveTrading)
         Log("START geweigerd: echt account en live trading niet toegestaan");
      else
        {
         g_state = STATE_RUNNING; g_haltReason = ""; g_consecErrors = 0;
         g_equityPeak = AccountInfoDouble(ACCOUNT_EQUITY);
         Log("START via dashboard");
        }
     }
   else if(sparam == PFX + "BTN_PAUSE")
     {
      if(g_state == STATE_RUNNING) { g_state = STATE_PAUSED; Log("PAUZE via dashboard"); }
     }
   else if(sparam == PFX + "BTN_STOP")
     {
      g_state = STATE_STOPPED;
      g_haltReason = "Handmatig gestopt";
      Log("STOP via dashboard - alle posities sluiten");
      CloseAll();
     }
   ObjectSetInteger(0, sparam, OBJPROP_STATE, false);
   UpdateDashboard();
  }
//+------------------------------------------------------------------+
