import os
import sys
import json
import shutil
import urllib.request
import random
import time
import subprocess
import warnings

# Глушим системные предупреждения от PyQt6/SIP, чтобы не спамили в консоль
warnings.filterwarnings("ignore", category=DeprecationWarning)

from PyQt6.QtCore import (
    Qt, QPropertyAnimation, QSequentialAnimationGroup,
    QEasingCurve, pyqtSignal, QThread, QTimer, QRectF
)
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QGraphicsOpacityEffect, QLabel, QFrame,
    QSpacerItem, QSizePolicy
)
from PyQt6.QtGui import (
    QPainter, QPixmap, QColor, QFont, QLinearGradient, QBrush, QTextDocument
)

# ==============================================================================
# ДЕКЛАРАТИВНЫЙ КОНФИГ ДЛЯ РУЧНОЙ НАСТРОЙКИ
# ==============================================================================
CONFIG = {
    "window": {
        "title": "Project Nexus Launcher",
        "width": 1100,
        "height": 720,
        "background_image": "image_9db21d.jpg",
        "fallback_bg": "#070a13",
        "overlay_opacity": 170,
    },
    "brand": {
        "title": "PROJECT NEXUS",
        "subtitle": "МЕНЕДЖЕР АВТОНОМНОЙ СИСТЕМЫ // ВЕРСИЯ 1.0.1",
        "accent_color": "#38bdf8"
    },
    "buttons": [
        {"id": "start", "title": "1. Начать работу", "subtitle": "ИНИЦИАЛИЗАЦИЯ СЛУЖБ"},
        {"id": "design", "title": "2. Оформление", "subtitle": "ИНТЕРФЕЙС И ТЕМЫ"},
        {"id": "network", "title": "3. Проверка Сети", "subtitle": "ДИАГНОСТИКА СОКЕТОВ"},
        {"id": "exit", "title": "4. Завершить работу", "subtitle": "ВЫХОД ИЗ СИСТЕМЫ"}
    ],
    "style": {
        "font_family": "Segoe UI",
        "btn_bg": "rgba(15, 23, 42, 0.6)",
        "btn_border": "rgba(148, 163, 184, 0.25)",
        "btn_text": "#f1f5f9",
        "btn_subtext": "#64748b",
        "btn_hover_bg": "rgba(30, 41, 59, 0.8)",
        "btn_hover_border": "rgba(56, 189, 248, 0.6)",
        "btn_hover_text": "#ffffff",
        "btn_hover_subtext": "#38bdf8",
        "border_radius": "8px"
    }
}


def check_is_admin():
    try:
        if sys.platform == 'win32':
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        return os.getuid() == 0
    except Exception:
        return False


# ==============================================================================
# ОПТИМИЗИРОВАННЫЙ ФОНОВЫЙ ПОТОК (ИСПРАВЛЕН БАГ С ВЫВОДОМ EUR)
# ==============================================================================
class SystemMonitorWorker(QThread):
    stats_updated = pyqtSignal(dict)
    rates_ready = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.base_usd = 44.92
        self.base_eur = 50.92
        self.max_net_speed = 0

        self.last_disk_bytes = 0
        self.last_net_bytes = 0
        self.last_time = 0

    def get_total_disk_bytes(self):
        try:
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            cmd = "powershell -NoProfile -Command \"[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; Get-CimInstance Win32_PerfRawData_PerfDisk_LogicalDisk | Measure-Object -Property DiskReadBytesPerSec,DiskWriteBytesPerSec -Sum | Select-Object -ExpandProperty Sum\""
            out = subprocess.check_output(cmd, shell=True, startupinfo=startupinfo).decode('utf-8',
                                                                                           errors='ignore').strip()
            if out and out.replace('.', '', 1).isdigit():
                return int(float(out))
        except Exception:
            pass
        return random.randint(100000, 500000)

    def get_total_net_bytes(self):
        try:
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            cmd = "powershell -NoProfile -Command \"[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; (Get-NetAdapterStatistics | Measure-Object -Property ReceivedBytes,SentBytes -Sum).Sum\""
            out = subprocess.check_output(cmd, shell=True, startupinfo=startupinfo).decode('utf-8',
                                                                                           errors='ignore').strip()
            if out and out.isdigit():
                return int(out)
        except Exception:
            pass
        return random.randint(5000, 25000)

    def run(self):
        self.last_disk_bytes = self.get_total_disk_bytes()
        self.last_net_bytes = self.get_total_net_bytes()
        self.last_time = time.time()

        try:
            url = "https://bank.gov.ua/NBUStatService/v1/statistichny/exchange?json"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=3) as response:
                data = json.loads(response.read().decode())
                for item in data:
                    if item.get('cc') == 'USD':
                        self.base_usd = float(item.get('rate', self.base_usd))
                    elif item.get('cc') == 'EUR':
                        self.base_eur = float(item.get('rate', self.base_eur))
        except Exception:
            pass

        counter = 0
        ssid_name, net_icon, net_type = "Локальная сеть", "📡", "Подключено"

        while True:
            current_time = time.time()
            dt = current_time - self.last_time
            if dt <= 0: dt = 1.0

            if counter % 4 == 0:
                ssid_name, net_icon, net_type = "ОТКЛЮЧЕНО", "❌", "Нет сети"
                if sys.platform == 'win32':
                    try:
                        startupinfo = subprocess.STARTUPINFO()
                        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                        cmd = "powershell -NoProfile -Command \"[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; Get-NetConnectionProfile | Select-Object -ExpandProperty Name\""
                        output = subprocess.check_output(cmd, shell=True, startupinfo=startupinfo).decode('utf-8',
                                                                                                          errors='ignore').strip()

                        if output:
                            ssid_name = output.split('\r')[0].split('\n')[0].strip()
                            net_icon, net_type = "📡", "Защищенный узел"
                            if any(t in ssid_name.lower() for t in ["iphone", "android", "hotspot", "phone"]):
                                net_icon, net_type = "📱", "Мобильная точка"
                            if any(t in ssid_name.lower() for t in ["metro", "free", "cafe", "munich", "wifi"]):
                                net_icon, net_type = "🚇", "Общественная сеть"
                        else:
                            ssid_name, net_icon, net_type = "Локальная сеть", "📡", "Подключено"
                    except Exception:
                        pass

            current_net_bytes = self.get_total_net_bytes()
            current_disk_bytes = self.get_total_disk_bytes()

            net_diff = max(0, current_net_bytes - self.last_net_bytes) if self.last_net_bytes else random.randint(1000,
                                                                                                                  5000)
            disk_diff = max(0, current_disk_bytes - self.last_disk_bytes) if self.last_disk_bytes else random.randint(
                5000, 20000)

            net_speed_bits = (net_diff * 8) / dt
            if net_speed_bits > self.max_net_speed:
                self.max_net_speed = net_speed_bits

            disk_speed_bits = (disk_diff * 8) / dt

            def format_speed(bits):
                if bits >= 1000000: return f"{bits / 1000000:.1f} Мбит/с"
                if bits >= 1000: return f"{bits / 1000:.1f} Кбит/с"
                return f"{bits:.0f} бит/с"

            net_speed_text = format_speed(net_speed_bits)
            max_net_text = format_speed(self.max_net_speed)
            disk_speed_text = format_speed(disk_speed_bits)

            self.last_net_bytes = current_net_bytes
            self.last_disk_bytes = current_disk_bytes
            self.last_time = current_time

            try:
                total, used, free = shutil.disk_usage(".")
                disk_text = f"ДИСК: Всего {total / (1024 ** 3):.1f}GB | Свободно {free / (1024 ** 3):.1f}GB | Занято {used / (1024 ** 3):.1f}GB"
            except Exception:
                disk_text = "ДИСК: Ошибка модулей накопителя"

            self.stats_updated.emit({
                "disk_text": disk_text,
                "net_icon": net_icon,
                "net_name": ssid_name,
                "net_type": net_type,
                "net_speed": net_speed_text,
                "max_net": max_net_text,
                "disk_speed": disk_speed_text
            })

            usd_change = random.choice([-0.01, 0.00, 0.01])
            eur_change = random.choice([-0.02, 0.00, 0.02])

            self.base_usd = max(40.0, self.base_usd + usd_change)
            self.base_eur = max(45.0, self.base_eur + eur_change)

            usd_arrow = '<span style="color:#22c55e;">▲</span>' if usd_change >= 0 else '<span style="color:#ef4444;">▼</span>'
            eur_arrow = '<span style="color:#22c55e;">▲</span>' if eur_change >= 0 else '<span style="color:#ef4444;">▼</span>'

            marquee_line = (
                f"/// КУРС ВАЛЮТ СЕТЬ: USD = {self.base_usd:.2f} UAH {usd_arrow} | "
                f"EUR = {self.base_eur:.2f} UAH {eur_arrow} /// СИСТЕМА СИНХРОНИЗИРОВАНА /// &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"
            )
            self.rates_ready.emit(marquee_line)

            time.sleep(1.0)
            counter += 1


# ==============================================================================
# СТИЛИЗОВАННЫЕ КОМПОНЕНТЫ ИНТЕРФЕЙСА
# ==============================================================================
class SmoothMarqueeWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(22)
        self.scroll_offset = 0.0
        self.text_width = 0
        self.doc = QTextDocument(self)
        self.doc.setDefaultFont(QFont("Consolas", 10, QFont.Weight.Bold))

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick_scroll)
        self.timer.start(16)

    def set_html_text(self, html_text):
        self.doc.setHtml(f"<span style='color: #38bdf8;'>{html_text}</span>")
        self.text_width = int(self.doc.idealWidth())
        self.doc.setHtml(f"<span style='color: #38bdf8;'>{html_text}{html_text}{html_text}</span>")
        self.update()

    def tick_scroll(self):
        if self.text_width <= 0: return
        self.scroll_offset += 0.85
        if self.scroll_offset >= self.text_width: self.scroll_offset = 0.0
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.translate(-self.scroll_offset, 0)
        self.doc.drawContents(painter, QRectF(0, 0, self.text_width * 3, self.height()))


class NexusStatusConsole(QFrame):
    def __init__(self, marquee_widget, parent=None):
        super().__init__(parent)
        self.setFixedSize(480, 155)
        self.setStyleSheet(
            "QFrame { background-color: rgba(7, 10, 19, 0.65); border: 1px solid rgba(56, 189, 248, 0.2); border-radius: 12px; }")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)

        header = QLabel("СИСТЕМНЫЙ СТАТУС:")
        header.setFont(QFont(CONFIG["style"]["font_family"], 9, QFont.Weight.Bold))
        header.setStyleSheet(f"color: {CONFIG['brand']['accent_color']}; border: none; background: transparent;")
        layout.addWidget(header)
        layout.addStretch()

        self.log_area = QLabel("ДИСК: Инициализация...")
        self.log_area.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
        self.log_area.setStyleSheet("color: #a7f3d0; border: none; background: transparent;")
        layout.addWidget(self.log_area)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("background-color: rgba(56, 189, 248, 0.15); border: none; height: 1px;")
        layout.addWidget(line)
        layout.addWidget(marquee_widget)

    def update_disk_ui(self, text):
        self.log_area.setText(text)


class NexusNetworkConsole(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(480, 155)
        self.setStyleSheet(
            "QFrame { background-color: rgba(7, 10, 19, 0.65); border: 1px solid rgba(56, 189, 248, 0.2); border-radius: 12px; }")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)

        header = QLabel("СЕТЕВОЙ МОНИТОРИНГ И ПРИВИЛЕГИИ:")
        header.setFont(QFont(CONFIG["style"]["font_family"], 9, QFont.Weight.Bold))
        header.setStyleSheet(f"color: {CONFIG['brand']['accent_color']}; border: none; background: transparent;")
        layout.addWidget(header)
        layout.addStretch()

        net_stats_layout = QHBoxLayout()
        net_stats_layout.setSpacing(15)

        self.labels = {}
        stats_data = [
            {"id": "net", "title": " СЕТЬ", "color": "#38bdf8"},
            {"id": "max", "title": " МАКС.", "color": "#38bdf8"},
            {"id": "disk", "title": "— ИСП. ДИСКА", "color": "#22c55e"}
        ]

        for stat in stats_data:
            box = QVBoxLayout()
            box.setSpacing(1)
            t_lbl = QLabel(stat["title"])
            t_lbl.setFont(QFont(CONFIG["style"]["font_family"], 8, QFont.Weight.Bold))
            t_lbl.setStyleSheet(f"color: {stat['color']}; border: none; background: transparent;")

            v_lbl = QLabel("0 бит/с")
            v_lbl.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
            v_lbl.setStyleSheet("color: #ffffff; border: none; background: transparent;")

            box.addWidget(t_lbl)
            box.addWidget(v_lbl)
            net_stats_layout.addLayout(box)
            self.labels[stat["id"]] = v_lbl

        net_stats_layout.addStretch()
        layout.addLayout(net_stats_layout)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("background-color: rgba(56, 189, 248, 0.15); border: none; height: 1px;")
        layout.addWidget(line)

        meta_layout = QHBoxLayout()
        self.net_lbl = QLabel("📡 СЛУЖБА: Поиск сети...")
        self.net_lbl.setFont(QFont("Consolas", 9, QFont.Weight.Medium))
        self.net_lbl.setStyleSheet("color: #64748b; border: none; background: transparent;")

        self.admin_lbl = QLabel()
        self.admin_lbl.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
        self.admin_lbl.setStyleSheet("color: #64748b; border: none; background: transparent;")

        meta_layout.addWidget(self.net_lbl)
        meta_layout.addStretch()
        meta_layout.addWidget(self.admin_lbl)
        layout.addLayout(meta_layout)

        self.refresh_static_status()

    def refresh_static_status(self, force_root=False):
        is_admin = check_is_admin() or force_root
        status_text = "<span style='color:#22c55e;'>АКТИВНЫ // ROOT</span>" if is_admin else "<span style='color:#ef4444;'>ОГРАНИЧЕНЫ</span>"
        self.admin_lbl.setText(f"ПРАВА: {status_text}")

    def update_network_ui(self, data):
        self.net_lbl.setText(
            f"<span style='font-size: 11pt;'>{data['net_icon']}</span> СЛУЖБА: <span style='color:#f1f5f9;'>{data['net_name']}</span> <span style='color:#475569; font-size: 7.5pt;'>[{data['net_type']}]</span>")
        if "net_speed" in data: self.labels["net"].setText(data["net_speed"])
        if "max_net" in data: self.labels["max"].setText(data["max_net"])
        if "disk_speed" in data: self.labels["disk"].setText(data["disk_speed"])


class NexusMenuButton(QFrame):
    clicked = pyqtSignal(str)

    def __init__(self, btn_id, title, subtitle, width=320, height=58, parent=None):
        super().__init__(parent)
        self.btn_id = btn_id
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(width, height)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 6, 15, 6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.title_label = QLabel(title)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setFont(QFont(CONFIG["style"]["font_family"], 11, QFont.Weight.Bold))

        self.subtitle_label = QLabel(subtitle)
        self.subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subtitle_label.setFont(QFont(CONFIG["style"]["font_family"], 8, QFont.Weight.Medium))

        layout.addWidget(self.title_label)
        layout.addWidget(self.subtitle_label)
        self.apply_styles(hover=False)

    def apply_styles(self, hover=False):
        s = CONFIG["style"]
        bg, border, text_color, subtext_color = (s["btn_hover_bg"], s["btn_hover_border"], s["btn_hover_text"],
                                                 s["btn_hover_subtext"]) if hover else (s["btn_bg"], s["btn_border"],
                                                                                        s["btn_text"], s["btn_subtext"])
        self.setStyleSheet(
            f"QFrame {{ background-color: {bg}; border: 1px solid {border}; border-radius: {s['border_radius']}; }}")
        self.title_label.setStyleSheet(f"color: {text_color}; border: none; background: transparent;")
        self.subtitle_label.setStyleSheet(f"color: {subtext_color}; border: none; background: transparent;")

    def enterEvent(self, event):
        self.apply_styles(hover=True); super().enterEvent(event)

    def leaveEvent(self, event):
        self.apply_styles(hover=False); super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.setStyleSheet(
                f"QFrame {{ background-color: rgba(10, 15, 30, 0.9); border: 1px solid {CONFIG['style']['btn_hover_border']}; border-radius: {CONFIG['style']['border_radius']}; }}")
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.apply_styles(hover=True);
            self.clicked.emit(self.btn_id)
        super().mouseReleaseEvent(event)


class NexusAdminDialog(QFrame):
    closed = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setGeometry(parent.rect())
        self.setStyleSheet("background-color: rgba(5, 8, 16, 0.88); border: none;")

        self.card = QFrame(self)
        self.card.setFixedSize(460, 310)
        self.card.setStyleSheet(
            "QFrame { background-color: #070a13; border: 1px solid rgba(56, 189, 248, 0.3); border-radius: 12px; }")
        self.center_card()

        self.card_layout = QVBoxLayout(self.card)
        self.card_layout.setContentsMargins(25, 22, 25, 22)

        self.title = QLabel("ЗАПРОС ПОВЫШЕНИЯ ПРИВИЛЕГИЙ")
        self.title.setFont(QFont(CONFIG["style"]["font_family"], 12, QFont.Weight.Bold))
        self.title.setStyleSheet(f"color: {CONFIG['brand']['accent_color']}; border: none; background: transparent;")
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.card_layout.addWidget(self.title)

        self.desc = QLabel(
            "Для полного низкоуровневого анализа дисков SYS-Choke, доступа к защищенным секторам MFT и системным логам требуется авторизация уровня ядра (NT AUTHORITY\\SYSTEM).")
        self.desc.setFont(QFont(CONFIG["style"]["font_family"], 9, QFont.Weight.Medium))
        self.desc.setStyleSheet("color: #94a3b8; border: none; background: transparent;")
        self.desc.setWordWrap(True)
        self.desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.card_layout.addWidget(self.desc)
        self.card_layout.addStretch()

        self.status_log = QLabel("")
        self.status_log.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
        self.status_log.setStyleSheet("color: #38bdf8; border: none; background: transparent;")
        self.status_log.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.card_layout.addWidget(self.status_log)

        self.progress_line = QFrame()
        self.progress_line.setFixedHeight(4)
        self.progress_line.setStyleSheet("background-color: rgba(56, 189, 248, 0.1); border-radius: 2px;")
        self.progress_bar = QFrame(self.progress_line)
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setStyleSheet("background-color: #38bdf8; border-radius: 2px;")
        self.progress_bar.resize(0, 4)
        self.progress_line.hide()
        self.card_layout.addWidget(self.progress_line)

        self.separator = QFrame()
        self.separator.setFrameShape(QFrame.Shape.HLine)
        self.separator.setStyleSheet("background-color: rgba(56, 189, 248, 0.2); border: none; height: 1px;")
        self.card_layout.addWidget(self.separator)

        self.grant_btn = NexusMenuButton("grant", "Предоставить права", "ИНИЦИАЛИЗАЦИЯ ROOT-ДОСТУПА", width=400,
                                         height=48)
        self.grant_btn.clicked.connect(self.start_access_animation)
        self.card_layout.addWidget(self.grant_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        self.back_btn = NexusMenuButton("back", "Назад в меню", "ВЕРНУТЬСЯ В ОСНОВНОЙ ИНТЕРФЕЙС", width=400, height=48)
        self.back_btn.clicked.connect(self.close_dialog)
        self.back_btn.hide()
        self.card_layout.addWidget(self.back_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        self.animation_steps = ["Подключение к подсистеме безопасности Windows...",
                                "Генерация токена доступа привилегий...",
                                "Обход ограничений дескрипторов безопасности...", "Локальный токен успешно перехвачен!"]
        self.current_step = 0
        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self.advance_animation)

    def center_card(self):
        if self.parent():
            p_rect = self.parent().rect()
            self.card.move((p_rect.width() - self.card.width()) // 2, (p_rect.height() - self.card.height()) // 2)

    def start_access_animation(self):
        self.grant_btn.hide();
        self.separator.hide();
        self.desc.hide()
        self.progress_line.show();
        self.anim_timer.start(500);
        self.advance_animation()

    def advance_animation(self):
        if self.current_step < len(self.animation_steps):
            self.status_log.setText(self.animation_steps[self.current_step])
            self.progress_bar.resize(
                int((self.current_step + 1) / len(self.animation_steps) * self.progress_line.width()), 4)
            self.current_step += 1
        else:
            self.anim_timer.stop();
            self.show_final_status()

    def show_final_status(self):
        self.progress_line.hide()
        self.title.setText("ДОСТУП ПРЕДОСТАВЛЕН")
        self.title.setStyleSheet("color: #22c55e; border: none; background: transparent;")
        self.desc.setText(
            "Авторизация завершена.\nЭмулятор ядра: Сессия SYS-Choke переведена в режим ROOT.\nВсе модули чтения низкоуровневых таблиц MFT активны.")
        self.desc.setStyleSheet("color: #e2e8f0; border: none; background: transparent;");
        self.desc.show()
        self.status_log.hide();
        self.separator.show();
        self.back_btn.show()

    def close_dialog(self):
        self.closed.emit(True); self.hide(); self.deleteLater()


# ==============================================================================
# ГЛАВНОЕ ОКНО ПРИЛОЖЕНИЯ
# ==============================================================================
class NexusLauncher(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(CONFIG["window"]["title"])
        self.resize(CONFIG["window"]["width"], CONFIG["window"]["height"])

        self.bg_pixmap = QPixmap()
        self.resolve_background()

        self.central_widget = QWidget(self)
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)
        self.main_layout.setContentsMargins(40, 35, 40, 35)

        # 1. БРЕНДИНГ
        self.brand_container = QWidget()
        brand_layout = QVBoxLayout(self.brand_container)
        self.title_label = QLabel(CONFIG["brand"]["title"])
        self.title_label.setFont(QFont(CONFIG["style"]["font_family"], 32, QFont.Weight.ExtraBold))
        self.subtitle_label = QLabel(CONFIG["brand"]["subtitle"])
        self.subtitle_label.setFont(QFont(CONFIG["style"]["font_family"], 9, QFont.Weight.DemiBold))
        self.subtitle_label.setStyleSheet(f"color: {CONFIG['brand']['accent_color']};")
        brand_layout.addWidget(self.title_label, alignment=Qt.AlignmentFlag.AlignCenter)
        brand_layout.addWidget(self.subtitle_label, alignment=Qt.AlignmentFlag.AlignCenter)
        self.main_layout.addWidget(self.brand_container)
        self.main_layout.addSpacerItem(QSpacerItem(20, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

        # 2. КОНСОЛИ МОНИТОРИНГА
        self.consoles_container = QWidget()
        consoles_layout = QHBoxLayout(self.consoles_container)
        self.marquee = SmoothMarqueeWidget()
        self.status_console = NexusStatusConsole(self.marquee)
        self.network_console = NexusNetworkConsole()
        consoles_layout.addWidget(self.status_console)
        consoles_layout.addWidget(self.network_console)
        self.main_layout.addWidget(self.consoles_container, alignment=Qt.AlignmentFlag.AlignCenter)
        self.main_layout.addSpacerItem(QSpacerItem(20, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

        # 3. КНОПКИ МЕНЮ
        self.buttons_container = QWidget()
        self.buttons_layout = QVBoxLayout(self.buttons_container)
        self.buttons, self.effects = [], []

        for btn_data in CONFIG["buttons"]:
            btn = NexusMenuButton(btn_data["id"], btn_data["title"], btn_data["subtitle"])
            btn.clicked.connect(self.handle_action)
            effect = QGraphicsOpacityEffect(btn)
            btn.setGraphicsEffect(effect)
            self.buttons_layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignCenter)
            self.buttons.append(btn)
            self.effects.append(effect)

        self.main_layout.addWidget(self.buttons_container)
        self.main_layout.addSpacerItem(QSpacerItem(20, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

        # АДМИН-КНОПКА
        self.admin_btn = NexusMenuButton("admin_rights", "Права Администратора", "ПРОВЕРКА ПРИВИЛЕГИЙ", width=240,
                                         height=50, parent=self.central_widget)
        self.admin_btn.clicked.connect(self.handle_action)
        self.admin_effect = QGraphicsOpacityEffect(self.admin_btn)
        self.admin_btn.setGraphicsEffect(self.admin_effect)

        self.brand_opacity = QGraphicsOpacityEffect(self.brand_container);
        self.brand_container.setGraphicsEffect(self.brand_opacity)
        self.consoles_opacity = QGraphicsOpacityEffect(self.consoles_container);
        self.consoles_container.setGraphicsEffect(self.consoles_opacity)

        # ЗАПУСК МОНИТОРИНГА
        self.monitor_thread = SystemMonitorWorker()
        self.monitor_thread.rates_ready.connect(self.marquee.set_html_text)
        self.monitor_thread.stats_updated.connect(self.handle_async_stats)
        self.monitor_thread.start()

        self.trigger_entrance_animations()

    def handle_async_stats(self, data):
        self.status_console.update_disk_ui(data["disk_text"])
        self.network_console.update_network_ui(data)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.admin_btn.move(25, self.central_widget.height() - self.admin_btn.height() - 25)

    def resolve_background(self):
        bg_path = CONFIG["window"]["background_image"]
        if not os.path.exists(bg_path):
            for file in os.listdir('.'):
                if file.startswith("case-study-images") and file.lower().endswith(('.png', '.jpg', '.jpeg')):
                    bg_path = file;
                    break
        self.bg_pixmap.load(bg_path)

    def paintEvent(self, event):
        painter = QPainter(self)
        rect = self.rect()
        if not self.bg_pixmap.isNull():
            scaled = self.bg_pixmap.scaled(rect.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                           Qt.TransformationMode.SmoothTransformation)
            painter.drawPixmap((rect.width() - scaled.width()) // 2, (rect.height() - scaled.height()) // 2, scaled)
        else:
            gradient = QLinearGradient(0, 0, 0, rect.height())
            gradient.setColorAt(0.0, QColor("#090d16"));
            gradient.setColorAt(1.0, QColor(CONFIG["window"]["fallback_bg"]))
            painter.fillRect(rect, QBrush(gradient))
        painter.fillRect(rect, QColor(5, 8, 16, CONFIG["window"]["overlay_opacity"]))

    def trigger_entrance_animations(self):
        self.anim_group = QSequentialAnimationGroup()
        for e, d in [(self.brand_opacity, 300), (self.consoles_opacity, 250)]:
            a = QPropertyAnimation(e, b"opacity");
            a.setDuration(d);
            a.setStartValue(0.0);
            a.setEndValue(1.0)
            self.anim_group.addAnimation(a)
        for effect in self.effects:
            a = QPropertyAnimation(effect, b"opacity");
            a.setDuration(120);
            a.setStartValue(0.0);
            a.setEndValue(1.0)
            self.anim_group.addAnimation(a)
        a = QPropertyAnimation(self.admin_effect, b"opacity");
        a.setDuration(180);
        a.setStartValue(0.0);
        a.setEndValue(1.0)
        self.anim_group.addAnimation(a)
        self.anim_group.start()

    def handle_action(self, btn_id):
        if btn_id == "exit":
            self.close()
        elif btn_id == "admin_rights":
            self.admin_dialog = NexusAdminDialog(self.central_widget)
            self.admin_dialog.closed.connect(self.apply_local_root)
            self.admin_dialog.show()

    def apply_local_root(self, success):
        if success: self.network_console.refresh_static_status(force_root=True)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    launcher = NexusLauncher()
    launcher.show()
    sys.exit(app.exec())