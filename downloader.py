# ============================================================
# downloader.py  —  核心自动化逻辑
# ============================================================
import time
import json
import random
import hashlib
from pathlib import Path

import cv2
import numpy as np
import pyautogui
import pygetwindow as gw
from PIL import Image, ImageDraw
from loguru import logger

try:
    import win32gui
    import win32con
    WIN32_AVAILABLE = True
except ImportError:
    WIN32_AVAILABLE = False

import config

# ── 初始化日志 ────────────────────────────────────────────────
Path(config.LOG_DIR).mkdir(exist_ok=True)
logger.add(
    f"{config.LOG_DIR}/downloader_{{time}}.log",
    rotation="10 MB",
    encoding="utf-8",
    level="DEBUG",
)

# ── pyautogui 安全设置 ────────────────────────────────────────
pyautogui.FAILSAFE = True          # 鼠标移到左上角立即停止
pyautogui.PAUSE = 0.05             # 每条 GUI 指令后的最小间隔


# ─────────────────────────────────────────────────────────────
# 工具函数
# ─────────────────────────────────────────────────────────────

def _load_template(path: str) -> np.ndarray | None:
    """加载灰度模板，文件不存在则返回 None。"""
    p = Path(path)
    if not p.exists():
        logger.warning(f"模板文件不存在: {path}")
        return None
    tpl = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)
    if tpl is None:
        logger.error(f"模板读取失败: {path}")
    return tpl


def _screenshot_to_gray(region=None) -> tuple[np.ndarray, np.ndarray]:
    """截图并返回 (BGR ndarray, 灰度 ndarray)。"""
    shot = pyautogui.screenshot(region=region)
    bgr  = cv2.cvtColor(np.array(shot), cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    return bgr, gray


def _match_template(
    haystack_gray: np.ndarray,
    template_gray: np.ndarray,
    threshold: float = config.MATCH_THRESHOLD,
) -> list[tuple[int, int, int, int]]:
    """
    在 haystack 中搜索所有 template 匹配位置。
    返回去重后的 (x, y, w, h) 列表（相对于截图左上角）。
    """
    if template_gray is None:
        return []

    h_tpl, w_tpl = template_gray.shape[:2]
    result = cv2.matchTemplate(haystack_gray, template_gray, cv2.TM_CCOEFF_NORMED)
    locs   = np.where(result >= threshold)

    boxes: list[tuple[int, int, int, int]] = []
    for pt in zip(*locs[::-1]):          # (x, y)
        boxes.append((pt[0], pt[1], w_tpl, h_tpl))

    return _nms(boxes, overlap_thresh=0.5)


def _nms(
    boxes: list[tuple[int, int, int, int]],
    overlap_thresh: float = 0.5,
) -> list[tuple[int, int, int, int]]:
    """非极大值抑制，合并重叠检测框。"""
    if not boxes:
        return []

    boxes_np = np.array(boxes, dtype=float)
    x1 = boxes_np[:, 0]
    y1 = boxes_np[:, 1]
    x2 = x1 + boxes_np[:, 2]
    y2 = y1 + boxes_np[:, 3]

    areas = (x2 - x1) * (y2 - y1)
    order = areas.argsort()[::-1]
    keep  = []

    while order.size > 0:
        i = order[0]
        keep.append(i)
        xx1 = np.maximum(x1[i], x1[order[1:]])
        yy1 = np.maximum(y1[i], y1[order[1:]])
        xx2 = np.minimum(x2[i], x2[order[1:]])
        yy2 = np.minimum(y2[i], y2[order[1:]])
        w   = np.maximum(0, xx2 - xx1)
        h   = np.maximum(0, yy2 - yy1)
        inter = w * h
        iou   = inter / (areas[i] + areas[order[1:]] - inter)
        inds  = np.where(iou <= overlap_thresh)[0]
        order = order[inds + 1]

    return [boxes[k] for k in keep]


def _box_fingerprint(
    x: int, y: int, w: int, h: int,
    cx: int, cy: int,
) -> str:
    """基于截图内容位置生成唯一指纹，防止重复点击。"""
    raw = f"{cx}:{cy}:{w}:{h}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]


def _jitter_coord(cx: int, cy: int) -> tuple[int, int]:
    """在中心坐标附近加入随机抖动，模拟人手。"""
    j = config.CLICK_JITTER
    return (
        cx + random.randint(-j, j),
        cy + random.randint(-j, j),
    )


def _human_click(screen_x: int, screen_y: int) -> None:
    """贝塞尔曲线式人性化鼠标移动 + 点击。"""
    sx, sy = _jitter_coord(screen_x, screen_y)
    # 分段移动（模拟贝塞尔路径）
    cx, cy = pyautogui.position()
    steps  = random.randint(10, 20)
    for i in range(1, steps + 1):
        t  = i / steps
        nx = int(cx + (sx - cx) * (t * t * (3 - 2 * t)))
        ny = int(cy + (sy - cy) * (t * t * (3 - 2 * t)))
        pyautogui.moveTo(nx, ny, duration=0)
        time.sleep(0.008)
    pyautogui.click(sx, sy)
    logger.debug(f"点击坐标 ({sx}, {sy})")


def _highlight_box(
    bgr: np.ndarray,
    boxes: list[tuple[int, int, int, int]],
) -> None:
    """调试模式：在截图上绘制绿色高亮框并保存。"""
    if not config.DEBUG_HIGHLIGHT:
        return
    vis = bgr.copy()
    for (x, y, w, h) in boxes:
        cv2.rectangle(vis, (x, y), (x + w, y + h), (0, 255, 0), 2)
    debug_path = Path(config.LOG_DIR) / "debug_last.png"
    cv2.imwrite(str(debug_path), vis)


# ─────────────────────────────────────────────────────────────
# 点击记录（去重）
# ─────────────────────────────────────────────────────────────

def _load_clicked_record() -> set:
    p = Path(config.CLICKED_RECORD_FILE)
    if not p.exists():
        return set()
    with open(p, "r", encoding="utf-8") as f:
        return set(json.load(f))


def _save_clicked_record(record: set) -> None:
    p = Path(config.CLICKED_RECORD_FILE)
    p.parent.mkdir(exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(list(record), f, ensure_ascii=False, indent=2)


# ─────────────────────────────────────────────────────────────
# 窗口管理
# ─────────────────────────────────────────────────────────────

def find_telegram_window() -> gw.Win32Window | None:
    """查找 Telegram Desktop 窗口并返回。"""
    wins = gw.getWindowsWithTitle(config.TELEGRAM_WINDOW_TITLE)
    if not wins:
        logger.error(f"未找到标题含 '{config.TELEGRAM_WINDOW_TITLE}' 的窗口")
        return None
    win = wins[0]
    logger.info(f"找到窗口: '{win.title}'  位置=({win.left},{win.top})  大小={win.width}x{win.height}")
    return win


def focus_window(win: gw.Win32Window) -> None:
    """将目标窗口提到前台。"""
    if WIN32_AVAILABLE:
        hwnd = win._hWnd
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        win32gui.SetForegroundWindow(hwnd)
        time.sleep(0.4)
    else:
        win.activate()
        time.sleep(0.4)


# ─────────────────────────────────────────────────────────────
# 主下载循环
# ─────────────────────────────────────────────────────────────

class TelegramFileDownloader:
    """核心控制器：扫描 + 识别 + 点击 + 滚动。"""

    def __init__(self):
        self.tpl_orange = _load_template(config.TEMPLATE_ORANGE)
        self.tpl_blue   = _load_template(config.TEMPLATE_BLUE)
        self.clicked    = _load_clicked_record()
        self.win: gw.Win32Window | None = None

        if self.tpl_orange is None and self.tpl_blue is None:
            raise FileNotFoundError(
                "至少需要提供一个下载按钮模板图片，"
                "请参考 README 截图并保存到 templates/ 目录。"
            )

    # ── 属性：当前窗口区域（用于截图） ───────────────────────
    @property
    def _region(self) -> tuple[int, int, int, int] | None:
        if self.win is None:
            return None
        return (
            self.win.left,
            self.win.top,
            self.win.width,
            self.win.height,
        )

    # ── 单帧扫描 ─────────────────────────────────────────────
    def _scan_frame(self) -> list[dict]:
        """
        截取当前窗口，返回所有检测到的下载按钮信息列表。
        每项：{"x", "y", "w", "h", "cx", "cy", "fp", "screen_cx", "screen_cy"}
        """
        bgr, gray = _screenshot_to_gray(region=self._region)

        # 合并橙色和蓝色按钮检测结果
        boxes: list[tuple[int, int, int, int]] = []
        for tpl in [self.tpl_orange, self.tpl_blue]:
            boxes.extend(_match_template(gray, tpl))
        boxes = _nms(boxes)

        _highlight_box(bgr, boxes)

        items = []
        ox = self.win.left if self.win else 0
        oy = self.win.top  if self.win else 0

        for (x, y, w, h) in boxes:
            cx, cy         = x + w // 2, y + h // 2
            screen_cx      = ox + cx
            screen_cy      = oy + cy
            fp             = _box_fingerprint(x, y, w, h, cx, cy)
            items.append({
                "x": x, "y": y, "w": w, "h": h,
                "cx": cx, "cy": cy,
                "fp": fp,
                "screen_cx": screen_cx,
                "screen_cy": screen_cy,
            })

        logger.info(f"本帧检测到 {len(items)} 个下载按钮")
        return items

    # ── 执行下载点击 ──────────────────────────────────────────
    def _process_items(self, items: list[dict]) -> int:
        """对未点击的按钮执行点击，返回本轮新点击数量。"""
        new_clicks = 0
        # 从上到下排序，先处理靠近顶部的文件
        items.sort(key=lambda d: d["cy"])

        for item in items:
            fp = item["fp"]
            if fp in self.clicked:
                logger.debug(f"已跳过（已点击）: fp={fp}")
                continue

            # 确保 Telegram 仍在前台
            focus_window(self.win)

            _human_click(item["screen_cx"], item["screen_cy"])

            self.clicked.add(fp)
            _save_clicked_record(self.clicked)
            new_clicks += 1

            # 人性化随机延迟
            delay = random.uniform(config.CLICK_DELAY_MIN, config.CLICK_DELAY_MAX)
            logger.info(f"点击完成 fp={fp}，等待 {delay:.2f}s")
            time.sleep(delay)

        return new_clicks

    # ── 滚动 ─────────────────────────────────────────────────
    def _scroll_down(self) -> None:
        """在窗口中心滚动一格。"""
        if self.win is None:
            pyautogui.scroll(config.SCROLL_AMOUNT)
            return
        cx = self.win.left + self.win.width  // 2
        cy = self.win.top  + self.win.height // 2
        pyautogui.moveTo(cx, cy, duration=0.2)
        pyautogui.scroll(config.SCROLL_AMOUNT)
        logger.debug(f"已滚动 {config.SCROLL_AMOUNT} 像素")
        time.sleep(config.SCROLL_WAIT)

    # ── 入口 ─────────────────────────────────────────────────
    def run(self) -> None:
        """主循环：扫描 → 点击 → 滚动，直到连续空帧超限。"""
        self.win = find_telegram_window()
        if self.win is None:
            return

        focus_window(self.win)
        logger.info("🚀 开始自动下载循环…  按 Ctrl+C 或将鼠标移至屏幕左上角可随时停止")

        empty_streak = 0

        while True:
            items      = self._scan_frame()
            new_clicks = self._process_items(items)

            if new_clicks == 0:
                empty_streak += 1
                logger.info(f"本帧无新按钮，连续空帧 {empty_streak}/{config.MAX_EMPTY_FRAMES}")
                if empty_streak >= config.MAX_EMPTY_FRAMES:
                    logger.success("连续多帧无新按钮，任务完成 ✅")
                    break
            else:
                empty_streak = 0  # 重置计数

            self._scroll_down()
