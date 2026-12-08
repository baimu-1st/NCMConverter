"""获取内嵌用 FFmpeg / FFprobe 可执行文件。

优先使用系统已安装的 ffmpeg（体积最小），否则从 npm 镜像下载静态构建。
产物统一放到 <项目根>/ffmpeg/bin/{ffmpeg.exe,ffprobe.exe}。
"""
import os
import shutil
import sys
import tarfile
import tempfile
import urllib.request

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
FFMPEG_DIR = os.path.join(PROJECT_ROOT, "ffmpeg", "bin")

# npm 镜像上的静态构建包（win32-x64）
NPM_SOURCES = [
    {
        "name": "ffmpeg",
        "url": "https://registry.npmmirror.com/@ffmpeg-installer/win32-x64/-/win32-x64-4.1.0.tgz",
        "member": "package/ffmpeg.exe",
        "target": "ffmpeg.exe",
    },
    {
        "name": "ffprobe",
        "url": "https://registry.npmmirror.com/@ffprobe-installer/win32-x64/-/win32-x64-4.1.0.tgz",
        "member": "package/ffprobe.exe",
        "target": "ffprobe.exe",
    },
]


def system_ffmpeg():
    """探测系统 PATH 中的 ffmpeg / ffprobe（WinGet / scoop / choco 安装）。"""
    found = {}
    for tool in ("ffmpeg", "ffprobe"):
        exe = shutil.which(tool + ".exe") or shutil.which(tool)
        found[tool] = exe
    return found


def download_and_extract(spec):
    with tempfile.TemporaryDirectory(prefix="ncm_ff_") as tmp:
        tgz = os.path.join(tmp, "pkg.tgz")
        print("  下载 %s ..." % spec["name"])
        urllib.request.urlretrieve(spec["url"], tgz)
        with tarfile.open(tgz, "r:gz") as tf:
            member = tf.getmember(spec["member"])
            src = tf.extractfile(member)
            dst = os.path.join(FFMPEG_DIR, spec["target"])
            with open(dst, "wb") as f:
                shutil.copyfileobj(src, f)
    return os.path.join(FFMPEG_DIR, spec["target"])


def ensure_ffmpeg(force=False):
    os.makedirs(FFMPEG_DIR, exist_ok=True)

    targets = {s["target"]: s for s in NPM_SOURCES}
    missing = [t for t in targets if force or not os.path.exists(os.path.join(FFMPEG_DIR, t))]

    if missing:
        for spec in NPM_SOURCES:
            if spec["target"] in missing:
                path = download_and_extract(spec)
                print("  ✅ %s -> %s (%.1f MB)" % (
                    spec["name"], path, os.path.getsize(path) / 1048576))
    else:
        print("  ✅ ffmpeg/bin 已就绪")

    # 系统若已有更新版本，提示但不强制替换（体积差异巨大）
    sys_ff = system_ffmpeg()
    if sys_ff.get("ffmpeg"):
        print("  ℹ️  系统另有 ffmpeg: %s" % sys_ff["ffmpeg"])

    for tool, target in (("ffmpeg", "ffmpeg.exe"), ("ffprobe", "ffprobe.exe")):
        path = os.path.join(FFMPEG_DIR, target)
        if not os.path.exists(path):
            print("  ❌ 缺少 %s" % path)
            return False
    return True


if __name__ == "__main__":
    force = "--force" in sys.argv
    ok = ensure_ffmpeg(force=force)
    sys.exit(0 if ok else 1)
