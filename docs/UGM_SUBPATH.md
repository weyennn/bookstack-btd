# Migrasi BookStack ke ingress UGM berbasis subpath

## Status

BookStack BTD di NUC memakai pilot LAN root URL:

```text
http://10.14.7.239:8602/
```

Target UGM yang diharapkan berbentuk subpath, misalnya:

```text
https://<host-UGM>/bookstack/
```

BookStack mendukung pola ini melalui `APP_URL` yang memuat prefix. Upstream menguji URL helper, pagination pencarian, dan cookie path untuk `APP_URL` dengan subpath. LinuxServer juga mendokumentasikan bahwa reverse proxy subfolder memerlukan `APP_URL` eksternal yang benar.

Namun, ini tetap perubahan URL kanonik dan tidak boleh dilakukan sebagai rewrite Nginx tanpa rencana migrasi/acceptance test.

## Prasyarat sebelum perubahan

- Nama host HTTPS UGM final dan prefix final sudah tertulis, bukan contoh.
- Tim ingress UGM menyetujui proxy ke edge BookStack NUC atau target host yang disetujui.
- Backup BookStack database + `/config` berhasil dan dipindahkan di luar host.
- Maintenance window tersedia.
- Pilot login, upload, permission, references, dan backup sudah lulus.

## Kontrak aplikasi final

Pada `.env` target final:

```dotenv
APP_URL=https://<host-UGM>/bookstack
APP_PROXIES=<alamat-IP-proxy-UGM-atau-range-yang-disetujui>
SESSION_SECURE_COOKIE=true
```

Jangan menggunakan `APP_PROXIES=*` kecuali proxy topology dan header trust telah diaudit. IP/range ingress yang eksplisit lebih aman.

## Kontrak reverse proxy UGM

Konsep Nginx berikut harus disesuaikan oleh pengelola ingress UGM dengan upstream dan TLS mereka. `proxy_pass` dengan trailing slash secara sengaja menghapus prefix publik sebelum meneruskan ke aplikasi root BookStack.

```nginx
location = /bookstack {
    return 301 /bookstack/;
}

location ^~ /bookstack/ {
    proxy_pass http://10.14.7.239:8602/;
    proxy_http_version 1.1;

    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Host $host;
    proxy_set_header X-Forwarded-Port $server_port;
    proxy_set_header X-Forwarded-Proto $scheme;

    proxy_redirect off;
    client_max_body_size 50m;
}
```

Jangan menyalin contoh ini ke proxy aktif tanpa persetujuan pengelola UGM dan tanpa menyamakan network policy/firewall.

## Migrasi APP_URL

Jika data pilot dipindahkan atau URL aplikasi aktif berubah, BookStack menyediakan command URL migration. Jalankan hanya setelah backup dan dari container BookStack yang tepat:

```bash
docker compose exec bookstack php /app/www/artisan bookstack:update-url \
  http://10.14.7.239:8602 \
  https://<host-UGM>/bookstack
```

Setelah itu update `.env` menjadi `DEPLOYMENT_MODE=ugm-subpath`, set `APP_URL`, `SESSION_SECURE_COOKIE=true`, dan `APP_PROXIES` eksplisit, lalu jalankan `python3 scripts/validate_env.py --env .env` sebelum recreate BookStack. Jangan gunakan command ini dengan placeholder URL.

## Acceptance test wajib di URL UGM final

1. `/bookstack` mengarahkan ke `/bookstack/` tanpa kehilangan host/prefix.
2. Login local-password berhasil dan cookie berada di path `/bookstack` serta memiliki flag Secure.
3. Logout dan login ulang berhasil.
4. Semua CSS/JS/image dari prefix `/bookstack/` memperoleh respons 200.
5. Buat/edit Page, internal link, dan References/backlinks bekerja.
6. Upload dan download attachment bekerja.
7. Izin Shelf Publik/Terbatas/Rahasia-Privat diuji dengan akun Viewer dan Editor terpisah.
8. Search pagination tetap berada pada prefix `/bookstack/`.
9. Restart scoped container tidak menghilangkan Page/upload.
10. Backup dan restore dry-run berhasil.

Jika salah satu gagal, kembalikan URL/app configuration berdasarkan backup dan hasilkan bukti request/redirect sebelum mengubah proxy lagi.
