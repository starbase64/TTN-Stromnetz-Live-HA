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

class Highlights(TestCase):
    def test_frequency(self):
        from app.de import excursions
        d={}
        excursions(d,[(12,49.94),(11,50.063),(13,49.95),(9,50.05),(14,50.0)])
        excursions(d,[(1,49.932),(2,50.11)])
        self.assertEqual(d['excursions'],{'low':[12,49.94],'high':[11,50.063],'peak':[2,50.11]})

    def test_pumped_only(self):
        from highlights import pumps
        data=dict(unit='MW',data=[dict(timestamp='2026-01-01T00:00Z',values=dict(hydro_pumped_storage=12,battery=50,hydro_pumped_storage_consumption=-40))])
        self.assertEqual(pumps(data,1767225601),[[1767225600,12]])
        self.assertEqual(pumps(data,1767325601),[])

    def test_ontario(self):
        from highlights import ontario
        units=[f'{p}-G{i}' for p in ['BRUCEA','BRUCEB','DARLINGTON','PICKERINGB'] for i in range(1,5)]
        def xml(names):
            return '<Report><Date>2026-01-01</Date>'+''.join(f'<Generator><GeneratorName>{n}</GeneratorName><FuelType>NUCLEAR</FuelType><Outputs><Output><Hour>1</Hour><EnergyMW>200</EnergyMW></Output></Outputs></Generator>' for n in names)+'</Report>'
        self.assertEqual(ontario(xml(units))[0],['Bruce',1600,1767247200])
        self.assertEqual(ontario(xml(units[:-1])),[])

class Monitor(TestCase):
    def test_partial_hour_and_duplicate(self):
        codes=[k for k,v in g.REGIONS.items() if v not in ('MIDA','CAN','MEX')][:40]
        rows=[dict(TIMESTAMP_='12/20/2025 0%d:00:00'%h,RESPONDENT_ID=k,
                   TO_RESPONDENT_ID='PJM',REPORTED_VAL=5)
              for h,n in [(5,40),(6,34)] for k in codes[:n]]
        rows.append(dict(rows[0],RESPONDENT_ID='PJM',TO_RESPONDENT_ID=codes[0],REPORTED_VAL=-5))
        rows.append(dict(rows[0],RESPONDENT_ID='ERCO',REPORTED_VAL=None,VAL=999))
        with patch.object(g,'get',return_value=json.dumps(dict(totalCount=len(rows),data=rows))):
            edges=g.monitor()[0]
        self.assertEqual(sum(abs(e[2]) for e in edges),200)
        self.assertEqual({e[3] for e in edges},{1766206800})

    def test_reject_truncated(self):
        with patch.object(g,'get',return_value='{"totalCount":1000,"data":[]}'):
            with self.assertRaises(ValueError):g.monitor()


class Policy(TestCase):
    def test_allowed(self):
        self.assertEqual(set(g.providers),{'Elia','Energinet','Volton EE','Elia Hz','SMARD','EIA-930','IESO','ONS Open Data','Energy-Charts GE'})
        from app import de,eu
        for checker in (de.open_license,eu.open_license):
            for notice in [None,'','CC BY-NC 4.0','CC BY 4.0 except redistribution']:
                self.assertFalse(checker({'license':notice}))
            self.assertTrue(checker({'license':'CC BY 4.0'}))
        with patch.object(g,'get',return_value=b'{}'):
            with self.assertRaisesRegex(ValueError,'license'):g.ge_open()

    def test_ons(self):
        csv='din_instante;id_subsistema_origem;id_subsistema_destino;val_intercambiomwmed;val_intercambioprogmwmed\n'
        for a,b in [('N','NE'),('N','SE'),('NE','SE'),('SE','S')]:
            csv+='2026-01-01 01:00:00;'+a+';'+b+';-3.5;80\n'
        csv+='2026-01-01 02:00:00;N;NE;3;99\n'
        stamp=g.ts('2026-01-01T04:00:00+00:00')
        rows=g.ons_hourly(csv.encode(),stamp+10000)[0]
        self.assertEqual(len(rows),4)
        self.assertIn(['BRN','BRNE',-3.5,stamp],rows)
        with self.assertRaises(ValueError):g.ons_hourly(csv.encode(),stamp+60)

    def test_smard_pair(self):
        def read(url,**kwargs):
            if 'index_' in url:return b'{"timestamps":[900000000]}'
            val=-15 if '/4990/' in url else 5
            return json.dumps({'series':[[999000000,val],[999900000,99999]]}).encode()
        with patch.object(g,'SMARD',{'no':(4990,4988)}),patch.object(g,'get',read),patch.object(g.time,'time',return_value=1000000):
            self.assertEqual(g.smard()[0],[['no','de',40,999000]])

    def test_503(self):
        from app import de
        from urllib.error import HTTPError
        def fail():raise HTTPError('https://example.test/secret',503,'',None,None)
        db={}
        with self.assertRaises(HTTPError):de.measured(db,'fr',fail)
        self.assertEqual(db['_probes']['fr'][0],'HTTP 503')
        self.assertNotIn('secret',str(db))

class EuropeanFallbacks(TestCase):
    @patch.object(g.time,'time',return_value=18000)
    def test_elia_completed(self,_):
        def row(t,mw):
            return dict(datetime=g.dt.datetime.fromtimestamp(t,g.UTC).isoformat(),resolutioncode='PT15M',controlarea='France',physicalflowatborder=mw)
        with patch.object(g,'get',return_value=json.dumps(dict(results=[row(18000,100),row(17100,None),row(16200,-8)]))):
            self.assertEqual(g.elia_lines()[0],[['be','fr',-8,16200]])

    @patch.object(g.time,'time',return_value=18000)
    def test_dk_same_interval(self,_):
        def r(t,k,v):
            return dict(Minutes5UTC=g.dt.datetime.fromtimestamp(t,g.UTC).isoformat()[:-6],PriceArea=k,ExchangeSweden=v,BornholmSE4=88)
        rows=[r(17700,'DK1',22),r(17400,'DK2',15),r(17400,'DK1',-20)]
        with patch.object(g,'get',return_value=json.dumps(dict(dataset='ElectricityProdex5MinRealtime',records=rows))):
            self.assertEqual(g.danish_lines()[0],[['se','dk',-5,17400]])

    @patch.object(g.time,'time',return_value=18000)
    def test_frequency(self,_):
        with patch.object(g,'get',return_value='{"meta":{}}'):
            with self.assertRaisesRegex(ValueError,'license'):g.estonian_frequency()
        self.assertEqual(g.hz_stats('ee',[(18000,49),(17700,55),(17400,None),(17100,49.97)],300)[1][0][5],[(17100,49.97)])
