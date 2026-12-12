import tempfile, unittest, uuid
from pathlib import Path
from PIL import Image
from strata import exhibitions as ex, config
from strata.catalog import discover
class ExhibitionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name);self.root=self.base/'Collections';self.root.mkdir();self.photo=self.root/'one.jpg';tag=Image.Exif();tag[270]='A hearth';tag[315]='A. Curator';Image.new('RGB',(12,12)).save(self.photo,exif=tag)
    def tearDown(self):self.tmp.cleanup()
    def test_template_and_missing_fields(self):
        with Image.open(self.photo) as im:self.assertEqual(ex.template_caption(im,'{ImageDescription}\nBy: {Artist}\nDate: {DateTimeOriginal}'),'A hearth\nBy: A. Curator')
        with self.assertRaises(ValueError):ex.template_fields('{invalidtag}')
    def test_template_cache(self):
        self.assertEqual(discover(self.root,self.base/'cache',template='{Artist}')[0].caption,'A. Curator');self.assertEqual(discover(self.root,self.base/'cache',template='{ImageDescription}')[0].caption,'A hearth');self.assertEqual(discover(self.root,self.base/'cache')[0].caption,'A hearth')
    def test_portable_paths(self):
        self.assertEqual(ex.path_ref(self.base,self.photo),'Collections/one.jpg');self.assertEqual(ex.resolve_ref(self.base,'Collections/one.jpg'),self.photo.resolve())
    def test_playlist_order_duration_missing(self):
        items=[dict(kind='title',title='Site A',body='Introduction',id=uuid.uuid4().hex,seconds=12),dict(kind='photo',path='Collections/one.jpg',seconds=7),dict(kind='photo',path='missing.jpg',seconds=0),dict(kind='photo',path='Collections/one.jpg',seconds=3)]
        result,missing=ex.playlist_entries(self.base,discover(self.root),items);self.assertEqual([x.seconds for x in result],[12,7,3]);self.assertEqual(result[0].title,'Site A');self.assertEqual(missing,['missing.jpg'])
    def test_persistence_and_validation(self):
        data=ex.sanitize({'playlists':{'A':[{'kind':'title','title':'A','seconds':999}]},'favorites':['x','x']});ex.write(self.base,data);self.assertEqual(ex.read(self.base),data);self.assertEqual(data['playlists']['A'][0]['seconds'],600)
    def test_audit(self):
        (self.root/'bad.jpg').write_bytes(b'invalid');r=ex.audit(discover(self.root),verify_pixels=True);self.assertEqual(r['total'],2);self.assertEqual(r['fields']['Artist']['count'],1);self.assertEqual(len(r['unreadable']),1);self.assertEqual(len(r['missing_captions']),1)
    def test_migration(self):
        config.save(self.base,{'caption_field':'Artist'});d=config.load(self.base);self.assertEqual(d['caption_field'],'Artist');self.assertEqual(d['caption_template'],'');self.assertEqual(d['active_playlist'],'')
