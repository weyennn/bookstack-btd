# Migrasi pilot LAN BookStack ke subpath terisolasi

## Tujuan dan batas

Dokumen ini memindahkan pilot BookStack BTD yang sudah berjalan dari root URL:

```text
http://10.14.7.239:8602/
```

ke subpath LAN berikut:

```text
http://10.14.7.239:8603/bookstack/
```

Arsitektur sesudah migrasi:

```text
Browser LAN
  -> 10.14.7.239:8603/bookstack/
  -> proxy Nginx BookStack khusus pada Compose project bookstack-btd
  -> BookStack root container (tanpa host-published port)
  -> MariaDB internal-only
```

Ini bukan ingress UGM final dan tetap HTTP LAN. Konfigurasi HTTPS UGM berada di `docs/UGM_SUBPATH.md` dan memerlukan hostname, TLS, serta IP/range ingress UGM yang nyata.

Tidak diubah oleh prosedur ini:

```text
OpenBTD: http://10.14.7.239:8600/openbtd/
OJS dan seluruh project Compose lain di NUC
```

Setelah migrasi sukses, port root `:8602` tidak lagi dipublikasikan ke host/LAN. Jangan memakai `:8600/bookstack/`; proxy OpenBTD tidak disentuh.

## Pengaman yang diterapkan

- Proxy baru hanya berada di network `bookstack-btd-edge` yang sudah ada.
- `APP_PROXIES` harus sama dengan CIDR edge BookStack aktif. Saat pilot ini diperiksa nilainya adalah `192.168.224.0/20`.
- Network dan volume BookStack ditandai `external` pada overlay subpath. Overlay tidak membuat ulang atau menghapus network/volume tersebut.
- Image proxy dipin pada `nginx:1.27.5-alpine`.
- `APP_URL` menjadi URL kanonik subpath dan command `bookstack:update-url` memperbarui URL lama yang telah tersimpan di database.
- Cookie tetap non-Secure hanya karena endpoint ini masih HTTP LAN. Ubah ke Secure saat ingress HTTPS UGM.

## Prasyarat

1. Root pilot berada dalam kondisi sehat dan admin default sudah diganti.
2. Direktori aktif adalah `~/bookstack-btd`.
3. Package yang memuat `compose.subpath.yaml`, `nginx/bookstack.conf.template`, dan `scripts/migrate_subpath_pilot.py` sudah tersedia di NUC.
4. Port `8603` kosong.
5. Waktu henti singkat untuk recreate BookStack tersedia.
6. Backup terverifikasi dan disalin ke storage di luar NUC sebelum perubahan URL.

Jangan gunakan command Docker global berikut:

```bash
docker system prune
docker network prune
docker volume prune
```

## 1. Validasi kondisi awal dan buat backup

Jalankan di NUC:

```bash
cd ~/bookstack-btd
./scripts/backup.sh ~/bookstack-backups
```

Backup hanya berhasil jika output checksum untuk tiga file adalah `OK`:

```text
deployment.env
bookstack.sql
bookstack-config.tar.gz
```

Simpan path backup dan salin direktori tersebut di luar NUC. Jangan tampilkan atau membagikan `deployment.env`; ia memuat secret server.

Simpan salinan rollback environment lokal:

```bash
cp -p .env .env.before-subpath
chmod 600 .env.before-subpath
```

Lalu lakukan pemeriksaan tanpa perubahan:

```bash
ss -ltn '( sport = :8603 )'
python3 scripts/migrate_subpath_pilot.py \
  --lan-ip 10.14.7.239 \
  --proxy-port 8603 \
  --proxy-cidr 192.168.224.0/20
```

Output `ss` harus kosong dan migrator harus menyatakan `No file changed`.

## 2. Migrasikan URL dan environment

Tetapkan variabel agar typo URL tidak menyebabkan migrasi keliru:

```bash
old_url='http://10.14.7.239:8602'
new_url='http://10.14.7.239:8603/bookstack'
```

Saat root pilot masih hidup, migrasikan URL yang tersimpan lalu kosongkan cache:

```bash
docker compose exec -T bookstack php /app/www/artisan bookstack:update-url "$old_url" "$new_url" --force
docker compose exec -T bookstack php /app/www/artisan cache:clear
```

Lalu ubah `.env` hanya dengan migrator terverifikasi:

```bash
python3 scripts/migrate_subpath_pilot.py \
  --lan-ip 10.14.7.239 \
  --proxy-port 8603 \
  --proxy-cidr 192.168.224.0/20 \
  --apply
./scripts/preflight_subpath.sh
```

`preflight_subpath.sh` memeriksa bahwa `APP_PROXIES` masih sama dengan subnet Docker edge hidup dan port `8603` belum digunakan. Bila gagal, jangan menjalankan Compose; pulihkan `.env` dari `.env.before-subpath` dan periksa errornya terlebih dahulu.

## 3. Aktifkan overlay proxy subpath

```bash
docker compose -f compose.subpath.yaml up -d --force-recreate bookstack proxy
docker compose -f compose.subpath.yaml ps
```

Tunggu sampai BookStack dan proxy sama-sama `healthy`. Hasil port yang benar:

```text
proxy       10.14.7.239:8603->8080/tcp
bookstack   tidak memiliki host-published port
mariadb     3306/tcp saja
```

## 4. Acceptance test

Pemeriksaan teknis dari NUC:

```bash
curl -si http://127.0.0.1:8603/bookstack -H 'Host: 10.14.7.239:8603' | grep -iE '^(HTTP/|location:)'
curl -fsSI http://127.0.0.1:8603/bookstack/login -H 'Host: 10.14.7.239:8603'
docker compose -f compose.subpath.yaml ps
```

Redirect pertama harus relatif:

```text
HTTP/1.1 301 Moved Permanently
Location: /bookstack/
```

Dari browser LAN, buka:

```text
http://10.14.7.239:8603/bookstack/
```

Uji:

1. Login local-password, logout, lalu login ulang.
2. CSS, JavaScript, image, pencarian, dan pagination tidak keluar dari `/bookstack/`.
3. Buat/edit Page dan internal link tetap memakai `/bookstack/`.
4. Upload/download satu file kecil non-sensitif.
5. Permission Shelf `Publik`, `Terbatas`, dan `Rahasia / Privat` dengan akun non-admin jika sudah tersedia.
6. Restart scoped dan pastikan Page/upload tetap ada:

```bash
docker compose -f compose.subpath.yaml restart bookstack proxy
docker compose -f compose.subpath.yaml ps
```

## Rollback scoped

Gunakan hanya bila acceptance test gagal dan tidak ada konten baru yang sengaja dibuat selama window migrasi.

```bash
cd ~/bookstack-btd
old_url='http://10.14.7.239:8602'
new_url='http://10.14.7.239:8603/bookstack'
# Stop the overlay while .env still contains its proxy variables.
docker compose -f compose.subpath.yaml down --remove-orphans
cp -p .env.before-subpath .env
chmod 600 .env
docker compose up -d
docker compose exec -T bookstack php /app/www/artisan bookstack:update-url "$new_url" "$old_url" --force
docker compose exec -T bookstack php /app/www/artisan cache:clear
docker compose up -d --force-recreate bookstack
docker compose ps
```

Perintah rollback hanya menghentikan/membuat ulang service BookStack project. Karena overlay memakai network dan volume external, ia tidak menghapus volume MariaDB/config atau network BookStack. Bila database atau upload rusak, gunakan pasangan backup `bookstack.sql` dan `bookstack-config.tar.gz` pada environment restore terpisah; jangan langsung menimpa pilot aktif.

## Operasi sesudah migrasi

Setelah `DEPLOYMENT_MODE=pilot-subpath`, gunakan file overlay untuk status, log, restart, dan update:

```bash
docker compose -f compose.subpath.yaml ps
docker compose -f compose.subpath.yaml logs --tail=150 bookstack proxy
docker compose -f compose.subpath.yaml restart bookstack proxy
./scripts/backup.sh ~/bookstack-backups
```

Script `backup.sh` memilih overlay secara otomatis berdasarkan `DEPLOYMENT_MODE`.

Jangan kembali memakai `docker compose up -d` tanpa `-f compose.subpath.yaml` kecuali memang sedang menjalankan rollback ke root pilot.
