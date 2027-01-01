"""Qt interaction smoke tests. Use --screens <folder> to keep previews."""
import argparse
from pathlib import Path
import os
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "studio"))
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from studio import Studio, Editor, Review, W, G, C, RIGHT, STYLE


def check_ui(root, risk):
    a, b = [Studio(root/name/"record") for name in ("starter", "responder")]

    def snapshot(win, name):
        app.processEvents()
        if args.screens and not risk:
            assert win.grab().save(str(args.screens / (name+".png")))

    def notice(message):
        raise AssertionError(message)

    def accept_review():
        dialog = app.activeModalWidget()
        if isinstance(dialog,Review):
            dialog.accept()
        elif dialog:
            dialog.reject()

    for win in [a,b]:
        win.show()
        win.notice = notice
        win.ask = lambda *args: True
        win.cap.setValue(3)
        assert not win.last.isEnabled()
    a.lead.setChecked(True)
    assert a.last.isEnabled()
    a.last.setChecked(risk)
    b.use(RIGHT)
    snapshot(a,"setup")
    editor = Editor(a.stock[0],a)
    editor.cells[0].click()
    assert editor.tile[0] != a.stock[0][0]
    a.initialise()
    b.initialise()
    snapshot(a,"first")
    C.QTimer.singleShot(0,lambda:app.activeModalWidget().reject())
    a.send(0)
    assert not a.db.snapshot()["sent"]
    for turn in range(6 if risk else 4):
        src,dst = (a,b) if turn%2==0 else (b,a)
        f = root/f"{turn}.mug"
        src.choose_path = lambda *args: f
        C.QTimer.singleShot(0,accept_review)
        src.send(turn//2)
        assert f.exists()
        if turn==0:
            copy = root/"copy.mug"
            src.choose_path = lambda *args: copy
            C.QTimer.singleShot(0,accept_review)
            src.retry()
            assert copy.read_bytes()==f.read_bytes()
        with patch.object(W.QFileDialog,"getOpenFileName",return_value=(str(f),"")):
            C.QTimer.singleShot(0,accept_review)
            dst.receive()
        assert len(dst.state["kept"])==turn//2+1
        if turn==1:
            snapshot(a,"next")
    snapshot(a,"ready")
    for win in (a,b):
        win.stop()
        assert win.db.snapshot()["active"] is None
        png = win.path.with_suffix(".png")
        win.choose_path = lambda *args: png
        win.export_art()
        assert G.QImage(str(png)).size()==C.QSize(1024,384 if risk else 256)
        win.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--screens",type=Path)
    args = parser.parse_args()
    app = W.QApplication([])
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    for risk in (False,True):
        with TemporaryDirectory() as tmp:
            check_ui(Path(tmp),risk)
    print("PASS Qt",C.qVersion(),"| two windows | guarded and complete | cancel, retry, stop, PNG")
