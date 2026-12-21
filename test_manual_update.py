import unittest
from enable_update import insert, path_unit, COMMAND

class ManualUpdate(unittest.TestCase):
    def test_setup(self):
        for config in ('default_config:\n','shell_command:\n    existing: echo ok\nother:\n'):
            result=insert(config)
            self.assertEqual(insert(result),result)
            self.assertEqual(result.count(COMMAND),1)
            for line in config.splitlines():self.assertIn(line,result)
        with self.assertRaises(ValueError):insert('shell_command: !include commands.yaml\n')
        with self.assertRaises(ValueError):insert('shell_command:\n  ttn_stromnetz_update: another_command\n')
        self.assertIn('Unit=ttn-stromnetz-update.service',path_unit('/config'))

if __name__=='__main__':unittest.main()
