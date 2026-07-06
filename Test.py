import customtkinter as ctk
from tkinter import messagebox, simpledialog
import time
import datetime
import sys
import threading
import io

# Инициализация глобального стейта задач
tasks = []

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class CustomStdout(io.StringIO):
    """Класс-перехватчик потока вывода (stdout) для логов UI"""

    def __init__(self, callback):
        super().__init__()
        self.callback = callback

    def write(self, string):
        self.callback(string)
        return len(string)


class TodoApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Менеджер задач & Python IDE v3.6")
        self.geometry("1400x700")
        self.resizable(False, False)

        # =====================================================================
        # ЛЕВАЯ ПАНЕЛЬ: ТАСК-МЕНЕДЖЕР
        # =====================================================================
        self.todo_frame = ctk.CTkFrame(self, fg_color="#1E1E1E", corner_radius=15, width=650, height=640)
        self.todo_frame.place(x=20, y=30)
        self.todo_frame.pack_propagate(False)

        self.top_bar = ctk.CTkFrame(self.todo_frame, fg_color="transparent")
        self.top_bar.pack(fill="x", padx=25, pady=(20, 10))

        self.title_label = ctk.CTkLabel(
            self.top_bar, text="📋 МОИ ЗАДАЧИ", font=ctk.CTkFont(size=20, weight="bold")
        )
        self.title_label.pack(side="left")

        self.clock_label = ctk.CTkLabel(
            self.top_bar, text="00:00:00", font=ctk.CTkFont(size=16, weight="bold"), text_color="#3B8ED0"
        )
        self.clock_label.pack(side="right")
        self.update_clock()

        self.entry_frame = ctk.CTkFrame(self.todo_frame, fg_color="transparent")
        self.entry_frame.pack(fill="x", padx=25, pady=10)

        self.task_entry = ctk.CTkEntry(
            self.entry_frame, placeholder_text="Что нужно сделать?", font=ctk.CTkFont(size=14), height=40
        )
        self.task_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.add_button = ctk.CTkButton(
            self.entry_frame, text="Добавить", command=self.add_task,
            font=ctk.CTkFont(size=14, weight="bold"), height=40, width=100
        )
        self.add_button.pack(side="right")

        self.scrollable_frame = ctk.CTkScrollableFrame(
            self.todo_frame, label_text="Список текущих задач:", label_font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#141414"
        )
        self.scrollable_frame.pack(fill="both", expand=True, padx=25, pady=(10, 20))

        # =====================================================================
        # ПРАВАЯ ПАНЕЛЬ: PYTHON IDE
        # =====================================================================
        self.ide_frame = ctk.CTkFrame(self, fg_color="#1E1E1E", corner_radius=15, width=680, height=640)
        self.ide_frame.place(x=690, y=30)
        self.ide_frame.pack_propagate(False)

        self.ide_bar = ctk.CTkFrame(self.ide_frame, fg_color="transparent")
        self.ide_bar.pack(fill="x", padx=25, pady=(20, 10))

        self.ide_label = ctk.CTkLabel(
            self.ide_bar, text="💻 ВСТРОЕННЫЙ ИНТЕРПРЕТАТОР", font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#2ECC71"
        )
        self.ide_label.pack(side="left")

        # Кнопка документации со стильным hover-эффектом
        self.info_button = ctk.CTkButton(
            self.ide_bar, text="📄 Info", width=65, height=28,
            fg_color="#2A3F34", text_color="#2ECC71", hover_color="#27AE60",
            font=ctk.CTkFont(size=13, weight="bold"), corner_radius=6, command=self.show_console_info
        )
        self.info_button.pack(side="left", padx=(12, 0))

        self.run_button = ctk.CTkButton(
            self.ide_bar, text="▶ Запустить код", command=self.run_code_thread,
            font=ctk.CTkFont(size=14, weight="bold"), fg_color="#2ECC71", hover_color="#27AE60", height=35, width=130
        )
        self.run_button.pack(side="right")

        self.code_editor = ctk.CTkTextbox(
            self.ide_frame, font=ctk.CTkFont(family="Courier New", size=14), fg_color="#141414", border_color="#333333",
            border_width=1
        )
        self.code_editor.pack(fill="both", expand=True, padx=25, pady=5)

        self.protected_header = "# ==================== PYTHON IDE CONSOLE ====================\n"
        self.code_editor.insert("0.0", self.protected_header)
        self.code_editor.insert("2.0", "import subprocess\n\nprint('Запуск утилиты...')\n")

        self.code_editor.bind("<Key>", self.enforce_text_protection)
        self.code_editor.bind("<Control-v>", self.custom_paste)
        self.code_editor.bind("<Control-V>", self.custom_paste)
        self.code_editor.bind("<Control-c>", self.custom_copy)
        self.code_editor.bind("<Control-C>", self.custom_copy)
        self.code_editor.bind("<Control-a>", self.custom_select_all)
        self.code_editor.bind("<Control-A>", self.custom_select_all)

        self.console_label = ctk.CTkLabel(
            self.ide_frame, text="Вывод терминала (Console Output):", font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#888888"
        )
        self.console_label.pack(anchor="w", padx=25, pady=(10, 0))

        self.terminal_output = ctk.CTkTextbox(
            self.ide_frame, font=ctk.CTkFont(family="Courier New", size=13), fg_color="#0A0A0A", text_color="#A9B7C6",
            height=180, border_color="#222222", border_width=1
        )
        self.terminal_output.pack(fill="x", padx=25, pady=(5, 10))
        self.terminal_output.configure(state="disabled")

        # СИСТЕМНЫЙ СТАТУС-БАР: Закрывает пустое пространство внизу
        self.status_bar = ctk.CTkFrame(self.ide_frame, fg_color="transparent", height=25)
        self.status_bar.pack(fill="x", padx=25, pady=(0, 15))

        self.status_tasks = ctk.CTkLabel(self.status_bar, text="Задач в RAM: 0", font=ctk.CTkFont(size=11),
                                         text_color="#666666")
        self.status_tasks.pack(side="left")

        self.status_engine = ctk.CTkLabel(self.status_bar, text="Engine: IDLE", font=ctk.CTkFont(size=11),
                                          text_color="#666666")
        self.status_engine.pack(side="right")

        self.refresh_ui()

    # --- Окно возможностей и инструкций консоли ---
    def show_console_info(self):
        info_window = ctk.CTkToplevel(self)
        info_window.title("Документация встроенной консоли")
        info_window.geometry("600x480")
        info_window.resizable(False, False)
        info_window.transient(self)
        info_window.grab_set()

        info_textbox = ctk.CTkTextbox(
            info_window, font=ctk.CTkFont(size=13), fg_color="#141414", border_width=0
        )
        info_textbox.pack(fill="both", expand=True, padx=20, pady=20)

        documentation = (
            "📄 ДОКУМЕНТАЦИЯ ВСТРОЕННОГО ИНТЕРПРЕТАТОРA\n"
            "==================================================\n\n"
            "🚀 ТЕКУЩИЕ ВОЗМОЖНОСТИ:\n"
            "1. Стандартный Python Runtime:\n"
            "   Выполнение базовых математических операций, циклов, функций.\n"
            "   Доступен импорт встроенных модулей (sys, os, time, math, random).\n\n"
            "2. Перехват вывода (Standard Output):\n"
            "   Любой стандартный вызов функции print() автоматически\n"
            "   перенаправляется в нижнее поле 'Вывод терминала'.\n\n"
            "3. Управление окружением во время выполнения (Runtime Injection):\n"
            "   Консоль имеет прямой доступ к оперативной памяти приложения:\n"
            "   • 'tasks' - глобальный список всех ваших задач в UI.\n"
            "   • 'app' - ссылка на корневой экземпляр класса TodoApp.\n"
            "   Вы можете программно изменять задачи, очищать списки и вызывать\n"
            "   app.refresh_ui() для мгновенного обновления интерфейса.\n\n"
            "4. Вызов внешних процессов ОС:\n"
            "   С помощью модуля subprocess вы можете запускать сторонние\n"
            "   программы, утилиты или сценарии командной строки.\n\n"
            "5. Асинхронное выполнение:\n"
            "   Код обрабатывается в изолированном фоновом потоке. Длинные\n"
            "   вычисления или time.sleep() не приводят к зависанию главного окна.\n\n"
            "==================================================\n"
            "⚠️ ТЕКУЩИЕ ОГРАНИЧЕНИЯ:\n"
            "• Интерактивный ввод данных через input() временно недоступен.\n"
            "• Ошибки критического переполнения памяти или вызовы жесткого\n"
            "  выхода из системы (например, os._exit) могут завершить работу\n"
            "  всего GUI-приложения."
        )

        info_textbox.insert("0.0", documentation)
        info_textbox.configure(state="disabled")

    # --- Бизнес-логика таск-менеджера ---
    def add_task(self):
        task_text = self.task_entry.get().strip()
        if task_text:
            new_task = {
                "id": len(tasks) + 1,
                "title": task_text,
                "completed": False,
                "timer": None,
                "deadline": None,
                "deadline_triggered": False
            }
            tasks.append(new_task)
            self.task_entry.delete(0, "end")
            self.refresh_ui()

    def toggle_task(self, task_id):
        for task in tasks:
            if task["id"] == task_id:
                task["completed"] = not task["completed"]
                break
        self.refresh_ui()

    def delete_task(self, task_id):
        global tasks
        tasks = [t for t in tasks if t["id"] != task_id]
        for idx, task in enumerate(tasks):
            task["id"] = idx + 1
        self.refresh_ui()

    # --- Защита консольного хедера ---
    def enforce_text_protection(self, event):
        cursor_pos = self.code_editor.index("insert")
        line = int(cursor_pos.split('.')[0])
        if line == 1:
            if event.keysym in ["BackSpace", "Delete", "Return"] or len(event.char) > 0:
                return "break"
        if line == 2 and event.keysym == "BackSpace":
            char_idx = int(cursor_pos.split('.')[1])
            if char_idx == 0:
                return "break"

    def custom_paste(self, event):
        try:
            cursor_pos = self.code_editor.index("insert")
            if int(cursor_pos.split('.')[0]) == 1:
                return "break"
            text = self.clipboard_get()
            try:
                self.code_editor.delete("sel.first", "sel.last")
            except Exception:
                pass
            self.code_editor.insert(self.code_editor.index("insert"), text)
        except Exception:
            pass
        return "break"

    def custom_copy(self, event):
        try:
            selected_text = self.code_editor.get("sel.first", "sel.last")
            self.clipboard_clear()
            self.clipboard_append(selected_text)
        except Exception:
            pass
        return "break"

    def custom_select_all(self, event):
        self.code_editor.tag_add("sel", "2.0", "end")
        return "break"

    # --- Таймеры и Дедлайны ---
    def update_clock(self):
        now = datetime.datetime.now()
        self.clock_label.configure(text=now.strftime("%H:%M:%S"))

        for task in tasks:
            if task["deadline"] and not task["completed"] and not task["deadline_triggered"]:
                if now >= task["deadline"]:
                    task["deadline_triggered"] = True
                    self.refresh_ui()
                    messagebox.showwarning("⚠️ Дедлайн пропущен!", f"Время вышло:\n\"{task['title']}\"")
        self.after(1000, self.update_clock)

    # --- Асинхронное исполнение кода ---
    def append_to_terminal(self, text):
        self.terminal_output.configure(state="normal")
        self.terminal_output.insert("end", text)
        self.terminal_output.see("end")
        self.terminal_output.configure(state="disabled")

    def run_code_thread(self):
        self.terminal_output.configure(state="normal")
        self.terminal_output.delete("0.0", "end")
        self.terminal_output.configure(state="disabled")
        self.run_button.configure(state="disabled", text="Выполнение...")
        self.status_engine.configure(text="Engine: RUNNING", text_color="#2ECC71")

        worker = threading.Thread(target=self.execute_user_code)
        worker.daemon = True
        worker.start()

    def execute_user_code(self):
        user_code = self.code_editor.get("2.0", "end")
        old_stdout = sys.stdout
        sys.stdout = CustomStdout(self.append_to_terminal)

        global_vars = {"__builtins__": __builtins__, "tasks": tasks, "app": self}
        local_vars = {}

        try:
            self.append_to_terminal(">>> Запуск скрипта...\n")
            exec(user_code, global_vars, local_vars)
            self.append_to_terminal("\n>>> Процесс завершился с кодом 0\n")
        except Exception as e:
            self.append_to_terminal(f"\n❌ Ошибка выполнения:\n{str(e)}\n")
        finally:
            sys.stdout = old_stdout
            self.run_button.configure(state="normal", text="▶ Запустить код")
            self.status_engine.configure(text="Engine: IDLE", text_color="#666666")

    # --- Рендеринг интерфейса списков задач ---
    def refresh_ui(self):
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        # Обновление данных в статус-баре
        self.status_tasks.configure(text=f"Задач в RAM: {len(tasks)}")

        for task in tasks:
            task_id = task["id"]

            item_frame = ctk.CTkFrame(self.scrollable_frame, fg_color="#2D2D2D", height=45)
            item_frame.pack(fill="x", pady=4, padx=5)
            item_frame.pack_propagate(False)

            display_text = f"{task_id}. {task['title']}"
            if task["timer"]:
                display_text += f" ⏰ [Напоминание: {task['timer']}]"
            if task["deadline"]:
                status_str = f" [До: {task['deadline'].strftime('%d.%m %H:%M')}]"
                if task["deadline_triggered"]:
                    status_str += " ❌ ПРОСРОЧЕНО!"
                display_text += status_str
            if task["completed"]:
                display_text += " (Выполнено)"

            checkbox = ctk.CTkCheckBox(
                item_frame, text=display_text, font=ctk.CTkFont(size=14),
                command=lambda t_id=task_id: self.toggle_task(t_id)
            )
            checkbox.pack(side="left", padx=15, pady=10)
            if task["completed"]:
                checkbox.select()

            delete_btn = ctk.CTkButton(
                item_frame, text="❌", width=35, height=30, fg_color="transparent", hover_color="#FF3333",
                command=lambda t_id=task_id: self.delete_task(t_id)
            )
            delete_btn.pack(side="right", padx=10, pady=7)

            settings_btn = ctk.CTkButton(
                item_frame, text="•••", width=35, height=30, fg_color="transparent", text_color="#2D2D2D",
                hover_color="#444444",
                command=lambda t_title=task["title"]: self.show_task_options(t_title)
            )
            settings_btn.pack(side="right", padx=5, pady=7)

            def on_enter(event, btn=settings_btn):
                btn.configure(text_color="#FFFFFF")

            def on_leave(event, btn=settings_btn):
                btn.configure(text_color="#2D2D2D")

            item_frame.bind("<Enter>", on_enter)
            item_frame.bind("<Leave>", on_leave)

    def show_task_options(self, task_title):
        choice_window = ctk.CTkToplevel(self)
        choice_window.title("Параметры времени")
        choice_window.geometry("400x150")
        choice_window.resizable(False, False)
        choice_window.transient(self)
        choice_window.grab_set()

        label = ctk.CTkLabel(choice_window, text="Что вы хотите настроить?", font=ctk.CTkFont(size=14, weight="bold"))
        label.pack(pady=15)

        btn_timer = ctk.CTkButton(choice_window, text="⏰ Будильник (сек)",
                                  command=lambda: [choice_window.destroy(), self.set_task_timer(task_title)], width=140)
        btn_timer.pack(side="left", padx=25, pady=10)

        btn_deadline = ctk.CTkButton(choice_window, text="🏁 Дедлайн (ДД.ММ ЧЧ:ММ)",
                                     command=lambda: [choice_window.destroy(), self.set_task_deadline(task_title)],
                                     width=170)
        btn_deadline.pack(side="right", padx=25, pady=10)

    def set_task_timer(self, task_title):
        seconds = simpledialog.askinteger("Установка будильника",
                                          f"Через сколько секунд напомнить о:\n\"{task_title}\"?", parent=self,
                                          minvalue=1, maxvalue=86400)
        if seconds:
            target_time = time.strftime("%H:%M:%S", time.localtime(time.time() + seconds))
            for task in tasks:
                if task["title"] == task_title:
                    task["timer"] = target_time
                    break
            self.refresh_ui()
            self.after(seconds * 1000, lambda: self.trigger_alarm(task_title))

    def set_task_deadline(self, task_title):
        time_str = simpledialog.askstring("Установка дедлайна",
                                          "Введите дату и время в формате ДД.ММ ЧЧ:ММ\n(Например: 05.07 15:45):",
                                          parent=self)
        if time_str:
            try:
                now = datetime.datetime.now()
                parsed_time = datetime.datetime.strptime(time_str.strip(), "%d.%m %H:%M")
                deadline_dt = parsed_time.replace(year=now.year)
                for task in tasks:
                    if task["title"] == task_title:
                        task["deadline"] = deadline_dt
                        task["deadline_triggered"] = False
                        break
                self.refresh_ui()
            except ValueError:
                messagebox.showerror("Ошибка формата", "Используйте строго формат ДД.ММ ЧЧ:ММ\nПример: 04.07 22:30")

    def trigger_alarm(self, task_title):
        for task in tasks:
            if task["title"] == task_title:
                task["timer"] = None
                break
        self.refresh_ui()
        messagebox.showinfo("⏰ Будильник задач!", f"Время вышло! Пора делать:\n\"{task_title}\"")


if __name__ == "__main__":
    app = TodoApp()
    app.mainloop()