import tkinter as tk
from tkinter import ttk
import sqlite3
from tkinter import messagebox
from datetime import datetime
import pyperclip
import os

conn = None
cursor = None

# Stavi svoj stvarni logo (npr. StillVil) u isti folder kao ova skripta,
# pod ovim imenom — aplikacija će ga automatski prikazati u zaglavlju.
# Podržani formati: .png, .gif, .ppm (ako je instaliran Pillow, radi i .jpg)
LOGO_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo.png")

# ============================
#   PALETA BOJA / STIL — zeleno-narančasto, u skladu sa StillVil logom
# ============================
COLOR_BG = "#cfe3bd"                 # topla, zasićenija zelena pozadina
COLOR_CARD = "#eef6e3"               # blago zelenkasta "kartica" umjesto bijele
COLOR_CARD_ALT = "#dcecc9"           # nijansa za naizmjenične sekcije
COLOR_HEADER_BG = "#16321c"          # tamno-zelena, ista obitelj kao logo
COLOR_HEADER_BG_2 = "#234a2c"
COLOR_PRIMARY = "#e8720c"            # narančasti akcent (iz logotipa)
COLOR_PRIMARY_DARK = "#c85f08"
COLOR_ACCENT_GREEN = "#3f8f3f"       # zeleni akcent (iz logotipa)
COLOR_TEXT = "#1e2b17"
COLOR_TEXT_LIGHT = "#f5f6f8"
COLOR_MUTED = "#4b5c3f"
COLOR_MUTED_LIGHT = "#c3d9b3"
COLOR_BORDER = "#9dc17f"

STATUS_COLORS = {
    "zaprimljeno": "#6b7c5a",
    "radni": "#d1442f",
    "nedovršeno": "#e8a20c",
    "završeno": "#3f8f3f",
    "svi": "#e8720c",
}

FONT_BASE = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
FONT_HEADER = ("Segoe UI", 16, "bold")
FONT_SMALL = ("Segoe UI", 9)


def init_db():
    global conn, cursor
    conn = sqlite3.connect('poslovi.db')
    cursor = conn.cursor()

    cursor.execute(''' 
    CREATE TABLE IF NOT EXISTS poslovi (
        id INTEGER PRIMARY KEY,
        ime_kolege TEXT,
        ime_firme TEXT,
        tip_stroja TEXT,
        model_stroja TEXT,
        serijski_broj TEXT,
        vrsta_kvara TEXT,
        lokacija TEXT,
        kontakt TEXT,
        ugrađeni_dijelovi TEXT,
        datum TEXT,
        status TEXT
    ) 
    ''')
    conn.commit()


def parsiraj_datum(datum_str):
    """Pokuša parsirati datum u nekom od poznatih formata. Vraća datetime ili None."""
    for fmt in ("%d-%m-%Y %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%d-%m-%Y"):
        try:
            return datetime.strptime(datum_str, fmt)
        except (ValueError, TypeError):
            continue
    return None


def prikazi_poslove(status_filter=None):
    for i in tree.get_children():
        tree.delete(i)

    if status_filter:
        cursor.execute("SELECT * FROM poslovi WHERE status LIKE ?", (status_filter,))
        folder_label.config(text=f"Trenutni prikaz: {status_filter.capitalize()}")
    else:
        cursor.execute("SELECT * FROM poslovi")
        folder_label.config(text="Trenutni prikaz: Svi poslovi")

    rows = cursor.fetchall()

    for idx, row in enumerate(rows):
        datum_str = row[10]
        status = row[11]

        # FIX DATUMA — podržava sve formate
        datum_obj = parsiraj_datum(datum_str)

        dana_proslo = (datetime.now() - datum_obj).days if datum_obj else 0

        # Bojanje samo za zaprimljeno i radni
        if status in ("zaprimljeno", "radni"):
            if dana_proslo >= 21:
                tag_color = "red"
            elif dana_proslo >= 14:
                tag_color = "orange"
            elif dana_proslo >= 7:
                tag_color = "yellow"
            else:
                tag_color = "white"
        else:
            tag_color = "white"

        base_tag = "gray" if idx % 2 else "white"
        final_tag = tag_color if tag_color != "white" else base_tag

        tree.insert("", "end", values=row, tags=final_tag)

    status_count.config(text=f"{len(rows)} zapis(a)")


def dodaj_posao():
    ime_kolege = entry_kolege.get()
    ime_firme = entry_firme.get()
    tip_stroja = entry_stroj.get()
    model_stroja = entry_model.get()
    serijski_broj = entry_serijski.get()
    vrsta_kvara = entry_kvar.get()
    lokacija = entry_lokacija.get()
    kontakt = entry_kontakt.get()
    ugrađeni_dijelovi = entry_ugrađeni_dijelovi.get()

    datum = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    status = "zaprimljeno"

    if all([ime_kolege, ime_firme, tip_stroja, model_stroja, serijski_broj,
            vrsta_kvara, lokacija, kontakt, ugrađeni_dijelovi]):

        cursor.execute('''
            INSERT INTO poslovi (ime_kolege, ime_firme, tip_stroja, model_stroja,
                                 serijski_broj, vrsta_kvara, lokacija, kontakt,
                                 ugrađeni_dijelovi, datum, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (ime_kolege, ime_firme, tip_stroja, model_stroja, serijski_broj,
              vrsta_kvara, lokacija, kontakt, ugrađeni_dijelovi, datum, status))

        conn.commit()
        prikazi_poslove()
        messagebox.showinfo("Uspjeh", "Posao je uspješno dodan.")
        ocisti_polja()
    else:
        messagebox.showerror("Greška", "Popunite sva polja!")


def premjesti_status(status):
    selected = tree.selection()
    if not selected:
        messagebox.showerror("Greška", "Nema odabranog posla!")
        return

    item_id = tree.item(selected)["values"][0]
    cursor.execute("UPDATE poslovi SET status=? WHERE id=?", (status, item_id))
    conn.commit()
    prikazi_poslove()


def trazi_poslove():
    def izvrsi():
        query = search_entry.get().strip()
        if not query:
            messagebox.showerror("Greška", "Unesite pojam!")
            return

        for i in tree.get_children():
            tree.delete(i)

        cursor.execute("""
            SELECT * FROM poslovi WHERE 
            ime_kolege LIKE ? OR ime_firme LIKE ? OR tip_stroja LIKE ? OR
            model_stroja LIKE ? OR serijski_broj LIKE ? OR vrsta_kvara LIKE ? OR
            lokacija LIKE ? OR kontakt LIKE ? OR ugrađeni_dijelovi LIKE ? OR
            status LIKE ?
        """, tuple([f"%{query}%"] * 10))

        rows = cursor.fetchall()
        for idx, row in enumerate(rows):
            tag = "white" if idx % 2 == 0 else "gray"
            tree.insert("", "end", values=row, tags=tag)

        folder_label.config(text=f"Rezultati pretrage: \"{query}\"")
        status_count.config(text=f"{len(rows)} zapis(a)")
        search_window.destroy()

    search_window = tk.Toplevel(root)
    search_window.title("Pretraga")
    search_window.geometry("380x160")
    search_window.config(bg=COLOR_CARD)
    search_window.resizable(False, False)

    tk.Label(search_window, text="Unesite pojam za pretragu:",
             font=FONT_BOLD, bg=COLOR_CARD, fg=COLOR_TEXT).pack(pady=(20, 8))
    search_entry = ttk.Entry(search_window, width=36, font=FONT_BASE)
    search_entry.pack(ipady=3)
    search_entry.focus_set()
    search_entry.bind("<Return>", lambda e: izvrsi())

    ttk.Button(search_window, text="Traži", style="Primary.TButton",
               command=izvrsi).pack(pady=16)


def kopiraj_podatke():
    selected = tree.selection()
    if not selected:
        messagebox.showerror("Greška", "Nema odabranog posla!")
        return

    item_id = tree.item(selected)["values"][0]

    cursor.execute("""
        SELECT ime_firme, kontakt, lokacija, vrsta_kvara,
               tip_stroja, model_stroja, serijski_broj
        FROM poslovi WHERE id=?
    """, (item_id,))
    podaci = cursor.fetchone()

    if not podaci:
        messagebox.showerror("Greška", "Nema podataka!")
        return

    ime_firme, kontakt, lokacija, vrsta_kvara, tip_stroja, model_stroja, serijski_broj = podaci

    tekst = (
        f"Firma: {ime_firme}\n"
        f"Kontakt: {kontakt}\n"
        f"Lokacija: {lokacija}\n"
        f"Tip stroja: {tip_stroja}\n"
        f"Model stroja: {model_stroja}\n"
        f"Serijski broj: {serijski_broj}\n"
        f"Vrsta kvara: {vrsta_kvara}"
    )

    try:
        pyperclip.copy(tekst)
    except Exception:
        root.clipboard_clear()
        root.clipboard_append(tekst)
        root.update()

    messagebox.showinfo("Kopirano", tekst)


def novi_posao_isti_vilicar():
    selected = tree.selection()
    if not selected:
        messagebox.showerror("Greška", "Nema odabranog posla!")
        return

    item_id = tree.item(selected)["values"][0]

    cursor.execute("""
        SELECT ime_kolege, ime_firme, tip_stroja, model_stroja,
               serijski_broj, lokacija, kontakt
        FROM poslovi WHERE id=?
    """, (item_id,))
    podaci = cursor.fetchone()
    if not podaci:
        messagebox.showerror("Greška", "Nema podataka!")
        return

    ime_kolege, ime_firme, tip_stroja, model_stroja, serijski_broj, lokacija, kontakt = podaci

    entry_kolege.delete(0, tk.END)
    entry_kolege.insert(0, ime_kolege)

    entry_firme.delete(0, tk.END)
    entry_firme.insert(0, ime_firme)

    entry_stroj.delete(0, tk.END)
    entry_stroj.insert(0, tip_stroja)

    entry_model.delete(0, tk.END)
    entry_model.insert(0, model_stroja)

    entry_serijski.delete(0, tk.END)
    entry_serijski.insert(0, serijski_broj)

    entry_lokacija.delete(0, tk.END)
    entry_lokacija.insert(0, lokacija)

    entry_kontakt.delete(0, tk.END)
    entry_kontakt.insert(0, kontakt)

    entry_kvar.delete(0, tk.END)
    entry_ugrađeni_dijelovi.delete(0, tk.END)

    messagebox.showinfo("Novi posao", "Podaci su popunjeni.\nUnesi novi kvar i spremi posao.")


def ocisti_polja():
    entry_kolege.delete(0, tk.END)
    entry_firme.delete(0, tk.END)
    entry_stroj.delete(0, tk.END)
    entry_model.delete(0, tk.END)
    entry_serijski.delete(0, tk.END)
    entry_kvar.delete(0, tk.END)
    entry_lokacija.delete(0, tk.END)
    entry_kontakt.delete(0, tk.END)
    entry_ugrađeni_dijelovi.delete(0, tk.END)


def uredi_posao():
    selected = tree.selection()
    if not selected:
        messagebox.showerror("Greška", "Nema odabranog posla!")
        return

    item_id = tree.item(selected)["values"][0]
    cursor.execute("SELECT * FROM poslovi WHERE id=?", (item_id,))
    posao = cursor.fetchone()

    win = tk.Toplevel(root)
    win.title("Uredi posao")
    win.config(bg=COLOR_CARD)
    win.resizable(True, True)

    tk.Label(win, text="Uredi posao", font=FONT_HEADER,
             bg=COLOR_CARD, fg=COLOR_TEXT).grid(
        row=0, column=0, columnspan=2, sticky="w", padx=20, pady=(20, 10))

    entries = []
    labels = [
        "Ime kolege", "Ime firme", "Tip stroja", "Model stroja",
        "Serijski broj", "Vrsta kvara", "Lokacija", "Kontakt", "Ugrađeni dijelovi"
    ]

    for i, lbl in enumerate(labels, start=1):
        tk.Label(win, text=lbl + ":", font=FONT_BASE, bg=COLOR_CARD, fg=COLOR_TEXT).grid(
            row=i, column=0, sticky="e", padx=(20, 8), pady=6)
        e = ttk.Entry(win, width=42, font=FONT_BASE)
        e.insert(0, posao[i])
        e.grid(row=i, column=1, sticky="w", padx=(0, 20), pady=6, ipady=3)
        entries.append(e)

    def spremi():
        values = [e.get() for e in entries]
        cursor.execute("""
            UPDATE poslovi SET 
            ime_kolege=?, ime_firme=?, tip_stroja=?, model_stroja=?, serijski_broj=?,
            vrsta_kvara=?, lokacija=?, kontakt=?, ugrađeni_dijelovi=?
            WHERE id=?
        """, (*values, item_id))
        conn.commit()
        prikazi_poslove()
        win.destroy()

    ttk.Button(win, text="Spremi promjene", style="Primary.TButton",
               command=spremi).grid(row=len(labels) + 1, column=0, columnspan=2, pady=20)

    # Automatski prilagodi veličinu prozora stvarnom sadržaju (da gumb
    # nikad ne bude odrezan), pa ga centriraj na ekranu. Ako je sadržaj
    # ipak viši od ekrana, ograniči na visinu ekrana - prozor je resizable
    # pa se uvijek može ručno povećati/smanjiti.
    win.update_idletasks()
    req_w = win.winfo_reqwidth() + 20
    req_h = win.winfo_reqheight() + 20
    screen_h = win.winfo_screenheight()
    screen_w = win.winfo_screenwidth()
    final_h = min(req_h, screen_h - 80)
    final_w = min(req_w, screen_w - 80)
    pos_x = (screen_w - final_w) // 2
    pos_y = (screen_h - final_h) // 2
    win.geometry(f"{final_w}x{final_h}+{pos_x}+{pos_y}")
    win.minsize(560, 400)


def izbrisi_posao():
    selected = tree.selection()
    if not selected:
        messagebox.showerror("Greška", "Nema odabranog posla!")
        return

    item_id = tree.item(selected)["values"][0]
    if messagebox.askyesno("Brisanje", "Sigurno želite izbrisati ovaj posao?"):
        cursor.execute("DELETE FROM poslovi WHERE id=?", (item_id,))
        conn.commit()
        prikazi_poslove()


def povijest_vilicara():
    selected = tree.selection()
    if not selected:
        messagebox.showerror("Greška", "Nema odabranog posla!")
        return

    item_id = tree.item(selected)["values"][0]
    cursor.execute("SELECT serijski_broj, tip_stroja, model_stroja FROM poslovi WHERE id=?", (item_id,))
    row = cursor.fetchone()
    if not row:
        messagebox.showerror("Greška", "Nema podataka!")
        return
    serijski_broj, tip_stroja, model_stroja = row

    if not serijski_broj or not serijski_broj.strip():
        messagebox.showerror("Greška", "Ovaj posao nema unesen serijski broj pa se povijest ne može pronaći.")
        return

    cursor.execute("SELECT * FROM poslovi WHERE serijski_broj=?", (serijski_broj,))
    poslovi_vilicara = cursor.fetchall()

    # Sortiraj kronološki, najnoviji prvi (nepoznati datumi idu na kraj)
    poslovi_vilicara.sort(
        key=lambda p: parsiraj_datum(p[10]) or datetime.min,
        reverse=True
    )

    win = tk.Toplevel(root)
    win.title(f"Povijest viličara — {serijski_broj}")
    win.config(bg=COLOR_BG)
    win.resizable(True, True)

    # ---------- ZAGLAVLJE KARTICE ----------
    header = tk.Frame(win, bg=COLOR_HEADER_BG)
    header.pack(fill="x")
    tk.Label(header, text=f"🚜  {tip_stroja or '—'}  {model_stroja or ''}".strip(),
             bg=COLOR_HEADER_BG, fg=COLOR_TEXT_LIGHT, font=FONT_HEADER).pack(
        anchor="w", padx=20, pady=(16, 2))
    tk.Label(header, text=f"Serijski broj: {serijski_broj}   •   {len(poslovi_vilicara)} zabilježen(ih) naloga",
             bg=COLOR_HEADER_BG, fg=COLOR_MUTED_LIGHT, font=FONT_SMALL).pack(
        anchor="w", padx=20, pady=(0, 16))

    # ---------- SCROLLABLE PODRUČJE S KARTICAMA POJEDINIH NALOGA ----------
    outer = tk.Frame(win, bg=COLOR_BG)
    outer.pack(fill="both", expand=True)

    canvas = tk.Canvas(outer, bg=COLOR_BG, highlightthickness=0)
    vsb = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    scroll_frame = tk.Frame(canvas, bg=COLOR_BG)

    scroll_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )
    canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
    canvas.configure(yscrollcommand=vsb.set)

    canvas.pack(side="left", fill="both", expand=True, padx=(16, 0), pady=12)
    vsb.pack(side="right", fill="y", pady=12)

    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    canvas.bind_all("<MouseWheel>", _on_mousewheel)
    win.bind("<Destroy>", lambda e: canvas.unbind_all("<MouseWheel>"))

    if not poslovi_vilicara:
        tk.Label(scroll_frame, text="Nema zabilježenih naloga.", bg=COLOR_BG,
                  fg=COLOR_MUTED, font=FONT_BASE).pack(padx=10, pady=10)

    for posao in poslovi_vilicara:
        (pid, ime_kolege, ime_firme, _tip, _model, _serijski, vrsta_kvara,
         lokacija, kontakt, ugradeni, datum, status) = posao

        status_boja = STATUS_COLORS.get(status, COLOR_MUTED)

        card = tk.Frame(scroll_frame, bg=COLOR_CARD, highlightbackground=COLOR_BORDER,
                         highlightthickness=1, bd=0)
        card.pack(fill="x", padx=(0, 16), pady=6)

        top_row = tk.Frame(card, bg=COLOR_CARD)
        top_row.pack(fill="x", padx=14, pady=(10, 4))
        tk.Label(top_row, text=datum, bg=COLOR_CARD, fg=COLOR_TEXT,
                  font=FONT_BOLD).pack(side="left")
        tk.Label(top_row, text=f"  {status.capitalize()}  ", bg=status_boja, fg="white",
                  font=FONT_SMALL).pack(side="right")
        tk.Label(top_row, text=f"#{pid}", bg=COLOR_CARD, fg=COLOR_MUTED,
                  font=FONT_SMALL).pack(side="right", padx=(0, 10))

        tk.Label(card, text=f"{ime_firme}  •  {ime_kolege}", bg=COLOR_CARD, fg=COLOR_TEXT,
                  font=FONT_BASE).pack(anchor="w", padx=14)

        tk.Label(card, text=f"Kvar: {vrsta_kvara}", bg=COLOR_CARD, fg=COLOR_TEXT,
                  font=FONT_BASE, wraplength=520, justify="left").pack(
            anchor="w", padx=14, pady=(4, 0))

        donji_red = tk.Frame(card, bg=COLOR_CARD)
        donji_red.pack(fill="x", padx=14, pady=(4, 10))
        tk.Label(donji_red, text=f"📍 {lokacija}    ☎ {kontakt}", bg=COLOR_CARD,
                  fg=COLOR_MUTED, font=FONT_SMALL).pack(side="left")
        if ugradeni and ugradeni.strip() and ugradeni.strip().lower() not in ("n", "ništa", "nista", "nema"):
            tk.Label(donji_red, text=f"🔧 {ugradeni}", bg=COLOR_CARD,
                      fg=COLOR_MUTED, font=FONT_SMALL).pack(side="right")

    win.update_idletasks()
    screen_h = win.winfo_screenheight()
    screen_w = win.winfo_screenwidth()
    final_w = min(680, screen_w - 80)
    final_h = min(720, screen_h - 80)
    pos_x = (screen_w - final_w) // 2
    pos_y = (screen_h - final_h) // 2
    win.geometry(f"{final_w}x{final_h}+{pos_x}+{pos_y}")
    win.minsize(480, 360)


def on_treeview_right_click(event):
    row_id = tree.identify_row(event.y)
    if row_id:
        tree.selection_set(row_id)

    selected = tree.selection()
    menu = tk.Menu(root, tearoff=0)
    menu.add_command(label="🔍 Traži", command=trazi_poslove)
    if selected:
        menu.add_separator()
        menu.add_command(label="📋 Kopiraj podatke", command=kopiraj_podatke)
        menu.add_separator()
        menu.add_command(label="🕘 Povijest ovog viličara", command=povijest_vilicara)
        menu.add_separator()
        menu.add_command(label="➕ Novi nalog za ovaj viličar", command=novi_posao_isti_vilicar)
        menu.add_separator()
        menu.add_command(label="➜ Premjesti u Radni", command=lambda: premjesti_status("radni"))
        menu.add_command(label="➜ Premjesti u Nedovršeno", command=lambda: premjesti_status("nedovršeno"))
        menu.add_command(label="➜ Premjesti u Završeno", command=lambda: premjesti_status("završeno"))
        menu.add_command(label="➜ Premjesti u Zaprimljeno", command=lambda: premjesti_status("zaprimljeno"))
        menu.add_separator()
        menu.add_command(label="✏ Uredi", command=uredi_posao)
        menu.add_command(label="🗑 Izbriši", command=izbrisi_posao)
    menu.post(event.x_root, event.y_root)


def prikazi_podatke():
    selected = tree.selection()
    if not selected:
        messagebox.showerror("Greška", "Nema odabranog posla!")
        return

    item_id = tree.item(selected)["values"][0]
    cursor.execute("SELECT * FROM poslovi WHERE id=?", (item_id,))
    posao = cursor.fetchone()

    win = tk.Toplevel(root)
    win.title(f"Detalji posla — ID: {posao[0]}")
    win.config(bg=COLOR_CARD)
    win.resizable(True, True)

    tk.Label(win, text=f"Posao #{posao[0]}", font=FONT_HEADER,
             bg=COLOR_CARD, fg=COLOR_TEXT).grid(
        row=0, column=0, columnspan=2, sticky="w", padx=20, pady=(20, 14))

    labels = [
        "ID", "Ime kolege", "Ime firme", "Tip stroja", "Model stroja",
        "Serijski broj", "Vrsta kvara", "Lokacija", "Kontakt",
        "Ugrađeni dijelovi", "Datum", "Status"
    ]

    for i, lbl in enumerate(labels):
        vrijednost = str(posao[i])
        tk.Label(win, text=lbl + ":", bg=COLOR_CARD, fg=COLOR_TEXT,
                 font=FONT_BOLD).grid(row=i + 1, column=0, sticky="ne", padx=(20, 10), pady=6)

        if lbl == "Vrsta kvara":
            # višelinijsko polje za dulje opise kvara
            box = tk.Text(win, height=3, width=42, font=FONT_BASE, wrap="word",
                           bg="#ffffff", fg=COLOR_TEXT, relief="solid", bd=1,
                           highlightthickness=1, highlightbackground=COLOR_BORDER)
            box.insert("1.0", vrijednost)
            box.config(state="disabled")
            box.grid(row=i + 1, column=1, sticky="w", padx=(0, 20), pady=6)
        else:
            e = ttk.Entry(win, width=42, font=FONT_BASE)
            e.insert(0, vrijednost)
            e.config(state="readonly")
            e.grid(row=i + 1, column=1, sticky="w", padx=(0, 20), pady=6, ipady=3)

    # ---------- AKCIJSKI GUMBI ----------
    btn_row = tk.Frame(win, bg=COLOR_CARD)
    btn_row.grid(row=len(labels) + 1, column=0, columnspan=2, pady=(10, 20))

    def uredi_iz_detalja():
        win.destroy()
        uredi_posao()

    ttk.Button(btn_row, text="📋 Kopiraj podatke", style="Info.TButton",
               command=kopiraj_podatke).pack(side=tk.LEFT, padx=6)
    ttk.Button(btn_row, text="✏ Uredi", style="Primary.TButton",
               command=uredi_iz_detalja).pack(side=tk.LEFT, padx=6)
    ttk.Button(btn_row, text="✕ Zatvori", style="Danger.TButton",
               command=win.destroy).pack(side=tk.LEFT, padx=6)

    win.update_idletasks()
    req_w = win.winfo_reqwidth() + 20
    req_h = win.winfo_reqheight() + 30
    screen_h = win.winfo_screenheight()
    screen_w = win.winfo_screenwidth()
    final_h = min(req_h, screen_h - 80)
    final_w = min(req_w, screen_w - 80)
    pos_x = (screen_w - final_w) // 2
    pos_y = (screen_h - final_h) // 2
    win.geometry(f"{final_w}x{final_h}+{pos_x}+{pos_y}")
    win.minsize(460, 400)


def prikazi_vrijeme():
    trenutno_vrijeme = datetime.now().strftime("%d-%m-%Y  %H:%M:%S")
    label_vrijeme.config(text=trenutno_vrijeme)
    root.after(1000, prikazi_vrijeme)


def on_resize_wraplength(event=None):
    # Prilagodi širinu naslova statusnog retka pri promjeni veličine prozora
    pass


# ============================
#   GLAVNI PROZOR
# ============================
root = tk.Tk()
root.title("Poslovna Evidencija — made by Tomislav Huzjak")
root.geometry("1280x820")
root.minsize(980, 640)
root.config(bg=COLOR_BG)

root.bind("<Control-f>", lambda e: trazi_poslove())

# --- TTK stil ---
style = ttk.Style()
style.theme_use("clam")

style.configure("TFrame", background=COLOR_BG)
style.configure("Card.TFrame", background=COLOR_CARD)

style.configure("TLabel", background=COLOR_CARD, foreground=COLOR_TEXT, font=FONT_BASE)
style.configure("Card.TLabel", background=COLOR_CARD, foreground=COLOR_TEXT, font=FONT_BASE)
style.configure("Muted.TLabel", background=COLOR_CARD, foreground=COLOR_MUTED, font=FONT_SMALL)
style.configure("Header.TLabel", background=COLOR_HEADER_BG, foreground=COLOR_TEXT_LIGHT, font=FONT_HEADER)
style.configure("HeaderSub.TLabel", background=COLOR_HEADER_BG, foreground=COLOR_MUTED_LIGHT, font=FONT_SMALL)
style.configure("Clock.TLabel", background=COLOR_HEADER_BG, foreground=COLOR_PRIMARY, font=("Segoe UI", 13, "bold"))

style.configure("TEntry", fieldbackground="#fbfdf7", bordercolor=COLOR_BORDER,
                lightcolor=COLOR_BORDER, darkcolor=COLOR_BORDER, padding=4)

style.configure("Primary.TButton", background=COLOR_PRIMARY, foreground="white",
                font=FONT_BOLD, padding=(14, 10), borderwidth=0)
style.map("Primary.TButton", background=[("active", COLOR_PRIMARY_DARK)])

style.configure("Info.TButton", background="#0fa39a", foreground="white",
                font=FONT_BOLD, padding=(12, 9), borderwidth=0)
style.map("Info.TButton", background=[("active", "#0c8079")])

style.configure("Danger.TButton", background="#d1442f", foreground="white",
                font=FONT_BOLD, padding=(12, 9), borderwidth=0)
style.map("Danger.TButton", background=[("active", "#b1361f")])

style.configure("Ghost.TButton", background=COLOR_CARD, foreground=COLOR_TEXT,
                font=FONT_BASE, padding=(10, 8), borderwidth=1)
style.map("Ghost.TButton", background=[("active", COLOR_BG)])

style.configure("Filter.TButton", font=FONT_BOLD, padding=(12, 8), borderwidth=0, foreground="white")

for name, color in STATUS_COLORS.items():
    style.configure(f"Filter{name}.TButton", background=color, foreground="white",
                     font=FONT_BOLD, padding=(12, 8), borderwidth=0)
    style.map(f"Filter{name}.TButton", background=[("active", color)])

style.configure("Treeview", background="#f6faf1", fieldbackground="#f6faf1",
                foreground=COLOR_TEXT, rowheight=26, font=FONT_BASE, borderwidth=0)
style.configure("Treeview.Heading", background="#f3f5f8", foreground=COLOR_TEXT,
                font=FONT_BOLD, padding=6, relief="flat")
style.map("Treeview", background=[("selected", COLOR_PRIMARY)],
          foreground=[("selected", "white")])

# ============================
#   ROOT GRID (RESPONSIVNO)
# ============================
root.grid_rowconfigure(0, weight=0)   # header bar
root.grid_rowconfigure(1, weight=0)   # akcent linija
root.grid_rowconfigure(2, weight=0)   # top card (forma + akcije)
root.grid_rowconfigure(3, weight=0)   # filter bar
root.grid_rowconfigure(4, weight=1)   # tablica (rasteže se)
root.grid_columnconfigure(0, weight=1)

# ---------- HEADER (puna tamna traka + akcent linija) ----------
root.grid_rowconfigure(0, weight=0)  # header bar
header_bar = tk.Frame(root, bg=COLOR_HEADER_BG)
header_bar.grid(row=0, column=0, sticky="ew")
header_bar.grid_columnconfigure(1, weight=1)

# ---------- LOGO: pravi fajl ako postoji, inače crtana rezervna ikona ----------
_logo_image_ref = None  # čuvamo referencu da je Python garbage collector ne obriše


def ucitaj_pravi_logo(max_w=140, max_h=48):
    """Pokuša učitati logo.png (ili drugi format) iz istog foldera kao skripta.
    Vraća PhotoImage ili None ako fajl ne postoji / ne može se učitati."""
    global _logo_image_ref
    if not os.path.exists(LOGO_PATH):
        return None
    try:
        # Bolja kvaliteta skaliranja ako je Pillow instaliran
        from PIL import Image, ImageTk
        img = Image.open(LOGO_PATH)
        img.thumbnail((max_w, max_h))
        _logo_image_ref = ImageTk.PhotoImage(img)
        return _logo_image_ref
    except ImportError:
        try:
            img = tk.PhotoImage(file=LOGO_PATH)
            # jednostavno smanjivanje ako je prevelika (bez Pillowa)
            w, h = img.width(), img.height()
            factor = max(1, int(max(w / max_w, h / max_h)))
            if factor > 1:
                img = img.subsample(factor, factor)
            _logo_image_ref = img
            return _logo_image_ref
        except Exception:
            return None
    except Exception:
        return None


logo_image = ucitaj_pravi_logo()

if logo_image is not None:
    logo_label = tk.Label(header_bar, image=logo_image, bg=COLOR_HEADER_BG)
    logo_label.grid(row=0, column=0, padx=(24, 12), pady=10)
else:
    # Jednostavna, generička ikona viličara nacrtana na canvasu (nije preuzeti logo)
    logo_canvas = tk.Canvas(header_bar, width=52, height=52, bg=COLOR_HEADER_BG,
                             highlightthickness=0)
    logo_canvas.grid(row=0, column=0, padx=(24, 12), pady=14)

    def nacrtaj_logo(c):
        c.delete("all")
        # tijelo viličara
        c.create_rectangle(6, 26, 30, 42, fill=COLOR_PRIMARY, outline="")
        c.create_rectangle(2, 32, 8, 42, fill=COLOR_PRIMARY_DARK, outline="")
        # kabina
        c.create_rectangle(20, 14, 32, 27, fill=COLOR_TEXT_LIGHT, outline="")
        # jarbol (mast) i vilice
        c.create_rectangle(30, 8, 34, 44, fill=COLOR_MUTED_LIGHT, outline="")
        c.create_rectangle(34, 30, 48, 34, fill=COLOR_MUTED_LIGHT, outline="")
        c.create_rectangle(34, 36, 48, 40, fill=COLOR_MUTED_LIGHT, outline="")
        # kotači
        c.create_oval(8, 40, 20, 52, fill=COLOR_TEXT_LIGHT, outline="")
        c.create_oval(11, 43, 17, 49, fill=COLOR_HEADER_BG, outline="")
        c.create_oval(30, 40, 42, 52, fill=COLOR_TEXT_LIGHT, outline="")
        c.create_oval(33, 43, 39, 49, fill=COLOR_HEADER_BG, outline="")

    nacrtaj_logo(logo_canvas)

title_box = tk.Frame(header_bar, bg=COLOR_HEADER_BG)
title_box.grid(row=0, column=1, sticky="w", pady=14)
ttk.Label(title_box, text="StillVil — Poslovna Evidencija", style="Header.TLabel").pack(anchor="w")
ttk.Label(title_box, text="Servis i evidencija viličara", style="HeaderSub.TLabel").pack(anchor="w")

label_vrijeme = ttk.Label(header_bar, text="", style="Clock.TLabel")
label_vrijeme.grid(row=0, column=2, sticky="e", padx=24)

# akcent linija ispod headera
accent_strip = tk.Frame(root, bg=COLOR_PRIMARY, height=4)
accent_strip.grid(row=1, column=0, sticky="ew")

# ---------- TOP CARD: FORMA + AKCIJE ----------
top_card = tk.Frame(root, bg=COLOR_CARD, highlightbackground=COLOR_BORDER,
                     highlightthickness=1, bd=0)
top_card.grid(row=2, column=0, sticky="ew", padx=24, pady=(18, 14))
top_card.grid_columnconfigure(0, weight=1)
top_card.grid_columnconfigure(1, weight=1)
top_card.grid_columnconfigure(2, weight=0)

form_left = tk.Frame(top_card, bg=COLOR_CARD)
form_left.grid(row=0, column=0, sticky="nw", padx=(20, 10), pady=18)

form_right = tk.Frame(top_card, bg=COLOR_CARD)
form_right.grid(row=0, column=1, sticky="nw", padx=10, pady=18)

actions_frame = tk.Frame(top_card, bg=COLOR_CARD)
actions_frame.grid(row=0, column=2, sticky="ne", padx=(10, 20), pady=18)


def make_field(parent, row, text, width=26):
    ttk.Label(parent, text=text, style="Card.TLabel").grid(
        row=row, column=0, sticky="w", pady=(0, 2))
    e = ttk.Entry(parent, width=width, font=FONT_BASE)
    e.grid(row=row * 2 + 1, column=0, sticky="ew", pady=(0, 10), ipady=3)
    return e


# Koristimo jednostavan raspored label-iznad-polja za bolju čitljivost
def field(parent, row, text, width=28):
    frame = tk.Frame(parent, bg=COLOR_CARD)
    frame.grid(row=row, column=0, sticky="ew", pady=4)
    ttk.Label(frame, text=text, style="Card.TLabel").pack(anchor="w")
    e = ttk.Entry(frame, width=width, font=FONT_BASE)
    e.pack(fill="x", ipady=3)
    return e


entry_kolege = field(form_left, 0, "Ime kolege")
entry_firme = field(form_left, 1, "Ime firme")
entry_stroj = field(form_left, 2, "Tip stroja")
entry_model = field(form_left, 3, "Model stroja")

entry_serijski = field(form_right, 0, "Serijski broj")
entry_kvar = field(form_right, 1, "Vrsta kvara")
entry_lokacija = field(form_right, 2, "Lokacija")
entry_kontakt = field(form_right, 3, "Kontakt")

entry_ugrađeni_dijelovi = field(actions_frame, 0, "Ugrađeni dijelovi", width=26)

btn_dodaj = ttk.Button(actions_frame, text="➕  Dodaj posao", style="Primary.TButton",
                        command=dodaj_posao)
btn_dodaj.grid(row=1, column=0, sticky="ew", pady=(10, 6))

btn_metla = ttk.Button(actions_frame, text="🧹  Očisti polja", style="Ghost.TButton",
                        command=ocisti_polja)
btn_metla.grid(row=2, column=0, sticky="ew")

# ---------- FILTER BAR ----------
filter_bar = tk.Frame(root, bg=COLOR_BG)
filter_bar.grid(row=3, column=0, sticky="ew", padx=24, pady=(0, 10))
filter_bar.grid_columnconfigure(5, weight=1)

filters = [
    ("Zaprimljeno", "zaprimljeno"),
    ("Radni", "radni"),
    ("Nedovršeno", "nedovršeno"),
    ("Završeno", "završeno"),
    ("Svi poslovi", "svi"),
]

for i, (text, key) in enumerate(filters):
    cmd = (lambda k=key: prikazi_poslove(None if k == "svi" else k))
    ttk.Button(filter_bar, text=text, style=f"Filter{key}.TButton", command=cmd).grid(
        row=0, column=i, padx=(0 if i == 0 else 8, 0))

btn_search = ttk.Button(filter_bar, text="🔍  Traži  (Ctrl+F)", style="Ghost.TButton",
                         command=trazi_poslove)
btn_search.grid(row=0, column=6, sticky="e", padx=(8, 0))

# ---------- STATUSNA TRAKA ----------
status_row = tk.Frame(root, bg=COLOR_BG)
status_row.grid(row=3, column=0, sticky="sw", padx=24, pady=(38, 0))

folder_label = ttk.Label(root, text="Trenutni prikaz: Svi poslovi", style="Muted.TLabel")
folder_label.place(in_=filter_bar, relx=0, rely=1.0, y=8, anchor="nw")

status_count = ttk.Label(root, text="", style="Muted.TLabel")
status_count.place(in_=filter_bar, relx=1.0, rely=1.0, y=8, anchor="ne")

# fix pozadine muted labela jer se pojavljuju izravno na root/BG, ne na kartici
style.configure("Muted.TLabel", background=COLOR_BG, foreground=COLOR_MUTED, font=FONT_SMALL)

# ---------- TABLICA (TREEVIEW) ----------
table_frame = tk.Frame(root, bg=COLOR_CARD, highlightbackground=COLOR_BORDER,
                        highlightthickness=1, bd=0)
table_frame.grid(row=4, column=0, sticky="nsew", padx=24, pady=(28, 20))
table_frame.grid_rowconfigure(0, weight=1)
table_frame.grid_columnconfigure(0, weight=1)

columns = (
    "ID", "Ime kolege", "Ime firme", "Tip stroja",
    "Model stroja", "Serijski broj", "Vrsta kvara",
    "Lokacija", "Kontakt", "Ugrađeni dijelovi",
    "Datum", "Status"
)

tree = ttk.Treeview(table_frame, columns=columns, show="headings")
tree.grid(row=0, column=0, sticky="nsew", padx=(1, 0), pady=1)

col_widths = {
    "ID": 45, "Ime kolege": 110, "Ime firme": 130, "Tip stroja": 100,
    "Model stroja": 100, "Serijski broj": 110, "Vrsta kvara": 130,
    "Lokacija": 110, "Kontakt": 100, "Ugrađeni dijelovi": 140,
    "Datum": 130, "Status": 100,
}

for col in columns:
    tree.heading(col, text=col)
    tree.column(col, width=col_widths.get(col, 100), anchor="w", stretch=True)

# Osnovne boje redova
tree.tag_configure("white", background="#f6faf1")
tree.tag_configure("gray", background="#dcebc9")

# Boje po starosti (logika je u prikazi_poslove)
tree.tag_configure("yellow", background="#fff3bf")
tree.tag_configure("orange", background="#ffdca8")
tree.tag_configure("red", background="#ffb3b3")

scrollbar_y = ttk.Scrollbar(table_frame, orient="vertical", command=tree.yview)
scrollbar_y.grid(row=0, column=1, sticky="ns", pady=1)
scrollbar_x = ttk.Scrollbar(table_frame, orient="horizontal", command=tree.xview)
scrollbar_x.grid(row=1, column=0, sticky="ew", padx=(1, 0))
tree.configure(yscroll=scrollbar_y.set, xscroll=scrollbar_x.set)

tree.bind("<Double-1>", lambda event: prikazi_podatke())
tree.bind("<Button-3>", on_treeview_right_click)

# ============================
#   POKRETANJE APLIKACIJE
# ============================
init_db()
prikazi_poslove()
prikazi_vrijeme()
root.mainloop()
