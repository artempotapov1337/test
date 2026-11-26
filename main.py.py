import os
import sqlite3
import random
import tkinter as tk
from tkinter import ttk, messagebox

# Путь к базе данных (лежит в той же папке, что и DB.py)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "quiz.db")

# ==================== БАЗА ДАННЫХ ====================
def init_results_table():
    """Создает таблицу результатов, если её ещё нет в базе quiz.db."""
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player TEXT NOT NULL,
            theme TEXT NOT NULL,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def load_questions(theme_name):
    """Загружает вопросы и ответы для выбранной темы из готовой базы quiz.db."""
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    
    cur.execute("SELECT id FROM themes WHERE name = ?", (theme_name,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return []
    
    theme_id = row[0]
    cur.execute("SELECT id, text, multi FROM questions WHERE theme_id = ?", (theme_id,))
    qrows = cur.fetchall()
    
    questions = []
    for qid, qtext, multi in qrows:
        cur.execute("SELECT text, is_correct FROM answers WHERE question_id = ?", (qid,))
        answers = cur.fetchall()
        questions.append({
            "id": qid, 
            "text": qtext, 
            "multi": bool(multi), 
            "answers": answers
        })
    conn.close()
    random.shuffle(questions)
    return questions


def save_result(player, theme, score, total):
    """Сохраняет результат игрока в таблицу results в базе quiz.db."""
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("INSERT INTO results (player, theme, score, total) VALUES (?, ?, ?, ?)", (player, theme, score, total))
    conn.commit()
    conn.close()


# ==================== ИНТЕРФЕЙС ====================
class QuizApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Викторина")
        self.geometry("720x560")
        self.configure(bg="#f0f4f8")
        
        # Инициализация таблицы результатов при старте
        try:
            init_results_table()
        except sqlite3.OperationalError:
            messagebox.showerror("Ошибка", "Не удалось подключиться к quiz.db.\nУбедитесь, что файл базы данных лежит рядом с DB.py.")

        self.player_name = ""
        self.theme_name = ""
        self.questions = []
        self.q_index = 0
        self.score = 0
        self.show_start_screen()

    def show_start_screen(self):
        self.clear()
        frame = tk.Frame(self, bg="#f0f4f8")
        frame.pack(expand=True, fill="both", padx=30, pady=30)

        tk.Label(frame, text="🎯 Добро пожаловать в Викторину!", font=("Arial", 20, "bold"), bg="#f0f4f8", fg="#1e3a8a").pack(pady=(10, 20))
        tk.Label(frame, text="Введите ваше имя:", font=("Arial", 12), bg="#f0f4f8").pack(anchor="w")
        
        self.name_entry = tk.Entry(frame, font=("Arial", 12), width=40)
        self.name_entry.pack(pady=6)
        
        tk.Label(frame, text="Выберите тему викторины:", font=("Arial", 12), bg="#f0f4f8").pack(anchor="w", pady=(20, 6))

        # Получаем список тем из базы quiz.db
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        try:
            cur.execute("SELECT name FROM themes ORDER BY id")
            themes = [r[0] for r in cur.fetchall()]
        except sqlite3.OperationalError:
            themes = []
        conn.close()

        self.theme_var = tk.StringVar(value=themes[0] if themes else "")
        for t in themes:
            tk.Radiobutton(frame, text=t, value=t, variable=self.theme_var, font=("Arial", 12), bg="#f0f4f8", activebackground="#f0f4f8").pack(anchor="w")

        tk.Button(frame, text="Начать викторину", font=("Arial", 13, "bold"), bg="#2563eb", fg="white", activebackground="#1d4ed8", padx=20, pady=6, command=self.start_quiz).pack(pady=25)
        tk.Button(frame, text="🏆 Таблица результатов", font=("Arial", 11), bg="#10b981", fg="white", command=self.show_results).pack()

    def start_quiz(self):
        name = self.name_entry.get().strip()
        theme = self.theme_var.get().strip()
        if not name:
            messagebox.showwarning("Внимание", "Введите ваше имя!")
            return
        if not theme:
            messagebox.showwarning("Внимание", "Выберите тему!")
            return

        questions = load_questions(theme)
        if not questions:
            messagebox.showerror("Ошибка", "В выбранной теме нет вопросов.")
            return

        self.player_name = name
        self.theme_name = theme
        self.questions = questions
        self.q_index = 0
        self.score = 0
        self.show_question()

    def show_question(self):
        self.clear()
        q = self.questions[self.q_index]

        top = tk.Frame(self, bg="#f0f4f8")
        top.pack(fill="x", padx=20, pady=10)
        tk.Label(top, text=f"Вопрос {self.q_index + 1} из {len(self.questions)}", font=("Arial", 11, "bold"), bg="#f0f4f8", fg="#6b7280").pack(side="left")
        tk.Label(top, text=f"Игрок: {self.player_name} | Тема: {self.theme_name}", font=("Arial", 10), bg="#f0f4f8", fg="#6b7280").pack(side="right")

        hint = "Квадратные поля — выберите все правильные варианты" if q["multi"] else "Круглое поле — выберите один вариант"
        tk.Label(self, text=hint, font=("Arial", 10, "italic"), bg="#f0f4f8", fg="#2563eb").pack(pady=(0, 5))
        tk.Label(self, text=q["text"], font=("Arial", 14, "bold"), bg="#f0f4f8", wraplength=660, justify="left").pack(padx=20, pady=10, anchor="w")

        answers_frame = tk.Frame(self, bg="white", bd=1, relief="solid")
        answers_frame.pack(fill="both", expand=True, padx=20, pady=10)

        self.selected_var = tk.IntVar(value=-1)
        self.multi_vars = []

        for i, (ans_text, _) in enumerate(q["answers"]):
            if q["multi"]:
                var = tk.BooleanVar(value=False)
                self.multi_vars.append(var)
                w = tk.Checkbutton(answers_frame, text=ans_text, variable=var, font=("Arial", 12), bg="white", activebackground="white", anchor="w", padx=10, pady=6)
                w.pack(fill="x", anchor="w", padx=10, pady=4)
            else:
                w = tk.Radiobutton(answers_frame, text=ans_text, variable=self.selected_var, value=i, font=("Arial", 12), bg="white", activebackground="white", anchor="w", padx=10, pady=6)
                w.pack(fill="x", anchor="w", padx=10, pady=4)

        tk.Button(self, text="Ответить", font=("Arial", 12, "bold"), bg="#2563eb", fg="white", padx=20, pady=6, command=self.check_answer).pack(pady=10)

    def check_answer(self):
        q = self.questions[self.q_index]
        correct_flags = [c for _, c in q["answers"]]
        total_correct = sum(correct_flags)

        if q["multi"]:
            user_flags = [v.get() for v in self.multi_vars]
            selected_count = sum(user_flags)
            
            # 1. Проверка: не выбрано ни одного варианта
            if selected_count == 0:
                messagebox.showwarning(
                    "Внимание", 
                    f"В этом вопросе обязательно нужно выбрать {total_correct} варианта. "
                    "Вы ничего не выбрали."
                )
                return
            
            # 2. Проверка: выбрано больше, чем правильных ответов
            if selected_count > total_correct:
                messagebox.showwarning(
                    "Внимание", 
                    f"В этом вопросе только {total_correct} правильных вариантов. "
                    f"Вы выбрали {selected_count}. Пожалуйста, снимите лишние галочки."
                )
                return
            
            # 3. Проверка: выбрано меньше, чем правильных ответов
            if selected_count < total_correct:
                messagebox.showwarning(
                    "Внимание", 
                    f"В этом вопросе обязательно нужно выбрать ровно {total_correct} варианта. "
                    f"Вы выбрали только {selected_count}."
                )
                return
                
        else:
            idx = self.selected_var.get()
            if idx == -1:
                messagebox.showwarning("Внимание", "Пожалуйста, выберите один из вариантов ответа.")
                return
            user_flags = [1 if i == idx else 0 for i in range(len(q["answers"]))]

        # Проверка правильности ответа
        is_correct = [bool(u) == bool(c) for u, c in zip(user_flags, correct_flags)]
        if all(is_correct) and any(user_flags):
            self.score += 1
            messagebox.showinfo("Верно!", "✅ Правильный ответ!")
        else:
            correct_texts = [a for (a, c) in q["answers"] if c]
            messagebox.showerror("Неверно", "❌ Неправильно.")

        self.q_index += 1
        if self.q_index < len(self.questions):
            self.show_question()
        else:
            self.show_finish()

    def show_finish(self):
        self.clear()
        # Сохраняем результат в базу данных quiz.db
        save_result(self.player_name, self.theme_name, self.score, len(self.questions))

        frame = tk.Frame(self, bg="#f0f4f8")
        frame.pack(expand=True, fill="both", padx=30, pady=30)

        tk.Label(frame, text="🎉 Викторина завершена!", font=("Arial", 20, "bold"), bg="#f0f4f8", fg="#1e3a8a").pack(pady=20)
        percent = int(self.score / len(self.questions) * 100)
        tk.Label(frame, text=f"Игрок: {self.player_name}\nТема: {self.theme_name}\n\nПравильных ответов: {self.score} из {len(self.questions)}\nРезультат: {percent}%", font=("Arial", 13), bg="#f0f4f8", justify="center").pack(pady=10)
        
        # Кнопка для просмотра таблицы результатов
        tk.Button(frame, text="🏆 Посмотреть таблицу результатов", font=("Arial", 12, "bold"), bg="#10b981", fg="white", padx=20, pady=6, command=self.show_results).pack(pady=10)
        tk.Button(frame, text="Пройти ещё раз", font=("Arial", 12, "bold"), bg="#2563eb", fg="white", padx=20, pady=6, command=self.show_start_screen).pack(pady=10)

    def show_results(self):
        win = tk.Toplevel(self)
        win.title("Таблица результатов")
        win.geometry("620x400")
        win.configure(bg="#f0f4f8")
        tk.Label(win, text="🏆 Лучшие результаты", font=("Arial", 16, "bold"), bg="#f0f4f8", fg="#1e3a8a").pack(pady=10)

        tree = ttk.Treeview(win, columns=("player", "theme", "score", "percent"), show="headings")
        tree.heading("player", text="Игрок")
        tree.heading("theme", text="Тема")
        tree.heading("score", text="Счёт")
        tree.heading("percent", text="%")
        tree.column("player", width=150)
        tree.column("theme", width=220)
        tree.column("score", width=80)
        tree.column("percent", width=80)
        tree.pack(fill="both", expand=True, padx=10, pady=10)

        # Читаем результаты из базы данных quiz.db
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        try:
            cur.execute("SELECT player, theme, score, total FROM results ORDER BY (score * 1.0 / total) DESC, score DESC LIMIT 30")
            for player, theme, score, total in cur.fetchall():
                percent = int(score / total * 100) if total else 0
                tree.insert("", "end", values=(player, theme, f"{score}/{total}", f"{percent}%"))
        except sqlite3.OperationalError:
            pass
        conn.close()

    def clear(self):
        for w in self.winfo_children():
            w.destroy()


if __name__ == "__main__":
    app = QuizApp()
    app.mainloop()