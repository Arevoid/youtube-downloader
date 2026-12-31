import sys
import unittest
import core
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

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

    def test_cookie_settings(self):
        self.assertNotIn('cookiesfrombrowser', core.settings())
        self.assertNotIn('cookiefile', core.settings())
        for browser in ('Chrome', 'Edge', 'Firefox'):
            self.assertEqual(core.settings(browser)['cookiesfrombrowser'], (browser.lower(),))
        with self.assertRaises(ValueError):
            core.settings('cookies.txt 文件', '')

    def test_worker(self):
        module = MagicMock()
        ydl = module.YoutubeDL.return_value.__enter__.return_value
        ydl.extract_info.return_value = dict(entries=[], title='sample')
        ydl.download.return_value = 0
        with patch.dict(sys.modules, yt_dlp=module), TemporaryDirectory() as folder:
            for url, dest in [(URL, None), ('https://www.youtube.com/playlist?list=x', None),
                              (URL, folder)]:
                events = []
                core.worker(url, dest, '仅音频 MP3', events.append, 'cookies.txt 文件', __file__, '英文')
                self.assertEqual(events[-1], ('done',))
                opts = module.YoutubeDL.call_args.args[0]
                self.assertEqual(opts['cookiefile'], __file__)
                self.assertNotIn('cookiesfrombrowser', opts)
                self.assertEqual('writesubtitles' in opts, bool(dest))
            self.assertEqual(opts['subtitleslangs'], ['en'])
            self.assertEqual(opts['postprocessors'][-1]['preferredcodec'], 'mp3')

    def test_cc(self):
        self.assertNotIn('writesubtitles', core.options('720p'))
        for lang, codes in [('中文优先', ['zh-Hans', 'zh', 'zh-CN']), ('英文', ['en']), ('全部', ['all'])]:
            opts = core.options('720p', lang)
            self.assertTrue(opts['writesubtitles'] and opts['writeautomaticsub'])
            self.assertEqual(opts['subtitleslangs'], codes)
            self.assertEqual(opts['subtitlesformat'], 'srt/best')
            pp = opts['postprocessors'][0]
            self.assertEqual((pp['key'], pp['format']), ('FFmpegSubtitlesConvertor', 'srt'))
        self.assertIn('关闭 Chrome', core.friendly('Could not copy Chrome cookie database'))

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
