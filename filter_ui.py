from PySide6.QtWidgets import (QDialog,QCalendarWidget,QDateEdit,QVBoxLayout,QHBoxLayout,
    QPushButton,QLabel,QButtonGroup,QComboBox,QSpinBox,QAbstractSpinBox)
from PySide6.QtCore import QDate,QLocale,Qt

STYLE="""
QPushButton, QComboBox, QSpinBox, QDateEdit, QToolBar QToolButton {
 background:#243143; border:1px solid #42546c; border-radius:6px; padding:5px 9px; min-height:20px;
}
QLineEdit {border-radius:5px; padding:7px;}
QComboBox {padding-right:23px;}
QComboBox QAbstractItemView {background:#202a38;selection-background-color:#2467a1;outline:none;}
QComboBox QAbstractItemView::item {min-height:28px;}
QPushButton:hover,QToolBar QToolButton:hover,QComboBox:hover,QDateEdit:hover,QSpinBox:hover {background:#304661;border-color:#759cc6;}
QPushButton:focus,QComboBox:focus,QSpinBox:focus,QDateEdit:focus,QLineEdit:focus,QToolBar QToolButton:focus {border:1px solid #77caff;}
QPushButton:checked,QPushButton#primary,QToolButton#primary:enabled {background:#1465b1;color:white;border:1px solid #3986d4;font-weight:600;}
QPushButton#primary:hover,QToolButton#primary:hover:enabled {background:#207bcc;}
QToolButton#stop:enabled {background:#862e40;border-color:#d4576b;}
QPushButton:disabled,QToolBar QToolButton:disabled {background:#1b222e;color:#8390a2;border-color:#303c4d;}
QToolBar {spacing:5px;padding:3px 0;border:none;}
QToolBar::separator {background:#42546c;width:1px;margin:6px 3px;}
QCalendarWidget QAbstractItemView {selection-background-color:#1674c8;selection-color:white;alternate-background-color:#28384b;}
QCalendarWidget QWidget#qt_calendar_navigationbar,QCalendarWidget QToolButton {background:#243143;color:white;padding:5px;}
QCalendarWidget QToolButton:hover {background:#365372;}
QToolTip {color:white;background:#2c405b;border:1px solid #547297;padding:5px;}
"""

def bounds(period):
    return tuple(d.startOfDay().toMSecsSinceEpoch()*1000000 for d in (period[0],period[1].addDays(1)))

class Dates(QDialog):
    def __init__(self,parent,period,tr):
        super().__init__(parent)
        self.setWindowTitle(tr("Date de modification"))
        today=QDate.currentDate()
        first,last=period or (today,today)
        layout=QVBoxLayout(self)
        layout.setContentsMargins(16,16,16,16)
        layout.setSpacing(12)
        top=QHBoxLayout()
        layout.addLayout(top)
        for label,start,end in [("Aujourd’hui",today,today),("Hier",today.addDays(-1),today.addDays(-1)),("7 jours",today.addDays(-6),today),("30 jours",today.addDays(-29),today),("Ce mois",QDate(today.year(),today.month(),1),today)]:
            b=QPushButton(tr(label))
            b.clicked.connect(lambda _,a=start,z=end:self.finish((a,z)))
            top.addWidget(b)
        row=QHBoxLayout()
        layout.addLayout(row)
        self.edits=[]
        self.group=QButtonGroup(self)
        for i,(label,date) in enumerate([("Du",first),("Au",last)]):
            b=QPushButton(tr(label))
            b.setCheckable(True)
            self.group.addButton(b,i)
            row.addWidget(b)
            edit=QDateEdit(date)
            edit.setDisplayFormat("dd/MM/yyyy")
            edit.setDateRange(QDate(1700,1,1),QDate(2261,12,31))
            edit.setButtonSymbols(QAbstractSpinBox.NoButtons)
            self.edits.append(edit)
            row.addWidget(edit,1)
        self.cal=QCalendarWidget()
        self.cal.setDateRange(QDate(1700,1,1),QDate(2261,12,31))
        self.cal.setLocale(QLocale("fr_FR" if tr("Hier")=="Hier" else "en_GB"))
        self.cal.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
        self.cal.setMinimumSize(420,265)
        layout.addWidget(self.cal)
        footer=QHBoxLayout()
        layout.addLayout(footer)
        for label,fn in [("Toutes dates",lambda:self.finish(None)),("Annuler",self.reject),("Appliquer",lambda:self.finish(tuple(e.date() for e in self.edits)))]:
            b=QPushButton(tr(label))
            b.clicked.connect(fn)
            footer.addWidget(b)
            if label=="Toutes dates":footer.addStretch()
        b.setObjectName("primary")
        b.setDefault(True)
        self.group.button(0).setChecked(True)
        self.cal.setSelectedDate(first)
        self.group.idClicked.connect(lambda i:self.cal.setSelectedDate(self.edits[i].date()))
        self.cal.clicked.connect(self.pick)
        for i,edit in enumerate(self.edits):
            edit.dateChanged.connect(lambda d,i=i:self.changed(i,d))
    def changed(self,i,d):
        self.cal.setSelectedDate(d)
        if self.edits[0].date()>self.edits[1].date():self.edits[1-i].setDate(d)
    def pick(self,d):
        i=self.group.checkedId()
        self.edits[i].setDate(d)
        if i==0:
            self.edits[1].setDate(d)
            self.group.button(1).setChecked(True)
    def finish(self,period):
        self.period=period
        self.accept()

def filters(w,layout,tr,icon):
    row=QHBoxLayout()
    row.setSpacing(8)
    layout.addLayout(row)
    row.addWidget(w.cat,1)
    w.minimum,w.unit=size_controls(row,tr)
    w.unit.currentIndexChanged.connect(lambda _:w.debounce.start(150))
    w.period=None
    dates=QPushButton(icon("calendar"),tr("Toutes dates"))
    dates.setToolTip(tr("Date de modification"))
    row.addWidget(dates,2)
    def set_dates(period):
        w.period=period
        text=tr("Toutes dates")
        if period:
            a,b=[d.toString("dd/MM/yyyy") for d in period]
            text=a if a==b else a+"  –  "+b
        dates.setText(text)
        dates.setObjectName("primary" if period else "")
        dates.style().polish(dates)
        w.debounce.start(100)
    def open_dates():
        d=Dates(w,w.period,tr)
        if d.exec():set_dates(d.period)
        d.deleteLater()
    dates.clicked.connect(open_dates)
    w.auto=QComboBox()
    w.auto.addItem(tr("Auto : désactivé"),0)
    for n in (15,30,60,120,240):w.auto.addItem("Auto · "+str(n)+" min",n)
    w.auto.setToolTip(tr("Indexation automatique"))
    row.addWidget(w.auto,1)
    reset=QPushButton(icon("reset"),tr("Réinitialiser"))
    reset.setToolTip(tr("Effacer les critères de recherche"))
    def clear():
        w.q.clear()
        w.ext.clear()
        w.body.setChecked(False)
        w.cat.setCurrentIndex(0)
        w.minimum.clear()
        w.unit.setCurrentIndex(2)
        set_dates(None)
    reset.clicked.connect(clear)
    row.addWidget(reset)

def size_controls(row,tr):
    from PySide6.QtWidgets import QLineEdit
    from PySide6.QtCore import QRegularExpression
    from PySide6.QtGui import QRegularExpressionValidator
    value=QLineEdit()
    value.setPlaceholderText(tr("Toutes tailles"))
    value.setClearButtonEnabled(True)
    value.setValidator(QRegularExpressionValidator(QRegularExpression("[0-9]{1,19}([.,][0-9]{0,6})?"),value))
    units=QComboBox()
    for i,label in enumerate(("Octets","Ko","Mo","Go","To")):
        units.addItem(tr(label),1000**i)
    units.setCurrentIndex(2)
    for widget in (units,value):
        widget.setToolTip(tr("Taille minimale (1 Ko = 1 000 octets)"))
    row.addWidget(QLabel(tr("Taille min.")))
    row.addWidget(value,1)
    row.addWidget(units)
    return value,units

def byte_limit(value,units):
    from decimal import Decimal, ROUND_CEILING
    n=Decimal(value.text().replace(",",".") or "0")*units.currentData()
    return int(n.to_integral_value(rounding=ROUND_CEILING))
