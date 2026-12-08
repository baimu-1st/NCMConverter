# NCM Converter

一个用于将 NCM 加密格式转换为普通音频格式的桌面工具。提供免安装的单文件 EXE，双击即可运行。

## 功能特性

- 批量转换：支持添加单个文件或整个文件夹
- 自定义输出目录：可自由选择输出位置
- 格式转换：支持将 FLAC 等格式转换为 MP3（320 kbps）
- 进度显示：实时显示转换进度和耗时
- 暂停 / 继续 / 停止
- 元数据保留：自动保留歌曲标题、艺术家、专辑信息和封面

## 直接使用（推荐）

从 [Releases](https://gitee.com/baimu-1st/ncmconverter/releases) 下载 `NCMConverter-v1.0.zip`，
解压后双击 `NCMConverter.exe` 即可。

**无需安装 Python，无需安装 ffmpeg** —— ffmpeg / ffprobe 已内嵌在 EXE 中。

### 操作步骤

1. 点击「添加文件」或「添加文件夹」选择 NCM 文件
2. 选择输出目录
3. （可选）取消勾选「强制转换为 MP3 格式」以保留原格式
4. 点击「开始转换」

## 从源码运行

需要 Python 3.13+（含 tkinter）。

```bash
pip install -r requirements.txt
python ncm_converter.py
```

## 从源码打包

```bash
python build.py
```

`build.py` 会自动完成：

1. 探测系统 FFmpeg，缺失时从 npm 镜像下载静态构建到 `ffmpeg/bin/`
2. 自检并补装依赖
3. PyInstaller 打包为单文件 EXE → `dist/NCMConverter.exe`

也可以直接双击 `build.bat`。

### 构建环境注意事项

| 事项 | 说明 |
|---|---|
| Python | 需 **3.13+ 且带 tkinter**。Python 3.13+ 移除了标准库 `audioop`，pydub 依赖它，因此必须安装 `audioop-lts` 兼容层 |
| FFmpeg | 必须同时包含 `ffmpeg.exe` 和 `ffprobe.exe`。pydub 解析音频信息时需要 ffprobe，缺失会导致转换失败 |
| FFmpeg 下载源 | 使用 npm 镜像（`registry.npmmirror.com`）。直连 gitee/GitHub Releases 速度极慢 |

## 技术实现

- 加密算法：使用 AES-ECB 和 RC4 算法解密 NCM 文件
- 音频处理：使用 pydub 和 ffmpeg 进行格式转换
- 元数据编辑：使用 mutagen 库写入 ID3 标签

## 测试

```bash
# 源码级核心链路自测（解密 -> 格式探测 -> FLAC->MP3 -> ID3）
python tests/selftest_core.py tests/assets/test.ncm tests/assets/test.flac

# 重新生成测试用 NCM 文件
python tests/make_test_ncm.py tests/assets/test.flac tests/assets/test.ncm tests/assets/cover.png
```

## 注意事项

- 仅用于个人合法使用，请遵守相关版权规定
- EXE 未做数字签名，部分杀毒软件可能误报

## License

MIT License
