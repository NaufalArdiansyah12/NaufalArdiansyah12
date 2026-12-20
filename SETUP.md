# Profil GitHub Naufal

Salin isi paket ke direktori utama repositori NaufalArdiansyah12/NaufalArdiansyah12. Sertakan direktori tersembunyi `.github/workflows`. Tinjau perubahan README lama sebelum menyimpan ke branch main. File ZIP tidak dijalankan langsung oleh GitHub.

Workflow Daily profile berjalan saat update.py atau workflow masuk ke main, secara manual di Actions → Daily profile → Run workflow, dan setiap hari pukul 06.17 WIB sesuai jadwal UTC. Waktu aktual dapat bergeser mengikuti antrean GitHub. Pastikan Actions aktif dan aturan branch mengizinkan bot menyimpan perubahan. Workflow memakai token bawaan GitHub dengan izin contents write. Tidak perlu membuat token pribadi.

Jalankan `python3 -B -m unittest -v` untuk menguji dan `python3 -B update.py` untuk memperbarui data secara lokal dengan Python 3.10+ dan zona waktu Asia/Jakarta. Skrip tidak memerlukan pustaka Python tambahan. Hanya stats.svg, activity.svg, dan contributions.svg yang berubah otomatis. Edit README dan SVG lainnya jika nama atau tautan proyek berubah.

Kalender mengikuti data kontribusi yang terlihat publik hingga hari ini. Jika GitHub mengubah format kalender atau API gagal, periksa log Actions. Workflow tidak melakukan commit jika pengambilan data gagal. Hari tanpa kontribusi memutus streak. Bulan dan hari teratas ditentukan dari jumlah kontribusi, dengan urutan kalender sebagai pemecah seri. Statistik aktivitas dimulai kembali tiap 1 Januari. Repo fork tidak dihitung. Persentase bahasa dihitung dari jumlah repo berbahasa terdeteksi dan dibulatkan. Weekend builder berarti setidaknya separuh kontribusi terjadi pada akhir pekan, Weekday builder berarti maksimal 20%, selebihnya All-week builder.
