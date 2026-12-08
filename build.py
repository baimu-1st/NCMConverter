"""NCM 转换器打包脚本（PyInstaller onefile）。

用法：
    python build.py            # 正常打包
    python build.py --force    # 强制重新下载 ffmpeg 后再打包

产物：dist/NCMConverter.exe（含内嵌 ffmpeg/ffprobe，目标机无需 Python 环境）
"""
import os
import subprocess
import sys

from fetch_ffmpeg import ensure_ffmpeg

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# Python 3.13+ 移除了标准库 audioop，pydub 依赖它，需用 audioop-lts 兼容层
# (发行名, 实际导入模块名)
REQUIREMENTS = [
    ("pycryptodome", "Crypto"),
    ("mutagen", "mutagen"),
    ("pydub", "pydub"),
    ("pyinstaller", "PyInstaller"),
    ("audioop-lts", "audioop"),
]

HIDDEN_IMPORTS = [
    "pydub",
    "pydub.audio_segment",
    "pydub.utils",
    "mutagen",
    "mutagen.id3",
    "audioop",
    "Crypto",
    "Crypto.Cipher",
    "Crypto.Cipher.AES",
    "Crypto.Util.Padding",
    "Crypto.Random",
]


def ensure_requirements():
    print("[1/3] 检查依赖...")
    import importlib.util

    missing = []
    for pkg, mod in REQUIREMENTS:
        if importlib.util.find_spec(mod) is None:
            missing.append(pkg)
    if missing:
        print("  安装缺失依赖: %s" % ", ".join(missing))
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q"] + missing)
    print("  ✅ 依赖齐备")


def build_exe():
    print("\n[3/3] PyInstaller 打包...")
    ffmpeg_exe = os.path.join(PROJECT_ROOT, "ffmpeg", "bin", "ffmpeg.exe")
    ffprobe_exe = os.path.join(PROJECT_ROOT, "ffmpeg", "bin", "ffprobe.exe")

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name", "NCMConverter",
        "--add-data", "%s;ffmpeg/bin" % ffmpeg_exe,
        "--add-data", "%s;ffmpeg/bin" % ffprobe_exe,
    ]
    for mod in HIDDEN_IMPORTS:
        cmd += ["--hidden-import", mod]
    cmd.append(os.path.join(PROJECT_ROOT, "ncm_converter.py"))

    subprocess.check_call(cmd, cwd=PROJECT_ROOT)

    dist_exe = os.path.join(PROJECT_ROOT, "dist", "NCMConverter.exe")
    size_mb = os.path.getsize(dist_exe) / 1048576
    print("\n✅ 打包完成: %s (%.1f MB)" % (dist_exe, size_mb))
    print("   双击即可运行，无需安装 Python / ffmpeg")


def main():
    os.chdir(PROJECT_ROOT)
    print("=" * 52)
    print("    NCM Converter 打包工具")
    print("=" * 52)

    print("\n[1/3] 检查并获取 FFmpeg...")
    if not ensure_ffmpeg(force="--force" in sys.argv):
        print("❌ FFmpeg 准备失败")
        return 1

    ensure_requirements()
    build_exe()
    return 0


if __name__ == "__main__":
    sys.exit(main())
