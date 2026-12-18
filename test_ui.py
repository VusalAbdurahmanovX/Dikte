import tempfile
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from app import *
from engine import save_pair

if __name__ == '__main__':
    app = QApplication([])
    app.setStyle('Fusion')
    app.setStyleSheet(STYLE)
    app.setWindowIcon(QIcon(logo()))
    with tempfile.TemporaryDirectory() as tmp, patch.object(Engine, 'load'):
        args = SimpleNamespace(data=Path(tmp), project=None)
        for line in ('Sabah görüşə saat üçdə gələcəyəm.', 'Azərbaycan dilində səsli qeydlər.',
                     'Layihənin yeni versiyasını sınaqdan keçiririk.'):
            save_pair(args.data, np.zeros(16000), line)
        win = Window(args)
        win.timer.stop()
        win.ready()
        win.show()
        app.processEvents()
        win.grab().save(str(Path(tempfile.gettempdir()) / 'dikte-demo.png'))
        def wait(ms):
            end=time.monotonic()+ms/1000
            while time.monotonic()<end:
                app.processEvents()
                time.sleep(.01)
        btn = next(iter(win.play_buttons.values()))
        btn.click()
        wait(220)
        assert win.player.position > 0 and win.playbar.isVisible(), win.notice.text()
        btn.click()
        wait(100)
        position = win.player.position
        wait(180)
        assert win.player.paused and win.player.position == position
        win.pause.click()
        for _ in range(50):
            wait(100)
            if win.player.path is None:
                break
        assert win.player.path is None and not win.playbar.isVisible()
        assert btn.toolTip() == 'Dinl\u0259'
        win.page(1)
        win.search.setText('Sabah')
        assert len(win.scroll.widget().findChildren(QFrame, 'row')) == 1
        win.page(2)
        win.close()
        assert not win.isVisible() and win.tray.isVisible()
        win.tray.hide()
        print('OK')