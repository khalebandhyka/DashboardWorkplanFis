-- =============================================================
-- CREATE TABLES FOR DATABASE: internship
-- Host    : 192.168.200.199
-- Port    : 5432
-- Schema  : public
-- Nama tabel prefix: fis_
-- karyawan_all tidak berubah
-- =============================================================

-- ---------------------------------------------------------------
-- 1. fis_ms_role_apl
--    Menyimpan data master role per aplikasi
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.fis_ms_role_apl (
    role_id      SERIAL       NOT NULL,
    kd_apl       VARCHAR(10)  NOT NULL,
    role_name    VARCHAR(100) NOT NULL,
    tgl_buat     TIMESTAMP    DEFAULT NOW(),
    u_buat       VARCHAR(50),
    status_aktif VARCHAR(1)   DEFAULT 'T',
    PRIMARY KEY (role_id),
    UNIQUE (role_id, kd_apl)   -- diperlukan untuk FK compound dari fis_ms_user
);

-- ---------------------------------------------------------------
-- 2. fis_ms_page
--    Menyimpan data halaman / menu aplikasi
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.fis_ms_page (
    kd_page    VARCHAR(50)  NOT NULL,
    kd_apl     VARCHAR(10)  NOT NULL,
    desc_page  VARCHAR(200),
    form       VARCHAR(200),
    parent     VARCHAR(50),
    menu_pilih VARCHAR(200),
    PRIMARY KEY (kd_page, kd_apl)
);

-- ---------------------------------------------------------------
-- 3. fis_ms_user
--    Menyimpan data user dan role yang dimiliki per aplikasi
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.fis_ms_user (
    nik      VARCHAR(20) NOT NULL,
    kd_apl   VARCHAR(10) NOT NULL,
    role_id  INT,
    tgl_buat TIMESTAMP   DEFAULT NOW(),
    u_buat   VARCHAR(50),
    tgl_upd  TIMESTAMP,
    u_upd    VARCHAR(50),
    PRIMARY KEY (nik, kd_apl),
    CONSTRAINT fk_fis_ms_user_role
        FOREIGN KEY (role_id, kd_apl)
        REFERENCES public.fis_ms_role_apl (role_id, kd_apl)
        ON DELETE SET NULL
);

-- ---------------------------------------------------------------
-- 4. fis_ms_user_page
--    Mapping antara role (nik) dengan halaman yang boleh diakses
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.fis_ms_user_page (
    nik       VARCHAR(20) NOT NULL,
    kd_page   VARCHAR(50) NOT NULL,
    kd_apl    VARCHAR(10) NOT NULL,
    tgl_input TIMESTAMP   DEFAULT NOW(),
    PRIMARY KEY (nik, kd_page, kd_apl),
    CONSTRAINT fk_fis_ms_user_page_page
        FOREIGN KEY (kd_page, kd_apl)
        REFERENCES public.fis_ms_page (kd_page, kd_apl)
        ON DELETE CASCADE
);

-- ---------------------------------------------------------------
-- 5. karyawan_all  (tidak ada perubahan nama)
--    Data karyawan. Skip jika sudah ada sebagai view/tabel lain.
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.karyawan_all (
    nik          VARCHAR(20)  NOT NULL PRIMARY KEY,
    nama         VARCHAR(200),
    toko_absen   VARCHAR(100),
    jabatan      VARCHAR(100),
    status_aktif VARCHAR(1),
    keluar_kerja DATE
);

-- ---------------------------------------------------------------
-- 6. FUNCTION: get_nama_karyawan(nik)
--    Digunakan di query getUserAkses_model untuk ambil nama
-- ---------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.get_nama_karyawan(p_nik VARCHAR)
RETURNS VARCHAR AS $$
DECLARE
    v_nama VARCHAR;
BEGIN
    SELECT nama INTO v_nama
    FROM public.karyawan_all
    WHERE nik = p_nik;
    RETURN COALESCE(v_nama, '');
END;
$$ LANGUAGE plpgsql;

-- ---------------------------------------------------------------
-- INDEX untuk performa query
-- ---------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_fis_ms_user_page_nik    ON public.fis_ms_user_page (nik);
CREATE INDEX IF NOT EXISTS idx_fis_ms_user_page_kd_apl ON public.fis_ms_user_page (kd_apl);
CREATE INDEX IF NOT EXISTS idx_fis_ms_user_role_id     ON public.fis_ms_user (role_id);
CREATE INDEX IF NOT EXISTS idx_fis_ms_page_kd_apl      ON public.fis_ms_page (kd_apl);
CREATE INDEX IF NOT EXISTS idx_karyawan_nik             ON public.karyawan_all (nik);


