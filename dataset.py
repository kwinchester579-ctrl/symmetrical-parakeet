"""
Модуль загрузки и анализа датасета.
Автор: Худякова Екатерина Алексеевна 
Студенческий ID: 70229039

При импорте модуля автоматически загружается файл dataset.csv
и создаётся глобальный объект df. Вывод в консоль и файл
происходит только при прямом запуске через __main__.

Датасет содержит характеристики музыкальных треков (50 записей, 14 колонок).
Числовые колонки: danceability, energy, loudness, speechiness,
                  acousticness, valence, tempo, duration_ms
Категориальные:   key, mode
Служебные:        Unnamed: 0, title, artist/s, time_signature
"""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import pandas as pd


# Пути к файлам — всегда рядом со скриптом
DATA_FILE = Path(__file__).with_name("dataset.csv")
REPORT_FILE = Path(__file__).with_name("report.txt")

# Загрузка таблицы при импорте модуля — нужна другим модулям
df = pd.read_csv(DATA_FILE)

# Служебные колонки — не участвуют в анализе
SERVICE_COLUMNS = ["Unnamed: 0", "title", "artist/s", "time_signature"]

# Числовые (счётные) колонки — для них среднее и отклонение имеют смысл
NUMERIC_COLUMNS = [
    "danceability",
    "energy",
    "loudness",
    "speechiness",
    "acousticness",
    "valence",
    "tempo",
    "duration_ms",
]

# Категориальные колонки — принимают значения из заранее заданного набора
# key: тональность (0-11, соответствует нотам), mode: мажор/минор (0 или 1)
CATEGORY_COLUMNS = ["key", "mode"]


def _capture_info() -> str:
    """Перехватывает стандартный вывод df.info() в строку."""
    buffer = StringIO()
    with redirect_stdout(buffer):
        df.info()
    return buffer.getvalue().rstrip()


def _build_numeric_summary() -> str:
    """Формирует строку со средним, медианой и стандартным отклонением числовых колонок."""
    lines = ["Колонка> среднее; медиана; отклонение"]
    for col in NUMERIC_COLUMNS:
        series = df[col]
        lines.append(
            f"{col}> {series.mean():.2f}; {series.median():.2f}; {series.std():.2f}"
        )
    return "\n".join(lines)


def _build_category_summary() -> str:
    """Формирует строку с частотным распределением категориальных колонок."""
    blocks = []
    for col in CATEGORY_COLUMNS:
        blocks.append(col)
        blocks.append(str(df[col].value_counts().rename_axis(None)))
    return "\n".join(blocks)


def build_report() -> str:
    """Собирает все блоки анализа в единый текст отчёта."""
    parts = [
        str(df.shape),
        _capture_info(),
        str(df.isna().sum()),
        _build_numeric_summary(),
        _build_category_summary(),
    ]
    return "\n".join(parts)


def write_report() -> str:
    """Сохраняет отчёт в файл report.txt и возвращает его содержимое."""
    text = build_report()
    REPORT_FILE.write_text(text, encoding="utf-8")
    return text


if __name__ == "__main__":
    # Вывод в консоль и запись в файл только при прямом запуске
    report_text = write_report()
    print(report_text)
