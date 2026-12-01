ALTER TABLE public.file_workplan
    ADD COLUMN IF NOT EXISTS pengajuan_id NUMERIC;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'fk_file_workplan_pengajuan'
          AND conrelid = 'public.file_workplan'::regclass
    ) THEN
        ALTER TABLE public.file_workplan
            ADD CONSTRAINT fk_file_workplan_pengajuan
            FOREIGN KEY (pengajuan_id)
            REFERENCES public.fis_workplan_dtl (no)
            ON DELETE CASCADE;
    END IF;
END
$$;

CREATE UNIQUE INDEX IF NOT EXISTS uq_file_workplan_pengajuan_kategori
    ON public.file_workplan (pengajuan_id, kategori);
