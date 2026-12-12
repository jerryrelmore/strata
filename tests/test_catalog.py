import unittest, tempfile, json
from pathlib import Path
from PIL import Image, PngImagePlugin, TiffImagePlugin
from strata.catalog import discover, discover_roots, render_image, natural_key, description, exif_text
from strata import config

class CatalogTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.base=Path(self.tmp.name); self.root=self.base/'Collections'; self.site=self.root/'Site A'; self.site.mkdir(parents=True); self.cache=self.base/'cache'; im=Image.new('RGB',(100,50),'red')
        ex=Image.Exif(); ex[270]='JPEG caption'; im.save(self.site/'image2.jpg',exif=ex)
        tags=TiffImagePlugin.ImageFileDirectory_v2(); tags[270]='TIFF caption'; im.save(self.site/'image10.tif',tiffinfo=tags)
        p=PngImagePlugin.PngInfo();p.add_itxt('Description','PNG caption – café');im.save(self.site/'image20.png',pnginfo=p)
    def tearDown(self):self.tmp.cleanup()
    def test_metadata_and_natural_sort(self):
        a=discover(self.root,self.cache); self.assertEqual([e.caption for e in a],['JPEG caption','TIFF caption','PNG caption – café']); self.assertEqual(a,discover(self.root,self.cache)); self.assertTrue(all(e.collection=='Site A' for e in a))
    def test_multiple_roots_and_overlap(self):
        other=self.base/'external';other.mkdir();Image.new('RGB',(3,3)).save(other/'photo.png'); entries=discover_roots([self.root,self.site,other],self.cache); self.assertEqual(len(entries),4); self.assertEqual(len({e.path for e in entries}),4)
    def test_config_relative_absolute(self):
        d=config.DEFAULTS.copy();d['image_dirs']=['Collections',str(self.site),'Collections'];config.save(self.base,d);self.assertEqual(config.roots(self.base,config.load(self.base)),[self.root.resolve(),self.site.resolve()])
    def test_bad_and_missing_images(self):
        (self.site/'broken.jpg').write_bytes(b'invalid'); a=discover(self.root);self.assertEqual(sum(bool(e.error) for e in a),1);self.assertEqual(discover(self.base/'missing'),[])
    def test_render(self):
        for e in discover(self.root):
            im=render_image(e.path,40); self.assertEqual(im.size,(40,20));self.assertEqual(im.mode,'RGB')
    def test_exif_orientation(self):
        ex=Image.Exif();ex[274]=6;Image.new('RGB',(100,50)).save(self.site/'rotated.jpg',exif=ex);self.assertEqual(render_image(self.site/'rotated.jpg').size,(50,100))
    def test_png_exif_priority(self):
        ex=Image.Exif();ex[270]='EXIF wins'; p=PngImagePlugin.PngInfo();p.add_text('Description','Fallback');Image.new('RGB',(5,5)).save(self.site/'priority.png',exif=ex,pnginfo=p); self.assertEqual(next(e.caption for e in discover(self.root) if e.path.name=='priority.png'),'EXIF wins')
    def test_no_mutation(self):
        files={p:p.read_bytes() for p in self.site.iterdir()};discover(self.root,self.cache);[render_image(p) for p in files]; self.assertTrue(all(p.read_bytes()==b for p,b in files.items()))
    def test_caption_sources_and_cache_switch(self):
        ex=Image.Exif(); ex[270]='Original caption'; ex[315]='Photographer'; ex[40092]='Windows comment – café\0'.encode('utf-16-le')
        Image.new('RGB',(10,10)).save(self.site/'multi.jpg',exif=ex)
        def get(field):
            return next(e for e in discover(self.root,self.cache,caption_field=field) if e.path.name=='multi.jpg')
        self.assertEqual(get('Auto').caption,'Original caption')
        self.assertEqual(get('Artist').caption,'Photographer')
        self.assertEqual(get('XPComment').caption,'Windows comment – café')
        self.assertEqual(get('0x013B').caption,'Photographer')
        self.assertEqual(get('315').source,'EXIF Artist')
        self.assertEqual(get('ImageDescription').caption,'Original caption')
        self.assertEqual(get('Copyright').caption,'')
        self.assertEqual(get('Auto').caption,'Original caption')
    def test_nested_user_comment(self):
        for i,payload in enumerate([b'ASCII\0\0\0Nested caption', b'UNICODE\0'+('Unicode – café').encode('utf-16-be')]):
            ex=Image.Exif(); ex[34665]={37510:payload}; Image.new('RGB',(10,10)).save(self.site/f'comment{i}.jpg',exif=ex)
        entries=discover(self.root,caption_field='UserComment')
        self.assertEqual([e.caption for e in entries if e.path.name.startswith('comment')],['Nested caption','Unicode – café'])
    def test_windows_utf16_and_user_comment_encodings(self):
        self.assertEqual(exif_text(tuple('Café\0'.encode('utf-16-le')),40092),'Café')
        self.assertEqual(exif_text(b'UNICODE\0'+'Café'.encode('utf-16-le'),37510,'<'),'Café')
        self.assertEqual(exif_text(b'UNICODE\0'+'Café'.encode('utf-16'),37510),'Café')
        self.assertEqual(exif_text(b'JIS\0\0\0\0\0'+'日本'.encode('shift_jis'),37510),'日本')
    def test_png_explicit_selection(self):
        a=discover(self.root,caption_field='PNG Description'); self.assertEqual([e.caption for e in a],['','','PNG caption – café'])
        a=discover(self.root,caption_field='ImageDescription'); self.assertEqual([e.caption for e in a],['JPEG caption','TIFF caption',''])
    def test_tiff_alternative_tag(self):
        tags=TiffImagePlugin.ImageFileDirectory_v2();tags[270]='Original';tags[315]='TIFF artist';Image.new('RGB',(10,10)).save(self.site/'artist.tif',tiffinfo=tags)
        self.assertEqual(next(e.caption for e in discover(self.root,caption_field='Artist') if e.path.name=='artist.tif'),'TIFF artist')
    def test_custom_numeric_tag_and_config_migration(self):
        from strata.metadata import normalize_field
        ex=Image.Exif();ex[65000]='Private caption';Image.new('RGB',(10,10)).save(self.site/'private.jpg',exif=ex)
        self.assertEqual(next(e.caption for e in discover(self.root,caption_field='0xFDE8') if e.path.name=='private.jpg'),'Private caption')
        config.save(self.base,{'image_dirs':['Collections'],'seconds':19});self.assertEqual(config.load(self.base)['caption_field'],'Auto');self.assertEqual(config.load(self.base)['seconds'],19)
        d=config.load(self.base);d['caption_field']='0x9286';config.save(self.base,d);self.assertEqual(config.load(self.base)['caption_field'],'UserComment')
        d['caption_field']='invalid tag';config.save(self.base,d);self.assertEqual(config.load(self.base)['caption_field'],'Auto')
        for value in ('invalid', '-1', '65536',''):
            with self.assertRaises(ValueError):normalize_field(value)
    def test_xmp_description_and_multiple_roots(self):
        p=PngImagePlugin.PngInfo();p.add_itxt('XML:com.adobe.xmp','<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns:dc="http://purl.org/dc/elements/1.1/"><rdf:Description><dc:description><rdf:Alt><rdf:li xml:lang="x-default">XMP caption</rdf:li></rdf:Alt></dc:description></rdf:Description></rdf:RDF>');Image.new('RGB',(10,10)).save(self.site/'xmp.png',pnginfo=p)
        self.assertEqual(next(e.caption for e in discover_roots([self.root,self.site],self.cache,caption_field='XMP Description') if e.path.name=='xmp.png'),'XMP caption')
if __name__=='__main__':unittest.main()
