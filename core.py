import os
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

QUALITIES = ('最高画质', '1080p', '720p', '480p', '仅音频 MP3')


def normalize(link, current=True):
    try:
        u = urlsplit(link.strip())
        host = u.hostname
        q = parse_qs(u.query)
        parts = u.path.strip('/').split('/')
        video = None
        if u.scheme not in ('http', 'https'):
            return None
        if host == 'youtu.be':
            video = parts[0]
        elif host in ('www.youtube.com', 'youtube.com', 'm.youtube.com', 'music.youtube.com'):
            if parts == ['watch']:
                video = q.get('v', [''])[0]
            elif parts[0] == 'shorts' and len(parts) == 2:
                video = parts[1]
            elif parts != ['playlist']:
                return None
        else:
            return None
        playlist = q.get('list', [''])[0]
        base = 'https://www.youtube.com/'
        if (not current or parts == ['playlist']) and re.fullmatch(r'[\w-]+', playlist, re.ASCII):
            return base + 'playlist?list=' + playlist
        if video and re.fullmatch(r'[\w-]{11}', video, re.ASCII):
            return base + 'watch?v=' + video
    except ValueError:
        pass
    return None


LOGINS = ('不使用登录', 'Chrome', 'Edge', 'Firefox', 'cookies.txt 文件')
LANGS = {'中文优先': ['zh-Hans', 'zh', 'zh-CN'], '英文': ['en'], '全部': ['all']}
LOGIN_TIP = ('请选择已登录 YouTube 的浏览器或导入 cookies.txt。'
             'Chrome 运行时 cookies 可能被占用，请关闭 Chrome 或改用 Edge、Firefox 或 cookies.txt。')


def options(quality, language=None):
    opts = media_options(quality)
    if language:
        opts.update(writesubtitles=True, writeautomaticsub=True,
                    subtitleslangs=LANGS[language], subtitlesformat='srt/best')
        opts.setdefault('postprocessors', []).insert(0, dict(
            key='FFmpegSubtitlesConvertor', format='srt', when='before_dl'))
    return opts


def media_options(quality):
    if quality == QUALITIES[-1]:
        return dict(format='bestaudio/best', postprocessors=[
            dict(key='FFmpegExtractAudio', preferredcodec='mp3', preferredquality='192')])
    limit = '' if quality == QUALITIES[0] else f'[height<={int(quality[:-1])}]'
    return dict(format=f'bestvideo{limit}+bestaudio/best{limit}')


def friendly(error):
    msg = str(error).lower()
    for words, tip in [
        (('sign in', 'login', 'private', 'age-restricted', 'members', 'bot', 'cookie'), LOGIN_TIP),
        (('ffmpeg', 'ffprobe'), '音视频处理失败，请检查 FFmpeg 和磁盘空间。'),
        (('permission', 'space left', 'access is denied'), '请检查保存目录的写入权限和剩余空间。'),
        (('format', 'javascript'), '没有匹配的格式，请尝试最高画质或更新程序。'),
        (('network', 'timeout', 'timed out', 'http', 'connect', 'resolve', 'unable to download'), '网络连接失败或访问受限，请检查网络后重试。'),
        (('unavailable', 'removed', 'invalid'), '链接无效或视频不可用。')]:
        if any(w in msg for w in words):
            return tip
    return '处理失败，请检查链接、网络和保存目录，或更新程序。'


def settings(login=LOGINS[0], cookiefile=None):
    opts = dict(quiet=True, no_warnings=True, socket_timeout=15, retries=2,
                js_runtimes={'node': {}})
    if login == LOGINS[-1]:
        if not cookiefile or not Path(cookiefile).is_file():
            raise ValueError('Missing cookies.txt')
        opts['cookiefile'] = cookiefile
    elif login in LOGINS[1:-1]:
        opts['cookiesfrombrowser'] = (login.lower(),)
    if getattr(sys, 'frozen', False):
        opts.update(ffmpeg_location=sys._MEIPASS,
                    js_runtimes={'node': {'path': str(Path(sys._MEIPASS) / 'node.exe')}})
    return opts


def inspect_video(url, login=LOGINS[0], cookiefile=None):
    from yt_dlp import YoutubeDL
    with YoutubeDL(settings(login, cookiefile)) as ydl:
        return ydl.extract_info(url, download=False)


def worker(url, folder, quality, send, login=LOGINS[0], cookiefile=None, language=None):
    import time
    from yt_dlp import YoutubeDL
    last = 0

    def progress(d):
        nonlocal last
        now = time.monotonic()
        if d['status'] == 'downloading' and now - last >= .25:
            last = now
            total = d.get('total_bytes') or d.get('total_bytes_estimate')
            pct = min(100, 100 * d['downloaded_bytes'] / total) if total else 0
            speed = (d.get('speed') or 0) / 1048576
            eta = d.get('eta')
            remain = f'{eta} 秒' if eta is not None else '计算中'
            send(('下载中', pct, f'{speed:.2f} MB/s   剩余 {remain}'))
        elif d['status'] == 'finished':
            send(('处理中', 100, '正在处理文件'))

    try:
        if folder is None:
            if '/playlist?' in url:
                with YoutubeDL(dict(settings(login, cookiefile), extract_flat=True, lazy_playlist=True)) as ydl:
                    for entry in ydl.extract_info(url, download=False)['entries']:
                        if entry:
                            send(('entry', entry['id'], entry.get('title')))
            else:
                info = inspect_video(url, login, cookiefile)
                send(('meta', info['title'], info.get('duration_string'), info.get('thumbnail')))
        else:
            os.makedirs(folder, exist_ok=True)
            with YoutubeDL(dict(settings(login, cookiefile), **options(quality, language), windowsfilenames=True,
                                paths={'home': folder}, progress_hooks=[progress],
                                outtmpl='%(title).120s [%(id)s] - ' + quality + '.%(ext)s')) as ydl:
                if ydl.download([url]):
                    raise RuntimeError()
        send(('done',))
    except Exception as exc:
        send(('error', friendly(exc)))
