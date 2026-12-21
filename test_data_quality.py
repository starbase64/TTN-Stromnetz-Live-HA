import datetime as dt, json, unittest, tempfile
from pathlib import Path
from unittest.mock import patch
from app import eu
import grid_reports as grid
import integrate

class Quality(unittest.TestCase):
    def test_partial(self):
        now=1800000000
        rows=[dict(timestamp=dt.datetime.fromtimestamp(now-900*i,dt.timezone.utc).isoformat(),values=dict(load=39000,fossil_gas=21000,nuclear=4000,wind_onshore=378,renewable_share_of_generation=30)) for i in range(10)]
        rows[0]['values'].update(load=9844,nuclear=None,fossil_gas=238)
        a=dict(data=rows)
        for k in ('g','l'):self.assertEqual(eu.parse(k,a,now)[0],now-900)
        self.assertIsNone(eu.parse('g',dict(country='uk',data=rows[:1]),now))
    def test_elexon(self):
        row={'startTime':'2026-01-01T00:00Z','data':[dict(fuelType=k,generation=10) for k in ('WIND','CCGT','BIOMASS','NUCLEAR','INTFR')]}
        self.assertEqual(grid.gb_generation([row],1800000000)[2],40)
    def test_latest_common_hour(self):
        samples={hour:{i:('A','B',1) for i in range(n)} for hour,n in [(1,70),(2,70),(3,31)]}
        self.assertEqual(grid.aggregate(samples)[0],[['A','B',70,2]])
    def test_version(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'nachrichten.html'
            p.write_text(Path('app/nachrichten.html').read_text())
            integrate.embed(p,'v4.222.3')
            self.assertIn('>4.222.3</small>',p.read_text())
            p.write_text('broken')
            with self.assertRaises(ValueError):integrate.embed(p,'v4.222.3')
