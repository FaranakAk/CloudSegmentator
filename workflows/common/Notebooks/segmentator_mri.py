"""MRI spatial checks shared by the MRI inference notebooks (nb2) and output conversion (nb3).

The WDL fetches this file next to the notebooks, like segmentator_checkpoint.py. Only MRI code paths import it:
an MRI notebook stops with an explicit error when it is missing, and CT runs never load it.

Spatial criterion. A NIfTI matches a reference grid when every grid point of the reference, mapped into the
NIfTI's voxel index space, lies within MAX_VOXEL_OFFSET of a NIfTI voxel centre, along every index axis:
  - nb3: the reference grid is the source DICOM (the four corner pixel centres of every slice), and each
    point must map to the voxel that holds that DICOM pixel;
  - nb2: the reference grid is the model input NIfTI (its eight corner voxel centres).
Grids are affine, so corners bound every interior voxel. The offset is reported as the largest per-axis
index difference (voxels) and the largest Euclidean distance (mm). dcmqi assigns each mask slice to the
nearest source slice, so correspondence is lost at 0.5 voxel; 0.1 was chosen from the WS0 evaluation, where
correct outputs of four writers stayed below 0.03 voxel. Nothing is corrected or resampled here.
"""
import itertools
from pathlib import Path

import numpy as np

HELPER_VERSION = '1'
MAX_VOXEL_OFFSET = 0.1


def check_max_offset(value):
    """The tolerance as a float; ValueError unless 0 < value < 0.5 voxel."""
    value = float(value)
    if not 0 < value < 0.5:
        raise ValueError(f'MRI voxel offset tolerance must be between 0 and 0.5 voxel, got {value}')
    return value


def settings(max_offset=MAX_VOXEL_OFFSET):
    """What a check result depends on; stored with each result so a checkpoint made otherwise is not reused."""
    return {'helper_version': HELPER_VERSION, 'max_voxel_offset': check_max_offset(max_offset)}


# ---------------------------------------------------------------------------------------------------------
# NIfTI against NIfTI (nb2)
# ---------------------------------------------------------------------------------------------------------
def grid_offset(affine_a, affine_b, shape):
    """(voxels, mm): largest distance between the corner voxel centres of two grids of the same shape,
    in voxels of grid a (per axis) and in mm (Euclidean)."""
    corners = np.array([[*c, 1] for c in itertools.product(*[(0, s - 1) for s in shape])], float).T
    delta = (np.asarray(affine_b, float) - np.asarray(affine_a, float)) @ corners
    return float(np.abs(np.linalg.inv(affine_a) @ delta).max()), float(np.linalg.norm(delta[:3], axis=0).max())


def itk_affine(path):
    """NIfTI geometry as ITK reads it (RAS mm); ITK refuses sheared grids."""
    import SimpleITK as sitk
    r = sitk.ImageFileReader()
    r.SetFileName(str(path))
    r.ReadImageInformation()
    a = np.eye(4)
    a[:3, :3] = np.array(r.GetDirection()).reshape(3, 3) * r.GetSpacing()
    a[:3, 3] = r.GetOrigin()
    return np.diag([-1.0, -1.0, 1.0, 1.0]) @ a


def input_nifti_errors(series_dir, uid, max_offset=MAX_VOXEL_OFFSET):
    """(path, errors) for the Boundary-A series folder: exactly one NIfTI <uid>.nii.gz, 3-D and scalar, with a
    finite, non-singular affine that nibabel and ITK read alike. Intensity rules are model-specific (nb2)."""
    import nibabel as nib
    nii = Path(series_dir) / f'{uid}.nii.gz'
    found = sorted(p.name for p in Path(series_dir).glob('*.nii*'))
    if found != [nii.name]:
        return nii, [f'expected exactly one NIfTI ({nii.name}), found {len(found)}: {found[:5]}']
    try:
        img = nib.load(str(nii))
        if len(img.shape) != 3:
            return nii, [f'NIfTI has shape {img.shape}, expected 3 dimensions']
        if img.get_data_dtype().fields is not None or img.get_data_dtype().kind not in 'iuf':
            return nii, [f'NIfTI voxel type {img.get_data_dtype()} is not a scalar type']
        if not np.isfinite(img.affine).all() or abs(np.linalg.det(img.affine[:3, :3])) < 1e-12:
            return nii, ['unsupported geometry: non-finite or singular affine']
        voxels, mm = grid_offset(img.affine, itk_affine(nii), img.shape)
        if not voxels <= max_offset:
            return nii, [f'unsupported geometry: nibabel and ITK place voxels {voxels:.3f} voxel ({mm:.3f} mm) apart']
    except Exception as exc:  # noqa: BLE001
        return nii, [f'NIfTI unreadable or unsupported: {type(exc).__name__}: {str(exc)[-300:]}']
    return nii, []


def mask_errors(input_nii, mask_nii, label_ids, max_offset=MAX_VOXEL_OFFSET):
    """(errors, offsets) for a mask that must be an integer label map on the input grid, using only label_ids."""
    import nibabel as nib
    src, seg = nib.load(str(input_nii)), nib.load(str(mask_nii))
    if seg.shape != src.shape:
        return [f'mask shape {seg.shape} != input {src.shape}'], {}
    if not np.isfinite(seg.affine).all():
        return ['non-finite mask affine'], {}
    voxels, mm = grid_offset(src.affine, seg.affine, src.shape)
    errors = []
    if voxels > max_offset:
        errors.append(f'mask is displaced from the input grid by up to {voxels:.3f} voxel ({mm:.3f} mm)')
    labels = np.asanyarray(seg.dataobj)            # a scale factor in the mask header gives floats here
    if not np.issubdtype(labels.dtype, np.integer):
        errors.append(f'mask values are {labels.dtype}, not integers')
    unknown = sorted(set(np.unique(labels).tolist()) - {0} - {int(k) for k in label_ids})
    if unknown:
        errors.append(f'label values outside the model label map: {unknown[:10]}')
    return errors, {'max_offset_voxels': round(voxels, 6), 'max_offset_mm': round(mm, 6)}


def save_on_input_grid(input_nii, native_nii, out_nii, label_ids, max_offset=MAX_VOXEL_OFFSET):
    """Check the native mask on the input grid FIRST, then write the same label array with the input image's
    geometry, as unsigned integers without a scale factor, and verify the written file. Returns the native
    offsets; raises RuntimeError on any failure."""
    import nibabel as nib
    errors, offsets = mask_errors(input_nii, native_nii, label_ids, max_offset)
    if errors:
        raise RuntimeError('output check failed: ' + '; '.join(errors))
    src, labels = nib.load(str(input_nii)), np.asanyarray(nib.load(str(native_nii)).dataobj)
    dtype = np.uint8 if max(int(k) for k in label_ids) <= 255 else np.uint16
    header = src.header.copy()
    header.set_data_dtype(dtype)
    header.set_slope_inter(1, 0)                   # labels, not intensities
    header['cal_min'] = header['cal_max'] = 0
    nib.save(nib.Nifti1Image(labels.astype(dtype), src.affine, header), str(out_nii))
    errors, _ = mask_errors(input_nii, out_nii, label_ids, max_offset)
    if errors or not np.array_equal(np.asanyarray(nib.load(str(out_nii)).dataobj), labels):
        raise RuntimeError('saved mask differs from the native mask: ' + '; '.join(errors))
    return offsets


# ---------------------------------------------------------------------------------------------------------
# NIfTI against the source DICOM (nb3)
# ---------------------------------------------------------------------------------------------------------
def read_source_slices(dicom_dir):
    """Identifiers and geometry of every DICOM file of a series (single-frame images)."""
    import pydicom
    vec = lambda v: np.array([float(x) for x in v])
    slices = []
    for path in sorted(Path(dicom_dir).rglob('*.dcm')):
        ds = pydicom.dcmread(str(path), stop_before_pixels=True)
        slices.append({'path': path, 'series_uid': str(ds.SeriesInstanceUID), 'sop_uid': str(ds.SOPInstanceUID),
                       'rows': int(ds.Rows), 'columns': int(ds.Columns), 'position': vec(ds.ImagePositionPatient),
                       'orientation': vec(ds.ImageOrientationPatient), 'spacing': vec(ds.PixelSpacing)})
    return slices


def source_errors(uid, slices, expected_count):
    """(errors, method): every file belongs to the series, no SOP Instance UID repeats, and the number of files
    equals expected_count, a count independent of the download (the IDC index); None = not verifiable."""
    sops = [s['sop_uid'] for s in slices]
    errors = []
    if not slices:
        errors.append('no source DICOM files')
    if {s['series_uid'] for s in slices} - {uid}:
        errors.append('source files belong to another series')
    if len(set(sops)) != len(sops):
        errors.append('repeated SOPInstanceUID in the source files')
    if expected_count is None:
        return errors, 'instance count not verified (no IDC index entry)'
    if len(sops) != int(expected_count):
        errors.append(f'{len(sops)} source files, but the IDC index lists {int(expected_count)} instances')
    return errors, 'IDC index instance count'


def spatial_errors(slices, nifti_path, max_offset=MAX_VOXEL_OFFSET, compare_pixels=False):
    """(errors, offsets) for an image or mask NIfTI against its source DICOM slices (criterion: module docstring).

    The NIfTI must hold exactly the DICOM slices, one voxel per pixel. Its geometry is read with ITK because
    dcmqi reads the mask with ITK. compare_pixels also compares STORED values on the first, middle and last
    slice, which detects flipped, shifted or resampled images; scale factors in the NIfTI header play no role."""
    import nibabel as nib
    import pydicom
    import SimpleITK as sitk
    reader = sitk.ImageFileReader()
    reader.SetFileName(str(nifti_path))
    reader.ReadImageInformation()
    if reader.GetDimension() != 3:
        return [f'NIfTI has {reader.GetDimension()} dimensions, expected 3'], {}
    size, origin = np.array(reader.GetSize()), np.array(reader.GetOrigin())
    to_mm = np.array(reader.GetDirection()).reshape(3, 3) * reader.GetSpacing()
    to_index = np.linalg.inv(to_mm)

    max_voxel = max_mm = 0.0
    layouts, placed = set(), []
    for s in slices:
        rows, cols, iop, spacing = s['rows'], s['columns'], s['orientation'], s['spacing']
        corners = np.array([s['position'] + iop[:3] * spacing[1] * c + iop[3:] * spacing[0] * r
                            for c, r in ((0, 0), (cols - 1, 0), (0, rows - 1), (cols - 1, rows - 1))])
        index = (corners - origin) @ to_index.T
        if not np.isfinite(index).all():
            return ['non-finite geometry'], {}
        nearest = np.round(index).astype(int)
        max_voxel = max(max_voxel, float(np.abs(index - nearest).max()))
        max_mm = max(max_mm, float(np.linalg.norm((index - nearest) @ to_mm.T, axis=1).max()))
        # DICOM columns and rows must each run along one NIfTI axis, one voxel per pixel.
        along_c, along_r = nearest[1] - nearest[0], nearest[2] - nearest[0]
        if (np.count_nonzero(along_c) != 1 or np.count_nonzero(along_r) != 1
                or np.abs(along_c).sum() != cols - 1 or np.abs(along_r).sum() != rows - 1):
            return ['DICOM slices do not lie on the NIfTI grid'], {}
        ax_c, ax_r = int(np.argmax(np.abs(along_c))), int(np.argmax(np.abs(along_r)))
        ax_s = 3 - ax_c - ax_r
        layouts.add((ax_c, ax_r, int(np.sign(along_c[ax_c])), int(np.sign(along_r[ax_r])),
                     int(nearest[0][ax_c]), int(nearest[0][ax_r]), cols, rows))
        placed.append((int(nearest[0][ax_s]), s['path']))
    offsets = {'max_offset_voxels': round(max_voxel, 5), 'max_offset_mm': round(max_mm, 5)}

    if len(layouts) != 1:
        return ['DICOM slices do not share one in-plane grid'], offsets
    ax_c, ax_r, sign_c, sign_r, first_c, first_r, cols, rows = next(iter(layouts))
    ax_s = 3 - ax_c - ax_r
    placed.sort(key=lambda p: p[0])
    if (size[ax_c] != cols or size[ax_r] != rows or [k for k, _ in placed] != list(range(size[ax_s]))
            or first_c != (0 if sign_c > 0 else cols - 1) or first_r != (0 if sign_r > 0 else rows - 1)):
        return ['NIfTI does not hold exactly the DICOM slices'], offsets
    if max_voxel > max_offset:
        return [f'voxel centres up to {max_voxel:.3f} voxel ({max_mm:.3f} mm) from the DICOM pixel centres '
                f'(limit {max_offset} voxel)'], offsets
    if compare_pixels:
        stored = np.asanyarray(nib.load(str(nifti_path)).dataobj.get_unscaled())
        for k, path in (placed[0], placed[len(placed) // 2], placed[-1]):
            plane = np.take(stored, k, axis=ax_s)
            plane = plane.T if ax_c < ax_r else plane      # -> (row, column)
            plane = plane[::sign_r, ::sign_c]
            if not np.array_equal(plane, pydicom.dcmread(str(path)).pixel_array):
                return ['stored NIfTI values differ from the DICOM pixel data'], offsets
    return [], offsets


def label_header_errors(nifti_path):
    """Errors unless the file stores integer labels without a scale factor (an uncertainty or probability map
    placed among the segmentations is refused here)."""
    import nibabel as nib
    img = nib.load(str(nifti_path))
    errors = []
    if not np.issubdtype(img.get_data_dtype(), np.integer):
        errors.append(f'mask voxel type {img.get_data_dtype()} is not an integer type')
    # nibabel moves the stored scale factor into dataobj on loading (the header fields then read as NaN)
    slope, inter = float(img.dataobj.slope), float(img.dataobj.inter)
    if slope != 1 or inter != 0:
        errors.append(f'mask header has an intensity scale factor ({slope:g}, {inter:g})')
    return errors


def check_mask(records, uid, dicom_dir, reference, mask, name, max_offset=MAX_VOXEL_OFFSET, expected_count=None):
    """Errors (list of str, empty = pass) for one mask of one series, recorded in records[uid].

    Once per series: source completeness, then the reference image (position and stored pixels). Then the mask:
    integer labels without scaling, and position. expected_count may be a callable, evaluated once per series."""
    max_offset = check_max_offset(max_offset)
    try:
        if uid not in records:
            rec = records[uid] = {'settings': settings(max_offset), 'source_check': None, 'reference': None,
                                  'masks': {}, 'errors': []}
            try:
                slices = read_source_slices(dicom_dir)
                count = expected_count() if callable(expected_count) else expected_count
                rec['errors'], rec['source_check'] = source_errors(uid, slices, count)
                if not rec['errors']:
                    errors, rec['reference'] = spatial_errors(slices, reference, max_offset, compare_pixels=True)
                    rec['errors'] = [f'reference image: {e}' for e in errors]
            except Exception as exc:  # noqa: BLE001
                rec['errors'] = [f'source check failed: {type(exc).__name__}: {exc}']
        rec = records[uid]
        if rec['errors']:
            return list(rec['errors'])
        errors, offsets = label_header_errors(mask), {}
        if not errors:
            errors, offsets = spatial_errors(read_source_slices(dicom_dir), mask, max_offset)
    except Exception as exc:  # noqa: BLE001
        errors, offsets = [f'mask check failed: {type(exc).__name__}: {exc}'], {}
    records[uid]['masks'][name] = {**offsets, 'errors': errors}
    return [f'mask: {e}' for e in errors]
