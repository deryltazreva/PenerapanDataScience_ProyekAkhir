# Proyek Akhir: Menyelesaikan Permasalahan Perusahaan Edutech

- Nama: Muhammad Deryl Tazreva Mukti
- Email: deryltazreva@student.ub.ac.id
- Id Dicoding: deryltazreva

## Business Understanding

Jaya Jaya Institut berdiri sejak 2000. Kampus ingin agar dosen wali bisa menawarkan bimbingan sebelum semester kedua dimulai. Rekap semester pertama memberi dosen wali bahan untuk menentukan siapa yang perlu diajak bicara lebih dulu.

### Permasalahan Bisnis

Kampus perlu melihat apakah angka dropout berbeda menurut hasil kuliah, pembayaran, atau program studi. Dosen wali juga perlu cara menyusun daftar konsultasi dari rekap akhir semester pertama. Setelah konsultasi, kampus bisa melihat siapa yang hadir dan apakah mereka mendaftar lagi pada semester berikutnya.

### Cakupan Proyek

Analisis di notebook mencakup pemeriksaan data, grafik dropout, dan perbandingan model. Ambang skrining dipilih pada data validasi. Data uji terpisah dipakai untuk mengukur hasilnya. Model belajar dari riwayat mahasiswa yang sudah lulus atau dropout. Catatan 794 mahasiswa yang masih kuliah tetap masuk dashboard.

Formulir memakai sembilan isian yang bisa dihimpun pada akhir semester 1. Dataset publik tidak memuat tanggal pencatatan pembayaran. Saat uji coba, bagian keuangan perlu memastikan status pembayaran yang dipakai sesuai dengan tanggal skrining.

### Persiapan

Berkas `data/data.csv` berisi 4.424 catatan mahasiswa dari dataset publik yang dipakai untuk studi kasus ini. [Dataset Dicoding dan kamus data](https://github.com/dicodingacademy/dicoding_dataset/tree/main/students_performance). [Rekaman UCI](https://doi.org/10.24432/C5MC89).

Siapkan Python 3.13, lalu jalankan perintah berikut di PowerShell.

```powershell
git clone https://github.com/deryltazreva/PenerapanDataScience_ProyekAkhir.git
cd PenerapanDataScience_ProyekAkhir
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

[Notebook](notebook.ipynb) sudah memuat grafik dan hasil uji. Jalankan perintah berikut untuk mengulang analisis dan membuat ulang `model/dropout.joblib`.

```powershell
.\.venv\Scripts\jupyter-nbconvert --to notebook --execute --inplace notebook.ipynb
```

Pada Linux atau macOS, gunakan `.venv/bin/python` dan `.venv/bin/jupyter-nbconvert`.

## Business Dashboard

Dashboard **Dropout di Jaya Jaya Institut** menampilkan angka dropout di atas grafik kelulusan mata kuliah. Di bawahnya, dosen wali bisa membandingkan angka dropout menurut nilai, pembayaran, dan program studi. Persentase memakai seluruh mahasiswa dalam kelompok, termasuk yang masih kuliah. Label `n` menunjukkan jumlah mahasiswa dalam kelompok.

Tanpa filter, 91,6% dari 538 mahasiswa yang mengambil mata kuliah tetapi belum lulus satu pun tercatat dropout. Di antara 1.728 mahasiswa yang lulus semua mata kuliah, angkanya 8,7%. Mahasiswa yang tidak mendaftar mata kuliah punya kelompok sendiri karena persentase kelulusannya tidak bisa dihitung. Grafik program menampilkan paling banyak delapan program dengan proporsi dropout tertinggi. Setiap program yang tampil punya sedikitnya 30 mahasiswa.

Buka Docker Desktop, lalu jalankan perintah berikut dari root repo.

```powershell
docker compose -p jji-dashboard-review -f dashboard/compose.yaml up -d
```

Tunggu Metabase siap, lalu buka [dashboard lokal](http://localhost:3303/dashboard/2). Masuk dengan akun demo berikut.

| Email | Password |
| --- | --- |
| `root@mail.com` | `root123` |

Filter **Jadwal kuliah** membatasi grafik ke kelas siang atau sore. Kosongkan filter untuk melihat semua mahasiswa. Docker Compose memulihkan pengaturan dari `metabase.db.mv.db` dan memasang `dashboard/students.sqlite` sebagai sumber data baca saja.

Setelah selesai, hentikan container dengan `docker compose -p jji-dashboard-review -f dashboard/compose.yaml down`.

![Dashboard Metabase dengan jumlah mahasiswa, grafik hasil kuliah, pembayaran, dan program studi](deryltazreva-dashboard.png)

## Menjalankan Sistem Machine Learning

Jalankan Streamlit dari root repo.

```powershell
.\.venv\Scripts\python -m streamlit run app.py
```

Buka [aplikasi lokal](http://localhost:8501), pilih **Contoh A** atau **Contoh B**, lalu klik **Hitung risiko**. Aplikasi menampilkan skor, ambang skrining, dan saran untuk dosen wali. Untuk uji coba dengan data kampus, gunakan dua nilai saat masuk, rekap kuliah semester 1, serta status pembayaran, utang, dan beasiswa pada akhir semester itu.

### Streamlit Community Cloud

Prototipe bisa dibuka tanpa login. Pakai isian fiktif yang tersedia di tombol **Contoh A** dan **Contoh B**. [Buka prototipe di Streamlit Community Cloud](https://jaya-jaya-dropout-deryltazreva.streamlit.app/). [Repositori GitHub](https://github.com/deryltazreva/PenerapanDataScience_ProyekAkhir).

Contoh A mendapat skor 3,38% dan masuk **Pemantauan rutin**. Skor Contoh B 99,89%, di atas ambang 29,94%. Aplikasi menandainya sebagai **Prioritas tindak lanjut**.

Untuk deployment, pilih branch `main`, Python 3.13, dan berkas `app.py`. [Panduan Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy).

## Conclusion

Sebanyak 1.421 dari 4.424 mahasiswa (32,1%) tercatat dropout. Di kelompok yang belum melunasi pembayaran kuliah, angkanya 86,6% (457/528). Di kelompok yang sudah lunas, angkanya 24,7% (964/3.896). Di antara mahasiswa yang mengambil mata kuliah, proporsinya 82,3% (791/961) bagi yang lulus paling banyak separuh dan 16,8% (553/3.283) bagi yang lulus lebih dari separuh.

Regresi logistik punya precision tertinggi di antara model yang mencapai target recall pada validasi silang lima fold. Pada 726 riwayat uji, model menandai 333 mahasiswa dengan ambang 0,2994. Dari daftar itu, 251 mahasiswa memang dropout dan 82 akhirnya lulus. Model melewatkan 33 kasus dropout. Recall mencapai 88,4%, precision 75,4%, F1 81,4%, dan average precision 93,4%.

Dosen wali bisa memakai daftar ini untuk menentukan urutan konsultasi. Evaluasi memakai riwayat mahasiswa yang sudah lulus atau dropout. Sebelum memakainya untuk mahasiswa aktif, kampus perlu menguji model pada angkatan lain dan memeriksa hasilnya menurut program studi dan kondisi pembiayaan.

### Rekomendasi Action Items

| Penanggung jawab | Tindakan | Indikator |
| --- | --- | --- |
| Dosen wali dan tim akademik | Setelah nilai semester 1 keluar, hubungi mahasiswa prioritas dalam 7 hari. Saat konsultasi, tanyakan bagian kuliah atau ujian yang paling menyulitkan. | Persentase mahasiswa yang dihubungi dalam 7 hari dan yang hadir. |
| Ketua program studi | Tawarkan tutorial untuk mata kuliah yang belum lulus. Susun rencana studi bersama mahasiswa dan cek hasilnya empat minggu setelah konsultasi. | Kelulusan mata kuliah semester berikutnya dan pendaftaran ulang. |
| Bagian keuangan | Cek pembayaran pada tanggal skrining, lalu bahas cicilan atau bantuan yang tersedia. | Persentase kasus dengan rencana pembayaran sebelum registrasi berikutnya. |
| Tim mutu dan data | Uji pada satu angkatan dan catat tanggal pengambilan data. Setelah status akhir tersedia, cek hasil per program, lalu tinjau ambang pada angkatan validasi baru. | Recall, precision, jumlah mahasiswa dalam daftar konsultasi, dan retensi per angkatan. |
