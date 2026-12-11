-- =============================================================
-- Master Departemen (menu Master Data > Master Departemen)
-- Data diambil dari tabel public.fis_dept yang sudah ada; tidak ada tabel baru.
-- Jalankan SEBELUM deploy kode halaman Master Departemen.
-- =============================================================

-- Menu di bawah Master Data (parent '10')
INSERT INTO public.fis_ms_page (kd_page, kd_apl, desc_page, form, parent, menu_pilih)
VALUES ('ms_dept', 'D_FIS', 'Master Departemen', '/master-departemen/', '10', 'ms_dept')
ON CONFLICT (kd_page, kd_apl) DO NOTHING;

-- Akses untuk role Administrator (nik di fis_ms_user_page = role_id); role lain diatur dari Master Role
INSERT INTO public.fis_ms_user_page (nik, kd_page, kd_apl)
SELECT CAST(role_id AS VARCHAR), 'ms_dept', 'D_FIS'
FROM public.fis_ms_role_apl
WHERE kd_apl = 'D_FIS' AND role_name = 'Administrator'
ON CONFLICT (nik, kd_page, kd_apl) DO NOTHING;

-- Rollback (hapus tanda -- lalu jalankan; kembalikan kode lebih dulu):
-- DELETE FROM public.fis_ms_user_page WHERE kd_page = 'ms_dept' AND kd_apl = 'D_FIS';
-- DELETE FROM public.fis_ms_page WHERE kd_page = 'ms_dept' AND kd_apl = 'D_FIS';
