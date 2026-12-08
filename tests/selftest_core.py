# 无 GUI 的核心逻辑验证：解密 -> 格式探测 -> FLAC 转 MP3 -> 元数据写入
import hashlib
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ncm_converter import NCMConverter

FFMPEG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ffmpeg", "bin")
if os.path.isdir(FFMPEG_DIR):
    os.environ["PATH"] = FFMPEG_DIR + os.pathsep + os.environ["PATH"]


def main():
    ncm_path = sys.argv[1]
    flac_path = sys.argv[2]

    app = object.__new__(NCMConverter)  # 绕过 tkinter GUI 初始化

    with open(flac_path, "rb") as f:
        original = f.read()

    audio, meta, cover, declared = app.decrypt_ncm(ncm_path)
    assert audio is not None, "解密失败：返回 None"
    assert audio == original, "解密结果与原始 FLAC 不一致"
    print("[OK] 解密字节完全一致  sha256=%s" % hashlib.sha256(audio).hexdigest()[:16])

    detected = app.detect_audio_format(audio)
    assert detected == "flac", "格式探测错误: %r" % detected
    print("[OK] 格式探测 = flac（声明格式 %r）" % declared)

    assert meta and meta.get("musicName"), "元数据缺失"
    assert cover, "封面数据缺失"
    print("[OK] 元数据 musicName=%r artist=%r album=%r" % (
        meta.get("musicName"), meta.get("artist"), meta.get("album")))

    work = tempfile.mkdtemp(prefix="ncm_selftest_")
    try:
        src = os.path.join(work, "in.flac")
        dst = os.path.join(work, "out.mp3")
        with open(src, "wb") as f:
            f.write(audio)

        ok = app.flac_to_mp3(src, dst)
        assert ok and os.path.exists(dst), "FLAC->MP3 转换失败"
        size = os.path.getsize(dst)
        assert size > 1000, "MP3 体积异常: %d" % size
        with open(dst, "rb") as f:
            head = f.read(3)
        assert head == b"ID3", "MP3 文件头异常: %r" % head
        print("[OK] FLAC->MP3 成功  大小=%d 字节  头=%r" % (size, head))

        # 验证 ffmpeg 真实解码（确认不是空壳文件）
        import subprocess
        r = subprocess.run(
            [os.path.join(FFMPEG_DIR, "ffprobe.exe"), "-v", "error", "-show_entries",
             "format=duration,bit_rate", "-of", "default=nw=1", dst],
            capture_output=True, text=True)
        print("[OK] ffprobe 校验输出:\n" + r.stdout.strip())
        assert "duration" in r.stdout, "ffprobe 无法解析输出 MP3"

        # 元数据写入路径
        import mutagen
        from mutagen.id3 import ID3, TIT2, TPE1, TALB, APIC
        audio_id3 = ID3()
        audio_id3.add(TIT2(encoding=3, text=meta["musicName"]))
        audio_id3.add(TPE1(encoding=3, text=meta["artist"][0][1]))
        audio_id3.add(TALB(encoding=3, text=meta["album"]))
        audio_id3.add(APIC(encoding=3, mime="image/png", type=3, desc="Cover", data=cover))
        audio_id3.save(dst, v2_version=3)
        reread = ID3(dst)
        assert reread["TIT2"].text == [meta["musicName"]]
        assert reread["TPE1"].text == [meta["artist"][0][1]]
        assert any(k.startswith("APIC") for k in reread.keys()), "封面帧缺失"
        print("[OK] ID3 标签写入与回读成功（标题/艺术家/专辑/封面）")
    finally:
        shutil.rmtree(work, ignore_errors=True)

    print("\n全部核心逻辑验证通过。")


if __name__ == "__main__":
    main()
