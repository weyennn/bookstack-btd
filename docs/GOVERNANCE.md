# Governance knowledge base BTD

BookStack dapat menjadi source of truth untuk pengetahuan yang sudah dirapikan dan disahkan. Ia bukan tempat menyimpan semua salinan file pribadi atau secret teknis.

## 1. Struktur awal

Buat tiga Shelf tingkat atas dan batasi aksesnya di **Permissions**.

```text
Shelf: Publik
  Book: Regulasi
    Chapter: Nasional
    Chapter: UGM
    Chapter: Kebijakan internal yang dapat dibagikan
  Book: Referensi Paper
    Chapter: Metadata
    Chapter: Abstract dan ringkasan
  Book: Informasi organisasi

Shelf: Terbatas
  Book: Notulen Rapat
    Chapter: 2026
    Chapter: Keputusan dan tindak lanjut
    Chapter: Arsip
  Book: SOP dan Proses Bisnis
  Book: Operasional Infrastruktur
  Book: Arsitektur Sistem
  Book: Rencana dan Roadmap

Shelf: Rahasia / Privat
  Book: Dokumen Personal
  Book: Dokumen Sensitif
```

`Publik` berarti tingkat klasifikasi konten, bukan izin **Publish to Web**. Pada pilot, ketiga Shelf tetap private di dalam workspace.

## 2. Permission sebagai pagar utama

1. Nonaktifkan self-registration (default BookStack sudah nonaktif).
2. Buat user hanya oleh admin.
3. Beri role minimal:
   - **Viewer**: membaca konten yang diizinkan.
   - **Editor**: membuat/memperbarui konten dalam Shelf/Book yang diizinkan.
   - **Admin**: terbatas pada pengelola aplikasi, user, role, dan backup.
4. Terapkan izin mulai dari Shelf. Turunkan ke Book/Page hanya ketika ada alasan eksplisit.
5. `Rahasia / Privat` tidak diberikan kepada akun service/AI, user umum, atau grup besar.
6. Catat pemilik Book pada halaman pertama Book: siapa yang bertanggung jawab atas akurasi dan review.

Permission BookStack adalah kontrol sebenarnya. Label dan instruksi AI bukan kontrol keamanan.

## 3. Template notulen resmi

Buat Page Template bernama `Notulen Rapat`:

```markdown
# [Nama/Jenis Rapat] — [Tanggal]

- Status: Draft / Disahkan
- Tanggal dan waktu:
- Lokasi/media:
- Pimpinan rapat:
- Notulis:
- Peserta:

## Agenda

## Ringkasan pembahasan

## Keputusan

## Tindak lanjut

| No. | Aksi | PIC | Tenggat | Status |
| --- | --- | --- | --- | --- |

## Dokumen/halaman terkait

## Pengesahan
- Ditinjau oleh:
- Disahkan pada:
```

Saat notulen telah disahkan, ubah status menjadi `Disahkan`, isi pengesahan, dan bagikan **link BookStack** sebagai satu rujukan resmi. Jangan memperbanyak salinan Word/PDF tanpa kebutuhan legal.

## 4. Penggunaan link dan references

Gunakan internal link BookStack untuk mengaitkan:

```text
Notulen → keputusan → SOP/proses bisnis → regulasi → dokumentasi sistem
```

BookStack mencatat link internal sebagai **References** (backlinks). Ini membantu melihat dokumen mana yang merujuk ke sebuah Page, Book, Chapter, atau Shelf.

## 5. Batas data

Boleh menjadi source of truth utama:

- notulen yang telah dirapikan,
- SOP, prosedur, keputusan, proses bisnis,
- regulasi terkurasi dan ringkasan,
- panduan sistem/operasional,
- metadata, abstract, dan ringkasan paper.

Jangan simpan di BookStack, termasuk Shelf Rahasia/Privat:

- password, API key, token, private key, certificate key, file `.env`;
- data identitas personal yang tidak diperlukan;
- dokumen legal/kontrak bertanda tangan sebagai satu-satunya arsip;
- data keuangan/kepegawaian sensitif tanpa otorisasi storage yang tepat.

Untuk dokumen formal asli (DOCX/XLSX/PDF disahkan), storage berwenang tetap menjadi sumber evidence. BookStack menyimpan konteks, metadata, keputusan, ringkasan, dan tautan terkontrol.

## 6. Akun AI/MCP di masa depan

Jika BookStack dihubungkan ke Hermes melalui REST API dan adapter MCP:

```text
1. Buat akun service non-admin, misalnya hermes-btd.
2. Beri akses baca hanya ke Shelf Publik dan Book Terbatas yang relevan.
3. Jangan beri akses Rahasia / Privat.
4. API token disimpan hanya di `.env` adapter yang diabaikan Git.
5. Adapter mengekspos tool read-only terlebih dahulu.
```

Kontrol izin BookStack tetap wajib, bahkan bila adapter punya allow-list tambahan.
