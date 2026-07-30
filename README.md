# BookStack BTD — knowledge base organisasi (NUC pilot)

Paket Docker Compose yang terisolasi untuk menguji BookStack sebagai source of truth BTD: notulen, regulasi, SOP, proses bisnis, keputusan, dan dokumentasi operasional.

```text
Browser LAN
  └─ http://10.14.7.239:8602/              (pilot root awal)
  └─ http://10.14.7.239:8603/bookstack/    (pilot subpath terisolasi)
       └─ Nginx proxy khusus BookStack
            └─ BookStack container
                 └─ MariaDB internal-only
```

## Batas dan keputusan arsitektur

- Ini aplikasi baru bernama Compose `bookstack-btd`; tidak mengubah OpenBTD pada `:8600/openbtd/`, OJS, atau database/volume aplikasi lain. Outline pilot lama sudah diturunkan setelah backup tervalidasi.
- Bootstrap awal memakai port LAN khusus `8602` agar akun default dapat diganti secara aman. Pilot dapat dimigrasikan secara terpisah ke `:8603/bookstack/` tanpa mengubah OpenBTD; lihat `docs/PILOT_SUBPATH.md`.
- Aplikasi dan database memiliki network dan named volume terpisah. MariaDB tidak mempunyai host-published port.
- Login adalah **local username/email-format + password**, bukan magic link dan tidak memerlukan SMTP atau Gmail/Mailjet.
- SMTP sengaja disetel `MAIL_DRIVER=log`. Password reset/notifikasi email belum aktif di pilot.
- Image aplikasi dipin pada `lscr.io/linuxserver/bookstack:26.05.3`, sesuai release upstream BookStack `v26.05.3`; MariaDB dipin pada `mariadb:11.4.9`.
- Pilot LAN HTTP bukan tempat untuk credential, `.env`, private key, atau data personal/kontrak sangat sensitif.

## Klasifikasi knowledge

Setelah login awal, buat tiga Shelf tingkat atas (tetap internal workspace; **Publik tidak berarti otomatis dipublish ke internet**):

```text
Publik
  Regulasi, konten bersumber terbuka, metadata dan abstract paper.

Terbatas
  Notulen rapat, dokumen internal, SOP, proses bisnis, arsitektur,
  panduan operasional, serta rencana/keputusan kerja.

Rahasia / Privat
  Dokumen personal atau sangat sensitif. Akses hanya untuk pemilik
  dan pihak yang diberikan izin eksplisit.
```

Lihat `docs/GOVERNANCE.md` untuk struktur Book/Chapter/Page, permission, template notulen, dan batas data yang dilarang.

## Deploy pilot NUC

Jalankan seluruh command deploy di NUC pada direktori hasil clone. Jangan jalankan dari Mac kecuali Mac memang host Docker target.

```bash
git clone https://github.com/weyennn/bookstack-btd.git ~/bookstack-btd
cd ~/bookstack-btd
python3 scripts/create_env.py
chmod +x scripts/*.sh
./scripts/preflight.sh
docker compose up -d
```

Secara sengaja, konfigurasi awal hanya bind ke `127.0.0.1:8602`; akun default BookStack tidak akan terbuka ke LAN. Lihat langkah wajib berikut:

```bash
./scripts/bootstrap_admin.sh
python3 scripts/enable_lan.py
docker compose up -d --force-recreate bookstack
```

Setelah itu buka:

```text
http://10.14.7.239:8602/
```

Panduan lengkap, pemeriksaan pascadeploy, backup, dan rollback ada di `docs/DEPLOYMENT.md`.

## Target produksi UGM subpath-only

BookStack mendukung base path melalui `APP_URL`. Target eventual bisa berbentuk:

```text
https://<host-UGM>/bookstack/
```

Namun **jangan** mengganti `APP_URL` pada pilot asal-asalan. Untuk demonstrasi LAN pada `:8603/bookstack/`, gunakan runbook spesifik `docs/PILOT_SUBPATH.md`. Untuk production UGM, gunakan `docs/UGM_SUBPATH.md` setelah host/prefix HTTPS UGM yang nyata tersedia.

## Backup

Setelah layanan berjalan dan memiliki konten, buat backup konsisten yang mencakup database dan seluruh `/config` BookStack:

```bash
./scripts/backup.sh /path/di-luar-repo/bookstack-backups
```

Salin hasil backup ke storage di luar NUC dan uji restore berkala. Backup tidak boleh di-commit ke Git.

## Status validasi

Paket ini divalidasi secara statis di Mac (YAML, Python, shell, kontrak env, serta audit Git). Docker daemon Mac tidak aktif, sehingga startup, login, upload, persistence, dan subpath UGM harus divalidasi dengan output nyata di NUC/ingress UGM sebelum dinyatakan siap produksi.

## Lisensi dan provenance

- BookStack: GPL-3.0, source `https://codeberg.org/bookstack/bookstack.git`, release `v26.05.3`.
- Container: LinuxServer BookStack `https://github.com/linuxserver/docker-bookstack`.
- Paket ini hanya konfigurasi dan runbook deployment BTD; tidak memfork atau memasukkan source BookStack.
