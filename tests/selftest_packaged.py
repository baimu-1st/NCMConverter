# 打包环境自测入口：在 _MEIPASS 环境下跑完整的 解密 -> FLAC->MP3 -> 标签写入 链路
# 用法（仅供构建验证，不随正式 exe 分发）：
#   python selftest_packaged.py <test.ncm> <test.flac>
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ncm_converter import NCMConverter


def main():
    ncm_path = os.path.abspath(sys.argv[1])
    flac_path = os.path.abspath(sys.argv[2])

    print("[env] frozen =", hasattr(sys, "_MEIPASS"))
    if hasattr(sys, "_MEIPASS"):
        bundled = os.path.join(sys._MEIPASS, "ffmpeg", "bin")
        print("[env] _MEIPASS =", sys._MEIPASS)
        print("[env] bundled ffmpeg dir =", bundled)
        for exe in ("ffmpeg.exe", "ffprobe.exe"):
            p = os.path.join(bundled, exe)
            print("[env]   %s -> %s (%s bytes)" % (
                exe, os.path.exists(p), os.path.getsize(p) if os.path.exists(p) else "N/A"))

    import audioop
    print("[env] audioop module =", audioop.__file__)

    app = object.__new__(NCMConverter)
    app.setup_ffmpeg_path()
    print("[env] PATH head =", os.environ["PATH"].split(os.pathsep)[0])

    with open(flac_path, "rb") as f:
        original = f.read()

    audio, meta, cover, declared = app.decrypt_ncm(ncm_path)
    assert audio is not None, "解密失败"
    assert audio == original, "解密结果不一致"
    print("[OK] 打包环境下解密字节一致")

    detected = app.detect_audio_format(audio)
    assert detected == "flac"
    print("[OK] 格式探测 = flac")

    work = tempfile.mkdtemp(prefix="ncm_pkg_")
    src = os.path.join(work, "in.flac")
    dst = os.path.join(work, "out.mp3")
    with open(src, "wb") as f:
        f.write(audio)

    ok = app.flac_to_mp3(src, dst)
    assert ok and os.path.exists(dst), "FLAC->MP3 失败"
    print("[OK] FLAC->MP3 成功, %d bytes" % os.path.getsize(dst))

    ffprobe = os.path.join(sys._MEIPASS, "ffmpeg", "bin", "ffprobe.exe") \
        if hasattr(sys, "_MEIPASS") else "ffprobe"
    r = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration,bit_rate",
                        "-of", "default=nw=1", dst], capture_output=True, text=True)
    assert "duration" in r.stdout, "ffprobe 输出异常: %r %r" % (r.stdout, r.stderr)
    print("[OK] 内嵌 ffprobe 校验:\n" + r.stdout.strip())

    from mutagen.id3 import ID3, TIT2, TPE1, TALB, APIC
    t = ID3()
    t.add(TIT2(encoding=3, text=meta["musicName"]))
    t.add(TPE1(encoding=3, text=meta["artist"][0][1]))
    t.add(TALB(encoding=3, text=meta["album"]))
    t.add(APIC(encoding=3, mime="image/png", type=3, desc="Cover", data=cover))
    t.save(dst, v2_version=3)
    r2 = ID3(dst)
    assert r2["TIT2"].text == [meta["musicName"]]
    assert any(k.startswith("APIC") for k in r2.keys())
    print("[OK] 打包环境下 ID3 标签写入成功")
    print("\nPACKAGED_SELFTEST_PASS")


if __name__ == "__main__":
    main()
