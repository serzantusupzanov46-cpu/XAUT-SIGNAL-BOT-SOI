"""
XAUT/USDT Signal Bot - Kivy мобильді интерфейс.
Тек СИГНАЛ береді, нақты сауда жасамайды.
"""
import threading
import traceback
from datetime import datetime

from kivy.app import App
from kivy.clock import Clock, mainthread
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

import config
import signal_engine


class RootWidget(BoxLayout):
    pass


class XautSignalApp(App):
    def build(self):
        self.title = "XAUT/USDT Signal Bot"
        root = BoxLayout(orientation="vertical", padding=10, spacing=8)

        self.status_label = Label(
            text="Дайын. 'Сканерлеу' батырмасын басыңыз.",
            size_hint_y=None, height=60
        )
        root.add_widget(self.status_label)

        btn_row = BoxLayout(size_hint_y=None, height=50, spacing=8)
        self.scan_btn = Button(text="🔍 Сканерлеу (Scan Now)")
        self.scan_btn.bind(on_press=self.on_scan_pressed)
        self.auto_btn = Button(text="▶ Авто-сканерлеуді қосу")
        self.auto_btn.bind(on_press=self.on_toggle_auto)
        btn_row.add_widget(self.scan_btn)
        btn_row.add_widget(self.auto_btn)
        root.add_widget(btn_row)

        scroll = ScrollView()
        self.log_label = Label(
            text="", size_hint_y=None, halign="left", valign="top",
            text_size=(None, None)
        )
        self.log_label.bind(texture_size=self._update_log_height)
        scroll.add_widget(self.log_label)
        root.add_widget(scroll)

        self._auto_event = None
        self.log_text = ""
        return root

    def _update_log_height(self, instance, size):
        instance.height = size[1]
        instance.text_size = (instance.parent.width if instance.parent else 400, None)

    def _append_log(self, text):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text = f"[{timestamp}] {text}\n\n" + self.log_text
        self.log_label.text = self.log_text

    def on_scan_pressed(self, instance):
        self.status_label.text = "Деректер жүктелуде..."
        threading.Thread(target=self._run_scan, daemon=True).start()

    def _run_scan(self):
        try:
            sig = signal_engine.generate_signal()
            msg = signal_engine.format_signal_message(sig)
            self._on_scan_done(msg, sig)
        except Exception as e:
            self._on_scan_error(f"Қате: {e}\n{traceback.format_exc()}")

    @mainthread
    def _on_scan_done(self, msg, sig):
        self.status_label.text = f"Соңғы сигнал: {sig['direction']} ({sig['confidence_pct']}%)"
        self._append_log(msg)

    @mainthread
    def _on_scan_error(self, err):
        self.status_label.text = "Қате шықты"
        self._append_log(err)

    def on_toggle_auto(self, instance):
        if self._auto_event is None:
            self._auto_event = Clock.schedule_interval(
                lambda dt: self.on_scan_pressed(None), config.AUTO_SCAN_INTERVAL_SEC
            )
            self.auto_btn.text = "⏸ Авто-сканерлеуді тоқтату"
            self._append_log(
                f"Авто-сканерлеу қосылды (әр {config.AUTO_SCAN_INTERVAL_SEC} сек)."
            )
        else:
            self._auto_event.cancel()
            self._auto_event = None
            self.auto_btn.text = "▶ Авто-сканерлеуді қосу"
            self._append_log("Авто-сканерлеу тоқтатылды.")


if __name__ == "__main__":
    XautSignalApp().run()
