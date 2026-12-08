ALTER TABLE public.penampung_pengajuan_file
    ADD COLUMN IF NOT EXISTS file_path text;

ALTER TABLE public.penampung_pengajuan_file
    ALTER COLUMN isi DROP NOT NULL;

ALTER TABLE public.file_workplan
    ADD COLUMN IF NOT EXISTS file_path text;

ALTER TABLE public.file_workplan
    ALTER COLUMN isi DROP NOT NULL;
