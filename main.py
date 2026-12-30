import os
import threading
import requests
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.clock import Clock

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    def ar(text):
        return get_display(arabic_reshaper.reshape(text))
except ImportError:
    def ar(text):
        return text

FONT_NAME = "Cairo.ttf" if os.path.exists("Cairo.ttf") else "Roboto"


class MainMenu(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)

        self.status_label = Label(
            text=ar("مرحباً بك في نظامك المتكامل"),
            font_name=FONT_NAME,
            font_size='20sp',
            size_hint_y=None,
            height=50
        )
        layout.add_widget(self.status_label)

        btns = [
            ("رفع أثقال وجري", "workout_screen"),
            ("التغذية والتعافي", "nutrition_screen"),
            ("مواقيت الصلاة", "prayer_screen"),
            ("نظام النوم", "sleep_screen"),
        ]

        for text, screen_name in btns:
            btn = Button(
                text=ar(text),
                font_name=FONT_NAME,
                size_hint_y=None,
                height=60
            )
            btn.bind(on_press=lambda _, s=screen_name: self.change_screen(s))
            layout.add_widget(btn)

        self.add_widget(layout)

    def change_screen(self, screen_name):
        self.manager.current = screen_name


class InfoScreen(Screen):
    def __init__(self, title, body, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical', padding=10, spacing=10)

        content = Label(
            text=ar(f"{title}\n\n{body}"),
            font_name=FONT_NAME,
            halign='right',
            valign='top',
            text_size=(380, None),
            size_hint_y=None
        )
        content.bind(texture_size=lambda inst, val: setattr(inst, 'height', val[1] + 20))

        scroll = ScrollView()
        scroll.add_widget(content)
        layout.add_widget(scroll)

        back_btn = Button(text=ar("عودة"), font_name=FONT_NAME, size_hint_y=None, height=50)
        back_btn.bind(on_press=lambda _: setattr(self.manager, 'current', 'main'))
        layout.add_widget(back_btn)

        self.add_widget(layout)


class WorkoutScreen(InfoScreen):
    def __init__(self, **kwargs):
        body = (
            "[قبل التمرين]\n"
            "1. إحماء ديناميكي 10 دقائق\n"
            "2. شرب 500 مل ماء\n"
            "3. قهوة سوداء (اختياري)\n\n"
            "[التمارين - قوة وجري]\n"
            "• صدر/ظهر: 4 مجموعات x 12 تكرار\n"
            "• أرجل: 4 مجموعات x 15 تكرار\n"
            "• جري: 5 كم (سرعة متوسطة)\n\n"
            "[بعد التمرين]\n"
            "1. إطالات ثابتة (Stretching)\n"
            "2. وجبة بروتين وكربوهيدرات\n"
            "3. حمام بارد للتعافي"
        )
        super().__init__(title="🏋️ رفع أثقال وجري", body=body, **kwargs)


class NutritionScreen(InfoScreen):
    def __init__(self, **kwargs):
        body = (
            "• بروتين يومي: 1.6 - 2 غ/كغ\n"
            "• ماء: 2.5 - 3.5 لتر\n"
            "• إلكتروليتات بعد الجري الطويل"
        )
        super().__init__(title="🥗 التغذية والتعافي", body=body, **kwargs)


class SleepScreen(InfoScreen):
    def __init__(self, **kwargs):
        body = (
            "• هدف النوم: 7 - 9 ساعات\n"
            "• إيقاف الشاشات قبل النوم بـ 60 دقيقة\n"
            "• غرفة باردة ومظلمة"
        )
        super().__init__(title="💤 نظام النوم", body=body, **kwargs)


class PrayerScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.loaded = False
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)

        self.label = Label(
            text=ar("جاري جلب المواقيت..."),
            font_name=FONT_NAME,
            halign='right'
        )
        layout.add_widget(self.label)

        refresh_btn = Button(text=ar("تحديث"), font_name=FONT_NAME, size_hint_y=None, height=50)
        refresh_btn.bind(on_press=lambda _: self.start_fetch())
        layout.add_widget(refresh_btn)

        back_btn = Button(text=ar("عودة"), font_name=FONT_NAME, size_hint_y=None, height=50)
        back_btn.bind(on_press=lambda _: setattr(self.manager, 'current', 'main'))
        layout.add_widget(back_btn)

        self.add_widget(layout)

    def on_enter(self):
        if not self.loaded:
            self.start_fetch()

    def start_fetch(self):
        self.label.text = ar("جاري جلب المواقيت...")
        threading.Thread(target=self._fetch_worker, daemon=True).start()

    def _fetch_worker(self):
        try:
            url = "https://api.aladhan.com/v1/timingsByCity?city=Mecca&country=Saudi%20Arabia&method=4"
            res = requests.get(url, timeout=10)
            res.raise_for_status()
            timings = res.json()["data"]["timings"]

            text = (
                f"مواقيت الصلاة (مكة المكرمة)\n\n"
                f"الفجر: {timings['Fajr']}\n"
                f"الشروق: {timings['Sunrise']}\n"
                f"الظهر: {timings['Dhuhr']}\n"
                f"العصر: {timings['Asr']}\n"
                f"المغرب: {timings['Maghrib']}\n"
                f"العشاء: {timings['Isha']}"
            )
            self.loaded = True
            Clock.schedule_once(lambda _: setattr(self.label, 'text', ar(text)))
        except Exception as e:
            Clock.schedule_once(lambda _: setattr(self.label, 'text', ar(f"تعذر الجلب: {e}")))


class RoutineApp(App):
    def build(self):
        sm = ScreenManager()
        sm.add_widget(MainMenu(name='main'))
        sm.add_widget(WorkoutScreen(name='workout_screen'))
        sm.add_widget(NutritionScreen(name='nutrition_screen'))
        sm.add_widget(PrayerScreen(name='prayer_screen'))
        sm.add_widget(SleepScreen(name='sleep_screen'))
        return sm


if __name__ == "__main__":
    RoutineApp().run()
