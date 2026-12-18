"""Tests for workflows/common/Notebooks/segmentator_mri.py and the MRI model registration.

Run inside an output-conversion or MRI inference image (numpy, nibabel, SimpleITK, pydicom):
    python3 -m unittest discover -s workflows/common/tests -v
"""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

import nibabel as nib
import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / 'workflows/common/Notebooks'))
import segmentator_mri as mri  # noqa: E402

RAS = np.diag([-1.0, -1.0, 1.0, 1.0])


def nifti(path, data, affine, slope=None):
    img = nib.Nifti1Image(data, affine)
    img.set_sform(affine, 1)
    img.set_qform(affine, 1)
    if slope is not None:
        img.header.set_slope_inter(slope, 0)
    nib.save(img, str(path))
    return path


def dicom_series(folder, cols=6, rows=5, n=4, spacing=(0.8, 0.7), gap=2.5, series_uid='1.2.3.4'):
    """Axial single-frame MR slices; returns (pixel volume (cols, rows, n), RAS affine of the matching NIfTI)."""
    import pydicom
    from pydicom.dataset import Dataset, FileMetaDataset
    from pydicom.uid import ExplicitVRLittleEndian, generate_uid
    mr = '1.2.840.10008.5.1.4.1.1.4'
    origin = np.array([-10.0, 20.0, 30.0])
    vol = np.arange(cols * rows * n, dtype=np.uint16).reshape(n, rows, cols)
    for k in range(n):
        ds = Dataset()
        ds.file_meta = FileMetaDataset()
        ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
        ds.file_meta.MediaStorageSOPClassUID = mr
        ds.SOPInstanceUID = ds.file_meta.MediaStorageSOPInstanceUID = generate_uid()
        ds.SOPClassUID, ds.SeriesInstanceUID, ds.Modality = mr, series_uid, 'MR'
        ds.Rows, ds.Columns, ds.PixelSpacing = rows, cols, [spacing[0], spacing[1]]
        ds.ImageOrientationPatient = [1, 0, 0, 0, 1, 0]
        ds.ImagePositionPatient = [float(x) for x in origin + [0, 0, gap * k]]
        ds.SamplesPerPixel, ds.PhotometricInterpretation = 1, 'MONOCHROME2'
        ds.BitsAllocated, ds.BitsStored, ds.HighBit, ds.PixelRepresentation = 16, 16, 15, 0
        ds.PixelData = vol[k].astype('<u2').tobytes()
        try:
            pydicom.dcmwrite(str(Path(folder) / f'{k}.dcm'), ds, enforce_file_format=True)
        except TypeError:                                   # pydicom < 3
            ds.is_little_endian, ds.is_implicit_VR = True, False
            ds.save_as(str(Path(folder) / f'{k}.dcm'), write_like_original=False)
    lps = np.eye(4)
    lps[:3, 0], lps[:3, 1], lps[:3, 2], lps[:3, 3] = [spacing[1], 0, 0], [0, spacing[0], 0], [0, 0, gap], origin
    return vol.transpose(2, 1, 0), RAS @ lps


def shifted(affine, voxels, axis=0):
    a = affine.copy()
    a[:3, 3] += affine[:3, axis] * voxels
    return a


class Tolerance(unittest.TestCase):
    def test_range(self):
        self.assertEqual(mri.check_max_offset('0.1'), 0.1)
        for bad in (0, 0.5, 0.6, -0.1):
            with self.assertRaises(ValueError):
                mri.check_max_offset(bad)

    def test_settings_identify_the_criterion(self):
        self.assertEqual(mri.settings(), {'helper_version': mri.HELPER_VERSION, 'max_voxel_offset': 0.1})


class AgainstInputGrid(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.aff = np.diag([-0.8, -0.7, 2.5, 1.0])
        self.img = nifti(self.d / 'in.nii.gz', np.zeros((6, 5, 4), np.int16), self.aff, slope=3.0)
        self.lab = np.zeros((6, 5, 4), np.uint8)
        self.lab[1:3, 1:3, 1:3] = 2

    def test_offset_semantics(self):
        self.assertAlmostEqual(mri.grid_offset(self.aff, shifted(self.aff, 0.09, 2), (6, 5, 4))[0], 0.09)
        ok = nifti(self.d / 'ok.nii.gz', self.lab, shifted(self.aff, 0.09))
        bad = nifti(self.d / 'bad.nii.gz', self.lab, shifted(self.aff, 0.11, 2))
        self.assertEqual(mri.mask_errors(self.img, ok, ['1', '2'])[0], [])
        self.assertIn('displaced', mri.mask_errors(self.img, bad, ['1', '2'])[0][0])

    def test_labels(self):
        self.assertIn('outside', mri.mask_errors(self.img, nifti(self.d / 'm.nii.gz', self.lab, self.aff), ['1'])[0][0])
        flt = nifti(self.d / 'f.nii.gz', self.lab.astype(np.float32), self.aff)
        self.assertIn('not integers', ' '.join(mri.mask_errors(self.img, flt, ['1', '2'])[0]))
        scaled = nifti(self.d / 's.nii.gz', self.lab, self.aff, slope=2.0)
        self.assertIn('not integers', ' '.join(mri.mask_errors(self.img, scaled, ['1', '2'])[0]))

    def test_save_checks_native_grid_before_reusing_input_geometry(self):
        native = nifti(self.d / 'n.nii.gz', self.lab.astype(np.int32), shifted(self.aff, 0.6))
        with self.assertRaises(RuntimeError):
            mri.save_on_input_grid(self.img, native, self.d / 'o.nii.gz', ['1', '2'])
        self.assertFalse((self.d / 'o.nii.gz').exists())
        native = nifti(self.d / 'n2.nii.gz', self.lab.astype(np.int32), shifted(self.aff, 0.05))
        mri.save_on_input_grid(self.img, native, self.d / 'o.nii.gz', ['1', '2'])
        out = nib.load(str(self.d / 'o.nii.gz'))
        self.assertEqual(out.get_data_dtype(), np.uint8)
        self.assertTrue(np.array_equal(out.affine, nib.load(str(self.img)).affine))
        self.assertEqual(float(out.dataobj.slope), 1.0)        # the image's scale factor 3 is not inherited
        self.assertTrue(np.array_equal(np.asanyarray(out.dataobj), self.lab))
        mri.save_on_input_grid(self.img, native, self.d / 'o16.nii.gz', ['1', '2', '300'])
        self.assertEqual(nib.load(str(self.d / 'o16.nii.gz')).get_data_dtype(), np.uint16)

    def test_input_nifti(self):
        s = self.d / 'series'
        s.mkdir()
        self.assertIn('exactly one', mri.input_nifti_errors(s, 'u')[1][0])
        nifti(s / 'u.nii.gz', np.zeros((6, 5, 4), np.float32), self.aff)
        self.assertEqual(mri.input_nifti_errors(s, 'u')[1], [])            # float allowed here; model rules are nb2's
        nifti(s / 'u.nii.gz', np.zeros((6, 5, 4, 2), np.int16), self.aff)
        self.assertIn('3 dimensions', mri.input_nifti_errors(s, 'u')[1][0])
        nifti(s / 'v.nii.gz', np.zeros((6, 5, 4), np.int16), self.aff)
        self.assertIn('exactly one', mri.input_nifti_errors(s, 'u')[1][0])


class AgainstSourceDicom(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        (self.d / 'dcm').mkdir()
        self.vol, self.aff = dicom_series(self.d / 'dcm')
        self.slices = mri.read_source_slices(self.d / 'dcm')

    def check(self, data, affine, pixels=False):
        return mri.spatial_errors(self.slices, nifti(self.d / 'x.nii.gz', data, affine), 0.1, pixels)

    def test_correct_image_and_small_offset_pass(self):
        errors, off = self.check(self.vol, self.aff, True)
        self.assertEqual(errors, [])
        self.assertLess(off['max_offset_voxels'], 1e-4)
        errors, off = self.check(self.vol, shifted(self.aff, 0.05, 2), True)
        self.assertEqual(errors, [])
        self.assertAlmostEqual(off['max_offset_voxels'], 0.05, places=4)
        self.assertAlmostEqual(off['max_offset_mm'], 0.125, places=4)

    def test_material_errors_are_refused(self):
        self.assertIn('voxel centres up to', self.check(self.vol, shifted(self.aff, 0.2), False)[0][0])
        self.assertTrue(self.check(self.vol, shifted(self.aff, 0.5, 2), False)[0])
        self.assertIn('exactly the DICOM slices', self.check(self.vol[..., :-1], self.aff, False)[0][0])
        self.assertTrue(self.check(self.vol, self.aff @ np.diag([-1, 1, 1, 1]), False)[0])   # mirrored header
        changed = self.vol.copy()
        changed[2, 2, 2] += 1
        self.assertIn('differ', self.check(changed, self.aff, True)[0][0])

    def test_check_mask_records_and_source_completeness(self):
        ref = nifti(self.d / 'ref.nii.gz', self.vol, self.aff)
        mask = nifti(self.d / 'mask.nii.gz', (self.vol % 3).astype(np.uint8), self.aff)
        rec = {}
        self.assertEqual(mri.check_mask(rec, '1.2.3.4', self.d / 'dcm', ref, mask, 'm', 0.1, lambda: 4), [])
        self.assertEqual(rec['1.2.3.4']['source_check'], 'IDC index instance count')
        self.assertEqual(rec['1.2.3.4']['settings'], mri.settings(0.1))
        rec = {}
        self.assertIn('IDC index lists 5', mri.check_mask(rec, '1.2.3.4', self.d / 'dcm', ref, mask, 'm', 0.1, 5)[0])
        rec = {}
        self.assertEqual(mri.check_mask(rec, '1.2.3.4', self.d / 'dcm', ref, mask, 'm', 0.1, None), [])
        self.assertIn('not verified', rec['1.2.3.4']['source_check'])
        aux = nifti(self.d / 'unc.nii.gz', self.vol.astype(np.float32) / 7, self.aff)        # uncertainty map
        self.assertIn('not an integer type', mri.check_mask({}, '1.2.3.4', self.d / 'dcm', ref, aux, 'u', 0.1, 4)[0])
        # a map stored as integers with a scale factor, as when saved with an integer template header
        img = nib.Nifti1Image((self.vol > 50).astype(np.float32) * 0.37, self.aff, nib.load(str(mask)).header)
        nib.save(img, str(self.d / 'unc_int.nii.gz'))
        self.assertEqual(nib.load(str(self.d / 'unc_int.nii.gz')).get_data_dtype(), np.uint8)
        self.assertIn('scale factor', mri.check_mask({}, '1.2.3.4', self.d / 'dcm', ref, self.d / 'unc_int.nii.gz',
                                                     'u', 0.1, 4)[0])

    def test_source_identifiers(self):
        s = [dict(x) for x in self.slices]
        self.assertEqual(mri.source_errors('1.2.3.4', s, 4)[0], [])
        s[1]['sop_uid'] = s[0]['sop_uid']
        self.assertIn('repeated SOPInstanceUID', ' '.join(mri.source_errors('1.2.3.4', s, 4)[0]))
        self.assertIn('another series', ' '.join(mri.source_errors('9.9', self.slices, 4)[0]))


class Registration(unittest.TestCase):
    """Every model that uses the MRI path must be registered in nb3's MRI_MODEL_IDS (terminology fails closed)."""

    def test_mri_models_are_registered(self):
        nb3 = json.loads((REPO / 'workflows/common/Notebooks/outputConversionNotebook.ipynb').read_text(encoding='utf-8'))
        text = '\n'.join(''.join(c['source']) for c in nb3['cells'])
        (ids,) = re.findall(r"^MRI_MODEL_IDS = \(([^)]*)\)", text, re.M)
        registered = set(re.findall(r"'([^']+)'", ids))
        mri_notebooks = set()
        for nb2 in (REPO / 'workflows/models').glob('*/Notebooks/inference.ipynb'):
            if 'segmentator_mri' in nb2.read_text(encoding='utf-8'):
                mri_notebooks.add(nb2.relative_to(REPO).as_posix())
        self.assertTrue(mri_notebooks)
        presets_for = {n: [] for n in mri_notebooks}
        for preset in (REPO / 'workflows/models').glob('*/inputs*.json'):
            p = json.loads(preset.read_text(encoding='utf-8'))
            uses_mri = (p.get('Segmentator.inferenceNotebookPath') in mri_notebooks
                        or 'output-conversion-mr' in p.get('Segmentator.outputConversionDocker', ''))
            if uses_mri:
                self.assertIn(p.get('Segmentator.modelName'), registered, f'{preset.name}: register the model ID')
                self.assertIn('output-conversion-mr', p.get('Segmentator.outputConversionDocker', ''), preset.name)
                # MRI convention: segmentation only; radiomics and radiomics SR are off, set explicitly (CT presets unaffected)
                self.assertIs(p.get('Segmentator.runRadiomics'), False, f'{preset.name}: set runRadiomics false')
                self.assertIs(p.get('Segmentator.runStructuredReport'), False, f'{preset.name}: set runStructuredReport false')
                presets_for.setdefault(p.get('Segmentator.inferenceNotebookPath'), []).append(preset.name)
            else:
                self.assertNotIn(p.get('Segmentator.modelName'), registered, f'{preset.name}: CT preset with an MRI ID')
        for nb2, presets in presets_for.items():
            self.assertTrue(presets, f'{nb2} imports segmentator_mri but no preset uses it')


class SeriesNumberSlots(unittest.TestCase):
    """Every registered MRI model has its own fixed slot, distinct from CT/MOOSE slots and from every SR number."""

    def test_slots(self):
        import ast
        nb3 = json.loads((REPO / 'workflows/common/Notebooks/outputConversionNotebook.ipynb').read_text(encoding='utf-8'))
        text = '\n'.join(''.join(c['source']) for c in nb3['cells'])
        value = lambda name: ast.literal_eval(re.search(rf'^{name} = (\{{.*?\}}|\(.*?\)|\d+)$', text, re.M | re.S).group(1))
        ct, mri, ids, sr = value('MODEL_SERIES_SLOTS'), value('MRI_MODEL_SERIES_SLOTS'), value('MRI_MODEL_IDS'), value('SR_SLOT_OFFSET')
        self.assertEqual(set(mri), set(ids), 'each MRI model ID needs exactly one slot')
        slots = list(ct.values()) + list(mri.values())
        self.assertEqual(len(slots), len(set(slots)), 'slots must be distinct')
        self.assertFalse(set(ct) & set(mri))
        self.assertLess(max(slots) + sr, 100, 'SR numbers must stay inside the source SeriesNumber x 100 block')
        self.assertLess(max(slots), sr, 'SEG and SR numbers must not overlap')


class MriTemporaryTerminology(unittest.TestCase):
    """Tables in common/resources/mri_terminology/ pass nb3's own validator; incomplete, wrong-model and conflicting
    tables do not; a legacy table is not treated as one."""
    TABLES = REPO / 'workflows/common/resources/mri_terminology'

    @classmethod
    def setUpClass(cls):
        import csv
        nb3 = json.loads((REPO / 'workflows/common/Notebooks/outputConversionNotebook.ipynb').read_text(encoding='utf-8'))
        (cell,) = [''.join(c['source']) for c in nb3['cells'] if 'def mri_temp_table_errors(' in ''.join(c['source'])]
        cls.nb3 = {'csv': csv, 'json': json, 'Path': Path}
        exec(compile(cell, 'nb3 mapping cell', 'exec'), cls.nb3)
        cls.csv = csv

    def rows(self, path):
        with open(path, newline='', encoding='utf-8-sig') as f:
            r = self.csv.DictReader(f)
            return r.fieldnames, list(r)

    def label_map(self, rows):
        return {rows[0]['ModelID']: {r['NativeLabelID']: r['Structure'] for r in rows}}

    def write(self, folder, fields, rows):
        p = Path(folder) / 't.csv'
        with open(p, 'w', newline='', encoding='utf-8') as f:
            w = self.csv.DictWriter(f, fields); w.writeheader(); w.writerows(rows)
        return p

    def test_tables(self):
        tables = sorted(self.TABLES.glob('snomed_mapping_*.IDCMR_TEMP.PROVISIONAL.csv'))
        self.assertEqual(len(tables), 4)
        for t in tables:
            fields, rows = self.rows(t)
            model = t.name[len('snomed_mapping_'):-len('.IDCMR_TEMP.PROVISIONAL.csv')]
            self.assertIn(model, self.nb3['MRI_MODEL_IDS'], t.name)
            self.assertEqual({r['ModelID'] for r in rows}, {model}, t.name)
            self.assertTrue(self.nb3['is_mri_temp_table'](t))
            self.assertEqual(self.nb3['mri_temp_table_errors'](t, self.label_map(rows)), [], t.name)
            self.assertEqual(len(self.nb3['_load_snomed_csv'](str(t))), len(rows))

    def test_rejections(self):
        fields, rows = self.rows(self.TABLES / 'snomed_mapping_impact_seg.IDCMR_TEMP.PROVISIONAL.csv')
        lm = self.label_map(rows)
        T = 'SegmentedPropertyTypeCodeSequence.'
        with tempfile.TemporaryDirectory() as d:
            check = lambda rs, maps=lm: self.nb3['mri_temp_table_errors'](self.write(d, fields, rs), maps)
            self.assertTrue(any('have no row' in e for e in check(rows[:-1])), 'incomplete table')
            self.assertTrue(any('archive holds' in e for e in check(rows, {'total_mr': lm['impact_seg']})), 'wrong model')
            dup = [dict(r) for r in rows]; dup[1][T + 'CodeValue'], dup[1][T + 'CodeMeaning'] = dup[0][T + 'CodeValue'], dup[0][T + 'CodeMeaning']
            self.assertTrue(any('duplicate type code' in e for e in check(dup)), 'one code on two labels')
            swap = [dict(r) for r in rows]; swap[0]['Structure'], swap[1]['Structure'] = rows[1]['Structure'], rows[0]['Structure']
            self.assertTrue(any('label map has' in e for e in check(swap)), 'name / ID mismatch')
            two = [dict(r) for r in rows]; two[0]['ModelID'] = 'total_mr'
            self.assertTrue(any('exactly one' in e for e in check(two)), 'two models in one table')
            self.assertTrue(check([dict(r, ModelID='impact_seg') for r in rows]) == [])
        self.assertFalse(self.nb3['is_mri_temp_table'](REPO / 'workflows/models/totalseg/resources/snomed_mapping.csv'))

    def test_totalseg_mr_preset(self):
        p = json.loads((REPO / 'workflows/models/totalseg_mr/inputs.totalseg_mr.internal_validation.json').read_text(encoding='utf-8'))
        path = p['Segmentator.snomedMappingPath']
        self.assertEqual(Path(path).name, 'snomed_mapping_total_mr.IDCMR_TEMP.PROVISIONAL.csv')
        self.assertTrue((REPO / path).is_file())


if __name__ == '__main__':
    unittest.main()
