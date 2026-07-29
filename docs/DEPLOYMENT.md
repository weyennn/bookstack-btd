# Deployment BookStack BTD pada NUC

## Scope

Host target:

```text
Host: nuc-NUC7i5BNH
LAN:  10.14.7.239
BookStack pilot final URL: http://10.14.7.239:8602/
```

Layanan yang **tidak boleh disentuh**:

```text
OpenBTD:  http://10.14.7.239:8600/openbtd/
Outline:  http://10.14.7.239:8601/
OJS:      tetap terisolasi
```

Paket Compose ini memiliki nama, network, dan volume sendiri:

```text
bookstack-btd-edge
bookstack-btd-backend       (internal: true)
bookstack-btd-config
bookstack-btd-mariadb-data
```

## Prasyarat NUC

```bash
hostname
id -u
id -g
docker version
docker compose version
```

Pastikan port `8602` tidak digunakan dan IP `10.14.7.239` memang masih IP NUC. Jangan memakai `docker system prune`, `docker compose down -v`, atau command host-wide cleanup.

## 1. Clone dan buat konfigurasi server-only

```bash
git clone https://github.com/weyennn/bookstack-btd.git ~/bookstack-btd
cd ~/bookstack-btd
python3 scripts/create_env.py
chmod +x scripts/*.sh
```

Script menghasilkan `.env` mode `0600` dan **tidak mencetak** `APP_KEY` atau password MariaDB.

Periksa nilai non-secret berikut saja:

```bash
grep -E '^(DEPLOYMENT_MODE|BOOKSTACK_BIND_ADDRESS|BOOKSTACK_BOOTSTRAP_LOOPBACK|BOOKSTACK_HTTP_PORT|APP_URL|PUID|PGID|TZ|APP_LANG|APP_DISPLAY_TIMEZONE|MAIL_DRIVER)=' .env
```

Harus sesuai:

```text
BOOKSTACK_BIND_ADDRESS=127.0.0.1
BOOKSTACK_HTTP_PORT=8602
BOOKSTACK_BOOTSTRAP_LOOPBACK=true
APP_URL=http://10.14.7.239:8602
MAIL_DRIVER=log
```

Jika `id -u` atau `id -g` bukan `1000`, edit hanya `PUID`/`PGID` di `.env` sesuai output tersebut.

## 2. Preflight dan bootstrap aman

```bash
./scripts/preflight.sh
docker compose up -d
docker compose ps
```

Yang diharapkan:

```text
mariadb    healthy
bookstack  running/healthy setelah proses migrasi pertama selesai
```

BookStack hanya terbuka di loopback selama langkah ini. Ganti akun default memakai CLI:

```bash
./scripts/bootstrap_admin.sh
```

Script meminta email dan nama lalu menghasilkan password acak sekali di terminal. Simpan di password manager, gunakan untuk login pertama, lalu segera ganti melalui My Account → Access & Security. Ia menggantikan akun bawaan `admin@admin.com` sebelum LAN dibuka dan tidak meneruskan password sebagai command argument atau menyimpannya di repository.

Lihat status dan error jika aplikasi belum sehat:

```bash
docker compose logs --tail=150 mariadb
docker compose logs --tail=150 bookstack
```

## 3. Buka ke LAN setelah admin aman

```bash
python3 scripts/enable_lan.py
docker compose up -d --force-recreate bookstack
```

`enable_lan.py` menolak membuka port LAN bila marker dari `bootstrap_admin.sh` belum ada. Jalankan `./scripts/preflight.sh` sebelum `docker compose up -d`; preflight sengaja mensyaratkan port masih kosong.

Buka dari perangkat yang berada di LAN:

```text
http://10.14.7.239:8602/
```

Validasi nyata yang wajib:

1. Login dengan akun admin baru berhasil.
2. `admin@admin.com` tidak lagi dapat dipakai.
3. Tidak ada port MariaDB pada `docker compose ps`.
4. Buat test Page, upload file kecil yang tidak sensitif, restart BookStack, lalu pastikan Page/upload tetap ada.
5. Buat Shelf `Publik`, `Terbatas`, dan `Rahasia / Privat`; periksa izin user dengan akun Viewer uji.
6. Jalankan backup awal.

```bash
./scripts/backup.sh ~/bookstack-backups
```

## Operasi rutin

```bash
# Status scoped stack
docker compose ps

# Log scoped service
docker compose logs --tail=150 bookstack

# Backup database + seluruh config/uploads
./scripts/backup.sh ~/bookstack-backups

# Stop tanpa menghapus data
docker compose down

# Start lagi
docker compose up -d
```

Jangan jalankan:

```bash
docker compose down -v
```

kecuali Anda secara eksplisit ingin membuang **semua** konten BookStack dan database-nya.

## Update terkontrol

1. Buat backup yang dapat dibaca dan salin di luar NUC.
2. Baca release notes BookStack/LinuxServer dan lakukan update di window pemeliharaan.
3. Ubah image pin di `.env`/package hanya setelah review.
4. Pull, recreate scoped container, dan lakukan smoke test login, Page, upload, references, serta permission.

```bash
docker compose pull
docker compose up -d
```

Jangan menggunakan auto-updater unattended pada source of truth organisasi.

## Restore — prosedur teruji harus dibuat terpisah

Backup bukan pemulihan sampai diuji. Lakukan dry-run restore di host atau Compose project terpisah, bukan menimpa data aktif. Restore harus mengembalikan kedua artefak berikut sebagai satu pasangan konsisten:

```text
bookstack.sql
bookstack-config.tar.gz
```

Sebelum insiden, dokumentasikan dan uji runbook restore final dengan volume baru dan port sementara.
