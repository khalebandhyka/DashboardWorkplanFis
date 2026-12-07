-- Tahun Dev untuk pengajuan system, termasuk data yang dipindahkan ke Workplan.
ALTER TABLE public.penampung_pengajuan
    ADD COLUMN IF NOT EXISTS tahun_dev SMALLINT;

ALTER TABLE public.fis_workplan_dtl
    ADD COLUMN IF NOT EXISTS tahun_dev SMALLINT;

ALTER TABLE public.penampung_pengajuan
    DROP CONSTRAINT IF EXISTS ck_penampung_tahun_dev,
    ADD CONSTRAINT ck_penampung_tahun_dev
        CHECK (tahun_dev IS NULL OR tahun_dev BETWEEN 2026 AND 2029);

ALTER TABLE public.fis_workplan_dtl
    DROP CONSTRAINT IF EXISTS ck_fis_workplan_dtl_tahun_dev,
    ADD CONSTRAINT ck_fis_workplan_dtl_tahun_dev
        CHECK (tahun_dev IS NULL OR tahun_dev BETWEEN 2026 AND 2029);

-- Rollback:
-- ALTER TABLE public.penampung_pengajuan
--     DROP CONSTRAINT IF EXISTS ck_penampung_tahun_dev,
--     DROP COLUMN IF EXISTS tahun_dev;
-- ALTER TABLE public.fis_workplan_dtl
--     DROP CONSTRAINT IF EXISTS ck_fis_workplan_dtl_tahun_dev,
--     DROP COLUMN IF EXISTS tahun_dev;
