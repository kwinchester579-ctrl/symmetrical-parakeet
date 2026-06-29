"""
Модуль первичной визуализации данных — точечная диаграмма.
Автор: Худякова Екатерина Алексеевна
Студенческий ID: 70229039

Маркер определён по рекурсивной сумме цифр ID:
7+0+2+2+9+0+3+9 = 32 → 3+2 = 5 → маркер "+" (крест, вариант 5)
"""

from datetime import datetime
from io import BytesIO
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Без GUI-бэкенда — рендер в буфер, иначе конфликт с tkinter

import matplotlib.pyplot as plt
import numpy as np
import tkinter as tk
from PIL import Image, ImageTk

import dataset


# Индивидуальные параметры студента
STUDENT_ID = "70229039"
MARKER_STYLE = "+"      # Рекурсивная сумма цифр ID = 5 → маркер "+"
MARKER_SIZE = 72        # Увеличен для читаемости крестообразного символа
MARKER_LINEWIDTH = 1.4  # Толщина линий маркера "+"


class ScatterWindow(tk.Tk):
    """
    Главное окно приложения для построения точечных диаграмм.
    Позволяет выбирать числовые колонки для осей X и Y,
    обновлять график и сохранять результат в PNG.
    """

    def __init__(self) -> None:
        super().__init__()
        self.title("Scatter — Худякова 70229039")
        self.geometry("1150x760")
        self.resizable(False, False)
        # Зеленоватый фон — перекликается с цветом кисти студента
        self.configure(bg="#e8f0e8")

        # Начальные оси — первая и вторая числовые колонки датасета
        self.x_col = dataset.NUMERIC_COLUMNS[0]
        self.y_col = dataset.NUMERIC_COLUMNS[1]
        self._photo = None    # Ссылка на PhotoImage — нужна чтобы GC не удалил
        self._image = None    # Текущий PIL Image для сохранения в файл

        self._build_ui()
        self._refresh()

    def _build_ui(self) -> None:
        """Создаёт все виджеты и располагает их в окне."""

        # Шапка — имя студента слева, кнопка сохранения справа
        header = tk.Frame(self, bg="#2d6a2d", height=56)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text=f"Худякова Е.А.  |  ID: {STUDENT_ID}",
            bg="#2d6a2d", fg="#d4f0d4",
            font=("Segoe UI", 14, "bold")
        ).pack(side="left", padx=20)

        tk.Button(
            header,
            text="Сохранить PNG",
            command=self._save,
            bg="#5aab5a", fg="white",
            relief="flat", padx=18, pady=8,
            font=("Segoe UI", 10)
        ).pack(side="right", padx=20)

        # Тело окна: левая панель Y + центральная зона
        body = tk.Frame(self, bg="#e8f0e8")
        body.pack(fill="both", expand=True, padx=12, pady=12)

        # Левая панель — кнопки выбора оси Y
        left_panel = tk.Frame(body, bg="#c8dfc8", width=165)
        left_panel.pack(side="left", fill="y", padx=(0, 10))
        left_panel.pack_propagate(False)

        tk.Label(
            left_panel, text="Ось  Y",
            bg="#c8dfc8", fg="#2d6a2d",
            font=("Segoe UI", 10, "bold")
        ).pack(pady=(10, 6))

        # Кнопки создаются динамически по списку числовых колонок
        for col in dataset.NUMERIC_COLUMNS:
            tk.Button(
                left_panel,
                text=col,
                command=lambda c=col: self._set_y(c),
                bg="#f0f7f0", activebackground="#a8cfa8",
                relief="flat", wraplength=148,
                padx=6, pady=8,
                font=("Segoe UI", 9)
            ).pack(fill="x", padx=6, pady=(0, 4))

        # Центральная зона — холст и нижняя панель X
        center = tk.Frame(body, bg="#e8f0e8")
        center.pack(side="left", fill="both", expand=True)

        # Холст для отображения графика
        self.canvas = tk.Canvas(
            center, width=860, height=580,
            bg="#f5fbf5", highlightthickness=1,
            highlightbackground="#a8cfa8"
        )
        self.canvas.pack(fill="both", expand=True)

        # Нижняя панель — кнопки выбора оси X
        bottom_panel = tk.Frame(center, bg="#c8dfc8")
        bottom_panel.pack(fill="x", pady=(8, 0))

        tk.Label(
            bottom_panel, text="Ось X:",
            bg="#c8dfc8", fg="#2d6a2d",
            font=("Segoe UI", 9, "bold")
        ).pack(side="left", padx=8)

        for col in dataset.NUMERIC_COLUMNS:
            tk.Button(
                bottom_panel,
                text=col,
                command=lambda c=col: self._set_x(c),
                bg="#f0f7f0", activebackground="#a8cfa8",
                relief="flat", wraplength=120,
                padx=6, pady=7,
                font=("Segoe UI", 9)
            ).pack(side="left", fill="x", expand=True, padx=(0, 4))

    def _set_x(self, col: str) -> None:
        """Устанавливает колонку для оси X и перестраивает график."""
        self.x_col = col
        self._refresh()

    def _set_y(self, col: str) -> None:
        """Устанавливает колонку для оси Y и перестраивает график."""
        self.y_col = col
        self._refresh()

    def _build_image(self) -> Image.Image:
        """Рендерит точечную диаграмму через matplotlib и возвращает PIL Image."""
        fig, ax = plt.subplots(figsize=(8.6, 5.8), dpi=100)

        # Цвет фона фигуры и области графика
        fig.patch.set_facecolor("#f5fbf5")
        ax.set_facecolor("#edf6ed")

        # Градиент цветов точек по порядковому номеру строки
        colors = np.linspace(0.15, 0.85, len(dataset.df))

        # Точечная диаграмма с индивидуальным маркером "+" (вариант 5)
        ax.scatter(
            dataset.df[self.x_col],
            dataset.df[self.y_col],
            c=colors,
            cmap="Greens",           # Зелёная палитра — под тему оформления
            marker=MARKER_STYLE,
            s=MARKER_SIZE,
            linewidths=MARKER_LINEWIDTH,
            alpha=0.82,
            edgecolors="#1a4a1a"
        )

        ax.set_xlabel(self.x_col, fontsize=11)
        ax.set_ylabel(self.y_col, fontsize=11)
        ax.set_title("Диаграмма рассеяния", fontsize=13, pad=10)
        ax.grid(color="#c0d8c0", linestyle="--", linewidth=0.7, alpha=0.8)

        fig.tight_layout(pad=2.0)

        # Сохраняем в байтовый буфер и открываем как PIL Image
        buf = BytesIO()
        fig.savefig(buf, format="png", dpi=100, facecolor=fig.get_facecolor())
        plt.close(fig)
        buf.seek(0)
        return Image.open(buf).convert("RGB")

    def _refresh(self) -> None:
        """Перестраивает график и отображает его на холсте."""
        self._image = self._build_image()
        self._photo = ImageTk.PhotoImage(self._image)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self._photo, anchor="nw")

    def _save(self) -> None:
        """Сохраняет текущий график в PNG с именем по текущему времени."""
        filename = datetime.now().strftime("graph%H_%M_%S.png")
        path = Path(__file__).with_name(filename)
        self._image.save(path)


if __name__ == "__main__":
    ScatterWindow().mainloop()
