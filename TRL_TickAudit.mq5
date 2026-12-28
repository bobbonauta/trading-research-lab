// One-shot EURUSD quote audit. No trade requests or account identifiers.
#property strict

void OnStart()
{
   if(!TerminalInfoInteger(TERMINAL_CONNECTED) ||
      AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO ||
      TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) ||
      TerminalInfoString(TERMINAL_DATA_PATH)!="E:\\EA Tester\\MT5-TRL" ||
      _Symbol!="EURUSD")
   {
      Print("TRL: require TRL portable folder, connected demo, Algo Trading off, EURUSD.");
      return;
   }
   datetime days[]={D'2018.03.14',D'2019.03.13',D'2020.03.18',
                    D'2021.03.17',D'2022.03.16',D'2023.07.05'};
   for(int i=0;i<ArraySize(days);i++)
   {
      string name="TRL_EURUSD_"+TimeToString(days[i],TIME_DATE)+".csv";
      if(FileIsExist(name)) { Print("TRL: already exists ",name); continue; }
      ulong start=(ulong)days[i]*1000;
      MqlTick ticks[];
      ResetLastError();
      int n=CopyTicksRange(_Symbol,ticks,COPY_TICKS_ALL,start,start+86400000-1);
      int err=GetLastError();
      if(n<=0 || err!=0) { Print("TRL: unavailable ",name," error ",err); continue; }
      int f=FileOpen(name,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(f==INVALID_HANDLE) { Print("TRL: cannot write ",name); return; }
      bool ok=FileWrite(f,"time_msc","bid","ask","flags")>0;
      for(int j=0;j<n && ok && !IsStopped();j++)
         ok=FileWrite(f,ticks[j].time_msc,DoubleToString(ticks[j].bid,_Digits),
                      DoubleToString(ticks[j].ask,_Digits),ticks[j].flags)>0;
      FileClose(f);
      if(!ok || IsStopped()) { Print("TRL: incomplete ",name); return; }
      Print("TRL: ",name," rows ",n);
   }
}
