import json
import secrets
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
from karkas_19_spravochnik import load_history, JOURNAL_PATH

def frames(history, journal):
    key = secrets.token_hex(6)
    rows = [('H', line) for line in history] + [('J', line) for line in journal]
    total = len(rows)
    def encode(index, kind, value=''):
        return json.dumps(['dogovor19', key, index, total, kind, value],
                          ensure_ascii=False, separators=(',', ':'))
    return [encode(0, 'start')] + [
        encode(i, kind, line) for i, (kind, line) in enumerate(rows, 1)
    ] + [encode(total+1, 'end')]

def show_codes(parent):
    try:
        import qrcode
        from PIL import ImageTk
        history = load_history()
        journal = JOURNAL_PATH.read_text(encoding='utf-8-sig').splitlines() if JOURNAL_PATH.exists() else []
        data = frames(history, journal)
    except (ImportError, ValueError, OSError) as exc:
        messagebox.showerror('Передача', str(exc))
        return
    window = tk.Toplevel(parent)
    window.title('Передать на телефон')
    caption = ttk.Label(window, font=('Segoe UI', 14))
    caption.pack()
    picture = ttk.Label(window)
    picture.pack()
    ttk.Button(window, text='Остановить', command=window.destroy).pack(pady=8)
    def display(i):
        try:
            code = qrcode.QRCode(box_size=1)
            code.add_data(data[i])
            image = code.make_image().get_image()
        except (ValueError, OverflowError, qrcode.exceptions.DataOverflowError):
            messagebox.showerror('Передача', 'Слишком длинная запись № '+str(i), parent=window)
            window.destroy()
            return
        size = image.width * max(1, min(520, window.winfo_screenheight()-180)//image.width)
        picture.image = ImageTk.PhotoImage(image.resize((size, size), 0))
        picture.configure(image=picture.image)
        label = 'Начало' if i == 0 else 'Конец' if i == len(data)-1 else f'Кусок {i} из {len(data)-2}'
        caption.configure(text=label)
        window.after(2000, display, (i+1)%len(data))
    display(0)
