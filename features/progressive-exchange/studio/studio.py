"""Pattern Studio · a local application for non-sensitive, voluntary tile swaps."""
from pathlib import Path
import sqlite3
import sys
try:
    from PySide6 import QtWidgets as W, QtCore as C, QtGui as G
except ImportError:
    from PySide2 import QtWidgets as W, QtCore as C, QtGui as G
from artwork import export_png
from desk import home
from exchange import Store, Refused, create
from tiles import LEFT, RIGHT, PALETTE

INK, TEAL, CREAM = "#142f3a", "#05685b", "#f7f5ed"
STYLE = """
QWidget {font-size:15px; color:#142f3a; background:#f7f5ed;}
QFrame#card, QFrame#card QLabel, QFrame#card QCheckBox, QFrame#card QRadioButton {background:#ffffff;}
QFrame#card {border:1px solid #cbd6cf;border-radius:14px;}
QLabel#title {font-size:29px; font-weight:650; letter-spacing:-1px;}
QLabel#h {font-size:19px;font-weight:bold;}
QLabel#k {font-size:12px;font-weight:bold;color:#05685b;letter-spacing:1px;}
QLabel#hint {font-size:14px;color:#466069;}
QLabel#warning {font-size:14px;color:#884728;}
QPushButton,QSpinBox {background:#fff;color:#173c42;border:1px solid #adbfba;border-radius:8px;padding:9px 13px;font-weight:550;}
QPushButton:hover {background:#e5f1ec;}
QPushButton#main {background:#09695e;color:white;border-color:#09695e;}
QPushButton#main:hover {background:#054b43;}
QPushButton#stop {color:#993f27;}
QPushButton:disabled, QPushButton#main:disabled {color:#83958f;background:#f0f2ed; border-color:#dde3dc;}
QPushButton:focus,QSpinBox:focus,QCheckBox:focus {border:2px solid #d2762d;}
QCheckBox {spacing:9px;padding:4px 0px;}
QScrollArea {border:0;}
"""

def modal(widget):
    return widget.exec() if hasattr(widget, "exec") else widget.exec_()


def label(text, kind=""):
    w = W.QLabel(text)
    w.setTextFormat(C.Qt.PlainText)
    w.setObjectName(kind)
    w.setWordWrap(True)
    if kind=="k" or len(text)<55:
        w.setWordWrap(False)
    return w


def button(text, slot, kind=""):
    b = W.QPushButton(text)
    b.setObjectName(kind)
    b.clicked.connect(lambda checked=False: slot())
    b.setAutoDefault(False)
    b.setMinimumHeight(38)
    return b


def row(*widgets):
    box = W.QHBoxLayout()
    box.setSpacing(10)
    for w in widgets:
        if w is None:
            box.addStretch()
        else:
            box.addWidget(w)
    return box


def card():
    frame = W.QFrame()
    frame.setObjectName("card")
    box = W.QVBoxLayout(frame)
    box.setContentsMargins(22, 19, 22, 20)
    box.setSpacing(10)
    return frame, box


def paint_tile(p, tile, x, y, unit):
    for i, c in enumerate(tile):
        p.fillRect(x + i % 8 * unit, y + i // 8 * unit, unit, unit, G.QColor(PALETTE[int(c)]))


def swatch(tile, unit=7, repeat=1):
    pix = G.QPixmap(8 * unit * repeat, 8 * unit)
    p = G.QPainter(pix)
    for i in range(repeat):
        paint_tile(p, tile, 8 * unit * i, 0, unit)
    p.end()
    w = W.QLabel()
    w.setPixmap(pix)
    w.setFixedSize(pix.size())
    w.setAccessibleName("Pattern rows, palette indices " + " ".join(tile[i:i+8] for i in range(0,64,8)))
    return w


def mug_image(tiles):
    """Local mockup. A kept tile always draws a full band without the other party."""
    image = G.QImage(1000, 720, G.QImage.Format_ARGB32)
    image.fill(G.QColor("#e3eee9"))
    p = G.QPainter(image)
    p.scale(2,2)
    p.setRenderHint(G.QPainter.Antialiasing)
    color = G.QColor
    p.setPen(C.Qt.NoPen)
    p.setBrush(color("#c4d9d1"))
    p.drawEllipse(76,286,355,36)
    p.setBrush(C.Qt.NoBrush)
    p.setPen(G.QPen(color("#174458"),27))
    p.drawRoundedRect(265,94,144,133,56,56)
    p.setPen(C.Qt.NoPen)
    path = G.QPainterPath()
    path.moveTo(84,62)
    path.quadTo(218,79,352,62)
    path.lineTo(336,256)
    path.quadTo(334,300,290,303)
    path.quadTo(218,310,146,303)
    path.quadTo(102,300,100,256)
    path.closeSubpath()
    p.fillPath(path,color("#164459"))
    p.save()
    p.setClipPath(path)
    p.setRenderHint(G.QPainter.Antialiasing, False)
    for n in range(3):
        y = 93 + n*60
        if n < len(tiles):
            for i in range(6):
                paint_tile(p, tiles[n], 50 + 56*i, y, 7)
        else:
            p.fillRect(70,y,300,56,color("#28576b"))
            p.fillRect(70,y+27,300,2,color("#5a8290"))
    gradient = G.QLinearGradient(86,0,352,0)
    for k,v in [(0,"#57011b25"),(.23,"#24ffffff"),(.58,"#02ffffff"),(1,"#60081d26")]:
        gradient.setColorAt(k,color(v))
    p.fillRect(80,65,275,260,gradient)
    p.restore()
    p.setRenderHint(G.QPainter.Antialiasing)
    p.setBrush(color("#f7f5ed"))
    p.drawEllipse(84,43,268,36)
    p.setBrush(color("#173747"))
    p.drawEllipse(92,48,252,26)
    p.end()
    return image


def picture(tiles, width=332):
    w = W.QLabel()
    w.setPixmap(G.QPixmap.fromImage(mug_image(tiles)).scaledToWidth(width, C.Qt.SmoothTransformation))
    w.setAlignment(C.Qt.AlignCenter)
    w.setAccessibleName(f"Blue mug with {len(tiles)} patterned bands")
    return w


class Editor(W.QDialog):
    def __init__(self, tile, parent):
        super().__init__(parent)
        self.setWindowTitle("Edit pattern")
        self.tile = list(tile)
        box = W.QVBoxLayout(self)
        box.addWidget(label("Edit an 8 × 8 tile","h"))
        box.addWidget(label("Click a cell or press Space to cycle its colour."))
        grid = W.QGridLayout()
        grid.setSpacing(2)
        box.addLayout(grid)
        self.cells = []
        for i in range(64):
            cell = button("",lambda i=i:self.change(i))
            cell.setFixedSize(40,40)
            self.cells.append(cell)
            grid.addWidget(cell,i//8,i%8)
            self.draw(i)
        box.addLayout(row(button("Cancel",self.reject),button("Use pattern",self.accept,"main")))

    def draw(self,i):
        j = int(self.tile[i])
        self.cells[i].setStyleSheet("QPushButton{padding:0;border-radius:4px;background:"+PALETTE[j]+
                                   ";border:1px solid #b0bfb5;} QPushButton:focus{border:3px solid #d34418;}")
        self.cells[i].setAccessibleName(f"Row {i//8+1} column {i%8+1}, " +
                                        ("cream","navy","teal","gold")[j])

    def change(self,i):
        self.tile[i] = str((int(self.tile[i])+1)%4)
        self.draw(i)


class Review(W.QDialog):
    def __init__(self, parent, title, tile, body, action, others=()):
        super().__init__(parent)
        self.setWindowTitle("Review this decision")
        self.setMinimumWidth(446)
        box = W.QVBoxLayout(self)
        box.setContentsMargins(24,22,24,24)
        box.setSpacing(14)
        box.addWidget(label(title,"h"))
        box.addLayout(row(swatch(tile,10),swatch(tile,8,4),None))
        if others:
            box.addWidget(label("Previously released here","k"))
            box.addLayout(row(*[swatch(t,6) for t in others],None))
        box.addWidget(label(body))
        cancel = button("Cancel",self.reject)
        box.addLayout(row(cancel,None,button(action,self.accept,"main")))
        cancel.setFocus()


class Studio(W.QMainWindow):
    def __init__(self, path=None):
        super().__init__()
        self.setWindowTitle("Pattern Studio · Open Research")
        self.path = path or home()
        self.db = Store(self.path)
        self.stock = list(LEFT)
        self.resize(990,800)
        self.setMinimumSize(880,580)
        self.boot()

    def boot(self):
        if self.path.exists():
            self.reload()
        elif self.path.parent.exists():
            self.error("Local history is missing. Releases are suspended. Do not start another budget.")
        else:
            self.setup_ui()

    def page(self, title):
        scroll = W.QScrollArea()
        scroll.setWidgetResizable(True)
        container = W.QWidget()
        scroll.setWidget(container)
        self.setCentralWidget(scroll)
        layout = W.QVBoxLayout(container)
        layout.setContentsMargins(32,24,32,24)
        layout.setSpacing(16)
        layout.addLayout(row(label("OPEN RESEARCH    /    16","k"),None,
                             label("Local studio    ·    No account","hint")))
        layout.addWidget(label(title,"title"))
        return layout

    def error(self, message):
        box = self.page("Studio paused")
        box.addWidget(label(message))
        box.addWidget(label("Check your original device and its current record. A stale backup can repeat a release."))
        box.addWidget(button("Check again", self.boot))
        box.addStretch()

    def setup_ui(self):
        box = self.page("Choose what you can afford to share")
        box.addWidget(label("Make three independent patterns for a blue mug. Assume the other person could copy everything you release and send nothing useful."))
        columns = W.QHBoxLayout()
        columns.setSpacing(18)
        box.addLayout(columns)
        left, a = card()
        right, b = card()
        columns.addWidget(left,10)
        columns.addWidget(right,11)
        a.addWidget(label("01    YOUR COLLECTION","k"))
        a.addLayout(row(button("Tide",lambda:self.use(LEFT)),button("Citrus",lambda:self.use(RIGHT)),None))
        self.patternbox = W.QVBoxLayout()
        a.addLayout(self.patternbox)
        a.addWidget(label("Agree on one starter before locking. Try Tide with “give one tile first” on one device and Citrus with both boxes off on the other. Two starters spend both advances on different exchanges.","hint"))
        a.addStretch()
        self.use(self.stock)
        b.addWidget(label("02    YOUR PRIVATE LIMITS","k"))
        b.addWidget(label("Total releases for this studio","h"))
        self.cap = W.QSpinBox()
        self.cap.setRange(0,3)
        self.cap.setValue(2)
        self.cap.setAccessibleName("Maximum total releases")
        b.addLayout(row(self.cap,label("out of three tiles"),None))
        b.addWidget(label("Never refills, even across exchanges. The mug also holds up to three incoming designs in total.","hint"))
        self.lead = W.QCheckBox("I can give one tile first")
        self.last = W.QCheckBox("I can risk the final tile")
        b.addWidget(self.lead)
        b.addWidget(label("Otherwise, receive first. If both people wait, nothing is shared.","hint"))
        b.addWidget(self.last)
        b.addWidget(label("Off by default. With three slots, both people can stop after two each. To finish, the first sender risks their last tile.","hint"))
        def update():
            self.last.setEnabled(self.cap.value()==3 and self.lead.isChecked())
            if not self.last.isEnabled():
                self.last.setChecked(False)
        self.cap.valueChanged.connect(update)
        self.lead.toggled.connect(update)
        update()
        b.addStretch()
        box.addWidget(label("First use only. Losing or replacing the local record breaks these limits. Never use sensitive or exclusive work.","warning"))
        box.addLayout(row(label("Your three designs and limits lock at setup.","hint"),None,
                          button("Create local studio",self.initialise,"main")))
        box.addStretch()

    def use(self, tiles):
        self.stock = list(tiles)
        while self.patternbox.count():
            self.patternbox.takeAt(0).widget().deleteLater()
        for i,t in enumerate(self.stock):
            w = W.QWidget()
            w.setLayout(row(swatch(t),swatch(t,5,3),None,button(f"Edit {i+1}",lambda i=i:self.edit(i))))
            self.patternbox.addWidget(w)

    def edit(self,i):
        dialog = Editor(self.stock[i],self)
        if modal(dialog):
            self.stock[i] = "".join(dialog.tile)
            self.use(self.stock)

    def initialise(self):
        if not self.ask("Lock these three designs and limits?", "Use one studio per person. This action creates your local record. Nothing will be sent."):
            return
        try:
            from exchange import valid
            if len(set(self.stock))!=3 or not all(valid(t) for t in self.stock):
                raise Refused("Pick three different patterns with at least two colours each.")
            self.path.parent.mkdir(mode=0o700,parents=True,exist_ok=False)
            create(self.path,self.stock,self.cap.value(),self.lead.isChecked(),self.last.isChecked())
        except (Refused,OSError,sqlite3.Error) as exc:
            W.QMessageBox.warning(self,"Setup stopped",str(exc))
            if self.path.parent.exists():
                self.boot()
            return
        self.reload("Studio created. No design has left this device.")

    def ask(self, title, text):
        return W.QMessageBox.question(self,title,text,W.QMessageBox.Yes|W.QMessageBox.No,
                                       W.QMessageBox.No) == W.QMessageBox.Yes

    def notice(self, text):
        W.QMessageBox.warning(self, "Check your record", text)

    def reload(self, message=""):
        try:
            s = self.db.snapshot()
            self.dashboard(s, message)
        except (OSError,ValueError,sqlite3.Error,KeyError,TypeError):
            self.error("The current record is unavailable or unreadable. No new release is authorised.")

    def dashboard(self,s,message):
        self.state = s
        a = s["active"]
        used, kept = len(s["sent"]), len(s["kept"])
        waiting = bool(a and a["sent"]-a["kept"] == int(a["first"]))
        total = s["cap"]
        unmatched = s["abandoned"] + (max(0,a["sent"]-a["kept"]) if a else 0)
        reason = ""
        can_send = []
        for i,t in enumerate(s["inventory"]):
            if t not in s["sent"]:
                try:
                    self.db.plan(i)
                    can_send.append(i)
                except Refused as exc:
                    reason = str(exc)
        ended = a and a["kept"] == a["sent"] == 3
        if ended:
            title = "Three patterns kept"
        elif kept==3 and not can_send:
            title = "Your three bands are ready"
        elif a and a["sent"]==a["kept"] and not can_send and not a["first"] and used==total:
            title = "Your releases are complete"
        elif waiting:
            title = "Waiting for a return"
        elif can_send:
            title = "Choose your next pattern"
        elif not a and kept<3:
            title = "Receive a pattern first"
        else:
            title = "Your releases are paused"
        box = self.page(title)
        box.addWidget(label(f"Released {used} of {total}    /    Kept {kept}    /    Unmatched {unmatched} of {int(s['lead'])}    /    Final tile " +
                             ("at risk" if s["risk_last"] else "only after three returns"),"h"))
        if message:
            box.addWidget(label(message,"warning"))
        h = W.QHBoxLayout()
        h.setSpacing(18)
        box.addLayout(h)
        frame, left = card()
        h.addWidget(frame,10)
        frame, right = card()
        h.addWidget(frame,11)
        left.addWidget(label("RECEIVED DESIGNS","k"))
        left.addWidget(picture(s["kept"]))
        left.addWidget(label("Kept patterns fill the mug from top to bottom. Blank bands use a local placeholder.","hint"))
        png = button("Save kept patterns as PNG",self.export_art)
        png.setEnabled(bool(kept))
        left.addWidget(png)
        left.addStretch()
        right.addWidget(label("YOUR THREE PATTERNS","k"))
        for i,t in enumerate(s["inventory"]):
            send = button("Charged" if t in s["sent"] else f"Review tile {i+1}",lambda i=i:self.send(i))
            send.setEnabled(i in can_send)
            right.addLayout(row(swatch(t,7),swatch(t,5,3),None,send))
        info = ("No automatic reply. Open the next file only if it is meant for this exchange." if waiting
                else "Save a single file and pass it on yourself. Its recipient can keep it without replying." if can_send
                else "You can end this exchange and keep the designs." if ended
                else reason or "No more tiles available.")
        if kept==3 and not can_send:
            info = "All three bands are filled. Save your PNG. No further incoming file can be kept."
        elif used==total and (not a or not a["first"]):
            info = "No replies left. Tell them to stop. Accept only an intended gift."
        elif waiting and not a["first"] and used==2:
            info = "If they protect their last tile, stop here. Otherwise review their final file."
        elif not a and not can_send:
            info = "Ask them for the first file. If neither of you can start, leave the exchange here."
        right.addWidget(label(info,"hint"))
        right.addStretch()
        receive = button("Review incoming file",self.receive,"main")
        receive.setEnabled(kept < 3 and (not a or (waiting and not ended)))
        right.addWidget(receive)
        if a and "last" in a:
            right.addWidget(button("Save last release again",self.retry))
        box.addWidget(label("Only send the .mug file you have approved. The app cannot confirm the sender, delivery, originality or fair value.","warning"))
        footer = row(button("Refresh", self.reload),None)
        if a:
            footer.addWidget(button("Stop exchange",self.stop,"stop"))
        box.addLayout(footer)
        box.addStretch()

    def choose_path(self, name, pattern="Pattern file (*.mug)"):
        value = W.QFileDialog.getSaveFileName(self,"Choose a new file",name,pattern,
                                               options=W.QFileDialog.DontConfirmOverwrite)[0]
        if value:
            suffix = Path(name).suffix
            return Path(value if value.lower().endswith(suffix) else value+suffix)

    def review(self,*args):
        return bool(modal(Review(self,*args)))

    def run_action(self, fn):
        try:
            message = fn()
        except (Refused, OSError, sqlite3.Error, ValueError) as exc:
            self.notice(f"{exc}\n\nCheck the recorded totals. A failed file save may still cost a slot.")
            message = "Action interrupted. Check the totals before taking another step."
        self.reload(message or "")

    def send(self,i):
        def action():
            p = self.db.plan(i)
            s = self.state
            if s["rev"] != p.rev:
                raise Refused("Your studio changed. Review again.")
            n = len(s["sent"])+1
            warning = (f"Release {n} of {s['cap']}. They may keep and copy this tile even if nothing comes back. "
                       "Saving charges a slot before writing the file. A failed save can still use the slot.")
            if n==3:
                warning += " This completes your released set. They could leave now."
            if not self.review("Release this exact tile?",p.tile,warning,"Choose file",s["sent"]):
                return
            path = self.choose_path(f"turn-{p.turn+1}.mug")
            if path:
                self.db.release(p,path,consent=True)
                return "Release charged. Pass the file to the other person yourself. Receipt unknown."
        self.run_action(action)

    def receive(self):
        def action():
            name = W.QFileDialog.getOpenFileName(self,"Open one tile","","Pattern file (*.mug)")[0]
            if not name:
                return
            p = self.db.inspect(name)
            s = self.db.snapshot()
            if s["rev"] != p.rev:
                raise Refused("Your studio changed. Review again.")
            gift = len(s["sent"]) >= s["cap"] and not (s["active"] and s["active"]["first"])
            if self.review("No replies left. Is this a gift?" if gift else "Useful on its own?",p.tile,
                "The file contains this pattern. Its source and rights are unknown. Keeping it changes your local record. It sends nothing and does not refill your total.","Keep locally"):
                self.db.keep(p,consent=True)
                return "Kept locally. No reply was sent."
        self.run_action(action)

    def retry(self):
        def action():
            a = self.state["active"]
            turn,tile = a["last"]
            if not self.review("Copy the same file?",tile,
                "Only for the same recipient. A second copy cannot establish delivery and can be forwarded.","Choose file"):
                return
            path = self.choose_path(f"turn-{turn+1}-copy.mug")
            if path:
                self.db.save_again(self.state["rev"],path,consent=True)
                return "Identical file saved. No extra slot charged."
        self.run_action(action)

    def export_art(self):
        def action():
            path = self.choose_path("my-patterns.png","PNG artwork (*.png)")
            if path:
                export_png(path,self.state["kept"])
                return "Saved a local PNG of your kept bands. No outgoing designs included."
        self.run_action(action)

    def stop(self):
        def action():
            if self.ask("End this exchange?", "This blocks new turns and retries. Approved saves can still finish. Copies and charged slots cannot be recalled. Kept designs remain available."):
                self.db.stop(self.state["rev"])
                return "Exchange closed. Your limits and kept designs remain."
        self.run_action(action)


if __name__ == "__main__":
    app = W.QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    window = Studio()
    window.show()
    sys.exit(modal(app))
