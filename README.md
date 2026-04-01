# Constructing_an_interpolating_cubic_spline

Проект для лабораторной работы по вычислительным методам с той же общей архитектурой, что и в эталонном проекте:
- C++ backend собирается через `CMake`, получает входной `JSON` и пишет `CSV`/`JSON`;
- UI на `Python + Tkinter + Matplotlib` запускает backend, показывает таблицы и строит графики.

Вариант 6:
- `a = 1`
- `b = pi`
- `f(x) = sin(x + 1) / x`

Дополнительно реализованы:
- тестовая функция `phi(x)` на `[-1, 1]`;
- основная функция `f(x)` на `[1, pi]`;
- осциллирующая функция `f(x) + cos(10x)`;
- поиск числа участков `n`, при котором `max |F - S| <= 1e-6`;
- анализ сходимости для функции, первой и второй производных.

## Структура

```text
.
├── CMakeLists.txt
├── include/
│   ├── models.hpp
│   └── solver.hpp
├── src/
│   ├── main.cpp
│   └── solver.cpp
├── ui/
│   ├── app.py
│   └── requirements.txt
├── input_examples/
│   ├── default_input.json
│   └── quick_input.json
├── docs/
│   └── report_template.md
└── run.ps1
```

## Быстрый запуск

Из корня проекта:

```powershell
.\run.ps1 -Mode run
```

Полезные режимы:
- `.\run.ps1 -Mode build` - только собрать backend;
- `.\run.ps1 -Mode run` - полный расчет с `input_examples/default_input.json`;
- `.\run.ps1 -Mode quick` - быстрый расчет с уменьшенными сетками;
- `.\run.ps1 -Mode ui` - установить зависимости UI и открыть интерфейс.

## Сборка backend вручную

```powershell
cmake -S . -B build
cmake --build build --config Release
```

Ожидаемый исполняемый файл:
- `build/Release/spline_solver.exe`

## Запуск backend вручную

```powershell
.\build\Release\spline_solver.exe .\input_examples\default_input.json .\output
```

## Формат входного JSON

```json
{
  "testSegments": 4,
  "baseSegments": 16,
  "controlMultiplier": 20,
  "tolerance": 1e-6,
  "convergenceSegments": [8, 16, 32, 64, 128, 256],
  "searchStartSegments": 8,
  "searchMultiplier": 2,
  "searchMaxSegments": 4096,
  "includeSecondDerivative": true
}
```

Backend пишет:
- `result.json` - полный набор результатов для UI;
- `*_coefficients.csv` - коэффициенты сплайна;
- `*_comparison.csv` - таблицы сравнения функции и сплайна;
- `*_second_derivative.csv` - сравнение вторых производных;
- `convergence_main.csv`, `convergence_oscillatory.csv`;
- `table4_overview.csv`.
