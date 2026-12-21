import unittest
from app import de

class Frequency(unittest.TestCase):
    def test_merge(self):
        now=1800000000
        data={'frDay':[[now-86401,48],[now-60,49.94],[now-59,50.09]],'fr':{'v':[[now-58,49.89],[now-57,50.07],[now-56,50.11],[now-55,None],[now+1,51]]}}
        de.frequency_history(data,now,lambda q:{'data':[]})
        self.assertEqual(data['frDay'],[(now-58,49.89),(now-56,50.11)])
        self.assertEqual(data['excursions']['peak'],[now-56,50.11])
        self.assertEqual(data['excursions']['deep'],[now-58,49.89])
    def test_seed(self):
        now=1800000000
        data={}
        def day(q):
            return {'data':[{'timestamp':de.dt.datetime.fromtimestamp(now-86399,de.zone).isoformat(),'values':{'frequency':49.95}}]}
        de.frequency_history(data,now,day)
        de.frequency_history(data,now+1,lambda q:self.fail('repeated fetch'))
        self.assertEqual(data['frDay'],[(now-86399,49.95)])
        self.assertEqual(data['excursions'],{})
    def test_week(self):
        now=1800000000
        data={'frWeek':[[now-604801,46],[now-90000,50.06]],'frDay':[[now-89999,49.94],[now-89998,50.12],[now-89997,50.04],[now-89996,None]]}
        queries=[]
        def fetch(q):
            queries.append(q)
            return {'data':[]}
        de.weekly_frequency(data,now,fetch,limit=1)
        self.assertEqual(len(queries),1)
        self.assertEqual(data['frWeek'],[(now-89999,49.94),(now-89998,50.12)])
        de.weekly_frequency(data,now+1,fetch)
        self.assertEqual(len(queries),6)
        self.assertIn('start='+str(now+1-7*86400),queries[-1])
