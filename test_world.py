import gzip, json, unittest
import numpy as np
from ocean import pack
from world_grid import australian


class World(unittest.TestCase):
    def test_mask_and_longitude(self):
        x,y=np.arange(360),np.arange(90,-91,-1)
        fields=np.ones((3,181,360))
        fields[0,90,180]=np.nan
        fields[1,90,0]=-.23
        header,raw=gzip.decompress(pack(x,y,fields,1)).split(b'\n',1)
        stamp,xs,ys=json.loads(header)
        self.assertEqual((stamp,xs[0],ys[0]),(1,-180,-90))
        values=np.frombuffer(raw,'<i2').reshape(181,360,3)
        self.assertEqual(values[90,0,0],-32768)
        self.assertEqual(values[90,180,1],-23)

    def test_nem_net(self):
        lines=['I,DISPATCH,INTERCONNECTORRES,3,SETTLEMENTDATE,INTERCONNECTORID,INTERVENTION,METEREDMWFLOW']
        prefix='D,DISPATCH,INTERCONNECTORRES,3,2026/12/21 01:00:00,'
        lines.append(prefix+'N-Q-MNSP1,0,150')
        self.assertEqual(australian(lines),{})
        lines.append(prefix+'NSW1-QLD1,0,-550')
        self.assertEqual(australian(lines)['qld']['f'][1],{'nsw':-.4})
