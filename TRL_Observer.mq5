// TRL-026 research monitor. No execution functions.
#property strict
#property version "1.00"
int lastState=-1;
datetime lastBar=0;
string statusText="";

bool Dedicated()
{
   return TerminalInfoString(TERMINAL_DATA_PATH)=="E:\\EA Tester\\MT5-TRL"
       && AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO
       && AccountInfoString(ACCOUNT_SERVER)=="ICMarketsEU-Demo";
}
string Label(int side)
{
   return side>0 ? "LONG" : side<0 ? "SHORT" : "FLAT";
}
void Refresh()
{
   if(!Dedicated() || !TerminalInfoInteger(TERMINAL_CONNECTED))
   {
      Comment("TRL-026 | Sospeso: demo TRL non connessa");
      return;
   }
   int state=(int)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED);
   if(lastState!=state)
   {
      Print("TRL026 OBSERVER ACTIVE ",_Symbol," ",EnumToString(_Period),
            " algo=",state," orders=disabled");
      lastState=state;
   }
   MqlRates b[];
   int n=CopyRates(_Symbol,PERIOD_H1,1,4,b);
   if(n!=4) {Comment("TRL-026 | Sincronizzazione H1"); return;}
   if(lastBar!=b[3].time)
   {
      lastBar=b[3].time;
      double prior=0, high=b[0].high, low=b[0].low;
      bool contiguous=true;
      for(int i=0;i<3;i++)
      {
         prior+=MathRound((b[i].high-b[i].low)/_Point);
         high=MathMax(high,b[i].high);
         low=MathMin(low,b[i].low);
         if(b[i+1].time-b[i].time!=3600) contiguous=false;
      }
      double o=b[3].open,c=b[3].close;
      double w=MathRound((b[3].high-b[3].low)/_Point);
      double d=MathCeil((prior+w)/8);
      int a=0, r=0, f=0;
      if(3*w>prior) a=c>high ? 1 : c<low ? -1 : 0;
      if(c<o && 2*MathRound((b[3].high-o)/_Point)>w) r=-1;
      if(c>o && 2*MathRound((o-b[3].low)/_Point)>w) r=1;
      double drift=MathRound((b[2].close-b[0].open)/_Point);
      if(3*w<prior && MathAbs(drift)>=d) f=drift>0 ? 1 : drift<0 ? -1 : 0;
      MqlDateTime now;
      TimeToStruct(lastBar+3600,now);
      bool inSample=(_Symbol=="XAUUSD" || _Symbol=="USTEC" || _Symbol=="US500" ||
                     _Symbol=="GBPUSD" || _Symbol=="USDJPY");
      statusText=StringFormat("H1 chiusa %s | D %.0f punti\n",TimeToString(lastBar+3600),d);
      if(!contiguous || d<=0) statusText+="Dati non contigui o range nullo";
      else statusText+=(inSample && now.hour==18 ? "Diagnostica 18h" : "Solo anteprima")+
         " | 027 "+Label(a)+" | 028 "+Label(r)+" | 029 "+Label(f);
      Print("TRL026 ",statusText);
   }
   Comment("TRL-026  |  DEMO  |  OSSERVAZIONE  |  ORDINI DISABILITATI\n",
           _Symbol,"  |  Modelli non validati  |  Algo globale ",state ? "ON" : "OFF",
           "\n",statusText,"\nControllo ",TimeToString(TimeLocal(),TIME_SECONDS));
}
int OnInit()
{
   if(!Dedicated() || !EventSetTimer(5)) return INIT_FAILED;
   Refresh();
   return INIT_SUCCEEDED;
}
void OnTimer(){ Refresh(); }
void OnDeinit(const int reason)
{
   EventKillTimer();
   Comment("");
   Print("TRL026 OBSERVER STOP ",reason);
}
