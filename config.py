# ============================================================
# config.py  —  全局配置
# ============================================================

# Telegram Desktop 窗口标题关键词（支持模糊匹配）
TELEGRAM_WINDOW_TITLE = "Telegram"

# 截图模板路径（橙色/蓝色下载按钮）
TEMPLATE_ORANGE = "templates/download_btn_orange.png"  # 未下载（橙色圆形按钮）
TEMPLATE_BLUE   = "templates/download_btn_blue.png"    # 文档类（蓝色按钮）

# OpenCV 模板匹配置信度阈值 (0~1)
MATCH_THRESHOLD = 0.75

# 每次滚动的像素量（负数=向下）
SCROLL_AMOUNT = -300

# 每次滚动后等待截图稳定的秒数
SCROLL_WAIT = 0.8

# 两次点击之间的随机延迟范围（秒）
CLICK_DELAY_MIN = 1.0
CLICK_DELAY_MAX = 2.5

# 点击坐标的随机偏移范围（像素），模拟人手抖动
CLICK_JITTER = 4

# 最大连续空帧数（连续 N 帧没有新按钮则停止）
MAX_EMPTY_FRAMES = 5

# 日志目录
LOG_DIR = "logs"

# 已点击记录文件（避免重复下载）
CLICKED_RECORD_FILE = "logs/clicked.json"

# 是否在点击前绘制高亮框（调试用）
DEBUG_HIGHLIGHT = True

# 文件过滤：只点击包含以下扩展名的条目（留空则不过滤）
# 示例: [".rar", ".zip", ".txt", ".exe"]
FILE_FILTER_EXTENSIONS = []
