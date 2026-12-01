import subprocess
import threading
import time
import sys

try:
    import keyboard
except ImportError:
    print("Установите библиотеку: pip install keyboard")
    sys.exit(1)

WINDOW_COUNT = 50
OPEN_DELAY = 0.1
HOTKEY_TO_CLOSE = "space"

stop_event = threading.Event()
procs = []
procs_lock = threading.Lock()


def open_cmd_windows(count):
    opened = 0

    for i in range(count):
        if stop_event.is_set():
            break

        try:
            p = subprocess.Popen("cmd", creationflags=subprocess.CREATE_NEW_CONSOLE)
            with procs_lock:
                procs.append(p)
            opened += 1
        except OSError as e:
            print(f"Не удалось открыть окно {i + 1}: {e}")

        time.sleep(OPEN_DELAY)

    print(f"Открыто окон: {opened} из {count}")


def close_cmd_windows():
    if stop_event.is_set():
        return

    stop_event.set()

    with procs_lock:
        snapshot = list(procs)

    for p in snapshot:
        if p.poll() is None:
            try:
                p.terminate()
            except Exception as e:
                print(f"Ошибка terminate(): {e}")

    deadline = time.time() + 2.0

    for p in snapshot:
        remaining = deadline - time.time()

        if remaining <= 0:
            break

        try:
            p.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            try:
                p.kill()
            except Exception:
                pass

    closed = sum(1 for p in snapshot if p.poll() is not None)
    print(f"Закрыто окон: {closed}")


def wait_for_hotkey():
    print(f"Нажмите {HOTKEY_TO_CLOSE.upper()}, чтобы закрыть все окна.")

    try:
        keyboard.wait(HOTKEY_TO_CLOSE)
    except Exception as e:
        print(f"Ошибка отслеживания клавиши: {e}")
        return

    close_cmd_windows()


def main():
    print("Запуск программы.")

    hotkey_thread = threading.Thread(target=wait_for_hotkey, daemon=True)
    hotkey_thread.start()

    try:
        open_cmd_windows(WINDOW_COUNT)

        if not stop_event.is_set():
            print(f"Все окна открыты. Нажмите {HOTKEY_TO_CLOSE.upper()}, чтобы закрыть их.")
            hotkey_thread.join()

    except KeyboardInterrupt:
        print("\nПрограмма прервана пользователем (Ctrl+C).")
        close_cmd_windows()

    finally:
        if not stop_event.is_set():
            close_cmd_windows()

        try:
            keyboard.unhook_all()
        except Exception:
            pass

        print("Программа завершена.")


if __name__ == "__main__":
    main()
