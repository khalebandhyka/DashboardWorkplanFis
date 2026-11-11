-- =============================================================
-- SCRIPT VERIFIKASI DATA UNTUK USER 0210090341
-- Jalankan query ini untuk cek apakah semua data sudah ada
-- =============================================================

-- 1. Cek tabel fis_ms_role_apl
SELECT 'fis_ms_role_apl' as tabel, role_id, kd_apl, role_name 
FROM public.fis_ms_role_apl 
WHERE kd_apl = 'D_FIS';

-- 2. Cek tabel karyawan_all
SELECT 'karyawan_all' as tabel, nik, nama, jabatan 
FROM public.karyawan_all 
WHERE nik = '0210090341';

-- 3. Cek tabel fis_ms_user
SELECT 'fis_ms_user' as tabel, nik, kd_apl, role_id 
FROM public.fis_ms_user 
WHERE nik = '0210090341' AND kd_apl = 'D_FIS';

-- 4. Cek tabel fis_ms_page
SELECT 'fis_ms_page' as tabel, kd_page, desc_page, form, parent 
FROM public.fis_ms_page 
WHERE kd_apl = 'D_FIS'
ORDER BY parent NULLS FIRST, kd_page;

-- 5. Cek tabel fis_ms_user_page (PENTING: nik harus diisi dengan role_id, bukan NIK user!)
SELECT 'fis_ms_user_page' as tabel, nik, kd_page, kd_apl 
FROM public.fis_ms_user_page 
WHERE kd_apl = 'D_FIS'
ORDER BY nik, kd_page;

-- =============================================================
-- EXPECTED RESULT untuk fis_ms_user_page:
-- nik | kd_page  | kd_apl
-- ----|----------|--------
-- 1   | 10       | D_FIS    <- parent menu Master Data
-- 1   | ms_role  | D_FIS    <- submenu Master Role
-- 1   | ms_user  | D_FIS    <- submenu Master User
-- =============================================================

-- 6. Test query getMenu_model (query yang digunakan untuk render sidebar)
SELECT 
    mp.desc_page, 
    mp.form, 
    mp.parent, 
    mp.kd_page, 
    mp.menu_pilih,
    mu.nik as user_nik,
    mu.role_id,
    mup.nik as page_access_nik
FROM fis_ms_page mp
JOIN fis_ms_user_page mup ON mp.kd_page = mup.kd_page 
    AND mp.kd_apl = mup.kd_apl 
    AND mup.kd_apl = 'D_FIS'
JOIN fis_ms_user mu ON mu.kd_apl = mp.kd_apl 
    AND mu.kd_apl = 'D_FIS'
    AND to_number(mup.nik,'99') = mu.role_id
    AND mu.nik = '0210090341'
ORDER BY mp.parent NULLS FIRST, mp.kd_page;
