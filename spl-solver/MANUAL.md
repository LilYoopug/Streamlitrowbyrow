# Manual: SPL Solver Gauss-Jordan (Quiz 3, Kasus A)

## Cara menjalankan
Butuh Python 3.10 atau lebih baru. Internet hanya diperlukan saat instalasi.

    pip install -r requirements.txt
    streamlit run app.py

Buka http://localhost:8501.

## Cara memakai
1. Pilih 2, 3, atau 4 variabel (w, x, y, z).
2. Pilih contoh soal, atau "Kosong" untuk mengisi sendiri.
3. Isi koefisien dan ruas kanan (bulat, desimal, atau pecahan). Tekan Tab atau Enter.
4. Baca jenis solusi, lalu buka tab "Langkah OBE" atau "Verifikasi".

## Fitur
- Input SPL 2x2, 3x3, dan 4x4 dengan validasi.
- Matriks augmented dan setiap langkah OBE beserta keterangannya, pivot dan baris yang berubah diwarnai.
- Solusi tunggal, banyak (parameter q, r, s, t), atau tidak ada.
- Pecahan eksak (modul `fractions`), ditampilkan bersusun (pembilang di atas penyebut), bukan garis miring.
- Verifikasi substitusi ke persamaan asli berupa kartu per persamaan: persamaan, substitusi, hitung per suku, ruas kiri vs kanan, lencana Cocok/Tidak cocok (untuk solusi banyak berlaku untuk semua nilai parameter).
- Langkah OBE berupa kartu per langkah: nomor, keterangan, rumus operasi dalam notasi baku (R₂ → R₂ − 2R₁), dan matriks berlabel baris (R₁, R₂, ...) dengan pivot dan baris yang berubah diwarnai. Gaya ada di `style.css`, komponen HTML di `render.py`.
- Tampilan: halaman berlatar abu-biru muda dengan kartu putih seragam (radius, bayangan, dan jarak 1 rem sama di semua bagian), warna dari token di awal `style.css`. Bagian atas: judul polos dengan deskripsi, kartu input, dan kartu "Sistem persamaan" yang menampilkan soal sebagai persamaan.
- Ikon memakai set Lucide (ikon shadcn/ui), tanpa emoji.

## Rumus dan alur
SPL ditulis sebagai matriks augmented [A | b]. Tiga OBE: tukar baris, kalikan/bagi baris dengan bilangan tak nol,
tambahkan kelipatan baris lain. Untuk tiap kolom: cari pivot tak nol (tukar baris bila perlu), jadikan 1,
nolkan entri lain di kolom itu. Hasilnya bentuk eselon baris tereduksi.

- Ada baris [0 ... 0 | c] dengan c ≠ 0: tidak ada solusi.
- Selain itu, jumlah pivot = jumlah variabel: solusi tunggal.
- Selain itu: solusi banyak, kolom tanpa pivot menjadi parameter.

## Kasus uji
| No | Input | Hasil manual (cara) | Hasil aplikasi | Status |
|---|---|---|---|---|
| 1 | x+2y=5; 3x−y=1 | x=5−2y, 15−7y=1, jadi y=2, x=1 | x=1, y=2 | Sesuai |
| 2 | 2x+y=1; x−3y=2 | y=1−2x, 7x−3=2, jadi x=5/7, y=−3/7 | x=5/7, y=−3/7 | Sesuai |
| 3 | x+y+z=6; 2x−y+z=3; x+2y−z=2 | P2−P1: x−2y=−3. P1+P3: 2x+3y=8. Jadi x=1, y=2, z=3 | x=1, y=2, z=3 | Sesuai |
| 4 | x+y=2; 2x+2y=4 | P2 = 2·P1, y=t, x=2−t | x=2−t, y=t | Sesuai |
| 5 | x+y=1; x+y=2 | P2−P1: 0=1, mustahil | Tidak ada solusi | Sesuai |
| 6 | 2y=4; 3x+y=5 | y=2, 3x=3, x=1 (pivot awal nol, tukar baris) | x=1, y=2 | Sesuai |
| 7 | x+y+z=3; 2x+2y+2z=6; x−y=1 | z=t, x=1+y, 2y+1+t=3, jadi y=1−t/2, x=2−t/2 | x=2−1/2·t, y=1−1/2·t, z=t | Sesuai |
| 8 | w+x+y+z=10; −w+2x−y+z=−1; w+x+2y−z=6; 2w+3x+y−2z=7 | Eliminasi bertahap, substitusi balik: w=4, x=1, y=2, z=3. Cek: 4+1+2+3=10, −4+2−2+3=−1, 4+1+4−3=6, 8+3+2−6=7 | w=4, x=1, y=2, z=3 | Sesuai |
| 9 | w+x+y+z=10; x−y=−1; z−w=−1; −w+x−y+z=−2 | P4 = P2+P3, jadi hanya 3 persamaan bebas. x=y−1, w=z+1, maka y+z=5. z=t: y=5−t, x=4−t, w=1+t | w=1+t, x=4−t, y=5−t, z=t | Sesuai |
| 10 | x+y+z=6; w+y+z=9; w+x+z=8; w+x+y=7 | Jumlahkan semua: 3(w+x+y+z)=30, jadi w+x+y+z=10. Kurangi tiap persamaan: w=4, x=1, y=2, z=3 (pivot awal nol, tukar baris) | w=4, x=1, y=2, z=3 | Sesuai |

Uji otomatis: `pip install pytest sympy` lalu `python -m pytest` (termasuk 3000 SPL acak 2 sampai 4 variabel dibandingkan dengan SymPy).
Uji browser: lihat baris pertama `e2e_test.py`.

## Pernyataan penggunaan AI
| Perangkat | Tujuan |
|---|---|
| Claude (Anthropic) | Menulis kode aplikasi, merancang antarmuka, menguji, dan menyusun manual ini |

Tambahkan perangkat AI lain yang dipakai kelompok. Anggota kelompok tetap wajib memeriksa hasil dan memahami kodenya.
