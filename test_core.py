import sys
import unittest
import core

ID = 'BaW_jenozKc'
URL = 'https://www.youtube.com/watch?v=' + ID


class Tests(unittest.TestCase):
    def test_links(self):
        for link in [URL, 'https://youtu.be/'+ID, 'https://m.youtube.com/shorts/'+ID]:
            self.assertEqual(core.normalize(link+'?t=2' if '?' not in link else link), URL)
            sep = '&' if '?' in link else '?'
            self.assertEqual(core.normalize(link+sep+'list=PL123'), URL)
            self.assertEqual(core.normalize(link+sep+'list=PL123', False),
                             'https://www.youtube.com/playlist?list=PL123')

    def test_invalid(self):
        for link in ['bad', URL.replace('.com', '.com.fake'), 'https://[', URL[:-1]]:
            self.assertIsNone(core.normalize(link))

    def test_quality(self):
        for p in (480, 720, 1080):
            self.assertEqual(core.options(str(p)+'p')['format'].count(f'[height<={p}]'), 2)
        self.assertNotIn('height', core.options('最高画质')['format'])
        self.assertEqual(core.options('仅音频 MP3')['postprocessors'][0]['preferredcodec'], 'mp3')

    def test_errors(self):
        self.assertIn('登录', core.friendly('Sign in'))
        self.assertIn('网络', core.friendly('Connection timed out'))


if __name__ == '__main__':
    if '--live' in sys.argv:
        info = core.inspect_video(URL)
        formats = [f for f in info['formats'] if f.get('vcodec') not in (None, 'none')]
        if not formats:
            raise ValueError('未解析到视频格式')
        print(info['title'], [(f['format_id'], f.get('height'), f['ext']) for f in formats])
    else:
        unittest.main()
