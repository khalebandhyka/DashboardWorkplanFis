BEGIN;

LOCK TABLE public.fis_workplan_dtl IN ACCESS EXCLUSIVE MODE;

ALTER TABLE public.fis_workplan_dtl
    ADD COLUMN IF NOT EXISTS no_faktur VARCHAR(64);

CREATE UNIQUE INDEX IF NOT EXISTS uq_fis_workplan_dtl_no_faktur
    ON public.fis_workplan_dtl (no_faktur)
    WHERE no_faktur IS NOT NULL;

CREATE TABLE IF NOT EXISTS public.fis_workplan_faktur_seq (
    tahun INTEGER PRIMARY KEY,
    nomor_terakhir INTEGER NOT NULL
        CHECK (nomor_terakhir BETWEEN 1 AND 9999)
);

CREATE SEQUENCE IF NOT EXISTS public.fis_workplan_dtl_no_seq;

SELECT setval(
    'public.fis_workplan_dtl_no_seq',
    COALESCE((SELECT MAX(no) FROM public.fis_workplan_dtl), 0)::bigint + 1,
    false
);

ALTER TABLE public.fis_workplan_dtl
    ALTER COLUMN no SET DEFAULT nextval('public.fis_workplan_dtl_no_seq');

ALTER SEQUENCE public.fis_workplan_dtl_no_seq
    OWNED BY public.fis_workplan_dtl.no;

COMMIT;
