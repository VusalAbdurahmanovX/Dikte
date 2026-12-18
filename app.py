"""Diktə — Windows desktop client."""
import argparse
import ctypes
import math
import os
from pathlib import Path
import sys
import time
from player import Player

from PySide6.QtCore import Qt, QTimer, QSize, QSettings
from PySide6.QtGui import QColor, QPainter, QPen, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QFrame, QPushButton, QVBoxLayout, QHBoxLayout,
    QScrollArea, QStackedWidget, QSystemTrayIcon, QMenu, QCheckBox, QComboBox, QListView,
    QInputDialog, QMessageBox, QLineEdit, QSizePolicy, QProgressBar)
import qtawesome as qa
from engine import Engine, user, pressed, input_target, insert_text, sd

PURPLE = '#7251e8'
INK = '#232239'
MUTED = '#737288'
CENTER = Qt.AlignCenter
STYLE = """
QWidget {font: 14px 'Segoe UI'; color:#232239}
QWidget#main, QScrollArea, QWidget#list {background:white; border:0}
QFrame#rail {background:#f7f7fb; border-right:1px solid #edecf3}
QFrame#hero {background:#f2efff; border-radius:22px}
QPushButton {border:none; border-radius:9px; padding:8px; text-align:left}
QPushButton:hover {background:#efedf8}
QPushButton:checked {background:#eae5ff;color:#6040d1;font-weight:600}
QPushButton#action {color:white;background:#7251e8;text-align:center;font-weight:600;border-radius:12px}
QPushButton#action:hover {background:#6040d1}
QPushButton#action:disabled {background:#a695e3}
QLineEdit,QComboBox,QPlainTextEdit,QTextEdit {background:#fafafe;border:1px solid #e5e3ee;border-radius:8px;padding:9px}
QComboBox QAbstractItemView, QListView#devices {
    background-color:white; alternate-background-color:white; color:#232239;
    selection-background-color:#eae5ff; selection-color:#432aa6;
    border:1px solid #dcd7ee; outline:0; padding:4px;
}
QListView#devices::item {background:white;color:#232239;min-height:32px;padding:3px 9px;}
QListView#devices::item:hover, QListView#devices::item:selected {background:#eae5ff;color:#432aa6;}
QFrame#row {border-bottom:1px solid #efedf5}
QCheckBox {spacing:10px;padding:8px 0}
QMenu {background:white;padding:6px;border:1px solid #e3e1eb}
QMenu::item {padding:8px 18px}
QMenu::item:selected {background:#f2efff}
QScrollBar:vertical {width:6px;background:transparent}
QScrollBar::handle:vertical {background:#dcd9e8;border-radius:3px;min-height:26px}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0}
"""


def icon(name, color=MUTED):
    return qa.icon('mdi6.' + name, color=color, color_active=color, color_on=PURPLE)


def logo():
    pix = QPixmap(128, 128)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor(PURPLE))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(3, 3, 122, 122, 36, 36)
    p.setPen(QPen(QColor('white'), 10, Qt.SolidLine, Qt.RoundCap))
    for i, h in enumerate([10, 22, 36, 19, 8]):
        p.drawLine(28 + i * 18, 64 - h, 28 + i * 18, 64 + h)
    p.end()
    return pix


def label(text, size=14, color=INK, weight=400):
    w = QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setStyleSheet(f'font-size:{size}px;color:{color};font-weight:{weight}')
    return w


def button(name, text, callback, tip='', color=MUTED):
    w = QPushButton(icon(name, color), ('  ' + text) if text else '')
    w.setIconSize(QSize(20, 20))
    w.setCursor(Qt.PointingHandCursor)
    w.clicked.connect(lambda: callback())
    w.setToolTip(tip)
    if not text:
        w.setFixedSize(38, 38)
    return w


def box(parent=None, horizontal=False, margin=0, gap=10):
    layout = (QHBoxLayout if horizontal else QVBoxLayout)(parent)
    layout.setContentsMargins(margin, margin, margin, margin)
    layout.setSpacing(gap)
    return layout


def devices():
    combo = QComboBox()
    view = QListView()
    view.setObjectName('devices')
    view.setMouseTracking(True)
    combo.setView(view)
    return combo


class Wave(QWidget):
    def __init__(self):
        super().__init__()
        self.level = 0
        self.setMinimumSize(190, 120)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        n = self.width() // 8
        for i in range(n):
            x = i / n
            y = sum(a * math.exp(-((x - b) / c)**2) for a, b, c in
                    [(27, .22, .08), (54, .47, .11), (32, .73, .09)])
            h = 2 + y * (.65 + .35 * math.cos(1.6 * i + self.level * 6))
            color = QColor(PURPLE)
            color.setAlphaF(.25 + .75 * math.sin(math.pi * x))
            p.setPen(QPen(color, 4, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(i * 8 + 4, int(self.height()/2-h), i * 8 + 4, int(self.height()/2+h))
        p.end()


class Window(QWidget):
    def __init__(self, args):
        super().__init__()
        self.args = args
        self.folder = args.data
        self.settings = QSettings('DikteAZ', 'Desktop')
        self.engine = Engine()
        self.state = 'loading'
        self.held = False
        self.manual = False
        self.setObjectName('main')
        self.setWindowTitle('Diktə · Yüklənir')
        self.setMinimumSize(890, 620)
        self.resize(1030, 710)
        root = box(self, True, gap=0)
        rail = QFrame()
        rail.setObjectName('rail')
        rail.setFixedWidth(210)
        root.addWidget(rail)
        side = box(rail, margin=18, gap=6)
        side.addSpacing(11)
        brand = box(horizontal=True)
        mark = QLabel()
        mark.setPixmap(logo().scaled(39, 39, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        brand.addWidget(mark)
        brand.addWidget(label('Diktə', 25, INK, 700), 1)
        side.addLayout(brand)
        side.addSpacing(36)
        self.nav = []
        for i, (glyph, text) in enumerate([('waveform', 'Diktə'), ('history', 'Tarixçə'),
                                           ('cog-outline', 'Ayarlar')]):
            b = button(glyph, text, lambda i=i: self.page(i))
            b.setCheckable(True)
            b.setFixedHeight(45)
            self.nav.append(b)
            side.addWidget(b)
        side.addStretch()
        side.addWidget(label('  SƏS MODELİ', 11, MUTED, 600))
        side.addWidget(label('  ' + ('XLS-R  ·  AZ' if args.project else 'Whisper Small'), 15, INK, 600))
        self.status = label('  ●  Yüklənir…', 13, PURPLE)
        side.addWidget(self.status)
        side.addSpacing(14)
        side.addWidget(button('power', 'Çıxış', self.quit))
        body = box(margin=34, gap=22)
        root.addLayout(body, 1)
        top = box(horizontal=True)
        self.heading = label('', 29, INK, 700)
        top.addWidget(self.heading, 1)
        top.addWidget(label('Azərbaycan dili', 14, MUTED, 500))
        body.addLayout(top)
        self.hero = QFrame()
        self.hero.setObjectName('hero')
        hero = box(self.hero, True, 26, 18)
        controls = box(gap=10)
        self.lead = label('Danışmağa başla', 23, INK, 650)
        controls.addWidget(self.lead)
        controls.addWidget(label('Ctrl + Alt düymələrini basılı saxla', 14, '#625884'))
        controls.addSpacing(8)
        self.record = button('microphone', 'Diktəyə başla', self.toggle, color='white')
        self.record.setObjectName('action')
        self.record.setFixedSize(186, 46)
        self.record.setEnabled(False)
        controls.addWidget(self.record)
        hero.addLayout(controls)
        self.wave = Wave()
        hero.addWidget(self.wave, 1)
        body.addWidget(self.hero)
        self.notice = label('', 13, '#983444')
        self.notice.setWordWrap(True)
        self.notice.hide()
        body.addWidget(self.notice)
        self.stack = QStackedWidget()
        body.addWidget(self.stack, 1)
        feed = QWidget()
        self.stack.addWidget(feed)
        feedbox = box(feed)
        bar = box(horizontal=True)
        self.recent = label('Son diktələr', 18, INK, 600)
        bar.addWidget(self.recent, 1)
        self.search = QLineEdit()
        self.search.setPlaceholderText('Mətndə axtar…')
        self.search.textChanged.connect(self.refresh)
        bar.addWidget(self.search, 1)
        self.more = button('arrow-right', 'Hamısına bax', lambda: self.page(1), color=PURPLE)
        self.more.setLayoutDirection(Qt.RightToLeft)
        self.more.setStyleSheet('color:#7251e8')
        bar.addWidget(self.more)
        feedbox.addLayout(bar)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        feedbox.addWidget(self.scroll, 1)
        prefs = QWidget()
        self.stack.addWidget(prefs)
        form = box(prefs, gap=16)
        form.addWidget(label('Mikrofon', 17, INK, 600))
        self.mic = devices()
        self.mic.addItem('Windows-un standart mikrofonu', None)
        for i, info in enumerate(sd.query_devices()):
            if info['max_input_channels'] and sd.query_hostapis(info['hostapi'])['name'] == 'MME':
                self.mic.addItem(info['name'], i)
        self.mic.setCurrentText(self.settings.value('mic', ''))
        self.mic.currentTextChanged.connect(lambda name: self.settings.setValue('mic', name))
        form.addWidget(self.mic)
        form.addWidget(label('Səs çıxışı', 17, INK, 600))
        self.speaker = devices()
        self.speaker.addItem('Windows-un standart səs çıxışı', None)
        for i, info in enumerate(sd.query_devices()):
            if info['max_output_channels'] and sd.query_hostapis(info['hostapi'])['name'] == 'MME':
                self.speaker.addItem(info['name'], i)
        self.speaker.setCurrentText(self.settings.value('speaker', ''))
        self.speaker.currentTextChanged.connect(lambda name: self.settings.setValue('speaker', name))
        self.speaker.currentIndexChanged.connect(self.stop_audio)
        form.addWidget(self.speaker)
        self.save = QCheckBox('Səs və mətni bu kompüterdə saxla')
        self.save.setChecked(self.settings.value('save', bool(args.project), type=bool))
        self.save.toggled.connect(lambda value: self.settings.setValue('save', value))
        form.addWidget(self.save)
        form.addWidget(button('folder-outline', 'Yazılar qovluğunu aç', self.open_folder))
        form.addWidget(label('Ctrl + Alt ilə yazanda mətn aktiv pəncərəyə daxil edilir.\n'
                             'Pəncərəni bağlayanda Diktə arxa planda işləyir.', 14, MUTED))
        form.addStretch()
        self.pill = label('', 15, 'white', 600)
        self.pill.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                                 | Qt.WindowDoesNotAcceptFocus)
        self.pill.setAttribute(Qt.WA_ShowWithoutActivating)
        self.pill.setStyleSheet('background:#292540;color:white;padding:14px 24px;font-weight:600')
        self.tray = QSystemTrayIcon(self.windowIcon(), self)
        menu = QMenu(self)
        menu.addAction('Diktəni aç', self.reveal)
        menu.addAction('Çıxış', self.quit)
        self.tray.setContextMenu(menu)
        self.tray.setToolTip('Diktə  ·  Ctrl + Alt')
        self.tray.activated.connect(lambda reason: self.reveal() if reason == QSystemTrayIcon.Trigger else None)
        self.tray.show()
        self.player = Player()
        self.playbar = QWidget()
        strip = box(self.playbar, True)
        self.pause = button('pause', '', lambda: self.play(self.player.path), 'Fasilə', PURPLE)
        strip.addWidget(self.pause)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(6)
        self.progress.setStyleSheet('QProgressBar {background:#ede9ff;border:0;border-radius:3px} QProgressBar::chunk {background:#7251e8;border-radius:3px}')
        strip.addWidget(self.progress, 1)
        self.clock = label('', 13, MUTED)
        strip.addWidget(self.clock)
        strip.addWidget(button('stop', '', self.stop_audio, 'Dayandır'))
        body.addWidget(self.playbar)
        self.playbar.hide()
        self.monitor = QTimer(self)
        self.monitor.timeout.connect(self.update_audio)
        self.monitor.start(60)
        self.page(0)
        self.engine.ready.connect(self.ready)
        self.engine.failed.connect(self.failed)
        self.engine.result.connect(self.result)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(25)
        self.engine.load(args.project)

    def page(self, index):
        self.index = index
        for i, b in enumerate(self.nav):
            b.setChecked(i == index)
        self.heading.setText(['Diktə', 'Tarixçə', 'Ayarlar'][index])
        self.hero.setVisible(index == 0)
        self.search.setVisible(index == 1)
        self.more.setVisible(index == 0)
        self.stack.setCurrentIndex(int(index == 2))
        self.refresh()

    def refresh(self):
        self.play_buttons = {}
        listing = QWidget()
        listing.setObjectName('list')
        layout = box(listing, gap=0)
        query = self.search.text().casefold() if self.index == 1 else ''
        entries = sorted(self.folder.glob('*.txt'), reverse=True)
        self.recent.setText('Son diktələr' if not self.index else f'{len(entries)} yazı')
        count = 0
        for path in entries:
            try:
                text = path.read_text(encoding='utf-8').strip()
                stamp = time.strptime(path.stem[:15], '%Y%m%d-%H%M%S')
            except (OSError, ValueError):
                continue
            if query not in text.casefold():
                continue
            row = QFrame()
            row.setObjectName('row')
            line = box(row, True, 7, 9)
            play = button('play', '', lambda p=path: self.play(p), 'Dinlə', PURPLE)
            play.setStyleSheet('background:#f2efff;border-radius:19px')
            play.setEnabled(path.with_suffix('.wav').exists())
            self.play_buttons[path] = play
            line.addWidget(play)
            details = box(gap=4)
            preview = label('', 15)
            preview.setText(preview.fontMetrics().elidedText(text or 'Mətn tanınmadı', Qt.ElideRight,
                                                              max(240, self.width()-505)))
            preview.setToolTip(text)
            preview.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            details.addWidget(preview)
            details.addWidget(label(time.strftime('%d.%m.%Y   ·   %H:%M', stamp), 12, MUTED))
            line.addLayout(details, 1)
            line.addWidget(button('pencil-outline', '', lambda p=path: self.edit(p), 'Mətni düzəlt'))
            line.addWidget(button('content-copy', '', lambda t=text: QApplication.clipboard().setText(t), 'Kopyala'))
            layout.addWidget(row)
            count += 1
            if not self.index and count == 4:
                break
        if not count:
            hint = 'Nəticə yoxdur' if query else 'Saxladığın diktələr burada görünəcək'
            empty = label(hint, 15, MUTED)
            empty.setAlignment(CENTER)
            layout.addWidget(empty, 1)
        else:
            layout.addStretch()
        self.scroll.setWidget(listing)
        self.sync_icons()

    def sync_icons(self):
        for path, btn in self.play_buttons.items():
            active = path == self.player.path and not self.player.paused
            btn.setIcon(icon('pause' if active else 'play', PURPLE))
            btn.setToolTip('Fasilə' if active else 'Dinlə')
        self.pause.setIcon(icon('play' if self.player.paused else 'pause', PURPLE))
        self.pause.setToolTip('Davam et' if self.player.paused else 'Fasilə')

    def stop_audio(self):
        self.player.stop()
        self.playbar.hide()
        self.sync_icons()

    def update_audio(self):
        p = self.player
        if p.stream is None:
            return
        if not p.stream.active or (p.ended and time.monotonic() - p.ended > p.stream.latency + .25):
            self.stop_audio()
            return
        self.progress.setRange(0, len(p.audio))
        self.progress.setValue(p.position)
        self.clock.setText(f'{p.position/p.rate:.1f} / {len(p.audio)/p.rate:.1f} s')

    def play(self, path):
        if not path or self.state == 'recording':
            return
        try:
            self.message('')
            self.player.toggle(path, self.speaker.currentData())
            self.playbar.show()
            self.sync_icons()
            self.update_audio()
        except Exception as exc:
            self.stop_audio()
            self.message('Səs oxunmadı. Ayarlarda səs çıxışını yoxla. ' + str(exc))

    def edit(self, path):
        try:
            text, ok = QInputDialog.getMultiLineText(self, 'Düzəliş', 'Düzgün mətn',
                                                     path.read_text(encoding='utf-8').strip())
            if ok and text.strip():
                path.write_text(text.strip() + '\n', encoding='utf-8')
                self.refresh()
        except OSError as exc:
            self.message(str(exc))

    def open_folder(self):
        self.folder.mkdir(exist_ok=True, parents=True)
        os.startfile(self.folder)

    def reveal(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        self.stop_audio()
        event.ignore()
        self.hide()

    def quit(self):
        if self.state in ('recording', 'busy'):
            self.reveal()
            self.message('Əvvəlcə diktəni bitir.')
            return
        self.stop_audio()
        self.tray.hide()
        QApplication.quit()

    def message(self, text):
        self.notice.setText(text)
        self.notice.setVisible(bool(text))

    def ready(self):
        self.setWindowTitle('Diktə')
        self.state = 'ready'
        self.status.setText('  ●  Hazırdır')
        self.status.setStyleSheet('color:#14795d;font-size:13px')
        self.record.setEnabled(True)

    def failed(self, error):
        self.setWindowTitle('Diktə · Xəta')
        self.status.setText('  ●  Xəta')
        self.message(error)
        self.reveal()

    def indicate(self, text):
        self.lead.setText(text)
        self.pill.setText(text)
        self.pill.adjustSize()
        rect = self.screen().availableGeometry()
        self.pill.move(rect.center().x() - self.pill.width()//2, rect.bottom()-90)
        self.pill.show()

    def toggle(self):
        if self.state == 'ready':
            self.begin(True)
        elif self.state == 'recording' and self.manual:
            self.end()

    def begin(self, manual):
        self.message('')
        self.stop_audio()
        self.manual = manual
        self.target = input_target()
        try:
            self.engine.start(self.mic.currentData())
        except Exception as exc:
            self.message(str(exc))
            self.reveal()
            return
        self.state = 'recording'
        self.began = time.monotonic()
        self.indicate('●  Dinləyirəm…')
        self.record.setText('  Bitir')
        self.record.setEnabled(manual)

    def end(self, cancel=False):
        self.state = 'busy'
        self.release_time = time.monotonic()
        self.record.setEnabled(False)
        self.indicate('Mətnə çevrilir…')
        try:
            self.engine.finish(self.folder if self.save.isChecked() else None, cancel)
        except Exception as exc:
            self.result('', str(exc))
            return
        if cancel:
            self.reset()

    def reset(self):
        self.pill.hide()
        self.lead.setText('Danışmağa başla')
        self.record.setText('  Diktəyə başla')
        self.ready()

    def result(self, text, error):
        if (text and not self.manual and time.monotonic() - self.release_time < 1
                and any(pressed(k) for k in (16, 17, 18))):
            QTimer.singleShot(40, lambda: self.result(text, error))
            return
        self.reset()
        if self.save.isChecked():
            QTimer.singleShot(0, self.refresh)
        if error or not text:
            self.message(error or 'Səs tanınmadı. Yenidən cəhd et.')
            if error:
                self.reveal()
            elif not self.isVisible():
                self.tray.showMessage('Diktə', self.notice.text())
        if text:
            if (self.manual
                    or any(pressed(k) for k in (16, 17, 18))
                    or not insert_text(self.target, text + ' ')):
                QApplication.clipboard().setText(text)
                self.message('Mətn kopyalandı. Ctrl + V ilə yerləşdir.' + (' ' + error if error else ''))
                if not self.isVisible():
                    self.tray.showMessage('Diktə', 'Mətn kopyalandı.')

        if text and not error:
            elapsed = time.monotonic() - self.release_time
            self.status.setText(f'  \u25cf  Haz\u0131rd\u0131r  \u00b7  {elapsed:.2f} s')

    def tick(self):
        both = pressed(17) and pressed(18)
        if self.state == 'ready' and both and not self.held:
            self.begin(False)
        self.held = both
        if self.state != 'recording':
            return
        self.wave.level = self.engine.level
        self.wave.update()
        if pressed(27):
            self.end(True)
        elif not self.manual:
            if both and any(pressed(k) for k in range(32, 124)):
                self.end(True)
            elif not both:
                self.end(time.monotonic() - self.began < .25)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--project', type=Path, help='Trusted local XLS-R project')
    parser.add_argument('--data', type=Path, default=Path(os.environ['LOCALAPPDATA']) / 'Dikte' / 'history')
    parser.add_argument('--hidden', action='store_true')
    args = parser.parse_args()
    app = QApplication(sys.argv[:1])
    app.setStyle('Fusion')
    app.setStyleSheet(STYLE)
    app.setWindowIcon(QIcon(logo()))
    app.setQuitOnLastWindowClosed(False)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    mutex = kernel.CreateMutexW(None, False, r'Local\AzSTTDictation')
    if not mutex or ctypes.get_last_error() == 183:
        hwnd = user.FindWindowW(None, 'Diktə')
        if hwnd:
            user.ShowWindow(hwnd, 9)
            user.SetForegroundWindow(hwnd)
        elif not args.hidden:
            QMessageBox.information(None, 'Diktə', 'Diktə artıq işləyir.')
        return
    window = Window(args)
    if not args.hidden:
        window.show()
    app.exec()


if __name__ == '__main__':
    main()
