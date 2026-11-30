"""Targeted checks for full-text coverage, validation and unconfigured services."""
import unittest, re
from fastapi.testclient import TestClient
from server import chunks, app

class CoreTests(unittest.TestCase):
    def test_long_text_is_covered_without_overlap(self):
        text=('这是一段中文测试。\n带有数字126和表情🙂。'*65)+'尾部'
        pieces=chunks(text)
        self.assertEqual(''.join(x['text'] for x in pieces),text)
        self.assertEqual(pieces[0]['start'],0)
        self.assertEqual(pieces[-1]['end'],len(text))
        for left,right in zip(pieces,pieces[1:]):self.assertEqual(left['end'],right['start'])
        self.assertLessEqual(max(len(x['text']) for x in pieces),359)
    def test_short_tail_is_retained(self):
        text='中'*281
        self.assertEqual(chunks(text),[{'start':0,'end':281,'text':text}])
    def test_reject_short_and_oversized_text(self):
        with TestClient(app) as c:
            self.assertEqual(c.post('/api/detect',json={'text':'太短'}).status_code,422)
            self.assertEqual(c.post('/api/detect',json={'text':'中'*6001}).status_code,422)
    def test_missing_key_is_explicit(self):
        from unittest.mock import patch
        with patch.dict('os.environ',{'LLM_API_KEY':''}), TestClient(app) as c:
            result=c.post('/api/rewrite',json={'text':'测试文字'*20})
            self.assertEqual(result.status_code,503)
            self.assertIn('尚未配置',result.json()['detail'])
    def test_reject_cross_site_post(self):
        with TestClient(app) as c:
            self.assertEqual(c.post('/api/rewrite',headers={'Origin':'https://unrelated.example'},json={'text':'文本'}).status_code,403)
    def test_web_assets_and_no_secret_exposure(self):
        with TestClient(app) as c:
            self.assertEqual(c.get('/').status_code,200)
            self.assertEqual(c.get('/favicon.svg').status_code,200)
            self.assertEqual(c.get('/.env').status_code,404)
            self.assertNotIn('LLM_API_KEY',c.get('/api/health').json())

if __name__=='__main__':unittest.main()
