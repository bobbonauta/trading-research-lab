import unittest
import numpy as np
from trl026 import signals,evaluate
from trl025 import setup,H


class CampaignTests(unittest.TestCase):
    def test_signals(self):
        def calc(last):
            p=np.array([100,101,102,103,104,105,106,107,108]+last)
            return signals(p,[0,3,6,9,12],2)
        self.assertEqual(calc([108,110,112]),{"027":1})
        self.assertEqual(calc([108,115,107]),{"028":-1})
        self.assertEqual(calc([108,107,108]),{"029":1})
        self.assertEqual(calc([108,109,106]),{})
        self.assertFalse(evaluate([[],[]])["passed"])

    def test_entry_boundary(self):
        x=np.arange(14*H,19*H+1,60000)
        b=np.arange(len(x))+120000
        b[180:]+=np.arange(len(x)-180)
        rows=np.rec.fromarrays([x,b/1e5,(b+2)/1e5], names="time_msc,bid,ask")
        sample=setup("GBPUSD",0,rows,policy=signals)
        self.assertEqual(sample[0].hour,18)
        self.assertEqual(sample[1][-1].at.hour,19)
        self.assertEqual(sample[-1],{"027":1})
