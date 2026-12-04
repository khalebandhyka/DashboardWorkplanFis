-- Izinkan semua status yang digunakan pada alur Pengajuan System.
ALTER TABLE public.penampung_pengajuan
    DROP CONSTRAINT IF EXISTS ck_penampung_status_review,
    ADD CONSTRAINT ck_penampung_status_review
        CHECK (status_review IN ('DRAFT', 'PENDING', 'APPROVE', 'REVISI', 'HOLD', 'REJECT'));
