# YouTube 下载小工具

Windows 桌面小工具，简体中文界面，简单好用，启动快。

## 功能
- 粘贴 YouTube 链接（支持 watch / youtu.be / shorts，支持播放列表可选只下当前视频）
- 解析后显示标题、时长、封面缩略图（能拿到就显示）
- 画质选择：最高画质 / 1080p / 720p / 480p / 仅音频 MP3
- 选择保存文件夹（记住上次选择），默认系统下载文件夹
- 下载进度条 + 速度 + 剩余时间，支持取消
- 下载完成提示，可一键打开文件夹
- 批量：可粘贴多个链接（每行一个），逐个下载，列表显示每个状态
- 错误提示说人话（链接无效、网络问题、需要登录等），不要只甩英文报错

## 技术
- Python + tkinter（或 customtkinter）GUI，打包成单个 Windows exe（PyInstaller --onefile --windowed）
- yt-dlp 作为库打包进 exe，用户无需安装任何东西
- 需要 ffmpeg 合并音视频：优先用 yt-dlp 的合并方案；如需 ffmpeg，在 README 说明并尽量自动处理（可尝试 imageio-ffmpeg 打包）
- GitHub Actions workflow：windows-latest 构建 exe 并上传 artifact

## 交付
- 源码 + README（中文，写清怎么用、怎么本地构建）
- .github/workflows/build.yml
- 本地（Linux）能跑通核心下载逻辑测试：用 yt-dlp 解析一个公开视频的格式列表（不实际下载大文件）
