import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from application.pengajuan import local_uploads
from application.pengajuan import model
from application.pengajuan import transaction


class LocalUploadStorageTests(unittest.TestCase):
    def test_saves_and_resolves_files_in_the_category_folder(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            project_root = Path(temporary_directory)
            upload_root = project_root / 'uploads'
            with patch.object(local_uploads, 'PROJECT_ROOT', project_root), \
                    patch.object(local_uploads, 'UPLOAD_ROOT', upload_root):
                cases = (
                    ('FLOWCHART', 'diagram.pdf', 'uploads/Flowchart/', '.pdf'),
                    ('DATA_PENDUKUNG', 'support.xlsx', 'uploads/Data Pendukung/', '.xlsx'),
                )
                for category, name, directory, extension in cases:
                    with self.subTest(category=category):
                        relative_path = local_uploads.save_uploaded_file(
                            category, name, b'example'
                        )

                        self.assertTrue(relative_path.startswith(directory))
                        self.assertTrue(relative_path.endswith(extension))
                        saved_path = local_uploads.resolve_uploaded_file(relative_path)
                        self.assertEqual(saved_path.read_bytes(), b'example')
                        self.assertTrue(local_uploads.delete_uploaded_file(relative_path))
                        self.assertIsNone(local_uploads.resolve_uploaded_file(relative_path))

    def test_rejects_paths_outside_the_upload_folder(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            project_root = Path(temporary_directory)
            with patch.object(local_uploads, 'PROJECT_ROOT', project_root), \
                    patch.object(local_uploads, 'UPLOAD_ROOT', project_root / 'uploads'):
                with self.assertRaises(ValueError):
                    local_uploads.resolve_uploaded_file('../outside.txt')

    def test_identifies_paths_referenced_by_workplan_history(self):
        class FakeConnection:
            def selectData(self, query, params):
                if params['filePath'] == 'uploads/Flowchart/archived.pdf':
                    return {'status': True, 'data': [(params['filePath'],)]}
                return {'status': True, 'data': []}

        archived_paths = model._get_archived_upload_paths(FakeConnection(), [
            'uploads/Flowchart/archived.pdf',
            'uploads/Flowchart/unused.pdf',
        ])

        self.assertEqual(archived_paths, {'uploads/Flowchart/archived.pdf'})

    def test_saves_uploads_locally_and_passes_only_the_path_to_the_model(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            project_root = Path(temporary_directory)
            form = {
                'namaSystem': 'Pengajuan',
                'deskripsi': 'Kebutuhan aplikasi',
                'nama': 'User',
                'prioritas': 1,
                'tahunDev': '2027',
                'files': {
                    'FLOWCHART': {
                        'nama': 'diagram.pdf',
                        'isi': b'pdf contents',
                        'ukuran': 12,
                    },
                },
            }
            with patch.object(local_uploads, 'PROJECT_ROOT', project_root), \
                    patch.object(local_uploads, 'UPLOAD_ROOT', project_root / 'uploads'), \
                    patch.object(transaction, 'getPengusulProfile', return_value={
                        'status': True, 'costCenter': 'CC-1', 'jabatan': 'IT',
                    }), \
                    patch.object(transaction, 'simpanDraftPengajuan_model', return_value={
                        'status': 'success', 'message': 'ok',
                    }) as save_model:
                result = transaction.simpanDraftPengajuan(form, '123')

            self.assertEqual(result['status'], 'success')
            model_files = save_model.call_args.args[0]['files']
            self.assertNotIn('isi', model_files['FLOWCHART'])
            self.assertTrue(model_files['FLOWCHART']['path'].startswith('uploads/Flowchart/'))
            saved_path = project_root / model_files['FLOWCHART']['path']
            self.assertEqual(saved_path.read_bytes(), b'pdf contents')

    def test_removes_local_files_when_database_save_fails(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            project_root = Path(temporary_directory)
            form = {
                'namaSystem': 'Pengajuan',
                'deskripsi': 'Kebutuhan aplikasi',
                'nama': 'User',
                'prioritas': 1,
                'tahunDev': '2027',
                'files': {
                    'FLOWCHART': {
                        'nama': 'diagram.pdf',
                        'isi': b'pdf contents',
                        'ukuran': 12,
                    },
                },
            }
            with patch.object(local_uploads, 'PROJECT_ROOT', project_root), \
                    patch.object(local_uploads, 'UPLOAD_ROOT', project_root / 'uploads'), \
                    patch.object(transaction, 'getPengusulProfile', return_value={
                        'status': True, 'costCenter': 'CC-1', 'jabatan': 'IT',
                    }), \
                    patch.object(transaction, 'simpanDraftPengajuan_model', return_value={
                        'status': 'error', 'message': 'database failed',
                    }):
                result = transaction.simpanDraftPengajuan(form, '123')

            self.assertEqual(result['status'], 'error')
            self.assertEqual(list((project_root / 'uploads' / 'Flowchart').iterdir()), [])


if __name__ == '__main__':
    unittest.main()
