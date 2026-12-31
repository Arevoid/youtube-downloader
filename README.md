# YouTube 下载助手

适用于 Windows x64。仅下载你拥有或获准下载的内容。

## 使用

从 GitHub Actions 的 **Windows EXE** 成功构建中下载 YTDownloader-Windows-x64，解压后双击 YTDownloader.exe。无需另装运行环境。单文件程序启动时会解压组件，可能稍慢。

1. 粘贴完整的 watch、youtu.be 或 Shorts 链接，每行一条。带 list 参数的视频默认只解析当前视频，取消勾选可展开整个列表。纯 playlist 链接总是展开。
2. 点击「解析链接」，等待标题、时长和可用封面出现。长列表逐项解析。修改输入后请重新解析。
3. 选择画质和目录，点击「下载列表」。指定高度是上限，缺少对应画质时选择较低画质。最高画质由 yt-dlp 选择，输出容器随源格式而定。仅音频会转为 192 kbps MP3。
4. 进度、速度和剩余时间按当前媒体流显示，切换音视频流时进度可能重新开始。FFmpeg 在本机合并或转码。结束后可直接打开目录。「取消全部」会停止当前任务并跳过剩余队列，可能留下临时文件。

默认保存到系统下载目录。上次选择保存在 %APPDATA%\YTDownloader\folder.txt。登录和字幕设置保存在同目录的 preferences.json，默认不使用登录、不下载字幕。配置只记录登录方式、所选文件路径和字幕选项，不保存 cookies 内容。

### 登录状态

遇到「Sign in to confirm you're not a bot」时，在「登录状态」中选择已登录 YouTube 的 Chrome、Edge 或 Firefox，或选择「cookies.txt 文件」并打开 Netscape 格式的 cookies.txt，然后重新解析或重试下载。设置对播放列表、单视频解析和下载都生效。Chrome 运行时 cookies 可能被占用，请完全关闭 Chrome 或改用 Edge、Firefox 或 cookies.txt。请妥善保管文件，不要分享，yt-dlp 可能更新该文件。登录后仍可能遇到验证或访问限制。

### CC 字幕

下载前勾选「同时下载 CC 字幕」，选择「中文优先」（zh-Hans、zh、zh-CN）、「英文」（en）或「全部」。程序请求人工字幕和自动字幕，匹配多个语言代码时可保存多份。FFmpeg 将字幕转为 SRT，与视频或 MP3 保存在同一目录，沿用媒体文件主名并附加语言代码，例如 `标题 [ID] - 720p.zh-Hans.srt`。没有匹配字幕时只下载媒体。

若多个公开视频都无法解析，可更新依赖并重新构建。

## Windows 本地构建

安装含 Tcl/Tk 的 Python 3.12 x64 和 Node.js 24 x64，确保 node.exe 在 PATH。在仓库根目录使用 PowerShell 执行以下命令。

    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -U -r requirements.txt
    python -m unittest -v
    .\build.ps1

产物为 dist/YTDownloader.exe。脚本从 imageio-ffmpeg 取得 FFmpeg，连同 Node.js、yt-dlp 及其 JavaScript 组件打包。源码运行请执行 python app.py，并确保 FFmpeg 在 PATH。推送、拉取请求或手动触发工作流均会构建并上传产物。

## Linux 核心测试

使用 Python 3.12 和 Node.js 24。离线测试仅依赖标准库。联网测试使用 yt-dlp 公开视频样例 BaW_jenozKc，调用与界面相同的解析函数，设置 download=False，打印标题及格式 ID、高度和扩展名。没有视频格式时测试失败。需要能访问 YouTube，网络或人机验证可能影响结果。

    python3 -m unittest -v
    python3 -m venv .venv
    .venv/bin/python -m pip install -U 'yt-dlp[default]'
    .venv/bin/python test_core.py --live
