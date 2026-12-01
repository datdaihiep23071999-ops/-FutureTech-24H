import unittest, datetime as dt, copy
from validate import validate
class TestEditorial(unittest.TestCase):
    def setUp(self):
        now=dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(); self.i=0
        def clip():
            self.i+=1; u=f'https://example.invalid/{self.i}'; return dict(id=str(self.i),url=u+'.mp4',source_page=u,license_url=u+'/license',credit='example',filmed_at=now,scope='context',rights_status='EDITOR_CHECKED_LICENSE',seconds=100,kind='real_video')
        stories=[]
        for i,c in enumerate(['ai']*4+['showcase']*3+['future']*3):
            stories.append(dict(category=c,event_id=f'e{i}',title=f'Headline {i}',narration='word '*100,impact='Explain the practical consequences',event_stage='research',event_at=now,published_at=now,source_urls=[f'https://example.invalid/a{i}',f'https://example.invalid/b{i}'],visuals=[clip()],showcase_type='conference'))
        self.d=dict(edition=now[:10],cutoff=now,status='EDITOR_REVIEWED_PRIVATE_RENDER',stories=stories,intro=dict(narration='test',visuals=[clip()]),outro=dict(narration='test',visuals=[clip()]),thumbnail_headlines=['A','B','C'],youtube_title='Test',youtube_description='Test')
    def test_valid(self): validate(self.d)
    def test_draft(self):
        self.d['status']='DRAFT'; self.assertRaises(ValueError,validate,self.d)
    def test_duplicate(self):
        self.d['stories'][1]['event_id']=self.d['stories'][0]['event_id']; self.assertRaises(ValueError,validate,self.d)
    def test_history(self): self.assertRaises(ValueError,validate,self.d,['e0'])
    def test_rights(self):
        self.d['stories'][0]['visuals'][0]['rights_status']='PENDING'; self.assertRaises(ValueError,validate,self.d)
    def test_categories(self):
        self.d['stories'][4]['category']='ai'; self.d['stories'][5]['category']='ai'; self.assertRaises(ValueError,validate,self.d)
    def test_reused_clip(self):
        self.d['stories'][1]['visuals']=copy.deepcopy(self.d['stories'][0]['visuals']); self.assertRaises(ValueError,validate,self.d)
if __name__=='__main__': unittest.main()
