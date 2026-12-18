from contextlib import suppress
from datetime import datetime, timedelta


def process_response(response: dict) -> dict:
    # STATUS → человекочитаемый
    status = response.get("STATUS")
    if status == 'S':
        response['STATUS'] = 'success'
    elif status == 'E':
        response['STATUS'] = 'error'
    else:
        response['STATUS'] = None

    # Рекурсивная обработка
    for key, value in list(response.items()):
        if isinstance(value, dict):
            response[key] = process_response(value)
            continue

        # Обработка строк
        if isinstance(value, str):
            value = value.strip()
            response[key] = value

            # Прямые замены строк → bool/None
            if value in ('true', 'enable', 'Alive', 'Y'):
                response[key] = True
            elif value in ('false', 'disable', 'Dead', 'N'):
                response[key] = False
            elif value == '':
                response[key] = None
            else:
                # Числа
                if value.isdigit():
                    response[key] = int(value)
                else:
                    with suppress(ValueError):
                        response[key] = float(value)

        # --- Специальные преобразования по ключу ---
        current = response[key]

        # Uptime и Elapsed → timedelta (но Elapsed у вас float, оставим как есть)
        if key == 'Uptime' and isinstance(current, (int, float)):
            response[key] = timedelta(seconds=int(current))

        # Hash Stable → bool (если ещё не обработан)
        elif key == 'Hash Stable' and isinstance(current, str):
            response[key] = current.lower() == 'true'

        # When → datetime (на верхнем уровне)
        elif key == 'When' and isinstance(current, (int, float)):
            response[key] = datetime.fromtimestamp(current)

    return response