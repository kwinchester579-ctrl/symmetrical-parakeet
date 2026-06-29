"""
Модуль расширенной визуализации данных.
Автор: Худякова Екатерина Алексеевна 
Студенческий ID: 70229039

Цветовая схема по умолчанию — по первой букве фамилии:
Х → 'BuGn' (сине-зелёная палитра)

Поддерживаемые типы диаграмм:
  числовая + числовая (разные) → scatter
  числовая + числовая (одна)   → гистограмма
  кат. + кат. (одна)           → круговая
  кат. на X, числ. на Y        → столбчатая
  числ. на X, кат. на Y        → коробочная
"""

from datetime import datetime
from io import BytesIO
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Отключаем GUI-бэкенд — рендер только в буфер

import matplotlib.pyplot as plt
import numpy as np
import tkinter as tk
from PIL import Image, ImageTk
from tkinter import ttk

import dataset


MARKER_STYLE = "+"           # Индивидуальный маркер (рекурсивная сумма ID = 5)
DEFAULT_CMAP = "BuGn"        # Фамилия на Х → BuGn по таблице задания

# Список всех доступных цветовых схем (29 штук по заданию)
COLORMAPS = [
    "viridis", "plasma", "inferno", "magma", "cividis",
    "Greys", "Purples", "Blues", "Greens", "Oranges", "Reds",
    "YlOrBr", "YlOrRd", "OrRd", "PuRd", "RdPu", "BuPu",
    "GnBu", "PuBu", "YlGnBu", "PuBuGn", "BuGn", "YlGn",
    "binary", "gist_yarg", "spring", "summer", "autumn", "winter",
]


class VisualWindow(tk.Tk):
    """
    Расширенное окно визуализации.
    Поддерживает категориальные данные, смену палитры
    и автоматический выбор типа диаграммы.
    """

    def __init__(self) -> None:
        super().__init__()
        self.title("Visual — Худякова 70229039")
        self.geometry("1150x800")
        self.resizable(False, False)
        self.configure(bg="#e8f0e8")

        # Полный список колонок для кнопок: числовые + категориальные
        self.all_columns = dataset.NUMERIC_COLUMNS + dataset.CATEGORY_COLUMNS
        self.x_col = self.all_columns[0]
        self.y_col = self.all_columns[1]
        self.cmap_name = DEFAULT_CMAP
        self._photo = None
        self._image = None

        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        """Создаёт все виджеты окна."""

        # Шапка: имя студента + выбор палитры + кнопка сохранения
        header = tk.Frame(self, bg="#2d6a2d", height=56)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text="Худякова Е.А.  |  ID: 70229039",
            bg="#2d6a2d", fg="#d4f0d4",
            font=("Segoe UI", 14, "bold")
        ).pack(side="left", padx=20)

        # Метка и выпадающий список палитр
        tk.Label(
            header, text="Палитра:",
            bg="#2d6a2d", fg="#d4f0d4",
            font=("Segoe UI", 10)
        ).pack(side="left", padx=(30, 4))

        self.cmap_box = ttk.Combobox(
            header, values=COLORMAPS,
            state="readonly", width=14,
            font=("Segoe UI", 9)
        )
        self.cmap_box.set(self.cmap_name)
        self.cmap_box.bind("<<ComboboxSelected>>", self._change_cmap)
        self.cmap_box.pack(side="left", padx=4)

        tk.Button(
            header,
            text="Сохранить PNG",
            command=self.save,
            bg="#5aab5a", fg="white",
            relief="flat", padx=18, pady=8,
            font=("Segoe UI", 10)
        ).pack(side="right", padx=20)

        # Тело: левая панель Y + центральная зона
        body = tk.Frame(self, bg="#e8f0e8")
        body.pack(fill="both", expand=True, padx=12, pady=12)

        # Левая панель — кнопки всех колонок для оси Y
        left_panel = tk.Frame(body, bg="#c8dfc8", width=165)
        left_panel.pack(side="left", fill="y", padx=(0, 10))
        left_panel.pack_propagate(False)

        tk.Label(
            left_panel, text="Ось  Y",
            bg="#c8dfc8", fg="#2d6a2d",
            font=("Segoe UI", 10, "bold")
        ).pack(pady=(10, 6))

        for col in self.all_columns:
            tk.Button(
                left_panel,
                text=col,
                command=lambda c=col: self._set_y(c),
                bg="#f0f7f0", activebackground="#a8cfa8",
                relief="flat", wraplength=148,
                padx=6, pady=7,
                font=("Segoe UI", 9)
            ).pack(fill="x", padx=6, pady=(0, 3))

        # Центральная зона: холст + нижняя панель X
        center = tk.Frame(body, bg="#e8f0e8")
        center.pack(side="left", fill="both", expand=True)

        self.canvas = tk.Canvas(
            center, width=860, height=590,
            bg="#f5fbf5", highlightthickness=1,
            highlightbackground="#a8cfa8"
        )
        self.canvas.pack(fill="both", expand=True)

        # Нижняя панель — кнопки всех колонок для оси X
        bottom_panel = tk.Frame(center, bg="#c8dfc8")
        bottom_panel.pack(fill="x", pady=(8, 0))

        tk.Label(
            bottom_panel, text="Ось X:",
            bg="#c8dfc8", fg="#2d6a2d",
            font=("Segoe UI", 9, "bold")
        ).pack(side="left", padx=8)

        for col in self.all_columns:
            tk.Button(
                bottom_panel,
                text=col,
                command=lambda c=col: self._set_x(c),
                bg="#f0f7f0", activebackground="#a8cfa8",
                relief="flat", wraplength=90,
                padx=4, pady=7,
                font=("Segoe UI", 9)
            ).pack(side="left", fill="x", expand=True, padx=(0, 3))

    def _change_cmap(self, _event=None) -> None:
        """Считывает выбранную палитру из Combobox и обновляет график."""
        self.cmap_name = self.cmap_box.get()
        self.refresh()

    def _set_x(self, col: str) -> None:
        """Устанавливает колонку оси X и обновляет график."""
        self.x_col = col
        self.refresh()

    def _set_y(self, col: str) -> None:
        """Устанавливает колонку оси Y и обновляет график."""
        self.y_col = col
        self.refresh()

    def _draw(self, ax) -> None:
        """
        Определяет тип диаграммы по природе выбранных колонок
        и рисует на переданной оси matplotlib.
        """
        cmap = plt.get_cmap(self.cmap_name)

        # Флаги: является ли выбранная колонка категориальной
        x_is_cat = self.x_col in dataset.CATEGORY_COLUMNS
        y_is_cat = self.y_col in dataset.CATEGORY_COLUMNS

        if self.x_col == self.y_col and not x_is_cat:
            # Одна числовая колонка на обеих осях → гистограмма распределения
            ax.hist(
                dataset.df[self.x_col],
                bins=10,
                color=cmap(0.6),          # Фиксированная позиция в палитре
                edgecolor="#2d6a2d"
            )
            ax.set_xlabel(self.x_col, fontsize=11)
            ax.set_ylabel("Количество записей", fontsize=11)
            ax.set_title(f"Распределение: {self.x_col}", fontsize=13)

        elif self.x_col == self.y_col and x_is_cat:
            # Одна категориальная колонка на обеих осях → круговая диаграмма
            values = dataset.df[self.x_col].value_counts().sort_index()
            ax.pie(
                values,
                labels=[str(v) for v in values.index],
                autopct="%1.1f%%",
                # Равномерное распределение цветов по диапазону палитры
                colors=cmap(np.linspace(0.2, 0.85, len(values))),
                startangle=90,
                wedgeprops={"edgecolor": "#2d6a2d", "linewidth": 0.8}
            )
            ax.set_title(f"Доли категорий: {self.x_col}", fontsize=13)

        elif x_is_cat and not y_is_cat:
            # Категориальная на X, числовая на Y → столбчатая диаграмма
            values = dataset.df[self.x_col].value_counts().sort_index()
            ax.bar(
                [str(v) for v in values.index],
                values.to_numpy(),
                color=cmap(np.linspace(0.2, 0.85, len(values))),
                edgecolor="#2d6a2d",
                linewidth=0.8
            )
            ax.set_xlabel(self.x_col, fontsize=11)
            ax.set_ylabel("Количество", fontsize=11)
            ax.set_title(f"Объём по категориям: {self.x_col}", fontsize=13)

        elif not x_is_cat and y_is_cat:
            # Числовая на X, категориальная на Y → коробочная диаграмма
            keys = sorted(dataset.df[self.y_col].dropna().unique())
            groups = [
                dataset.df.loc[dataset.df[self.y_col] == k, self.x_col]
                for k in keys
            ]
            box = ax.boxplot(
                groups,
                labels=[str(k) for k in keys],
                patch_artist=True,  # Заливка ящиков цветом
                medianprops={"color": "#2d6a2d", "linewidth": 2}
            )
            # Окрашиваем каждый ящик в отдельный цвет из палитры
            for patch, color in zip(box["boxes"], cmap(np.linspace(0.2, 0.85, len(groups)))):
                patch.set_facecolor(color)
            ax.set_xlabel(self.y_col, fontsize=11)
            ax.set_ylabel(self.x_col, fontsize=11)
            ax.set_title(f"Распределение {self.x_col} по {self.y_col}", fontsize=13)

        else:
            # Две разные числовые колонки → точечная диаграмма
            ax.scatter(
                dataset.df[self.x_col],
                dataset.df[self.y_col],
                c=np.linspace(0.15, 0.85, len(dataset.df)),
                cmap=cmap,
                marker=MARKER_STYLE,
                s=72,
                linewidths=1.4,
                alpha=0.82,
                edgecolors="#1a4a1a"
            )
            ax.set_xlabel(self.x_col, fontsize=11)
            ax.set_ylabel(self.y_col, fontsize=11)
            ax.set_title("Диаграмма рассеяния", fontsize=13)

        # Сетка единым стилем для всех типов диаграмм
        ax.grid(color="#c0d8c0", linestyle="--", linewidth=0.7, alpha=0.7)

    def build_image(self) -> Image.Image:
        """Создаёт matplotlib-фигуру и возвращает готовое PIL Image."""
        fig, ax = plt.subplots(figsize=(8.6, 5.9), dpi=100)
        fig.patch.set_facecolor("#f5fbf5")
        ax.set_facecolor("#edf6ed")
        self._draw(ax)
        fig.tight_layout(pad=2.0)

        buf = BytesIO()
        fig.savefig(buf, format="png", dpi=100, facecolor=fig.get_facecolor())
        plt.close(fig)
        buf.seek(0)
        return Image.open(buf).convert("RGB")

    def refresh(self) -> None:
        """Перерисовывает холст с актуальным изображением."""
        self._image = self.build_image()
        self._photo = ImageTk.PhotoImage(self._image)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self._photo, anchor="nw")

    def save(self) -> None:
        """Сохраняет текущее изображение в PNG-файл с временным именем."""
        filename = datetime.now().strftime("graph%H_%M_%S.png")
        self._image.save(Path(__file__).with_name(filename))


if __name__ == "__main__":
    VisualWindow().mainloop()
