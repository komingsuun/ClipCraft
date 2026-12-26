STYLESHEET = """
QToolButton#submenuBtn {
    background-color: transparent;
    color: #cbd5e1;
    border: none;
    border-radius: 6px;
    text-align: left;
    padding: 6px 10px;
}

QToolButton#submenuBtn:hover {
    background-color: #334155;
    color: #ffffff;
}

QToolButton#submenuBtn:checked {
    background-color: #0e7490;
    color: #ffffff;
}

/* ===== Panel / Sidebar container ===== */
QWidget#sideBar, QFrame#sideBar {
    background-color: #1e293b;
    border-right: 1px solid #14202b;
}


/* ===== Sidebar Button - Flat Dark Theme ===== */
QToolButton {
    background-color: #192c33;
    border: 1px solid #192c33;
    border-radius: 8px;
    padding: 5px;
    color: #f1f5f9;
    font-size: 10px;
    min-width: 58px;
    max-width: 58px;
    min-height: 58px;
    max-height: 58px;
}

/* Hover */
QToolButton:hover {
    background-color: #143b53;
    border: 1px solid #transparent;
    color: #ffffff;
}

/* Pressed */
QToolButton:pressed {
    background-color: #091726;
    border: 1px solid #192c43;
    padding-top: 12px;
}

/* Checked */
QToolButton:checked {
    background-color: #243f53;
    border-right: 2px solid #192c43;
    border-bottom: 2px solid #192c43;
    color: #ffffff;
}

/* Checked Hover */
QToolButton:checked:hover {
    background-color: #1b5c89;
    border: 1px solid #1b5c89;
}

/* Checked Pressed */
QToolButton:checked:pressed {
    background-color: #123c5d;
    border: 1px solid #0284c7;
    padding-top: 12px;
}

/* Disabled */
QToolButton:disabled {
    background-color: #202c3b;
    border: 1px solid #273b50;
    color: #64748b;
}



/* ===== Elemen lain di dalam area #1e293b ===== */

/* Label / judul section */
QLabel#sideSectionLabel {
    color: #94a3b8;
    font-size: 11px;
    font-weight: bold;
    padding: 6px 8px;
}

/* Separator horizontal */
QFrame#sideSeparator {
    background-color: #2b3a4d;
    max-height: 1px;
    min-height: 1px;
    border: none;
}

/* List / menu di dalam sidebar */
QListView#sideList, QListWidget#sideList {
    background-color: #1e293b;
    border: none;
    color: #e2e8f0;
    outline: none;
}
QListView#sideList::item, QListWidget#sideList::item {
    padding: 6px 8px;
    border-radius: 6px;
}
QListView#sideList::item:hover, QListWidget#sideList::item:hover {
    background-color: #2b3a4d;
}
QListView#sideList::item:selected, QListWidget#sideList::item:selected {
    background-color: #3f7fb0;
    color: #ffffff;
}

/* Scrollbar gelap yang senada */
QScrollBar:vertical {
    background: #1e293b;
    width: 10px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: #334155;
    border-radius: 5px;
    min-height: 24px;
}
QScrollBar::handle:vertical:hover {
    background: #475569;
}
QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {
    height: 0;
}
QScrollBar::add-page:vertical,
QScrollBar::sub-page:vertical {
    background: none;
}

/* ---- Base: QMainWindow transparan, JANGAN beri background solid ---- */
QMainWindow {
    background: transparent;
    color: #e2e8f0;
    font-family: 'Segoe UI', 'Inter', sans-serif;
    font-size: 13px;
}

/* Semua widget mewarisi warna teks & font, TANPA background */
QWidget {
    color: #e2e8f0;
    font-family: 'Segoe UI', 'Inter', sans-serif;
    font-size: 13px;
}

/* ---- Root frame: wajah window rounded ---- */
QFrame#titleBarFrame {
                background-color: rgba(15, 23, 42, 64);
                border: none;
            }

QFrame#mainFrame {
                background-color: rgba(15, 23, 42, 64);
                border: none;
            }            

QLabel#header { font-size: 24px; font-weight: 700; color: #38bdf8; }
QLabel#subtitle { color: #94a3b8; margin-bottom: 6px; }
QLabel#fieldLabel { color: #cbd5e1; font-weight: 600; margin-top: 4px; }
QLabel#statusLabel { font-weight: 600; color: #38bdf8; }
QLabel#detailLabel { color: #94a3b8; font-size: 12px; }

QLineEdit, QTextEdit, QComboBox {
    background-color: #1e293b;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 8px 10px;
    color: #e2e8f0;
    selection-background-color: #0ea5e9;
}
/* ===== Kotak QComboBox ===== */
QComboBox {
    background-color: #273449;
    color: #e2e8f0;
    border: 1px solid #334155;
    border-radius: 4px;
    padding: 4px 20px 4px 8px;   /* ruang kanan untuk panah */
    min-width: 6em;
}

QComboBox:hover {
    border: 1px solid #475569;
    background-color: #2d3b52;
}

QComboBox:focus {
    border: 1px solid #3b82f6;
}

QComboBox:disabled {
    background-color: #1a2333;
    color: #64748b;
    border: 1px solid #263244;
}

/* ===== Tombol dropdown ===== */
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 20px;
    border-left: 1px solid #334155;
    background-color: #2d3b52;
    border-top-right-radius: 4px;
    border-bottom-right-radius: 4px;
}

QComboBox::drop-down:hover {
    background-color: #364660;
}

/* ===== Panah dropdown ===== */
QComboBox::down-arrow {
    /* pakai gambar sendiri, atau biarkan default dengan warna terang */
    image: url(assets/down_arrow.svg);
    width: 10px;
    height: 10px;
}

QComboBox::down-arrow:disabled {
    image: url(assets/down_arrow.svg);
}

/* ===== Teks placeholder (saat editable) ===== */
QComboBox[editable="true"] {
    placeholder-text-color: #64748b;
}

/* ===== Daftar dropdown (popup item) ===== */
QComboBox QAbstractItemView {
    background-color: #1e293b;
    color: #e2e8f0;
    border: 1px solid #334155;
    border-radius: 34px;
    selection-background-color: #3b82f6;  /* item terpilih */
    selection-color: #ffffff;
    outline: none;                         /* hilangkan dotted focus */
    padding: 2px;
}

/* ===== Item di dalam daftar dropdown ===== */
QComboBox QAbstractItemView::item {
    background-color: #1e293b;
    color: #e2e8f0;
    border: 1px solid #334155;
    border-radius: 8px;
    selection-background-color: #3b82f6;
    selection-color: #ffffff;
    outline: none;
    padding: 4px;
}

QComboBox QAbstractItemView::item:hover {
    background-color: #3d3d3d;
}

QComboBox QAbstractItemView::item:selected {
    background-color: #4a90d9;
    color: #ffffff;
}

/* ===== Scrollbar vertikal di popup (opsional, biar konsisten dark) ===== */
QComboBox QAbstractItemView QScrollBar:vertical {
    background: #2b2b2b;
    width: 10px;
    margin: 0;
    border: none;
}

QComboBox QAbstractItemView QScrollBar::handle:vertical {
    background: #555555;
    min-height: 20px;
    border-radius: 5px;
}

QComboBox QAbstractItemView QScrollBar::handle:vertical:hover {
    background: #6a6a6a;
}

QComboBox QAbstractItemView QScrollBar::add-line:vertical,
QComboBox QAbstractItemView QScrollBar::sub-line:vertical {
    height: 0;
}

QComboBox QAbstractItemView QScrollBar::add-page:vertical,
QComboBox QAbstractItemView QScrollBar::sub-page:vertical {
    background: none;
}


/* ===== QSpinBox / QDoubleSpinBox ===== */
QSpinBox, QDoubleSpinBox {
    background-color: #1e293b;
    color: #e2e8f0;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 4px 6px;
    padding-right: 24px;
    selection-background-color: #3b82f6;
    selection-color: #ffffff;
    min-height: 20px;
}

/* Hover / Focus */
QSpinBox:hover, QDoubleSpinBox:hover {
    border-color: #475569;
}

QSpinBox:focus, QDoubleSpinBox:focus {
    border-color: #3b82f6;
}

/* Disabled */
QSpinBox:disabled, QDoubleSpinBox:disabled {
    background-color: #0f172a;
    color: #64748b;
    border-color: #1e293b;
}

/* ===== Up / Down Buttons ===== */
QSpinBox::up-button, QDoubleSpinBox::up-button {
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 20px;
    background-color: #334155;
    border-left: 1px solid #475569;
    border-top-right-radius: 7px;
}

QSpinBox::down-button, QDoubleSpinBox::down-button {
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    width: 20px;
    background-color: #334155;
    border-left: 1px solid #475569;
    border-bottom-right-radius: 7px;
}

/* Button Hover */
QSpinBox::up-button:hover,
QDoubleSpinBox::up-button:hover,
QSpinBox::down-button:hover,
QDoubleSpinBox::down-button:hover {
    background-color: #3b82f6;
}

/* Button Pressed */
QSpinBox::up-button:pressed,
QDoubleSpinBox::up-button:pressed,
QSpinBox::down-button:pressed,
QDoubleSpinBox::down-button:pressed {
    background-color: #2563eb;
}

/* ===== Arrow Icons ===== */
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {
    image: url(assets/up_arrow.svg);
    width: 10px;
    height: 8px;
}

QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {
    image: url(assets/down_arrow.svg);
    width: 10px;
    height: 6px;
}

/* Arrow Disabled */
QSpinBox::up-arrow:disabled,
QDoubleSpinBox::up-arrow:disabled,
QSpinBox::down-arrow:disabled,
QDoubleSpinBox::down-arrow:disabled {
    opacity: 0.5;
}


QLineEdit:focus, QComboBox:focus { border: 1px solid #38bdf8; }

QPushButton {
    background-color: #1e293b;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 8px 16px;
    color: #e2e8f0;
    font-weight: 600;
}
QPushButton:hover { background-color: #273449; border-color: #38bdf8; }
QPushButton:disabled { color: #64748b; background-color: #172033; border-color: #1e293b; }

QProgressBar {
    background-color: #1e293b;
    border: 1px solid #334155;
    border-radius: 8px;
    height: 22px;
    text-align: center;
    color: #e2e8f0;
    font-weight: 600;
}
QProgressBar::chunk {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #0ea5e9, stop:1 #22d3ee);
    border-radius: 6px;
}
QFrame#progressFrame {
    background-color: #1e293b;
    border: 1px solid #334155;
    border-radius: 10px;
}

QCheckBox { color: #cbd5e1; spacing: 8px; }
QCheckBox::indicator {
    width: 16px; height: 16px; border-radius: 4px;
    border: 1px solid #475569; background-color: #1e293b;
}
QCheckBox::indicator:checked { background-color: #0ea5e9; border-color: #0ea5e9; }

/* ---- Sidebar ---- */
QWidget#sidebar {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
}
QLabel#brand { color: #38bdf8; font-size: 20px; font-weight: 700; padding: 12px 8px; }
QPushButton#navBtn {
    text-align: left; padding: 10px 14px; border: 1px solid transparent;
    border-radius: 8px; background-color: transparent; color: #cbd5e1;
}
QPushButton#navBtn:hover { background-color: #1e293b; color: #e2e8f0; }
QPushButton#navBtn:checked {
    background-color: #0ea5e9; color: #0f172a; font-weight: 800;
}

/* ---- Pages area: ikut rounded kanan bawah ---- */
QStackedWidget {
    background-color: transparent;
    border: 1px solid transparent;
    margin-left: 5px;
}

/* ---- Custom Title Bar ---- */
QLabel#titleBarText {
    color: #cbd5e1;
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.5px;
    padding-left: 4px;
}
QLabel#titleBarIcon {
    padding-left: 12px;
    padding-right: 6px;
}

QPushButton#media_play {
    background-color: transparent;
    border: px solid transparent;
    background-image: url(assets/btn_media.svg);
    background-position: center;
    background-repeat: no-repeat;
    border-radius: 8px;
    color: white;
    font-size: 14px;
    font-weight: 500;
    padding: 15px;
    min-width: 100px;
    max-width: 100px;
    min-height: 100px;
    max-height: 100px;
}
QPushButton#media_play:hover {
    background-image: url(assets/btn_mediaHover.svg);
    background-position: center;
    background-repeat: no-repeat;
    background-color: transparent;
    color: black; 
}
QPushButton#media_play:disabled {
    background-image: url(assets/btn_mediaDisbld.svg);
    background-position: center;
    background-repeat: no-repeat;
    background-color: transparent;
    color: black; 
}
QPushButton#media_play:pressed {
    background-image: url(assets/btn_mediaPressed.svg);
    background-position: center;
    background-repeat: no-repeat;
    background-color: transparent;
    color: black; 
}

QPushButton#primaryBtn {
    background-color: transparent;
    border: px solid transparent;
    background-image: url(assets/btn_primary.svg);
    background-position: center;
    background-repeat: no-repeat;
    border-radius: 8px;
    color: white;
    font-size: 14px;
    font-weight: 700;
    padding: 15px;
    min-width: 130px;
    max-width: 130px;
    min-height: 50px;
    max-height: 50px;
}
QPushButton#primaryBtn:hover {
    background-image: url(assets/btn_Hover.svg);
    background-position: center;
    background-repeat: no-repeat;
    background-color: transparent; 
    color: black;
}
QPushButton#primaryBtn:disabled {
    background-image: url(assets/btn_disbld.svg);
    background-position: center;
    background-repeat: no-repeat;
    background-color: transparent;
    color: black; 
}

QPushButton#dangerBtn {
    background-color: transparent;
    border: px solid transparent;
    background-image: url(assets/btn_danger.svg);
    background-position: center;
    background-repeat: no-repeat;
    border-radius: 8px;
    color: white;
    font-size: 14px;
    font-weight: 500;
    padding: 15px;
    min-width: 130px;
    max-width: 130px;
    min-height: 50px;
    max-height: 50px;
}
QPushButton#dangerBtn:hover {
    background-image: url(assets/btn_Hover.svg);
    background-position: center;
    background-repeat: no-repeat;
    background-color: transparent;
    color: black; 
}
QPushButton#dangerBtn:disabled {
    background-image: url(assets/btn_disbld.svg);
    background-position: center;
    background-repeat: no-repeat;
    background-color: transparent;
    color: black; 
}

QPushButton#gnrlBtn {
    background-color: transparent;
    border: transparent;
    background-image: url(assets/btn_gnrl.svg);
    background-position: center;
    background-repeat: no-repeat;
    border-radius: 8px;
    color: white;
    font-size: 14px;
    font-weight: 500;
    padding: 15px;
    min-width: 130px;
    max-width: 130px;
    min-height: 40px;
    max-height: 40px;
}
QPushButton#gnrlBtn:hover {
    background-image: url(assets/btn_Hover.svg);
    background-position: center;
    background-repeat: no-repeat;
    background-color: transparent;
    color: black; 
}
QPushButton#gnrlBtn:disabled {
    background-image: url(assets/btn_disbld.svg);
    background-position: center;
    background-repeat: no-repeat;
    background-color: transparent;
    color: black; 
}

QPushButton#cleanLogBtn {
    background-color: transparent;
    border: px solid transparent;
    background-image: url(assets/btn_cleanLogBtn.svg);
    background-position: center;
    background-repeat: no-repeat;
    border-radius: 8px;
    color: white;
    font-size: 14px;
    font-weight: 500;;
    font-size: 14px;;
    font-size: 14px;
    font-weight: 700;
    padding: 15px;
    min-width: 130px;
    max-width: 130px;
    min-height: 50px;
    max-height: 50px;
}
QPushButton#cleanLogBtn:hover {
    background-image: url(assets/btn_Hover.svg);
    background-position: center;
    background-repeat: no-repeat;
    background-color: transparent;
    color: black; 
}
QPushButton#cleanLogBtn:disabled {
    background-image: url(assets/btn_disbld.svg);
    background-position: center;
    background-repeat: no-repeat;
    background-color: transparent;
    color: black; 
}

/* ---- Scroll area: viewport & isinya transparan ---- */
QScrollArea {
    background: transparent;
    border: none;
}
QScrollArea > QWidget > QWidget {
    background: transparent;
}
QScrollArea > QWidget > QScrollBar {
    background: #0b1220;
}

/* ---- Group box: sesuaikan dengan tema gelap ---- */
QGroupBox {
    background-color: #0b1220;
    border: 1px solid #1e293b;
    border-radius: 10px;
    margin-top: 12px;
    padding: 12px 10px 10px 10px;
    font-weight: 700;
    color: #cbd5e1;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 6px;
    color: #38bdf8;
    background-color: #0f172a;
}

/* ---- Widget pembungkus di dalam page ---- */
QWidget#settingsPage {
    background: rgba(10,10,40,0.5);
}
"""
