import unittest,tempfile
from datetime import datetime
from pathlib import Path
from strata import kiosk, config
from strata.catalog import Entry
class KioskTests(unittest.TestCase):
    def test_pin(self):
        a=kiosk.hash_pin('123456');b=kiosk.hash_pin('123456');self.assertNotEqual(a,b);self.assertTrue(kiosk.valid_hash(a));self.assertTrue(kiosk.verify_pin('123456',a));self.assertFalse(kiosk.verify_pin('123457',a));self.assertFalse(kiosk.verify_pin('123456','bad'))
        for pin in ('123','123a','', '1'*13):
            with self.assertRaises(ValueError):kiosk.hash_pin(pin)
    def test_daily_boundaries(self):
        slots=kiosk.parse_schedule('* 09:00-17:00 | Site A')
        for hour,minute,active in [(8,59,False),(9,0,True),(16,59,True),(17,0,False)]:self.assertEqual(bool(kiosk.active_slot(slots,datetime(2026,12,11,hour,minute))),active)
    def test_overnight_and_weekday(self):
        slots=kiosk.parse_schedule('Fri 20:00-02:00 | Night')
        self.assertEqual(kiosk.active_slot(slots,datetime(2026,12,12,1,59)),(0,'2026-12-11','Night'));self.assertIsNone(kiosk.active_slot(slots,datetime(2026,12,12,2,0)));self.assertIsNone(kiosk.active_slot(slots,datetime(2026,12,13,1,0)))
    def test_first_match(self):
        slots=kiosk.parse_schedule('Fri 10:00-12:00 | First\n* 09:00-17:00 | Second');self.assertEqual(kiosk.active_slot(slots,datetime(2026,12,11,11,0))[2],'First');self.assertEqual(kiosk.active_slot(slots,datetime(2026,12,11,12,0))[2],'Second')
    def test_invalid_schedule(self):
        for text in ('Friday 09:00-17:00','Mon 25:00-12:00','* 09:00-09:00','* 9:00-12:00','* 12:00'):
            with self.assertRaises(ValueError):kiosk.parse_schedule(text)
    def test_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);entries=[Entry(base/'a.jpg','A',''),Entry(base/'b.jpg','A',''),Entry(base/'a.jpg','A','')];p=base/'state.json';state={'playlist':'A','index':2,'path':'a.jpg'};kiosk.save_state(p,state);self.assertEqual(kiosk.load_state(p),state);self.assertEqual(kiosk.recovery_index(entries,base,state,'A'),2);self.assertEqual(kiosk.recovery_index(entries,base,state,'B'),0);state['index']=9;state['path']='b.jpg';self.assertEqual(kiosk.recovery_index(entries,base,state,'A'),1)
    def test_migration(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);config.save(base,{'caption_field':'Artist','kiosk_mode':'Interactive','scheduled':True,'schedule':'bad'});d=config.load(base);self.assertEqual(d['kiosk_mode'],'Off');self.assertFalse(d['scheduled']);self.assertEqual(d['caption_field'],'Artist');d['kiosk_mode']='Interactive';d['kiosk_pin']=kiosk.hash_pin('1234');config.save(base,d);self.assertEqual(config.load(base)['kiosk_mode'],'Interactive')
