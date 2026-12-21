from unittest import TestCase
from unittest.mock import patch
import json
import grid_reports as g

class Exchanges(TestCase):
    def test_ieso_actuals_only(self):
        zones=''.join('<IntertieZone><IntertieZoneName>PQ.'+name+'</IntertieZoneName><Schedules/><Actuals><Actual><Hour>1</Hour><Interval>1</Interval><Flow>'+flow+'</Flow></Actual></Actuals></IntertieZone>' for name,flow in [('A','128'),('B','-9')])
        with patch.object(g,'get',return_value='<r><Date>2026-01-01</Date>'+zones+'</r>'):
            self.assertEqual(g.ontario()[0],[['ON','QC',119,g.ts('2026-01-01T05:05Z')]])

    def test_cammesa_azimuth(self):
        rows=[{'properties':dict(nombre='COM-PAT',fecha='2025-01-01T00:00-03:00',url='flecha'+str(n),text=20)} for n in (90,270,45)]
        with patch.object(g,'get',return_value=json.dumps(dict(features=rows))):
            self.assertEqual([x[2] for x in g.argentina()[0]],[-20,20])

    def test_japanese_accounting_and_end_times(self):
        day=g.dt.datetime.now(g.ZoneInfo('Asia/Tokyo'))-g.dt.timedelta(days=1)
        for ky,expected,hour in [(False,100,'00:00'),(True,-100,'00:30')]:
            data='MW\nDATE,TIME,Load,Gen,連系線,合計\n'+day.strftime('%Y%m%d')+','+hour+',400,'+str(400-expected)+',100,400'
            with patch.object(g,'get',return_value=data.encode('cp932')):
                row=g.japan(ky)[0][0]
                self.assertEqual(row[2],expected)
                self.assertEqual(row[3],int(day.replace(hour=0,minute=30,second=0,microsecond=0).timestamp()))

    def test_nz_direction(self):
        d={'year':2025,'month':5,'day':1,'hour':12,'minute':0}
        graph={'data':{'dcs_flow':[[d,-375]],'dcn_flow':[[d,0]]},'last_import':g.ts('2025-06-01T01:00Z')}
        with patch.object(g,'get',return_value=('"soHVDCDailyGraph":'+json.dumps(graph)).encode()):
            self.assertEqual(g.nz()[0][0],['NZS','NZN',-375,g.ts('2025-06-01T00:00Z')])

    def test_georgia(self):
        src=dict(country='ge',unit='GW',data=[dict(timestamp='2026-01-01T04:00:00+04:00',values={'russia':.067,'turkey':None,'azerbaijan':-.01})])
        with patch.object(g,'get',return_value=json.dumps(src)):
            self.assertEqual(g.caucasus()[0],[['RUW','GE',67,1767225600],['AZ','GE',-10,1767225600]])

    def test_eia_interchange(self):
        codes=[k for k,v in g.REGIONS.items() if v not in ('MIDA','CAN','MEX')][:31]
        data=[dict(period='2026-01-01T00',fromba=k,toba='PJM',value='5') for k in codes]
        data.append(dict(period='2026-01-01T00',fromba='PJM',toba=codes[0],value='-5'))
        with patch.object(g,'get',return_value=json.dumps(dict(response=dict(total=len(data),data=data)))):
            edges=g.eia_api('test')[0]
            self.assertEqual(sum(abs(e[2]) for e in edges),155)
            self.assertTrue(all(e[3]==1767225600 for e in edges))

    def test_eastern_missing(self):
        with patch.object(g,'get',return_value='{"Flows":[{"Id":764,"NumValue":null}]}'):
            self.assertEqual(g.eastern()[0],[])

    def test_morocco(self):
        src=[dict(ts="2026-12-21 16:40",expMar=-91,impMar=0),dict(ts="2026-12-21 16:45",expMar=0,impMar=7)]
        with patch.object(g,'get',return_value=('null('+json.dumps(dict(valoresHorariosGeneracion=src))+');').encode()),patch.object(g.time,'time',return_value=g.ts('2026-12-21T15:46Z')):
            self.assertEqual(g.ree()[0],[['es','ma',-7,g.ts('2026-12-21T15:45Z')]])
