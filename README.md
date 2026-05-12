# Telegram 群文件自动下载机器人

模拟鼠标点击操作，自动识别并下载 Telegram 桌面端群内文件。支持**滚动翻页**、**文件框检测**、**批量点击下载**。

---

## 📋 功能特性

- 🖱️ 模拟真实鼠标移动 + 点击（随机偏移防检测）
- 📜 自动向下滚动扫描文件列表
- 🔍 使用 OpenCV 模板匹配识别下载按钮区域
- 📁 支持多种文件格式过滤（.rar .zip .txt 等）
- ⏱️ 操作间随机延迟，模拟人类行为
- 📝 下载记录日志，避免重复点击

---

## 🖥️ 环境要求

- Windows 10/11（Telegram Desktop 已安装并登录）
- Python 3.8+

---

## ⚙️ 安装依赖

```bash
pip install -r requirements.txt
```

---

## 🚀 使用方法

### 1. 截图模板（必须）

在 Telegram Desktop 中，截取**橙色下载按钮**（未下载状态）保存为：
```
templates/download_btn.png
```

### 2. 配置参数

编辑 `config.py`，设置 Telegram 窗口标题、文件过滤等。

### 3. 运行程序

```bash
python main.py
```

---

## 📁 项目结构

```
telegram-file-downloader-bot/
├── main.py              # 程序入口
├── downloader.py        # 核心下载逻辑
├── config.py            # 配置文件
├── requirements.txt     # 依赖列表
├── templates/           # 放置截图模板
│   └── download_btn.png # 橙色下载按钮截图
└── logs/                # 自动生成日志
```

---

## ⚠️ 免责声明

本工具仅供学习研究用途。请遵守 Telegram 使用条款及当地法律法规。
