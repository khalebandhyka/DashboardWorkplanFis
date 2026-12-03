-- =============================================================
-- Master Kategori (menu Master Data > Master Kategori)
-- Jalankan SEBELUM deploy kode halaman Master Kategori / Review Pengajuan versi baru.
--   Jenis Aplikasi -> public.fis_katagori   (sudah ada)
--   Nama Aplikasi  -> public.application_fis (sudah ada; af_name + af_kategori)
--   Kategori       -> DIVISIONAL, MSM, APLIKASI CORE + nilai unik application_fis.af_kategori (tanpa tabel baru)
-- Tidak ada data yang dihapus atau diubah.
-- =============================================================

-- 1. CHECK lama hanya menerima 'Aplikasi Core' (huruf campur) dan 3 nilai tetap;
--    kategori sekarang divalidasi aplikasi dari application_fis, jadi CHECK dicabut
ALTER TABLE public.fis_workplan_dtl
    DROP CONSTRAINT IF EXISTS ck_fis_workplan_dtl_kategori_grup;

-- 2. Nama Aplikasi hasil review (dipilih dari application_fis.af_name)
ALTER TABLE public.fis_workplan_dtl
    ADD COLUMN IF NOT EXISTS nama_aplikasi VARCHAR(150);

-- 2b. Review kini menyimpan ke tabel penampung dulu, baru disalin ke fis_workplan_dtl saat APPROVE:
--     penampung butuh kolom yang sama dan CHECK kategori lamanya ikut dicabut
ALTER TABLE public.penampung_pengajuan
    ADD COLUMN IF NOT EXISTS nama_aplikasi VARCHAR(150);
ALTER TABLE public.penampung_pengajuan
    DROP CONSTRAINT IF EXISTS ck_penampung_kategori_grup;

-- 3. Menu Master Kategori di bawah Master Data (parent '10')
INSERT INTO public.fis_ms_page (kd_page, kd_apl, desc_page, form, parent, menu_pilih)
VALUES ('ms_kategori', 'D_FIS', 'Master Kategori', '/master-kategori/', '10', 'ms_kategori')
ON CONFLICT (kd_page, kd_apl) DO NOTHING;

-- Akses untuk role Administrator (nik di fis_ms_user_page = role_id, lihat insert_data_only.sql)
INSERT INTO public.fis_ms_user_page (nik, kd_page, kd_apl)
SELECT CAST(role_id AS VARCHAR), 'ms_kategori', 'D_FIS'
FROM public.fis_ms_role_apl
WHERE kd_apl = 'D_FIS' AND role_name = 'Administrator'
ON CONFLICT (nik, kd_page, kd_apl) DO NOTHING;

-- Rollback (hapus tanda -- lalu jalankan; kembalikan kode lebih dulu):
-- DELETE FROM public.fis_ms_user_page WHERE kd_page = 'ms_kategori' AND kd_apl = 'D_FIS';
-- DELETE FROM public.fis_ms_page WHERE kd_page = 'ms_kategori' AND kd_apl = 'D_FIS';
-- ALTER TABLE public.fis_workplan_dtl DROP COLUMN IF EXISTS nama_aplikasi;
-- ALTER TABLE public.penampung_pengajuan DROP COLUMN IF EXISTS nama_aplikasi;
