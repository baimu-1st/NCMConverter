# 构造一个符合 ncm_converter 解密规则的 .ncm 测试文件（正向加密 -> 供解密端验证）
import base64
import json
import os
import struct
import sys

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

CORE_KEY = bytes.fromhex("687A4852416D736F356B496E62617857")
META_KEY = bytes.fromhex("2331346C6A6B5F215C5D2630553C2728")


def build_key_box(rc4_key):
    key_box = bytearray(range(256))
    j = 0
    for i in range(256):
        j = (j + key_box[i] + rc4_key[i % len(rc4_key)]) % 256
        key_box[i], key_box[j] = key_box[j], key_box[i]
    return key_box


def crypt_audio(data, key_box):
    out = bytearray()
    for i, byte in enumerate(data):
        j = (i + 1) % 256
        a = key_box[j]
        b = key_box[(a + j) % 256]
        k = key_box[(a + b) % 256]
        out.append(byte ^ k)
    return bytes(out)


def make_ncm(out_path, audio_bytes, cover_bytes, meta):
    rc4_key = b"0123456789abcdef"  # 16 bytes

    # key_data: plaintext = "neteasecloudmusic" + rc4_key
    plain_key = b"neteasecloudmusic" + rc4_key
    enc_key = AES.new(CORE_KEY, AES.MODE_ECB).encrypt(pad(plain_key, AES.block_size))
    enc_key = bytes(b ^ 0x64 for b in enc_key)

    # meta_data: plaintext = "music:" + json
    plain_meta = b"music:" + json.dumps(meta, ensure_ascii=False).encode("utf-8")
    enc_meta = AES.new(META_KEY, AES.MODE_ECB).encrypt(pad(plain_meta, AES.block_size))
    meta_blob = base64.b64encode(enc_meta)
    meta_blob = b"163 key(Don't modify):" + meta_blob
    meta_blob = bytes(b ^ 0x63 for b in meta_blob)

    key_box = build_key_box(rc4_key)
    enc_audio = crypt_audio(audio_bytes, key_box)

    with open(out_path, "wb") as f:
        f.write(b"CTENFDAM")
        f.write(b"\x00\x00")           # 2 bytes skipped
        f.write(struct.pack("<I", len(enc_key)))
        f.write(enc_key)
        f.write(struct.pack("<I", len(meta_blob)))
        f.write(meta_blob)
        f.write(b"\x00\x00\x00\x00")   # 4 bytes read
        f.write(b"\x00\x00\x00\x00\x00")  # 5 bytes seek
        f.write(struct.pack("<I", len(cover_bytes)))
        f.write(cover_bytes)
        f.write(enc_audio)


if __name__ == "__main__":
    src_audio = sys.argv[1]
    out_ncm = sys.argv[2]
    cover_path = sys.argv[3] if len(sys.argv) > 3 else None

    with open(src_audio, "rb") as f:
        audio = f.read()

    cover = b""
    if cover_path and os.path.exists(cover_path):
        with open(cover_path, "rb") as f:
            cover = f.read()

    meta = {
        "musicName": "自测曲目 Title",
        "artist": [[1, "自测歌手"]],
        "album": "自测专辑",
        "format": "flac",
        "bitrate": 320000,
        "duration": 1000,
    }

    make_ncm(out_ncm, audio, cover, meta)
    print("built:", out_ncm, os.path.getsize(out_ncm))
