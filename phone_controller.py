#!/usr/bin/env python3
"""
Phone Controller - запускает scrcpy для трансляции экрана телефона
"""

import subprocess
import sys
import os


def check_scrcpy():
    """Проверить установлен ли scrcpy"""
    try:
        result = subprocess.run(['scrcpy', '--version'], capture_output=True, text=True)
        return result.returncode == 0
    except FileNotFoundError:
        return False


def check_adb():
    """Проверить установлен ли ADB"""
    try:
        result = subprocess.run(['adb', 'version'], capture_output=True, text=True)
        return result.returncode == 0
    except FileNotFoundError:
        return False


def pair_device(ip: str, port: str, code: str) -> bool:
    """Сопряжение с устройством"""
    print(f"Сопряжение с {ip}:{port}...")
    result = subprocess.run(
        ['adb', 'pair', f'{ip}:{port}', code],
        capture_output=True, text=True
    )
    output = result.stdout + result.stderr
    print(output)
    return 'successfully paired' in output.lower()


def connect_device(ip: str, port: str) -> bool:
    """Подключение к устройству"""
    print(f"Подключение к {ip}:{port}...")
    result = subprocess.run(
        ['adb', 'connect', f'{ip}:{port}'],
        capture_output=True, text=True
    )
    output = result.stdout + result.stderr
    print(output)
    return 'connected' in output.lower()


def list_cameras(device: str = None):
    """Показать список доступных камер"""
    cmd = ['scrcpy', '--list-cameras']
    if device:
        cmd.extend(['-s', device])
    result = subprocess.run(cmd, capture_output=True, text=True)
    print(result.stdout + result.stderr)


def ask_camera_zoom():
    """Спросить про зум/кроп камеры"""
    print("\nВыберите кроп камеры (обрезка краёв для зума):")
    print("  1. Без кропа (полный кадр) [рекомендуется]")
    print("  2. 16:9 (широкий)")
    print("  3. 4:3 (стандартный)")
    print("  4. 1:1 (квадрат)")
    print("  5. Свой (например 2.35:1)")
    print("\n  ⚠ Кроп может не работать если камера не поддерживает")
    
    zoom_choice = input("\nМасштаб [1]: ").strip() or '1'
    
    zoom_map = {
        '1': None,
        '2': '16:9',
        '3': '4:3',
        '4': '1:1',
    }
    
    if zoom_choice == '5':
        custom = input("Введите соотношение (например 2.35:1): ").strip()
        return custom if custom else None
    
    return zoom_map.get(zoom_choice)


def ask_camera_orientation():
    """Спросить про ориентацию/поворот камеры"""
    print("\nПоворот изображения:")
    print("  1. Без поворота")
    print("  2. Повернуть вправо (90°)")
    print("  3. Повернуть влево (270°)")
    print("  4. Перевернуть (180°)")
    
    orient_choice = input("\nПоворот [1]: ").strip() or '1'
    
    # scrcpy использует --orientation для поворота
    orient_map = {
        '1': None,
        '2': '90',      # вправо
        '3': '270',     # влево
        '4': '180',     # перевернуть
    }
    
    return orient_map.get(orient_choice)


def build_scrcpy_cmd(device: str = None, mode: str = 'normal', camera_id: str = None, camera_ar: str = None, orientation: str = None, window_title: str = None):
    """Построить команду scrcpy"""
    
    if mode == 'camera':
        title = window_title or f'Camera {device}' if device else 'Phone Camera'
        cmd = [
            'scrcpy',
            '--video-source=camera',
            '--max-fps=30',
            '--video-bit-rate=8M',
            f'--window-title={title}',
            '--no-audio',
        ]
        
        if camera_id:
            cmd.append(f'--camera-id={camera_id}')
        else:
            cmd.append('--camera-facing=back')
        
        if camera_ar:
            cmd.append(f'--camera-ar={camera_ar}')
        
        if orientation:
            cmd.append(f'--orientation={orientation}')
    elif mode == 'screen_off':
        title = window_title or f'Phone {device} (Screen Off)' if device else 'Phone (Screen Off)'
        cmd = [
            'scrcpy',
            '--max-fps=60',
            '--video-bit-rate=8M',
            f'--window-title={title}',
            '--keyboard=uhid',
            '--mouse=uhid',
            '--turn-screen-off',
            '--stay-awake',
        ]
    else:
        title = window_title or f'Phone {device}' if device else 'Phone'
        cmd = [
            'scrcpy',
            '--max-fps=60',
            '--video-bit-rate=8M',
            f'--window-title={title}',
            '--keyboard=uhid',
            '--mouse=uhid',
        ]
    
    if device:
        cmd.extend(['-s', device])
    
    return cmd


def start_scrcpy(device: str = None, mode: str = 'normal', camera_id: str = None, camera_ar: str = None, orientation: str = None, background: bool = False):
    """Запустить scrcpy
    
    mode:
        'normal' - обычная трансляция экрана
        'screen_off' - управление с выключенным экраном телефона
        'camera' - трансляция задней камеры
    camera_ar:
        Соотношение сторон для кропа/зума камеры (например '1:1', '16:9', '4:3')
    orientation:
        Поворот изображения (90, 180, 270)
    background:
        Запустить в фоне (для мультиустройств)
    """
    
    if mode == 'camera':
        print(f"\nЗапуск трансляции камеры {device or ''}...")
    elif mode == 'screen_off':
        print(f"\nЗапуск управления {device or ''} (экран выключен)...")
    else:
        print(f"\nЗапуск трансляции экрана {device or ''}...")
    
    if not background:
        print("Управление:")
        print("  - Клик мышью = тап")
        print("  - Перетаскивание = свайп")
        print("  - Колёсико = скролл")
        print("  - Правый клик = назад")
        print("  - Средний клик = домой")
        print("  - Ctrl+C = выход\n")
    
    cmd = build_scrcpy_cmd(device, mode, camera_id, camera_ar, orientation)
    
    if background:
        return subprocess.Popen(cmd)
    else:
        subprocess.run(cmd)
        return None


def start_multi_devices(configs: list):
    """Запустить несколько устройств параллельно
    
    configs: список словарей с параметрами для каждого устройства
    """
    processes = []
    
    print("\nЗапуск нескольких устройств...")
    print("Управление:")
    print("  - Ctrl+C = выход из всех\n")
    
    for config in configs:
        proc = start_scrcpy(
            device=config.get('device'),
            mode=config.get('mode', 'normal'),
            camera_id=config.get('camera_id'),
            camera_ar=config.get('camera_ar'),
            orientation=config.get('orientation'),
            background=True
        )
        if proc:
            processes.append(proc)
    
    # Ждём завершения всех процессов
    try:
        for proc in processes:
            proc.wait()
    except KeyboardInterrupt:
        print("\nОстановка всех трансляций...")
        for proc in processes:
            proc.terminate()


def add_wifi_device() -> str:
    """Добавить новое устройство по Wi-Fi"""
    print("\n--- Добавление устройства по Wi-Fi ---")
    print("На телефоне: Настройки → Для разработчиков → Беспроводная отладка")
    
    ip = input("\nIP телефона: ").strip()
    if not ip:
        print("IP не указан")
        return None
    
    pair_port = input("Порт сопряжения (из 'Сопрячь устройство', или Enter если уже сопряжено): ").strip()
    
    if pair_port:
        code = input("Код сопряжения: ").strip()
        if code:
            if not pair_device(ip, pair_port, code):
                print("❌ Ошибка сопряжения")
                return None
            print("✓ Сопряжение успешно")
    
    conn_port = input("Порт подключения (с главного экрана Беспроводной отладки): ").strip()
    if not conn_port:
        print("Порт не указан")
        return None
    
    if connect_device(ip, conn_port):
        return f"{ip}:{conn_port}"
    else:
        print("❌ Ошибка подключения")
        return None


def disconnect_device(device: str) -> bool:
    """Отключить устройство"""
    print(f"Отключение {device}...")
    result = subprocess.run(
        ['adb', 'disconnect', device],
        capture_output=True, text=True
    )
    output = result.stdout + result.stderr
    print(output)
    return 'disconnected' in output.lower()


def remove_device(devices: list) -> list:
    """Удалить устройство из списка"""
    print("\n--- Удаление устройства ---")
    print("Выберите устройство для удаления:")
    for i, d in enumerate(devices, 1):
        print(f"  {i}. {d}")
    print("  0. Отмена")
    
    choice = input("\nНомер устройства: ").strip()
    
    try:
        idx = int(choice) - 1
        if idx == -1:  # Отмена
            return devices
        if 0 <= idx < len(devices):
            device = devices[idx]
            # Отключаем только Wi-Fi устройства (содержат :)
            if ':' in device:
                disconnect_device(device)
            devices.pop(idx)
            print(f"✓ Устройство {device} удалено")
    except:
        print("Неверный выбор")
    
    return devices


def select_multiple_devices(devices: list) -> list:
    """Выбрать несколько устройств для подключения"""
    print("\n--- Выбор устройств ---")
    print("Введите номера устройств через запятую или пробел")
    print("Например: 1,3 или 1 2 3")
    print()
    for i, d in enumerate(devices, 1):
        print(f"  {i}. {d}")
    
    choice = input("\nУстройства: ").strip()
    
    # Парсим ввод (поддержка запятых и пробелов)
    choice = choice.replace(',', ' ')
    nums = choice.split()
    
    selected = []
    for num in nums:
        try:
            idx = int(num.strip()) - 1
            if 0 <= idx < len(devices):
                if devices[idx] not in selected:
                    selected.append(devices[idx])
        except:
            pass
    
    if selected:
        print(f"\n✓ Выбрано устройств: {len(selected)}")
        for d in selected:
            print(f"  - {d}")
    else:
        print("Устройства не выбраны")
    
    return selected


def configure_device_session(device: str, devices: list):
    """Настроить сессию для одного устройства"""
    print(f"\n--- Настройка {device} ---")
    
    print("\nВыберите режим:")
    print("  1. Обычная трансляция экрана")
    print("  2. Управление с выключенным экраном")
    print("  3. Трансляция задней камеры")
    print("  4. Показать список камер и выбрать")
    
    mode_choice = input("\nРежим [1]: ").strip() or '1'
    
    config = {'device': device}
    
    if mode_choice == '4':
        list_cameras(device)
        camera_id = input("\nВведите ID камеры (только номер): ").strip() or None
        if camera_id and '--camera-id=' in camera_id:
            camera_id = camera_id.replace('--camera-id=', '')
        config['mode'] = 'camera'
        config['camera_id'] = camera_id
        config['camera_ar'] = ask_camera_zoom()
        config['orientation'] = ask_camera_orientation()
    elif mode_choice == '3':
        config['mode'] = 'camera'
        config['camera_ar'] = ask_camera_zoom()
        config['orientation'] = ask_camera_orientation()
    elif mode_choice == '2':
        config['mode'] = 'screen_off'
    else:
        config['mode'] = 'normal'
    
    return config


def main():
    print("=" * 50)
    print("  Phone Controller (scrcpy)")
    print("=" * 50)
    
    # Проверяем зависимости
    if not check_adb():
        print("\n❌ ADB не установлен!")
        print("   Установите: brew install android-platform-tools")
        sys.exit(1)
    
    if not check_scrcpy():
        print("\n❌ scrcpy не установлен!")
        print("   Установите: brew install scrcpy")
        sys.exit(1)
    
    print("\n✓ ADB установлен")
    print("✓ scrcpy установлен")
    
    # Проверяем подключённые устройства
    result = subprocess.run(['adb', 'devices'], capture_output=True, text=True)
    devices = [l.split()[0] for l in result.stdout.strip().split('\n')[1:] if '\tdevice' in l]
    
    if devices:
        print(f"\n✓ Найдено устройств: {len(devices)}")
        for i, d in enumerate(devices, 1):
            print(f"  {i}. {d}")
        
        # Цикл управления устройствами
        while True:
            # Предложить добавить/удалить устройство или мультирежим
            print(f"\n  +. Добавить устройство по Wi-Fi")
            print(f"  -. Удалить устройство")
            if len(devices) > 1:
                print(f"  A. Подключить ВСЕ устройства одновременно")
                print(f"  M. Выбрать несколько устройств")
            
            choice = input("\nВыберите устройство (номер, +, -, A или M): ").strip().upper()
            
            # Добавление нового устройства по Wi-Fi
            if choice == '+':
                new_device = add_wifi_device()
                if new_device:
                    devices.append(new_device)
                    print(f"\n✓ Устройство добавлено: {new_device}")
                # Показать обновлённый список
                print(f"\n✓ Найдено устройств: {len(devices)}")
                for i, d in enumerate(devices, 1):
                    print(f"  {i}. {d}")
                continue
            
            # Удаление устройства
            if choice == '-':
                devices = remove_device(devices)
                if not devices:
                    print("\n⚠ Нет подключённых устройств")
                    sys.exit(0)
                # Показать обновлённый список
                print(f"\n✓ Найдено устройств: {len(devices)}")
                for i, d in enumerate(devices, 1):
                    print(f"  {i}. {d}")
                continue
            
            # Выход из цикла для обработки выбора
            break
            
        if choice == 'A' and len(devices) > 1:
            # Все устройства
            configs = []
            for device in devices:
                config = configure_device_session(device, devices)
                configs.append(config)
            
            start_multi_devices(configs)
            return
        
        if choice == 'M' and len(devices) > 1:
            # Выбрать несколько устройств
            selected_devices = select_multiple_devices(devices)
            if selected_devices:
                configs = []
                for device in selected_devices:
                    config = configure_device_session(device, devices)
                    configs.append(config)
                
                start_multi_devices(configs)
            return
        
        try:
            idx = int(choice) - 1
            if 0 <= idx < len(devices):
                selected = devices[idx]
            else:
                selected = next((d for d in devices if ':' in d), devices[0])
        except:
            selected = next((d for d in devices if ':' in d), devices[0])
        
        print(f"\nИспользую: {selected}")
        
        # Выбор режима
        print("\nВыберите режим:")
        print("  1. Обычная трансляция экрана")
        print("  2. Управление с выключенным экраном (экономия батареи)")
        print("  3. Трансляция задней камеры")
        print("  4. Показать список камер")
        
        mode_choice = input("\nРежим [1]: ").strip() or '1'
        
        if mode_choice == '4':
            list_cameras(selected)
            camera_id = input("\nВведите ID камеры (только номер, например 2): ").strip() or None
            if camera_id and '--camera-id=' in camera_id:
                camera_id = camera_id.replace('--camera-id=', '')
            camera_ar = ask_camera_zoom()
            orientation = ask_camera_orientation()
            start_scrcpy(selected, 'camera', camera_id, camera_ar, orientation)
        elif mode_choice == '3':
            camera_ar = ask_camera_zoom()
            orientation = ask_camera_orientation()
            start_scrcpy(selected, 'camera', camera_ar=camera_ar, orientation=orientation)
        else:
            mode_map = {'1': 'normal', '2': 'screen_off'}
            mode = mode_map.get(mode_choice, 'normal')
            start_scrcpy(selected, mode)
    else:
        print("\n⚠ Нет подключённых устройств")
        print("\nДля подключения по Wi-Fi (Wireless Debugging):")
        
        ip = input("\n1. Введите IP телефона: ").strip()
        if not ip:
            print("IP не указан")
            sys.exit(1)
        
        pair_port = input("2. Порт сопряжения (из 'Сопрячь устройство'): ").strip()
        code = input("3. Код сопряжения: ").strip()
        
        if pair_port and code:
            if not pair_device(ip, pair_port, code):
                print("❌ Ошибка сопряжения")
                sys.exit(1)
            print("✓ Сопряжение успешно")
        
        conn_port = input("4. Порт подключения (с главного экрана Беспроводной отладки): ").strip()
        if not conn_port:
            print("Порт не указан")
            sys.exit(1)
        
        if connect_device(ip, conn_port):
            print("✓ Подключено")
            
            # Выбор режима
            print("\nВыберите режим:")
            print("  1. Обычная трансляция экрана")
            print("  2. Управление с выключенным экраном (экономия батареи)")
            print("  3. Трансляция задней камеры")
            print("  4. Показать список камер")
            
            mode_choice = input("\nРежим [1]: ").strip() or '1'
            
            if mode_choice == '4':
                list_cameras()
                camera_id = input("\nВведите ID камеры (только номер, например 2): ").strip() or None
                # Извлекаем только номер если пользователь ввёл --camera-id=X
                if camera_id and '--camera-id=' in camera_id:
                    camera_id = camera_id.replace('--camera-id=', '')
                camera_ar = ask_camera_zoom()
                orientation = ask_camera_orientation()
                start_scrcpy(mode='camera', camera_id=camera_id, camera_ar=camera_ar, orientation=orientation)
            elif mode_choice == '3':
                camera_ar = ask_camera_zoom()
                orientation = ask_camera_orientation()
                start_scrcpy(mode='camera', camera_ar=camera_ar, orientation=orientation)
            else:
                mode_map = {'1': 'normal', '2': 'screen_off'}
                mode = mode_map.get(mode_choice, 'normal')
                start_scrcpy(mode=mode)
        else:
            print("❌ Ошибка подключения")
            sys.exit(1)


if __name__ == '__main__':
    main()
