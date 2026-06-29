"""
Модуль рисования поверх графиков.
Автор: Худякова Екатерина Алексеевна
Студенческий ID: 70229039

Толщина кисти по умолчанию:
  7+0+2+2+9+0+3+9 = 32 → 3+2 = 5 → 5//2 + 5 = 7 пикселей

Цвет кисти по умолчанию — из последних 6 цифр ID (229039):
  22 → красный канал (0x22 = 34 в десятичной)
  90 → зелёный канал (0x90 = 144 в десятичной)
  39 → синий канал  (0x39 = 57 в десятичной)
  Итого: #229039
"""

from PIL import Image, ImageDraw, ImageTk
from tkinter import colorchooser
import tkinter as tk

from data_visual import VisualWindow


# Индивидуальные параметры кисти студента
DEFAULT_BRUSH_COLOR = "#165A27"   # Последние 6 цифр ID: 22=R, 90=G, 39=B
DEFAULT_BRUSH_WIDTH = 7           # Рекурсивная сумма = 5 → 5//2 + 5 = 7


class DrawWindow(VisualWindow):
    """
    Расширение VisualWindow — добавляет режим ручного рисования.
    Рисунок хранится в отдельном прозрачном слое overlay (RGBA),
    который при каждом штрихе накладывается на базовый график.
    """

    def __init__(self) -> None:
        # Инициализируем атрибуты рисования ДО вызова родителя,
        # потому что родитель вызывает refresh(), которое обращается к overlay
        self.brush_color = DEFAULT_BRUSH_COLOR
        self.brush_width = DEFAULT_BRUSH_WIDTH
        self.drawing_mode = False    # True когда режим рисования активен
        self.dragging = False        # True пока удержана левая кнопка мыши
        self.prev_overlay = None     # Копия overlay до начала текущего штриха
        self.overlay = None          # Прозрачный слой рисунка RGBA
        self.base_image = None       # Чистый график без нанесённых рисунков

        super().__init__()
        self.title("Draw — Худякова 70229039")

        # Добавляем панель инструментов рисования
        self._add_draw_toolbar()

    def _add_draw_toolbar(self) -> None:
        """Добавляет панель с кнопкой режима, выбором цвета и ползунком толщины."""

        toolbar = tk.Frame(self, bg="#b8d4b8")
        toolbar.pack(fill="x", padx=12, pady=(0, 10))

        # Кнопка включения / выключения режима рисования
        self.draw_btn = tk.Button(
            toolbar,
            text="✏  Рисование",
            command=self.toggle_drawing,
            bg="#f0f7f0", fg="#2d6a2d",
            relief="flat", padx=16, pady=7,
            font=("Segoe UI", 10, "bold")
        )
        self.draw_btn.pack(side="left", padx=(0, 14))

        # Метка и кнопка-квадрат выбора цвета
        tk.Label(
            toolbar, text="Цвет:",
            bg="#b8d4b8", fg="#1a4a1a",
            font=("Segoe UI", 9)
        ).pack(side="left", padx=(0, 4))

        self.color_btn = tk.Button(
            toolbar,
            text="",
            command=self.pick_color,
            bg=self.brush_color,
            width=3, relief="flat",
            cursor="hand2"
        )
        self.color_btn.pack(side="left", padx=(0, 18))

        # Метка и ползунок регулировки толщины линии
        tk.Label(
            toolbar, text="Толщина:",
            bg="#b8d4b8", fg="#1a4a1a",
            font=("Segoe UI", 9)
        ).pack(side="left", padx=(0, 4))

        self.width_slider = tk.Scale(
            toolbar,
            from_=1, to=30,
            orient="horizontal",
            bg="#b8d4b8",
            highlightthickness=0,
            troughcolor="#a8cfa8",
            command=self.set_width,
            length=170
        )
        self.width_slider.set(self.brush_width)
        self.width_slider.pack(side="left")

        # Привязка событий мыши к холсту
        self.canvas.bind("<ButtonPress-1>", self.start_stroke)
        self.canvas.bind("<B1-Motion>", self.continue_stroke)
        self.canvas.bind("<ButtonRelease-1>", self.finish_stroke)
        # ПКМ — альтернативный выход из режима рисования
        self.canvas.bind("<ButtonPress-3>", lambda _: self.exit_drawing())
        # Ctrl+Z — отмена последнего штриха
        self.bind("<Control-z>", self.undo)

    def refresh(self) -> None:
        """
        Переопределяет родительский метод обновления.
        При смене колонок сбрасывает режим рисования и очищает слой.
        """
        self.base_image = self.build_image()
        # Прозрачный слой того же размера — сюда наносятся штрихи
        self.overlay = Image.new("RGBA", self.base_image.size, (0, 0, 0, 0))
        self.prev_overlay = None
        self._merge_layers()

    def _set_x(self, col: str) -> None:
        """При смене колонки X — сначала выходим из режима рисования."""
        self.exit_drawing()
        super()._set_x(col)

    def _set_y(self, col: str) -> None:
        """При смене колонки Y — сначала выходим из режима рисования."""
        self.exit_drawing()
        super()._set_y(col)

    def toggle_drawing(self) -> None:
        """Включает или выключает режим рисования по нажатию кнопки."""
        if self.drawing_mode:
            self.exit_drawing()
        else:
            self.drawing_mode = True
            # Кнопка визуально вдавливается — сигнализирует об активном режиме
            self.draw_btn.configure(
                relief="sunken",
                bg="#2d6a2d",
                fg="#ffffff"
            )
            self.canvas.configure(cursor="pencil")

    def exit_drawing(self) -> None:
        """Деактивирует режим рисования, возвращает кнопку и курсор в исходный вид."""
        self.drawing_mode = False
        self.dragging = False
        if hasattr(self, "draw_btn"):
            self.draw_btn.configure(
                relief="flat",
                bg="#f0f7f0",
                fg="#2d6a2d"
            )
        if hasattr(self, "canvas"):
            self.canvas.configure(cursor="")

    def pick_color(self) -> None:
        """Открывает стандартный диалог выбора цвета и обновляет кнопку-квадрат."""
        result = colorchooser.askcolor(color=self.brush_color, parent=self)
        if result and result[1]:
            self.brush_color = result[1]
            # Обновляем цвет кнопки, чтобы всегда отображать текущий выбор
            self.color_btn.configure(bg=self.brush_color)

    def set_width(self, value: str) -> None:
        """Обновляет толщину кисти при движении ползунка."""
        self.brush_width = int(float(value))

    def start_stroke(self, event) -> None:
        """
        Нажатие левой кнопки мыши — начало штриха.
        Сохраняет копию слоя для возможной отмены через Ctrl+Z.
        """
        if not self.drawing_mode:
            return
        self.dragging = True
        # Сохраняем состояние overlay до штриха — для отмены
        self.prev_overlay = self.overlay.copy()
        self.last_pt = (event.x, event.y)
        # Ставим квадратную точку в месте нажатия
        self._stamp(event.x, event.y)

    def continue_stroke(self, event) -> None:
        """
        Движение мыши с удержанной кнопкой — рисование линии.
        Линия наносится на слой overlay с текущим цветом и толщиной.
        """
        if not self.drawing_mode or not self.dragging:
            return
        pen = ImageDraw.Draw(self.overlay)
        pen.line(
            [self.last_pt, (event.x, event.y)],
            fill=self.brush_color,
            width=self.brush_width
        )
        self.last_pt = (event.x, event.y)
        self._merge_layers()

    def finish_stroke(self, _event) -> None:
        """Отпускание кнопки мыши — штрих завершён."""
        self.dragging = False

    def undo(self, _event=None) -> None:
        """
        Ctrl+Z — восстанавливает overlay до состояния перед последним штрихом.
        Работает только если мышь не удержана и есть сохранённое состояние.
        Отменить можно лишь один последний штрих.
        """
        if self.dragging or self.prev_overlay is None:
            return
        self.overlay = self.prev_overlay.copy()
        self.prev_overlay = None   # После отмены повторный Ctrl+Z не работает
        self._merge_layers()

    def _stamp(self, x: int, y: int) -> None:
        """Рисует квадратную точку в заданных координатах (при нажатии без движения)."""
        pen = ImageDraw.Draw(self.overlay)
        r = self.brush_width // 2
        pen.rectangle(
            (x - r, y - r, x + r, y + r),
            fill=self.brush_color
        )
        self._merge_layers()

    def _merge_layers(self) -> None:
        """
        Накладывает прозрачный слой рисунка на базовый график
        через alpha_composite и обновляет изображение на холсте.
        Результат сохраняется в self._image — для последующего сохранения в файл.
        """
        merged = Image.alpha_composite(
            self.base_image.convert("RGBA"),
            self.overlay
        ).convert("RGB")

        # Обновляем self._image — при сохранении берётся именно оно
        self._image = merged
        self._photo = ImageTk.PhotoImage(merged)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self._photo, anchor="nw")


if __name__ == "__main__":
    DrawWindow().mainloop()
