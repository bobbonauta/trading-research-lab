// TRL-043 diagnostic reader. No execution functions.
#property strict
#property version "4.20"
int lastState=-1;
datetime lastBar=0;
string statusText="";

bool Dedicated()
{
   return TerminalInfoString(TERMINAL_DATA_PATH)=="E:\\EA Tester\\MT5-TRL"
       && AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO
       && AccountInfoString(ACCOUNT_SERVER)=="ICMarketsEU-Demo";
}
void SessionInventory()
{
   int f=FileOpen("TRL027_sessions.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(f==INVALID_HANDLE) return;
   FileWrite(f,"symbol","weekday","index","start_seconds","end_seconds");
   int count=SymbolsTotal(false);
   for(int i=0;i<count && !IsStopped();i++)
   {
      string symbol=SymbolName(i,false);
      for(int d=0;d<7;d++)
      {
         datetime a,b;
         for(uint k=0;k<32;k++)
         {
            if(!SymbolInfoSessionTrade(symbol,(ENUM_DAY_OF_WEEK)d,k,a,b)) break;
            FileWrite(f,symbol,d,k,(long)a,(long)b);
         }
      }
   }
   FileClose(f);
   Print("TRL027 session inventory scan ",count);
}
void Refresh()
{
   if(!Dedicated() || !TerminalInfoInteger(TERMINAL_CONNECTED))
   {
      Comment("TRL-043 | Demo non connessa");
      return;
   }
   int state=(int)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED);
   if(lastState!=state)
   {
      Print("TRL043 OBSERVER ACTIVE ",_Symbol," ",EnumToString(_Period)," algo=",state," orders=disabled");
      lastState=state;
   }
   statusText="Laboratorio indisponibile";
   bool dual=FileIsExist("TRL042.txt") && TimeLocal()-(datetime)FileGetInteger("TRL042.txt",FILE_MODIFY_DATE)<300;
   int f=FileOpen(dual ? "TRL042.txt" : "TRL038.txt",FILE_READ|FILE_TXT|FILE_ANSI|FILE_SHARE_READ);
   if(f!=INVALID_HANDLE)
   {
      statusText="";
      for(int i=0;i<9 && !FileIsEnding(f);i++) statusText+=FileReadString(f)+"\n";
      long updated=StringToInteger(FileReadString(f));
      FileClose(f);
      if(TimeGMT()-updated>300) statusText="DATI SCADUTI\n"+statusText;
      if(dual)
      {
         int sim=FileOpen("TRL043.txt",FILE_READ|FILE_TXT|FILE_ANSI|FILE_SHARE_READ);
         if(sim!=INVALID_HANDLE)
         {
            if(TimeLocal()-(datetime)FileGetInteger(sim,FILE_MODIFY_DATE)>300) statusText+="SIM SCADUTA\n";
            while(!FileIsEnding(sim)) statusText+=FileReadString(sim)+"\n";
            FileClose(sim);
         }
         else statusText+="SIM non disponibile\n";
      }
      f=FileOpen("TRL038_"+_Symbol+".txt",FILE_READ|FILE_TXT|FILE_ANSI|FILE_SHARE_READ);
      if(f!=INVALID_HANDLE)
      {
         statusText+="Ultima previsione "+FileReadString(f);
         FileClose(f);
      }
      else statusText+="Nessuna previsione per questo simbolo";
   }
   Comment("TRL-043 | DEMO | SOLO DIAGNOSTICA | ORDINI DISABILITATI\n",
           _Symbol," | Algo globale ",state ? "ON" : "OFF"," | ",TimeToString(TimeLocal(),TIME_SECONDS),
           "\n",statusText);
}
int OnInit()
{
   if(TerminalInfoString(TERMINAL_DATA_PATH)!="E:\\EA Tester\\MT5-TRL" || !EventSetTimer(5))
      return INIT_FAILED;
   Refresh();
   return INIT_SUCCEEDED;
}
void OnTimer()
{
   Refresh();
   if(lastBar==0 && Dedicated() && TerminalInfoInteger(TERMINAL_CONNECTED))
   {
      SessionInventory();
      lastBar=TimeLocal();
   }
}
void OnDeinit(const int reason)
{
   EventKillTimer();
   Comment("");
   Print("TRL043 OBSERVER STOP ",reason);
}
