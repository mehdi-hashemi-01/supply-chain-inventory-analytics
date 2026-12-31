"""Run directly or with unittest. Compare vectorized results with a daily ledger."""
import unittest
from pathlib import Path
import importlib.util
import numpy as np
import pandas as pd

spec=importlib.util.spec_from_file_location('sim', Path(__file__).resolve().parents[1]/'scripts'/'23_simulate_inventory.py')
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def ledger(d,phase,lead,lot,review,level):
    # Independent reference, explicit outstanding orders and signed stock.
    stock=level+1+int(phase*lot) if lot else level
    arrivals=np.zeros(len(d)+lead,dtype=int)
    start,received=[],[]
    for t,need in enumerate(d):
        stock+=arrivals[t]
        position=stock+arrivals[t+1:t+lead+1].sum()
        if lot:
            while position<=level:
                arrivals[t+lead]+=lot
                position+=lot
        elif t%review==int(phase*review):
            arrivals[t+lead]=max(0,level-position)
        if t>=m.HISTORY:
            start.append(stock)
            received.append(arrivals[t]>0)
        stock-=need
    return np.array(start),np.array(received)


class InventoryChecks(unittest.TestCase):
    def test_trace(self):
        rng=np.random.default_rng(42)
        d=rng.poisson(5,size=(3,m.HISTORY+m.DAYS)).astype(np.int32)
        d[:,50:85]=0
        d[0,101]=230
        phase=np.array([[0.],[.35],[.99999]])
        for lead in [1,14,21,28]:
            for lot,review in [(1,0),(7,0),(102,0),(0,3),(0,7),(0,14)]:
                with self.subTest(lead=lead,lot=lot,review=review):
                    start,rec=m.base_trace(m.history(d,lead),phase,lot,review)
                    for i in range(len(d)):
                        actual,events=ledger(d[i],phase[i,0],lead,lot,review,45)
                        np.testing.assert_array_equal(start[i]+45,actual)
                        np.testing.assert_array_equal(rec[i],events)

    def test_eoq(self):
        for d in [1,13,970,6000]:
            for c in [1,43,750,25000]:
                q=m.integer_eoq(d,c)
                cost=lambda n:50*d/n+.1*c*n
                self.assertLessEqual(cost(q),cost(q+1))
                if q>1:
                    self.assertLessEqual(cost(q),cost(q-1))

    def test_cycle_boundary(self):
        after=np.array([[-1,3,2,1,-1,1,1],[-1,-1,2,1,5,1,2]])
        events=np.array([[0,1,0,1,0,1,0],[1,0,0,1,0,0,0]],bool)
        total,good=m.cycle_counts(after,events)
        np.testing.assert_array_equal(total,[2,1])
        np.testing.assert_array_equal(good,[1,0])
        self.assertEqual(m.cycle_counts(after,events&False)[0].sum(),0)

    def test_constant_demand(self):
        d=np.full((2,m.HISTORY+m.DAYS),2,dtype=np.int32)
        plans=pd.DataFrame([[0,7,42],[0,7,40],[0,7,0]],columns=['lot','review_days','level'])
        a=m.evaluate(d,np.zeros((2,1)),14,plans,10)
        self.assertEqual(a[0]['unfilled'].sum(),0)
        self.assertEqual(a[0]['clean'].sum(),a[0]['cycles'].sum())
        self.assertIn(a[1]['unfilled'][0],[104,106])
        self.assertEqual(a[1]['clean'].sum(),0)
        self.assertTrue((a[2]['unfilled']==a[2]['demand']).all())

    def test_choice(self):
        df=pd.DataFrame(dict(policy=['Q','Q','Periodic'],fill_pct=[89.,96.,97.],
                             holding_cost=[1.,10.,20.],orders=[0,1,1]))
        self.assertEqual(m.pick(df),1)
        self.assertEqual(m.pick(df,.99),2)
        self.assertEqual(m.pick(df,.95,'Periodic'),2)

    def test_no_demand(self):
        d=np.zeros((1,m.HISTORY+m.DAYS),np.int32)
        a=m.evaluate(d,np.zeros((1,1)),14,pd.DataFrame([dict(lot=0,review_days=7,level=34)]),10)[0]
        self.assertEqual(a['orders'][0],0)
        self.assertTrue(np.isnan(m.summarize(a)['fill_pct']))
        self.assertTrue(np.isnan(m.summarize(a)['cycle_service_pct']))
        self.assertEqual(a['annual_cost'][0],68)

    def test_full_catalog(self):
        p=m.load_inputs()
        self.assertEqual(len(p),102)
        self.assertAlmostEqual(p.forecast_month1.sum(),12464,places=5)
        for row in p.itertuples():
            g=m.candidates(row)
            self.assertEqual(len(g),65)
            self.assertTrue(g[g.k>=0].groupby(['lot','review_days'])['level'].apply(lambda x:x.is_monotonic_increasing).all())
        a=m.draws(row,5,0)[0]
        np.testing.assert_array_equal(a,m.draws(row,5,0)[0])
        self.assertFalse(np.array_equal(a,m.draws(row,5,1)[0]))


    def test_integer_frontier(self):
        spec2=importlib.util.spec_from_file_location('step2',Path(m.__file__).with_name('23_refine_inventory.py'))
        ref=importlib.util.module_from_spec(spec2)
        spec2.loader.exec_module(ref)
        rng=np.random.default_rng(92)
        for t in range(10):
            start=rng.integers(-80,40,size=(10,200))
            need=rng.integers(0,20,size=start.shape)
            levels,filled,offset=ref.minimum_levels(start,need,ref.SCREENS)
            for x,g in zip(levels,ref.SCREENS):
                self.assertEqual(np.clip(start+x,0,need).sum(),filled[x-offset])
                self.assertGreaterEqual(filled[x-offset]/need.sum(),g)
                self.assertLess(np.clip(start+x-1,0,need).sum()/need.sum(),g)


if __name__=='__main__':
    unittest.main(verbosity=2)
