-- =============================================================
-- INSERT DATA SAJA (tanpa CREATE TABLE)
-- Jalankan ke database internship @ 192.168.200.199:5432
-- Untuk: menampilkan menu Master Role & Master User
--        bagi user NIK: 0210090341 (HIKMATULOH)
-- =============================================================

-- STEP 1: Insert role Administrator
INSERT INTO public.fis_ms_role_apl (kd_apl, role_name, u_buat, status_aktif)
VALUES ('D_FIS', 'Administrator', 'system', 'T')
ON CONFLICT DO NOTHING;

-- STEP 2: Insert data karyawan HIKMATULOH
INSERT INTO public.karyawan_all (nik, nama, jabatan, status_aktif)
VALUES ('0210090341', 'HIKMATULOH', 'INTERNSHIP', 'T')
ON CONFLICT (nik) DO UPDATE
    SET nama         = EXCLUDED.nama,
        jabatan      = EXCLUDED.jabatan,
        status_aktif = EXCLUDED.status_aktif;

-- STEP 3: Insert akses user ke aplikasi D_FIS
INSERT INTO public.fis_ms_user (nik, kd_apl, role_id, u_buat)
VALUES (
    '0210090341',
    'D_FIS',
    (SELECT role_id FROM public.fis_ms_role_apl 
     WHERE kd_apl = 'D_FIS' AND role_name = 'Administrator' LIMIT 1),
    'system'
)
ON CONFLICT (nik, kd_apl) DO UPDATE
    SET role_id = EXCLUDED.role_id,
        tgl_upd = NOW(),
        u_upd   = 'system';

-- STEP 4: Insert halaman/menu
-- Parent menu
INSERT INTO public.fis_ms_page (kd_page, kd_apl, desc_page, form, parent, menu_pilih)
VALUES ('10', 'D_FIS', 'Master Data', NULL, NULL, NULL)
ON CONFLICT (kd_page, kd_apl) DO NOTHING;

-- Submenu Master Role
INSERT INTO public.fis_ms_page (kd_page, kd_apl, desc_page, form, parent, menu_pilih)
VALUES ('ms_role', 'D_FIS', 'Master Role', '/msrole/', '10', 'ms_role')
ON CONFLICT (kd_page, kd_apl) DO NOTHING;

-- Submenu Master User
INSERT INTO public.fis_ms_page (kd_page, kd_apl, desc_page, form, parent, menu_pilih)
VALUES ('ms_user', 'D_FIS', 'Master User', '/ms-user/', '10', 'ms_user')
ON CONFLICT (kd_page, kd_apl) DO NOTHING;

-- STEP 5: Assign akses menu ke role Administrator
-- PENTING: nik di fis_ms_user_page diisi dengan role_id (bukan NIK karyawan)
-- karena query aplikasi: to_number(mup.nik,'99') = role_id

INSERT INTO public.fis_ms_user_page (nik, kd_page, kd_apl)
SELECT CAST(role_id AS VARCHAR), '10', 'D_FIS'
FROM public.fis_ms_role_apl
WHERE kd_apl = 'D_FIS' AND role_name = 'Administrator'
ON CONFLICT (nik, kd_page, kd_apl) DO NOTHING;

INSERT INTO public.fis_ms_user_page (nik, kd_page, kd_apl)
SELECT CAST(role_id AS VARCHAR), 'ms_role', 'D_FIS'
FROM public.fis_ms_role_apl
WHERE kd_apl = 'D_FIS' AND role_name = 'Administrator'
ON CONFLICT (nik, kd_page, kd_apl) DO NOTHING;

INSERT INTO public.fis_ms_user_page (nik, kd_page, kd_apl)
SELECT CAST(role_id AS VARCHAR), 'ms_user', 'D_FIS'
FROM public.fis_ms_role_apl
WHERE kd_apl = 'D_FIS' AND role_name = 'Administrator'
ON CONFLICT (nik, kd_page, kd_apl) DO NOTHING;

-- Konfirmasi hasil
SELECT 'DONE - Cek hasil:' as info;
SELECT mup.nik as role_id_as_nik, mp.desc_page, mp.form
FROM public.fis_ms_user_page mup
JOIN public.fis_ms_page mp ON mp.kd_page = mup.kd_page AND mp.kd_apl = mup.kd_apl
WHERE mup.kd_apl = 'D_FIS'
ORDER BY mp.parent NULLS FIRST;

-- ===============================================================
-- TAMBAHAN MENU: Home & Input Detail Role
-- ===============================================================

-- Home -> route /
-- (parent NULL karena ini menu top-level, bukan submenu)
INSERT INTO public.fis_ms_page (kd_page, kd_apl, desc_page, form, parent, menu_pilih)
VALUES ('home', 'D_FIS', 'Home', '/', NULL, 'home')
ON CONFLICT (kd_page, kd_apl) DO NOTHING;

-- Input Detail Role -> route /master-role/input-role/
-- Submenu dari parent Master Data (parent='10')
INSERT INTO public.fis_ms_page (kd_page, kd_apl, desc_page, form, parent, menu_pilih)
VALUES ('det_role', 'D_FIS', 'Input Detail Role', '/master-role/input-role/', '10', 'det_role')
ON CONFLICT (kd_page, kd_apl) DO NOTHING;

-- Assign akses ke role Administrator
INSERT INTO public.fis_ms_user_page (nik, kd_page, kd_apl)
SELECT CAST(role_id AS VARCHAR), 'home', 'D_FIS'
FROM public.fis_ms_role_apl
WHERE kd_apl = 'D_FIS' AND role_name = 'Administrator'
ON CONFLICT (nik, kd_page, kd_apl) DO NOTHING;

INSERT INTO public.fis_ms_user_page (nik, kd_page, kd_apl)
SELECT CAST(role_id AS VARCHAR), 'det_role', 'D_FIS'
FROM public.fis_ms_role_apl
WHERE kd_apl = 'D_FIS' AND role_name = 'Administrator'
ON CONFLICT (nik, kd_page, kd_apl) DO NOTHING;
