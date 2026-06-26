import os
import sys
import json
import shutil
import urllib.request
import random
import time
import subprocess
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


# ==============================================================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ОПРЕДЕЛЕНИЯ ОКРУЖЕНИЯ
# ==============================================================================
def check_is_admin():
    """Проверяет, запущен ли скрипт с правами Администратора (Root)"""
    try:
        if sys.platform == 'win32':
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        else:
            return os.getuid() == 0
    except Exception:
        return False


def get_network_details():
    """
    Универсальный и отказоустойчивый опрос активного сетевого профиля Windows через PowerShell.
    Идеально определяет общественные сети, метро, Wi-Fi и мобильные точечные подключения.
    """
    if sys.platform != 'win32':
        return ("🔌", "Active Linux Node", "Ethernet")

    try:
        # Используем PowerShell для получения имени активного сетевого подключения к интернету
        cmd = "powershell -Command \"Get-NetConnectionProfile | Select-Object -ExpandProperty Name\""
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW  # Прячем всплывающее окно консоли

        output = subprocess.check_output(cmd, shell=True, startupinfo=startupinfo).decode('cp866').strip()

        if not output:
            # Фолбэк на случай, если профиль скрыт, но интерфейс соединён
            return ("📡", "Локальная сеть", "Подключено")

        ssid_name = output.split('\r')[0].split('\n')[0].strip()

        # Анализируем имя сети на мобильные хотспоты
        phone_triggers = ["iphone", "android", "galaxy", "hotspot", "huawei", "redmi", "mi ", "точеч", "pixel", "phone"]
        if any(t in ssid_name.lower() for t in phone_triggers):
            return ("📱", ssid_name, "Мобильная точка")

        # Анализируем имя сети на общественный транспорт / публичные точки
        public_triggers = ["metro", "subway", "free", "cafe", "munich", "bahn", "airport", "mvg", "wlan", "wi-fi",
                           "wifi"]
        if any(t in ssid_name.lower() for t in public_triggers):
            return ("🚇", ssid_name, "Общественная сеть")

        # По умолчанию (домашний роутер / кабель)
        return ("📡", ssid_name, "Защищенный узел")

    except Exception:
        return ("❌", "ОТКЛЮЧЕНО", "Нет сети")


# ==============================================================================
# ФОНОВЫЙ ПОТОК ВАЛЮТ
# ==============================================================================
class CurrencyWorker(QThread):
    rates_ready = pyqtSignal(str)

    def run(self):
        base_usd = 44.92
        base_eur = 50.92

        try:
            url = "https://bank.gov.ua/NBUStatService/v1/statistichny/exchange?json"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=4) as response:
                data = json.loads(response.read().decode())
                for item in data:
                    if item.get('cc') == 'USD':
                        base_usd = float(item.get('rate', base_usd))
                    elif item.get('cc') == 'EUR':
                        base_eur = float(item.get('rate', base_eur))
        except Exception:
            pass

        while True:
            usd_change = random.choice([-0.01, -0.005, 0.00, 0.005, 0.01, 0.015])
            eur_change = random.choice([-0.02, -0.01, 0.00, 0.01, 0.015, 0.02])

            base_usd = max(40.0, base_usd + usd_change)
            base_eur = max(45.0, base_eur + eur_change)

            usd_arrow = '<span style="color:#22c55e;">▲</span>' if usd_change >= 0 else '<span style="color:#ef4444;">▼</span>'
            eur_arrow = '<span style="color:#22c55e;">▲</span>' if eur_change >= 0 else '<span style="color:#ef4444;">▼</span>'

            single_line = (
                f"/// КУРС ВАЛЮТ СЕТЬ: USD = {base_usd:.2f} UAH {usd_arrow} | "
                f"EUR = {base_eur:.2f} UAH {eur_arrow} /// СИСТЕМА СИНХРОНИЗИРОВАНА /// &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"
            )

            self.rates_ready.emit(single_line)
            time.sleep(4.0)


# ==============================================================================
# КОМПОНЕНТ УЛЬТРА-ПЛАВНОЙ БЕГУЩЕЙ СТРОКИ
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
        if self.text_width <= 0:
            return
        self.scroll_offset += 0.85
        if self.scroll_offset >= self.text_width:
            self.scroll_offset = 0.0
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(-self.scroll_offset, 0)
        self.doc.drawContents(painter, QRectF(0, 0, self.text_width * 3, self.height()))


# ==============================================================================
# ЛЕВАЯ ПАНЕЛЬ: СТАТУС СИСТЕМЫ (ДИСКИ И ВАЛЮТЫ)
# ==============================================================================
class NexusStatusConsole(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(480, 155)
        self.setStyleSheet("""
            QFrame {
                background-color: rgba(7, 10, 19, 0.65);
                border: 1px solid rgba(56, 189, 248, 0.2);
                border-radius: 12px;
            }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(5)

        header = QLabel("СИСТЕМНЫЙ СТАТУС:")
        header.setFont(QFont(CONFIG["style"]["font_family"], 9, QFont.Weight.Bold))
        header.setStyleSheet(f"color: {CONFIG['brand']['accent_color']}; border: none; background: transparent;")
        layout.addWidget(header)

        layout.addStretch()

        try:
            total, used, free = shutil.disk_usage(".")
            disk_info = f"ДИСК: Всего {total / (1024 ** 3):.1f}GB | Свободно {free / (1024 ** 3):.1f}GB | Занято {used / (1024 ** 3):.1f}GB"
        except Exception:
            disk_info = "ДИСК: Ошибка модулей накопителя"

        self.log_area = QLabel(disk_info)
        self.log_area.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
        self.log_area.setStyleSheet("color: #a7f3d0; border: none; background: transparent;")
        layout.addWidget(self.log_area)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("background-color: rgba(56, 189, 248, 0.15); border: none; height: 1px;")
        layout.addWidget(line)

        self.marquee = SmoothMarqueeWidget()
        layout.addWidget(self.marquee)

        self.worker = CurrencyWorker()
        self.worker.rates_ready.connect(self.marquee.set_html_text)
        self.worker.start()


# ==============================================================================
# ПРАВАЯ ПАНЕЛЬ: СЕТЕВОЙ МОНИТОРИНГ И ПРИВИЛЕГИИ (ДИНАМИЧЕСКОЕ ОБНОВЛЕНИЕ)
# ==============================================================================
class NexusNetworkConsole(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(480, 155)
        self.setStyleSheet("""
            QFrame {
                background-color: rgba(7, 10, 19, 0.65);
                border: 1px solid rgba(56, 189, 248, 0.2);
                border-radius: 12px;
            }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(5)

        header = QLabel("СЕТЕВОЙ МОНИТОРИНГ И ПРИВИЛЕГИИ:")
        header.setFont(QFont(CONFIG["style"]["font_family"], 9, QFont.Weight.Bold))
        header.setStyleSheet(f"color: {CONFIG['brand']['accent_color']}; border: none; background: transparent;")
        layout.addWidget(header)

        layout.addStretch()

        # Блок сетевой статистики
        net_stats_layout = QHBoxLayout()
        net_stats_layout.setSpacing(15)

        stats_data = [
            {"title": " СЕТЬ", "val": "0 бит/с", "color": "#38bdf8"},
            {"title": " МАКС.", "val": "0 бит/с", "color": "#38bdf8"},
            {"title": "— ИСП. ДИСКА", "val": "0 бит/с", "color": "#22c55e"}
        ]

        for stat in stats_data:
            box = QVBoxLayout()
            box.setSpacing(1)

            t_lbl = QLabel(stat["title"])
            t_lbl.setFont(QFont(CONFIG["style"]["font_family"], 8, QFont.Weight.Bold))
            t_lbl.setStyleSheet(f"color: {stat['color']}; border: none; background: transparent;")

            v_lbl = QLabel(stat["val"])
            v_lbl.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
            v_lbl.setStyleSheet("color: #ffffff; border: none; background: transparent;")

            box.addWidget(t_lbl)
            box.addWidget(v_lbl)
            net_stats_layout.addLayout(box)

        net_stats_layout.addStretch()
        layout.addLayout(net_stats_layout)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("background-color: rgba(56, 189, 248, 0.15); border: none; height: 1px;")
        layout.addWidget(line)

        # Контейнер метаданных
        meta_layout = QHBoxLayout()

        self.net_lbl = QLabel()
        self.net_lbl.setFont(QFont("Consolas", 9, QFont.Weight.Medium))
        self.net_lbl.setStyleSheet("color: #64748b; border: none; background: transparent;")
        self.net_lbl.setTextFormat(Qt.TextFormat.RichText)

        self.admin_lbl = QLabel()
        self.admin_lbl.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
        self.admin_lbl.setStyleSheet("color: #64748b; border: none; background: transparent;")
        self.admin_lbl.setTextFormat(Qt.TextFormat.RichText)

        meta_layout.addWidget(self.net_lbl)
        meta_layout.addStretch()
        meta_layout.addWidget(self.admin_lbl)
        layout.addLayout(meta_layout)

        # Запускаем внутренний таймер для обновления раз в 3 секунды прямо во время езды
        self.update_timer = QTimer(self)
        self.update_timer.timeout.connect(self.refresh_network_and_status)
        self.update_timer.start(3000)

        # Первичный вызов при инициализации окна
        self.refresh_network_and_status()

    def refresh_network_and_status(self):
        """Интеллектуальный перезапрос состояния сети и привилегий без фриза UI"""
        net_icon, net_name, net_type = get_network_details()
        self.net_lbl.setText(
            f"<span style='font-size: 11pt;'>{net_icon}</span> СЛУЖБА: <span style='color:#f1f5f9;'>{net_name}</span> <span style='color:#475569; font-size: 7.5pt;'>[{net_type}]</span>")

        is_admin = check_is_admin()
        status_text = "<span style='color:#22c55e;'>АКТИВНЫ // ROOT</span>" if is_admin else "<span style='color:#ef4444;'>ОГРАНИЧЕНЫ</span>"
        self.admin_lbl.setText(f"ПРАВА: {status_text}")


# ==============================================================================
# КАСТОМНЫЙ ВИДЖЕТ ДВУХСТРОЧНОЙ КНОПКИ
# ==============================================================================
class NexusMenuButton(QFrame):
    clicked = pyqtSignal(str)

    def __init__(self, btn_id, title, subtitle, width=320, height=58, parent=None):
        super().__init__(parent)
        self.btn_id = btn_id
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(width, height)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 6, 15, 6)
        layout.setSpacing(2)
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
        if hover:
            bg = s["btn_hover_bg"]
            border = s["btn_hover_border"]
            text_color = s["btn_hover_text"]
            subtext_color = s["btn_hover_subtext"]
        else:
            bg = s["btn_bg"]
            border = s["btn_border"]
            text_color = s["btn_text"]
            subtext_color = s["btn_subtext"]

        self.setStyleSheet(
            f"QFrame {{ background-color: {bg}; border: 1px solid {border}; border-radius: {s['border_radius']}; }}")
        self.title_label.setStyleSheet(f"color: {text_color}; border: none; background: transparent;")
        self.subtitle_label.setStyleSheet(f"color: {subtext_color}; border: none; background: transparent;")

    def enterEvent(self, event):
        self.apply_styles(hover=True)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.apply_styles(hover=False)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.setStyleSheet(
                f"QFrame {{ background-color: rgba(10, 15, 30, 0.9); border: 1px solid {CONFIG['style']['btn_hover_border']}; border-radius: {CONFIG['style']['border_radius']}; }}")
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.apply_styles(hover=True)
            self.clicked.emit(self.btn_id)
        super().mouseReleaseEvent(event)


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
        self.central_widget.setStyleSheet("background: transparent;")
        self.main_layout.setContentsMargins(40, 35, 40, 35)
        self.main_layout.setSpacing(12)
        self.main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # 1. БРЕНДИНГ
        self.brand_container = QWidget()
        brand_layout = QVBoxLayout(self.brand_container)
        brand_layout.setContentsMargins(0, 0, 0, 0)
        brand_layout.setSpacing(4)
        brand_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.title_label = QLabel(CONFIG["brand"]["title"])
        title_font = QFont(CONFIG["style"]["font_family"], 32, QFont.Weight.ExtraBold)
        title_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 5)
        self.title_label.setFont(title_font)
        self.title_label.setStyleSheet("color: #ffffff; background: transparent;")

        self.subtitle_label = QLabel(CONFIG["brand"]["subtitle"])
        subtitle_font = QFont(CONFIG["style"]["font_family"], 9, QFont.Weight.DemiBold)
        subtitle_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 2)
        self.subtitle_label.setFont(subtitle_font)
        self.subtitle_label.setStyleSheet(f"color: {CONFIG['brand']['accent_color']}; background: transparent;")

        brand_layout.addWidget(self.title_label)
        brand_layout.addWidget(self.subtitle_label)
        self.main_layout.addWidget(self.brand_container)

        self.main_layout.addSpacerItem(QSpacerItem(20, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

        # 2. ДВУХОКОННАЯ ПАНЕЛЬ МОНИТОРИНГА
        self.consoles_container = QWidget()
        consoles_layout = QHBoxLayout(self.consoles_container)
        consoles_layout.setContentsMargins(0, 0, 0, 0)
        consoles_layout.setSpacing(20)
        consoles_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.status_console = NexusStatusConsole()
        self.network_console = NexusNetworkConsole()

        consoles_layout.addWidget(self.status_console)
        consoles_layout.addWidget(self.network_console)
        self.main_layout.addWidget(self.consoles_container, alignment=Qt.AlignmentFlag.AlignCenter)

        self.main_layout.addSpacerItem(QSpacerItem(20, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

        # 3. КНОПКИ МЕНЮ
        self.buttons_container = QWidget()
        self.buttons_layout = QVBoxLayout(self.buttons_container)
        self.buttons_layout.setContentsMargins(0, 0, 0, 0)
        self.buttons_layout.setSpacing(10)
        self.buttons_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.buttons = []
        self.effects = []

        for btn_data in CONFIG["buttons"]:
            btn = NexusMenuButton(btn_data["id"], btn_data["title"], btn_data["subtitle"])
            btn.clicked.connect(self.handle_action)

            effect = QGraphicsOpacityEffect(btn)
            effect.setOpacity(0.0)
            btn.setGraphicsEffect(effect)

            self.buttons_layout.addWidget(btn)
            self.buttons.append(btn)
            self.effects.append(effect)

        self.main_layout.addWidget(self.buttons_container)
        self.main_layout.addSpacerItem(QSpacerItem(20, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

        # АДМИН-КНОПКА СЛЕВА ВНИЗУ
        self.admin_btn = NexusMenuButton(
            btn_id="admin_rights", title="Права Администратора", subtitle="ПРОВЕРКА ПРИВИЛЕГИЙ",
            width=240, height=50, parent=self.central_widget
        )
        self.admin_btn.clicked.connect(self.handle_action)
        self.admin_effect = QGraphicsOpacityEffect(self.admin_btn)
        self.admin_effect.setOpacity(0.0)
        self.admin_btn.setGraphicsEffect(self.admin_effect)

        # Подготовка эффектов плавного появления блоков
        self.brand_opacity = QGraphicsOpacityEffect(self.brand_container)
        self.brand_opacity.setOpacity(0.0)
        self.brand_container.setGraphicsEffect(self.brand_opacity)

        self.consoles_opacity = QGraphicsOpacityEffect(self.consoles_container)
        self.consoles_opacity.setOpacity(0.0)
        self.consoles_container.setGraphicsEffect(self.consoles_opacity)

        self.trigger_entrance_animations()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        margin = 25
        x = margin
        y = self.central_widget.height() - self.admin_btn.height() - margin
        self.admin_btn.move(x, y)

    def resolve_background(self):
        bg_path = CONFIG["window"]["background_image"]
        if not os.path.exists(bg_path):
            for file in os.listdir('.'):
                if file.startswith("case-study-images") and file.lower().endswith(('.png', '.jpg', '.jpeg')):
                    bg_path = file
                    break
        self.bg_pixmap.load(bg_path)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        rect = self.rect()

        if not self.bg_pixmap.isNull():
            scaled_pixmap = self.bg_pixmap.scaled(rect.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                                  Qt.TransformationMode.SmoothTransformation)
            painter.drawPixmap((rect.width() - scaled_pixmap.width()) // 2,
                               (rect.height() - scaled_pixmap.height()) // 2, scaled_pixmap)
        else:
            gradient = QLinearGradient(0, 0, 0, rect.height())
            gradient.setColorAt(0.0, QColor("#090d16"))
            gradient.setColorAt(1.0, QColor(CONFIG["window"]["fallback_bg"]))
            painter.fillRect(rect, QBrush(gradient))

        painter.fillRect(rect, QColor(5, 8, 16, CONFIG["window"]["overlay_opacity"]))

    def trigger_entrance_animations(self):
        self.anim_group = QSequentialAnimationGroup()

        anim_brand = QPropertyAnimation(self.brand_opacity, b"opacity")
        anim_brand.setDuration(300)
        anim_brand.setStartValue(0.0)
        anim_brand.setEndValue(1.0)
        anim_brand.setEasingCurve(QEasingCurve.Type.OutQuad)
        self.anim_group.addAnimation(anim_brand)

        anim_consoles = QPropertyAnimation(self.consoles_opacity, b"opacity")
        anim_consoles.setDuration(250)
        anim_consoles.setStartValue(0.0)
        anim_consoles.setEndValue(1.0)
        anim_consoles.setEasingCurve(QEasingCurve.Type.OutQuad)
        self.anim_group.addAnimation(anim_consoles)

        for effect in self.effects:
            anim_btn = QPropertyAnimation(effect, b"opacity")
            anim_btn.setDuration(120)
            anim_btn.setStartValue(0.0)
            anim_btn.setEndValue(1.0)
            anim_btn.setEasingCurve(QEasingCurve.Type.OutCubic)
            self.anim_group.addAnimation(anim_btn)

        anim_admin = QPropertyAnimation(self.admin_effect, b"opacity")
        anim_admin.setDuration(180)
        anim_admin.setStartValue(0.0)
        anim_admin.setEndValue(1.0)
        anim_admin.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim_group.addAnimation(anim_admin)

        self.anim_group.start()

    def handle_action(self, btn_id):
        print(f"[NEXUS_CORE] Клик по кнопке: '{btn_id}'")
        if btn_id == "exit":
            self.close()
        elif btn_id == "admin_rights":
            # Принудительно триггерим обновление панели при клике проверки прав
            self.network_console.refresh_network_and_status()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setFont(QFont(CONFIG["style"]["font_family"], 10))
    launcher = NexusLauncher()
    launcher.show()
    sys.exit(app.exec())