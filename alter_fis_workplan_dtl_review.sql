-- =============================================================
-- Review Pengajuan System & Aplikasi
-- Tambah kolom review ke public.fis_workplan_dtl (semua nullable,
-- data lama tidak berubah; status_review NULL = Pending).
-- =============================================================

ALTER TABLE public.fis_workplan_dtl
    ADD COLUMN IF NOT EXISTS status_review  VARCHAR(10),
    ADD COLUMN IF NOT EXISTS catatan_review TEXT,
    ADD COLUMN IF NOT EXISTS kategori_grup  VARCHAR(20),
    ADD COLUMN IF NOT EXISTS nik_pengusul   VARCHAR(10),
    ADD COLUMN IF NOT EXISTS nama_pengusul  VARCHAR(50),
    ADD COLUMN IF NOT EXISTS u_review       VARCHAR(10),
    ADD COLUMN IF NOT EXISTS tgl_review     TIMESTAMP;

ALTER TABLE public.fis_workplan_dtl
    DROP CONSTRAINT IF EXISTS ck_fis_workplan_dtl_status_review,
    ADD CONSTRAINT ck_fis_workplan_dtl_status_review
        CHECK (status_review IN ('DRAFT', 'APPROVE', 'HOLD', 'REJECT')),
    DROP CONSTRAINT IF EXISTS ck_fis_workplan_dtl_kategori_grup,
    ADD CONSTRAINT ck_fis_workplan_dtl_kategori_grup
        CHECK (kategori_grup IN ('MSM', 'DIVISIONAL', 'Aplikasi Core'));

-- Rollback:
-- ALTER TABLE public.fis_workplan_dtl
--     DROP CONSTRAINT IF EXISTS ck_fis_workplan_dtl_status_review,
--     DROP CONSTRAINT IF EXISTS ck_fis_workplan_dtl_kategori_grup,
--     DROP COLUMN IF EXISTS status_review, DROP COLUMN IF EXISTS catatan_review,
--     DROP COLUMN IF EXISTS kategori_grup, DROP COLUMN IF EXISTS nik_pengusul,
--     DROP COLUMN IF EXISTS nama_pengusul, DROP COLUMN IF EXISTS u_review,
--     DROP COLUMN IF EXISTS tgl_review;
