"""Run: python -I -B scripts/test_rules.py"""
import sys, unittest; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules as R
n = R.norm; oc = lambda d: R.object_class(n(d), "MR Image Storage")
class T(unittest.TestCase):
    def test_object(s):
        for d, e in {"3Plane Loc SSFSE": "localizer", "PODISP tse2d1rr3, fl2d1": "localizer", "ASSET calibration": "calibration", "T2 AX EXP SPIR": "conventional", "ep2d_diff_b0_50_EXP": "parametric", "t1_fl3d_tra fs_dyn CM_SUB": "subtraction",
                     "t1_fl3d_tra fs_dyn CM_SUB_MIP_COR": "projection", "ssub art": "subtraction", "Ax 2D FIESTA (Use shim + Manual Prescan)": "conventional", "COR MPR": "reformat", "sACQ3": "conventional", "t1_fl3d_tra fs_dyn CM": "conventional"}.items(): s.assertEqual(oc(d), e, d)
    def test_dixon(s):
        c = lambda d, k=1, f="GRE": R.dixon(n(d), k, f)[1]
        for d, e in {"WATER: Ax LAVA-Flex PRE": "water", "FAT_Ax_LAVA_Flex_PRE_": "fat", "t1_fl3d_cor_Dix_CM_opp": "opposed_phase", "t1_fl3d_cor_Dix_CM_in": "in_phase", "improved IP/OP": "in_and_opposed_in_one_series", "WATER:Ax LAVA-Flex IN OUT": "water",
                     "LIVER-GAD-ENHANCEMENT/T1_F": None, "T1 AX FS POST": None, "sPre mDIXON": "unknown", "sOUT PHASE": "opposed_phase", "t1_vibe_dixon_tra_in/out phase_W": "water", "AX T1 3D FS PRE (BH)_W": "water", "AX T1 W": None, "AX_IN_OPP": "in_and_opposed_in_one_series", "T1_AX_OUT_AND_IN": "in_and_opposed_in_one_series"}.items(): s.assertEqual(c(d), e, d)
        s.assertEqual(c("AX", 2), "in_and_opposed_in_one_series"); s.assertIsNone(c("AXIAL HASTE DUAL ECHO", 2, "single-shot TSE"))
    def test_weighting(s):
        w = lambda d, f, te=None, tr=None: R.weighting(n(d), "", f, False, te, tr, set())[0]
        s.assertEqual(w("THRIVE Post2", "GRE"), "T1"); s.assertEqual(w("t1_fl2d_fs_tra_mbh_pat2", "GRE"), "T1"); s.assertEqual(w("AX T2 STAR MBH", "GRE"), "T2*"); s.assertEqual(w("T1 FSE", "TSE"), "T1")
        s.assertEqual(w("AX 2D FIESTA FATSAT", "bSSFP"), "T2/T1"); s.assertEqual(w("ax scan", "TSE", 100, 4000), "T2"); s.assertEqual(w("ax scan", "TSE", 45, 1500), "unknown")
    def test_fat(s):
        f = lambda d, c=None: R.fat_suppression(n(d), c, False, False)[0]
        s.assertEqual(f("ax FSE resp trig."), "unknown"); s.assertEqual(f("T2 FRFSE AXIAL FAT/SAT"), "yes"); s.assertEqual(f("ax fsfiesta2d"), "yes"); s.assertEqual(f("x", "in_phase"), "no")
    def test_contrast(s):
        c = lambda d, a=None: R.contrast(n(d), a, False)[0]
        s.assertEqual(c("AX T1 POST"), "post"); s.assertEqual(c("lava pre"), "pre"); s.assertEqual(c("AX IN/OUT PHASE"), "unknown"); s.assertEqual(c("AX T1", ["NONE"]), "none_recorded"); s.assertEqual(c("AX T1", ["MAGNEVIST"]), "agent_recorded"); s.assertEqual(c("t1 vibe pre-post"), "dynamic_or_mixed")
    def test_plane(s):
        s.assertEqual(R.plane([1, 0, 0, 0, 1, 0], 0, "cor"), ("axial", "axial", "orientation")); s.assertEqual(R.plane([0, 1, 0, 0, 0, -1], 0, "")[0], "sagittal"); s.assertEqual(R.plane([1, 0, 0, 0, .866, .5], 30, "")[:2], ("axial", "oblique"))
        s.assertEqual(R.plane([], 2, "ax t2"), ("axial", "axial", "description")); s.assertEqual(R.plane([], 0, "lava post")[1], "unknown"); s.assertIsNone(R.text_plane("ax cor"))
    def test_values(s):
        s.assertEqual([R.field_strength(v) for v in (15000, 1.493806, 3, 0, None)], [1.5, 1.5, 3.0, None, None]); s.assertEqual([R.age(v) for v in ("000Y", "042y", "061Y", None)], [None, 42, 61, None]); s.assertEqual(R.manufacturer(None, "Avanto_fit"), "Siemens")
unittest.main()
