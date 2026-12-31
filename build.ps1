$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force build | Out-Null
$ffmpeg = python -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Copy-Item $ffmpeg build/ffmpeg.exe -Force
Copy-Item (Get-Command node.exe).Source build/node.exe -Force
python -m PyInstaller --clean --noconfirm --onefile --windowed --name YTDownloader --collect-all yt_dlp --collect-all yt_dlp_ejs --add-binary "build/ffmpeg.exe;." --add-binary "build/node.exe;." app.py
exit $LASTEXITCODE
