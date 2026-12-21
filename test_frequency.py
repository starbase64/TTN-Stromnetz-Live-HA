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
