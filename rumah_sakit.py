"""Aplikasi Manajemen Rumah Sakit (CRUD) - Python + Tkinter + SQLite.
Jalankan: python rumah_sakit.py
"""
import sqlite3
import tkinter as tk
from datetime import date, datetime
from pathlib import Path
from tkinter import messagebox, ttk

DB_PATH = Path(__file__).with_name("rumah_sakit.db")
HIJAU, HIJAU_TUA, LATAR, PUTIH = "#0F7C74", "#0A4F4A", "#EEF5F4", "#FFFFFF"

# (kolom, label, tipe). Tipe: teks, angka, tanggal, daftar pilihan, atau nama tabel relasi.
TABEL = {
    "pasien": ("Pasien", [
        ("nama", "Nama", "teks"),
        ("umur", "Umur", "angka"),
        ("jk", "Jenis kelamin", ["Laki-laki", "Perempuan"]),
        ("alamat", "Alamat", "teks"),
        ("telepon", "No. telepon", "teks"),
    ]),
    "dokter": ("Dokter", [
        ("nama", "Nama", "teks"),
        ("spesialis", "Spesialis", ["Umum", "Anak", "Bedah", "Penyakit Dalam",
                                    "Kandungan", "Jantung", "Saraf", "Gigi"]),
        ("jadwal", "Jadwal praktik", "teks"),
        ("telepon", "No. telepon", "teks"),
    ]),
    "kunjungan": ("Kunjungan", [
        ("tanggal", "Tanggal (YYYY-MM-DD)", "tanggal"),
        ("pasien_id", "Pasien", "pasien"),
        ("dokter_id", "Dokter", "dokter"),
        ("keluhan", "Keluhan", "teks"),
        ("status", "Status", ["Menunggu", "Diperiksa", "Selesai"]),
    ]),
}


def buka_database():
    db = sqlite3.connect(DB_PATH)
    db.execute("PRAGMA foreign_keys = ON")
    for tabel, (_, kolom) in TABEL.items():
        bagian = ["id INTEGER PRIMARY KEY AUTOINCREMENT"]
        for nama, _, tipe in kolom:
            jenis = "INTEGER" if tipe == "angka" or (isinstance(tipe, str) and tipe in TABEL) else "TEXT"
            bagian.append(f"{nama} {jenis} NOT NULL")
        bagian += [f"FOREIGN KEY ({n}) REFERENCES {t}(id)"
                   for n, _, t in kolom if isinstance(t, str) and t in TABEL]
        db.execute(f"CREATE TABLE IF NOT EXISTS {tabel} ({', '.join(bagian)})")
    db.commit()
    return db


class HalamanCRUD(ttk.Frame):
    """Satu tab berisi form, pencarian, dan tabel data."""

    def __init__(self, induk, db, tabel):
        super().__init__(induk, padding=14)
        self.db, self.tabel = db, tabel
        self.judul, self.kolom = TABEL[tabel]
        self.id_terpilih = None
        self.input = {}
        self._buat_form()
        self._buat_tabel()
        self.muat()

    def _buat_form(self):
        form = ttk.LabelFrame(self, text=f"Data {self.judul.lower()}", padding=12)
        form.pack(side="left", fill="y", padx=(0, 14))
        for nama, label, tipe in self.kolom:
            ttk.Label(form, text=label).pack(anchor="w")
            if isinstance(tipe, list) or tipe in TABEL:
                widget = ttk.Combobox(form, state="readonly", width=28,
                                      values=tipe if isinstance(tipe, list) else [])
            else:
                widget = ttk.Entry(form, width=30)
            widget.pack(fill="x", pady=(2, 8))
            self.input[nama] = widget
        for teks, aksi in [("Tambah", self.tambah), ("Simpan perubahan", self.ubah),
                           ("Hapus", self.hapus), ("Bersihkan form", self.bersihkan)]:
            ttk.Button(form, text=teks, command=aksi).pack(fill="x", pady=3)

    def _buat_tabel(self):
        kanan = ttk.Frame(self)
        kanan.pack(side="left", fill="both", expand=True)

        baris = ttk.Frame(kanan)
        baris.pack(fill="x", pady=(0, 8))
        ttk.Label(baris, text="Cari:").pack(side="left")
        self.cari = tk.StringVar()
        self.cari.trace_add("write", lambda *_: self.muat())
        ttk.Entry(baris, textvariable=self.cari).pack(side="left", fill="x",
                                                      expand=True, padx=8)
        nama_kolom = ["id"] + [k[0] for k in self.kolom]
        self.tree = ttk.Treeview(kanan, columns=nama_kolom, show="headings")
        self.tree.heading("id", text="ID")
        self.tree.column("id", width=45, stretch=False, anchor="center")
        for nama, label, _ in self.kolom:
            self.tree.heading(nama, text=label.split(" (")[0])
            self.tree.column(nama, width=110)
        gulir = ttk.Scrollbar(kanan, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=gulir.set)
        gulir.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.pilih)

    def muat(self):
        """READ: tampilkan data, termasuk nama pasien/dokter pada kunjungan."""
        pilih_kolom, gabung = ["t.id"], ""
        for nama, _, tipe in self.kolom:
            if isinstance(tipe, str) and tipe in TABEL:
                pilih_kolom.append(f"{tipe}.id || ' - ' || {tipe}.nama")
                gabung += f" JOIN {tipe} ON {tipe}.id = t.{nama}"
            else:
                pilih_kolom.append(f"t.{nama}")
        data = self.db.execute(
            f"SELECT {', '.join(pilih_kolom)} FROM {self.tabel} t{gabung} ORDER BY t.id DESC")
        kata = self.cari.get().lower()
        self.tree.delete(*self.tree.get_children())
        for row in data:
            if kata in " ".join(map(str, row)).lower():
                self.tree.insert("", "end", iid=str(row[0]), values=row)

    def segarkan_pilihan(self):
        for nama, _, tipe in self.kolom:
            if isinstance(tipe, str) and tipe in TABEL:
                self.input[nama]["values"] = [
                    f"{i} - {n}" for i, n in
                    self.db.execute(f"SELECT id, nama FROM {tipe} ORDER BY nama")]
        self.muat()

    def isi(self, nama, nilai):
        widget = self.input[nama]
        if isinstance(widget, ttk.Combobox):
            widget.set(nilai)
        else:
            widget.delete(0, "end")
            widget.insert(0, nilai)

    def ambil_data(self):
        """Validasi form. Mengembalikan daftar nilai, atau None bila salah."""
        hasil = []
        for nama, label, tipe in self.kolom:
            nilai = self.input[nama].get().strip()
            try:
                if not nilai:
                    raise ValueError(f"{label} wajib diisi.")
                if tipe == "angka":
                    if not nilai.isdecimal() or int(nilai) > 130:
                        raise ValueError(f"{label} harus angka 0 sampai 130.")
                    nilai = int(nilai)
                elif tipe == "tanggal":
                    try:
                        nilai = datetime.strptime(nilai, "%Y-%m-%d").date().isoformat()
                    except ValueError:
                        raise ValueError("Tanggal harus berformat YYYY-MM-DD.")
                elif isinstance(tipe, str) and tipe in TABEL:
                    nilai = int(nilai.split(" - ")[0])
            except ValueError as salah:
                messagebox.showwarning("Periksa isian", str(salah))
                return None
            hasil.append(nilai)
        return hasil

    def tambah(self):
        data = self.ambil_data()
        if data is None:
            return
        nama = ", ".join(k[0] for k in self.kolom)
        tanda = ", ".join("?" * len(data))
        with self.db:
            self.db.execute(f"INSERT INTO {self.tabel} ({nama}) VALUES ({tanda})", data)
        self.bersihkan()
        self.muat()

    def ubah(self):
        if self.id_terpilih is None:
            messagebox.showinfo("Pilih data", "Klik data di tabel terlebih dahulu.")
            return
        data = self.ambil_data()
        if data is None:
            return
        atur = ", ".join(f"{k[0]} = ?" for k in self.kolom)
        with self.db:
            self.db.execute(f"UPDATE {self.tabel} SET {atur} WHERE id = ?",
                            data + [self.id_terpilih])
        self.bersihkan()
        self.muat()

    def hapus(self):
        if self.id_terpilih is None:
            messagebox.showinfo("Pilih data", "Klik data di tabel terlebih dahulu.")
            return
        if not messagebox.askyesno("Hapus data", f"Hapus data ID {self.id_terpilih}?"):
            return
        try:
            with self.db:
                self.db.execute(f"DELETE FROM {self.tabel} WHERE id = ?",
                                (self.id_terpilih,))
        except sqlite3.IntegrityError:
            messagebox.showerror("Tidak bisa dihapus",
                                 "Data ini masih dipakai di Kunjungan. "
                                 "Hapus kunjungannya terlebih dahulu.")
            return
        self.bersihkan()
        self.muat()

    def pilih(self, _=None):
        if not self.tree.selection():
            return
        self.id_terpilih = int(self.tree.selection()[0])
        nilai = self.tree.item(str(self.id_terpilih), "values")[1:]
        for (nama, _, _), isi in zip(self.kolom, nilai):
            self.isi(nama, isi)

    def bersihkan(self):
        self.id_terpilih = None
        for nama, _, tipe in self.kolom:
            self.isi(nama, date.today().isoformat() if tipe == "tanggal" else "")
        self.tree.selection_remove(*self.tree.selection())


def main():
    app = tk.Tk()
    app.title("Sistem Rumah Sakit Sehat Sentosa")
    app.geometry("1100x620")
    app.configure(bg=LATAR)

    gaya = ttk.Style(app)
    gaya.theme_use("clam")
    gaya.configure(".", background=LATAR, font=("Segoe UI", 10))
    gaya.configure("TButton", background=HIJAU, foreground=PUTIH, padding=6)
    gaya.map("TButton", background=[("active", HIJAU_TUA)])
    gaya.configure("Treeview", background=PUTIH, fieldbackground=PUTIH, rowheight=28)
    gaya.map("Treeview", background=[("selected", HIJAU)])
    gaya.configure("TNotebook.Tab", padding=(18, 8))

    tk.Label(app, text="✚  Rumah Sakit Sehat Sentosa", bg=HIJAU_TUA, fg=PUTIH,
             font=("Segoe UI", 18, "bold"), anchor="w",
             padx=18, pady=14).pack(fill="x")

    db = buka_database()
    buku = ttk.Notebook(app)
    buku.pack(fill="both", expand=True, padx=10, pady=10)
    halaman = [HalamanCRUD(buku, db, tabel) for tabel in TABEL]
    for h in halaman:
        buku.add(h, text=h.judul)
        h.segarkan_pilihan()
        h.bersihkan()

    def ganti_tab(_):
        h = halaman[buku.index("current")]
        h.segarkan_pilihan()
        h.bersihkan()

    buku.bind("<<NotebookTabChanged>>", ganti_tab)
    app.mainloop()
    db.close()


if __name__ == "__main__":
    main()
