import unittest
import numpy as np
from trl025 import setup, record, SPEC, H
from backtest import quote_to_usd


class ContractTests(unittest.TestCase):
    def test_jpy(self):
        self.assertEqual(quote_to_usd(151,150,151,True),1)
        self.assertEqual(quote_to_usd(-150,150,151,True),-1)

    def test_five_contracts(self):
        for symbol,start in zip(SPEC,[3500,25000,7000,1.25,150]):
            digits,step,_,slip,fee = SPEC[symbol]
            scale = 10**digits
            t = np.arange(12*H,17*H+1,60000)
            points = round(start*scale)+np.minimum(np.arange(len(t)),240)*2
            rows = np.rec.fromarrays([t,points/scale,(points+1)/scale],names="time_msc,bid,ask")
            sample = setup(symbol,0,rows)
            self.assertNotIsInstance(sample,str)
            for follow in (True,False):
                book=[]
                record(symbol,sample,book,follow,False)
                q=book[0]["quantity"]
                loss=(1+2*slip)*q/scale
                if symbol=="USDJPY":
                    loss/=rows.bid[-1]
                self.assertAlmostEqual(book[0]["net"],-loss-2*fee*q/100000)
                self.assertAlmostEqual(q/step,round(q/step))
            self.assertEqual(setup(symbol,0,np.delete(rows,5)),"history")
